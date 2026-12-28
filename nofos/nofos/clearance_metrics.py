"""Content-free usage for the standalone Prepare for clearance workflow."""

import logging
from datetime import datetime, time, timedelta

from constance import config
from django.db import transaction
from django.db.models import Count, Q
from django.db.models.functions import TruncWeek
from django.http import HttpResponseBadRequest, JsonResponse
from django.urls import reverse
from django.utils import timezone
from django.views.generic import TemplateView

from .metrics import eligible_word_downloads, for_opdiv, opdiv_choices
from .metrics_signals import EXCLUDED_GROUPS
from .mixins import CentralMetricsViewerRequiredMixin
from .models import ClearancePreparation, WordDownloadAttempt

logger = logging.getLogger(__name__)


def record_preparation(group, status):
    """Record a handled upload response without retaining the request or document."""
    if not group or group == "staging":
        return
    try:
        if not config.CLEARANCE_PREPARATION_RECORDING_ENABLED:
            return
        if status == 200:
            outcome = "ready"
        elif status >= 500:
            outcome = "unavailable"
        else:
            outcome = "invalid"
        with transaction.atomic():
            ClearancePreparation.objects.create(
                day=timezone.localdate(), metrics_group=group, outcome=outcome
            )
    except Exception:
        logger.warning("Clearance preparation outcome could not be recorded.")


def internal_clearance_downloads():
    return WordDownloadAttempt.objects.filter(
        source="prepare_clearance", metrics_group="bloom"
    )


def usage(group):
    # Only Bloom users can be superusers during the pilot. Keep their activity
    # in an explicit scope, never in the dashboard's agency totals.
    if group == "bloom":
        preparations = ClearancePreparation.objects.filter(metrics_group="bloom")
        downloads = internal_clearance_downloads()
    else:
        preparations = for_opdiv(
            ClearancePreparation.objects.exclude(metrics_group__in=EXCLUDED_GROUPS),
            group,
            "metrics_group",
        )
        downloads = for_opdiv(
            eligible_word_downloads().filter(source="prepare_clearance"),
            group,
            "metrics_group",
        )
    # Aggregate the two stages independently. A user can download more than once.
    prep_counts = {
        "attempts": Count("pk"),
        "ready": Count("pk", filter=Q(outcome="ready")),
        "invalid": Count("pk", filter=Q(outcome="invalid")),
        "unavailable": Count("pk", filter=Q(outcome="unavailable")),
    }
    download_counts = {
        "downloads": Count("pk"),
        "returned": Count("pk", filter=Q(outcome="success")),
    }
    totals = {
        **preparations.aggregate(**prep_counts),
        **downloads.aggregate(**download_counts),
    }
    today = timezone.localdate()
    monday = today - timedelta(days=today.weekday())
    start = monday - timedelta(weeks=11)
    cutoff = timezone.make_aware(datetime.combine(start, time.min))
    weekly = {
        monday - timedelta(weeks=i): dict.fromkeys((*prep_counts, *download_counts))
        for i in range(12)
    }
    for row in (
        preparations.filter(day__gte=start)
        .values(week=TruncWeek("day"))
        .annotate(**prep_counts)
        .order_by()
    ):
        week = row.pop("week")
        weekly[week].update(row)
    for row in (
        downloads.filter(created_at__gte=cutoff)
        .values(week=TruncWeek("created_at"))
        .annotate(**download_counts)
        .order_by()
    ):
        week = timezone.localtime(row.pop("week")).date()
        weekly[week].update(row)
    return {
        **totals,
        "failed_downloads": totals["downloads"] - totals["returned"],
        "weeks": [{"week": week, **counts} for week, counts in weekly.items()],
        "group": group,
        "group_label": {"all": "All OpDivs", "bloom": "Internal pilot (Bloom)"}.get(
            group, group.upper()
        ),
        "recording": config.CLEARANCE_PREPARATION_RECORDING_ENABLED,
        "word_recording": config.WORD_DOWNLOAD_ATTEMPT_RECORDING_ENABLED,
    }


class ClearanceUsageView(CentralMetricsViewerRequiredMixin, TemplateView):
    template_name = "nofos/builder_metrics_clearance_usage.html"

    def get(self, request, *args, **kwargs):
        group = self.metrics_group_for_request(request)
        choices = [("bloom", "Internal pilot (Bloom)"), *opdiv_choices()]
        if group != "all" and group not in dict(choices):
            return HttpResponseBadRequest("Choose a valid OpDiv group.")
        data = usage(group)
        if request.headers.get("Accept") == "application/json":
            response = JsonResponse(data)
        else:
            response = self.render_to_response(
                {
                    "metrics": data,
                    "opdiv_choices": choices,
                    "metrics_href": reverse("nofos:builder_metrics")
                    + ("?group=all" if group == "bloom" else f"?group={group}"),
                    "downloads_href": reverse("nofos:builder_metrics_word_downloads")
                    + f"?group={group}&source=prepare_clearance",
                }
            )
        response["Cache-Control"] = "private, no-store"
        response["Vary"] = "Accept, Cookie"
        return response

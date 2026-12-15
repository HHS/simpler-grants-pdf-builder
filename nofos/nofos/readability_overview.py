"""Bounded portfolio view of deliberate readability review checkpoints."""

from collections import defaultdict
from datetime import datetime
from statistics import median

from constance import config
from django.conf import settings
from django.core.paginator import Paginator
from django.db.models import Count, F, Max, Q, Window
from django.db.models.functions import RowNumber, TruncMonth
from django.http import Http404
from django.utils import timezone
from django.views.generic import TemplateView

from .metrics import opdiv_choices
from .metrics_signals import EXCLUDED_GROUPS
from .mixins import MetricsViewerRequiredMixin
from .models import Nofo
from .readability import normalize_readability_metric_goals
from .readability_history import (
    DISPLAY_METRICS,
    checkpoint_queryset,
    metric_value,
    project_checkpoint,
)

SUMMARY_METRIC_IDS = (
    "flesch_kincaid_grade_level",
    "passive_sentence_percentage",
    "word_count",
)
TREND_METRIC_IDS = {
    "flesch_kincaid_grade_level",
    "passive_sentence_percentage",
}


def fiscal_year_start(now=None):
    """Beginning of the federal fiscal year containing ``now``."""
    now = now or timezone.now()
    year = now.year if now.month >= 10 else now.year - 1
    return timezone.make_aware(datetime(year, 10, 1))


def fiscal_year_label(start):
    return start.year + 1


def scoped_checkpoints(group, start):
    query = (
        checkpoint_queryset()
        .filter(saved_at__gte=start)
        .exclude(score__nofo__group__in=EXCLUDED_GROUPS)
    )
    return query if group == "all" else query.filter(score__nofo__group=group)


def reporting_summary_and_trends(group, start):
    """Portfolio medians and monthly means from deliberate, saved checkpoints."""
    latest = (
        scoped_checkpoints(group, start)
        .annotate(
            position=Window(
                expression=RowNumber(),
                partition_by=[F("nofo_id")],
                order_by=[F("saved_at").desc(), F("id").desc()],
            )
        )
        .filter(position=1)
    )
    latest_rows = list(latest)
    summary = []
    display_labels = dict(DISPLAY_METRICS)
    for metric_id in SUMMARY_METRIC_IDS:
        label = display_labels[metric_id]
        summary_label = (
            label if metric_id == "flesch_kincaid_grade_level" else label.lower()
        )
        values = [
            value
            for row in latest_rows
            if (value := metric_value(row, metric_id)) is not None
        ]
        if values:
            value = median(values)
            display = (
                f"{value:,.0f}"
                if metric_id == "word_count"
                else f"{value:.1f}"
                + ("%" if metric_id == "passive_sentence_percentage" else "")
            )
            detail = f"Latest saved value · {len(values)} NOFO{'s' if len(values) != 1 else ''}"
        else:
            display = "Unavailable"
            detail = "No saved value"
        summary.append(
            {
                "id": metric_id,
                "label": f"Typical {summary_label}",
                "value": display,
                "detail": detail,
            }
        )

    monthly = (
        scoped_checkpoints(group, start)
        .annotate(month=TruncMonth("saved_at"))
        .annotate(
            position=Window(
                expression=RowNumber(),
                partition_by=[F("nofo_id"), F("month")],
                order_by=[F("saved_at").desc(), F("id").desc()],
            )
        )
        .filter(position=1)
        .order_by("month")
    )
    grouped = defaultdict(list)
    for row in monthly:
        grouped[row["month"]].append(row)
    goals = normalize_readability_metric_goals(settings.HHS_NOFO_METRIC_GOALS)
    trends = []
    for metric_id, label in DISPLAY_METRICS:
        if metric_id not in TREND_METRIC_IDS:
            continue
        points = []
        for month, rows in grouped.items():
            values = [
                value
                for row in rows
                if (value := metric_value(row, metric_id)) is not None
            ]
            if values:
                points.append(
                    {
                        "month": month,
                        "value": sum(values) / len(values),
                        "count": len(values),
                    }
                )
        trends.append(
            {
                "id": metric_id,
                "label": label,
                "points": points,
                "goals": goals.get(metric_id, []),
            }
        )
    return summary, trends


def readability_overview_page(page_number, group="all", start=None):
    """Paginate documents first, then fetch only their latest two checkpoints."""
    start = start or fiscal_year_start()
    nofos = (
        Nofo.objects.annotate(
            saved_count=Count(
                "readability_scores__checkpoint",
                filter=Q(readability_scores__checkpoint__saved_at__gte=start),
            ),
            last_saved=Max(
                "readability_scores__checkpoint__saved_at",
                filter=Q(readability_scores__checkpoint__saved_at__gte=start),
            ),
        )
        .filter(saved_count__gt=0)
        # Bloomworks and staging NOFOs are internal, so they stay out of this
        # list the same way they stay out of the usage & quality metrics.
        .exclude(group__in=EXCLUDED_GROUPS)
        .only("id", "title", "short_name", "group", "opdiv", "status", "archived")
        .order_by("-last_saved", "id")
    )
    if group != "all":
        nofos = nofos.filter(group=group)
    page = Paginator(nofos, 50).get_page(page_number)
    documents = list(page.object_list)
    recent = defaultdict(list)
    if documents:
        query = (
            checkpoint_queryset()
            .filter(score__nofo_id__in=[nofo.pk for nofo in documents])
            .annotate(
                position=Window(
                    expression=RowNumber(),
                    partition_by=[F("score__nofo_id")],
                    order_by=[F("saved_at").desc(), F("id").desc()],
                )
            )
            .filter(position__lte=2)
            .order_by("nofo_id", "-saved_at", "-id")
        )
        for checkpoint in query:
            recent[checkpoint["nofo_id"]].append(checkpoint)
    rows = []
    for nofo in documents:
        pair = recent[nofo.pk]
        # A concurrent deletion can remove the fiscal-year saves after pagination.
        if not pair or pair[0]["saved_at"] < start:
            continue
        rows.append(
            {
                "nofo": nofo,
                "count": nofo.saved_count,
                "latest": project_checkpoint(
                    pair[0], pair[1] if len(pair) > 1 else None
                ),
            }
        )
    return page, rows


class BuilderReadabilityScoresView(MetricsViewerRequiredMixin, TemplateView):
    template_name = "nofos/builder_metrics_readability_scores.html"

    def get(self, request, *args, **kwargs):
        if not config.HHS_NOFO_METRICS_ENABLED:
            raise Http404
        response = super().get(request, *args, **kwargs)
        response["Cache-Control"] = "private, no-store"
        response["Vary"] = "Cookie"
        return response

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        group = self.metrics_group_for_request(self.request)
        start = fiscal_year_start()
        page, rows = readability_overview_page(
            self.request.GET.get("page"), group, start
        )
        summary, trends = reporting_summary_and_trends(group, start)
        context.update(
            scores_page=page,
            score_rows=rows,
            metric_columns=DISPLAY_METRICS,
            selected_group=group,
            selected_group_label="All OpDivs" if group == "all" else group.upper(),
            metrics_scope_locked=self.metrics_scope_is_locked(self.request),
            opdiv_choices=opdiv_choices(),
            fiscal_year=fiscal_year_label(start),
            fiscal_year_start=start,
            portfolio_summary=summary,
            monthly_trends=trends,
        )
        return context

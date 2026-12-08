"""Fill MetricsNofo import and first-download times from existing audit events.

Run once after the #1448 deploy, and again if prints were recorded while old and
new application instances overlapped. Safe to repeat: it moves a time earlier,
like the live signal, and moves a first-download time later only when the stored
time is a Download PDF by a Bloomworks or staging account, which no longer counts.
History pages and metrics never run this; it reads the audit log only when an
operator runs it.
"""

import json
from argparse import ArgumentTypeError
from datetime import datetime
from uuid import UUID

from django.contrib.contenttypes.models import ContentType
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone
from easyaudit.models import CRUDEvent

from nofos import metrics_active_time as active
from nofos.metrics_signals import (
    excluded_user_ids,
    is_download,
    is_live_print,
    keep_earliest,
)
from nofos.models import MetricsNofo, Nofo


def parse_since(value):
    try:
        return timezone.make_aware(datetime.strptime(value, "%Y-%m-%d"))
    except ValueError as error:
        raise ArgumentTypeError("--since must be YYYY-MM-DD") from error


class Command(BaseCommand):
    help = (
        "Fills MetricsNofo.imported_at and first_download_at from existing "
        "nofo_import and nofo_print audit events (#1448). Print events recorded "
        "before the request mode was stored count as downloads when live. "
        "Downloads by Bloomworks and staging accounts don't count. Moves a time "
        "earlier, or a first download later only when the stored time is one of "
        "those excluded downloads, so it is safe to run again."
    )

    def add_arguments(self, parser):
        parser.add_argument(
            "--dry-run",
            action="store_true",
            help="Report what would change without writing anything.",
        )
        parser.add_argument(
            "--since",
            type=parse_since,
            help=(
                "Only update NOFOs whose true earliest import is at or after this "
                "UTC date (YYYY-MM-DD). The full audit history is still read to "
                "determine that earliest import."
            ),
        )

    def handle(self, *args, **options):
        dry_run = options["dry_run"]
        events = (
            CRUDEvent.objects.filter(
                content_type=ContentType.objects.get_for_model(Nofo),
                event_type=CRUDEvent.UPDATE,
            )
            # A cheap text prefilter; each payload is still parsed below.
            .filter(changed_fields__contains="nofo_")
            .order_by("datetime", "id")
            .values_list("object_id", "changed_fields", "datetime", "user_id")
        )
        imported, downloaded, excluded_downloads = {}, {}, {}
        prints = []
        counts = {
            "import events": 0,
            "live prints recorded as Download PDF": 0,
            "live prints with no recorded mode, counted as downloads": 0,
            "live Preview PDFs, not counted": 0,
            "downloads by Bloomworks or staging accounts, not counted": 0,
        }
        for object_id, changed_fields, when, user_id in events.iterator():
            try:
                fields = json.loads(changed_fields)
                nofo_id = UUID(str(object_id))
            except (TypeError, ValueError):
                continue
            if not isinstance(fields, dict):
                continue
            if fields.get("action") == "nofo_import":
                counts["import events"] += 1
                imported.setdefault(nofo_id, when)
            if is_live_print(fields):
                if not is_download(fields):
                    counts["live Preview PDFs, not counted"] += 1
                    continue
                if "mode" in fields:
                    counts["live prints recorded as Download PDF"] += 1
                else:
                    counts[
                        "live prints with no recorded mode, counted as downloads"
                    ] += 1
                prints.append((nofo_id, when, user_id))

        excluded = excluded_user_ids({user_id for _, _, user_id in prints})
        for nofo_id, when, user_id in prints:
            if user_id in excluded:
                counts["downloads by Bloomworks or staging accounts, not counted"] += 1
                excluded_downloads.setdefault(nofo_id, set()).add(when)
            else:
                downloaded.setdefault(nofo_id, []).append(when)

        updates = {"imported_at": 0, "first_download_at": 0, "excluded": 0}
        for fact in MetricsNofo.objects.filter(
            id__in=set(imported) | set(downloaded) | set(excluded_downloads)
        ).only("id", "created_at", "imported_at", "first_download_at"):
            # One transaction per NOFO, so a row lock taken here (by the
            # correction or the editing-time recalculation) is released as soon
            # as that NOFO is done. Live capture takes the same lock for every
            # counted download, and must not wait for the rest of the run.
            with transaction.atomic():
                facts = MetricsNofo.objects.filter(pk=fact.pk)
                when = imported.get(fact.pk)
                if options["since"] and (when is None or when < options["since"]):
                    continue
                if when and (fact.imported_at is None or when < fact.imported_at):
                    updates["imported_at"] += 1
                    if not dry_run:
                        keep_earliest(facts, "imported_at", when)
                        # A longer window: recalculate recorded editing time.
                        active.recalculate(fact.pk)
                # The earliest download on or after the NOFO's creation, as the
                # signal requires.
                when = min(
                    (t for t in downloaded.get(fact.pk, []) if t >= fact.created_at),
                    default=None,
                )
                if when and (
                    fact.first_download_at is None or when < fact.first_download_at
                ):
                    updates["first_download_at"] += 1
                    if not dry_run:
                        keep_earliest(facts, "first_download_at", when)
                        # A shorter window: recalculate recorded editing time
                        # under the row lock, checked against the window the
                        # stored totals were built for.
                        active.recalculate(fact.pk)
                elif fact.first_download_at in excluded_downloads.get(fact.pk, ()) and (
                    when is None or when > fact.first_download_at
                ):
                    # The stored end point is a Bloomworks or staging download,
                    # recorded before those were excluded: move it to the first
                    # eligible download, or clear it if there's none yet.
                    updates["excluded"] += 1
                    if not dry_run:
                        self.replace_excluded_download(fact, fact.first_download_at)

        prefix = "Would update" if dry_run else "Updated"
        for label, count in counts.items():
            self.stdout.write(f"{label}: {count}")
        self.stdout.write(f"{prefix} imported_at on {updates['imported_at']} NOFOs")
        self.stdout.write(
            f"{prefix} first_download_at on {updates['first_download_at']} NOFOs"
        )
        self.stdout.write(
            f"{'Would replace' if dry_run else 'Replaced'} a Bloomworks or staging "
            f"first download on {updates['excluded']} NOFOs"
        )

    def replace_excluded_download(self, fact, excluded_time):
        """Replace an excluded first download with the first eligible one.

        Runs under the fact row's lock, which live capture also takes for every
        eligible download. The audit log is reread under the lock, so a download
        recorded after the scan is used instead of being lost; one still being
        recorded waits for this to commit and then applies to the new value.
        With no eligible download the end point is cleared, along with the totals
        built for the old window: the NOFO waits for its first Download PDF like
        any other.
        """
        with transaction.atomic():
            locked = MetricsNofo.objects.select_for_update().filter(pk=fact.pk).first()
            if locked is None or locked.first_download_at != excluded_time:
                return  # Changed since the scan; leave it.
            when = first_eligible_download(locked)
            facts = MetricsNofo.objects.filter(pk=fact.pk)
            if when is not None:
                facts.update(first_download_at=when)
                active.recalculate(fact.pk)
                return
            cleared = {
                field: None for field in (*active.STORED_FIELDS, *active.WINDOW_FIELDS)
            }
            facts.update(first_download_at=None, active_method="", **cleared)


def first_eligible_download(fact):
    """The NOFO's earliest download, on or after its creation, that counts."""
    downloads = []
    for changed_fields, when, user_id in CRUDEvent.objects.filter(
        content_type=ContentType.objects.get_for_model(Nofo),
        event_type=CRUDEvent.UPDATE,
        object_id=str(fact.pk),
        datetime__gte=fact.created_at,
        changed_fields__contains="nofo_print",
    ).values_list("changed_fields", "datetime", "user_id"):
        try:
            fields = json.loads(changed_fields)
        except (TypeError, ValueError):
            continue
        if isinstance(fields, dict) and is_download(fields):
            downloads.append((when, user_id))
    excluded = excluded_user_ids({user_id for _, user_id in downloads})
    return min(
        (when for when, user_id in downloads if user_id not in excluded),
        default=None,
    )

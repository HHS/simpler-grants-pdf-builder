"""Fill and check recorded editing time for NOFOs with a first Download PDF (#1448).

Run after deploying #1448's recorded editing time, and whenever you want to check
that stored totals still match their records. It fills NOFOs with no totals and
recalculates the rest under the same rules as live capture, so it is safe to run
again. Output is aggregate only: no names, NOFO titles or per-person times.
"""

from argparse import ArgumentTypeError
from collections import defaultdict
from datetime import datetime
from statistics import median

from django.core.management.base import BaseCommand, CommandError
from django.db.models import Q
from django.utils import timezone
from easyaudit.models import CRUDEvent

from nofos import metrics_active_time as active
from nofos.history_index import ROOTS, SECTIONS, SUBSECTIONS
from nofos.metrics import METRICS_SINCE
from nofos.models import DocumentAuditEvent, MetricsNofo

BANDS = (
    ("under 15 minutes", lambda gap: gap <= active.IDLE_GAP),
    (
        "15 to 60 minutes",
        lambda gap: active.IDLE_GAP < gap <= active.UNCERTAIN_GAP_MAX,
    ),
    ("over 60 minutes", lambda gap: gap > active.UNCERTAIN_GAP_MAX),
)


def parse_since(value):
    try:
        return timezone.make_aware(datetime.strptime(value, "%Y-%m-%d"))
    except ValueError as error:
        raise ArgumentTypeError("--since must be YYYY-MM-DD") from error


def unindexed_audit_events(since):
    """Audit events the History index hasn't mapped to a document yet."""
    relevant = Q()
    for app_label, model in sorted(ROOTS | SECTIONS | SUBSECTIONS):
        relevant |= Q(content_type__app_label=app_label, content_type__model=model)
    return (
        CRUDEvent.objects.filter(relevant, datetime__gte=since)
        .exclude(pk__in=DocumentAuditEvent.objects.values("event_id"))
        .count()
    )


class Command(BaseCommand):
    help = (
        "Fills and checks recorded editing time (#1448) for NOFOs imported since "
        "the metrics start date that have a first Download PDF. Keeps stored "
        "totals when source records were deleted. Prints aggregate results only."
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
            default=timezone.make_aware(METRICS_SINCE),
            help="First UTC date to include (YYYY-MM-DD; default: metrics start date).",
        )
        parser.add_argument(
            "--allow-incomplete-index",
            action="store_true",
            help=(
                "Continue even if the History index is missing audit events. "
                "Totals may then undercount; run backfill_document_audit_index first."
            ),
        )

    def handle(self, *args, **options):
        since = options["since"]
        missing = unindexed_audit_events(since)
        if missing and not options["allow_incomplete_index"]:
            raise CommandError(
                f"History index is missing {missing} audit events. Run "
                "backfill_document_audit_index first, or pass "
                "--allow-incomplete-index to continue anyway."
            )

        facts = MetricsNofo.objects.filter(
            imported_at__gte=since, first_download_at__isnull=False
        ).values_list("id", flat=True)

        outcomes = defaultdict(int)
        failures = defaultdict(int)
        staff_hours = defaultdict(list)
        no_events = 0
        bands = {name: [0, 0.0] for name, _ in BANDS}
        for fact_id in facts.iterator():
            outcome, result = active.recalculate(fact_id, dry_run=options["dry_run"])
            outcomes[outcome] += 1
            fact = MetricsNofo.objects.get(pk=fact_id)
            if result is None:
                # Totals kept after source loss still show on the dashboard, so
                # they count toward the reported medians too.
                if outcome == active.KEPT_AFTER_LOSS and fact.included:
                    staff_hours[fact.group or "unknown"].append(
                        fact.staff_seconds / 3600
                    )
                continue
            if not result["contributors"]:
                no_events += 1
            for failure in result["failures"]:
                failures[failure] += 1
            if fact.included:
                staff_hours[fact.group or "unknown"].append(
                    result["staff_seconds"] / 3600
                )
            self._count_gaps(fact, bands)

        self._report(outcomes, failures, staff_hours, no_events, bands, missing)

    def _count_gaps(self, fact, bands):
        by_person = defaultdict(list)
        for person, when in active.eligible_events(
            fact.pk, fact.imported_at, fact.first_download_at
        ):
            by_person[person].append(when)
        for times in by_person.values():
            times.sort()
            for earlier, later in zip(times, times[1:]):
                gap = later - earlier
                for name, test in BANDS:
                    if test(gap):
                        bands[name][0] += 1
                        bands[name][1] += gap.total_seconds() / 60
                        break

    def _report(self, outcomes, failures, staff_hours, no_events, bands, missing):
        write = self.stdout.write
        if missing:
            write(f"Warning: History index is missing {missing} audit events.")
        write("NOFOs by outcome:")
        for outcome in (
            active.FILLED,
            active.UPDATED,
            active.UNCHANGED,
            active.KEPT_AFTER_LOSS,
            active.RECALCULATED_AFTER_LOSS,
            active.SKIPPED,
        ):
            write(f"  {outcome}: {outcomes.get(outcome, 0)}")
        write(
            "Missed triggers (updated; expected 0 after live capture): "
            f"{outcomes.get(active.UPDATED, 0)}"
        )
        write(
            "Source loss (records deleted): "
            f"{outcomes.get(active.KEPT_AFTER_LOSS, 0)} kept, "
            f"{outcomes.get(active.RECALCULATED_AFTER_LOSS, 0)} recalculated "
            "for an earlier download"
        )
        write(f"NOFOs with no eligible saves: {no_events}")
        write("Invariant failures:")
        if not failures:
            write("  none")
        for failure, count in sorted(failures.items()):
            write(f"  {failure}: {count}")
        write("Median staff hours by OpDiv (NOFOs counted):")
        for group, hours in sorted(staff_hours.items()):
            write(f"  {group}: {median(hours):.1f} ({len(hours)})")
        write("Time between a person's saves on the same NOFO:")
        for name, (count, minutes) in bands.items():
            write(f"  {name}: {count} gaps, {minutes:.0f} minutes")

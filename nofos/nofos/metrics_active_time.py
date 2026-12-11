"""Recorded editing time from import to the first Download PDF (#1448).

NOFO Builder records when someone saves a change, not when they are working. This
module estimates staff time from those saves, per NOFO, and stores only per-NOFO
totals on ``MetricsNofo``. The method, its limits and how to read it are in
``documentation/BUILDER_METRICS.md`` ("Recorded editing time"); the investigation
is in ``documentation/review-evidence/1446/``.

Totals are recalculated, under a lock on the NOFO's fact row, when:

- its import time or first Download PDF is set or moves earlier;
- a save made before its first Download PDF is recorded after the totals were
  calculated (``check_event_after_commit``);
- a user gets their first eligible activity in a month, which can make their
  earlier saves that month count (``recalculate_for_new_month``);
- an operator runs ``backfill_active_time`` or ``backfill_metrics_first_download``.

Live recalculation runs after the triggering transaction commits, so it sees
every event committed by then.

Stored totals equal a fresh calculation from the current records, except when
source records were deleted: then they are kept, like the dashboard's other
metric facts, unless the window itself has moved (see ``_apply``).
"""

from datetime import datetime, timedelta

from django.contrib.contenttypes.models import ContentType
from django.db import transaction
from django.utils import timezone

from .history_index import _maintain_projection
from .models import DocumentAuditEvent, MetricsActivity, MetricsNofo, Nofo

# One person's saves this close together count as continuous work.
IDLE_GAP = timedelta(minutes=15)
# Each save is also credited this much for the work that led to it.
LEAD_IN = timedelta(minutes=5)
# Gaps in this band are credited only LEAD_IN, so real work in them may be dropped.
UNCERTAIN_GAP_MAX = timedelta(minutes=60)
METHOD = "save-gaps-v1:15m:5m"
# A month's median and gap share are hidden below this many NOFOs, so a small
# group can't show, in effect, one person's working time.
MIN_NOFOS = 5

FILLED = "filled"
UNCHANGED = "unchanged"
UPDATED = "updated"
KEPT_AFTER_LOSS = "kept after source loss"
RECALCULATED_AFTER_LOSS = "recalculated after source loss"
SKIPPED = "skipped"


# --- Pure estimator ------------------------------------------------------------


def merge(intervals):
    merged = []
    for start, end in sorted(intervals):
        if merged and start <= merged[-1][1]:
            merged[-1][1] = max(merged[-1][1], end)
        else:
            merged.append([start, end])
    return merged


def total_seconds(intervals):
    return sum((end - start).total_seconds() for start, end in merge(intervals))


def person_intervals(times, window_start, window_end):
    """Working intervals for one person's save times inside the window.

    Consecutive saves no more than IDLE_GAP apart are joined, and each save also
    gets up to LEAD_IN for the work before it. Everything is clamped to the
    window, so no person can exceed the elapsed time.
    """
    times = sorted(t for t in times if window_start <= t <= window_end)
    intervals = []
    previous = None
    for t in times:
        intervals.append((max(window_start, t - LEAD_IN), t))
        if previous is not None and t - previous <= IDLE_GAP:
            intervals.append((previous, t))
        previous = t
    return merge(intervals)


def gap_seconds(times):
    """(gaps of 15–60 minutes, all gaps) between one person's consecutive saves."""
    times = sorted(times)
    uncertain = total = 0.0
    for earlier, later in zip(times, times[1:]):
        gap = later - earlier
        total += gap.total_seconds()
        if IDLE_GAP < gap <= UNCERTAIN_GAP_MAX:
            uncertain += gap.total_seconds()
    return uncertain, total


def estimate(events, window_start, window_end):
    """Totals for (person, save time) pairs inside one NOFO's window."""
    by_person = {}
    for person, when in events:
        if window_start <= when <= window_end:
            by_person.setdefault(person, []).append(when)
    per_person = {
        person: person_intervals(times, window_start, window_end)
        for person, times in by_person.items()
    }
    uncertain = total = 0.0
    for times in by_person.values():
        person_uncertain, person_total = gap_seconds(times)
        uncertain += person_uncertain
        total += person_total
    return {
        "staff_seconds": round(sum(total_seconds(i) for i in per_person.values())),
        "team_seconds": round(
            total_seconds([iv for i in per_person.values() for iv in i])
        ),
        "contributors": len(per_person),
        "person_seconds": [total_seconds(i) for i in per_person.values()],
        "gap_uncertain_seconds": round(uncertain),
        "gap_total_seconds": round(total),
    }


def invariant_failures(result, window_start, window_end):
    """Checks every stored total must pass: each person and team time within the
    elapsed time, and team time no more than staff time."""
    elapsed = (window_end - window_start).total_seconds()
    failures = []
    if any(seconds > elapsed + 1 for seconds in result["person_seconds"]):
        failures.append("person time exceeds elapsed time")
    if result["team_seconds"] > elapsed + 1:
        failures.append("team time exceeds elapsed time")
    if result["team_seconds"] > result["staff_seconds"] + 1:
        failures.append("team time exceeds staff time")
    return failures


# --- Reading audit records -------------------------------------------------------


def _month_start(when):
    return timezone.localtime(when).date().replace(day=1)


def _window_rows(nofo_id, start, end, using):
    """The NOFO's history-visible audit events from import up to, but not
    including, the end point.

    The end is exclusive so live capture, which runs while the Download PDF event
    itself is being saved, and the backfill always see the same events.
    """
    return DocumentAuditEvent.objects.using(using).filter(
        document_content_type=ContentType.objects.db_manager(using).get_for_model(Nofo),
        document_id=nofo_id,
        visible=True,
        datetime__gte=start,
        datetime__lt=end,
    )


def window_snapshot(nofo_id, start, end, using="default"):
    """One consistent audit-row snapshot for a NOFO's calculation window."""
    return list(
        _window_rows(nofo_id, start, end, using).values(
            "pk", "event__user_id", "event__user_pk_as_string", "datetime"
        )
    )


def _eligible_events(rows, using="default"):
    """(user id, save time) from snapshot rows, for users eligible that month.

    Eligibility is monthly, like the dashboard's activity count: a save counts
    when its user has a MetricsActivity row for that month. Bloomworks and
    staging activity creates no row. Someone who joins an OpDiv mid-month has
    that whole month counted; Builder stores no group per save.
    """
    rows = [
        (row["event__user_id"], row["datetime"])
        for row in rows
        if row["event__user_id"] is not None
    ]
    eligible = set(
        MetricsActivity.objects.using(using)
        .filter(actor__user_id__in={user for user, _ in rows})
        .values_list("actor__user_id", "month")
    )
    return [
        (user, when) for user, when in rows if (user, _month_start(when)) in eligible
    ]


def eligible_events(nofo_id, start, end, using="default"):
    """Eligible audit events in the window.

    This public helper loads a snapshot for callers that only need events. A
    recalculation passes its snapshot to ``_eligible_events`` so estimate and
    source-loss metadata cannot come from different audit populations.
    """
    return _eligible_events(window_snapshot(nofo_id, start, end, using), using)


def source_events(nofo_id, start, end, using="default"):
    """How many audit events the window holds, whoever made them."""
    return _window_rows(nofo_id, start, end, using).count()


def source_event_ids(nofo_id, start, end, using="default"):
    """Stable identifiers for the audit rows in a stored calculation window."""
    return sorted(
        str(pk)
        for pk in _window_rows(nofo_id, start, end, using).values_list("pk", flat=True)
    )


def source_lost(fact, rows):
    """Were records deleted from the window the stored totals were built for?

    The window is the one stored with the totals (``totals_from`` to
    ``totals_until``), not the current one, so a window that has since moved
    isn't mistaken for deleted records. Fewer events than when the totals were
    stored means audit rows were deleted. An event whose user is gone but whose
    user id string remains means an account was deleted, which also hides that
    person's saves.
    """
    if fact.source_event_ids is not None:
        current_ids = {str(row["pk"]) for row in rows}
        if not set(fact.source_event_ids).issubset(current_ids):
            return True
    elif len(rows) < fact.source_events:
        return True
    return any(
        row["event__user_id"] is None and row["event__user_pk_as_string"]
        for row in rows
    )


# --- Recalculation -------------------------------------------------------------


def calculate(fact, rows, using="default"):
    """Fresh totals for a fact's current window, without saving them."""
    start, end = fact.imported_at, fact.first_download_at
    result = estimate(_eligible_events(rows, using), start, end)
    result["source_events"] = len(rows)
    result["source_event_ids"] = sorted(str(row["pk"]) for row in rows)
    result["failures"] = invariant_failures(result, start, end)
    return result


STORED_FIELDS = (
    "staff_seconds",
    "team_seconds",
    "contributors",
    "source_events",
    "source_event_ids",
    "gap_uncertain_seconds",
    "gap_total_seconds",
)
# The window the stored totals were built for.
WINDOW_FIELDS = ("totals_from", "totals_until")


def _apply(fact, dry_run=False, using="default"):
    """Recalculate a locked fact's totals for its current window."""
    if not fact.imported_at or not fact.first_download_at:
        return SKIPPED, None
    if fact.first_download_at < fact.imported_at:
        return SKIPPED, None
    has_totals = (
        fact.source_events is not None
        and fact.totals_from is not None
        and fact.totals_until is not None
    )
    same_window = has_totals and (fact.totals_from, fact.totals_until) == (
        fact.imported_at,
        fact.first_download_at,
    )
    current_rows = window_snapshot(
        fact.pk, fact.imported_at, fact.first_download_at, using
    )
    stored_rows = (
        current_rows
        if same_window
        else (
            window_snapshot(fact.pk, fact.totals_from, fact.totals_until, using)
            if has_totals
            else None
        )
    )
    loss = has_totals and source_lost(fact, stored_rows)
    if loss and same_window:
        # Keep what was captured before the records were deleted.
        return KEPT_AFTER_LOSS, None
    result = calculate(fact, current_rows, using)
    new = {field: result[field] for field in STORED_FIELDS}
    old = {field: getattr(fact, field) for field in STORED_FIELDS}
    if loss:
        # The window moved, so the stored totals no longer fit it (they could
        # exceed the new elapsed time); recalculate from what remains even though
        # it may undercount.
        outcome = RECALCULATED_AFTER_LOSS
    elif not has_totals:
        outcome = FILLED
    elif new == old and same_window and fact.active_method == METHOD:
        outcome = UNCHANGED
    else:
        outcome = UPDATED
    if outcome != UNCHANGED and not dry_run:
        for field, value in new.items():
            setattr(fact, field, value)
        fact.totals_from = fact.imported_at
        fact.totals_until = fact.first_download_at
        fact.active_method = METHOD
        fact.save(update_fields=[*STORED_FIELDS, *WINDOW_FIELDS, "active_method"])
    return outcome, result


def recalculate(fact_id, dry_run=False, using="default"):
    """Recalculate one NOFO's totals, locking only when the result may be saved."""
    facts = MetricsNofo.objects.using(using)
    if dry_run:
        fact = facts.filter(pk=fact_id).first()
        if fact is None:
            return SKIPPED, None
        return _apply(fact, dry_run=True, using=using)
    with transaction.atomic(using=using):
        fact = facts.select_for_update().filter(pk=fact_id).first()
        if fact is None:
            return SKIPPED, None
        return _apply(fact, using=using)


def recalculate_after_commit(fact_id, using="default"):
    """Recalculate once the current transaction commits.

    Live triggers run inside the transaction that saves an audit event. Waiting
    for the commit means the recalculation sees that event, and every other event
    committed by then, so overlapping requests can't leave the totals missing a
    save. Outside a transaction it runs straight away.
    """
    transaction.on_commit(lambda: recalculate(fact_id, using=using), using=using)


def check_event_after_commit(event_id, using="default"):
    """After a NOFO's audit event commits, recalculate if it falls inside an
    already-calculated window: a save made before the first Download PDF that
    arrived after it, for example from an overlapping request."""

    def check():
        row = (
            DocumentAuditEvent.objects.using(using)
            .filter(event_id=event_id, visible=True)
            .values_list("document_id", "datetime")
            .first()
        )
        if row is None:
            return
        document_id, when = row
        fact = (
            MetricsNofo.objects.using(using)
            .filter(pk=document_id, first_download_at__gt=when)
            .values_list("pk", flat=True)
            .first()
        )
        if fact is not None:
            recalculate(fact, using=using)

    # Like the History index itself, don't let a missing projection table (old
    # schemas during migrations) break the audit write.
    transaction.on_commit(lambda: _maintain_projection(using, check), using=using)


def recalculate_for_new_month(user_id, month, using="default"):
    """A user's first eligible activity in ``month`` can make their earlier saves
    that month count: recalculate the downloaded NOFOs they saved on, after the
    current transaction commits."""
    # Discover the affected NOFOs after this activity commits. A concurrently
    # committed first download can otherwise be absent from the discovery query
    # and never receive the newly eligible user's earlier saves.
    transaction.on_commit(
        lambda: _maintain_projection(
            using, lambda: _schedule_month(user_id, month, using)
        ),
        using=using,
    )


def _schedule_month(user_id, month, using):
    start = timezone.make_aware(datetime(month.year, month.month, 1))
    end = timezone.make_aware(
        datetime(month.year + month.month // 12, month.month % 12 + 1, 1)
    )
    nofo_ids = (
        DocumentAuditEvent.objects.using(using)
        .filter(
            document_content_type=ContentType.objects.db_manager(using).get_for_model(
                Nofo
            ),
            event__user_id=user_id,
            datetime__gte=start,
            datetime__lt=end,
        )
        .values_list("document_id", flat=True)
        .distinct()
    )
    for fact_id in (
        MetricsNofo.objects.using(using)
        .filter(id__in=list(nofo_ids), first_download_at__isnull=False)
        .values_list("id", flat=True)
    ):
        recalculate_after_commit(fact_id, using)

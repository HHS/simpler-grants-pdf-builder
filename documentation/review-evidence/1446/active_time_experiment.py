"""Synthetic feasibility check for #1446: active time from import to first PDF download.

Builds invented NOFOs, users and audit events in a throwaway SQLite database,
reads them back through Builder's real audit tables (easyaudit ``CRUDEvent`` and
the ``DocumentAuditEvent`` ownership projection), and compares the estimate with
the time each synthetic person was known to be working.

This checks the mechanics, invariants and parameter sensitivity of the proposed
estimator. It is not evidence of accuracy for real editors: the working patterns
are invented. No real users, NOFOs or usage data are read.

Run from the ``nofos/`` directory:

    DATABASE_URL=sqlite:////tmp/active-time-1446.sqlite3 \
        poetry run python ../documentation/review-evidence/1446/active_time_experiment.py

The DATABASE_URL must point to a new SQLite file; the script refuses anything else.
"""

import json
import os
import random
import sys
from datetime import datetime, timedelta
from pathlib import Path
from statistics import median

DB_URL = os.environ.get("DATABASE_URL", "")
if not DB_URL.startswith("sqlite:///") or Path(DB_URL[len("sqlite:///") :]).exists():
    sys.exit("Set DATABASE_URL to a new sqlite:/// file path (it must not exist yet).")

sys.path.insert(0, os.getcwd())
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "bloom_nofos.settings")

import django  # noqa: E402
from django.conf import settings  # noqa: E402

# Settings can ignore DATABASE_URL: when DB_HOST, DB_NAME, DB_USER and AWS_REGION
# are all set (including from a local .env), they select PostgreSQL instead.
# Check the database Django actually resolved before any connection or write.
database = settings.DATABASES["default"]
expected_path = Path(DB_URL[len("sqlite:///") :]).resolve()
if (
    database["ENGINE"] != "django.db.backends.sqlite3"
    or Path(database["NAME"]).resolve() != expected_path
    or expected_path.exists()
):
    sys.exit(
        "Django resolved a different database than the requested new SQLite file. "
        "Unset DB_HOST, DB_NAME, DB_USER and AWS_REGION (check bloom_nofos/.env)."
    )

django.setup()

from django.contrib.contenttypes.models import ContentType  # noqa: E402
from django.core import serializers  # noqa: E402
from django.core.management import call_command  # noqa: E402
from django.utils import timezone  # noqa: E402
from easyaudit.models import CRUDEvent  # noqa: E402
from freezegun import freeze_time  # noqa: E402
from users.models import BloomUser  # noqa: E402

from nofos.models import (  # noqa: E402
    DocumentAuditEvent,
    MetricsActivity,
    Nofo,
    Section,
    Subsection,
)

MINUTE = timedelta(minutes=1)


# --- Estimator (pure; the follow-up would move this into nofos/metrics.py) -----


def merge(intervals):
    merged = []
    for start, end in sorted(intervals):
        if merged and start <= merged[-1][1]:
            merged[-1][1] = max(merged[-1][1], end)
        else:
            merged.append([start, end])
    return merged


def seconds(intervals):
    return sum((end - start).total_seconds() for start, end in merge(intervals))


def person_intervals(times, window_start, window_end, idle_gap, lead_in):
    """Working intervals for one person's event times inside the window.

    Two consecutive events no more than ``idle_gap`` apart are joined. Every
    event also gets up to ``lead_in`` of credit for the work that produced it
    (the first save of a sitting otherwise counts as zero). Everything is clamped
    to the window, so no person can exceed the elapsed time.
    """
    times = sorted(t for t in times if window_start <= t <= window_end)
    intervals = []
    previous = None
    for t in times:
        intervals.append((max(window_start, t - lead_in), t))
        if previous is not None and t - previous <= idle_gap:
            intervals.append((previous, t))
        previous = t
    return merge(intervals)


def estimate(events, window_start, window_end, idle_gap, lead_in):
    """events: iterable of (actor, datetime). Returns person-hours, team-hours."""
    by_actor = {}
    for actor, when in events:
        by_actor.setdefault(actor, []).append(when)
    per_person = {
        actor: person_intervals(times, window_start, window_end, idle_gap, lead_in)
        for actor, times in by_actor.items()
    }
    person_hours = sum(seconds(i) for i in per_person.values()) / 3600
    team_hours = seconds([iv for i in per_person.values() for iv in i]) / 3600
    elapsed_hours = (window_end - window_start).total_seconds() / 3600
    # Invariants proposed for the validation plan.
    assert 0 <= team_hours <= elapsed_hours + 1e-9
    assert team_hours <= person_hours + 1e-9
    for intervals in per_person.values():
        assert seconds(intervals) / 3600 <= elapsed_hours + 1e-9
    return person_hours, team_hours, len(per_person)


# --- Reading Builder's audit tables ------------------------------------------


def _action(event):
    try:
        fields = json.loads(event.changed_fields or "{}")
    except ValueError:
        return {}
    return fields if isinstance(fields, dict) else {}


def window_for(nofo):
    """(import time, first Download PDF time, first live print of any kind).

    Start: the earliest ``nofo_import`` event. A copy has none, so it has no window.
    End: the earliest live print whose request mode was ``attachment``, i.e. the
    Download PDF button. Builder does not record the mode today; the synthetic
    events carry it to model the proposed follow-up change. The third value is
    what the current ``MetricsNofo.first_live_at`` uses (any live print).
    """
    events = CRUDEvent.objects.filter(
        content_type=ContentType.objects.get_for_model(Nofo), object_id=str(nofo.pk)
    ).order_by("datetime")
    start = download = any_live = None
    for event in events:
        fields = _action(event)
        if fields.get("action") == "nofo_import" and start is None:
            start = event.datetime
        if fields.get("action") == "nofo_print" and fields.get("print_mode") == [
            "live"
        ]:
            any_live = any_live or event.datetime
            if fields.get("mode") == ["attachment"]:
                download = download or event.datetime
    return start, download, any_live


def eligible_events(nofo, start, end):
    """Every attributed, history-visible audit event owned by the NOFO, from users
    who were eligible when they made it.

    ``visible=True`` matches the History page and its partial index; it drops
    updates that touch only internal fields such as ``updated`` or ``status``.

    Eligibility follows the dashboard's rule: a user's group *when the activity
    happened*, not their current group. ``metrics_signals.record_activity``
    already writes a ``MetricsActivity`` row (actor, month, group) for each
    eligible user's NOFO, section or subsection change, and none for Bloomworks
    or staging, so a save counts only if its user has a row for that month.
    History from before those rows existed comes from the baseline migration,
    which used groups as they were then (see BUILDER_METRICS.md).

    This is a monthly approximation: a row shows the user was eligible at some
    point that month, not at each save. Someone who moves from Bloomworks to an
    OpDiv mid-month has their earlier Bloomworks saves that month counted too
    (see ``same_month_group_change``). Builder stores no group per save.
    """
    rows = list(
        DocumentAuditEvent.objects.filter(
            document_content_type=ContentType.objects.get_for_model(Nofo),
            document_id=nofo.pk,
            visible=True,
            datetime__gte=start,
            datetime__lte=end,
            event__user__isnull=False,
        ).values_list("event__user_id", "datetime")
    )
    eligible_months = set(
        MetricsActivity.objects.filter(
            actor__user_id__in={user for user, _ in rows}
        ).values_list("actor__user_id", "month")
    )

    def month_of(when):
        return timezone.localtime(when).date().replace(day=1)

    return [
        (user, when) for user, when in rows if (user, month_of(when)) in eligible_months
    ]


# --- Synthetic scenarios -----------------------------------------------------

BASE = timezone.make_aware(datetime(2026, 11, 2, 9, 0))  # a Monday
rng = random.Random(1446)


def at(day, hour, minute=0):
    return BASE + timedelta(days=day, hours=hour - 9, minutes=minute)


def record(user, obj, when, fields):
    with freeze_time(when):
        CRUDEvent.objects.create(
            event_type=CRUDEvent.UPDATE,
            object_id=str(obj.pk),
            content_type=ContentType.objects.get_for_model(obj),
            object_repr=str(obj),
            object_json_repr=serializers.serialize("json", [obj]),
            changed_fields=json.dumps(fields),
            user=user,
            user_pk_as_string=str(user.pk),
        )


def sitting(user, subsection, start, end, max_gap):
    """Saves at random 1..max_gap minute intervals between start and end."""
    t = start + timedelta(minutes=rng.randint(1, max_gap))
    while t <= end:
        record(user, subsection, t, {"body": ["old", "new"]})
        t += timedelta(minutes=rng.randint(1, max_gap))
    record(user, subsection, end, {"body": ["old", "new"]})


def make_nofo(label, importer, when, imported=True):
    with freeze_time(when):
        nofo = Nofo.objects.create(
            title=f"Synthetic {label}", number=label, opdiv="CDC", group="cdc"
        )
        section = Section.objects.create(nofo=nofo, name="Section", order=1)
        subsection = Subsection.objects.create(
            section=section, name="Body", body="Text", order=1, tag="h2"
        )
    if imported:
        record(importer, nofo, when, {"action": "nofo_import"})
    return nofo, subsection


def print_pdf(user, nofo, when, mode):
    fields = {"action": "nofo_print", "print_mode": ["live"], "mode": [mode]}
    record(user, nofo, when, fields)


def user(email, group):
    return BloomUser.objects.create_user(email=email, password=None, group=group)


def build():
    """Each scenario: (label, nofo, [(actor_pk, sitting start, sitting end), ...])."""
    designer = user("designer-a@example.com", "cdc")
    second = user("designer-b@example.com", "cdc")
    helper = user("helper@example.com", "bloom")
    scenarios = []

    # A. One designer, two sittings, a six-day review wait, then fixes.
    nofo, sub = make_nofo("A-solo-with-review-wait", designer, at(0, 9))
    sittings = [
        (at(0, 9), at(0, 11, 30)),
        (at(0, 14), at(0, 15)),
        (at(7, 10), at(7, 10, 45)),
    ]
    for s, e in sittings:
        sitting(designer, sub, s, e, max_gap=8)
    print_pdf(designer, nofo, at(7, 10, 46), "attachment")
    scenarios.append(("A", nofo, [(designer.pk, s, e) for s, e in sittings]))

    # B. Two designers editing in parallel the same afternoon.
    nofo, sub = make_nofo("B-two-in-parallel", designer, at(1, 13))
    b = [(designer.pk, at(1, 13), at(1, 15)), (second.pk, at(1, 13, 10), at(1, 15, 10))]
    sitting(designer, sub, at(1, 13), at(1, 15), max_gap=6)
    sitting(second, sub, at(1, 13, 10), at(1, 15, 10), max_gap=6)
    print_pdf(designer, nofo, at(1, 15, 15), "attachment")
    scenarios.append(("B", nofo, b))

    # C. Reading-heavy review: 90 minutes of work, but only three saves.
    nofo, sub = make_nofo("C-review-heavy", designer, at(2, 9))
    for minute in (5, 50, 88):
        record(designer, sub, at(2, 9, minute), {"body": ["old", "new"]})
    print_pdf(designer, nofo, at(2, 10, 30), "attachment")
    scenarios.append(("C", nofo, [(designer.pk, at(2, 9), at(2, 10, 30))]))

    # D. A Bloomworks helper also edits; their time is excluded.
    nofo, sub = make_nofo("D-with-bloom-helper", designer, at(3, 9))
    sitting(designer, sub, at(3, 9), at(3, 10), max_gap=5)
    sitting(helper, sub, at(3, 13), at(3, 14), max_gap=5)
    sitting(designer, sub, at(4, 9), at(4, 9, 30), max_gap=5)
    print_pdf(designer, nofo, at(4, 9, 31), "attachment")
    d = [(designer.pk, at(3, 9), at(3, 10)), (designer.pk, at(4, 9), at(4, 9, 30))]
    scenarios.append(("D", nofo, d))

    # E. A live Preview PDF (admin live mode on) two days before the download.
    nofo, sub = make_nofo("E-live-preview-first", designer, at(7, 9))
    sitting(designer, sub, at(7, 9), at(7, 10), max_gap=5)
    print_pdf(designer, nofo, at(7, 10, 5), "inline")
    sitting(designer, sub, at(9, 13), at(9, 13, 40), max_gap=5)
    print_pdf(designer, nofo, at(9, 13, 41), "attachment")
    e = [(designer.pk, at(7, 9), at(7, 10)), (designer.pk, at(9, 13), at(9, 13, 40))]
    scenarios.append(("E", nofo, e))

    # F. A copy of an existing NOFO: no import event, so no start point.
    nofo, sub = make_nofo("F-copy", designer, at(8, 9), imported=False)
    sitting(designer, sub, at(8, 9), at(8, 9, 30), max_gap=5)
    print_pdf(designer, nofo, at(8, 9, 31), "attachment")
    scenarios.append(("F", nofo, [(designer.pk, at(8, 9), at(8, 9, 30))]))

    # Groups change after the work is done. Eligibility must not follow: the
    # designer's earlier CDC work still counts, and the helper's earlier
    # Bloomworks work is still excluded.
    designer.group = "bloom"
    designer.save()
    helper.group = "cdc"
    helper.save()

    return scenarios


def truth(sittings, start, end):
    """Known person-hours and team-hours from the scenario's sittings."""
    clamp = [(a, max(s, start), min(e, end)) for a, s, e in sittings]
    actors = {a for a, _, _ in clamp}
    person = sum(seconds([(s, e) for a2, s, e in clamp if a2 == a]) for a in actors)
    team = seconds([(s, e) for _, s, e in clamp])
    return person / 3600, team / 3600


def same_month_group_change():
    """Show the monthly approximation: a mid-month move counts earlier saves.

    A Bloomworks user edits one NOFO, moves to CDC later the same month and edits
    another. The CDC activity creates a MetricsActivity row for the month, so the
    earlier Bloomworks saves on the first NOFO count as well.
    """
    mover = user("mover@example.com", "bloom")
    first, sub = make_nofo("G-before-move", mover, at(10, 9))
    sitting(mover, sub, at(10, 9), at(10, 10), max_gap=5)
    window = (at(10, 8), at(10, 11))
    before_move = len(eligible_events(first, *window))
    mover.group = "cdc"
    mover.save()
    second, sub = make_nofo("G-after-move", mover, at(11, 9))
    sitting(mover, sub, at(11, 9), at(11, 10), max_gap=5)
    after_move = len(eligible_events(first, *window))
    return before_move, after_move


def main():
    call_command("migrate", verbosity=0)
    scenarios = build()
    idle_gap, lead_in = 15 * MINUTE, 5 * MINUTE

    print("## Results (idle gap 15 min, lead-in 5 min)\n")
    print(
        "| Scenario | Elapsed h | Known person h | Estimated person h | "
        "Known team h | Estimated team h | Contributors | Current first-live end |"
    )
    print("| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |")
    measured = []
    for label, nofo, sittings in scenarios:
        start, end, any_live = window_for(nofo)
        if start is None or end is None:
            print(f"| {label} | excluded: no import event | | | | | | |")
            continue
        events = eligible_events(nofo, start, end)
        person, team, contributors = estimate(events, start, end, idle_gap, lead_in)
        true_person, true_team = truth(sittings, start, end)
        elapsed = (end - start).total_seconds() / 3600
        differs = (
            "same"
            if any_live == end
            else f"{(any_live - start).total_seconds() / 3600:.1f} h (preview)"
        )
        print(
            f"| {label} | {elapsed:.1f} | {true_person:.2f} | {person:.2f} | "
            f"{true_team:.2f} | {team:.2f} | {contributors} | {differs} |"
        )
        measured.append((label, nofo, start, end, sittings))

    print("\n## Sensitivity: estimated / known person-hours\n")
    gaps, leads = (5, 10, 15, 30, 60), (0, 5)
    header = " | ".join(f"gap {g}, lead {l}" for g in gaps for l in leads)
    print(f"| Scenario | {header} |")
    print("| --- |" + " ---: |" * (len(gaps) * len(leads)))
    ratios = {(g, l): [] for g in gaps for l in leads}
    for label, nofo, start, end, sittings in measured:
        known, _ = truth(sittings, start, end)
        cells = []
        for g in gaps:
            for l in leads:
                est, _, _ = estimate(
                    eligible_events(nofo, start, end),
                    start,
                    end,
                    g * MINUTE,
                    l * MINUTE,
                )
                ratios[(g, l)].append(est / known)
                cells.append(f"{est / known:.2f}")
        print(f"| {label} | " + " | ".join(cells) + " |")
    medians = " | ".join(f"{median(ratios[(g, l)]):.2f}" for g in gaps for l in leads)
    print(f"| Median | {medians} |")
    before_move, after_move = same_month_group_change()
    print(
        "\nSame-month group change: a Bloomworks user's saves on a NOFO counted "
        f"{before_move} times before they moved to CDC and {after_move} times after "
        "the move later that month (monthly approximation)."
    )
    print("\nAll invariant assertions passed.")


if __name__ == "__main__":
    main()

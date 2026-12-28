"""
Query layer behind the NOFO Builder usage & quality metrics page (see #865).

Each function takes a list of (month_start, month_end) tuples - see
`months_from()` - and returns one value per month. There's no hardcoded date
range anywhere in this module: callers decide how far back to look and how
far forward to go, so new months just show up as they happen.
"""

from datetime import datetime
from statistics import median

from django.conf import settings
from django.db.models import Avg, Count, Max
from django.utils import timezone

from .metrics_active_time import MIN_NOFOS
from .models import (
    ImportAttempt,
    MetricsActivity,
    MetricsActor,
    MetricsNofo,
    WordDownloadAttempt,
)

# When NOFO Builder metrics tracking started (see #865) - not a hard cutoff,
# just where every metrics view's window begins. `months_from()` has no upper
# bound, so later months keep appending as they occur. Shared so the dashboard
# and its import-errors drill-down can't drift onto different windows.
METRICS_SINCE = datetime(2026, 9, 1)


def opdiv_choices():
    return [
        (key, label)
        for key, label in settings.GROUP_CHOICES
        if key not in {"bloom", "staging"}
    ]


def for_opdiv(queryset, group, field="group"):
    if group == "all":
        return queryset
    if group not in dict(opdiv_choices()):
        raise ValueError("Unknown OpDiv group")
    return queryset.filter(**{field: group})


def month_boundaries(start, count):
    """
    Return `count` consecutive (month_start, month_end) tz-aware datetime
    tuples, beginning with the calendar month containing `start`.
    """
    boundaries = []
    year, month = start.year, start.month
    for _ in range(count):
        month_start = timezone.make_aware(datetime(year, month, 1))
        if month == 12:
            next_year, next_month = year + 1, 1
        else:
            next_year, next_month = year, month + 1
        month_end = timezone.make_aware(datetime(next_year, next_month, 1))
        boundaries.append((month_start, month_end))
        year, month = next_year, next_month
    return boundaries


def months_from(start, end=None):
    """
    Build the (month_start, month_end) list from `start`'s month through
    `end`'s month inclusive (defaults to now) - the open-ended range the
    metrics page and management command both use. The final tuple is the
    current, still-in-progress month.
    """
    end = end or timezone.now()
    count = (end.year - start.year) * 12 + (end.month - start.month) + 1
    return month_boundaries(start, count)


def total_users_by_month(months, group="all"):
    """Eligible signups, retaining deleted accounts and signup-time eligibility."""
    return [
        for_opdiv(
            MetricsActor.objects.filter(included=True, joined_at__lt=end), group
        ).count()
        for _, end in months
    ]


def active_users_by_month(months, group="all"):
    """Actors with eligible activity in each month, classified at activity time."""
    return [
        for_opdiv(
            MetricsActivity.objects.filter(
                month__gte=start.date(), month__lt=end.date()
            ),
            group,
        )
        .values("actor_id")
        .distinct()
        .count()
        for start, end in months
    ]


def nofos_created_by_month(months, group="all"):
    """Creation facts survive deletion and retain creation-time eligibility."""
    return [
        for_opdiv(
            MetricsNofo.objects.filter(
                included=True, created_at__gte=start, created_at__lt=end
            ),
            group,
        ).count()
        for start, end in months
    ]


def time_to_first_live_pdf_by_month(months, group="all"):
    """Median elapsed hours for each creation cohort, including later first prints.

    The dashboard used this before #1448. It counts copies of NOFOs and any live
    print, including a live Preview PDF; the dashboard now uses
    ``time_to_first_download_by_month``. Kept for the ``builder_metrics`` command,
    which prints both so the change can be compared.
    """
    results = []
    for start, end in months:
        facts = for_opdiv(
            MetricsNofo.objects.filter(
                included=True,
                created_at__gte=start,
                created_at__lt=end,
                first_live_at__isnull=False,
            ),
            group,
        ).values_list("created_at", "first_live_at")
        hours = [
            (printed - created).total_seconds() / 3600 for created, printed in facts
        ]
        results.append(median(hours) if hours else None)
    return results


def time_to_first_download_by_month(months, group="all"):
    """Median elapsed hours from import to the first Download PDF (#1448).

    Grouped by import month, and including later first downloads. Copies of
    NOFOs have no import time and are left out. A live Preview PDF doesn't count.
    """
    results = []
    for start, end in months:
        facts = for_opdiv(
            MetricsNofo.objects.filter(
                included=True,
                imported_at__gte=start,
                imported_at__lt=end,
                first_download_at__isnull=False,
            ),
            group,
        ).values_list("imported_at", "first_download_at")
        hours = [
            (downloaded - imported).total_seconds() / 3600
            for imported, downloaded in facts
            if downloaded >= imported
        ]
        results.append(median(hours) if hours else None)
    return results


def recorded_editing_time_by_month(months, group="all"):
    """Recorded editing time from import to the first Download PDF (#1448).

    Per import month: the median staff hours per NOFO, how many NOFOs that median
    covers, and the share of time between saves that fell in 15–60 minute gaps.
    The median and gap share are None below MIN_NOFOS, so a small group can't
    show one person's time; the count is always shown.
    """
    hours, counts, gap_share = [], [], []
    for start, end in months:
        facts = list(
            for_opdiv(
                MetricsNofo.objects.filter(
                    included=True,
                    imported_at__gte=start,
                    imported_at__lt=end,
                    first_download_at__isnull=False,
                    staff_seconds__isnull=False,
                ),
                group,
            ).values_list("staff_seconds", "gap_uncertain_seconds", "gap_total_seconds")
        )
        counts.append(len(facts))
        if len(facts) < MIN_NOFOS:
            hours.append(None)
            gap_share.append(None)
            continue
        hours.append(round(median(staff for staff, _, _ in facts) / 3600, 1))
        uncertain = sum(u or 0 for _, u, _ in facts)
        total = sum(t or 0 for _, _, t in facts)
        gap_share.append(round(100 * uncertain / total) if total else None)
    return {"hours": hours, "nofos": counts, "gapSharePct": gap_share}


def import_error_rate_by_month(months, group="all"):
    """% of import attempts (new imports + reimports) that failed outright.
    Excludes attempts by Bloomworks/staging accounts."""
    results = []
    for start, end in months:
        attempts = for_opdiv(
            ImportAttempt.objects.filter(
                created_at__gte=start, created_at__lt=end
            ).filter(metrics_included=True),
            group,
            "metrics_group",
        )
        total = attempts.count()
        if not total:
            results.append(None)
            continue
        failed = attempts.exclude(error_code="").count()
        results.append(round(100 * failed / total, 1))
    return results


def avg_warnings_by_month(months, group="all"):
    """Average mammoth warning count across successful import attempts.
    Excludes attempts by Bloomworks/staging accounts."""
    results = []
    for start, end in months:
        avg = for_opdiv(
            ImportAttempt.objects.filter(
                created_at__gte=start, created_at__lt=end, error_code=""
            ).filter(metrics_included=True),
            group,
            "metrics_group",
        ).aggregate(avg=Avg("warning_count"))["avg"]
        results.append(round(avg, 2) if avg is not None else None)
    return results


def eligible_import_attempts(months, group="all"):
    """
    The import attempts the dashboard counts, over the same window and under the
    same filters as `import_error_rate_by_month()`. Anything reading individual
    attempts goes through here, so a drill-down can never show rows the chart
    above it didn't count.
    """
    start, end = months[0][0], months[-1][1]
    return for_opdiv(
        ImportAttempt.objects.filter(created_at__gte=start, created_at__lt=end).filter(
            metrics_included=True
        ),
        group,
        "metrics_group",
    )


def import_errors_by_code(months, group="all"):
    """
    One row per error code behind the blocking-import-error rate: how many
    attempts it accounts for, what share of all failures that is, and when it
    last happened. Most frequent first, which is the order you want when you're
    deciding what to fix.
    """
    failures = eligible_import_attempts(months, group).exclude(error_code="")
    total = failures.count()
    if not total:
        return []

    return [
        {
            "code": row["error_code"],
            "attempts": row["attempts"],
            "share_pct": round(100 * row["attempts"] / total, 1),
            "most_recent": row["most_recent"],
        }
        for row in failures.values("error_code")
        .annotate(attempts=Count("id"), most_recent=Max("created_at"))
        .order_by("-attempts", "error_code")
    ]


def recent_import_errors(months, group="all"):
    """The individual failures behind those counts, newest first."""
    return (
        eligible_import_attempts(months, group)
        .exclude(error_code="")
        .select_related("nofo")
        .order_by("-created_at", "-id")
    )


def eligible_word_downloads():
    """Word download attempts that count toward metrics (#1432).

    Excludes Bloomworks and staging accounts, like every other dashboard metric.
    Signed-out Readability Checker downloads have no group (metrics_included is
    null) and stay in: they are external usage, not unknown attribution.
    """
    return WordDownloadAttempt.objects.exclude(metrics_included=False)


def word_downloads_by_month(months, group="all", exclude_checker=False):
    """Successful Word downloads per month.

    None (shown as "No data") when nothing was recorded that month, since
    recording is off by default and missing rows don't establish zero usage.
    An OpDiv filter keeps only signed-in downloads by that group's users.
    Scoped reports exclude Readability Checker downloads because they are not
    attributable to a NOFO or OpDiv.
    """
    results = []
    for start, end in months:
        attempts = for_opdiv(
            eligible_word_downloads().filter(created_at__gte=start, created_at__lt=end),
            group,
            "metrics_group",
        )
        if exclude_checker:
            attempts = attempts.exclude(source="readability_checker")
        if not attempts.exists():
            results.append(None)
            continue
        results.append(attempts.filter(outcome="success").count())
    return results

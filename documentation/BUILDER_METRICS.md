# NOFO Builder usage & quality metrics

The metrics dashboard supports issue #865 and reports total users, monthly active
users, NOFOs created, time from import to first PDF download, blocking import
errors, and warnings per successful import. A recorded editing time card can be
switched on as well (see [Recorded editing time](#recorded-editing-time)).

For how to investigate findings, distinguish document help from product changes,
and propose priorities, see [quality review and triage](QUALITY_REVIEW_AND_TRIAGE.md).

## Opening the dashboard

Open `/nofos/metrics` on the environment's normal hostname.

The dashboard itself has no feature toggle or additional environment variable to
enable. Only the recorded editing time card has a switch (see
[Turning the card on and off](#turning-the-card-on-and-off)). Access
is controlled by the `nofos.view_builder_metrics` permission. Active superusers
have access automatically. Signed-in users with this permission see **Reports**
in the site Menu, which opens this dashboard.

Bloom users can select **All OpDivs** or an agency; the selected agency is
preserved in the URL, for example `/nofos/metrics?group=cdc`. A non-Bloom
metrics viewer is always limited to the group assigned to their account. Their
visible OpDiv control is locked, and a query string cannot change that scope.

Bloom metrics viewers can see all available OpDiv results. Other metrics viewers
can see only their own agency's results.

## Saved readability reporting

**Saved readability metrics** is a related report at
`/nofos/metrics/readability-scores`. It uses the same
`nofos.view_builder_metrics` permission and OpDiv rules as the dashboard. The
Menu's **Reports** link opens the dashboard; from there, open **Saved readability
metrics**.

The report shows only checkpoints saved in the current federal fiscal-year
reporting period, beginning October 1. It does not infer a fiscal year from a
NOFO opportunity number. It excludes Bloomworks and staging NOFOs. The summary
uses the latest saved checkpoint per NOFO in that period and shows the count of
NOFOs with results plus typical word count, Flesch-Kincaid grade level, and
passive sentences. Monthly trend tables use the latest saved checkpoint per
NOFO/month, so repeated saves in a month do not overweight a NOFO.
The change shown for each NOFO compares its latest save with the immediately
preceding save, even if that save was in the prior fiscal year.

Select a row to open **Saved readability snapshots** for that NOFO. For a
reporting-capable viewer, the return link goes back to saved readability metrics
and, for a central viewer, preserves the selected OpDiv. A separate **View NOFO
in Builder** link appears only when the ordinary NOFO access rules permit it.

An editor can also open saved snapshots from the NOFO's own **Readability
metrics** panel without reporting permission. In that flow, the snapshot page
keeps **Back to NOFO** rather than linking to a report they cannot open. This is
a navigation choice, not an additional permission: it preserves the existing
editor path and avoids sending that editor to a 403 page.

As with the other reports, a non-Bloom metrics viewer sees a visible but locked
OpDiv control. A Bloom viewer can select All OpDivs or an agency. The report
filters saved checkpoints by the NOFO's current group; moving a NOFO changes the
reporting group for all of its checkpoints. The detailed preservation note on
the page explains this behavior.

Before-and-after local evidence with synthetic NOFOs is in the [#1442 review
record](review-evidence/1442/README.md).

## Seeing which import errors are behind the error rate

The "Blocking import errors" card links to **Review import errors**, at
`/nofos/metrics/import-errors`. It answers the question the chart cannot: whether
a rising error rate is one recurring, fixable problem or a scatter of unrelated
ones.

The page has two tables:

- **By error code** — every code behind the rate, most frequent first, with its
  attempt count, its share of all failures, and when it last happened. The "What
  the user saw" column is the error page's own heading, read from the catalog in
  `nofos/bloom_nofos/import_errors.py`; [IMPORT_ERROR_CODES.md](IMPORT_ERROR_CODES.md)
  has the full entry for each, including what to tell someone who reports it. A
  code with no catalog entry reads "Not in the error catalog" rather than showing
  an empty cell.
- **Recent failed attempts** — the individual failures, newest first, with the
  date, code, filename, OpDiv, and whether it was a new import or a re-import,
  50 per page. A NOFO is linked only when the viewer's own group access would let
  them open it; metrics access alone does not open other agencies' NOFOs.

It reads the same attempts, the same month window, and the same internal/staging
exclusions as the chart, so the two reconcile. The OpDiv filter works the same way
and is carried through the link, so arriving from `?group=cdc` keeps you on CDC.
Both pages share the filter markup (`nofos/includes/metrics_opdiv_filter.html`)
and its behavior: there is no Apply button, choosing an OpDiv updates both tables
in place and rewrites the URL to that group's first page, and a failed update
keeps the previous results. For the in-place update the page requests itself with
`X-Requested-With: fetch` and gets back only the tables
(`nofos/includes/builder_metrics_import_errors_results.html`), so they are rendered
by the same template as a full page load.

Filenames are as the user submitted them and may name a draft NOFO. The page is
behind the same `nofos.view_builder_metrics` permission as the dashboard.

Non-blocking formatting warnings have no equivalent page: `ImportAttempt` stores a
warning count, not the warning text, so there is nothing to list.

## Recorded editing time

The **Import → first PDF download: recorded editing time** card estimates how
much staff time goes into a NOFO in NOFO Builder, from the time it's imported to
the first time someone selects **Download PDF**. Each month shows the median for
NOFOs imported that month. A NOFO joins its import month's result only after its
first Download PDF, even if that happens in a later month. As more NOFOs reach
their first Download PDF, the count for recent import months can increase and
the typical editing-time value can move up or down. It was added in #1448, following the
[#1446 spike](review-evidence/1446/README.md). The card is hidden until an
administrator turns it on (see [Turning the card on and off](#turning-the-card-on-and-off)).

### How it's estimated

NOFO Builder doesn't track when someone is working. It records when someone saves
a change. The estimate is built from those saves:

- Saves by the same person less than 15 minutes apart count as continuous work.
- Each save also adds 5 minutes for the work that led to it.
- Gaps longer than 15 minutes are treated as a break, so only those 5 minutes
  count.
- Everyone's time is added together: two people working for the same hour count
  as 2 staff hours. The total can be more than the elapsed time when people work
  in parallel.

For example, one designer's saves on a NOFO:

```
9:00   9:04   9:09   9:13        9:45   9:50
 |------|------|------|           |------|
   4m     5m     4m      32m        5m
```

The short gaps count in full. The 32-minute gap counts as 5 minutes. If the
designer was in a meeting, that's about right; if they spent 30 minutes rewriting
a section before saving, 25 minutes of real work isn't counted.

Saves count from the import up to, but not including, the first Download PDF.

### What it doesn't capture

- Reading or reviewing without saving.
- Long stretches of editing between saves, beyond the 5 minutes credited.
- Work outside NOFO Builder, such as editing in Word, email or meetings.
- Preview PDFs: the end point is the first Download PDF, not counting downloads
  by Bloomworks and staging accounts.
- Copies of NOFOs, and Bloomworks and staging accounts. Accounts are judged by
  their group in the month they saved: someone who joins an OpDiv mid-month has
  that whole month counted, because NOFO Builder stores no group per save.

Real effort is usually higher than the number. Occasionally it's a little lower,
because short pauses between saves count as work.

### Reading the monthly table

Open **View monthly data** on the card:

| Column | Meaning |
| --- | --- |
| Value | The median recorded editing time for NOFOs imported that month. |
| NOFOs | How many NOFOs are behind the median: imported that month, with a first Download PDF. Fewer than 5 shows "No data", so a small group can't reveal one person's time. |
| Time from uncertain pauses between saves | Of all time between a person's consecutive saves, the share in pauses longer than 15 minutes and up to 60 minutes. This percentage uses full pause durations, not credited editing minutes. We cannot tell how much of each pause was active work, so only five minutes—not the full pause—counts toward the editing-time estimate. |

Use the last column as a warning sign: **a high share means the real figure is
probably noticeably higher** than the number. A low share doesn't prove the number
is close. Saves 90 minutes apart give 0% while most of that time is dropped, and
reading without saving never shows up. The only way to know how close it is: compare
it with how long people say a NOFO took them.

### Why it's based on saves

Tracking activity in the browser would also capture reading time, but it would
mean recording what each person does minute by minute, new storage, and code on
every editing page. The save-based estimate uses records NOFO Builder already
keeps, covers NOFOs from before the card existed, and stores only totals per NOFO,
never per-person times. Browser tracking can still be added later if the estimate
turns out to miss too much.

This describes how long NOFOs take, not how individuals perform.

### How totals are stored and kept

Each NOFO's totals are stored on `MetricsNofo` (`staff_seconds`, `team_seconds`,
`contributors`, `source_events`, `gap_uncertain_seconds`, `gap_total_seconds`,
`active_method`), with the window they were built for (`totals_from`,
`totals_until`). They are recalculated under a lock on that row when:

- its import time or first Download PDF is set or moves earlier;
- a save made before its first Download PDF is recorded after the totals were
  calculated (for example from two overlapping requests);
- someone gets their first eligible activity in a month, which can make their
  earlier saves that month count;
- an operator runs `backfill_active_time` or `backfill_metrics_first_download`.

Live recalculation runs after the transaction that recorded the triggering event
commits, so it sees every event committed by then.

Like the dashboard's other metric facts, totals survive account and audit-history
deletion. `source_events` records how many audit events the stored window held, so
a recalculation can tell deleted records from a missed update; it always checks
the stored window, not the current one. When records were deleted, the stored
totals are kept, unless the window has moved (an earlier import or download), in
which case they're recalculated for the new window from what remains. The code is
in `nofos/nofos/metrics_active_time.py`.

### Turning the card on and off

The card and its glance tile are controlled by **Django admin → Constance →
Config → `BUILDER_METRICS_ACTIVE_TIME_ENABLED`**, off by default. Checking it shows
them to everyone who can open the metrics dashboard; unchecking it hides them on
the next page load. No deploy or restart is needed, and totals are calculated
either way.

**Rollout:**

1. After deploying, check the History index is complete
   (`python manage.py backfill_document_audit_index --check`). Do this first:
   totals are calculated from it.
2. If `backfill_metrics_first_download` hasn't been run in this environment yet
   (see [Time to first PDF download](#time-to-first-pdf-download-1448)), run it
   next: totals are calculated only for NOFOs with an import and first-download
   time. When it moves a time earlier, it recalculates that NOFO's totals the same
   way live capture does.
3. Run `python manage.py backfill_active_time --dry-run`, then without
   `--dry-run`. It fills NOFOs imported since September 2026 that have a first
   Download PDF and prints only aggregate results: outcomes, missed triggers
   (expected 0 once live capture is running), source loss, NOFOs with no eligible
   saves, invariant failures, median staff hours by OpDiv, and the counts and
   minutes of time between saves under 15, 15–60 and over 60 minutes. The dry run
   reads without locking metrics fact rows; the write run locks each row before
   saving updated totals. It stops if
   the History index is missing events, unless you pass
   `--allow-incomplete-index`.
4. Read the output. If the numbers look believable and the 15–60 minute share
   isn't high, turn the switch on. Optionally, compare with a few designers' own
   estimates of how long a recent NOFO took.
5. Rerun the command now and then to check invariants and coverage.

**Rollback:** uncheck the switch. Stored totals stay; nothing else changes.

Before and after screenshots: [review evidence for #1448](review-evidence/1448/README.md).

## Granting and removing access

Migration 0135 creates the **Metrics viewers** Django permission group. Add each
approved viewer to this group. This is separate from the user's OpDiv field;
keep their existing OpDiv assignment.

In **Django admin → Users**, open the user and find **Can view metrics** under
**Permissions**. Check it to grant access or uncheck it to remove membership in
**Metrics viewers**, then **Save**. The checkbox is also available when creating
a user in Django admin. It does not appear on the front-end team management page.
The checkbox represents this group membership; superuser access is automatic,
and the form flags any additional direct or other-group metrics grants.

As an alternative, an administrator with Django shell access can grant access
with the following code, replacing the example email with the intended user's:

```python
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group

user = get_user_model().objects.get(email="person@example.gov")
metrics_viewers = Group.objects.get(name="Metrics viewers")
user.groups.add(metrics_viewers)
```

To remove that group membership in the same shell session:

```python
user.groups.remove(metrics_viewers)
```

Removing membership does not revoke access granted separately through another
permission group, a direct permission, or superuser status. No application restart
is required; reload the page to check access.

## Initial production rollout

Follow the normal release and deployment process in [DEPLOYMENT.md](../DEPLOYMENT.md).

1. Confirm a current database backup is available.
2. Pause application writes while applying the historical baseline migrations.
   Migration 0137 captures existing history; migration 0139 attributes eligible
   history to OpDivs. These data migrations are intentionally irreversible.
3. Confirm migrations finish successfully before resuming writes. Apply pending
   migrations through the normal deployment process; do not rerun completed
   baselines to refresh the dashboard.
4. Grant access to the intended metrics viewers.
5. Verify that an authorized viewer can open the dashboard and that a user
   without permission cannot.
6. Select an OpDiv and verify that the charts and monthly tables update. Check
   that Print / Save as PDF includes the applied OpDiv and all monthly values.

The baseline uses records already in the environment. It cannot reconstruct
previously deleted records or former group membership. See the baseline sections
below for details.

## Sample data and ongoing operation

The metrics PRs do not install synthetic accounts, NOFOs, or metric values.
Screenshot examples used isolated local databases or substituted display values;
automated tests use test databases. Review screenshots can remain in the repository
without affecting deployed metrics.

Metrics are queried when the page loads or the filter changes. No scheduled
refresh job or manual seeding step is required.

Monthly data tables are collapsed by default. Print / Save as PDF expands them
automatically and restores their previous state afterward. Missing observations
display as **No data**, and the current month is marked as in progress.

## Historical metrics

The six metrics use durable facts rather than joins to currently existing users
and NOFOs. This addresses #873 under #865.

- `MetricsActor` records signup time and signup eligibility, keyed by a random
  UUID. Deleting the account clears its optional link; no name, email, original
  user ID, or audit payload is copied into the fact. This is a pseudonymous
  reference, not a claim that all aggregate activity is anonymous.
- `MetricsActivity` records one eligible actor/month/group, using the application's
  local timezone. Eligibility is the user's group when activity occurs. A later
  move into or out of Bloomworks/staging affects future activity only.
- `MetricsNofo` records the NOFO UUID, creation time, creation eligibility,
  import time, earliest live PDF timestamp and earliest Download PDF timestamp
  (see [Time to first PDF download](#time-to-first-pdf-download-1448)), and its
  recorded editing time totals (see [Recorded editing time](#recorded-editing-time)).
  It has no foreign key to the deletable NOFO.
- `ImportAttempt.metrics_included` freezes import-time user eligibility. Null
  means unknown, which is excluded from both import-quality calculations.

Total users is eligible signups, not the number of currently existing accounts.
Creation counts include subsequently deleted NOFOs. Distinct activity counts
survive account and audit-record deletion. First-PDF duration is grouped by
import month: a first download in a later month intentionally adds a contribution
to that earlier cohort. Reprints do not replace the first timestamp.

## Baseline and limits

Migration 0137 freezes available users, NOFOs, import attempts and audit events.
It uses current groups because historical group membership is unavailable. It
cannot restore deleted records or earlier unrecorded import failures/warnings.
This is a best-effort baseline, not a complete reconstruction. Unknown import
eligibility is not assumed to be external. Empty import-quality denominators
produce `None` (displayed as “No data”), not zero.

Run migrations with application writes paused during deployment so a creation or
group change cannot race the baseline. The baseline scans historical audit events
and may take time on a large database. Its data step is intentionally irreversible;
do not drop/rebuild facts to refresh a report. Validate backups before deployment.

Normal Django saves capture facts through signals. `bulk_create`, raw SQL, and
fixture loading bypass this capture and require an explicit historical import
procedure. Group updates need no special handling: already captured facts never
read current groups again. Facts are excluded from EasyAudit to avoid duplicating
history or retaining the actor/account link in audit payloads.

There is no scheduled expiration for metric facts. This is separate from log and
backup retention. Deliberate data corrections require a reviewed migration or
management procedure identifying affected facts and the reason; there is no
automatic reclassification or correction interface.

## Time to first PDF download (#1448)

The **Import → first PDF download: elapsed time** card shows, for NOFOs imported
each month, the median calendar time from import to the first time someone
selects **Download PDF**.

- **Start:** the NOFO's first `nofo_import` audit event, stored as
  `MetricsNofo.imported_at`. Copies of NOFOs (Duplicate, and the archived copy
  made for a successor) have no import event and are left out. Reimports don't
  move the start.
- **End:** the first live print that wasn't a Preview PDF, stored as
  `MetricsNofo.first_download_at`. The print audit event records which button
  was used: `mode` is `inline` for Preview PDF and `attachment` for Download
  PDF. A Preview PDF is unwatermarked only while `DOCRAPTOR_LIVE_MODE` is on, and
  never counts. Neither does a download by a Bloomworks or staging account, for
  example during support or QA: the end point is the first download by someone
  else. The account's current group decides, because NOFO Builder stores no group
  per download. A download whose account was deleted can't be checked and counts.
- **Older prints:** events recorded before the mode was stored have none. A
  live one counts as a download, since Download PDF is always live and a live
  preview needs the admin switch. This is a small approximation for history
  only.

Before #1448 the card used `first_live_at`, which counts any live print
(including a live Preview PDF) and starts copies' clocks too. That field is still
recorded. `python manage.py builder_metrics` prints both medians
(`median_hours_to_live_pdf` and `median_hours_to_first_download`) so the change
can be compared. Past months' values shift slightly as a result. Before and after
screenshots: [review evidence for #1448](review-evidence/1448/README.md).

### Rollout

The migration only adds the two empty fields; it doesn't read the audit log.
After deployment, fill them from existing audit events:

```bash
python manage.py backfill_metrics_first_download --dry-run
python manage.py backfill_metrics_first_download
```

The dry run reports how many import events and live prints it found, how many
prints had no recorded mode, how many live Preview PDFs and Bloomworks or staging
downloads it skipped, and how many NOFOs it would update. The command moves a time
earlier, so it's safe to run again: do so if prints were recorded while old and
new application instances overlapped during the deploy. Until it has run, months
before the deploy show "No data" on the card. New imports and downloads are
captured as they happen. When it moves a time earlier, it also recalculates that
NOFO's [recorded editing time](#recorded-editing-time) under the same lock as live
capture.

**Correcting Bloomworks and staging downloads.** Before these downloads were
excluded, one could be stored as a NOFO's first download. Run the command again
(dry run first) after deploying the exclusion. It moves a first-download time
*later* only when the stored time matches a Bloomworks or staging download in the
audit log: to that NOFO's first other download, recalculating its recorded editing
time, or, if there isn't one yet, to empty, clearing the editing-time totals built
for the old window. It rereads that NOFO's downloads under the same row lock that
live capture takes for every counted download, so a download recorded while the
command runs is used rather than cleared. Each NOFO is committed on its own, so a
download waits at most for that one NOFO's update, not for the rest of the run; if
the command stops partway, NOFOs already processed keep their changes and a rerun
finishes the rest. Any other stored time is kept, including one whose audit event
was deleted. The output reports how many NOFOs it replaced. Recent import months
on both cards can change as a result.

## OpDiv filtering (#886)

The dashboard defaults to All OpDivs and offers the nine agency groups from
`GROUP_CHOICES`, excluding Bloomworks and staging. Changing the dropdown updates all six
metrics in place and stores `?group=cdc` (for example) in the URL. Both HTML and
JSON responses require the existing metrics-viewer permission. Invalid/internal
group values are rejected. The applied group label appears only in print, with all monthly tables expanded.
Completion messages are available to screen readers without visible repetition.
The dropdown retains focus; only the latest request can update the report. Failed
requests display an error and reset the dropdown to the last successful group.

Signup facts retain the user's signup group; activity and import attempts retain
the user's group at the time; NOFO facts retain their creation group. These are
expected to match in the normal workflow. Activity is stored per actor/month/group,
while All OpDivs counts distinct actors per month, not the sum of group counts.
Rates, warning averages, and median durations are calculated over the selected
records, never by averaging agency aggregates.

Migrations 0138–0139 add indexed group fields and backfill from surviving eligible
users and NOFOs. Run with application writes paused, as for the earlier baseline.
This data step is irreversible. Missing attribution stays blank: eligible records
still contribute to All OpDivs, but not an individual agency. Therefore agency
counts can sum to less than the all-agency count for older history. Current groups
are a best-effort baseline, not a reconstruction of historical membership. Once
captured, group facts survive account/NOFO deletion and are not refreshed from
current records. No agency-transfer workflow or correction UI is introduced.

## Prepare for clearance usage

Bloom viewers with `nofos.view_builder_metrics` can open **Reports → Prepare
for clearance usage** at `/nofos/metrics/prepare-for-clearance-usage`. The page
keeps the dashboard’s OpDiv filter. For JSON, send `Accept: application/json`.
[Review the example screens](review-evidence/1544/usage/README.md).

- **Preparations** counts signed-in, authorized submissions to the standalone
  tool. A results page counts as ready even with warnings. Handled 4xx responses
  count as rejected, including a missing file. Handled 5xx responses count as
  service failures. Opening the form and viewing HTML do not count.
- **Word downloads** uses the same `prepare_clearance` rows as the
  [Word downloads report](#word-downloads-page). Returning a document counts
  as success. A retry, expired result or failed conversion counts as its own
  attempt. An author can prepare a copy without downloading it or download it
  several times. These are action counts. They cannot identify unique users
  or measure the percentage of preparations that led to downloads.
- **Weekly activity** covers the current week and eleven previous weeks in
  the application time zone. A dash indicates no retained observations for
  that stage. A zero means there were attempts and none succeeded.
- **Internal pilot (Bloom)** (`?group=bloom`) shows aggregate Bloom activity
  separately because the initial pilot requires a superuser. All OpDivs
  excludes Bloom and staging. Staging is never included in the pilot view.
  Returning from the pilot view opens the dashboard at All OpDivs.

### Enable or stop clearance recording

Apply the database migration before enabling preparation recording. In Django
admin under Constance, turn on `CLEARANCE_PREPARATION_RECORDING_ENABLED`
(default off) for submissions. Use `WORD_DOWNLOAD_ATTEMPT_RECORDING_ENABLED`
for downloads. Each switch applies on the next request. Turn either off to
stop recording its events. Neither changes access to the tool or the reports.

A preparation row stores only a local date, the account group and an outcome
besides its database key. It has no document identifier, filename, text, scores,
user identifier or report token. The rows are excluded from EasyAudit and have
no automatic expiration. Download rows follow the existing Word cleanup policy.
The two stages can cover different periods. Earlier `nofo_clearance` rows keep
their original attribution because a missing NOFO reference can also mean a
saved NOFO was deleted.

## Word download recording (#1432)

Builder can record one content-free row (`WordDownloadAttempt`) for each Word
(.docx) download attempt from five sources:

| Source | Where it starts |
|---|---|
| `nofo_export` | NOFO export page › **Download Word** |
| `nofo_clearance` | NOFO export page › **Download for Clearance** |
| `prepare_clearance` | Standalone Clearance results › **Download for Clearance** |
| `readability_panel` | NOFO edit page › readability metrics › **Download metrics as Word** |
| `readability_checker` | Readability Checker › **Download Word** |

Each row holds the source, outcome, HTTP status, duration, whether the person was
signed in, their group at download time (`metrics_group`, with `metrics_included`
false for Bloomworks and staging and empty for signed-out people), and the NOFO
when there is one. It holds no document text, readability values, filenames or
user IDs. Composer downloads use the same GrabzIt helper but are not recorded.

Outcomes: `success`, `export_disabled`, `missing_cookies`, `invalid_export_url`,
`host_mismatch`, `cookie_rejected`, `conversion_failed`, `invalid_docx`,
`results_expired`, `results_invalid` and `unknown`. The GrabzIt helpers in
`bloom_nofos/utils.py` and `download_report()` tag each response with its outcome;
the entry-point views record it through `nofos.word_download_metrics`. A failed
metrics write is logged without exception text and never affects the download.
Downloads that fail in the browser after the server returns the document, and
requests rejected before the view runs (sign-in, permission, CSRF), are not counted.

| Setting | Where | Default |
|---|---|---|
| `WORD_DOWNLOAD_ATTEMPT_RECORDING_ENABLED` | Constance switch in Django admin; the environment variable of the same name only sets its starting value | off |
| `WORD_DOWNLOAD_ATTEMPT_RETENTION_DAYS` | Environment variable | unset (no automatic expiration) |

**Rollout:** in Django admin › Constance › Config, turn on
`WORD_DOWNLOAD_ATTEMPT_RECORDING_ENABLED` and save. The next download records a
row; no restart or deploy is needed. **Rollback:** turn the switch off. Recording
stops on the next request and existing rows stay until the cleanup command
removes them. A value saved in admin takes precedence over the environment
variable.

Rows are excluded from EasyAudit (`DJANGO_EASY_AUDIT_UNREGISTERED_CLASSES_EXTRA`),
so no audit copy with user or request details outlives retention cleanup.

With a retention window set, delete older rows with
`python manage.py cleanup_word_download_attempts --dry-run`, then without
`--dry-run`.

### Word downloads page

Bloom metrics viewers open it from **Word downloads** in the link row under the
Usage & quality metrics title, or from **Review Word downloads** on the Word
downloads card in Monthly trends (successful downloads per month). Both links
and the page's **Back to usage & quality metrics** link keep the OpDiv filter.
The page is at `/nofos/metrics/word-downloads` and shows:

- download attempts, documents returned and failed downloads
- downloads by source, with success rate and median time
- what prevented a download, with every outcome code explained
- daily (30 days) and weekly (12 weeks) charts of returned and failed attempts
- recent attempts (50 per page), processing time and the GrabzIt failure rate
- whether Word export, the clearance export, the readability Word report and
  recording are on, and the retention window

Filters: source; OpDiv group (signed-in downloads by that OpDiv's users); and,
for the Readability Checker only, signed in vs. public. Checker downloads ignore
the OpDiv filter, but the page keeps the selected OpDiv in its back link, filter
form and pagination, so switching back to another source restores it. The
by-source table's selected row and the Checker signed-in/public counts use the
same filters as the totals above them. Bloomworks and staging
downloads are excluded from these totals, as on the dashboard. With All OpDivs
and either All sources or Prepare for clearance selected, a separate **Internal
clearance pilot** note shows recorded Bloom attempts and returns when present. Add
`Accept: application/json` for the same figures as JSON. This page and its
dashboard card are unavailable to non-Bloom metrics viewers. Screenshots:
[review evidence for #1432](review-evidence/1432/README.md).

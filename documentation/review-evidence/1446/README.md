# #1446 — Active staff time from import to first PDF download

Spike for [#1446](https://github.com/HHS/simpler-grants-pdf-builder/issues/1446),
December 1, 2026. Source baseline: `542a68a5ab902fe7e162f26e1c92ba989989cb3e`
(upstream `main`). Follows [#865](https://github.com/HHS/simpler-grants-pdf-builder/issues/865)
and [#839](https://github.com/HHS/simpler-grants-pdf-builder/issues/839). The current
dashboard is described in [BUILDER_METRICS.md](../../BUILDER_METRICS.md).

Method: source inspection, an experiment on invented data against Builder's real
audit tables in a local SQLite database, and a dashboard mockup captured from a
local Builder. No deployed environment, production database or real user data
was read. The experiment checks the estimator's mechanics, invariants and parameter
sensitivity. **It does not show how accurate the estimate is for real editors.** The
CDC pilot below is meant to answer that.

## Recommendation: go, in stages, starting with existing audit records

CDC asked how much staff time goes into a NOFO between import and the first
finished PDF. Builder can give a useful, cheap **save-based estimate** from the
audit events it already records, with no new tracking in the browser. It is not a
lower bound: it usually undercounts real effort, because unsaved work is invisible,
but it can also overcount a little, because joined gaps and the 5-minute credit per
save can include idle time (scenarios B, D and E below come out 1–7% high):

1. **Estimate staff time from saved changes** (option A below). Each save already
   records who saved and when. Saves close together form a working session. No new
   data is collected, history since September 2026 can be backfilled, and the
   query only reads one NOFO's indexed events.
2. **Fix the start and end points first.** The end point is the first time a user
   selects **Download PDF**, not a live **Preview PDF**. Builder can't tell those
   two apart today. The start point is the NOFO's import, which today also counts
   copies (see [What Builder records today](#what-builder-records-today)).
3. **Show the result to metrics viewers only after a CDC pilot** shows it's close
   enough to what designers report. Until then, a management command produces the
   numbers and the dashboard card stays behind a Constance switch that defaults to off.
4. **Don't build browser activity tracking yet** (option B). It would also capture
   reading time, but it adds a new kind of per-person monitoring, new storage and
   JavaScript on every editing page. Reconsider it only if the pilot shows that the
   saved-change estimate misses too much.

The main limitation must stay visible wherever the number appears: time spent
reading or reviewing without saving, and any work outside NOFO Builder (Word, email,
meetings), is not counted.

**How accurate this is for real editors is not yet known.** The synthetic
experiment only shows the method works as designed. There's a specific reason to
expect undercounting: Builder records a save when someone selects Save on a
subsection, not while they type. A designer who spends 25 minutes rewriting a
subsection and then saves is credited about 5 minutes for that stretch, because
the gap since their last save is longer than 15 minutes. Review-heavy NOFOs will
be undercounted the most. So the plan adds a cheap check before the estimate is
built (stage 0 in the [rollout plan](#rollout-plan)): measure how far apart real
saves are. If CDC's question is "how long does a NOFO take, including review", tell them
early that browser-based tracking may turn out to be necessary.

## Metric definition

| Term | Definition |
| --- | --- |
| Start | The NOFO's first `nofo_import` audit event. Copies (`duplicate_nofo`) have none and are left out. |
| End | The NOFO's first live PDF downloaded with **Download PDF**: a `nofo_print` event with `print_mode` live and request mode `attachment`. **Preview PDF** never counts, even while `DOCRAPTOR_LIVE_MODE` makes previews unwatermarked. |
| Elapsed time | End minus start, as today (calendar time, including nights, weekends and review waits). |
| Staff time (headline) | For each eligible person who saved something on the NOFO, the length of their working sessions inside the window, added together. Two people working for the same hour count as two staff hours. This answers "how much staff time". Shown on the dashboard as **recorded editing time** (see [proposed chart wording](#proposed-chart-wording)). |
| Team time (secondary) | Time when at least one eligible person was working. Overlaps count once. |
| Working session | A person's saves no more than **15 minutes** apart are joined. Each save also adds up to **5 minutes** for the work before it, so a single save isn't counted as zero time. Everything is clamped to the window. |
| Eligible people | Signed-in users outside the Bloomworks and staging groups, judged by their group **when they saved**, not their current group. This is the dashboard's existing rule: `MetricsActivity` already records an eligible user's group for each month they change a NOFO, and none for Bloomworks or staging, so a save counts only if its user has a row for that month. A later group move doesn't change earlier results. For history before those rows existed, the baseline migration used the groups available at the time ([BUILDER_METRICS.md](../../BUILDER_METRICS.md#historical-metrics)); the backfill reports how many saves rely on that fallback. |
| Events | Audit events owned by the NOFO through the History index (`DocumentAuditEvent`, `visible=True`): NOFO, section and subsection creates, updates and deletes, plus import, reimport and print events. |
| Dashboard value | Median per NOFO, grouped by import month, like the elapsed metric. |

**Correction to the issue's acceptance criterion.** "Active time never exceeds
elapsed time" holds for each person and for team time. It does **not** hold for
summed staff time: in scenario B, two people working in parallel add up to 4.2
staff hours inside a 2.2-hour window. Validation should check
`each person ≤ elapsed`, `team ≤ elapsed` and `team ≤ staff`.

## What Builder records today

Links are pinned to the baseline commit.

| Finding | Source | Consequence |
| --- | --- | --- |
| The dashboard's elapsed metric is the median of `first_live_at − created_at` per creation month. | [metrics.py `time_to_first_live_pdf_by_month`](https://github.com/HHS/simpler-grants-pdf-builder/blob/542a68a5ab902fe7e162f26e1c92ba989989cb3e/nofos/nofos/metrics.py#L118) | Staff time can use the same cohorts and filters so the two numbers line up. |
| `first_live_at` is the first `nofo_print` with `print_mode` `live`, whatever the request mode. | [metrics_signals.py `record_activity`](https://github.com/HHS/simpler-grants-pdf-builder/blob/542a68a5ab902fe7e162f26e1c92ba989989cb3e/nofos/nofos/metrics_signals.py#L69) | When an administrator turns on `DOCRAPTOR_LIVE_MODE`, a **Preview PDF** becomes live and can set `first_live_at`. The dashboard's definition already says "downloads", so the code and the definition disagree. |
| The print view knows the request mode (`inline` for Preview, `attachment` for Download) but doesn't record it in the audit event. | [views.py `PrintNofoAsPDFView`](https://github.com/HHS/simpler-grants-pdf-builder/blob/542a68a5ab902fe7e162f26e1c92ba989989cb3e/nofos/nofos/views.py#L2591), [utils.py `create_nofo_audit_event`](https://github.com/HHS/simpler-grants-pdf-builder/blob/542a68a5ab902fe7e162f26e1c92ba989989cb3e/nofos/nofos/utils.py#L25), [print_button.html](https://github.com/HHS/simpler-grants-pdf-builder/blob/542a68a5ab902fe7e162f26e1c92ba989989cb3e/nofos/bloom_nofos/templates/includes/print_button.html#L17) | The follow-up must add `mode` to the print event. Older events can't be split reliably. **Download PDF** always sends `is_test_pdf=false`, and a live preview needs the admin switch, so treating older live prints as downloads is a small, documented approximation. |
| A `MetricsNofo` row is created for every new `Nofo`, including copies and the archived copy made when a NOFO gets a successor. | [metrics_signals.py `record_nofo`](https://github.com/HHS/simpler-grants-pdf-builder/blob/542a68a5ab902fe7e162f26e1c92ba989989cb3e/nofos/nofos/metrics_signals.py#L41), [views.py `duplicate_nofo`](https://github.com/HHS/simpler-grants-pdf-builder/blob/542a68a5ab902fe7e162f26e1c92ba989989cb3e/nofos/nofos/views.py#L215) | Copies start with a full NOFO's content, so including them would understate the time to make a NOFO. Imports record a `nofo_import` event ([views.py](https://github.com/HHS/simpler-grants-pdf-builder/blob/542a68a5ab902fe7e162f26e1c92ba989989cb3e/nofos/nofos/views.py#L1171)) and copies don't, which tells them apart. Whether to also fix the elapsed metric's cohort is an open question below. |
| Every NOFO, section and subsection save is an easyaudit `CRUDEvent` with the user and a timestamp. `DocumentAuditEvent` maps each one to its NOFO, with an index on document and time. | [models.py `DocumentAuditEvent`](https://github.com/HHS/simpler-grants-pdf-builder/blob/542a68a5ab902fe7e162f26e1c92ba989989cb3e/nofos/nofos/models.py#L1901), [history_index.py](https://github.com/HHS/simpler-grants-pdf-builder/blob/542a68a5ab902fe7e162f26e1c92ba989989cb3e/nofos/nofos/history_index.py), [DOCUMENT_HISTORY.md](../../DOCUMENT_HISTORY.md) | Option A reads existing data and needs no new collection. The index is complete for an environment only after `backfill_document_audit_index` has run there; the follow-up must check that before backfilling. |
| Request events are off, and no editing page sends an activity signal. | [settings.py `DJANGO_EASY_AUDIT_WATCH_REQUEST_EVENTS = False`](https://github.com/HHS/simpler-grants-pdf-builder/blob/542a68a5ab902fe7e162f26e1c92ba989989cb3e/nofos/bloom_nofos/settings.py#L603) | Reading without saving leaves no trace. That is the main reason the estimate usually undercounts. |
| `visible=False` events are updates that touch only `updated`, `status`, `hidden`, `optional`, `conditional_questions` or `filename`. | [history_index.py `EXCLUDED_FIELDS`](https://github.com/HHS/simpler-grants-pdf-builder/blob/542a68a5ab902fe7e162f26e1c92ba989989cb3e/nofos/nofos/history_index.py#L26) | Filtering on `visible=True` uses the History page's partial index and leaves out bookkeeping saves. It also leaves out a status-only change, which is minor. |

### How the current elapsed chart is calculated

The "Import → first live PDF" chart shows, for each month, the median time in
hours from when a NOFO was created to when it was first printed in live mode,
for NOFOs created that month
([`time_to_first_live_pdf_by_month`](https://github.com/HHS/simpler-grants-pdf-builder/blob/542a68a5ab902fe7e162f26e1c92ba989989cb3e/nofos/nofos/metrics.py#L118)).
It uses two timestamps on each NOFO's `MetricsNofo` row.

**Start: `created_at`.** Set when the `Nofo` row is first saved
([`record_nofo`](https://github.com/HHS/simpler-grants-pdf-builder/blob/542a68a5ab902fe7e162f26e1c92ba989989cb3e/nofos/nofos/metrics_signals.py#L41)).
That happens on an import, and also when someone duplicates a NOFO or when the
archived copy is made for a successor. Copies start their own clock.

**End: `first_live_at`.** Set by
[`record_activity`](https://github.com/HHS/simpler-grants-pdf-builder/blob/542a68a5ab902fe7e162f26e1c92ba989989cb3e/nofos/nofos/metrics_signals.py#L69),
which runs on every audit event and keeps the earliest print event whose stored
fields are `action = "nofo_print"` and `print_mode = ["live"]`. The
[print view](https://github.com/HHS/simpler-grants-pdf-builder/blob/542a68a5ab902fe7e162f26e1c92ba989989cb3e/nofos/nofos/views.py#L2625)
decides `print_mode`:

```python
is_test_pdf = not config.DOCRAPTOR_LIVE_MODE                                # admin switch, default off
is_test_pdf = cast_to_boolean(request.GET.get("is_test_pdf", is_test_pdf))  # URL wins if present
```

The two [print buttons](https://github.com/HHS/simpler-grants-pdf-builder/blob/542a68a5ab902fe7e162f26e1c92ba989989cb3e/nofos/bloom_nofos/templates/includes/print_button.html)
send different requests:

| Button | Request | Recorded `print_mode` |
| --- | --- | --- |
| **Preview PDF** | `?mode=inline`, no `is_test_pdf` | `test` normally; **`live` while an admin has `DOCRAPTOR_LIVE_MODE` on** |
| **Download PDF** | `?mode=attachment&is_test_pdf=false` | always `live` |

The audit event
([`create_nofo_audit_event`](https://github.com/HHS/simpler-grants-pdf-builder/blob/542a68a5ab902fe7e162f26e1c92ba989989cb3e/nofos/nofos/utils.py#L25))
stores only `test` or `live`. It doesn't store whether the request was `inline`
(Preview) or `attachment` (Download).

What that means:

- **Most of the time the chart measures what it claims.** With the switch off, a
  preview is always `test`, so the only live prints are downloads.
- **While the switch is on, previews also count.** `DOCRAPTOR_LIVE_MODE` is a
  Constance setting in Django admin; its help text says watermarks return after
  5 minutes. If someone previews a NOFO during that window and it's the NOFO's
  earliest live print, the clock stops at the preview. The chart's definition
  says "the first time someone downloads a finished, non-watermarked PDF," so the
  code and the label disagree.
- **The audit log can't separate the two afterwards.** Both cases are stored
  identically, so the follow-up adds the request mode to the print event and uses
  only `attachment` prints from then on.
- A failed PDF generation doesn't count: the audit event is written only after
  the PDF is generated.
- The end point doesn't check who printed. A Bloomworks or staging user's live
  download sets `first_live_at` too; only the NOFO's own group at creation
  decides whether it's excluded.

In practice the preview case is probably rare, since it needs the admin switch on
and a preview to be a NOFO's first live print. It's still why the follow-up can't
reuse `first_live_at` as the staff-time end point.

## Options compared

| Option | What it counts | New data collected | History | Effort | Recommendation |
| --- | --- | --- | --- | --- | --- |
| **A. Sessions from saved changes** | Editing that produces saves | None; derived per-NOFO totals only | Yes, from September 2026 audit events | Two follow-up PRs: fix the start and end points, then a small pure function, a query, a command and a hidden card | **Do first** |
| B. Browser activity signal (page visible and recent input, sent every minute or so) | Editing and reading inside Builder | New per-person, per-minute activity rows | No, starts on release | Larger: endpoint, JavaScript on editing pages, table, retention, privacy review | Only if the pilot shows A misses too much |
| C. Turn on easyaudit request events | Every page request | Every request's URL, user and IP | No | Small to switch on, large in storage and privacy | No |
| D. Ask designers to log time | Whatever people remember to log | Self-reported sheets | No | Ongoing staff effort | Pilot validation only |

## Experiment on synthetic data

[active_time_experiment.py](active_time_experiment.py) creates invented users,
NOFOs and audit events in a new SQLite database. It reads them back through the
real `CRUDEvent` and `DocumentAuditEvent` tables and compares the estimate with
each person's known working sessions. The estimator checks the invariants on
every call.

| Scenario | What it shows |
| --- | --- |
| A | One designer: two sittings, a six-day review wait, then 45 minutes of fixes. |
| B | Two designers editing in parallel. |
| C | A 90-minute review with only three saves. |
| D | A Bloomworks helper also edits. Their time is excluded. |

After the scenarios are built, the designer moves to Bloomworks and the helper to CDC. Results are unchanged, which shows eligibility follows the group at the time of each save, not the current group.
| E | A live **Preview PDF** two days before the download. |
| F | A copy with no import event, so it has no start point. |

Results with a 15-minute idle gap and 5-minute lead-in:

| Scenario | Elapsed h | Known staff h | Estimated staff h | Known team h | Estimated team h | People | Current `first_live_at` |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| A | 169.8 | 4.25 | 4.20 | 4.25 | 4.20 | 1 | same |
| B | 2.2 | 4.00 | 4.23 | 2.17 | 2.25 | 2 | same |
| C | 1.5 | 1.50 | 0.28 | 1.50 | 0.28 | 1 | same |
| D | 24.5 | 1.50 | 1.52 | 1.50 | 1.52 | 1 | same |
| E | 52.7 | 1.67 | 1.78 | 1.67 | 1.78 | 1 | 1.1 h (preview) |
| F | excluded | | | | | | |

Estimated divided by known staff hours, by idle gap and lead-in (minutes):

| Scenario | 5, 0 | 5, 5 | 10, 0 | 10, 5 | 15, 0 | 15, 5 | 30, 0 | 30, 5 | 60, 0 | 60, 5 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| A | 0.51 | 0.86 | 0.95 | 0.99 | 0.95 | 0.99 | 0.95 | 0.99 | 0.95 | 0.99 |
| B | 0.80 | 0.99 | 0.97 | 1.02 | 1.04 | 1.06 | 1.04 | 1.06 | 1.04 | 1.06 |
| C | 0.08 | 0.19 | 0.08 | 0.19 | 0.08 | 0.19 | 0.08 | 0.19 | 1.00 | 1.00 |
| D | 0.96 | 1.01 | 0.96 | 1.01 | 0.96 | 1.01 | 0.96 | 1.01 | 0.96 | 1.01 |
| E | 1.02 | 1.07 | 1.02 | 1.07 | 1.02 | 1.07 | 1.02 | 1.07 | 1.02 | 1.07 |
| Median | 0.80 | 0.99 | 0.96 | 1.01 | 0.96 | 1.01 | 0.96 | 1.01 | 1.00 | 1.01 |

What this shows:

- The query and the estimator work on Builder's real audit schema. All invariant
  checks passed. Scenario E shows that today's `first_live_at` can end 51 hours
  early because of a live preview, and the corrected end point doesn't.
- When people save every few minutes, 10–30 minute gaps with a 5-minute lead-in
  land within about 7% of the known time. A 5-minute gap breaks real sittings apart.
- Sparse saving is the real weakness (scenario C: 19% of the time captured). A
  60-minute gap recovers it here, but in real use it would also join lunch breaks
  and meetings. The same applies to long editing stretches before a save: the
  form edit itself leaves no trace until Save. How often designers read or edit
  for long stretches without saving can only be learned from real data, which is
  why the save-gap check and the pilot come before the dashboard.
- The values are invented, and the save intervals were chosen to fit the estimator.

## Dashboard mockup

Captured from a local Builder at the baseline commit, signed in as a synthetic
superuser (`viewer@example.com`) with invented metric facts from
[mockup_seed.py](mockup_seed.py). The clock was frozen at November 24, 2026 so
the latest month has values. [capture_mockup.js](capture_mockup.js) intercepts
the real `/nofos/metrics` page and adds one entry to the page's own metric list,
so the existing chart, table, tile and print code draws the proposed card. It
also renames the elapsed card to "Import → first PDF download: elapsed time" and
gives it the updated definition, so the pair reads together. Both cards use the
[proposed chart wording](#proposed-chart-wording). The page shows a "Mockup for
#1446" banner. Nothing was changed in Builder. First captured December 1, 2026;
recaptured December 2, 2026 with the proposed chart wording, from the same seeded
database and baseline commit. The invented recorded-editing-time values follow the
OpDiv filter: the seed gives CDC 7–9 NOFOs a month and HRSA and ACF 2 each, so
HRSA and ACF show "No data" under the 5-NOFO minimum.

| Capture | Caption |
| --- | --- |
| [Time cards](mockup-time-cards.png) | The elapsed card is renamed, and the new staff-time card sits next to it with its full definition. 1280 px wide, captured at 2×. |
| [Time cards, HRSA](mockup-time-cards-hrsa.png) | Filtered to HRSA. The elapsed card still shows values, because the existing card has no cohort minimum; recorded editing time shows "No data" in every month. 2×. |
| [Monthly table](mockup-monthly-table.png) | The new card with "View monthly data" open: the median, the number of NOFOs behind it, and the share of time between saves in 15–60 minute gaps. All OpDivs, 2×. |
| [Monthly table, HRSA](mockup-monthly-table-hrsa.png) | The same table filtered to HRSA: 2 NOFOs a month, so the median and gap share show "No data" while the NOFO count explains why. 2×. |
| [Glance tiles](mockup-kpi-row.png) | "Typical recorded editing time: 5.4 staff hrs" next to "Typical time to first PDF: 7.0 days". 2×. |
| [Full page](mockup-dashboard.png) | The whole dashboard at 1280 px, 1×. |
| [Phone width](mockup-dashboard-mobile.png) | iPhone 13 viewport, 1×. Cards stack. The definition is long but readable. |

Design notes for the follow-up:

- A seventh glance tile leaves one tile alone on the last row at desktop width.
  Either accept that or show recorded editing time under the elapsed value in the same tile.
  The mockup shows the simplest option.
- The definition is long because the caveat about what isn't counted must stay with the number.
  Keep the sentence about reading and outside work even if the rest is trimmed.
- Hide a month's value as "No data" when fewer than 5 NOFOs are in the selected
  cohort. A small OpDiv in a quiet month would otherwise show, in effect, one
  person's working time.

## Proposed chart wording

Metrics viewers need to know, from the card alone, what the number counts and
which way the real effort lies. The card is named after what it actually counts,
**recorded editing time**, instead of adding a qualifier such as "minimum". That
word was considered and dropped: next to "Typical" it reads like the smallest
value, and it isn't strictly true, because the 5-minute credit per save can add
a little time. The mockup uses this wording. Each sentence answers a question a
viewer would otherwise have to ask.

**New card**

- Title: **Import → first PDF download: recorded editing time**
- Unit: **median staff hours**
- Glance tile label: **Typical recorded editing time**
- Definition:

  > Staff time we can see from saved changes in NOFO Builder, from import to the
  > first Download PDF. Real effort is usually higher: reading, reviewing, long
  > stretches of editing between saves, and work outside NOFO Builder (such as
  > Word, email or meetings) aren't counted. Shows the median for NOFOs imported
  > that month. One person's saves less than 15 minutes apart count as continuous
  > work, and each save adds 5 minutes for the work before it, so short pauses can
  > also count. Everyone's time is added together, so two people working for an
  > hour count as 2 staff hours, and the total can exceed the elapsed time when
  > people work in parallel. Copies of NOFOs and internal and staging accounts are
  > excluded. Months with fewer than 5 NOFOs show “No data.” This describes
  > how long NOFOs take, not how individuals perform.

| Sentence | Why it's there |
| --- | --- |
| "Staff time we can see from saved changes … to the first Download PDF" | States what's measured, where it comes from, and the start and end, before any detail. |
| "Real effort is usually higher: … aren't counted" | The most important limitation, and which way the real number lies. Keep it if the definition is ever shortened. |
| "One person's saves less than 15 minutes apart …" | Explains how time is credited, gives the two values so it can be checked, and says it can include short pauses, so it isn't read as a strict minimum. |
| "Everyone's time is added together …" | Prevents comparing staff hours directly with calendar hours on the card next to it, and explains why recorded editing time can be higher than elapsed time. |
| "Copies … internal and staging accounts are excluded" | Explains why counts differ from "NOFOs created". |
| "fewer than 5 NOFOs show 'No data'" | Explains empty months for small OpDivs. |
| "not how individuals perform" | Sets expectations for agency viewers. |

**Monthly table** ("View monthly data") for the new card adds two columns to
Month and Value. Both follow the OpDiv filter.

| Column | What it shows | How to read it |
| --- | --- | --- |
| NOFOs | How many NOFOs are behind the month's median: imported that month, with a first Download PDF. Shown even when the median is hidden. | The sample size. It also explains a "No data" month (fewer than 5). |
| Time between saves in 15–60 min gaps | Of all the time between a person's consecutive saves on these NOFOs, the share that fell in gaps of 15 to 60 minutes. Measured by minutes, not by number of gaps, so a 55-minute gap weighs more than a 16-minute one. Hidden with the median. | A warning light for how much work the number may be missing. These gaps are counted as 5 minutes, so real work in them is dropped. **Lower is more trustworthy**: under about 15%, people save often and the number is probably close; around 30% or more, much of the work may be happening between saves and the real figure is probably noticeably higher. The cut-offs are rough until there's real data. |

**Existing elapsed card**, updated to share the new end point and cohort:

- Title: **Import → first PDF download: elapsed time**
- Definition:

  > The median calendar time from a NOFO's import to the first time someone
  > selects Download PDF, for NOFOs imported that month. Includes nights,
  > weekends and time waiting on review. It isn't directly comparable with
  > recorded editing time, which adds up several people's hours. Preview PDFs and
  > copies of NOFOs don't count.

The "How historical metrics are preserved" panel should add one sentence: recorded
editing time is available from September 2026 for NOFOs whose saves were recorded, and
NOFOs printed before the request mode was recorded treat any live print as a
download.

If the save-gap check or the pilot changes the 15-minute or 5-minute values,
update the definition in the same PR.

## Implementation plan (follow-up PRs)

Two PRs, with the save-gap check between them. Each needs its own issue under the
[contribution workflow](../../CONTRIBUTION_WORKFLOW.md); one implementation issue
covering both is also fine. PR A fixes the existing chart and starts recording
clean Download PDF events, whatever happens to recorded editing time. PR B depends
on the save-gap result.

### PR A: fix the start and end points

Something like `fix: measure time to first PDF from import to the first Download PDF`.
Small and low risk; can start now.

1. **Record the print request mode.** Add a `mode` field to `create_nofo_audit_event`
   (`["inline"]` or `["attachment"]`) and pass it from `PrintNofoAsPDFView`. This
   changes `nofos/nofos/utils.py` but not import behavior, so `IMPORT_RULES.md`
   needs no change. Say so in the PR.
2. **New `MetricsNofo` fields** (one migration, nullable): `imported_at` and
   `first_download_at`. A `nofo_import` event sets `imported_at`. The first live
   `attachment` print sets `first_download_at` with the same "keep the earliest"
   conditional update as `first_live_at`, which stays unchanged.
3. **Backfill** both fields from existing audit events for NOFOs since
   `METRICS_SINCE`. Older live prints have no `mode` and are treated as downloads;
   report how many.
4. **Elapsed card** moves to `imported_at → first_download_at`, for imported NOFOs
   only, with the [proposed title and definition](#proposed-chart-wording). This
   slightly changes historical values on the existing chart, so get agreement
   before it ships, and say so in the "How historical metrics are preserved" panel.
5. **Tests**: preview vs. download in live mode, copies excluded, earliest download
   kept, backfill. **Docs**: update [BUILDER_METRICS.md](../../BUILDER_METRICS.md)
   and add a `DECISIONS.md` entry for the new end point.

### Save-gap check (between PR A and PR B)

The one-off, aggregate-only query in [stage 0](#rollout-plan). Bloomworks can run
it in the production Django shell with no PR. Make it a small management-command
PR only if the team wants it reviewed and repeatable; it then needs a deploy
before it can run. Go on to PR B only if the result supports it.

### PR B: recorded editing time

Something like `feat: add recorded editing time from import to first PDF download`.
Ships with the card off.

1. **More `MetricsNofo` fields** (nullable): `staff_seconds`, `team_seconds`,
   `contributors` and `active_method` (for example `save-gaps-v1:15m:5m`, so a
   later parameter change can be told apart). No per-person values are stored.
2. **Estimator module** `nofos/nofos/metrics_active_time.py`: the pure interval
   functions from this experiment and the query, with the parameters as module
   constants.
3. **Capture at write time**, as `metrics_signals.py` already does: whenever PR A's
   `first_download_at` is set or moved earlier (an older download can arrive
   later, for example from a backfill), recompute the staff and team seconds for
   the new window. Do the end-point update and the totals write for a NOFO in one
   transaction, locking its `MetricsNofo` row, so concurrent prints can't leave
   totals calculated for a different end point. Each calculation is one indexed
   query over one NOFO's events.
4. **Management command** `backfill_active_time` with `--dry-run`. It first checks
   that the History index is complete, then fills facts for NOFOs imported since
   `METRICS_SINCE`. It prints only aggregate output: counts, medians by OpDiv,
   NOFOs with no eligible events, and invariant failures.
5. **Dashboard** behind a new Constance switch `BUILDER_METRICS_ACTIVE_TIME_ENABLED`
   (default off, help text explains the pilot): `staff_time_to_first_download_by_month`
   in `metrics.py`, `activeTimeHours` in the JSON payload, the card and tile as
   mocked with the [proposed wording](#proposed-chart-wording), and "No data"
   below the 5-NOFO cohort minimum. The monthly table adds the NOFO count and the
   15–60 minute gap share, both filter-aware, so the gap breakdown is visible on
   the page and not only in command output.
6. **Tests**: estimator invariants and edge cases (single save, clamping, overlaps,
   excluded groups, anonymous events, a user who changes groups later); capture at
   first download, including an older download moving the end point earlier;
   OpDiv filtering;
   the cohort minimum; the switch on and off without a restart; the command's dry run.
7. **Docs**: a section in [BUILDER_METRICS.md](../../BUILDER_METRICS.md) covering the
   definition, limits, switch, rollout and rollback, plus a `DECISIONS.md` entry for
   the chosen method.

Neither PR changes how editors work, so neither needs an
[editor task](../../EDITOR_TASKS.md) update.

## Validation plan

- **Save gaps** (stage 0): counts and total minutes of the gaps between a person's
  consecutive saves on a NOFO, before PR B is built. This is the earliest signal of how much
  editing the estimate will miss.
- **Invariants**, automated and in the command's report: for every NOFO, each
  person ≤ elapsed, team ≤ elapsed, team ≤ staff ≤ contributors × elapsed.
- **Reconciliation with elapsed time**: after PR A, both cards should cover the
  same NOFOs. Check that they use the same NOFO IDs, OpDiv classification and
  `imported_at` and `first_download_at` values, including the same treatment of
  older live prints with no recorded mode. Equal counts alone don't prove this.
  Report eligible-event coverage separately (see Coverage). Report the median
  ratio of team time to elapsed time as a sanity check (expected to be well
  under 1).
- **Coverage**: the share of cohort NOFOs with no eligible events (for example,
  only Bloomworks edits), reported, not hidden.
- **Sensitivity**: rerun the dry run with gaps of 10, 15 and 30 minutes. If the
  median changes by more than about 25% between 10 and 30, the parameter choice is
  driving the answer. Revise the definition before showing it.
- **Ground truth (CDC pilot)**: 3–5 CDC designers note start and stop times for
  each Builder sitting on the NOFOs they work on for 2–4 weeks, using a simple
  shared sheet. Compare per NOFO and report errors in both directions, since the
  estimate can be too low or too high. Proposed success: the median ratio of
  estimated to logged time is between 0.6 and 1.1, and the estimate is more than
  10% above the logged time for no more than 20% of NOFOs. Agree the thresholds
  with CDC before the pilot starts.

## Rollout plan

| Stage | What happens | Move on when | Stop or revise when |
| --- | --- | --- | --- |
| 0. Save-gap check (after PR A, before PR B) | Bloomworks runs a one-off, aggregate-only query in production on each person's consecutive saves on a NOFO, grouped into under 15 minutes, 15–60 minutes and over 60 minutes. It reports both the **number of gaps** and the **total minutes** in each group, because many quick saves can outnumber a few long editing stretches that hold most of the time. Gap minutes can include idle time; they aren't measured editing time. No names or NOFO titles leave the query. | Treat the result as a screening signal, not proof of coverage: a small share of gap **minutes** in the 15–60 minute group suggests the estimate sees most of the work | The 15–60 minute group holds a large share of gap minutes, or the numbers otherwise raise concerns: revisit the gap value, or discuss browser-based tracking with CDC before building |
| 1. Merge | PR A, then PR B, merged with the switch off. Capture starts for new prints. | CI green and the migrations applied in the normal deploy | — |
| 2. Dev checks | In the development environment: confirm the History index is backfilled, run `backfill_active_time --dry-run`, then for real. Check invariants, runtime and coverage. | No invariant failures; the command finishes in reasonable time | Invariant failures, or a large share of NOFOs with no events: fix before going further |
| 3. Production dry run | Bloomworks runs the dry run in production and shares only the aggregate output with CDC. | Numbers look plausible to CDC | CDC finds them implausible: revise parameters or stop |
| 4. CDC pilot | Backfill production, then run the 2–4 week time-log comparison. Switch still off. | Pilot thresholds met | Thresholds missed: revise (a different gap, or reconsider option B) or stop and record why in `DECISIONS.md` |
| 5. Expose | Turn on `BUILDER_METRICS_ACTIVE_TIME_ENABLED` in Constance. Metrics viewers see the card. | — | Rollback: turn the switch off. Captured facts stay; nothing else changes. |

Monitoring after stage 5: rerun the dry run monthly for invariants and coverage, and
watch for a jump in NOFOs with no events, which would mean an editing path stopped
writing audit events.

## Privacy and sensitivity

- Option A collects nothing new. It derives totals from audit events Builder
  already keeps.
- Only per-NOFO totals are stored, never per-person durations. The dashboard
  shows only medians across a cohort of at least 5 NOFOs.
- Say clearly, in the dashboard definition and in BUILDER_METRICS.md, that this
  measures how long NOFOs take, not how well individuals perform. Even so, check
  with the HHS privacy contact before stage 3, because time derived per person is
  sensitive whatever we intend.

## Open questions for product and CDC

- Is staff time (summed) the number CDC wants, or team time (wall clock)? This
  spike recommends staff time as the headline and team time in the monthly table.
- Should the elapsed card also switch to first download and imported-only NOFOs?
  That changes historical values slightly.
- Should Bloomworks help on a CDC NOFO count as CDC staff time? This plan excludes
  it, the same as the rest of the dashboard.
- Is reimporting a revised Word document real work to count? Here the reimport
  event counts as a save, but the Word editing before it doesn't.

## Files in this folder

| File | Purpose |
| --- | --- |
| [active_time_experiment.py](active_time_experiment.py) | The estimator prototype and the synthetic scenarios. Prints the tables above. |
| [mockup_seed.py](mockup_seed.py) | Seeds invented metric facts and a synthetic superuser for the mockup. |
| [capture_mockup.js](capture_mockup.js) | Adds the proposed card to the real page and captures the screenshots. |
| `mockup-*.png` | The screenshots listed above. |

## Reproduce

Tested with Python 3.14.6 and Playwright 1.63.0 (Chromium). From `nofos/`, with
dependencies installed (`poetry install`):

```bash
# Experiment (prints the tables above)
DATABASE_URL=sqlite:////tmp/active-time-1446.sqlite3 \
  poetry run python ../documentation/review-evidence/1446/active_time_experiment.py

# Mockup: seed, run Builder with the clock at Nov 24 2026, then capture
DATABASE_URL=sqlite:////tmp/mockup-1446.sqlite3 \
  poetry run python ../documentation/review-evidence/1446/mockup_seed.py   # prints a session id
DATABASE_URL=sqlite:////tmp/mockup-1446.sqlite3 poetry run python -c "
from freezegun import freeze_time; freeze_time('2026-11-24 12:00:00', tick=True).start()
import os; os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'bloom_nofos.settings')
from django.core.management import execute_from_command_line
execute_from_command_line(['manage.py', 'runserver', '127.0.0.1:8001', '--noreload'])" &
cd ../documentation/review-evidence/1446 && node capture_mockup.js <session id> .
```

Both scripts refuse to run unless `DATABASE_URL` names a new SQLite file **and**
Django resolves to that same file. Settings switch to PostgreSQL when `DB_HOST`,
`DB_NAME`, `DB_USER` and `AWS_REGION` are all set (including from
`bloom_nofos/.env`), so the scripts check the resolved database before connecting
and stop if it differs.

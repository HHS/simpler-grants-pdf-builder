# Decision Log

This file records significant architectural, product, and implementation decisions made on the NOFO Builder project. Entries are ordered newest-first.

Use this log for brief product and implementation decisions. Record substantial
architectural choices, alternatives and rationale in [ADRs](adr/README.md), using
the shared [ADR template](template.md), and link the record here when relevant.

---

## 2026-12-21 — Explain missing users in NOFO history

Deleting an account used to leave a blank cell in **See all updates**.
Reviewers need to distinguish a removed account from a change with no
recorded user. Reuse the retained account ID and deletion record when
available. This also covers older deletions without copying email addresses
into each document event. If the evidence is incomplete, show the applicable
[User label](DOCUMENT_HISTORY.md#user-attribution-in-nofo-history).

---

## 2026-12-09 — Focus the dashboard overview on the six metrics OpDivs review

**Context:** **This month at a glance** showed seven cards, including an
**Error rate** summary. OpDiv reviewers need the non-blocking **Warnings per
import** signal in the overview, but the Error rate tile duplicated the more
useful **Blocking import errors** monthly trend and its **Review import errors**
drill-down.

**Decision:**

- Remove only the **Error rate** card from the overview for every reports
  viewer, leaving five cards when recorded editing time is off (six when it is
  on).
- Keep **Warnings per import** in the overview.
- Keep the error-rate data, **Blocking import errors** monthly trend, and
  **Review import errors** page unchanged so viewers can investigate failures.

**Alternatives considered:** removing the error-rate calculation or import-errors
page (would remove the trend and investigation path needed to understand
blocking failures); removing Warnings per import instead (would hide the
non-blocking document-quality signal OpDiv reviewers need at a glance).

---

## 2026-12-08 — Leave Bloomworks and staging downloads out of the first-download end point

**Context:** Both "Import → first PDF download" cards end at
`MetricsNofo.first_download_at`. Bloomworks and staging NOFOs and saves were
already excluded, but a Download PDF by one of those accounts on an OpDiv NOFO
(for example during support or QA) still set the end point. That stopped both
clocks early, and because the earliest time is kept, a later OpDiv download
couldn't correct it.

**Decision:**

- Ignore a Download PDF by an account whose group is in `EXCLUDED_GROUPS`, in
  live capture and in `backfill_metrics_first_download`.
- Judge the account by its current group, because NOFO Builder stores no group
  per download. A download whose account was deleted can't be judged and counts.
- Let the backfill move a stored first download later only when the stored time
  matches an excluded download in the audit log: to the first other download, or
  to empty (clearing that NOFO's recorded editing time totals) when there isn't
  one. Any other stored time is kept, so deleted audit records lose nothing.
- Make live capture lock the NOFO's fact row for every counted download, and have
  the backfill reread that NOFO's downloads under the same lock before replacing
  or clearing, so a download recorded during the backfill is never lost. The
  backfill commits each NOFO separately, so that lock never outlasts one NOFO's
  update.

**Alternatives considered:** judging downloads by monthly `MetricsActivity`
eligibility, like saves (the account's group gives the same answer for live
capture, and matches how NOFOs and import attempts are already excluded);
clearing and rebuilding every first-download time (would lose times whose audit
events were deleted).

---

## 2026-12-02 — Estimate recorded editing time from saved changes

**Context:** #1446 asked how much hands-on staff time goes into a NOFO between
import and the first Download PDF. The spike recommended estimating it from audit
events NOFO Builder already records, rather than tracking activity in the browser.
Implemented in #1448 (PR B of two), after the end-point fix below.

**Decision:**

- Estimate staff time per NOFO from saves: one person's saves no more than 15
  minutes apart are joined, and each save adds 5 minutes for the work before it
  (`save-gaps-v1:15m:5m`). Saves count from import up to, not including, the
  first Download PDF, so live capture and the backfill see the same events.
- Store only per-NOFO totals on `MetricsNofo`, never per-person times. Show the
  median per import month, hidden below 5 NOFOs.
- Judge eligibility by month, using the existing `MetricsActivity` rows, and
  recalculate downloaded NOFOs when a user's first eligible activity in a month
  makes their earlier saves count.
- Keep stored totals when accounts or audit records are deleted, unless the
  window moves (an earlier import or download). Each NOFO stores the window its
  totals were built for, and live recalculation runs after the triggering
  transaction commits, so late or overlapping saves and imports are counted.
- Show the card behind `BUILDER_METRICS_ACTIVE_TIME_ENABLED` (off by default),
  with the share of time between saves in 15–60 minute gaps as a warning sign. No
  formal pilot; the card is turned on when the backfill output looks believable.

**Alternatives considered:** browser activity tracking (would capture reading
time, but is new per-person monitoring with new storage and code on every editing
page); turning on easyaudit request events (large storage and privacy cost);
designer time logs (ongoing effort; kept as an optional comparison only).

---

## 2026-12-02 — Measure time to first PDF from import to the first Download PDF

**Context:** The #1446 spike found that the dashboard's "Import → first live PDF"
card stopped the clock at any live print, including a Preview PDF while
`DOCRAPTOR_LIVE_MODE` is on, although its definition says downloads. Copies of
NOFOs also started their own clock. The print audit event didn't record which
button was used. Implemented in #1448 (PR A of two).

**Decision:**

- Record the request mode (`inline` or `attachment`) in each `nofo_print` audit
  event.
- Start at the NOFO's first `nofo_import` event (`MetricsNofo.imported_at`), so
  copies are left out.
- End at the first live print that wasn't a Preview PDF
  (`MetricsNofo.first_download_at`). Older prints with no recorded mode count as
  downloads when live.
- Fill history with an operator-run, repeatable management command, not a data
  migration, so deploys don't scan the audit log.
- Keep `first_live_at` and the old median, printed by `builder_metrics` for
  comparison.

**Alternatives considered:** keeping `first_live_at` and only rewording the card
(leaves previews and copies in); a data migration for the backfill (scans the
audit log during deploy and misses prints written while old and new instances
overlap).

---

## 2026-11-27 — Save applicant notes as note callouts

**Context:** #1349 (#1331) standardized imported note labels and gave note
paragraphs a restrained grey style, with no new component. A Builder feedback
review showed an HRSA NOFO using notes throughout to add caveats for specific
applicant groups. Those notes were either 1×1 tables, which became full callout
boxes and could split lists, or grey text that was easy to miss.

**Decision:**

- Save each standalone imported note as its own subsection, a callout with the
  new `callout_style` of `note` (#1437). Designers can add, edit and remove
  notes like other callouts.
- Show notes with a left rule and light tint in the OpDiv theme colour and a
  bold lead-in. Every OpDiv theme defines the three `--color--note-*` values,
  checked for contrast by a test.
- Extend IMPORT-080 to audience labels (`Note for applicants:`,
  `Note (…):`) and bare `Note:` label lines.
- Notes in list items, table cells or between items of one list stay ordinary
  paragraphs.
- Remove the grey `p.nofo-note` style. Legacy NOFOs are not rewritten: their
  notes show as ordinary paragraphs with the bold label until reimported.
- Keep a note on the same page as the content before it, so a table and its
  note stay together across subsections.
- Warn, without blocking, when a note has no label. Allow notes, but not box
  callouts, in introductory text.

**Alternatives considered:** restyling notes at render time without saving
them (keeps legacy NOFOs identical, but notes stay invisible in the editor); a
custom Word paragraph style (unrealistic for writers).

Tracked in [#1437](https://github.com/HHS/simpler-grants-pdf-builder/issues/1437).
See [design standards: notes](DESIGN_STANDARDS.md#notes) and
[evidence](review-evidence/1437/README.md).

---

## 2026-11-16 — Link the footer to the HHS Digital Accessibility Statement

**Context:** The "HHS policies and resources" footer row, added in #1343, is
modeled on the simpler.grants.gov footer, so its accessibility link was labeled
"Accessibility support" and went to the Grants.gov accessibility page. The
NOFO Builder and Readability Checker are HHS products, and the row's other links
already go to HHS pages.

**Decision:** Rename the link to "Accessibility statement" and point it to the
[HHS Digital Accessibility Statement](https://www.hhs.gov/accessibility/hhs-digital-accessibility-statement/index.html).
Footer policy links go to HHS-owned pages even where simpler.grants.gov links to
a Grants.gov equivalent.

Tracked in [#1376](https://github.com/HHS/simpler-grants-pdf-builder/issues/1376).
See [HHS footer identifier and link rows](UI_PATTERNS.md#hhs-footer-identifier-and-link-rows).

---

## 2026-11-15 — Serve the Readability Checker from one URL and retire the pilot permission

**Context:** The signed-in checker at `/nofos/readability-checker/` was added in
#1035 so approved pilot participants could use it while public uploads were off.
It ran the same code as `/readability-checker/`. The only user-facing difference
was Word comparison save, which already had its own permission and switch.

**Decision:**

- Serve the checker only from `/readability-checker/`. The old
  `/nofos/readability-checker/` and `/nofos/readability/` URLs permanently
  redirect (301) in one hop and never forward an upload.
- Control access with two Constance switches. The public switch opens the checker
  to everyone; the signed-in switch keeps it open to any signed-in Builder user
  while the public switch is off. Remove the per-user pilot permission and group.
- Show Word comparison save to signed-in users with the comparison permission.
  Its wording is unchanged: the saver is stored but not displayed anywhere.
- Record usage as `authenticated` (signed in) or `public` (not signed in). Keep
  `unknown` only for historical rows.
- Add the Builder header's account item (Login link or signed-in email) to the
  checker header, hidden when printing.
- Keep the WAF upload limit at 30 POSTs per IP per 5 minutes; it now also covers
  signed-in uploads.

Tracked in [#1367](https://github.com/HHS/simpler-grants-pdf-builder/issues/1367).
See [signed-in Readability Checker access](readability/AUTHENTICATED_PDF_READABILITY_PILOT.md).

---

## 2026-11-14 — Use the same upload formats on both Readability Checker routes

**Context:** The public Readability Checker accepted PDFs, and the signed-in
checker also accepted Word documents. People checking readability should be able
to use the same supported document formats on either route.

**Decision:** Accept one PDF or unlocked Word (`.docx`) document on either
route. Use the same validation, format-specific size limits, analysis, and report
for both. Keep separate availability and usage-recording settings for the two
routes. The signed-in route requires checker permission, and saving a Word
comparison requires a separate permission on that route. The public route has
its own firewall controls. Track public enablement in [#968](https://github.com/HHS/simpler-grants-pdf-builder/issues/968).

Implemented in [#1358](https://github.com/HHS/simpler-grants-pdf-builder/pull/1358).
See the [Readability Checker guide](readability/PDF_READABILITY_PILOT.md#word-uploads-1111)
and the [signed-out dev Word test](https://github.com/HHS/simpler-grants-pdf-builder/issues/971#issuecomment-6886105867).

---

## 2026-11-13 — Remove the Beta tag from the readability metrics panel

**Context:** The readability metrics accordion on the NOFO edit page showed a
gold **Beta** tag beside its heading. The tag marked the panel as experimental
while the metrics and their targets were provisional. The FY27 NOFO Content and
Clearance Guidance is now published, and the panel's metrics and targets follow
it, so the tag no longer tells editors anything useful and adds noise to the
edit page.

**Decision:** Remove the **Beta** tag from the readability panel heading and
from the description in
[`READABILITY_METRICS.md`](readability/READABILITY_METRICS.md#edit-screen-panel).
The feature flag (`HHS_NOFO_METRICS_ENABLED`) is unchanged: environments that
have not enabled readability metrics still do not show the panel. The **Beta**
tag on the NOFO compare page is a separate feature and is unchanged.

---

## 2026-11-13 — Say "current NOFO" rather than "version" in readability copy

**Context:** Readability copy described the same idea three ways. The panel
status line says "Calculated for the current NOFO", but the panel intro, the
automatic-save alert, the history page and the Builder metrics page said
"Each action saves once per NOFO version" (or "per version"), snapshots matching
the NOFO were tagged **Current version**, and the re-import message said "compare
this version with earlier ones." Editors do not see NOFO versions anywhere else
in Builder, so "version" reads as a feature they cannot find. This supersedes
the 2026-09 choice of "current version" for the status line, which the panel
had already moved away from.

**Decision:** Use "current NOFO" for the NOFO as it is now, in every
editor-facing readability string:

- "Each action saves once for the current NOFO." (panel intro, automatic-save
  alert, history page, Builder metrics page)
- The **Current version** tag on saved snapshots and in the history table
  becomes **Current NOFO**.
- Re-import: "...so you can compare the current NOFO with earlier snapshots."
- Save conflict: "The NOFO changed while saving. Save again to check the
  current NOFO."

"Version" is kept where it names the metrics package rather than the NOFO
(**Calculation version**, "Metrics v…"). `revision` stays an internal field and
API name that editors do not read.

---

## 2026-11-13 — Remove the readability panel's Recalculate button

**Context:** On the NOFO edit page, the readability metrics panel calculates
automatically each time it is opened. After a successful calculation, the
**Calculate metrics** button turned into an outlined **Recalculate** button.
Recalculating could only return the same numbers: the panel shows the NOFO as
it was when the page loaded, saving any edit reloads the edit page, and
**Save these results** already rechecks the NOFO and recalculates before
saving if it has changed. The button added a control with no useful effect next
to the panel's real action, Save these results.

**Decision:** Remove the Calculate metrics/Recalculate button. Opening the
panel remains the way to calculate. Keep one manual control for the case where
it matters: a **Try again** button appears beside the error only when a
calculation fails, and is hidden again once a calculation succeeds. Closing and
reopening the panel also still calculates again. The panel's in-progress lock
moves from the button's `disabled` state to a `calculating` flag, so reopening
the panel during a calculation still does not start a second request.

Copy that told editors to "Recalculate" now points to the action that exists:
the save-conflict message reads "The NOFO changed while saving. Save again to
check the current NOFO.", and the save error no longer says "Recalculate and
try again." [`EDITOR_TASKS.md`](EDITOR_TASKS.md#task-readability-save) and
[`READABILITY_METRICS.md`](readability/READABILITY_METRICS.md#edit-screen-panel)
describe the new behavior, and [`UI_PATTERNS.md`](UI_PATTERNS.md#automatic-calculation-in-a-disclosure-panel)
records it as a reusable pattern. Screenshots are in
[`review-evidence/readability-try-again/`](review-evidence/readability-try-again/README.md).

The retry button is hidden with the USWDS `display-none` utility class, not the
`hidden` attribute: `.usa-button` sets `display: inline-block`, which overrides
`hidden`, and the button rendered on every successful calculation during
review until this was changed.

Removing the button outright, with no retry control, was rejected. Reopening the
panel does retry, but nothing tells an editor that after an error, and the
timeout message ("The calculation took too long. Try again.") would have
pointed at a control that no longer existed.

---

## 2026-10-11 — State three HHS style guide points in the style guide

**Context:** The [style guide](STYLE_GUIDE.md#lists) says it generally follows
the HHS.gov Web Style Guide, and NOFO reviews rely on three HHS points that the
style guide didn't state: ending punctuation stays out of link text, a list
lead-in phrase ends with a colon while a complete introductory sentence ends
with a period, and "state" and "agency" are lowercase unless part of an official
name. Reviewers had to keep a separate copy of HHS text to cite them.

**Decision:** State the three points in the style guide's
[links](STYLE_GUIDE.md#links), [lists](STYLE_GUIDE.md#lists), and
[capitalization](STYLE_GUIDE.md#tables-labels-and-terms-capitalization)
sections, each linking to the HHS guide, and record them in "Changes from the
source edition." The links examples now put the period after the link, matching
the new guidance. Where HHS and the style guide differ, such as periods on list
items, the style guide still applies.

---

## 2026-10-11 — Remove the FAQ entry on indenting text with blockquotes

**Context:** The [FAQ](NOFO_BUILDER_FAQ.md#text-editor-and-markdown) answered
"How do I indent a paragraph or block of text?" by recommending a Markdown
blockquote (`>`) for attestation language and signature blocks. A blockquote
marks text as a quotation, not an indent: screen readers can announce "block
quote", and WCAG failure technique F43 names quote markup used only for
indentation as a failure of success criterion 1.3.1. The entry's example also
didn't render as shown: lines without `<br>` run together, and the row of
underscores for the applicant name renders as bold-italic text.

**Decision:** Remove the entry. NOFO Builder doesn't support manual indentation,
and the FAQ no longer suggests a workaround for it.

---

## 2026-10-11 — Remove the HRSA-specific H5 heading limit from the style guide

**Context:** The [style guide](STYLE_GUIDE.md#headings) said most NOFOs use H2
through H6 but HRSA NOFOs use only H2 through H5. That limit reflected an
earlier technology constraint, not a style or accessibility rule. HRSA NOFOs
built in NOFO Builder use H6 headings; HRSA-26-083, for example, uses them for
scoring sub-criteria.

**Decision:** All NOFOs use H2 through H6. The HRSA line is removed from the
Headings section, the bold-formatting guidance no longer says "for most NOFOs",
and the change is recorded in the style guide's "Changes from the source
edition" section.

The same change clarifies the line-break note on the
[design standards page](DESIGN_STANDARDS.md#line-breaks): the optional line break
is typed in the NOFO Builder subsection editor after any other edits to that
paragraph, not made while "reviewing the final PDF", which read as editing the
PDF itself.

---

## 2026-10-11 — Publish selected NOFO design standards as a Markdown page

**Context:** The HHS Office of Grants NOFO design and accessibility standards
include guidance that isn't in the [style guide](STYLE_GUIDE.md) or the
[FAQ](NOFO_BUILDER_FAQ.md), such as heading length, line breaks, download link
labels, and which tables don't need a caption. That guidance isn't publicly
available as text people and tools can link to.

**Decision:** Add [DESIGN_STANDARDS.md](DESIGN_STANDARDS.md) with selected
standards: heading length, decorative images and alt text, visual consistency,
line breaks, real list formatting, Grants.gov
capitalization, email links, download link labels (file size optional but
consistent), table labels and caption exemptions, splitting complex tables, and
a checklist to use before publishing. The page says it reproduces part of the
standards and isn't the official version, and points readers to their agency's
grants policy office and the official FY 2027 standards for how to comply. It
doesn't describe the standards as mandatory.

The page leaves out guidance aimed only at documents produced outside NOFO Builder
(spacing, line length, color contrast, Word styles, file naming and
compression), internal references, and help channels.

The [style guide's Tables section](STYLE_GUIDE.md#tables) is clarified: a
caption can be a descriptive heading directly above the table or a bold
"Table:" paragraph, as in TASK-TABLE-CAPTION. The source said captions were
required for all tables while also exempting tables a heading precedes. The
change is recorded in the style guide's new "Changes from the source edition"
section; the rest of the guide still matches its source edition.

---

## 2026-10-11 — Publish a NOFO Builder FAQ as a Markdown page

**Context:** Answers to common NOFO Builder questions (importing, Markdown,
tables, page breaks, endnotes, appendices, metadata, and status) were kept in
team help content that isn't publicly available. People and tools outside that
space had no public page to link to.

**Decision:** Add [NOFO_BUILDER_FAQ.md](NOFO_BUILDER_FAQ.md), adapted from that
help content as of October 9, 2026. The public page leaves out:

- account administration and password handling;
- help channels and request forms;
- agency workflow and clearance steps;
- onboarding plans and time estimates;
- AI tool prompts;
- links to pages that aren't public.

Where an answer repeats an [editor task](EDITOR_TASKS.md), the FAQ explains
briefly and links to the task instead of repeating its steps. Metadata guidance
follows the [style guide](STYLE_GUIDE.md): a subject sentence in the style
guide's format, and comma-separated keywords. The FAQ advises bold text instead
of headings deeper than H6, consistent with the note in TASK-HEADING-LEVEL.

---

## 2026-10-11 — Describe NOFO statuses by group and show the bold "Table:" caption format

**Context:** The editor tasks page listed every NOFO status value. Readers mainly
need to know what they can do: edit, re-import, or delete. Separately, the table
caption task didn't say how to write a caption when no heading describes a table,
even though the [style guide](STYLE_GUIDE.md#tables) calls for a bold caption in
the format "Table: Title of table." NOFO Builder already turns a paragraph that
starts with "Table: " directly above a table into the table's caption.

**Decision:** In [EDITOR_TASKS.md](EDITOR_TASKS.md#before-you-start-nofo-status),
group statuses into Draft, in progress or under review, and published or
cancelled, with what each group allows, instead of listing every value. In
TASK-TABLE-CAPTION, when no nearby heading describes the table, add a bold
caption directly above it, such as `**Table: Research plan details**`. A "Table:"
prefix stays optional when a nearby heading already describes the table.

---

## 2026-10-11 — Publish the SimplerNOFOs Style Guide as a Markdown page

**Context:** The SimplerNOFOs Style Guide was available as a Word document and a
published PDF, but not as text that people, tools, and agents can link to and
read in place. A NOFO PDF review skill in development kept a
private text snapshot of the guide. That snapshot can't ship in the skill's
installable package, so the skill had no public source to cite.

**Decision:** Add [STYLE_GUIDE.md](STYLE_GUIDE.md), a Markdown conversion of the
August 25, 2026 edition. The wording is unchanged. Headings, lists, and tables
were rebuilt from a plain-text extraction. The page records its source edition
and points to the published PDF on simplergrants.hhs.gov as authoritative if
the two differ. It also lists what the conversion couldn't carry over:
hyperlinks, screenshots, and some table layouts. Images are left out on purpose.
Most links were restored by looking up the referenced resources, so they may not
match the exact pages the source linked to. Downstream tools can link to a
pinned commit of this page instead of bundling a private copy.

**Not yet done:** nobody has compared the page or its restored links against the
published PDF, and four references are still plain text.

---

## 2026-10-08 — Block stale subsection saves and preserve the draft for explicit review

**Context:** A subsection form opened in another tab or by a teammate can save
older fields over a newer edit. The subsection editor previously used last-save
wins, with no warning or recovery step. Issue [#1075](https://github.com/HHS/simpler-grants-pdf-builder/issues/1075)
identifies this overwrite path; the reported incident's cause still requires
confirmation from audit history.

**Decision:** Use a server-side check with a signed hash of the subsection's
five saved editable fields and its identity. Compare and save while holding a
subsection row lock in one transaction. This needs no version-field migration
and detects changes to these fields even when another code path updates them.
Use a subsection-specific token so changes elsewhere in a NOFO do not cause
unnecessary conflicts.

On conflict, preserve the submitted fields beside the latest saved version.
**Review and combine changes** is primary because the user was trying to save
work; **Discard my changes and return** is secondary and explicitly describes
abandoning that draft. Review initializes the editor with the latest saved fields
and retains the unsaved reference. **Save combined version** is an explicit write
and repeats the conflict check. There is no automatic merge or second-click
bypass. The preserved draft lives in the response/review form, not a separate
database draft.

**Alternatives:** Browser tab warnings or focus checks can complement the server
check, but cannot guarantee protection across users or simultaneous saves. Edit
locks require presence state and expiry handling. A persisted version counter
would require a migration and consistent updates by every writer. History and
restore could help recover earlier losses, but are separate work.

**Rollout:** Deploy this first release outside 9 a.m.–5 p.m. Eastern Time. Forms
opened before deployment have no token and enter the same recovery flow without
silently accepting the save. If versions overlap, protection is complete only
after old instances drain.

See the [UI pattern](UI_PATTERNS.md#subsection-save-conflicts),
[deployment guidance](../DEPLOYMENT.md#subsection-conflict-protection-rollout), and
[before-and-after screenshots](review-evidence/subsection-conflicts-1075/README.md).

---

## 2026-10-05 — Show an automatic "Latest release" banner for 5 business days after each release

**Context:** The only way to find out what changed in NOFO Builder today is the
"Latest updates" link in the footer, which is easy to miss. When improvements
go unnoticed, users don't get their value, and we can't tell which changes
matter to them. Both of those matter as more teams start using NOFO Builder.
DEPLOYMENT.md already treats merging the release PR as "user-facing
communication", but nothing in the app tells users a release happened. The
team wanted a site-wide banner, like the one on design.va.gov, that links to
CHANGELOG.md and doesn't depend on someone remembering to turn it on and off.

**Decision:** Add a USWDS site alert (info, slim) directly below the site
header on every `base.html` page, including signed-out pages. Its link opens
CHANGELOG.md on GitHub in a new tab. The banner:

- turns on by itself, using the newest dated release heading in the deployed
  `CHANGELOG.md`;
- stays on through the 5th business day (weekdays that aren't US federal
  holidays, in Eastern time), so about one working week;
- restarts when a newer release comes out during the window;
- can't be dismissed, and is hidden when a page is printed;
- starts with **Latest release:**, followed by the version, the release date
  and a "See what's new" link; and
- can be turned off for everyone (`CHANGELOG_BANNER_ENABLED`) or given a
  different length from 0 to 30 business days
  (`CHANGELOG_BANNER_BUSINESS_DAYS`) in Constance, without a deploy. Only
  superusers can change these. OpDiv Admins can't open Django admin.

Details are in [CHANGELOG_BANNER.md](CHANGELOG_BANNER.md).

Alternatives considered:
- **Read the CHANGELOG.md bundled with the deployed app (chosen):** no network
  calls, scheduler or database writes. Because production deploys are manual,
  this is the only option that announces only what users can actually use.
- **Ask GitHub for the latest CHANGELOG.md:** it would announce releases that
  are merged but not deployed, and it adds a runtime dependency on GitHub and
  its rate limits.
- **Have a GitHub Action flip a flag when the release PR merges:** this needs
  deploy credentials in CI and has the same problem of announcing undeployed
  releases.
- **Only a manual on/off switch:** depends on someone remembering, which is
  the problem we're solving. The Constance switch is kept as an override.
- **Let users dismiss it:** rejected for now, so everyone sees each update.
  Dismissal would need a per-user "last seen version" field.

Known trade-offs:
- **Why 5 business days, not 10.** Since September 2026, releases have come
  out every 1–4 business days, and the default cadence in DEPLOYMENT.md is
  weekly. With a 10-day window that restarts on every release, the banner would
  never turn off. Five days matches the weekly cadence, so the banner turns off
  in any week without a release. While releases come out several times a week
  it will still be on most of the time. If that's a problem, options include
  only counting releases that have a **Features** section, or a cooldown
  between banners.
- The window counts from the release date in the heading, not the deploy date,
  so a late deploy gets a shorter window.
- `CHANGELOG.md` was removed from `.dockerignore` so the app can read it.
- Federal holidays are calculated in code. One-off closures aren't counted.
- We don't measure clicks yet. Showing that the banner works will need
  analytics or a tracked redirect link.

---

## 2026-10-03 — Also save a readability checkpoint on Download PDF, without asking users to label milestones

**Context:** Import and re-import checkpoints give each NOFO a baseline, but
the versions that matter most for showing improvement are the ones that were
actually produced. The team identified two moments in a NOFO's life where
readability results are most useful:

1. when the NOFO is sent to OMB for review; and
2. after OMB's edits are incorporated into the final NOFO.

Both moments involve producing a finished PDF with **Download PDF** (the
non-watermarked PDF). That is also what the usage metrics count as a NOFO's
first live PDF.

The team also raised a follow-on question: depending on how operating
divisions use the tool, a NOFO could collect many saved results, so how would
anyone tell which ones correspond to those two moments? The obvious answer is
to ask users to mark a save as "sent to OMB" or "final". But NOFO staff move
between several systems to get a NOFO approved and announced (for example
GrantSolutions and announcement services, as well as NOFO Builder). An extra
labeling step would add work, depend on people remembering it at the right
time, and produce gaps whenever they didn't.

The download also returns a file without reloading the page, so nothing can
confirm a save afterwards. The button sits in a tight segmented group (HTML /
Preview PDF / Download PDF).

**Decision:** Save a checkpoint after each successful **Download PDF**, using
the same rule as every other save: one checkpoint per NOFO version, so a
download saves only if the NOFO has changed since its version was last saved.
**Preview PDF** never saves. Record these with `trigger` `download`. Because a
PDF is downloaded at both milestones, both get a checkpoint without users doing
anything new.

Do not ask users to label checkpoints with lifecycle milestones. Identifying
which checkpoints line up with OMB review and the final version is an
admin and analysis task, not a user step. Each checkpoint already records what
is needed to do that:
- when it was saved;
- who saved it;
- what triggered it (`manual`, `import`, `reimport`, `download`); and
- the NOFO's status at save (for example **In review** or **Published**). This
  is stored but not yet shown in the interface.

Tell users about the save before they click, with one line under the button
group: "Downloading also saves a readability snapshot." It is tied to the
button with `aria-describedby`. After the next page load, the accordion
heading, panel notice and labels say **on PDF download**, as they do for
imports.

Alternatives considered:
- **A milestone label users pick when saving or downloading** ("sent to OMB",
  "final"): rejected for now, for the reasons above.
- **Renaming the button** "Download PDF and save metrics": too long for the
  segmented group, which already shortens labels on tablets.
- **A confirmation dialog on every download:** friction that people learn to
  click through.
- **An opt-out checkbox:** rejected because the save is wanted on every changed
  download.
- **A new checkpoint on every download, even when nothing changed:** duplicates
  with identical numbers; downloads themselves are already counted in the usage
  metrics.

Revisit if admins can't reliably match checkpoints to those two moments from
the saved time, trigger and status at save. Options then include showing status
at save on the history page, or an admin-only way to mark a checkpoint, either
of which keeps the work off NOFO staff.

---

## 2026-10-03 — Save a readability checkpoint automatically on import and re-import

**Context:** Readability checkpoints were saved only when an editor selected
**Save these results**. The team needs to see how readability improves over
time, and that depended on editors remembering to save a first checkpoint as a
baseline. Saving automatically
fixes that, but risks two kinds of confusion: users might not know a save
happened, and a closed accordion that said "Calculated" would imply Builder
calculates in the background, when calculation otherwise only happens when
someone opens the panel.

**Decision:** Save a checkpoint automatically after a NOFO is first imported
and after each re-import, and nowhere else. Record what created each
checkpoint in a new `trigger` field (`manual`, `import`, `reimport`). The save
is best effort: a metrics failure is logged and never fails the import.

Make the closed accordion heading describe the latest **save**, not a
calculation, for example "Last saved Oct 3 automatically on import". That is
true whether or not anyone has opened the panel, so it does not change what
users should expect about when calculations run. Inside the panel, an info
notice explains the automatic save and says new snapshots are only saved when
the user selects **Save these results** or re-imports. Automatic checkpoints
are labeled in the snapshot list, history page and overview. The success
messages say a snapshot was saved: "View NOFO: *name*. Readability snapshot
saved." after a new import, and a longer sentence after a re-import. Neither
appears if the save failed.

Alternatives considered: a "Calculated and saved" heading (rejected because it
implies background calculation), saving on every document edit (rejected as
noisy and outside the user's control), and a longer new-import message,
"Readability metrics were saved automatically as a starting snapshot"
(rejected as a run-on next to the "View NOFO" link; the panel notice gives the
detail). See
`READABILITY_METRICS.md` § Automatic checkpoints on import and re-import.

---

## 2026-10-01 — Remove unused Login.gov sign-in and keep email/password sign-in

**Context:** NOFO Builder had a Login.gov sign-in option, but it was never
enabled for users. No deployed environment set its key or `LOGIN_GOV_*`
settings, so the button never appeared. Its code was the only reason
`pyjwt` and `google-cloud-secret-manager` (used to fetch the Login.gov
private key) were installed. Together with the Google Cloud and gRPC packages
that Secret Manager pulls in, they added 12 packages to the production image
and to the Anchore scan surface, including a recent PyJWT finding. There is no
near-term plan to adopt Login.gov.

**Decision:** Remove Login.gov sign-in: the client, login and callback views
and URLs, settings and key loading, the Google Secret Manager helper, the
sign-in button, the README setup section and the related tests. Drop `pyjwt`
and `google-cloud-secret-manager`. NOFO Builder no longer uses Google Cloud for
anything.

Keep email/password sign-in exactly as it was. The authentication backend keeps
its `users.auth.backend.LoginGovBackend` path even though it now only handles
passwords: Django stores that path in each session, and renaming it would sign
out every active user. Keep the `BloomUser.login_gov_user_id` column, with no
migration, so a future identity-provider integration can reuse it.

If Login.gov or another single sign-on provider is adopted later, add it as new
work rather than restoring this code, which was never used in production.

---

## 2026-10-01 — Auto-size "Point value" columns in scoring tables

**2026-11-14 amendment (#1138):** Also style recognizable points columns at
render time, without a marker, so NOFOs imported before October 1 and tables
pasted into the editor stop wrapping "10 points". Import still writes the marker,
and the same header and cell checks, long-text fallback and span guard apply. A
`w-*` class still wins. Because an unmarked header is now detected, removing the
marker no longer opts out; users add `{: .col--wrap }` instead. Columns whose
header matches but have no point values are left alone. The original decision
follows.

**Context:** Merit review scoring tables usually end with a narrow **Point value**
or **Points** column. That column had no width rule, so short cells like
"10 points" wrapped onto two lines in the PDF. The column's width also changed
with the table's size: in a full-width `table--large` table it was even
narrower, and cells still wrapped. Users had to fix each table by hand or turn
on full-width tables for the whole section (#1007).

**Decision:** On import and re-import, a column whose header reads like
"Point value" / "Points", and whose body cells are all short point values
("10 points", "5", "Up to 5 points"), gets a `{: .col--points }` marker on its
header in the Markdown. At render time, `add_class_to_points_columns()` copies
the class to the column's body cells. The CSS sets `width: 1%` on the column and
`white-space: nowrap` on its body cells, so the column shrinks to fit its widest
cell and the description column gets the rest. The header can still wrap.

We chose fit-to-content over a fixed percentage (for example `w-20`) because a
fixed percentage gives a different width in each table size.

We chose to detect on import, not on every render, so existing NOFOs don't
change: they have no marker, and rendering never adds one. Because the marker
is in the Markdown, users control it in the editor like the existing `w-*`
width classes. They can remove it, or replace it with a `w-*` class, which wins
if both are present. Rendering also drops the class if a body cell is later
edited to hold longer text, so `nowrap` can't push a table past the page edge.
Tables with `colspan`/`rowspan` are skipped. Only "Point(s)" headers are
matched. See [TABLES.md](TABLES.md) and IMPORT-054 in
[IMPORT_RULES.md](IMPORT_RULES.md).

---

## 2026-09-25 — Always show a privacy notice on the PDF readability upload page

**2026-11-11 amendment (#1329):** #1035 had reduced the notice to a plain
paragraph after the file input, followed by a **How we handle your document**
disclosure. Show that paragraph as a slim informational alert (`role="note"`,
no heading) and move it and the disclosure back above the file input, so users
read the upload condition before choosing a file. The wording is unchanged and
the #968 limits below still apply. The original decision follows.

**Context:** The public `/readability-checker/` page invited users to upload a draft NOFO,
but its only data-handling text was a plain paragraph among several others above
the form. It named no privacy policy or support path, and the pilot runbook
forbids claiming pre-decisional use is safe before security/privacy approval.

**Decision:** Show one **Your file and your privacy** alert directly above the
file input, with no environment or approval-dependent variants. Invite draft or
published NOFOs, and ask users to follow their agency's rules for sharing
pre-decisional content. List only facts the code establishes (temporary
processing on HHS-operated systems, no outside service, nothing added to NOFO
Builder, no report history), link the HHS Privacy Policy, and reuse the
unavailable page's support path. Open both links in a new tab, with
screen-reader text saying so.

The notice does not state a data classification, approve pre-decisional use, or
promise deletion timing. Those remain #968 release gates.

---

## 2026-09-24 — Use a loose two-signal NOFO check for the PDF readability pilot

**2026-10-07 amendment (#1059):** A real Word print export drops agency metadata
and places agency details after cover and contents pages. Inspect at most five
opening pages and accept an agency name in page text as an alternative to agency
metadata. Count that agency signal once and retain the two-different-types
threshold. This is not an approval to enable the public route or to treat the
recognition gate as format or policy validation. The original decision follows.

**Context:** The unauthenticated `/readability-checker/` pilot needs modest protection
against use as a general-purpose PDF analyzer, but strict FY27 template or
semantic-heading recognition would reject legitimate HHS NOFOs, especially
ordinary agency variations and untagged PDFs. Document recognition is not a
determination of template compliance, accessibility, policy, or clearance.

**Decision:** Inspect descriptive PDF metadata and text extracted from the first
two pages for four distinct signals: an HHS agency or division in metadata, a
labeled opportunity number, a labeled Assistance Listing number, and a
Grants.gov reference. Allow analysis when any two signals are present. Count
each signal at most once, do not use the filename, and do not retain or expose
matched document content.

Keep recognition independent of the metrics package's tagged-PDF support check.
Untagged text-based PDFs may pass and receive the existing low-reliability
extraction warning. Treat PDFs with readable text on the inspected pages but
fewer than two signals as unsupported; treat PDFs without extractable text there as
indeterminate and direct the user toward OCR. Keep the threshold and bounded
page scope in application code so later evidence can tune this small policy
without building a document-classification platform.

The check intentionally favors recall over precision. It may admit unrelated
documents that contain two signals and may reject nonstandard NOFOs that do not.
A successful report must continue to say that it is an estimate, not approval.

---

## 2026-09-24 — Show the USWDS government website banner on every page

**Context:** NOFO Builder now has a public, unauthenticated PDF readability page
at `/readability-checker/`. People who reach it may never have used NOFO Builder and
have no other cue that it is a government service. simpler.grants.gov already
uses the standard USWDS government website banner ("An official website of the
United States government"), but NOFO Builder did not show it anywhere.

**Decision:** Add the standard USWDS banner above the header on every NOFO
Builder page. That includes the public readability page and the signed-in app
(NOFO Builder, NOFO Compare, and NOFO Composer), so the whole site signals it is
a government website in the conventional way. Use the unmodified USWDS markup,
kept in one shared include (`templates/includes/gov_banner.html`), and the flag
and icon images that already ship with our static copy of USWDS.

Keep the banner off NOFO document views and exports, which become the published
PDFs, and off Django admin. Hide it when the readability report is printed. The
banner's ".gov" guidance assumes NOFO Builder is served from a .gov domain.

---

## 2026-09-18 — Make endnote warnings copyable for sharing

**Context:** The broken-links warning already lets an editor copy its issue
summary and numbered list so the problems can be pasted into an email or other
message. The Review endnotes warning identifies similarly actionable problems,
including the affected subsection, but previously required editors to
reconstruct that information by hand before sharing it with someone else.

**Decision:** Add a "Copy endnote issues" button to the Review endnotes warning
and use the same clipboard structure as the broken-links warning: the issue
count and summary first, followed by a blank line and a numbered list containing
each issue's text and section or subsection location. Use endnote-specific
singular and plural summary text ("There is 1 endnote issue to review" / "There
are N endnote issues to review") so pasted content remains understandable
outside NOFO Builder.

Keep one shared warning-panel copy interaction rather than introducing separate
JavaScript for each warning. After a successful copy, briefly show "Copied!"
and then restore the label that belonged to the selected button, whether that
label was "Copy links" or "Copy endnote issues."

This changes only how existing endnote warnings are presented and shared. It
does not change endnote detection, import transforms, or the underlying issue
list.

---

## 2026-09-18 — Say "your current version" in the readability panel, and drop the snapshot sentence

**Context:** The intro paragraph in the Readability metrics accordion read:
"NOFO Builder saves metrics for the revision you have calculated. After editing
or reimporting the NOFO, calculate your metrics again for updated results. We
retain earlier snapshots, but only the most recent version appears in this
panel."

Two problems. First, "revision" is internal vocabulary. It is precise — a
revision is what the stored snapshot is keyed to — but the point the sentence
is trying to make to an editor is simply that the numbers reflect the NOFO as
it stands now, including an edit made a moment ago. An editor does not think in
revisions and has no interface anywhere else in the Builder that uses the word.

Second, the snapshot sentence describes real behavior — retention is
append-only and documented — but it is written for a feature that has not
shipped. Nothing in the interface lets an editor review an earlier snapshot, so
the sentence answers a question the product does not yet let anyone ask, and
the qualifier "but only the most recent version appears in this panel" reads as
an apology for a missing capability rather than as guidance.

**Decision:** Use "NOFO Builder saves metrics for your current version. After
editing or reimporting the NOFO, calculate your metrics again for updated
results." Remove the snapshot sentence from the panel entirely rather than
rewording it; restore a sentence about earlier results when reviewing them is
something an editor can actually do.

Apply the same vocabulary to the rest of the feature's interface, so the panel
does not say "current version" in one place and "revision" in another: the
status line shown after a successful calculation now reads "Calculated for your
current version." rather than "Calculated for the current revision."
`revision` stays as an internal field name, in the API response and the stored
snapshot, where no editor reads it.

This is a copy change only. Snapshots are still created, still append-only,
still retained, and still keyed to the NOFO revision; only the panel's
description of that behavior changes. `READABILITY_METRICS.md` § Stored
snapshots remains the record of what actually happens.

Two alternatives were considered and rejected. Wording the first sentence
around the calculation rather than the version — "These metrics reflect the
version you last calculated" — is strictly more accurate, because a NOFO edited
since the last calculation shows numbers for the previous version until it is
recalculated. It was rejected as the smaller gain: the second sentence already
tells the editor to recalculate after an edit, and leading with "last
calculated" puts the caveat ahead of the plain answer. Softening the snapshot
sentence instead of cutting it was rejected because any wording still commits
the panel to describing storage the editor cannot see.

---

## 2026-09-17 — Classify Google Docs and `about:blank` links outside broken internal links

**Context:** The broken-links warning panel on the edit page reported two kinds
of link that do not point anywhere inside the NOFO: Google Docs URLs and the
`about:blank` placeholder Word and Google Docs write when a hyperlink in the
source document has no destination. Google Docs URLs were already listed on the
Check external links page, so a designer saw the same link twice under two
different problem headings, one of which claimed a NOFO-internal problem that
did not exist. `about:blank` has no destination at all, so neither an internal
anchor check nor an HTTP status check says anything useful about it.

**Decision:** Reserve the broken-internal-link warning for links meant to
resolve within the NOFO — `#`-fragments, root-relative paths, `bookmark://`, and
`file://`. Treat Google Docs URLs as ordinary external links, checked and
counted once, on the external links page only. Report `about:blank` on that same
page as an invalid destination, shown as "no destination / not checked" and
never requested over HTTP, since it is a defect in the source `.docx` rather
than a link the Builder can resolve either way.

Treat every "no destination" link the same way, not just `about:blank`: an
empty or whitespace-only href, and an `<a>` with no href attribute, are the
same defect wearing different clothes, and a designer has no way to find one
otherwise. All of them are highlighted inline in the editor body as well,
because they are deliberately absent from the broken-links panel and the
highlight is the only thing that shows where they are. They share one
"Link with no destination" tooltip rather than naming a scheme: the editor's
sanitizer strips the href from both `about:blank` and `bookmark://` links, so
at the point the tooltip is applied the original scheme is no longer knowable,
and the previous "Broken bookmark link" wording was a guess that was wrong for
half the cases reaching it.

Destination-less anchors carrying no visible link text are not reported at all,
and neither is an href-less anchor carrying an `id`/`name`, which is a bookmark
target rather than a link. The alternative considered was listing every such
anchor for completeness; it was rejected because an anchor a reader cannot see
or click is an artifact, and a designer given its location has nothing to act
on. If these turn out to matter for diagnosing source documents, they belong in
an import diagnostic rather than in a warning aimed at designers.

See [#908](https://github.com/HHS/simpler-grants-pdf-builder/issues/908) and
[`IMPORT_RULES.md` § Related, But Out of Scope](IMPORT_RULES.md#related-but-out-of-scope).

---

## 2026-09-15 — Add sentences per paragraph as a supporting readability metric

**Context:** The four Tier 2 clearance metrics remain the primary measures in
the Readability metrics accordion. Supporting metrics can also help editors
understand why a primary measure, such as grade level, is outside its target.
Sentences per paragraph has a target in the Tier 1 drafting guidance and offers
that additional diagnostic context. Adding it creates a five-card layout, which
requires more deliberate responsive behavior than the previous four-card grid.
Characters per word was also identified as a possible supporting metric, but no
decision was made to display it.

**Decision:** Add sentences per paragraph as the fifth displayed metric, with
its target of 3 or lower and without a tier subtitle on the card. Continue to
exclude Flesch Reading Ease. Display all five cards in one row when the results
area is at least 52rem wide, two columns from 32rem (2–2–1), and one column below
32rem. Keep labels and target comparisons at least 1rem, allow text to wrap, and
align values and assessment labels across each row. This decision supersedes
the four-card-only presentation decision from September 14.

---

## 2026-09-14 — Display Tier 2 clearance metrics in the readability accordion

**Context:** The current NOFO clearance guidance requires four readability
metrics at Tier 2 submission: word count, words per sentence, Flesch-Kincaid
grade level, and passive sentences. Sentences per paragraph applies only to
Tier 1 drafting, and Flesch Reading Ease is not included in the current
guidance. The underlying NOFO readability metrics package can continue to
calculate and return its full metric set independently of what the Builder
interface presents.

**Decision:** Show only the four Tier 2 clearance metrics in the Readability
metrics accordion. Keep the other calculated values in the package response and
stored snapshots so the measurement contract does not change. Present the four
cards as a two-column grid on tablet and desktop screens, with the existing
single-column mobile layout. This keeps the interface focused on clearance
submission requirements and avoids an unbalanced five-card layout. Sentences
per paragraph can be reconsidered later if the accordion expands to include
Tier 1 drafting guidance.

---

## 2026-06-11 — Renamed "Download PDF (live)" button to "Download PDF"

**Context:** Users expressed confusion about what "live" meant in the "Download PDF (live)" button label. The term was originally used to distinguish the final, unwatermarked PDF from the watermarked "Preview PDF".

**Decision:** Simplified the label to "Download PDF". The distinction from Preview PDF is already clear from context. File changed: `nofos/bloom_nofos/templates/includes/print_button.html`

---

## 2026-05-21 — Backlog OpDiv Admin multi-group assignment

**Context:** A question was raised about whether OpDiv Admin users could be assigned to more than one OpDiv group (e.g., CDC DGHT and CDC DGHP). The two implementation paths identified were: (1) allowing users to belong to more than one group, or (2) introducing a parent-child group hierarchy — both considered complex. The Bloom group already provides all-or-nothing visibility across all users and NOFOs but offers no granular control.

**Decision:** Backlogged. The feature is not a hard requirement, the implementation complexity is high, and NOFO Builder is being sunset in favor of similar functionality on SGM. Not worth investing in at this time.

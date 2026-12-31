# UI patterns

Use this guide when adding or changing Builder screens. Start with an existing
component and its behavior before creating a new variation. This is a small,
incremental catalog of verified patterns, not an audit of every screen.

Before implementing UI, identify the closest existing screen and its shared
components, even when the pattern is not cataloged here. Reuse those components,
or explain in the PR why a different implementation is needed. Scope this check
to the UI being changed; it does not require an application-wide component audit.

For the existing **Check endnotes** panel, its messages and grouping rules, see
[Endnote warnings](ENDNOTE_WARNINGS.md). This uses the editor’s existing tab, alert,
disclosure, issue-list and shared-guidance components.

## Typography when an editor loads Bootstrap

The [local development guide](LOCAL_DEVELOPMENT.md#maintain-the-us-web-design-system-assets)
explains the bundled static assets and how to update them. This section covers
using those existing utilities consistently; it does not introduce a Sass or
frontend build requirement.

Builder uses Merriweather for page and section headings and Source Sans Pro for
body copy and alert headings. Some editors load Bootstrap for Martor after the
shared USWDS styles. Bootstrap's global heading rules can make bare `h2` elements
inherit the body font and reduce heading weights to 500, even when the correct
web fonts are successfully loaded.

For new headings on these pages, use the established USWDS utilities explicitly:

```html
<h1 class="font-heading-xl text-bold">Page title</h1>
<h2 class="font-heading-lg text-bold">Section heading</h2>
<h2 class="usa-alert__heading text-bold">Warning heading</h2>
```

Reuse an existing page's heading scale for the same role. Alert headings retain
USWDS's sans-serif styling; avoid applying the serif heading utility to them.
Do not solve an editor override by adding a second font family or changing the
shared stylesheet order without checking editor behavior and other pages.

Before publishing UI screenshots, compare the computed font family, size, and
weight with an existing Builder page that uses the same role. Confirm the actual
rendered web font, not just the requested CSS family, and check desktop and
narrow layouts. A page can load all its stylesheets and fonts yet still apply
the wrong heading rule. The [subsection conflict capture notes](review-evidence/subsection-conflicts-1075/README.md#typography-verification)
record a verified example of this failure and correction.

Explicit utilities prevent this known typography override on the elements using
them. The broader architectural fix would be isolating Bootstrap to the editor
or replacing its global stylesheet with only the editor dependencies. That needs
a separate change with visual and interaction checks for Martor tabs, toolbar,
preview, fullscreen behavior, and the other Bootstrap-dependent screens.

## Alert text and spacing

Follow the [USWDS alert component](https://designsystem.digital.gov/components/alerts/)
for alert headings and body text. Start the description directly below the
heading, using the component's built-in spacing. Do not insert an empty paragraph,
a `<br>`, or extra top margin to create a blank line before the description.

Apply `usa-alert__heading` to the heading and `usa-alert__text` to **each body
paragraph**, including additional paragraphs. This keeps the same compact spacing
in one-paragraph and multi-paragraph alerts. Let text wrap naturally; do not add
empty paragraphs or manual line breaks between body paragraphs.

```html
<div class="usa-alert usa-alert--info" role="note">
  <div class="usa-alert__body">
    <h2 class="usa-alert__heading">How to read these results</h2>
    <p class="usa-alert__text">Explain what the results mean.</p>
    <p class="usa-alert__text">Add any necessary context or next step.</p>
  </div>
</div>
```

Choose the heading level for the page's hierarchy and retain the alert's
sans-serif heading style. If a wrapper is needed for a script or identifier,
keep it neutral and put `usa-alert__text` on its paragraphs. Putting that class
only on a wrapper leaves ordinary child paragraphs with default margins, which
can introduce unintended blank-looking space.

The [Word/PDF readability report](../nofos/bloom_nofos/templates/pdf_readability.html)
uses this pattern for both its introductory and reliability alerts. When adding
or changing alerts, compare their heading-to-body and paragraph spacing at wide
and narrow widths, and check for page-specific typography overrides described
above.

In the NOFO edit page's publishing checks, use one alert heading and one
expandable list per warning panel. **Check links** uses short labels in its
list to distinguish broken internal links, links to blank paragraphs and email
link issues, in that order. Instructions for each type appear at most once
after the numbered list, inside the disclosure.
See the [link warning review](review-evidence/email-link-warnings/README.md).

## Form save feedback

**Design decision — October 29, 2026, reviewed in [#1249](https://github.com/HHS/simpler-grants-pdf-builder/pull/1249):**
choose feedback according to whether submission updates one step in place or
completes a form with a page reload/navigation.

### One step saved in place, without a page refresh

Use the shared **slim success alert** when a small form saves one part of the
current page without refreshing it. Its USWDS class is **usa-alert--slim**.

- Keep the message short, such as **Comparison saved.**, without a separate
  heading. Put it next to the relevant action/result, in normal document flow.
- Confirm success only after the server acknowledges the save. Nothing is saved
  merely because the user types. Never imply autosave for an explicit save action.
- Preserve entered values and keyboard focus while the action is incomplete.
  After a confirmed save, a completed step can replace its entry controls with
  the slim confirmation and an optional results link. Remove obsolete labels,
  helper text and expiry instructions along with the field and submit button.
  If the focused control is removed, move focus to the confirmation using
  preventScroll so the focus change does not scroll the page. Announce the
  confirmation through a polite live region. Do not reopen a processing modal,
  float the confirmation at the bottom or automatically dismiss it.
- Prevent concurrent submissions. Keep permission checks and validation on the
  server. For ambiguous connection failures, allow a safe retry without duplicate
  writes; do not announce failure as proof that nothing was saved.
- Use the success icon and explicit wording; color alone must not communicate
  the outcome.

The Readability Checker comparison form demonstrates this pattern. Its server
renders the shared [alerts.html](../nofos/bloom_nofos/templates/includes/alerts.html)
variant into the background response:

```django
{% include "includes/alerts.html" with messages=feedback_messages success_heading="Comparison saved" slim=True fragment=True only %}
```

The fragment flag omits initialization scripts; it leaves existing callers
unchanged. Do not queue a separate flash message for a later page.

### Form completion with a page refresh or navigation

Use the destination screen's established **regular, larger success alert**.
For example, NOFO editing uses the shared component with **stick_to_bottom=True**:
it appears at the bottom and dismisses after a few seconds. Reuse that behavior
where appropriate to the existing screen. Do not select the inline slim variant
merely because a normal form POST reloads the same URL.

A no-JavaScript fallback that reloads the page follows this completion pattern.
Its fixed alert cannot auto-dismiss without JavaScript; it remains visible in
that fallback. This decision does not change other forms automatically.

The external link checker uses the same bottom-of-screen confirmation as the
subsection editor after a destination save. If status checking is enabled, the
edited row shows **Checking…** until its result arrives or **Couldn’t check** if
the check fails. Other rows keep their results while the page remains usable.

### Section-option checkbox toggles

The **Configure section** page uses asynchronous checkboxes for options that
apply to an entire section, including full-width tables and compact Step 1
callout text. After the server confirms the change, insert a
`usa-alert--slim` alert directly after the **Section options** summary box and
return focus to the checkbox. The alert dismisses after four seconds. On an
error, restore the checkbox's previous state and show the corresponding error
alert in the same location.

Keep the endpoint's authorization and scope checks on the server. A control
that only appears for a particular section must also have no effect when a
request targets another section.

### Errors and verification

Use the shared field component's red inline validation message, preserve the
value, associate the error with the field and allow correction. Follow
[file-upload errors](#file-upload-errors) for upload-specific behavior. An
operational failure can use an error message with a recovery action. Clear stale
feedback when retrying; never show success for a rejected or unconfirmed save.

Verify saving, validation, server/network failure, timeout/retry, duplicate
prevention, focus, live announcements and progressive fallback. Check that other
forms retain their existing submission and completion behavior.

The NOFO readability panel already updates a small **Snapshot saved.** text live
status asynchronously; see
[readability_metrics_panel.html](../nofos/nofos/templates/nofos/includes/readability_metrics_panel.html)
and [nofo_readability_metrics.js](../nofos/bloom_nofos/static/js/nofos/nofo_readability_metrics.js).
It is an existing implementation. This comparison-form change does not migrate
that panel or other Builder forms.

### External link editor messages

Keep this copy with the save feedback pattern so future changes can compare
wording and placement across components. If a row is collapsed when its save
returns an error, its **Edit link** summary shows **Save error**. Opening the
row reveals the full message and the entered URL. The examples distinguish a save
failure from a status check failure because each calls for a different response.

| State | Text shown | Placement |
| --- | --- | --- |
| Destination saved | **Link updated** / “The destination URL was saved.” | Green success banner fixed to the bottom of the screen. |
| Empty destination or malformed URL | Browser-provided validation. In Chromium, an empty field shows “Please fill out this field.” | The browser focuses **Destination URL** and blocks submission. Exact wording varies by browser and language. |
| Destination rejected by Builder | “Enter a full external URL starting with https:// or http://.” | Inline error above **Destination URL**. |
| Missing or invalid link edit token | “Choose a link from the external links table.” | Inline save error when saving in place. |
| Subsection changed since the editor opened | “This subsection changed while you were editing. Review the current link before trying again.” | Inline save error when saving in place. |
| Link cannot be edited individually | “This link can’t be edited on its own here. Open the subsection to change it.” | Inline save error when saving in place. |
| Save could not be confirmed | “Couldn’t confirm the save. Please try again.” | Inline save error. The confirmation may have been lost after the server saved the change. |
| Saved destination is being checked | **Checking…** | Status cell for the edited row, when status checking is enabled. |
| Status check returns a result | HTTP status code, for example **200** or **404**. | Status cell for the edited row. |
| Status check could not finish | **Couldn’t check** | Status cell for the edited row. The destination was already saved. |

## File-upload errors

Use the shared [`file_input.html`](../nofos/bloom_nofos/templates/includes/file_input.html)
component for a file field's error state. NOFO Compare and the PDF checker are
examples of this pattern.

### What the user sees

- The label and file requirements remain visible.
- The field group has a red left border.
- A bold red `Error: …` message appears between the hint and file picker.
- The file picker has a red dashed border and remains available for correction.
- The submit action remains available so the user can choose another file and retry.

The screenshot below shows the PDF checker's missing-file state. Its blue outline
is keyboard focus on the error message, rather than part of the red error styling.

![PDF checker inline upload error](review-evidence/pdf-upload-errors-1038/inline-error.png)

### Implementation

Pass the user-facing error to the shared include instead of recreating its markup:

```django
{% include "includes/file_input.html" with id="pdf" label="Choose a PDF" hint=upload_hint accept=".pdf,application/pdf" error=error only %}
```

The component adds `usa-form-group--error`, the inline `usa-error-message`,
`aria-invalid="true"`, and an `aria-describedby` reference to the hint and error.
Use a stable, unique field ID. Preserve these associations when customizing a form.

For this server-rendered pattern, do not pass `required=True` if it would make
browser constraint validation intercept an empty submission with a native tooltip.
The server must still validate missing files, file counts, formats, and size;
removing the browser constraint does not make the upload optional.

For the PDF checker, JavaScript focuses the inline error using a temporary
`tabindex="-1"`. Missing-file submissions reach server validation without opening
the processing modal or disabling the submit button. Keep the same error usable
when JavaScript is unavailable.

Write an error that explains the problem and the next action, such as
“Choose one PDF file to analyze.” Avoid raw exceptions or technical diagnostics.
For a single file field, avoid repeating the same message in a separate alert.
A multi-field form may need an error summary linking to its invalid fields; that
pattern is outside this guide's current scope. Operational failures unrelated to
file correction may also need different feedback.

### Verify before shipping

1. Submit without a file: verify the inline error, invalid field association,
   and absence of a competing browser tooltip.
2. Upload a rejected file: verify a useful correction message and no normal result.
3. Use keyboard navigation: verify error focus and that the picker and submit
   action remain usable for retry.
4. Correct the file and resubmit: verify successful processing and cleared errors.
5. Check narrow screens and server validation with JavaScript unavailable.

Useful references:

- [PDF upload page](../nofos/bloom_nofos/templates/pdf_readability.html)
- [PDF interaction behavior](../nofos/bloom_nofos/static/js/pdf_readability.js)
- [PDF page tests](../nofos/bloom_nofos/tests_bloom_nofos/test_pdf_readability.py)
- [Readability Checker 429 responses](readability/READABILITY_CALCULATOR_READINESS.md#what-users-see-and-where-to-look), with screenshots and monitoring sources
- [Import error codes](IMPORT_ERROR_CODES.md), for blocking NOFO import messages

## Loading progress modals

Use the running-horse progress modal when an action blocks the user for several
seconds, such as Word export or PDF analysis. The Download Word modal in
[`docx_download_button_form.html`](../nofos/bloom_nofos/templates/includes/docx_download_button_form.html)
is the reference implementation; the PDF checker's analysis modal follows it.

For inline progress below an import or upload form, use
[`loading_horse.html`](../nofos/bloom_nofos/templates/includes/loading_horse.html)
instead.

### What the user sees

- A USWDS modal with no close button, a heading such as “Generating Word document…”,
  and a sentence explaining roughly how long it takes.
- The horse runs from the left edge of the track to the right, looping until
  the work finishes, with “Working…” centered below it.
- On success, the modal says the result is ready and closes itself after
  3 seconds. On failure, it shows an error and an OK button.

### Clearance preparation and download

On [Prepare for clearance](../nofos/nofos/templates/nofos/prepare_clearance.html),
selecting a file alone does not start processing. On submission with a file,
show the [inline horse](../nofos/bloom_nofos/templates/includes/loading_horse.html),
disable duplicate submissions and announce **Preparing your clearance copy…**
through the status region. Restore the button when users navigate back.
A missing file goes straight to the inline error.

On the results page, **Download for Clearance** opens the shared Word modal.
If conversion fails, **OK** returns users to the same results so they can
retry without uploading again. For a 410 response, show **Clearance results
expired**. After dismissing the dialog, users select **Prepare another NOFO**
and choose the file again. In dev, **View HTML** opens the review copy
without starting Word conversion. See the [progress and retry examples](review-evidence/1544/README.md).

### Expired readability downloads

When a prepared readability download expires, keep the existing Word download
dialog open. Use **Readability results expired** as the heading and tell users
how to get fresh results on the current surface:

- **Readability Checker:** Select **Analyze another document** and upload your
  file again. Then select **Download Word**.
- **NOFO Builder:** Close and reopen **Readability metrics** to refresh the
  results. Then select **Download metrics as Word**.

**OK** dismisses the dialog and returns users to the page. Use this variation
for an explicit expired-results response. Other conversion failures show the
generic retry message. Re-enable the download button on either outcome and
restore the generating heading when a new request starts.

### Implementation

Include the shared styles and use the track and horse classes:

```django
{% include "includes/document_progress_styles.html" %}
<div class="margin-top-2">
  <div class="docx-horse-track" id="my-progress-horse" aria-hidden="true">
    <img src="{% static 'img/loading-horse.gif' %}" alt="" class="docx-loading-horse">
  </div>
  <p class="margin-top-1 text-center" aria-hidden="true">Working…</p>
</div>
```

Don't render the track with `is-running` already set. Add `is-running` from
JavaScript at the moment the modal opens, so the horse starts from the left edge
every time, and remove it when the work ends or the page is restored with the
Back button (`pageshow` with `event.persisted`). If the result appears in
the same page, set `is-finished` so the horse glides to the right edge instead
of jumping. If `is-running` is in the markup, the animation starts on page
load and the horse appears mid-track when the modal opens.

The horse is decorative: keep `aria-hidden="true"` on the track and `alt=""`
on the image, and announce progress through a `role="status"` or `aria-live`
region instead.

### Verify before shipping

1. Trigger the action: verify the modal opens and the horse starts at the left edge.
2. Trigger it again after waiting on the page: verify the horse still starts at the left.
3. Let it finish: verify the success state and auto-close, or the error state and OK button.
4. Go Back after a full-page submit: verify the modal is closed and the button is enabled.
5. Check that a screen reader announces progress and not the image.

Useful references:

- [Word export modal](../nofos/bloom_nofos/templates/includes/docx_download_button_form.html)
  and [its behavior](../nofos/bloom_nofos/static/js/nofo_export_button.js)
- [Shared progress styles](../nofos/bloom_nofos/templates/includes/document_progress_styles.html)
- [PDF analysis modal](../nofos/bloom_nofos/templates/pdf_readability.html)

## Import recovery: buttons and strong navigation links

For import recovery, choose the control based on what activating it does. An
operation can run on the server or in JavaScript; JavaScript alone does not
make something a button action.

| User intent | Behavior | Control |
| --- | --- | --- |
| Import the selected file | Submits the upload form and starts processing | Submit button, styled with `usa-button` |
| Try the import again after an error | Opens the upload form so the user can select a corrected file | Navigation link, styled with `usa-link text-bold` |

### Implementation

Use a native submit button for starting the import:

```html
<button type="submit" class="usa-button">Import</button>
```

Use an anchor with a real destination for returning to the upload form:

```django
<a class="usa-link text-bold" href="{{ retry_url }}">{{ retry_label }}</a>
```

Keep the link label specific to its destination. "Try the import again" opens the
form; it does not resubmit the previous file. Preserve any destination-specific
label, such as "Change this NOFO’s status" when that is the required next step.
Do not use browser-history navigation: the relevant form should remain reachable
when the error page was opened in a new tab or after other navigation.

The reference is [`import_error.html`](../nofos/bloom_nofos/templates/import_error.html).
Its recovery steps begin with an H2. The retry link precedes a separated support
section rendered by
[`import_error_support.html`](../nofos/bloom_nofos/templates/includes/import_error_support.html),
with an H2, contact instructions, and the error code. This support layout is scoped
to import errors; see [Import error page layout](IMPORT_ERROR_CODES.md#import-error-page-layout).
For a clearance import error, **Try preparing for clearance again** returns
to the clearance upload form. Keep the catalog’s document-specific recovery
steps and support links. For a service failure, use the form’s error alert
and support link. Reserve file-field errors for problems users can fix by
choosing a file.

**Analyze another document** in the Readability Checker and **Prepare another
NOFO** in Clearance use the same strong navigation-link styling. See
[Standalone results pages and actions](#standalone-results-pages-and-actions).

### Verify before shipping

1. Follow the retry link: verify it opens the relevant form without starting an import.
2. Use keyboard navigation: verify visible focus and that Enter follows the link.
3. Submit a corrected file: verify the form's submit button starts processing.

This guidance covers this recovery workflow. It does not call for a site-wide
button audit or changes to existing download, export, or other controls. Extend
the catalog as those use cases are reviewed.

## Readability estimate reliability alerts

**Word exception (#1169):** when a Word report has no supplied rating, use ordinary
paragraphs under **Measurement scope**, not a second informational alert. Put
conversion/preparation guidance in `readability-word-guidance`, beginning with
bold **Why “Estimated”?** so readers can find the label’s meaning, and the single
explanation of absent conversion-completeness assessment in
`readability-reliability`. Metric cards say **Estimated** without repeating
“Reliability not assessed.” Actual converter warnings remain in **Calculation
notes**. Copy and print retain the same explanation. No supplied rating is
discarded. See [the investigation and decision](readability/WORD_READABILITY_RELIABILITY.md).
The tables and absent-rating alert wording below apply to PDF reports; assessed
Word results retain their supplied-rating notice.

The PDF/Word readability report uses a USWDS alert to explain confidence in the
estimates derived from extracted text. Reliability describes confidence in
those estimates, not how readable the document is. High reliability does not
guarantee accuracy or establish compliance, accessibility, or clearance.

| Report reliability | Alert variant | Purpose |
| --- | --- | --- |
| High | `usa-alert--info` (blue) | Informational context for interpreting estimates |
| Moderate | `usa-alert--info` (blue) | Informational context for interpreting estimates |
| Low | `usa-alert--warning` (yellow) | Caution about estimates that need careful interpretation |
| Not assessed | `usa-alert--info` (blue) | Extraction scope without an invented confidence rating |

The supported assessed levels are high, moderate, and low; there is no
“extremely low” level. Missing or unrecognized engine ratings are unassessed,
not low. The report uses “What this report includes” with scope guidance and
an explicit statement that reliability has not been assessed. Metric cards say
“Reliability not assessed” instead of inheriting another metric's rating.
Generic PDF extraction retains its explicit low-confidence policy.
The presentation does not change how reliability is calculated.

### Report headings, metric labels and rating selection

| State | Report alert heading | Calculated metric card |
| --- | --- | --- |
| High | Reliability of these estimates: High | Estimated · High reliability |
| Moderate | Reliability of these estimates: Moderate | Estimated · Moderate reliability |
| Low | Reliability of these estimates: Low | Estimated · Low reliability |
| Not assessed | What this report includes | Estimated · Reliability not assessed |
| Metric unavailable | Does not by itself select the report heading | Unavailable (no reliability label) |

Unavailable means no finite numeric metric result can be displayed. Not assessed
means a result can be displayed but no recognized reliability rating was supplied.
The source-specific extraction explanation appears independently of those states;
a successful calculation can still have extraction limits or unassessed reliability.

The metrics engine supplies individual ratings; Builder does not assign numeric
confidence thresholds here. The overall report uses the lowest recognized supplied
metric rating. Missing ratings are omitted from that selection, not treated as Low
or High. Consequently, one High metric and otherwise unassessed metrics can yield
High overall; it does not establish High reliability for every metric. If no rating
is supplied, overall reliability is not assessed. Generic PDF extraction explicitly
forces Low overall and on displayed metric cards. Other metric cards use their own
ratings, without inheriting the report rating; the sentences-per-paragraph component
uses its parent words-per-sentence rating. The label is Moderate, not Medium.

### Source-specific alert copy

[USWDS alert guidance](https://designsystem.digital.gov/components/alert/#accessibility-guidance)
defines informational alerts as non-critical status information, warnings as
potentially critical information that might require action, and errors as
failed actions. A low-confidence report still contains results, so its
reliability notice uses a warning rather than a red error alert.

Keep the reliability level in the heading and the explanation in the body so
users can understand the notice without relying on color or the icon. Preserve
the source-specific explanation and the existing `role="note"`; changing the
visual variant does not make this notice an urgent announcement.

Each source explanation stays in one paragraph:

- **Word:** general preparation guidance is ordinary Measurement scope text, not an alert. It describes text boxes, headers, footers, images and unused template options without claiming any of those were detected. An unassessed report explains once: “This analysis does not check how completely the Word document was converted, so it does not assign a reliability rating. This does not mean a problem was detected in your upload. Any conversion warnings appear in Calculation notes.”
- **PDF with usable tags:** “PDF structure tags helped the tool read the text in order, but some text may still be missed or read out of order, especially in columns and tables. These scores describe the text the tool recovered and may not reflect the entire PDF.”
- **PDF without usable tags:** “The tool could not reliably determine the order of text in this PDF, so the scores may be less reliable. For your next upload, try uploading the original Word document instead. If you need to use a PDF, save it from Word using ‘Save as PDF’ rather than ‘Print to PDF.’”

Signed-in and signed-out users get the same document preparation guidance. These suggestions do not guarantee accurate scores. The source
explanation is one paragraph. When overall reliability is not assessed, the alert
also includes the separate sentence: “Reliability has not been assessed for these
estimates.” This sentence can accompany tagged-PDF source copy. Unassessed Word
reports use the plain scope explanation above instead.

The upper **How to read these results** alert is shared across source types:

> These metrics can help you identify opportunities to improve your document’s readability. They are not a compliance, accessibility, or clearance determination.
>
> The tool uses shared metric formulas for Word documents, PDFs, and Builder drafts. Scores can differ because each format can preserve different text, sentence boundaries, and paragraph structure. When tracking revisions, use the same format and analysis method for a more consistent comparison.

Keep this comparison explanation in that upper alert rather than repeating it in
the source-specific reliability alert. Source explanations describe recovered
text and preparation steps; they do not ask users to verify an extracted-text
transcript, because the report does not provide one.

The verified implementation is
[`pdf_readability.html`](../nofos/bloom_nofos/templates/pdf_readability.html),
with rendered-report coverage in
[`test_pdf_readability.py`](../nofos/bloom_nofos/tests_bloom_nofos/test_pdf_readability.py).
[Before-and-after screenshots](review-evidence/readability-reliability-alert/README.md)
show the three assessed levels at the time of that capture; they are historical
layout evidence, not the current copy catalog. The Word-upload evidence in
[PR #1112](review-evidence/word-readability-1111/README.md) includes the unassessed
state; its existing screenshots predate the later plain-language copy update.
The template is the executable source of truth; this section catalogs the current
wording and variants. When changing this notice, verify the level, alert variant,
source/route-specific text and metric labels together.

This entry covers the readability reliability notice. Add other verified
alert patterns here as they are reviewed; a site-wide alert audit is not
required to extend this catalog.

## Readability Checker upload notice

The [Readability Checker upload page](../nofos/bloom_nofos/templates/pdf_readability.html)
states its upload condition in a slim informational alert directly above the
file input, below the page introduction. Users should read a condition for
uploading before they choose a file, so place it before the field it governs
rather than between the field and the submit button.

Reuse the slim info alert already used on the Builder readability panel
([readability_automatic_notice.html](../nofos/nofos/templates/nofos/includes/readability_automatic_notice.html)):
`usa-alert usa-alert--info usa-alert--slim`, no heading, and `usa-alert__text`
on its one paragraph. Use `role="note"`. Do not use `role="alert"` or
`usa-alert--warning`; the notice is non-critical information, and `role="alert"`
would interrupt screen readers on page load.

The **Import a new NOFO** page uses the same slim informational alert above
its file input to offer the Readability Checker as a separate action. Show the
link only when the Checker is available to the signed-in user.

The **How we handle your document** disclosure follows the alert, still before
the file input, so the notice and its details stay together. The file input and
**Analyze document** then keep the standard 1.5rem button spacing. Because the
form uses `usa-form`, USWDS's `.usa-form .usa-button` rule would otherwise reduce
that margin to 0.5rem below 30em and override `margin-top-3`; `pdf_readability.css`
keeps 1.5rem at every width. The notice's wording is
limited by the [upload privacy notice](readability/PDF_READABILITY_PILOT.md#upload-privacy-notice)
rules. See [the before-and-after review](review-evidence/1329/README.md).

### Clearance upload guidance

The [clearance upload page](../nofos/nofos/templates/nofos/prepare_clearance.html)
uses the Checker’s `usa-intro` for the opening paragraph. Keep the form and
its file hint within `maxw-mobile-lg` (30rem) so the hint wraps at the picker width. Explain that one upload
provides a review copy and readability metrics for the full NOFO, and that
no saved draft appears in the NOFO list. The field hint identifies the two
accepted Word sources, current and earlier templates, file type and size limit.

Place the slim informational note and **How we handle your document**
disclosure before the picker. Explain that authors need permission to
share the file and that NOFO Builder does not save a draft. In production,
explain that choosing **Download for Clearance** sends the clearance copy
to an outside service to create the Word file. Omit this step in dev.

Keep document-handling guidance specific to this tool. The Checker’s
assurance about outside services does not apply to clearance downloads.
In production, generating the Word file sends the prepared review HTML to
GrabzIt. Dev offers HTML only. See [the clearance data flow](DOCX_EXPORT.md#prepare-for-clearance-pilot)
before changing the disclosure.

<a id="site-menu"></a>

## Site menu

The Builder header ([`base.html`](../nofos/bloom_nofos/templates/base.html)) and
the [Readability Checker header](../nofos/bloom_nofos/templates/pdf_readability_base.html)
render the same include,
[`includes/site_menu.html`](../nofos/bloom_nofos/templates/includes/site_menu.html)
(#1453). It is the [USWDS header](https://designsystem.digital.gov/components/header/)
(basic) with a **Menu** button at every screen width: the header shows only the
site name and **Menu**, and every link lives in the USWDS menu panel. A few
document pages keep their own toolbar headers; see
[Pages with their own header](#site-menu-own-header).

| Item | Shown to | Current (`usa-current`) on |
| --- | --- | --- |
| **Home** (`index`) | Everyone | All NOFOs and other `nofos:` pages |
| **Compare** | Signed-in users | `compare:` pages |
| **Readability Checker** | Signed-in users, while `checker_access()` allows them | The checker |
| **Clearance** | Active superusers while the [pilot](DOCX_EXPORT.md#prepare-for-clearance-pilot) is enabled | **Prepare for clearance** and **Clearance results** |
| **Admin** | Superusers | — |
| **Account** (with email) / **Sign in** | Signed in / signed out | `users:` pages |

- **Readability Checker** is never shown to signed-out visitors, even with the
  public switch on: the anonymous route stays out of navigation (see the
  [release gates](readability/PDF_READABILITY_PILOT.md)). It is also hidden
  whenever the link would open the unavailable page.
- **Admin** is a USWDS accordion button inside the panel. It holds the admin
  links for the object being viewed (Subsection, Section, NOFO or Document, as the
  old header showed them) plus **Django admin**.
- The current item gets `usa-current`: blue, bold and a left bar, so colour isn't
  the only cue. `aria-current="page"` goes only on the link to the page being
  viewed: a NOFO edit page highlights **Home** without `aria-current`. **Account**
  links to the account page, so a signed-in visit to the login page highlights it
  without `aria-current`. Menu state comes from `SITE_MENU` in
  [`context_processors.py`](../nofos/bloom_nofos/context_processors.py).
- Keep the USWDS focus ring (4px `#2491ff`); don't override `outline` in the
  header. A "Skip to main content" link (`usa-skipnav`) comes before the gov
  banner, targeting `<main id="main-content">`. It lives in the header blocks, not
  `base_barebones.html`, so it never reaches NOFO documents.
- Keep a space between **Account** and the email span, so screen readers (and a
  page without its stylesheet) don't read them as one word. Long addresses wrap
  inside the panel.
- Link `styles.css` with `?v={{ VERSION }}`. Its URL is otherwise the same in
  every release, and a cached copy from the previous release left the new menu
  unstyled on a phone after the #1453 deploy
  ([follow-up evidence](review-evidence/1453/followup/README.md)).
- Never print the menu or its backdrop: it holds the signed-in email, and the
  open-menu backdrop would cover the page. Keep `no-print` on the menu; the
  `@media print` rule in the **Site menu** CSS hides `.site-header .no-print` and
  `.usa-overlay`, because Builder pages don't load the stylesheet
  (`pdf_readability.css`) that otherwise defines `no-print`. The checker
  sends `Cache-Control: no-store`, so one user's email can't be served to another
  from a cache. Signed out, the checker's **Sign in** link adds
  `?next=/readability-checker/`.

USWDS has no menu-only desktop layout. The **Site menu** rules in
[`styles.css`](../nofos/bloom_nofos/static/styles.css) switch off its ≥64em
header layout and the 42.5em override in `shared.css` for `.site-header` only.
They also reset the **Close** button's USWDS `-1rem` right margin, which would
otherwise clip the right side of its focus outline at the screen edge, and
centre its X: **Close** is a flex container here, so the USWDS `text-align:
center` no longer applies.
Draw icons in the panel as a CSS mask filled with `currentColor`, with a
`forced-colors` fallback, not as a background image: the **Admin** +/− icon as a
background image disappeared in dark high-contrast mode. The current item's left
bar has the same fallback.
The USWDS JavaScript is unchanged: it reads whether the panel is open from CSS
(the close button's visibility), not the window width. It moves focus to
**Close**, keeps focus in the panel, makes the page behind inert, and returns
focus to **Menu** on Escape or **Close**.

### With the Contents side navigation

On NOFO edit pages, the floating Contents side navigation is a separate,
non-modal panel of in-page links. Only one panel may be open: while the site menu
is open, `body.usa-js-mobile-nav--active #side-nav-container` hides the Contents
toggle, whose `z-top` would otherwise sit above the menu overlay.

<a id="site-menu-own-header"></a>

### Pages with their own header

These templates extend `base_barebones.html` and replace the header block, so
they don't get the site menu, the skip link or the `.site-header` styles:

| Page | Template | Header |
| --- | --- | --- |
| NOFO **View HTML** (`nofos:nofo_view`) | [`nofo_view.html`](../nofos/nofos/templates/nofos/nofo_view.html) | **NOFO Builder**, **NOFO admin link** (superusers), **Edit this NOFO**, **Print** |
| NOFO Word export (`nofos:nofo_export`) | [`nofo_export.html`](../nofos/nofos/templates/nofos/nofo_export.html) | **NOFO Builder**, **Edit this NOFO**, **Download**, **Download for Clearance** (when its switch is on) |
| Composer Word export (`composer:composer_export`) | [`composer_export.html`](../nofos/composer/templates/composer/composer_export.html) | **NOFO Composer**, **Content Guide Preview**, **Download** |
| NOFO PDF and local design preview | [`nofo_pdf.html`](../nofos/nofos/templates/nofos/nofo_pdf.html), [`design_pilot_document.html`](../nofos/nofos/templates/nofos/design_pilot_document.html) | None (the header block is empty) |

The view and export pages are document toolbars: the page is the document, and
its actions (**Print**, **Download**) must stay visible, not sit behind **Menu**.
#1453 left them unchanged on purpose. `base_barebones.html` also renders NOFO
PDFs, so site navigation and the skip link must not be added there.

- **New pages:** extend `base.html` to get the site menu. Replace the header
  block only for a document toolbar like these, and say why in the PR.
- **Known gap:** these toolbars still use the USWDS basic header layout that the
  Builder header used before #1453, without a **Menu** button. Their links may
  hide below 680px wide, including 200% zoom on a 1280px screen, as the old
  Builder header's did. This hasn't been verified on these pages. Fix it in the
  toolbar itself rather than by moving the actions into the site menu.

### Verify

1. Open and close **Menu** with the keyboard at 100%, 200% and 400% zoom: focus
   moves to **Close**, stays in the panel, and Escape returns it to **Menu**.
2. Check the current item and `aria-current` on All NOFOs, a NOFO edit page,
   Compare, the checker and the account page.
3. As a superuser, expand **Admin** on a subsection page and check its links.
4. On a NOFO edit page, open **Menu** and confirm the Contents toggle is hidden.
5. Press Tab once on any page: **Skip to main content** appears.
6. Signed out, open **Menu** on the login page and on the checker with the public
   switch on: only **Home** and **Sign in** appear.
7. Print preview with the menu open: no **Menu** button, panel, email or dark
   backdrop.
8. In a forced-colors (high contrast) mode, dark and light: the current item's
   bar and the **Admin** +/− icon stay visible, collapsed, expanded and on hover.

[Review evidence for #1453](review-evidence/1453/README.md) has before-and-after
screenshots, including signed in and signed out.

## Leftover template instruction warning after Word import

This is a fallback review warning for a successful Word import, not an import
error. Builder retains text boxes it cannot confidently classify instead of
risking removal of applicant-facing content. It does not block the import,
require another upload, or have an import-error code. Keep
[IMPORT_ERROR_CODES.md](IMPORT_ERROR_CODES.md) focused on blocking failures.

### Trigger and placement

The warning appears when Word preprocessing encounters an unknown or conflicting
text-box fill, incompatible compatibility copies, or an unsupported container.
Recognized pale-blue instruction boxes are removed without this warning; known
white, unfilled, and transparent content boxes are kept without it. See
[IMPORT-058](IMPORT_RULES.md#import-058--pale-blue-word-instruction-container-cleanup)
for the exact detection and preservation rules. The warning itself does not
change saved content or perform cleanup when a NOFO is opened or exported.

- After a new import, show the warning on **Name your NOFO**. Saving the name
  returns the user to **All NOFOs**, so do not say the editor is the next page.
- After a successful re-import, show it on the NOFO edit page and give steps
  starting in the current NOFO.

Use the existing yellow USWDS warning alert with a visible heading and body.
The shared template uses `usa-alert--warning`, `text-bold` on the heading, and
`role="alert"`. This is a Django message displayed on the destination page,
not a permanent warning stored on the NOFO record.

### Approved wording and user action

**Check for leftover template instructions**

Your document was imported. Some boxes were kept because we couldn’t tell
whether they contained template instructions or NOFO content.

For a new import:

After saving the NOFO name, open your NOFO from **All NOFOs**. Look for notes
meant for template managers or NOFO writers, such as “Instructions for NOFO
writers” or template option labels. Find the subsection containing those notes
and select **Edit** in its row. In the content editor, remove only the template
notes, then select **Save subsection**. Keep information applicants need, such
as application deadlines, key facts, and instructions for applying.

For a re-import, replace the first sentence and the start of the second with
“In this NOFO, look for notes meant for template managers or NOFO writers”;
the rest of the instructions are the same.

Describe the content to review and the actual editor actions. Avoid converter
terms such as “fill” or “preserved Word text boxes.” Do not instruct users to
delete an entire subsection that also contains applicant-facing content or to
remove all text containing “instructions.” The navigation and button labels
follow [TASK-SUBSECTION-EDIT](EDITOR_TASKS.md#task-subsection-edit); editing the
content ends with **Save subsection**.

### Implementation and verification

- Shared alert: [`word_import_review.html`](../nofos/nofos/templates/nofos/includes/word_import_review.html).
- Trigger/message: [`word_instruction_boxes.py`](../nofos/nofos/word_instruction_boxes.py), passed through the import views.
- Placement: [`nofo_import_title.html`](../nofos/nofos/templates/nofos/nofo_import_title.html) and [`nofo_edit.html`](../nofos/nofos/templates/nofos/nofo_edit.html).
- Workflow coverage: [`test_word_instruction_boxes.py`](../nofos/nofos/tests_nofos/test_word_instruction_boxes.py).
- Local evidence and pending production checks: [issue #1089 evidence](review-evidence/1089/README.md). Earlier screenshots show the previous wording.

When changing this warning, check new-import and re-import navigation separately,
confirm uncertain content remains available for review, and verify that known
instruction removal and content-callout preservation still work. Do not claim
production verification from local tests or screenshots.

### Clearance copies without a draft

On the [clearance results page](#standalone-results-pages-and-actions),
show **Items to review** only when there are warnings. Group them in one
nonblocking yellow `usa-alert--warning` with a bold `usa-alert__heading`
and a list. Keep the download available. The Word copy retains its own
**Check against the original Word document** heading.
Tell authors what to compare with the source. If corrections are needed,
they edit the original Word document and prepare it again. Omit directions
to name a draft, open the editor or save a subsection.

## Word list numbering review warning

Unsupported native numbering formats or ambiguous style/numbering associations
use a nonblocking yellow USWDS warning after import, not a blocking import error.
Reuse `word_import_review.html` with the `word-list-review` Django message tag.
The heading is **Check list numbering**, with `usa-alert__heading text-bold`;
body text explains that some numbering could not be preserved automatically.
New imports direct users to save the name and open the NOFO from **All NOFOs**;
reimports start in the current NOFO. Both direct users to compare source lists,
use the subsection's **Edit** action, select **Save subsection**, and check the PDF.
Do not show instruction-box cleanup guidance for a numbering warning.

The [local verification evidence](review-evidence/native-word-lists-1121/README.md)
includes the actual new-import warning. Its computed heading uses Source Sans
Pro Web at weight 700, matching the existing USWDS alert pattern. Automated
tests verify unsupported import remains successful and guidance is shown.
No new blocking error code or persistent warning field is introduced.
For a clearance upload, follow [Clearance copies without a draft](#clearance-copies-without-a-draft).

## Word OpDiv mismatch warning

After a successful new Word import, show **Check the document’s OpDiv** on
**Name your NOFO** when the Word OpDiv identifies FDA for a CDC editor or CDC for
an FDA editor. Reuse `word_import_review.html` with the `import-opdiv-mismatch`
Django message tag, the existing yellow `usa-alert--warning`, a bold heading,
and `role="alert"`.

Tell the editor which OpDiv the document identifies, which theme NOFO Builder
applied based on their group, and ask them to check that they uploaded the
intended document. Keep the naming form and **Save NOFO name** available.
See [IMPORT-042](IMPORT_RULES.md#import-042--cover-theme-suggestion) for the
theme selection rule.

## Subsection save conflicts

Use this recovery pattern when saving an out-of-date subsection form would
replace newer saved content. The response stays on the subsection edit page and
returns HTTP 409 with a USWDS warning alert. This is an editing conflict, handled
by the editor's template rather than the import error page or import error-code
catalog.

### What the user sees

Ordinary editing keeps the existing form and **Save subsection** action. If the
same subsection's editable fields changed after the form was opened, show:

> This subsection changed since you opened it.
> Your changes have not been saved. Your work is preserved below. Review it
> against the latest saved version before saving.

Show both the submitted fields and the latest saved fields. Preserve the name,
heading level, callout setting, HTML class/page-break setting, and content.
Read-only content fields can be scrolled, selected, and copied. On narrow screens,
stack the columns and wrap the recovery editor's toolbar. Use `font-heading-lg`
with `text-bold` for the comparison/review headings and `text-bold` on the alert
heading. The editor loads Bootstrap after USWDS; without these explicit
utilities, Bootstrap makes the section headings inherit the body font and
reduces heading weights. Keep the page title bold with its existing
`font-heading-xl` utility. The intended faces are Merriweather for page/section
headings and Source Sans Pro for the alert and body copy.

| Action | Behavior |
| --- | --- |
| **Review and combine changes** — primary submit button | Opens an editor initialized with the latest saved version, with the unsaved version alongside it for reference. Reviewing does not save anything. |
| **Save combined version** — primary submit button in review | Saves the user's reconciled fields, checking again for changes made during review. A new conflict preserves that combined draft and shows the new latest saved version. |
| **Discard my changes and return** — secondary outlined navigation link | Returns to the NOFO edit page without writing. The unsaved draft is abandoned. |

Forms opened before deployment have no edit token. Use the heading **The editor
was updated while this page was open.**, with the same preserved fields and
recovery actions. Do not silently accept those saves.

The draft stays in the recovery response and subsequent review form; it is not a
separately saved draft in the database. Support should tell users to keep the
page open or copy their work before leaving or refreshing. Do not direct them to
refresh as the first recovery step. The warning does not identify another editor
or edit time: the token alone cannot establish that attribution.

### Implementation

Use the existing USWDS alert, grid, and subsection editor components. The signed
version token covers this subsection's five editable fields and its identity;
changes to another subsection or NOFO metadata do not cause a conflict. Compare
with the freshly fetched saved fields and save within a transaction holding the
subsection row lock. A valid token with submitted fields already identical to
the latest saved fields can return normally without a write.

Keep the submitted version unchanged across ordinary validation errors. Only an
explicit review action starts a form with the latest saved fields and a fresh
token. Do not issue a fresh token for the stale draft and let a second Save click
bypass reconciliation. Recheck on the eventual combined save.

### Verify before shipping

1. Save different changes from two tabs or two users: the later stale submission
   must preserve both versions and leave the first save intact.
2. Review: verify the editor starts with the latest saved fields, retains the
   unsaved reference, and performs no write until Save combined version.
3. Save another change during review: verify the combined draft is preserved and
   another conflict is shown. Verify validation errors preserve the edit token
   and unsaved reference.
4. Follow Discard my changes and return: verify navigation without a write.
5. Submit a predeployment form without a token: verify the editor-update heading
   and recovery flow. Check that edits elsewhere in the NOFO save normally.
6. Check narrow screens, keyboard navigation, selectable read-only content, and
   simultaneous saves against a database that supports row locks.

References:

- [Before-and-after screenshots and capture notes](review-evidence/subsection-conflicts-1075/README.md)
- [`subsection_edit.html`](../nofos/nofos/templates/nofos/subsection_edit.html)
  and [read-only comparison fields](../nofos/nofos/templates/nofos/includes/subsection_conflict_values.html)
- [Signed edit and recovery tokens](../nofos/nofos/subsection_conflicts.py),
  [save handler](../nofos/nofos/views.py), and [regression tests](../nofos/nofos/tests_nofos/test_subsection_edit.py)
- [Deployment considerations](../DEPLOYMENT.md#subsection-conflict-protection-rollout)

## HHS footer identifier and link rows

Application pages extending `base.html` or `pdf_readability_base.html` use the shared
[`footer.html`](../nofos/bloom_nofos/templates/includes/footer.html). It renders the
[`hhs_identifier.html`](../nofos/bloom_nofos/templates/includes/hhs_identifier.html)
band followed by two rows of links. Change footer links there, not in the base templates.

The identifier reuses the bundled USWDS identifier masthead,
the existing HHS SVG, and Builder's `--color--dark-blue` background with a white
logo, sized to 3rem with 0.25rem vertical margins around the crest. The agency name links to `https://www.hhs.gov/` in the same tab. The logo is
decorative because the adjacent text identifies the agency. Give its SVG title a
footer-specific ID so it does not collide with other uses of the logo.

Keep the identifier in the application shell; NOFO document and PDF templates
continue to use their own branding.

Below the identifier, the bands go one step lighter, then one step darker, so the
footer reads as one family of blues. White link text stays above 9:1 contrast on both.

- **Row 1 (`Footer navigation`, `#0b4778`):** bold links to About Office of Grants,
  Submit a support ticket, Latest updates and Back to top. The support ticket link
  appears only for signed-in users and only when the page passes
  `show_support_link=True`; `base.html` does, the Readability Checker does not.
  The links form one left-aligned column, separated by thin dividers, below the USWDS tablet-lg
  breakpoint (880px). They fit on one line from about 760px, so don't move this
  breakpoint lower without rechecking. From 880px they form one row with Back to top at
  the right edge.
- **Row 2 (`HHS policies and resources`, `#002340`):** smaller, regular-weight links
  modeled on the simpler.grants.gov footer: About HHS, Accessibility statement, FOIA
  requests, No FEAR Act data, Office of the Inspector General, Performance reports,
  Privacy policy and Vulnerability disclosure policy. One column below the tablet breakpoint (640px); a wrapping row
  from there up. These links go to HHS-owned pages, even where simpler.grants.gov
  links to a Grants.gov page: Accessibility statement goes to the HHS Digital
  Accessibility Statement, not the Grants.gov accessibility page
  ([decision](DECISIONS.md#2026-11-16--link-the-footer-to-the-hhs-digital-accessibility-statement)).

External links use `usa-link--external` (icon after the text), open in a new window
and include the visually hidden text " (opens in a new window)". Back to top is an
in-page link with no icon.

The floating **Top** button
([`scroll_to_top_button.html`](../nofos/bloom_nofos/templates/includes/scroll_to_top_button.html),
shown when a view sets `include_scroll_to_top`) is separate from the footer and
otherwise unaffected by the link rows. At the bottom of a page it can sit over the dark
footer bands, where its `--color--usa-link` background alone has only 2.38:1 against
row 2 and 1.43:1 against row 1 (5.9:1 against the earlier grey footer). A 1px white
border, with 1px less padding so the size is unchanged, gives it a visible edge there:
the white border has 9.6:1 to 16:1 against the footer bands. Against the white page
background the border doesn't show, so the button looks the same as before elsewhere.
Keep the border if the footer or button colors change.

Verify signed-in and signed-out layouts, keyboard focus, and wrapping at mobile
and desktop widths with `tests/js/footer.browser.cjs`. Link order and destinations
are covered by `nofos/bloom_nofos/tests_bloom_nofos/test_footer.py`, the source of
truth for each link's text and URL. If you change a footer link, update this list and
`test_footer.py` together.
[Issue #1343 evidence](review-evidence/1343/README.md) has before-and-after screenshots;
[issue #1376 evidence](review-evidence/1376/README.md) shows the Accessibility statement change.

## Metrics page headings and back navigation

Metrics subpages reuse
[includes/page_heading.html](../nofos/bloom_nofos/templates/includes/page_heading.html).
It supplies the existing blue back-arrow link, body-sized navigation text,
spacing and page-title typography. Use a named destination rather than browser
history so direct links behave consistently.

**Reports** is the site-menu category for Usage & quality metrics and its
subpages. On the report landing page, render it as the plain body-sized eyebrow
directly above the H1. On a report subpage, pass `eyebrow="Reports"` to the
shared heading include with `only`: it renders after the back-arrow link and
before the H1. This mirrors the Readability Checker's contextual label without
adding a redundant link. Do not add this eyebrow to the standalone Readability
Checker; it is not a Reports page.

The Readability Checker usage page links back to **Usage & quality metrics**.
Below its heading, show one bold text navigation link, **Passive sentence
comparisons**, using
[nofos/includes/metrics_navigation.html](../nofos/nofos/templates/nofos/includes/metrics_navigation.html).
The comparison page is a child page: its H1 is **Passive sentence comparisons**
and its shared back-arrow reads **Back to Readability Checker usage**. It does
not repeat the usage/comparison links as peer tabs.

The Word downloads page (#1432) follows the same pattern for Bloom metrics
viewers. Usage & quality metrics links to it from the bold text row under its
title (**Readability metrics | Readability Checker usage | Word downloads**) and
from **Review Word downloads** on its Monthly trends card. Its back-arrow reads
**Back to usage & quality metrics**. All three carry the selected OpDiv
(`?group=`), and the main page's script updates the row link when the OpDiv
filter changes. The Word downloads page, its card, and its navigation link are
not available to non-Bloom metrics viewers. The page has no related-links row
of its own.

Pass the title, back_text and back_href to the shared include with **only**;
report subpages also pass `eyebrow="Reports"`.
For example, resolve nofos:builder_metrics into metrics_href and use
back_text="Back to usage &amp; quality metrics". Check the arrow, link focus,
title spacing and wrapping on desktop and narrow layouts.

## Standalone results pages and actions

Start with the results heading and document identity. Follow with the
findings, any guidance about temporary results, then the actions. Use a
primary button for the download and a bold text link for starting over.
Keep the download first in reading and keyboard order. Use the shared
[`standalone-results-actions` row](../nofos/bloom_nofos/static/styles.css)
to align the controls horizontally and wrap them when space is limited.

- The [Readability Checker](../nofos/bloom_nofos/templates/pdf_readability.html)
  groups **Download Word** when available, **Copy metrics** and **Analyze
  another document**.
  The reminder above the actions tells users to save or copy unsaved results
  before leaving.
- **Clearance results** pairs **Download for Clearance** (or **View HTML**
  in dev) with the **Prepare another NOFO** link. The reminder asks
  authors to compare the clearance copy with the Word file they uploaded. The
  prepared copy is available for up to one hour in the same login session.
  The dialog explains [how to recover after expiration](#clearance-preparation-and-download).

### Clearance results layout

Keep [clearance results](../nofos/nofos/templates/nofos/prepare_clearance.html)
in one column at every width. The [shared summary](../nofos/nofos/templates/nofos/includes/nofo_export_clearance_summary.html)
shows readability metrics, any import warnings, then standard HHS language
findings. If any metric is unavailable, replace the table with a USWDS
warning titled **Readability metrics unavailable**. Keep the action available
and refer to **View HTML** in dev. The exported summary uses a short notice
in place of the table. Repeat the same explanation for retained subsections
in upload results and both clearance summaries. Keep upload-specific warnings
off the saved NOFO export page. For identified earlier templates, place the [shared nonblocking
alert](../nofos/nofos/templates/nofos/includes/clearance_template_warning.html)
before those findings and outside the Word download target on the saved
export page when clearance is enabled. Use `maxw-tablet` for the summary and `font-heading-lg margin-top-4 margin-bottom-2`
for regular section headings. The warning uses the alert’s built-in heading spacing. Leave the same `margin-top-4` before the closing reminder.
Check [both results states](review-evidence/1544/README.md) and verify that
the Word copy keeps its own heading styles and page break.

## Print actions on metrics reports

On **Usage & quality metrics** and **Saved readability metrics**, place
**Print this page** after the introduction and history disclosure and before
the reporting controls or data. Reuse the [shared outlined button](../nofos/nofos/templates/nofos/includes/metrics_print_button.html)
so printing is a secondary action, not part of the page heading.

The button opens the browser's print dialog, which can also save a PDF. Hide
it in print. On a filterable report, disable the button until the selected
scope has finished loading and print the applied scope alongside the results.
Do not add a dedicated print button to the standalone Readability Checker
or to other pages that do not already offer this action.

## Automatic calculation in a disclosure panel

Use this when opening a collapsed panel (USWDS accordion on a native
`<details>` element) is itself the request for a result, such as the NOFO edit
page's **Readability metrics** panel. Opening the panel is the action, so do
not add a separate button that does the same thing.

### What the user sees

- **While calculating:** a one-line status beside where results will appear,
  such as **Calculating metrics…**, in a polite live region. No button.
- **On success:** the status line describes the result (**Calculated for the
  current NOFO. Save these results to keep a snapshot.**) and the results
  appear. No calculate or recalculate button: closing and reopening the panel
  calculates again, and edits reload the edit page.
- **On failure:** the status line says what failed (**Metrics could not be
  calculated.** followed by the server's reason, or **The calculation took
  too long.**) and a **Try again** outline button appears beside it. A
  successful retry hides the button again. Reopening the panel also retries.
- The collapsed accordion heading keeps a short state (**Calculated** or
  **Unable to calculate**) so the result is visible without opening the panel.

Keep the panel's primary action (for readability, **Save these results**) as
the only solid button. Do not use the failure-only button for anything else.

### Implementation

- Start the calculation from the `<details>` element's `toggle` event when it
  opens. Track an in-flight request with a variable, not a button's
  `disabled` state, so reopening the panel cannot start a second request and
  other actions can check the same flag.
- Show and hide the retry button with the USWDS `display-none` utility class.
  Do not use the `hidden` attribute on a `usa-button`: `.usa-button` sets
  `display: inline-block`, which overrides `hidden`, so the button stays
  visible.
- Do not tell users to "recalculate" in status or error messages; name the
  action that exists (**Try again**, **Save again**).

Reference: [readability_metrics_panel.html](../nofos/nofos/templates/nofos/includes/readability_metrics_panel.html),
[nofo_readability_metrics.js](../nofos/bloom_nofos/static/js/nofos/nofo_readability_metrics.js),
and the [review evidence](review-evidence/readability-try-again/README.md).

### Verify before shipping

1. Open the panel: the calculation starts and no button is shown.
2. On success, confirm no retry or recalculate button is visible in a real
   browser, not only in unit tests: a hidden-attribute bug passes DOM tests.
3. Force a server error or timeout: the status names the failure and
   **Try again** appears.
4. Select **Try again** after the failure clears: results appear and the
   button hides.
5. Close and reopen the panel during a calculation: only one request is sent.

### Known gap

The failure message is plain status text, not the red error styling that
[Errors and verification](#errors-and-verification) recommends for operational
failures. That styling predates this pattern. Whether to use a slim error alert
inside the panel is an open design question; decide it for the panel as a
whole rather than for the retry button alone.

## NOFO history user cells

In [Latest Changes](../nofos/nofos/templates/nofos/nofo_history.html), keep
the email in plain text and use inline emphasis for the removal or availability
label. The words convey the status without relying on styling. Follow the
[attribution rules](DOCUMENT_HISTORY.md#user-attribution-in-nofo-history)
when updating this table.

## Saved readability tables

Use the saved NOFO readability history as the reference for saved-result tables.
Keep a caption describing the order (for comparisons, **Saved results, newest
first**), standard usa-table styling, a focusable horizontal-scroll region,
and pagination links only when there is more than one page.
These tables do not need filters or an Apply button.

Show **Calculation version** in the row as **Metrics v[number]**, followed by a
native **View details** disclosure for profile and input-processing identities.
Reuse [readability_calculation_version.html](../nofos/nofos/templates/nofos/includes/readability_calculation_version.html),
shared by NOFO history and Word comparisons. Show schema/result basis only when
those identities are available; do not invent them for uploaded Readability Checker runs.


### Inline passive-percentage entry and trend

The comparison MVP keeps the single Microsoft Word for Windows percentage field
on the completed Readability Checker report. Follow the existing short-name edit
form's shared text-field rendering:
[form_macro.html](../nofos/bloom_nofos/templates/includes/form_macro.html) /
[_text_input.html](../nofos/bloom_nofos/templates/includes/_text_input.html).
The comparison uses the text-field include's NumberInput variant directly for
its one small field, with native increment/decrement controls in 0.1-point steps.
Chrome may hide these arrows while the field is idle; it is still the same
number input. Capture the field hovered consistently when illustrating the
control across states, rather than implying a second field type.
The shared rendering retains the label, hint, red inline error and
invalid-field association.
The field has 0–100 bounds; the form uses novalidate so server validation can
render the shared red error rather than competing browser validation tooltips.
Server validation remains authoritative and allows any finite percentage in range.
Like upload errors, the error receives keyboard focus and remains correctable.

Only the comparison form is enhanced by
[word_comparison.js](../nofos/bloom_nofos/static/js/word_comparison.js).
It saves through a background POST, updates field errors and a shared slim
success fragment in place, and keeps the report loaded. After confirmation,
remove the entire entry section and focus the slim confirmation without a
programmatic scroll. Only the saved percentage summary and permitted results
link remain; failure leaves the form and entered value available for retry. The normal form POST remains
a fallback, using the existing full-size fixed success feedback after reloading.
Follow the [form save feedback decision](#form-save-feedback) above.

Use the metrics chart card treatment for **Difference over time**: signed
percentage-point differences, a clearly labelled zero reference, native SVG
title/description, and a native **View chart data** disclosure with exact values.
Do not add totals, averages or thresholds. Missing differences are omitted;
a single available pair still renders a point.


For comparison, the NOFO readability panel already uses a smaller text-only
live status (**Snapshot saved.**) for its asynchronous snapshot save:
[readability_metrics_panel.html](../nofos/nofos/templates/nofos/includes/readability_metrics_panel.html)
and [nofo_readability_metrics.js](../nofos/bloom_nofos/static/js/nofos/nofo_readability_metrics.js).
That text-only status is an existing implementation. Apply the
[form save feedback decision](#form-save-feedback) when adding or revising success
feedback; this comparison form uses the slim shared success alert after its
background save, while other forms retain their existing behavior.


The expanded **View chart data** content mirrors the metrics landing page's
**View monthly data** typography and spacing: small text, compact date/value
columns and no boxed usa-table treatment. Use a semantic definition list for
comparison entries, including the document name beneath its date; do not nest
a table inside this disclosure. Keep the full saved-results table outside the
chart component. The shared disclosure classes are metrics-data-details,
margin-top-2 and font-sans-2xs.

## Team member activity and deletion

On [user details](../nofos/users/templates/users/user_team_detail.html) and
[delete confirmation](../nofos/users/templates/users/user_team_confirm_delete.html),
use the [shared activity rows](../nofos/users/templates/users/includes/team_activity_rows.html).
Show **Last sign-in** followed by **Last edited** with the full date and time.
Leave the Manage column empty for these read-only rows on details.

Match the [team list](../nofos/users/templates/users/user_team.html) when data is
missing. Show a dash with “Never logged in” for screen readers and “No edits
recorded” for an empty edit timestamp. Last edited tracks saved NOFO edits.
An empty value can also mean the last edit predates tracking.

Place **Delete user** below the details table as a secondary button link to the
existing confirmation page. Only **Yes, delete user** submits the deletion.
Keep the permanent deletion warning and the option to return without deleting.

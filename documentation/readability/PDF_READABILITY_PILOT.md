# Readability Checker

The Readability Checker has one URL, `/readability-checker/`. It is not linked
for signed-out visitors; the [site menu](../UI_PATTERNS.md#site-menu) links it
only for signed-in users who can use it (#1453).
Users can upload one PDF or Word (.docx) document, receive an immediate readability report, and use the
browser's **Print / save as PDF** dialog to keep a copy. The checker does not
create a NOFO or save report history. Anyone with the URL can reach the page.
Two switches control who can upload: the public switch opens it to everyone, and
the signed-in switch keeps it open to signed-in Builder users while the public
switch is off. See [signed-in access](AUTHENTICATED_PDF_READABILITY_PILOT.md).

Saved readability checkpoints, per-NOFO history, and the saved-results overview
(#1009 / #1014) belong only to the authenticated NOFO Builder feature documented in
[Readability metrics](READABILITY_METRICS.md#saved-review-checkpoints). They are
outside the public checker's scope and release epic (#968), and must stay on
authenticated routes.
Content-free checker usage monitoring does not store metric results or report
history. Browser **Print / save as PDF** saves a local copy, not server-side history.

## Word uploads (#1111)

The checker accepts Word (`.docx`) files and PDFs for everyone who can use it.
Legacy `.doc`, macro-enabled documents and other file types are
unsupported.

The existing isolated worker validates the ZIP container before using the
already installed Mammoth converter. It permits at most 2,000 entries and
45 MiB total expanded data, rejects duplicate/encrypted entries, macros and
DTD/entity declarations in every part regardless of extension, and requires the
root officeDocument relationship to select the validated canonical
`word/document.xml` part with the normal DOCX main content type. Unusual packages
with a noncanonical main-part path are deliberately rejected in this first slice.
External file access and embedded style maps are disabled, and images are not
loaded. The existing pure Word table transform is reused. The Checker is an
ephemeral direct conversion, not the saved-NOFO import workflow: it does not use
that workflow's custom style map, persistence, list/note handling, or import
review warnings. It does reuse the narrow instruction-box helper in marking mode
to exclude only verified HHS instruction boxes from the Checker calculation.

Word recognition reuses the PDF recognition signals over the first
50,000 characters of converted text. For unfilled templates, one additional
compound signal requires both an HHS agency name (including the explicit
“HHS-wide” alias) and “Notice of funding opportunity” or “NOFO [master] template.”
A distinct existing signal such as Grants.gov is still required. A filename,
agency name alone or repeated signal is insufficient. Word recognition retains
this compound-context rule; the PDF agency page-text alternative described below
does not add another vote to Word template context. This is modest abuse
deterrence, not exact template validation.
It does not claim a stable Word page count. The existing HTML
profile `hhs-nofo-fy27-html@0.5.0` measures UTF-8 converted body HTML with the
pinned metrics package and corrected passive classifier. No intermediate
PDF, saved NOFO or report-history record is created.

Reports identify the Word source and explain that conversion may omit headers,
footers, text boxes and images. The Checker detects `w:sdt` content controls in
the main document part and reports aggregate control and editing-restriction
counts when present. It does not remove ordinary controls, infer that controlled
text is writer-only, or verify whether all controlled text reached the converted
HTML; those controls are not scope exclusions. Headers, footers, and other parts
are outside that detector. Template instructions and draft options that convert
to text are included unless they meet a separately documented recognized
exclusion. Paragraphs, lists, tables and notes are measured according to the
existing HTML profile. Word, PDF and NOFO Builder draft scores can differ because
they measure different recovered content. Public output contains only the safe
metric projection, fixed warnings, scope counts, and aggregate control counts—
never converted document text. Conversion messages are reduced to a fixed warning.
When the engine supplies no reliability rating, reports and metric cards say
that reliability has not been assessed. Missing evidence is not converted into
low (or high) confidence, nor inherited from a different metric. Supplied PDF
ratings and the generic PDF adapter's explicit low-confidence policy remain.

The complete current alert-copy catalog, report headings, metric labels, rating
selection rule and authenticated/public variants are documented in
[UI patterns — Readability estimate reliability alerts](../UI_PATTERNS.md#readability-estimate-reliability-alerts).
That catalog also distinguishes an unavailable metric from unassessed reliability.
Source explanations stay in one paragraph. Historical screenshots may predate copy changes.

The upload limits are 5 MiB for PDF and 15 MiB for Word. Both formats share a 15-second deadline, global
analysis slot, filtered subprocess environment and Linux resource limits. Word
uses the same temporary-directory cleanup and content-free outcome recording.
There is no page limit for Word, because there is no reliable pagination here;
expanded-size, entry, time and memory bounds apply instead. Existing deployment
safeguards below still apply and are not replaced by ZIP validation.

## Default-off release

### Content-free outcome monitoring (#985)

Metrics viewers can open **Readability Checker usage** at
`/nofos/metrics/readability-checker-usage` from **Other metrics**
on `/nofos/metrics`, including while the public checker is disabled. The page shows the
stored public checker setting, recording state, retained daily/weekly attempts, all-attempt
success and capacity rates, nearest-rank durations, outcome meanings, and pages
of 50 recent attempts. JSON uses the same permission and `private, no-store`.
No OpDiv or user attribution is possible. It is a support trend source, not an
infrastructure alarm or evidence that #970's safeguards are deployed.

Totals combine recorded attempts unless filtered by source or file category.
The source filter selects whether the person was signed in when they uploaded:
`authenticated` (signed in), `public` (not signed in) or `unknown` (historical
rows with no established source). Before #1367, the label recorded the upload
route instead: `authenticated` meant the restricted pilot route and `public`
included signed-in people on the public page. The usage page notes this change.
The separate `file_category` filter accepts `all`, `pdf`, `docx` or `unknown`
and applies with the source filter to counts, rates, charts, durations and recent
attempts in HTML and JSON. Pagination and printed selected-filter text retain
both filters. The category breakdown covers the selected source across all
categories; the labeled all-source breakdown still covers all retained rows.

The new field records only the attempted category from a recognized filename
extension; it does not validate file contents. Even rejected public DOCX uploads
can be categorized as DOCX; this does not enable public Word support. Missing,
multiple, aborted, unsupported-extension and disabled attempts are Unknown when
no single category was established. No extra upload parsing is done for telemetry.
Migration 0158 leaves every historical record Unknown, including format-specific
failures: neither outcome codes nor routes are used to infer a past category.
Names, arbitrary extensions and MIME values are never stored. Recording switches,
retention and permissions are unchanged.

Recording is separately default-off via
`PDF_READABILITY_ATTEMPT_RECORDING_ENABLED=false` for signed-out uploads and
`AUTHENTICATED_PDF_READABILITY_ATTEMPT_RECORDING_ENABLED=false` for signed-in
uploads, including disabled POSTs. Set both as intended in each environment.
Public and authenticated content-free usage/error records are retained indefinitely,
with no automatic age-based expiration. Ben confirmed this choice on October 26,
2026 for the public records as well as the existing authenticated approach. It
supersedes the proposed 13-month window and the requirement to schedule deletion
of outcome records under #985. This records the checker's retention decision, not
a claim about HHS-wide policy or completion of any separately required review.

Leave `PDF_READABILITY_ATTEMPT_RETENTION_DAYS` and
`AUTHENTICATED_PDF_READABILITY_ATTEMPT_RETENTION_DAYS` unset. No outcome-record
cleanup schedule is required for either label. Before enabling public recording,
verify the deployed retention setting is unset and no outcome-record cleanup job
is active; remove any previously configured cutoff/job through the deployment's
normal change process. Verify recording and the notice in the target environment,
and record any applicable privacy review in #968. Recording and public upload
enablement remain separate decisions.

The existing cleanup command remains available if a future explicit decision
introduces expiration. With a positive window configured,
`python manage.py cleanup_pdf_readability_attempts --source public --dry-run`
previews deletion; without `--dry-run` it deletes older public and legacy/unknown
rows. Authenticated cleanup uses `--source authenticated` and its separate window.
The command refuses an unset/invalid window. Revisit retention and notice wording
if the stored fields change. Temporary uploaded files, document contents,
infrastructure logs and backups have separate handling requirements; indefinite
outcome retention does not extend their retention.

When enabled, each handled upload POST stores only a timestamp, upload-route
source, outcome, returned HTTP status and processing duration, plus Django's
internal row ID.
No filename, document hash/size/pages/text/signals/metrics, request headers,
IP address, session or user ID is stored. The application inserts rows only;
they are not registered for admin editing or exposed through a write API. Rows
are deleted only by the retention cleanup command or an operator-run
[full reset](#resetting-usage-records-1427).
Recording runs after the analysis slot releases. Database failure leaves the
response unchanged and emits only a fixed warning, without exception details.
The duration ends before the database write. GETs, CSRF rejections and upstream
rejections are not upload-analysis outcomes and are not counted; unexpected
uncaught framework failures also remain outside this bounded catalog. Thus
the literal “every POST” acceptance criterion requires that explicit scope
agreement before merge. A disabled route records `disabled` only when recording
has separately been approved/enabled. Zero records with recording disabled is
not evidence of zero use. Retention cleanup concurrent with a page read may
briefly make aggregates differ; refresh for a new snapshot.

#### Resetting usage records (#1427)

Migration `0168_clear_pdf_readability_attempts` deleted every
`PdfReadabilityAttempt` row once, to discard records that predate real use of the
checker. Deploys run migrations automatically, so each environment was cleared on
its first deploy that included 0168, without operator access to the
environment. Django records the migration as applied, so later deploys don't
clear the table again while 0168 remains applied. Reversing to 0167 and
reapplying 0168 deletes all attempts again, including those recorded since the
first reset. Saved [Word comparisons](WORD_COMPARISONS.md) were not
touched, and the recording and retention settings were unchanged. Reversing the
migration restores nothing. After the deploy, confirm the usage page shows zero
attempts (or only uploads made since) and the Comparisons tab is unchanged, and
note the environment and date in the tracking issue.

For a future reset, the `clear_pdf_readability_attempts` management command
deletes all rows regardless of age, or one label with `--source public`,
`--source authenticated` or `--source unknown`. It is a dry run that prints only
a row count unless `--confirm` is passed. Deployed environments have no
interactive shell, so it must run as a one-off task from the deployed image, for
example with `bin/run-command` in
[simpler-grants-gov](https://github.com/HHS/simpler-grants-gov). That requires
infrastructure access; without it, ship another one-time data migration instead.

Track remaining enablement work in [#968](https://github.com/HHS/simpler-grants-pdf-builder/issues/968).
Reuse the [source-based safeguards inventory](PDF_READABILITY_SAFEGUARDS.md)
and [deployment verification checklist](PDF_READABILITY_RELEASE_CHECKLIST.md)
to record target-environment evidence. Neither document grants approval to enable
the route or certifies current deployment settings.

`HHS_NOFO_PDF_METRICS_PILOT_ENABLED` defaults to false. Keep it off in shared
environments until the checks below are complete. This application change does
not install ingress rate limiting or authorize production enablement.

## Loose NOFO recognition (#969)

The launch approach is a deliberately loose NOFO check, not approved-template
recognition. Before analysis, the bounded worker inspects descriptive PDF
metadata and extractable text from the first five pages for four distinct
signals: an HHS agency or division in metadata or opening-page text, a labeled opportunity number, a
labeled Assistance Listing number, and a Grants.gov reference. Any two signals
allow analysis. Repeating one signal in multiple fields does not increase the
count, and filename alone never counts.

The bounded five-page window accommodates cover and contents pages in ordinary
Word print exports. Agency metadata and agency page text are alternative sources
of one signal, never two votes. This does not admit blank templates without two
different identification signal types. See drafting-stage evidence in #1059.

The field shapes are grounded in the [Simpler.Grants.gov Opportunities v1
OpenAPI examples](https://api.staging.simpler.grants.gov/docs#/Opportunity%20v1/post_v1_opportunities_search):
`ABC-123-XYZ-001` for `opportunity_number` and `43.012` for
`assistance_listing_number`. Its Assistance Listing search filter accepts two
digits, a period, and two or three alphanumeric characters, including documented
examples such as `45.C9` and `45.1C9`; its search documentation also shows the
longer opportunity number `EPA-R9-SFUND-23-003`. The checker uses this contract as
a format reference only; upload processing does not call the Simpler.Grants.gov
API or send document-derived values to another service. The one exception is a
signed-in user's Word report download. It sends the detected opportunity and
Assistance Listing numbers, when available, with the metrics to GrabzIt. The
Checker export omits the uploaded filename and source text. Signed-out reports
omit both numbers. See [Word export](../DOCX_EXPORT.md#standalone-checker-report-content).

This gate is modest abuse deterrence for the public Readability Checker. It can
admit an unrelated document that contains two signals and can reject an unusually
formatted NOFO that contains fewer than two. Passing means only "likely HHS
NOFO"; it is **not** template compliance, accessibility, policy, or clearance
approval. The policy and its threshold remain immutable application code in the
worker so they can be adjusted later without creating a classification service
or retaining uploaded content.

Recognition is independent of PDF tagging. A text-based untagged PDF can pass
and is then measured with the existing generic adapter and low-reliability
warning. A document with extractable text on the inspected pages but too few signals is
unsupported. If those pages have no extractable text, recognition is
indeterminate and the user is directed to run OCR. The analyzer still performs
its existing extraction checks after recognition; passing recognition does not
guarantee that enough text can be measured.

Release gates before enabling the anonymous route (merge is not approval to enable):

- Limit use to HHS NOFOs. Before calculation, require any two of the four loose
  recognition signals documented above. Do not use filename, require a template
  marker, or imply that recognition validates format. Test representative
  labeled variants, ordinary line wrapping, unrelated text, and image-only PDFs.
- Return `X-Robots-Tag: noindex, nofollow, noarchive, nosnippet` on all route
  responses, including errors and the disabled state; add equivalent page metadata.
  Keep the route out of signed-out navigation and out of sitemaps. The site menu
  links it only for signed-in users (#1453). `robots.txt` and an unlinked URL
  are not access controls.
- Verify ingress request/body limits, per-client rate limiting, burst protection,
  monitoring, and a tested infrastructure-level route block. The application
  analysis slot and upload limit are not substitutes for these controls.
- Run the analyzer with a minimal allow-listed environment and without application
  secrets. Review a separately contained, nonprivileged task with no outbound
  network, a read-only application filesystem, and narrow temporary storage.
  Current subprocess time and resource limits alone are not a security sandbox.
- Obtain security/privacy and operations approval for the intended data
  classification, deployed logging, crash dumps, observability, temporary-disk
  cleanup and retention, and incident handling. Do not claim pre-decisional use is
  safe or that files are never saved until those checks are complete. The
  [upload privacy notice](#upload-privacy-notice) is not that approval.
- Confirm the *stored* Constance value of `HHS_NOFO_PDF_METRICS_PILOT_ENABLED` is
  off in every deployment environment; an existing database value overrides the
  environment default. Name the owner who can disable it, test the route-level
  infrastructure backstop, and provide an unavailable page (GET 200, POST 403) without an upload form
  for disabled GET and POST. Preserve `no-store` and noindex; use `Retry-After`
  only with a credible restoration time. Name a support path.
- Align the public report with the authenticated readability panel: scope counts,
  five displayed metrics and their definitions, a visible extraction-reliability
  caveat, and a Calculation notes disclosure for secondary warnings. Add an
  accessible Copy metrics action and keep HHS/NOFO Builder identity and the
  estimates disclaimer in the saved report. Self-host fonts for this page.
- Verify the deployed metrics dependency, processing bounds, failure/timeout
  cleanup, and cross-worker concurrency. Test the PostgreSQL advisory lock with
  independent production-like connections and Linux resource limits in the target
  container; local SQLite/macOS results do not establish deployment behavior.
  Inspect browser-saved reports for readable page breaks, identity, disclaimer,
  and complete notes. Do not log filenames, extracted text, or metrics.

For local verification only, enable the flag in the isolated development database
or use the corresponding environment default with a fresh local database. Do not
change a shared environment as part of local testing.

## Upload privacy notice

The upload page always shows the upload notice directly above the file input,
below the page introduction. The notice is a slim informational alert
(`#readability-privacy-notice`) with one paragraph: "Only upload documents
you’re authorized to share. Your document is processed temporarily on
HHS-operated systems; no report history is kept." A **How we handle your
document** disclosure follows it, also before the file input, and asks users to
follow their agency's rules for sharing pre-decisional content. See the
[UI pattern](../UI_PATTERNS.md#readability-checker-upload-notice).

Every statement in the notice and its disclosure is limited to what the
application code establishes: the document is processed temporarily on
HHS-operated systems, upload processing does not call an outside service, and
nothing is added to NOFO Builder or kept as report history. The disclosure links
to the [HHS Privacy Policy](https://www.hhs.gov/privacy/privacy-policy/index.html).
The page's **Need help?** text uses the same support path as the unavailable
page: the user's agency grants policy office, then the NOFO Builder Feedback Form.

When outcome recording is enabled, the disclosure also describes the content-free
usage/error records, including the attempted PDF/DOCX/unknown category, and their retention: no automatic expiration by default, or
the configured number of days if a future expiration policy is introduced.

The notice deliberately does not state a data classification, say that
pre-decisional use is approved, or promise deletion timing. Change that wording
only after the security/privacy approval and the logging and temporary-file
retention checks in the [safeguards inventory](PDF_READABILITY_SAFEGUARDS.md)
are recorded in #968.

## Measurement scope

Reuse the pinned `hhs-nofo-metrics` package. PDF results estimate readability
from extracted text. NOFO Builder's semantic-HTML metrics use a different input.
Untagged PDFs need particularly clear reliability caveats. Use the estimates to
guide readability review. Assess compliance separately.

The dependency is pinned to 0.6.0. NOFO Builder HTML and authenticated DOCX
select HTML profile `hhs-nofo-fy27-html@0.5.0`; tagged PDFs select
`hhs-nofo-fy27-pdf-estimate@0.6.0`, and generic PDFs select
`hhs-nofo-fy27-generic-pdf-estimate@0.5.0`. These profiles opt into passive
classifier `0.4.0-provisional`, correcting unambiguous be contractions and the
`need`/`indeed` false positives. Ambiguous pronoun `'s` forms remain a known
limitation. Sentence-count rules, other metric formulas and targets are unchanged.

The update from NOFO Builder's prior 0.5.4 pin also includes the 0.5.5 tagged-PDF
table-cell continuation correction, through tagged adapter `0.1.7`. Therefore
extracted PDF content and resulting nonpassive estimates can change even though
the formulas did not. The passive-method tests compare identical extracted
sentences; they do not establish that every PDF result matches 0.5.4. In NOFO
Builder's stored readability snapshots, package identity distinguishes previous
scores from new calculations. Each standalone Readability Checker report
identifies its measurement version. See the deployment checks above before
enabling the public checker.

## Pause public uploads

Turn `HHS_NOFO_PDF_METRICS_PILOT_ENABLED` off to prevent new public analyses.
Signed-in users can still upload while `HHS_NOFO_AUTHENTICATED_PDF_METRICS_PILOT_ENABLED`
is on; turn both off to stop all analyses. Investigate
timeouts, sustained busy responses, unexpected parser failures, or resource
pressure before re-enabling. If the application cannot respond, use the existing
infrastructure incident procedure to block the route. Disabling new requests does
not cancel an already-running bounded analysis.

No signed-out navigation link, report archive, external PDF-generation service,
or batch-processing system is part of the Readability Checker. The header uses the
same site menu as the Builder header; see
[signed-in access](AUTHENTICATED_PDF_READABILITY_PILOT.md#header).

## Temporary processing limits

The application bounds for PDF are 5 MiB per upload, 150 pages, a 15-second analysis
deadline, and one active analysis. The Linux child has a 1.5 GiB address-space
ceiling, a 20-second CPU ceiling, and a 64 open-file ceiling. Its per-file write
ceiling is 5 MiB plus one byte for PDF analysis and 2 MiB for Word analysis. The
extra byte lets the Linux fast copy check for end-of-file when staging a PDF
exactly at the upload limit. The PDF upload limit remains 5 MiB.
Review these limits against approved representative PDFs and the target ECS
capacity. Parser memory also depends on the content of the PDF.
PostgreSQL advisory locking provides the production cross-worker analysis slot.
The SQLite development path uses a local file lock and is not a cross-host control.

Standalone checker POSTs use a private, task-local scratch directory for disk-backed
multipart uploads, analyzer inputs and the parser's nested copies. The request holds
a lock on its own workspace through processing and normal cleanup. On Linux, the
kernel terminates the parser if its request worker dies, closing any files it holds
open. Each Gunicorn worker starts a background check at startup and checks again every 30 seconds,
including when no uploads arrive. A check removes only checker request directories
that it can lock. A surviving or replacement worker normally removes abandoned
workspaces at its next check. This does not change upload limits or saved records.

If cleanup or scanning fails, the checker logs a fixed warning with no paths,
filenames or document data and retries on the next check. Persistent warnings need
operator investigation; do not assume files are gone. If no worker is running,
application cleanup waits for worker startup. Before enablement, use synthetic data
to verify the container starts the cleanup hook, active uploads survive a check,
the parser exits and abandoned files disappear after a worker interruption, and
replacing the whole task does not carry files into the replacement. Check the actual storage backing; this
is not a guarantee of immediate deletion or a substitute for deployed retention
and handling approval. The usage-record cleanup command does not touch upload files.
See the [local synthetic crash and recovery evidence](../review-evidence/1315/README.md).

### Disabled HTTP responses

When the switches don't allow the current visitor to upload (see
[who can use the checker](AUTHENTICATED_PDF_READABILITY_PILOT.md#who-can-use-the-checker)),
GET `/readability-checker/` serves the existing
unavailable page with 200; POST returns that page with 403 before application
form/CSRF processing or multipart parsing. This does not prevent upstream servers
from receiving/buffering a request body. No upload form is shown. Both retain
no-store and noindex headers. Unsupported methods (including HEAD) remain 405;
legacy paths retain their redirects. The signed-in pilot route's disabled 503 page
was retired with that route in #1367.

Recorded disabled POST attempts keep outcome `disabled` and category
`unknown`, with status 403 for new records; historical 503 records are unchanged.
Expected disabled visits no longer contribute to ALB target-5xx counts. A 200
response is not proof that uploads are enabled; monitoring/readiness checks must
check the feature state and page behavior. This does not establish the cause of
past alarms or change genuine processing-error responses. Rollback restores the
previous 503 behavior without changing the feature flag.

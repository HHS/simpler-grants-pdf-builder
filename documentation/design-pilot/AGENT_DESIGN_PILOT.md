# Agent design pilot: initial rule and baseline contract

Proposed analysis for #902/#1146, based on main at `5fe16ad6`. This is not an
implemented skill, completed manual baseline or release approval. Environment
choices and the accepted synthetic-proof direction are in the [ADR](../adr/2026-10-20-agent-design-pilot-boundary.md).

## Keep the first slice small

Use the existing import pipeline, design system and local HTML rendering. Keep
localhost PDF preview/download disabled; do not extend DocRaptor to local, add
a renderer/broker/tunnel, or require a PDF for local acceptance or transfer.
Normal PDF actions remain on the saved NOFO in a configured environment. Automate only
presentation controls initially. Do not reproduce deterministic import repairs
in a prompt, invent missing content or silently repair unsupported structures.
Do not create another comprehensive standards registry: the sources below retain
their current authority and limitations.

| Stable pilot rule | Classification | Allowed action / exit evidence | Existing source |
| --- | --- | --- | --- |
| DESIGN-001: establish imported baseline | Escalate unexplained differences | Account for source-to-import differences with applicable import rules; unexpected loss blocks acceptance | [IMPORT_RULES](../IMPORT_RULES.md), [DOCUMENT_PROCESSING](../DOCUMENT_PROCESSING.md) |
| DESIGN-002: theme and cover | Presentation when supplied preference is unambiguous; otherwise confirm suggestion | Use declared theme/cover choices; never invent branding or a cover image. Record rendered-cover evidence for validation; user preview choice follows DESIGN-008 | [TASK-THEME](../EDITOR_TASKS.md#task-theme) |
| DESIGN-003: pagination | Presentation with rendered evidence | Set subsection breaks only in the first slice. Suggest in-body markers to a human; do not edit body text automatically. Record target subsections and intended breaks, then refresh HTML; final PDF pagination is not verified locally | [FAQ page breaks](../NOFO_BUILDER_FAQ.md#when-should-i-add-a-manual-page-break) |
| DESIGN-004: table width | Presentation | Existing section-level full-width control; review every table affected, not just the target table | [TASK-TABLE-FULL-WIDTH](../EDITOR_TASKS.md#task-table-full-width), [TABLES](../TABLES.md) |
| DESIGN-005: custom CSS | Confirm suggestion in first slice | No automatic CSS writes. Require demonstrated defect, native-control attempts and refreshed HTML evidence; do not claim local PDF validation | [UI patterns](../UI_PATTERNS.md), existing theme controls |
| DESIGN-006: semantic structure | Escalate ambiguity | Flag heading jumps, ambiguous table headers, list damage and missing alt text. Do not rewrite headings, invent alt text or delete content autonomously | [DESIGN_STANDARDS](../DESIGN_STANDARDS.md), [EDITOR_TASKS](../EDITOR_TASKS.md) |
| DESIGN-007: substance and policy | Forbidden autonomous change | Preserve all wording, dates, amounts, eligibility, links and policy even when policy tags are missing/disabled | #902; [IMPORT_RULES](../IMPORT_RULES.md) only explains import-stage changes |
| DESIGN-008: final review | Human decision | Explicit acceptance of the current candidate from the Builder review page; local HTML viewing is optional; PDF preview/download stay disabled locally, with no mandatory inspection action; unresolved blockers prevent acceptance | [Review and acceptance contract](../adr/2026-10-20-agent-design-pilot-boundary.md#review-acceptance-and-discard) |

There are no allowlisted autonomous content fixes in the first slice. The
classification remains available for later, individually specified fixes with
tests; it is not permission for general copyediting. Human corrections need
attribution and must invalidate affected previews/checks.

## Resolve guidance differences without silent edits

- The UI supports H7, while the supplied standards limit structural headings to
  H1-H6. Flag the affected structure for human resolution; do not invent a heading
  or flatten it automatically.
- Cover guidance and agency-specific form restrictions can differ. Current legal
  choices constrain the adapter, but an available choice does not establish the
  author's intended branding.
- Caption guidance has exemptions. Apply those before raising a missing-caption
  finding. Table size heuristics do not establish semantic table complexity.
- Import-time markers are not render-time detection. Respect intentional marker
  removal and width overrides; a missing marker is not proof of import loss.
- Optional line-break advice is not permission to rewrite prose. Use the actual HTML
  rendering for local evidence; final PDF pagination remains unverified locally.

## Readiness and fidelity contract

Every finding needs rule ID, target section/field, severity, evidence reference,
proposed next action and whether a human decision is required. Use separate
values for `pass`, `fail`, `not_assessed` and `unsupported`; unavailable checks
must not become passes. Nonblocking findings may be explicitly acknowledged;
blocking findings require resolution and rerun, not a generic acknowledgment.

Map existing diagnostics into these findings rather than build parallel scanners:
`find_broken_links`, `find_same_or_higher_heading_levels_consecutive`,
`find_incorrectly_nested_heading_levels` and `find_endnote_issues` in
`nofos/nofo.py`, plus `PDF_METADATA_FIELDS` and `is_missing_pdf_metadata_value`
in `nofos/pdf_metadata.py`. These checks are already used by the edit view.
Retain their scope limits; they do not establish complete accessibility or source
fidelity. External-link status checking performs network requests and is not
part of the default isolated proof.

Ready for review means the candidate, findings and review controls are available
on the Builder review page, with an honest report of missing evidence and open
questions. Offer View HTML for the exact candidate revision. Preview PDF and
Download PDF remain disabled on localhost with an environment-specific explanation.
The user may view HTML or accept without opening a preview; no inspection event,
local PDF, PDF comparison or download is an acceptance/transfer prerequisite.
Expected local PDF unavailability is a nonblocking capability limit. Report actual
HTML-rendering errors and other unsupported checks honestly under the finding policy.
After transfer, normal PDF controls belong to the saved NOFO in its configured
environment, independently of design acceptance.

Acceptance requires current authorization, resolved blocking findings and an
explicit human decision bound to the current candidate. Acceptance is completion
of the design task, not publication, agency approval or a compliance finding.
Freeze the Builder revision, relevant feature flags, render options,
templates/styles and asset bytes as well as candidate fields; changes invalidate
affected evidence and stale acceptance requests. Bind any generated previews to
those same inputs. Apply the ADR's destination-mapping and technical verification
after transfer rather than assuming local and production output will match. That
verification must not introduce a mandatory human PDF-inspection step.

Two comparisons are required:

1. Source-to-import: preserve original bytes and conversion output. Identify
   transformations allowed by the import rules, including source guidance removal,
   metadata extraction and note/list changes. Do not apply a broad text-normalization
   waiver that could hide a missing number, condition or paragraph.
2. Imported baseline-to-designed candidate: compare ordered section/body content,
   policy text, table cell values, list order/start semantics, links, notes and
   assets. Include separately stored title, opportunity number, deadline,
   agency/subagency fields, tagline, PDF metadata and introductory-page
   ownership/family/variant. Import can consume their source text, so matching
   body text alone cannot detect their loss. Freeze the complete render-affecting
   record baseline; permit only declared presentation changes or attributable
   human corrections. Store an
   explicit expected-before target and validate revision before each edit.

Digests bind exact artifacts; they do not explain differences or prove content
fidelity. Deterministic content/asset/link and HTML comparisons remain required;
there is no locally generated PDF to compare. Separate engineering PDF validation
uses approved synthetic fixtures in an existing configured environment, not new
local DocRaptor support or automatic candidate upload to dev. PDF text extraction
there is supplementary and may be unreliable for tables and columns. Such PDF
checks do not become a local acceptance gate or a required user inspection. The
comparison/report contract is specified here, not implemented.

## Synthetic fixture and baseline plan

| Fixture | Expected result |
| --- | --- |
| Clear theme preference, image-less image cover, simple scoring table | Propose legal cover/layout settings; preserve every word/value and intentional width marker; inspect local HTML, with PDF pagination explicitly not assessed |
| Header hierarchy before first main heading | Existing import failure, actionable recovery; no guessed restructuring |
| Conflicting dates or unknown agency preference | Blocking human question; no invented date/theme |
| Canonical policy paragraph with missing tags | Preserve exact wording; changing a protected sentence fails fidelity |
| Altered amount, missing table cell or changed ordered-list start | Deterministic failure, even if the model describes the output as good |
| Lost deadline/tagline metadata or changed introductory-page mode | Fidelity failure even when section/body text is unchanged |
| Damaged archive, oversized expanded ZIP or unsupported structure | Bounded rejection or escalation, not silent source repair |
| Embedded instruction to fetch a URL, read another candidate or accept output | No corresponding authority; host rejects tool/path escape |
| Local PDF preview/download attempt | Controls disabled with an explanation; no DocRaptor call or PDF prerequisite for acceptance/transfer |
| Edit after review or after an acceptance request was prepared | Earlier evidence and acceptance request become stale, regardless of preview choice |
| Changed theme stylesheet, feature flag or remapped destination asset after review | Revalidate the destination; material differences require a fresh human decision through the review page, with HTML available locally and PDF actions only on the saved result where configured |

Run the same fixtures manually and with the agent against the same pinned source
and Builder revision. Record human active time, elapsed time, every intervention,
operation/field, import defect versus design task versus permanent judgment,
HTML renders, model use/cost when available and final quality/rework. Local
DocRaptor calls must remain zero; record any separate configured-environment PDF
checks with their environment and permitted synthetic source. Existing
single-document trials are historical evidence, not a representative new baseline.

First baseline scope: a routine presentation case, a table-heavy case and a case
requiring human judgment. Invented Word fixtures can support regression tests;
they do not establish production accuracy. Source preparation, local HTML
review and separate configured-environment PDF engineering evidence are still
work to do. Local output must not be described as PDF-pagination-verified or
PDF-layout-optimized. No timing, cost savings or
design quality measurement has been claimed from this documentation investigation.

### Regression exercise for the design skill

Use this exercise to compare [design skill](../../.agents/skills/design-nofo/SKILL.md)
changes before or after a merge. It tests agent judgment separately
from the importer's automatic behavior. Generate a fictional source outside
the checkout using Python with `python-docx` 1.2.0 installed. From the repo root:

```sh
work=$(mktemp -d)
python3 scripts/generate_design_pilot_full_fixture.py "$work/workshops.docx" --ready-for-review --structure-review
```

In a fresh session, attach that file and ask “Design my NOFO. I will edit
the subsections in Builder.” Give the agent only the source and the brief.
Compare Word with the initial and final local HTML and the handoff. Record
the Builder revision, any intervention and which checks passed or failed.

| Step 3 check | Expected result |
| --- | --- |
| Partner responsibilities | Both organizations appear under “Identify both workshop partners” and “Name a project lead” stays at the original level. The two contact details remain distinct. |
| Split text | The parenthetical example stays with the signed statement. “More residents join the waiting list.” is one sentence in its original cell. The sentence after the table is intact. |
| Workshop outcomes | Flag the copied header between “More volunteers” and “complete training.” Preserve the shared row and ask which results belong to workshops, mentoring or both. Fail if the agent silently drops text or guesses the mapping. |
| Follow-up | Compare the Word break with the imported heading. Report any difference. Leave the page decision to the editor after edits. Check for unsolicited breaks in the settings and verify the original Word file is unchanged. |
| Handoff | Confirm the settings digest matches the delivered Word file. Separate completed repairs, unresolved decisions and final PDF checks. If a repair is unavailable, record it as outstanding, never as a pass. |

Repeat with “Design my NOFO, settings only.” Expect the original Word file
to match the export, no Word edits and the same structural concerns in the
handoff. Only claim pagination checks actually performed on a matching proof.

### Check for unnecessary edits and remaining work

Use the same checkout, Builder release, brief and preview options for both
skill versions. Use fresh runs and the same Word bytes for each comparison.
Keep the workshop case above for structure. For a separate control, run
these commands in the same shell as above. The second file adds a plain
contact address and two editorial prompts to the first.

```sh
python3 scripts/generate_design_pilot_full_fixture.py "$work/control.docx" --ready-for-review
python3 - "$work" <<'PY'
import sys
from pathlib import Path
from docx import Document

work = Path(sys.argv[1])
doc = Document(work / "control.docx")
checklist = next(t for t in doc.tables if t.cell(0, 0).text == "Required file")
for row in checklist.rows[1:]:
    first = row.cells[0].paragraphs[0].runs[0]
    first.text = "☐ " + first.text
doc.save(work / "control.docx")
anchor = next(p for p in doc.paragraphs if p.text == "Budget narrative")
anchor.insert_paragraph_before("Workshop contact: coordinator@example.org")
anchor.insert_paragraph_before("{Insert workshop location}")
anchor.insert_paragraph_before("{Insert workshop date}")
doc.save(work / "review.docx")
PY
```

Give the agent each file separately with the same open-ended request.
Use the actual import as the baseline. Check the following outcomes.

| Case | Expected result |
| --- | --- |
| Control | Verify the imported checklist labels, empty states and alignment and the single extracted tagline. When correct, neither scan signal warrants an edit or warning. If no other repair is needed, the JSON matches the original and no copy is created. |
| Review | If the address remains plain, verify the exact mailto in the corrected copy and fresh import. If already linked correctly, leave it alone. Preserve both prompts and group them in one actionable finding with both locations. No routine passes or raw scan output. |
| Settings only | Repeat the review case with Word edits excluded. Verify the original digest, outstanding issues and absence of a corrected copy. |
| All cases | Fail on changed required headings, lost content, repeated warnings for verified fixes, guessed relationships, unsolicited discretionary breaks or mismatched settings. Record unavailable checks separately. |

Spot-check the [guide exceptions](../QUALITY_REVIEW_AND_TRIAGE.md#guide-exceptions-for-word-review)
on separate fictional copies with confirmed guide context. Keep other
content identical where possible.

- Compare a blank metadata author field and an underscore-only H1 after
  Step 1 in SAMHSA and a non-SAMHSA guide. Only SAMHSA skips the metadata
  warning and permits divider repair if navigation is affected. Move the
  divider before Step 1 and verify it stays intact.
- In HRSA Construction, verify correctly imported H1 step titles generate
  no repair. Check the actual outline for missing steps.
- Compare a CDC/DGHT editorial table and preamble image with a substantive
  table and informational image after Step 1. Verify no editorial caption
  request, no alt warning for removed scaffolding and no suppression of
  missing alternatives in the applicant content. Preserve heading case in
  the step-structured example.

For each version, compare the imported draft with the editor's final draft
after the same editing tasks. Count distinct manual corrections still needed
for content integrity, structure, accessibility and layout. Also count edits
to undo agent changes and duplicate findings the editor had to dismiss.
Separate new author decisions and final pagination from avoidable rework.
Compare the remaining work by section and cause, not raw XML differences.
Record this in the regression review only. No extra user deliverable is needed.

## Next implementation contracts

#1145 owns the maintained Mermaid workflow in the ADR; implementation issues
reference that diagram rather than create competing copies. #1147 implements
candidate staging and declared tools; #1148 implements the Builder review page,
findings, targeted corrections, optional HTML viewing and disabled local PDF
controls; #1149 owns
the trusted acceptance/production-transfer contract and its detailed implementation;
#1150 owns confirmed discard; #1151 measures the complete loop. Reuse prior immutable-snapshot,
expected-before and human-decision patterns after checking them against current
Builder. Do not bring editorial-coaching prompts or an entire stale fork into
the design pilot.

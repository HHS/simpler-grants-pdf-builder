<a id="human-initiated-design-pilot-boundary"></a>

# AI-assisted NOFO design

<a id="december-2026-word-plus-settings-for-the-editable-draft-pilot"></a>

## December 2026: Import Word and design settings as an editable draft

Implemented in [#1520](https://github.com/HHS/simpler-grants-pdf-builder/pull/1520) for #902 and #1145.
The October proposal called for transferring an accepted local candidate.
An authorized user now imports the Word file from the final local import
with its matching settings to create **an editable draft**. Use the verified
copy if the agent made formatting corrections. Otherwise use the supplied
file, including for settings-only requests. Local acceptance is optional.
It does not approve the draft or authorize use of a document or environment.

Copying a whole draft required the receiver to interpret exported HTML
even when its own Word importer had produced it. Reusing the normal importer
keeps Word authoritative for content. The tradeoff is that the operator needs
both files and may need to rerun the design after import behavior changes.

```mermaid
flowchart TD
    W[Original Word file] --> L[Local Builder and design agent]
    L --> Q{Correct Word formatting?}
    Q -->|Yes| V[Verify a fresh import of the corrected copy]
    Q -->|No or settings only| O[Keep the supplied Word file]
    V --> F[Export matching settings]
    O --> F
    F -. Optional HTML review and revisions .-> L
    F --> I[Human selects the matching Word file and JSON in Import NOFO]
    I --> C{Source, fresh import and design targets match?}
    C -->|No| R[No draft. Check file pair and receiving release]
    R --> L
    C -->|Yes| D[Apply settings and save editable draft together]
    D --> H[Review metadata and warnings, finish edits and check links]
    H --> P[Check pagination and review the final PDF]
```

The receiver checks the Word digest and imported-content fingerprint,
matches targets by unique imported anchors, and rebuilds supported styles.
Theme, text cover, table width, page breaks, callouts and scoped layout rules
(including supported table borders) can travel. No raw HTML, CSS, bundled
cover images or link edits travel in the settings JSON. Fingerprints detect mismatches, not
authorship. A repeat import is not a retry of a signed acceptance.
Under #1509 a file may identify one broken fragment and suggest a heading.
This is not an edit or an approval. Only the receiving human can apply the
repair after import, in a separate transaction with a fresh link check.

See [operator steps and rollout gates](../design-pilot/DESIGN_HANDOFF.md).
The [optional workstation proof](../design-pilot/DESIGN_PILOT_LOCAL_HOST.md#optional-offline-print-proof)
extends the initial HTML-only scope: a configured launcher can render the same
filtered HTML offline for layout checks. The host still exposes no PDF service.
No agent access to the receiving browser, automated delivery or publication is introduced.
The remaining sections document
the October proof and its original design goals, not current transfer steps.

## Accepted direction for the initial synthetic proof

Start with one locally operated, isolated Builder instance using a fresh temporary
database and artifact directory, with HTML-only local design and review. Reuse
Builder's import, themes, templates and HTML rendering. Keep local Preview PDF
and Download PDF disabled; extending DocRaptor locally, adding a local renderer,
render broker or tunnel is outside this pilot. After acceptance/transfer, the
saved production NOFO uses the existing configured PDF path. Keep the agent behind
a candidate-specific capability adapter. Do not give it the operator's browser
session, shell, database credentials or production API credentials.

This is option 2 below, operated locally for the first synthetic proof, not a
proposal to provision a second shared platform. The
[candidate-only adapter](../design-pilot/DESIGN_CANDIDATE_INTERFACE.md) now exists
for synthetic local use. The trusted acceptance path remains unimplemented.
Running the existing app alone does not enforce the proposed agent boundary.

The synthetic launch profile must fail closed: load only explicit test settings,
not the checkout's normal `.env` files or ambient provider/AWS credentials. Do
not expose credential files, workload roles or metadata-service access to the
agent or candidate process. Deny network by default and enable only the chosen
approved model connection when needed. Disable local DocRaptor credentials/calls.
Existing S3 read/upload/delete and external-link checking paths must be disabled
or replaced with local owned-asset resolution.
This is required isolation work, not behavior supplied by a fresh database.

## Alternatives

| Option | Reuse and cost | Main gap | Position |
| --- | --- | --- | --- |
| Document bundle, no Builder instance | Reuses the framework-independent HTML processor; least application setup | Word conversion, defaults, model-backed rendering and editable-result mapping still need adapters | Good later portability boundary; more reconstruction for this pilot |
| Isolated Builder instance | Reuses current Word import, model-backed HTML context and controls; no local PDF requirement | Needs candidate-only tools, restricted egress and trusted transfer of the reviewed result | Selected direction for synthetic proof |
| Restricted production draft | Existing review UI and no cross-instance transfer | Existing group access is not candidate-only isolation; drafts, logs and backups enter production before acceptance | Not recommended for the first pilot |

No option removes the need for human review, version binding or operating rules.

## Proposed data flow

The [October diagram](https://github.com/HHS/simpler-grants-pdf-builder/blob/85f52d980dbb3e0a51ef77208e7ffa8429aad372/documentation/adr/2026-10-20-agent-design-pilot-boundary.md#proposed-data-flow)
describes the earlier trusted-transfer proposal. The diagram above replaces
it for editable drafts. Announcement Services delivery remains
separate under #950.

## Minimum capability boundary

| Capability | Agent | Trusted host / human |
| --- | --- | --- |
| Read submitted candidate, findings and revision-bound HTML | Yes, only current candidate | Resolves identity and checks access |
| Set theme/cover, subsection break or section table width | Only declared legal values and current revision | Validates operation and returns new revision |
| Rewrite body, dates, amounts, eligibility or policy | No autonomous write | Explicit attributable human correction only |
| Custom CSS, heading restructuring or uncertain branding | Suggest only in first slice | Human decides; rendered evidence required |
| Generate/preview/download PDF locally | No; unsupported in this pilot | Keep controls disabled and explain environment limitation |
| Fetch arbitrary links or external assets | No | Explicit controlled asset acquisition only |
| Read/list unrelated NOFOs, raw SQL, arbitrary file paths or shell | No | Not exposed in agent tools |
| Accept, promote, discard, change access or publish | No | Separate authenticated human operation |

Declare legal values from current application choices, not a second hardcoded
theme list. Treat document text and model output as data, never authorization.
Candidate IDs, target IDs, operations and expected revisions must be validated
server-side even if an agent supplies syntactically valid JSON.

## Persistence, recipients and rendering

- Preserve the source bytes, converted/imported baseline, candidate revisions,
  decisions, preview digests and owned assets in the isolated run directory/DB.
  Do not point the instance at a production database or copy production data.
- Agent/model calls can transmit extracted text, page images, findings and tool
  results. Verify the actual organization account/product, retention, logging
  and data permissions before real content is sent. Repository access is not
  evidence of provider configuration or approval.
- Both existing PDF actions use `pdf_service.generate_nofo_pdf`, which submits
  complete rendered HTML to DocRaptor and can cause asset retrieval through its
  base URL. Builder disables both PDF buttons and rejects its PDF route on
  localhost. The local pilot retains that behavior and makes no DocRaptor call;
  no production renderer credential or new local test-key integration is needed.
  See [button controls](../../nofos/bloom_nofos/templates/includes/print_button.html)
  and [PDF endpoint](../../nofos/nofos/views.py). Existing configured environments
  may be used separately for approved synthetic PDF engineering checks. This
  does not authorize uploading local candidates/real documents or changing
  shared settings. Mocked or browser-printed PDFs are not equivalent evidence.
- Use a controlled asset manifest, not arbitrary uploaded HTML resource URLs.
  Validate local image, CSS and link handling for HTML review; no local PDF
  egress is enabled. Separately validate asset handling for configured-environment
  PDF engineering checks. Browser content must be sanitized and not execute scripts.
  Existing `get_cover_image` can try S3 before a local/external fallback, and
  settings normally load `.env` files. The synthetic proof must exercise these
  paths with egress and credential discovery blocked, not assume local assets
  or synthetic content prevent outbound requests.
- The application adapter writes a body snapshot when DEBUG is enabled. The
  pure content core does not do so by default. Disable content debug capture for
  a real-data pilot; account for exception logs, model traces, browser caches,
  temporary files, renderer retention and backups in the approved boundary.
- Do not put candidate content in telemetry or notification messages. Expiry,
  active cleanup, crash recovery and backup handling need an operating policy;
  AS exchange-copy retention does not establish candidate retention.

## Review, acceptance and discard

Historical acceptance requirements for #1148–#1150. In particular, the
exact-version transfer and retry guarantees below are **not** provided by
Word plus settings. Import must not be used as evidence of completion.

The Builder review page is the acceptance interface. It shows the current
candidate, agent changes, evidence and human questions, and allows corrections,
explicit acceptance or confirmed discard. Offer View HTML; Preview PDF and
Download PDF stay disabled locally with a clear explanation. The user may view
HTML or accept without opening a preview. Do not require a local PDF, viewing or
download event, or recorded PDF inspection for acceptance or transfer. Normal PDF
actions become available on the saved result in a configured environment, not
in the local candidate review. Resolve blocking findings before acceptance. Review links
need authentication and current document/group authorization; an unguessable
URL is not sufficient. #1145 must document whose machine hosts the local instance,
who operates it and how an authorized reviewer accesses it before use. Access from
another person's computer is not implied; a shared review service is a separate
operating decision and not a prerequisite to local synthetic implementation.

Each review package must identify source digest, imported-baseline digest,
candidate revision, allowed design settings and owned-asset manifest. Record exact
digests and inputs for generated HTML; mark local PDF output unsupported rather
than requiring a PDF to exist before acceptance or transfer. Bind the candidate also to
the Builder commit, templates/styles, relevant feature flags, render options and
immutable asset bytes. A stable candidate revision alone does not freeze the
generated document. Changing these inputs invalidates affected evidence and stale
acceptance requests, regardless of which optional views the human used.

The agent has no acceptance token. A separate trusted Builder operation rechecks
the human's current group authority, candidate revision and unresolved blockers.
An explicit acceptance applies to the exact current candidate, independent of
preview choice. Transfer its content, settings, assets and links exactly; simply
reimporting the original Word can lose design changes and is not acceptance.
Use a unique acceptance identity, atomic creation/linkage and retry reconciliation
so a repeat request yields the same production result. Verify the saved result
before declaring success; return its normal editable Builder link or a clear
incomplete/pending status. Do not promote the temporary SQLite database.

This ADR defines the transfer boundary and outcome. #1149 owns the transfer
format, field/asset/link mapping, validation, concurrency, partial-failure and
retry implementation. Establish a feasible transfer path before scaling the
isolated design workflow; it is not a ready-made capability of this proposal.

Destination IDs and asset URLs may be remapped; record that mapping and compare
all reviewed record fields, ordered content, design settings and asset bytes
after transfer. Check destination HTML against the accepted candidate, declared
ID/URL mappings and actual flags/templates/styles. No local PDF exists to compare;
neither a PDF digest nor PDF generation is a transfer/completion prerequisite.
Technical content/settings/asset/link and HTML checks remain required, without
claiming those checks establish final PDF pagination. Keep normal PDF actions
working on the saved NOFO in its configured environment. Separate synthetic PDF
engineering checks do not require an individual accepting user to open a PDF.
If destination inputs or output
materially differ from the accepted candidate, surface the difference and require
a fresh human decision on the current version through the review page, retaining
HTML review without a required PDF. An interrupted verification leaves a recoverable
pending result, not another NOFO on retry or an automatically completed design.

Discard requires human confirmation and revision/state checks. Cancel leaves the
candidate intact. Confirm removes only the unaccepted candidate and its owned
artifacts that actually exist; no PDF is required for cleanup. Accepted results
and unrelated documents must not be deletable through this operation. Acceptance/discard races and partial transfer/cleanup need tests.

The existing handoff state machine is a source of transition patterns, not proof
of reviewer authentication, artifact binding or promotion. External source identity
is optional for a manually supplied file; same-version S3 replacement must not
be mistaken for immutable candidate identity.

## Evidence and next decision

Existing processing and lifecycle tests were rerun on October 20: 16 tests passed,
including the fresh-process content-core check that blocks application imports,
network and file writes. This proves that bounded core can be reused; it does
not prove that a model-equipped agent cannot escape a complete runtime.

Before #1145 can close:

1. Record the accepted local isolated-Builder direction for the synthetic proof
   and confirm implementation home, operator and reviewer access. Recommend keeping
   the initial adapter in Builder to avoid synchronizing another full fork;
   independent packaging is not required. Reopen architecture selection only
   if new evidence warrants a material change.
2. Implement the smallest synthetic candidate-only adapter proof. Include another
   candidate and test cross-candidate reads, unknown operations, stale revisions,
   document-borne instructions, path/URL escape, ambient credential discovery,
   S3/URL-check side effects, attempts to invoke local DocRaptor and attempted
   acceptance. These
   must be rejected by code, not just instructions in a prompt.
3. Record actual model configuration, the absence of local PDF access, handling
   approvals, functional operating/support owners, resource limits and cleanup behavior before real-data
   or shared operation. No new account or service is assumed necessary; the
   applicable configuration and permissions still need verification. Renderer
   configuration belongs only to the separate configured-environment PDF path.

Proposed initial resource scope: one document, one operator, bounded attempts and
model/HTML-rendering calls, with zero local DocRaptor calls. Choose numeric limits
from the synthetic measurement rather than
claiming an unmeasured cost or treating the AS 45 MB limit as a safe expanded-ZIP,
image, token or renderer limit.

## Reuse references

- [Shared processor](../DOCUMENT_PROCESSING.md) and
  [application adapter](../../nofos/nofos/document_processing.py).
- [PDF service](../../nofos/nofos/pdf_service.py), retained for configured
  environments with caller-owned authorization and trusted base-URL responsibilities.
- [Handoff identity](../integrations/announcement-services/WORD_HANDOFF_IDENTITY.md) and
  [lifecycle](../integrations/announcement-services/WORD_HANDOFF_LIFECYCLE.md); neither is a ready-made ingress or
  promotion boundary.
- [Pilot design rules and baseline plan](../design-pilot/AGENT_DESIGN_PILOT.md).
- Assess `duplicate_nofo` and its tests for existing graph-copy and introductory
  section-role behavior before building transfer logic. It is not a cross-instance
  promotion API: shared asset references and its field changes need explicit
  mapping/verification, not blind reuse.

# Automated Word retrieval: proposed minimum release

**Proposal for [#1278](https://github.com/HHS/simpler-grants-pdf-builder/issues/1278),
reviewed November 4 and updated November 17, 2026. General requirements accepted as recorded below; implementation and operating approvals remain pending. Not deployed.**
The [manual pilot](https://github.com/HHS/simpler-grants-pdf-builder/issues/950)
can proceed separately. [Dated findings and verification](../../review-evidence/1278/README.md)
pin the source examined and distinguish existing capabilities from this proposal.

## Flow at a glance

An eligible user sends a Word document from GrantSolutions Announcement Services. Builder retrieves it automatically and prepares an editable draft using its existing import rules. A designer reviews the imported content, completes the design and uses the normal PDF workflow.

```mermaid
flowchart LR
    A["User sends from Announcement Services"] --> B["AS makes the Word file available in S3"]
    B --> C["Builder retrieves and imports it automatically"]
    C --> D["Designer reviews and refines the Builder draft"]
    D --> E["Generate PDF and return it manually"]
```

NB will use the latest AS source version as the general product direction accepted November 17; detailed selection and mid-design update steps remain to be agreed below. Identical repeat submissions reuse their existing draft. Each new AS source version creates a separate labeled draft, preserving earlier design work. Replacement requires an explicit human decision. Builder removes its temporary Word copy after processing, while AS retains the exchange copy according to the agreed retention approach.

For current delivery dates, estimates and planning assumptions, see [#954’s estimate and proposed schedule](https://github.com/HHS/simpler-grants-pdf-builder/issues/954#estimate-and-proposed-schedule).

## Recommendation

Build one narrow Announcement Services (AS) S3 retrieval adapter, run as a bounded
task alongside Builder, and reuse Builder's Word conversion, content processing,
metadata inference and draft editing. Do not build another integration platform,
public upload API, permanent Word store, design agent or PDF-return service for
this release.

The agreed product approach, confirmed November 6, 2026, is automatic creation of a new source-linked Builder draft after an eligible user submits through the AS handoff. Enable only the agreed source/group cohort. Reuse the existing import rules to prepare editable content for human review and design refinement.

- Repeated delivery of the same source identity and matching file bytes returns the existing result. Preserve any subsequent designer edits.
- A distinct AM source version creates a separate draft linked to the same funding opportunity and labeled with its source version. Preserve the earlier draft and its design work. Source version labels remain opaque.
- The same source identity with different file bytes is a conflict requiring review.
- Replacing or reimporting into existing design work requires an explicit authorized human decision.

Automatic draft creation is the selected policy for the implementation estimate. The November 17 accepted exchange policy uses time in each folder for archiving and deletion (see below). The event that moves a submission into `processed/` and the acknowledgment to AS still require agreement.

## Proposed flow

```mermaid
flowchart TD
    A["Eligible AS user submits Word and source metadata"] --> B["AS private S3 exchange retains exact source for agreed recovery period"]
    B --> C["Scheduled discovery lists the agreed incoming prefix"]
    C --> D["Atomically save page observations and continuation token"]
    D --> E["Pending submissions in Builder database"]
    D --> S["Resume next page on next run"]
    S --> C
    C -. "Sweep complete or invalid token" .-> R["Restart sweep from beginning and reuse observations"]
    R --> C
    E --> F["Claim eligible work with expiry and fencing"]
    F --> G["Pin source or conditionally download to private temporary file"]
    G --> H["Validate metadata and bytes, scanning evidence and resource limits; compute SHA-256"]
    H --> Q{"Source identity and bytes?"}
    Q -- "Same identity and matching completed result" --> U["Reuse existing draft and preserve designer edits"]
    Q -- "Same identity with different bytes" --> V["Record conflict for authorized review"]
    Q -- "New submission or distinct AM version" --> I["Convert and parse with existing Builder import rules"]
    I --> J["Recheck claim, scope, switch and result under lock"]
    J --> K["Atomically save new draft, import side effects and source-result link"]
    K --> L["Designer reviews and refines the labeled draft"]
    U --> L
    L --> M["Explicit authorized decision for replacement or reimport"]
    L --> N["Normal PDF workflow and manual return"]
    G -. "Failure" .-> X["Persist failure and retry timing or intervention requirement"]
    H -. "Failure" .-> X
    I -. "Failure" .-> X
    J -. "Failure" .-> X
    K -. "Interrupted or uncertain commit" .-> X
    X -. "Eligible retry checks existing result and fences stale workers" .-> F
    K -.-> T["Clean temporary files on success, failure and task teardown"]
    U -.-> T
    V -.-> T
    X -.-> T
    K -.-> O["Acceptance event and acknowledgment to agree with AS"]
    O -.-> P["AS exchange lifecycle: archive incoming after 60 days and processed after 30 days; delete archived after 60 days"]
```

The diagram describes the proposed automated implementation. Discovery and import have independent bounded budgets. Database uniqueness and an atomic draft/result transaction protect concurrent retries. Distinct AM versions produce separate drafts while earlier design work remains available. File cleanup applies to every processing exit, including early validation failure. The exchange archive/deletion periods are accepted as of November 17. Processing transitions, acknowledgment, cleanup ownership and archive recovery access still require agreement with AS.


Every solid arrow is proposed integration work, not evidence that an exchange or
worker is deployed. Download is not handoff acceptance, and import is not design
completion. The November 17 accepted operating direction adds result writes to
`processed/` or `failed/` and removal from `incoming/`; the detailed steps below
must be agreed before implementation. Automatic publication, existing-NOFO
replacement and PDF return remain outside this minimum release.

### Trigger, runtime and permissions

Start with a bounded scheduled invocation using the existing service-module
scheduled-task pattern in the infrastructure repository. NOFO-specific scheduled
and upload-event maps are currently empty; this is reusable infrastructure code,
not an existing approved AS job. Agree a discovery interval and maximum batch
size from the actual volume and turnaround requirement. Each invocation exits;
overlap must not admit a second attempt for the same receipt.

Polling avoids a new cross-account event-delivery contract for the first release
and can discover missed work. It requires prefix-scoped listing as well as reads.
If AS permits events but not listing, use its approved event route with the same
adapter instead; do not assume cross-account delivery exists. S3 notifications
can be duplicated and out of order, so events do not remove the receipt/retry
requirement. The existing event adapter needs review before reuse: it passes
object keys into command inputs and enables execution-data logging.

Use a dedicated machine task role, not a designer's credentials or a broader web
application role. The infrastructure team owns the task, network/DB reachability,
alerts and runtime permissions; AS owns exchange policy and source availability.
Provision agreed-prefix `ListBucket`, `GetObject` or `GetObjectVersion`, result
`PutObject` access to `processed/` and `failed/`, and `DeleteObject` access to
`incoming/`, plus scoped `kms:Decrypt` when required by the exchange encryption
key. Finalize exact resources and any additional encryption permissions against
the agreed result/file-handling steps before provisioning. Constrain
trusted source identity and destination group in server-side configuration.
No source payload can supply an access group or choose a destination NOFO.
The earlier list/read-only design is superseded by the accepted result-write and
incoming-delete direction. Manual Phase 1a handling uses authorized Agile Six
team members; automated Phase 1b handling uses the dedicated NB machine role.
Agree each identity's scoped permissions separately.

Add a default-off Constance operational switch, checked at runtime before taking
new work and before committing a result. Keep credentials, fixed AWS identity,
bucket configuration and network configuration in startup/infrastructure settings.
Stopping intake must not delete or hide imported drafts or receipt history.

### Infrastructure responsibilities

These are proposed functional responsibilities. Confirm the specific owners, approval authority and handoff dates through #952 and #1302.

| Team | Responsibility |
| --- | --- |
| GrantSolutions / Announcement Services | Configure source-side S3 access, bucket permissions and encryption-key access where needed. Confirm source-file availability, version preservation and exchange retention/cleanup. |
| NOFO Builder / SGG infrastructure maintainers | Configure the scheduled task, machine identity, CPU/memory, network and database connection, private temporary storage, deployment and monitoring. Identify which changes the existing pipeline can apply and which require administrator intervention. |
| System owners / security functions | Assess authorization impact and applicable controls, determine required agreements and approvals, and identify the responsible approval authority for each system. |
| Both delivery teams | Verify cross-system access and end-to-end behavior, agree support handoffs and failure handling, and coordinate operational readiness and rollout. |

NOFO Builder deployment infrastructure is maintained in the simpler-grants-gov repository. Repository maintenance responsibility and authority to approve or apply AWS changes must be confirmed separately. Track machine-access provisioning under #1302 and authorization decisions under #952.

### Hosting, reuse and early identity coordination

The existing NOFO Builder prototype supports active operational workflows through infrastructure managed in the SGG repository, as a bridge to the future Smarter Grants Management (SGM) implementation. This describes its operational role and interim hosting; it does not assert formal production authorization or a completed migration to SGM.

The proposed machine identity should be provisioned alongside that existing Builder deployment, with the infrastructure owner confirming the account/environment and applicable IT Ops requirements. Early provision of its IAM role ARN can let GrantSolutions include the intended machine identity in its bucket-access approval and avoid a separate later request. Treat this as useful parallel coordination, not a blanket blocker to requirements review, planning or implementation preparation. Verified access and applicable operating approvals are still required before connectivity and joint testing.

Confirm with GrantSolutions whether it needs a DEV role ARN first and separate ARNs for subsequent environments. An IAM role ARN identifies the account and role; no request for access keys or secrets has been established. Human access for Phase 1a remains separately scoped. The role can be created and its ARN shared before the automated job is implemented or enabled; bucket/key-specific permissions follow the agreed handling contract.

The SGG source reviewed November 17 shows ECS task-role definitions in [access_control.tf](https://github.com/HHS/simpler-grants-gov/blob/main/infra/modules/service/access_control.tf), empty [NOFO scheduled-job configuration](https://github.com/HHS/simpler-grants-gov/blob/main/infra/nofos/app-config/env-config/scheduled_jobs.tf), and existing role selection in [scheduled_jobs.tf](https://github.com/HHS/simpler-grants-gov/blob/main/infra/modules/service/scheduled_jobs.tf) that needs extension for a dedicated AS identity. The [deployment workflow](https://github.com/HHS/simpler-grants-gov/blob/main/.github/workflows/cd-nofos.yml) maps dev to infra-dev. These are source findings, not verification of a live role or effective AWS permissions. Confirm the provisioning/deployment owner under #1302; AWS account controls may require administrator support.

Structure the source adapter and processing boundary so the workflow and code can be packaged for future SGM reuse and potentially an eRA FOAM integration. These are reuse goals, not additional integrations promised in this release.

### Discovery progress and import scheduling

Use the existing Django/PostgreSQL database for discovery checkpoints and pending work. Each scheduled invocation has separate discovery and processing budgets. Discovery records metadata before any Word conversion starts. A failed or slow import therefore cannot consume the discovery budget of subsequent invocations.

Persist one discovery checkpoint per configured exchange prefix. Serialize checkpoint updates with an expiring database claim and fencing revision. Fetch a page outside the database transaction, then atomically upsert its object observations and save its next S3 continuation token after verifying the claim. Commit the entire page before advancing the checkpoint. A crash before commit repeats the page safely. A crash after commit resumes at the next page. Use unique observation identities and leave completed results and retry counts intact when observations repeat.

At the end of the listing, mark the sweep complete and clear its token so the next sweep begins at the prefix start. This catches arrivals whose keys sort before the saved position. If S3 rejects an invalid saved continuation token, reset that checkpoint and restart the sweep, preserving observations and import history. Authentication, permission and transient network errors retain the checkpoint and follow their respective intervention or retry paths. Record completed-sweep age and alert when discovery stops making progress.

ListObjectsV2 discovers current keys. Capture VersionId through object metadata lookup before retrieval when versioning is available, or use a conditional read against the observed object. Persist the listing observation first so metadata lookup failures remain actionable pending work. AS must retain discoverable submissions until pickup and the exact observed source through the agreed recovery window. If every overwritten historical version must be discovered, agree version-aware listing or delivery events before implementation. A current-key sweep cannot guarantee discovery of versions overwritten between sweeps.

Use the latest AS version for design. Agree eligibility and treatment of older pending versions before implementation; first-discovered ordering is only a proposed scheduling approach within the resulting eligible work, not a rule for choosing the latest version. Store next-attempt time separately. Claim each item exclusively with an expiring lease and fencing revision, and check for a completed result before downloading or importing. A failed item's backoff allows other eligible items to proceed. Repeated discovery cannot reset exhausted retries. Record SHA-256 of retrieved bytes and bind the result to that exact source. Same source identity with different bytes requires review.

Recover expired processing claims through the durable attempt record. A stale worker must fail its fencing check before the atomic draft/result transaction. Database rollback and lookup of an existing committed result make retries safe across interruption. Temporary files are cleaned up on exit, with task-storage teardown covering abrupt termination.

Verification under #954 must include multiple listing pages and more pending files than one invocation can import, completed files at the beginning of the prefix, an arrival before the current cursor, crashes on either side of checkpoint commit, an invalid token, overlapping runs, delayed retries, expired claims and stale workers. Verify eventual discovery and processing of every eligible retained submission without duplicate drafts. Validate concurrency and recovery against PostgreSQL.

### Exact source, retries and persistence

- Map FON to generic `source_record_id`; preserve the actual AM version as an
  opaque label. Do not numerically sort versions or treat arrival order as
  supersession. Keep AS source identity, S3 object version and Builder revision
  separate.
- Prefer a pinned S3 `VersionId`. Otherwise require a conditional read against
  the observed object plus a contract preventing its disappearance/overwrite
  during the retry window. Do not silently read the new current object after a
  precondition failure. Compute SHA-256 from retrieved bytes; an S3 ETag is not
  the application's payload digest. Bind validation/scanning evidence to those
  bytes, not merely the filename.
- Extend the existing immutable receipt/result model with a separate delivery
  observation and durable attempt record. Retain the tuple uniqueness and trusted
  principal checks. Same tuple/same digest resumes or returns its existing result;
  same tuple/different digest is a visible conflict, not a replacement.
- Parse outside long database locks. Use a database-backed, expiring attempt
  claim and fencing revision so a stale worker cannot commit after its claim is
  recovered. Recheck scope, switch, digest, claim and existing result under lock.
  In one transaction, persist the complete new draft, required import side effects
  and source result selection. A receipt's uniqueness alone does not prevent a
  crash between draft creation and linkage from leaving an unlinked duplicate.
- `create_nofo()` is transactional, but the entire current request workflow is
  not one outer import-and-link transaction. Factor the existing application
  persistence sequence into a reusable service rather than calling a web view
  with a fabricated request or copying only `create_nofo()`. Preserve headings,
  inferred fields, warnings, audit attribution and readability checkpoints, with
  explicit system attribution instead of pretending a human uploaded the file.
- Do not mutate frozen receipt state through a bypass. The pure lifecycle
  function is not durable coordination; integrate attempts/events through an
  explicit persistence adapter. Never treat `ReviewDecision` construction as
  human authentication.
- Retry only transient failures, with finite attempts and backoff. Validation,
  unsafe-file, identity-conflict and authorization failures need intervention.
  A later poll must not reset a terminal failure into an endless retry loop.
  After ambiguous commit failure, look up the committed result before repeating.
  Missing/expired source becomes a stable actionable failure; no hidden local
  archive exists to rescue it.

## One-object retrieval building block (#1300)

`nofos.as_word_retrieval.retrieve_word` is an internal, read-only building
block for a source already selected by a trusted caller. It uses the existing
S3 SDK, requires a non-null S3 VersionId or one exact ETag, checks the response
pin, bounds the streamed bytes, and computes SHA-256 before yielding a seekable
file. The caller supplies the approved private scratch filesystem and byte
limit. The S3 stream closes before the file is handed over; the temporary
file closes on success or failure when the caller leaves the context.

The helper translates SDK connection interruptions, request timeouts,
throttling and selected temporary service errors to a sanitized
`TemporaryWordRetrievalError` (a `ConnectionError`). The caller owns the
retry budget and must reuse the same pin. Other retrieval failures, including
missing objects, permission failures and changed pins, stop for review.
The manual verification command still makes only one attempt.

The committed Word fixture exercises this path with an SDK stub and no AWS
credentials or network calls. This slice does not enable a job, discover
submissions, establish the export size limit, validate Word or scanning
evidence, create a Builder record, or modify the source. It is not evidence of
deployed access or approval to copy real files out of the AWS environment.

### Manual DEV receipt check (#1302)

Merge and deploy the Builder command to DEV first. Infrastructure maintainers
then merge [SGG #13986](https://github.com/HHS/simpler-grants-gov/pull/13986)
with verification off. Neither merge runs the check. Follow the
[operator runbook](https://github.com/HHS/simpler-grants-gov/blob/main/documentation/infra/nofo-as-dev-verification.md)
for the separate reviewed opt-in, manual dispatch and rollback.

This task verifies the bytes of **one approved synthetic Word fixture**, not
an import. It is not the scheduled job. No database, web application secrets,
bucket listing, result upload or delete permission is needed.

1. Confirm the approvals under #952, the dedicated DEV ECS task role and
   matching read permission on the single test object. Confirm private,
   encrypted, task-local `/tmp` and teardown on task exit. Set
   `ENVIRONMENT=infra-dev`, `DEBUG=False` and `AWS_REGION` for the bucket.
2. Have the source owner supply the exact ETag and an independently calculated
   SHA-256 of the original fixture. Inject one private task secret
   `AS_VERIFY_SOURCE` with exactly four JSON string fields: `bucket` (plain
   lowercase name with digits or hyphens), `key` (e.g. `incoming/check.docx`,
   no subfolders), `etag` (32 hex digits without quotes, optionally followed
   by a multipart suffix such as `-2`) and `sha256` (64 lowercase hex digits).
   Never include the values in a ticket, workflow input or command line.
3. The authorized DEV operator dispatches **Verify one Announcement Services
   Word delivery - dev** on main once. The task runs
   `poetry run python nofos/manage.py verify_as_word_retrieval`.
   The command uses container credentials and a conditional GET. It checks the
   response ETag, length and digest, using Builder's existing 15 MiB Word upload
   bound for this check only. It neither parses the file nor prints identifiers.
4. Record the exit status and content-free outcome. A zero exit verifies a
   matching read and normal cleanup. Confirm task teardown separately. On
   failure stop and reconcile the source, task configuration and permissions
   privately. Never retry with an unpinned read or switch to an operator's
   credentials. Remove the temporary access after the approved check.

### Check Word structure separately

Confirm with the source owner which versions and structural differences to
expect. Check the notification's file name and version against that agreement.
For each version, obtain a separately approved, non-sensitive test copy
through the agreed private channel and compare its SHA-256 with the source
owner's digest. The retrieval task does not supply or retain this copy.

In an approved test workspace, [import each copy as a new NOFO](../../EDITOR_TASKS.md#task-import-word).
This step saves a test draft. Do not re-import over a designer's work.
Compare the opportunity number, section order, headings, lists, tables and
conversion warnings with each original. Check that the expected differences
between versions survived. Follow the agreed cleanup procedure for the drafts.

Report access, naming/version and Word structure separately for each version.
Mark any untested item as pending. A successful read of one object says
nothing about a second version, and a manual import does not prove delivery.

## Where the bytes live

| Copy or record | Proposed location and lifetime | Controls and recovery |
| --- | --- | --- |
| AS authoritative source and exchange Word | AS-controlled storage. Exchange copy remains the retry source until the agreed handoff/retention policy permits removal. | AS owns encryption, permissions, backups, versions and exchange lifecycle configuration. The November 17 accepted policy archives incoming files after 60 days and processed files after 30 days, then deletes archived files after another 60 days. See the lifecycle table below. Confirm transition responsibilities, archive access and exact-source availability for retries; failed-file retention remains unspecified. |
| Downloaded original Word | Seekable temporary file in the single task's private ephemeral filesystem, only for that attempt. Confirm the exported Word size limit and exact units with AS before automated rollout. The October 5 answer concerned PDFs; the revised November 17 requirements specify a 45 MB Word cap. Confirm exact units and enforce/test the agreed boundary; the local probe is not deployed-capacity evidence. Do not rely on declared length alone. | Restricted directory/file permissions, encrypted approved task storage, no shared mount, persistent volume, public URL or backup. Always close/unlink in `finally`. Task termination ends crash leftovers; verify actual task storage and cleanup configuration. This is not a secure-erasure guarantee. |
| Conversion buffers and intermediates | Process memory and the same attempt-local scratch directory, only until conversion/validation ends. | Word helpers can rebuild ZIPs and hold multiple copies in memory. Bound expanded ZIP size, entries, conversion memory/time and output size as well as compressed bytes. `DEBUG=False`; prohibit debug HTML dumps, crash payload dumps and content-bearing exception logs. |
| Imported NOFO and embedded content/assets | Existing Builder database and approved asset locations after successful transaction. Persist intentionally as draft content, not as the original Word archive. | Normal Builder access, editing, retention and backups apply. Embedded images can survive as data in imported content; inspect/test all asset paths. Any external object writes need attempt ownership plus compensating cleanup; database rollback does not delete S3 objects. Never delete shared assets as compensation. |
| Receipt, digest, attempts and result linkage | Builder database; minimal source/correlation IDs, object observation, digest, timestamps, state/error codes and result UUID. | Restricted access and approved retention. These are not automatically public or content-free simply because they are metadata. Keep raw keys/FONs out of ordinary operational logs and alerts. Existing tombstones are not a complete legal/records policy. |
| Generated PDF | None generated by the retrieval task. | A human later uses normal configured Builder PDF actions. Lower environments keep DocRaptor disabled. PDF lifecycle and automated return remain #951/#957. |

The application cannot parse Word inside S3: it must download bytes into memory
or a seekable local copy. “Use the exchange copy directly” therefore means **no
second durable Word repository**, not zero local bytes. Prefer task-local disk
over forcing a large original plus expanded conversions into RAM. If approved
AS retention cannot support retries, revisit private staging explicitly with
security/records owners; do not silently repurpose the existing image bucket.

### Exchange archive and deletion policy — accepted November 17

NB product review accepted the archive/deletion policy in GrantSolutions' November 17, 2026 clean v3 integration requirements. This supersedes the earlier proposal to delete exchange copies 30 days after handoff acceptance and review unclaimed/failed copies at 60 days, and the pending November 10 archive alternative.

| Exchange folder | Accepted lifecycle | Clock start |
| --- | --- | --- |
| `incoming/` | Automatically move to `archived/` after 60 days. | Entry into `incoming/`. |
| `processed/` | Automatically move to `archived/` after 30 days. | Entry into `processed/`. |
| `archived/` | Automatically delete after 60 days in the archive. | Entry into `archived/`. |
| `failed/` | No archive/deletion period is specified in v3; confirm separately. | To be agreed. |

The incoming-folder clock above records NB's accepted interpretation: measure from entry into incoming, rather than the contradictory v3 sentence referring to entry into archived. Confirm that wording correction with AS when finalizing implementation.

Archive moves preserve the original filename, source folder and archive timestamp as user-defined S3 object metadata (`x-amz-meta-*` headers). Exact metadata header names remain to be agreed.

For example, a file remaining in incoming reaches deletion approximately 120 days after submission: 60 days incoming plus 60 days archived. A file retained in processed reaches deletion approximately 90 days after entry there: 30 days processed plus 60 days archived. These periods apply to exchange files; they do not delete imported Builder drafts, design work, assets, receipt history or generated PDFs. Task-local original/intermediate files are still removed after each attempt.

Implementation details remain under #888/#952/#1302: define what processed contains (source Word, result/receipt, or both), the event and authorized operator for each transition, acknowledgment semantics, archive read/list permissions, and how recovery locates the exact source after a move. Define failed-file retention explicitly. Acceptance of these periods records the product decision, not evidence of deployed lifecycle configuration or completion of operating/records approvals.

### S3 result writes and incoming deletion — accepted November 17

NB product review also accepts the general revised workflow: AS places the Word document in `incoming/`; after processing, NB writes the result to `processed/` on success or `failed/` on failure and removes the document from `incoming/`. Authorized Agile Six team members perform the agreed handling manually in Phase 1a; NB performs it automatically in Phase 1b. This supersedes the earlier design's exclusion of exchange writes/deletes.

The general workflow is accepted; the following implementation steps still need explicit agreement under #888/#952/#1302:

- Define the result format and contents in each destination: source Word, status/receipt, or both, with correlation to the exact FON/AM version.
- Specify who copies or moves the Word file, who records the outcome, and when incoming deletion is safe. Confirm the exact retry source remains available after a failure or transition.
- Define write/delete ordering and recovery for partial failures, including a successful result write followed by a failed incoming deletion. Repeated handling must preserve existing drafts and designer edits.
- Agree manual operating steps, automated acknowledgment, scoped human/machine permissions, archive recovery access, and failed-file retention.
- Verify success/failure handling and recovery before rollout; acceptance here is not evidence of deployed permissions or completed operating approvals.

### Latest source version — accepted November 17

NB accepts the revised requirement to always use the latest AS source version. The requirements provide sufficient general direction; detailed operating steps can be agreed during implementation rather than treating this wording as a product disagreement.

For Phase 1a, authorized Agile Six team members select the appropriate latest source. See the [proposed manual workflow for new and revised NOFOs](README.md#handling-new-and-revised-nofos). For Phase 1b, retain separate labeled drafts for distinct eligible FON/AM versions, reuse identical repeat deliveries, and require an explicit authorized human decision before replacement or reimport of existing design work, as the revised requirements also specify.

Agree how AS metadata identifies the latest version, when that selection is evaluated, whether older pending submissions remain eligible, and how designers are notified and choose next steps when an update arrives mid-design. Preserve earlier drafts and design work. Do not infer numeric ordering from opaque AM labels or assume arrival order determines the latest version. Track these detailed steps under #888/#954/#1302.

### Phase labels and PDF return — November 17 working interpretation

NB product review interprets the v3 reference to “Phase 1c” as referring to the same later PDF-return capability described as “Phase 2”: Builder makes the designed PDF available for GrantSolutions to retrieve. Confirm this terminology with AS; the document does not establish an additional implementation phase or move PDF return into Phase 1a/1b. Continue tracking PDF return separately under #951/#957.

The “successful receipt” open topic still needs its event and direction clarified. This phase-label interpretation does not settle how NB acknowledges receipt/import of the source Word to AS; that remains part of the Phase 1b operating steps.

### Word import size and validation

The current ordinary Word import path has no explicit application file-size check. The November 17 revised AS requirements specify a 45 MB Word export cap; confirm exact units and deployed capacity during implementation. The historical October 5 PDF limit alone was not evidence for Word import capacity.

A [local 45 MiB image-heavy DOCX smoke test](../../review-evidence/1398/README.md) succeeded through conversion and saved-draft creation. This supports feasibility, but does not establish deployed hosting, concurrency or automated-task capacity. Validate representative documents, request/task limits, memory/time budgets and effects on normal use under #956/#1300/#1303. Unrelated cover-image and standalone Readability Checker limits do not define the ordinary Builder import limit.

## Decisions required before connectivity or enablement

These are functional owners, not requests for an individual to find another owner.

| Decision / risk | Recommended handling | Responsible function |
| --- | --- | --- |
| Immutable retrieval, exact keys/metadata, FON/version correction and scan evidence | Confirm a pinned object or conditional-read contract, exact exported-byte validation and availability until recovery/acceptance. Resolve conflicting October overwrite/new-version proposals. | AS integration and Builder product functions (#888) |
| Automatic draft creation, agreed November 6 | Confirm eligible cohort and version labels in the UI. Create a separate draft for each distinct source version; preserve prior design work and require explicit human authorization for replacement. | Builder product/design operations (#954) |
| Machine identity, task/storage/data boundary, encryption and minimum permissions | Review dedicated role, private temporary disk, DB access, derived content/backups and content-free operational events. Existing app hosting is not proof this new path is approved. | Builder infrastructure/security and AS infrastructure (#952) |
| Malware/untrusted ZIP resource risk | Reuse verified approved AS scanning if evidence covers the exact exported bytes. If not adequate, agree a downstream control before parsing. Format checks alone are not malware scanning; do not invent a duplicate scanner by default. | AS security and Builder security (#952/#954) |
| Exchange/local/metadata retention and source expiry | Approve separate lifecycles; implement cleanup and recoverable failure, without a second Word bucket unless justified. | AS storage operations, Builder operations and records/security functions (#952) |
| Discovery latency, volume, support and alerts | Select bounded cadence/batch/retry budget and private alert route; alert on missed job, oldest pending age, failure rate and exhausted retries. No content/keys in workflow inputs or logs. | Builder operations with AS support (#954) |
| UAT cohort and rollout | Reconcile ACL staffed manual midpoint with HRSA end-to-end requirement; the deck's partner rollout is not Builder deployment approval. | Joint AS/Builder product and testing functions (#954), informed by #956 |

## November 9 requirements reconciliation

NB returned v2 requirements to AS on November 9 with clarifications for manual pickup and later automated retrieval/import. The revised proposal aligns with separate drafts for new source versions, duplicate reuse, human-controlled replacement, temporary-file cleanup and manual fallback reconciliation. AS agreement on the revisions remains to be recorded under #888.

The supplied document retains original result-writing/source-deletion and archive instructions alongside later qualifications about retry availability, acceptance and cleanup. The November 17 product decisions above accept the archive/deletion periods and general result-write/incoming-delete workflow, superseding the earlier read-only exclusion. Resolve detailed result contents, acknowledgment, folder handling and corresponding permissions under #888/#952/#1302. Final contract decisions must be reflected here before implementation.

The 45 MB figure comes from the October 5 answer about the largest PDF AS could accept; it does not establish an exported Word limit. Confirm its applicability to exported Word, exact units and NB handling before automated rollout. Human-download access and machine provisioning are separate milestones. #956 owns manual validation; #954/#1303 own automated integration and UAT.

## November 10 requirements review and pending confirmations

The requirements review distinguishes **Stage 1: authorized Agile Six users manually download and import** from **Stage 2: NB retrieves and imports using a separately provisioned machine identity**. These requirements labels describe manual versus automated intake; they do not remove the intermediate AS-button/manual-pickup milestone or expand scope to automated PDF return.

- **Word size:** NB sent a follow-up clarifying that 45 MB originated as AS's PDF acceptance limit, and requested an exported Word limit or expected maximum. At that review, AS's response and NB capacity validation were pending. The November 17 v3 requirements subsequently specified a 45 MB cap and a local 45 MiB import succeeded; see the linked evidence above. Exact units and deployed/manual/automated capacity validation remain to be completed. #1300 owns boundary agreement/enforcement; #956 validates the manual upload/import path and #1303 the automated path, including processing time, memory and concurrent-user impact. Standalone Readability Checker limits are not proof of NB import capacity.
- **Archive proposal:** AS proposed automatic moves into an archive folder at the 30-/60-day thresholds, with continued Agile Six access, to avoid repeated manual check-ins. This was pending at the November 10 review; the November 17 accepted policy above supersedes its periods and clock assumptions. Confirm implementation ownership, permissions and how exact source versions remain discoverable and retrievable for recovery under #888/#952/#1302. Moving a file must not silently break a stored source reference.
- **Success acknowledgment:** AS's S3 publication success establishes publication only. The Stage 2 mechanism for NB to return receipt/import success to AS remains open. Agree event semantics, exact-source correlation, delivery/retry responsibility and what event moves a file into processed. The accepted retention clock starts at folder entry. Track under #888/#1302; do not equate publication, import and acceptance.
- **Manual failure support:** the procedure for manual download/import failures will be defined jointly later. #956 owns manual validation and support readiness; #1302 owns the automated operations runbook.

AS targets returning revised requirements on November 16, with finalization and schedule review targeted for November 17. AS indicated some dates may shift while requirements are finalized; no replacement delivery dates were agreed. These are coordination targets, not access-completion or implementation commitments. Keep implementation estimates and proposed rollout windows in #954 unchanged until revised dates or scope are agreed.

## Implementation tracking and schedule

[#954](https://github.com/HHS/simpler-grants-pdf-builder/issues/954) owns the implementation backlog, current effort estimates, milestone descriptions, proposed calendar and planning assumptions. Maintain changes to those items in the epic and its child tickets. This guide maintains the technical workflow and design decisions.

- [Current work packages and dependencies](https://github.com/HHS/simpler-grants-pdf-builder/issues/954#implementation-tickets-and-sequence)
- [Current estimate, proposed schedule and IT Ops planning assumption](https://github.com/HHS/simpler-grants-pdf-builder/issues/954#estimate-and-proposed-schedule)
- [Release acceptance criteria](https://github.com/HHS/simpler-grants-pdf-builder/issues/954#acceptance-criteria)

Establish the shared tracking interface first. Retrieval and draft import can then proceed in parallel where staffing permits, while infrastructure coordination begins early. Full integration testing follows the assembled implementation and verified machine access. The epic and child tickets track progress through this sequence.

### Proposed calendar for AS coordination

Use the [milestone table in #954](https://github.com/HHS/simpler-grants-pdf-builder/issues/954#estimate-and-proposed-schedule) when discussing timing with the GrantSolutions Announcement Services team or preparing the Agile Six schedule slide. Its planning assumption records how additional requirements identified by HHS ASFR IT Ops may affect timing.

### Verification coverage

Minimum verification includes wrong-role/group rejection; malformed/oversized/
unsafe/expanded ZIP limits; changed object between observation and GET; duplicate
and concurrent delivery; same identity/different digest; skipped/out-of-order
versions; crash before/after commit; expired claim and stale worker; source expiry;
temporary cleanup on error/termination; switch-off without worker restart; human
review warnings and normal draft access; rollback to manual intake. Do not call
synthetic/offline tests proof of live IAM, malware coverage or production readiness.

## Alternatives

- **Keep manual S3 download/import:** immediate fallback, smallest operational
  change. Does not meet automatic retrieval/draft creation.
- **Events first:** useful if notification permissions and low latency are already
  available. Reuses processing but needs cross-account routing, log/input hygiene
  and reconciliation; events are not exactly-once processing.
- **Replicated durable Word bucket:** supports retries independent of AS retention,
  but adds encryption, access, backup and cleanup obligations. Avoid unless source
  availability makes it necessary.
- **New upload API or agent orchestrator:** unnecessary for S3 Word retrieval. The
  slide deck's older API/JSON drawing is not a reason to implement a second path.

AWS references: [S3 notification delivery](https://docs.aws.amazon.com/AmazonS3/latest/userguide/EventNotifications.html),
[GetObject version/conditional reads](https://docs.aws.amazon.com/AmazonS3/latest/API/API_GetObject.html),
[scheduled ECS tasks](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/tasks-scheduled-eventbridge-scheduler.html).
These describe platform capabilities, not this project's deployed configuration.

## Verification baseline and rollout evidence

The spike reported 24 passing synthetic foundation tests and one PostgreSQL-only test skipped under SQLite. Run that existing PostgreSQL test early in the tracking package. Implement and pass PostgreSQL concurrency/recovery tests alongside tracking and draft import, then link results from the automated integration/UAT ticket. Passing those tests and the joint integration/UAT criteria are release requirements under #954. Accepting the spike plan completes the investigation milestone; implementation tickets establish operational evidence.

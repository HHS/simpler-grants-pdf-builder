# Announcement Services integration

## Current manual pilot

[#950](https://github.com/HHS/simpler-grants-pdf-builder/issues/950) owns the current
manual S3 pilot workflow, AS responses and unresolved operating decisions.
[#951](https://github.com/HHS/simpler-grants-pdf-builder/issues/951) covers future
automated PDF delivery, with the delivery contract under
[#957](https://github.com/HHS/simpler-grants-pdf-builder/issues/957). Current PDF
retrieval and return remain manual. Confirmed capabilities do not establish
implementation or approval.

## Handling new and revised NOFOs

**Proposed manual workflow (Phase 1a) for GrantSolutions review.** When a Word
file arrives in S3, the design team expects an AWS email in the Simpler NOFOs
shared mailbox. The table describes what the event means for the team. A
standard S3 email may only identify the file. The team uses the funding
opportunity number (FON), Announcement Module version and current design
status to decide what to do.

| Scenario | Expected email from GrantSolutions (AWS) | Proposed business process |
| --- | --- | --- |
| An agency submits a NOFO for the first time. | **Yes.** A new NOFO is available for design. | The design team retrieves the Word document, imports it into NOFO Builder and begins design. |
| An agency submits a revised NOFO before design begins. | **Yes.** A new version is available. | The design team identifies the latest version and begins design using that version. |
| An agency resubmits the same FON and Announcement Module version, whether or not the content changed. | **No**, if GrantSolutions blocks the submission before it reaches S3. | GrantSolutions blocks the submission and tells the agency a new version is required. If the design team discovers a version conflict, it works with GrantSolutions to resolve it before proceeding. |
| An agency submits a revised NOFO after design has started. | **Yes.** A new version is available. | The design team pauses work on the earlier version, reviews the changes and coordinates with the agency to determine how to proceed. |
| An agency submits a revised NOFO after the design team has delivered the PDF. | **Yes.** A new version is available. | The design team checks with the agency whether it needs a replacement PDF. If the agency confirms it does not, the team marks the submission as reviewed and closes the request. |

### Questions for GrantSolutions

1. Once a submission succeeds, can GrantSolutions require a new Announcement
   Module version for every subsequent submission under the same FON?
   This would let designers identify repeats without comparing Word files.
2. Can the team record a submission as successfully processed when the agency
   confirms that no further design work is needed? During the manual pilot,
   we propose keeping only submissions that still need attention in
   `incoming/` so another designer does not pick up a closed request.

Track these decisions in [#888](https://github.com/HHS/simpler-grants-pdf-builder/issues/888).
See [S3 processing](AUTOMATED_WORD_RETRIEVAL.md#s3-result-writes-and-incoming-deletion--accepted-november-17)
for file handling and [retention](AUTOMATED_WORD_RETRIEVAL.md#exchange-archive-and-deletion-policy--accepted-november-17)
for automatic archiving. Archiving alone does not tell the team whether a
request is closed.

## Optional foundation code and proposals

- [Automated Word retrieval](AUTOMATED_WORD_RETRIEVAL.md) proposes the smallest
  retrieval/import release, temporary-byte lifecycle, functional decisions,
  implementation backlog and preliminary schedule under #1278. It is not
  deployed or approved. [November 4 evidence](../../review-evidence/1278/README.md)
  pins the investigation and distinguishes existing code from missing integration.

Status reviewed October 28, 2026 against main at `8cac8f60`:

- [Word handoff identity](WORD_HANDOFF_IDENTITY.md) documents metadata-only receipt/result foundation code, its trust boundary and unresolved exchange contract.
- [Word handoff lifecycle](WORD_HANDOFF_LIFECYCLE.md) documents a pure synthetic transition function, separate from operational ingress and durable lifecycle integration.

These distinct contracts describe code retained in the repository. They are not
required for manual retrieval/import and do not authorize real-document processing.
Keep unresolved contract/security decisions explicit as implementation evolves.
The older Announcement Services data-flow/workflow diagrams are absent from main;
use #950 for the current pilot.

[All documentation](../../README.md)

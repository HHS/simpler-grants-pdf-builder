# NOFO design settings

Use the original Word file with the
settings exported from an isolated local design. The settings file does not
contain section bodies, raw HTML, CSS text, uploaded assets, or a destination
group. The receiver imports Word normally and rematches the proposed design.
There is no separate signed or full-draft JSON upload.
Historical audit records and existing drafts are not deleted.

Keep the settings with the exact Word source. It is not a document backup.
An unmatchable source, changed import baseline, or unsupported design stops
the entire replay. The pilot keeps the normal permission boundary and does
not enable or publish anything automatically.
Use the receiving Builder release and matching Word import options. The
launcher does not silently enable optional import rules. Imports with
different group-specific defaults for applicant content are refused.

See [the editor task](../EDITOR_TASKS.md#task-design-handoff--import-a-reviewed-design-file)
for the current workflow.

## Rollout and rollback

Keep the draft PRs separate for review. Once the live consumer check is clear,
land the replacement and the removal in a single cutover PR to `main`, not
as separate merges in one release window. Do not merge the removal draft on
its own. Test the integrated cutover before turning on the switch.

Before enabling, record the authorized owner, receiving release and approved
pilot environment. Confirm that no live consumer depends on the retired
protocols, and verify HTML and PDF separately in environments approved for each.
The receiving Builder reuses the existing **Can import reviewed NOFO design
handoffs** permission from the old workflow, so operators do not need a new
permission assignment. In Django admin → Constance, enable
`HHS_NOFO_DESIGN_REPLAY_ENABLED` for the approved pilot. It defaults off.
Uncheck it to hide the optional field and reject design settings immediately,
without restarting workers. Existing drafts and Word-only import are unaffected.

<a id="synthetic-pilot-contract-carry-an-accepted-snapshot-between-two-local-instances"></a>
<a id="layout-stylesheet-handoff"></a>
<a id="bundled-synthetic-cover-image"></a>
<a id="receive-signed-image-free-files-in-ordinary-builder"></a>

The [historical handoff guide at 721a1721](https://github.com/HHS/simpler-grants-pdf-builder/blob/721a17212968010efd64d0fc7a6079d9836d60b9/documentation/design-pilot/DESIGN_HANDOFF.md)
documents the former pilot protocols for interpreting earlier review evidence.
It is not an enablement or migration instruction for current Builder.

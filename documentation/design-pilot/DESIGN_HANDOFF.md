# Design a NOFO locally and import it into Builder

This pilot is for a technical user working in a local Builder checkout.
It is not a hosted HHS skill. The agent gives you a settings file. **You
create the editable draft** by importing it with the exact Word file used for the final local import.

## On your computer

1. Use a clean checkout matching the receiving Builder release when possible.
   [Install dependencies](../LOCAL_DEVELOPMENT.md#dependencies-for-local-word-design)
   with `poetry install`. The launcher starts its own temporary Builder.
   Use only documents permitted on this device and in the agent workspace.
2. Open the checkout in Codex or Claude Code, attach the original `.docx`
   and ask **“Design my NOFO.”** The agent can correct unambiguous formatting
   in a separate Word copy and check a fresh import. Ask for “settings only”
   to keep the supplied file as the import source. Review any corrections
   and conversion warnings.
3. You can inspect the local HTML and ask for changes. Use the latest export.
   The preview expires; the saved files do not. HTML cannot verify PDF pagination.
   No local acceptance or signing step is required.

**Which Word file goes with the JSON?** If the agent returns a corrected
copy, keep that copy with its `-builder-design.json`. Otherwise use the
supplied Word file. “Original Word file” in Builder means the file used
for that export. Even saving it again in Word can change the file. If you
edit it or want to undo a correction, rerun design on your chosen version
and use the new pair. The settings cannot recreate Word corrections.

If import or export fails, there is no new settings file to upload. Follow
the error guidance, correct the source or unsupported design and rerun.
A preview link alone cannot create a draft.

## In the receiving Builder, in your browser

1. Sign in and check your group. Open **Import NOFO**. If **Design settings
   (optional)** is missing, ask the pilot administrator to check access below.
   Word alone starts a normal import without your local design.
2. Select the matching Word file and the settings JSON, then choose **Import**.
   Builder reads the Word file again. It checks the source, imported content
   and design targets before saving the changes together. A mismatch saves
   no draft. Check the file pair, then rerun with the receiving release and
   matching import options and group defaults. Do not edit the JSON to bypass a mismatch.
3. The new draft opens in the editor. Check the title and opportunity number
   here because the usual confirmation screens are skipped. Builder uses the
   imported opportunity number as the initial **Short name** when available.
   You can edit it independently. If it is blank, lists show the title.
   Compare warnings with the source, resolve **Before publishing** items
   including broken links, and check the actual PDF in a configured environment.
   Import is not approval or publication. If interrupted, check **All NOFOs** before trying again:
   a second successful import creates another draft.

The JSON carries presentation settings, not document text or image files.
It may also suggest one internal link destination. Import never applies
that suggestion. [Review it in the editor](../EDITOR_TASKS.md#task-link-fix-broken).
If the suggestion cannot be verified at import, export the settings again
without the suggestion and repair the link manually. Builder recreates
scoped styles from settings, not supplied CSS.
[Workflow decision](../adr/2026-10-20-agent-design-pilot-boundary.md) ·
[Local rehearsal](../review-evidence/902/README.md)

## Finish the design in Builder

Use the handoff notes to distinguish verified repairs from questions for
the writer and checks that still need a PDF. For example, the agent may
have restored the headings but left two activities sharing an outcomes
row. Confirm which results belong to each activity before splitting it.

Make confirmed edits in the draft. A change to a list can move the table
below it onto another page. Follow the [post-import review](../EDITOR_TASKS.md#design-post-import-review)
to check links and adjust page flow once the text is stable. If the text
changes again, recheck the affected pages and any shifts later in the PDF.

## Rollout and rollback

Before merging, the release owner must check for active users of the old
design-file route, outstanding files and signed integrations. Arrange migration
or defer the cutover if any remain. Old files cannot be imported after this
change. Keep the original Word sources and regenerate settings. Existing drafts
and historical records are retained.

Before enabling, record the owner, approved environment and release. Confirm
the intended users and groups: the old signing configuration and its optional
group restriction do not control this import. An active user needs ordinary
import access and **Can import reviewed NOFO design handoffs**
(`nofos.import_design_handoff`). Verify HTML and PDF separately where approved.

In Django admin → Constance, enable `HHS_NOFO_DESIGN_REPLAY_ENABLED`.
It defaults off even if the old switch was on. Uncheck it to hide the field
and reject settings immediately without restarting workers. This leaves
Word-only imports and existing drafts intact; it does not restore old routes.

<a id="synthetic-pilot-contract-carry-an-accepted-snapshot-between-two-local-instances"></a>
<a id="layout-stylesheet-handoff"></a>
<a id="bundled-synthetic-cover-image"></a>
<a id="receive-signed-image-free-files-in-ordinary-builder"></a>

The [historical handoff guide at 721a1721](https://github.com/HHS/simpler-grants-pdf-builder/blob/721a17212968010efd64d0fc7a6079d9836d60b9/documentation/design-pilot/DESIGN_HANDOFF.md)
documents the former pilot protocols for interpreting earlier review evidence.
It is not an enablement or migration instruction for current Builder.

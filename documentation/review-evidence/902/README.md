# Word plus design settings: local end-to-end rehearsal

Used the committed FY27 practice Word file in two separate private SQLite
Builder instances. No production service, credentials, or actual NOFO used
for this browser rehearsal.

1. Started the source with the checked-in `design_nofo.py` launcher. The
   checklist was widened and given a small scoped table spacing rule. Preflight
   reported the design could export; saved HTML matched preflight and imported
   content was unchanged. The file was under 1 KB and had design operations and source
   fingerprints, not document text.
2. In a separate signed-in Builder, verified the Word-only form with the switch
   off and the optional settings field with the switch on. The heading used the
   same computed family in both views, and the form had no horizontal overflow
   at 385 px. Submitting the wrong Word file gave recovery instructions and
   created no draft.
3. Submitted the original Word file and settings together. Builder opened the
   normal editable draft. Its normal HTML had the full-width checklist and
   the browser computed the intended 8 px table spacing.

The first run found a real import mismatch: the launcher had been forcing the
assistance-listing option on in its own database. Removing that local override
let the two fresh profiles use the same normal default and complete the run.
The receiving environment may have different saved import options; verifying
that configuration and the approved PDF render remains a rollout gate.

| Ordinary form | Same form with design settings enabled |
| --- | --- |
| ![Import NOFO with only the Word field](import-nofo-word-only.png) | ![Import NOFO with the Word field and optional design settings field](import-nofo-design-settings.png) |

See [the current handoff guide](../../design-pilot/DESIGN_HANDOFF.md).

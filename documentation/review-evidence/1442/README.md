# Saved readability reporting (#1442)

Issue: [#1442](https://github.com/HHS/simpler-grants-pdf-builder/issues/1442).
PR: [#1492](https://github.com/HHS/simpler-grants-pdf-builder/pull/1492).

Captured December 8, 2026. These desktop-width images compare upstream `main`
at `b927c564` with this branch. They use two synthetic NOFOs (one CDC, one
HRSA) and a synthetic Bloom metrics-viewer account in a local SQLite database.
They are not production data or a deployed environment.

| View | Before | After |
| --- | --- | --- |
| All OpDivs — saved readability metrics | [before](before-metrics-all.png) | [after](after-metrics-all.png) |
| CDC — saved readability metrics | [before](before-metrics-cdc.png) | [after](after-metrics-cdc.png) |
| CDC — saved readability snapshot | [before](before-snapshot-cdc.png) | [after](after-snapshot-cdc.png) |
| CDC — saved readability snapshot as a normal editor | [before](before-snapshot-editor.png) | [after](after-snapshot-editor.png) |

The captures were produced with `capture.js`, which logs into both local
worktrees and takes the same four views using the same records. The after
capture verifies the shared OpDiv selector, the current fiscal-year reporting
context, portfolio summary and monthly trend tables, and the snapshot’s return
link to saved readability metrics. A reporting-capable viewer returns to saved
readability metrics and retains the selected OpDiv. A normal editor does not
receive reporting access merely by viewing a snapshot: the before/after editor
captures both retain **Back to NOFO**, the reachable destination for a snapshot
opened from that NOFO's readability panel.

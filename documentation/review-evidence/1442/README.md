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

The captures were produced with `capture.js`, which logs into both local
worktrees and takes the same three views using the same records. The after
capture verifies the shared OpDiv selector, the current fiscal-year reporting
context, portfolio summary and monthly trend tables, and the snapshot’s return
link to saved readability metrics. The before snapshot returns to the NOFO;
the after snapshot returns to saved readability metrics.

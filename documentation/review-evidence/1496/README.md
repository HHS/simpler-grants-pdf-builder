# Readability summary-card alignment (#1496)

PR: [#1496](https://github.com/HHS/simpler-grants-pdf-builder/pull/1496).

Captured December 9, 2026. These local desktop-width images compare merged
`main` with this branch using the same synthetic CDC readability checkpoints
and a synthetic Bloom metrics-viewer account. They are not production or
deployed-environment evidence.

The focused summary-card comparison is available as
[before](before-cdc-summary.png) and [after](after-cdc-summary.png).

The full-page captures are also available as [before](before-cdc.png) and
[after](after-cdc.png).

The after view reuses the Usage & Quality metrics KPI-card pattern: a compact
label, value, and supporting line with no fixed label or card height. It keeps
four cards on desktop and two cards on tablet.

The [tooltip capture](after-cdc-tooltip.png) shows the new pointer interaction
for a monthly trend point. It includes the month, monthly average, and number
of contributing NOFOs. The monthly-data disclosure now uses the same visible
span markup as the Usage & Quality metrics charts, which receives the site's
existing pointer cursor and underline on hover. The report consistently names
the metric “Flesch-Kincaid Grade Level” in the summary, trend chart, disclosure,
and table.

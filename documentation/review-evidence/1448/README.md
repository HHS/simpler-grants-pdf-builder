# #1448 — Time to first PDF from import to the first Download PDF

- Issue: [#1448](https://github.com/HHS/simpler-grants-pdf-builder/issues/1448),
  PR A of two. Follows the [#1446 spike](https://github.com/HHS/simpler-grants-pdf-builder/issues/1446).
  The current behavior is described in
  [BUILDER_METRICS.md](../../BUILDER_METRICS.md#time-to-first-pdf-download-1448).
- Captured: December 2, 2026.
- Before: upstream `main` at `542a68a`. After: this branch.
- Environment: local `runserver` with SQLite, `DEBUG=True`, clock frozen at
  November 24, 2026 so the latest month has values, Chromium via Playwright
  1.63.0, signed in as a synthetic superuser (`viewer@example.com`).
- Data: invented metric facts (36 NOFOs from September to November 2026), from the
  #1446 spike's [mockup_seed.py](https://github.com/HHS/simpler-grants-pdf-builder/blob/main/documentation/review-evidence/1446/mockup_seed.py).
  For "after", the migration was applied and each NOFO's `imported_at` and
  `first_download_at` were set to its `created_at` and `first_live_at`. That is
  what the backfill produces for NOFOs with no copies or live previews, so the
  values are the same in both captures; only the wording changes. No real users,
  NOFOs or usage.

| Capture | Caption |
| --- | --- |
| [Before: time card](before-time-card.png) | "Import → first live PDF", with the old definition and monthly table. |
| [After: time card](after-time-card.png) | "Import → first PDF download: elapsed time", with the new definition: first Download PDF, imported NOFOs, previews and copies don't count. |
| [Before: history panel](before-history-panel.png) | "How historical metrics are preserved", opened. |
| [After: history panel](after-history-panel.png) | The same panel with a new paragraph on the start and end points and how older prints are treated. |

Captures are 2× at a 1280 px viewport. [capture.js](capture.js) opens the
monthly table and the panel and screenshots them:
`node capture.js <base url> <sessionid> <before|after> <output directory>`.

A screenshot alone does not establish accessibility or production behavior.
Automated coverage is in `nofos/nofos/tests_nofos/test_metrics_first_download.py`,
`test_print_view.py`, `test_utils.py` and `test_metrics_opdiv.py`.

## Recorded editing time (PR B)

- Captured: December 2, 2026, from the PR B branch (based on `main` at
  `4c95da7`, which includes PR A).
- Same environment as above. Data: the same 36 synthetic NOFOs, migrated, with
  invented recorded-editing-time totals (medians of about 6–7 staff hours a month,
  15–60 minute gap shares of 13–15%), set directly rather than calculated from
  saves. The seed gives CDC 7–9 NOFOs a month and HRSA and ACF 2 each.
- "Switch off" and "switch on" are the same server with
  `BUILDER_METRICS_ACTIVE_TIME_ENABLED` changed in Constance between captures, with
  no restart.

| Capture | Caption |
| --- | --- |
| [Switch off: tiles](switch-off-kpi-row.png) | The glance tiles as on `main`: no recorded editing time tile. |
| [Switch off: cards](switch-off-time-cards.png) | The elapsed card is followed by Blocking import errors, as on `main`. |
| [Switch on: tiles](switch-on-kpi-row.png) | "Typical recorded editing time: 5.6 staff hrs" after "Typical time to first PDF". |
| [Switch on: cards](switch-on-time-cards.png) | The new card sits after the elapsed card, with its definition and "How to read this number" link. |
| [Switch on: monthly table](switch-on-monthly-table.png) | "View monthly data" open: Value, NOFOs and Time in 15–60 min gaps. All OpDivs. |
| [Switch on, HRSA: cards](switch-on-hrsa-time-cards.png) | Filtered to HRSA: the elapsed card still shows values; recorded editing time is empty. |
| [Switch on, HRSA: monthly table](switch-on-hrsa-monthly-table.png) | 2 NOFOs a month, so Value and the gap share show "No data" and the count explains why. |

[capture_active_time.js](capture_active_time.js) captures these:
`node capture_active_time.js <base url> <sessionid> <label> <output directory> [?group=…]`.
Automated coverage is in `nofos/nofos/tests_nofos/test_metrics_active_time.py`.

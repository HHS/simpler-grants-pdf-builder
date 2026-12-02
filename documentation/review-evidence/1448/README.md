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

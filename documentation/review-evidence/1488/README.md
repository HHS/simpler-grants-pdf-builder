# OpDiv-scoped Reports — issue #1488

Captured December 8, 2026 in local headless Chromium at 1280px wide. Both
checkouts used local SQLite databases seeded with the same synthetic CDC and
NIH NOFOs and a synthetic CDC user granted the Builder metrics permission. No
production accounts, NOFO content, or credentials were used.

- **Before:** upstream `main` at `cc92e10c`.
- **After:** `codex/opdiv-metrics-reports`.

| Screen | Before | After |
| --- | --- | --- |
| Metrics landing page as the CDC viewer | ![Before: viewer can select All OpDivs and can navigate to Checker usage](01-before-central-metrics.png) | ![After: CDC is displayed in the disabled OpDiv control and Checker usage is not linked](02-after-opdiv-reports.png) |

## Reports navigation

![After: the synthetic CDC viewer sees Reports as the active site-menu item](03-after-reports-menu.png)

The menu link opens `/nofos/metrics`. The screen captures verify the rendered
controls and navigation only. Authorization and query scoping are covered by
the focused Django tests.

## Reports heading context

![After: Reports provides context immediately above Usage and quality metrics](04-after-reports-eyebrow.png)

The report landing page uses the same plain-text contextual treatment as the
Readability Checker. On subpages, the shared heading renders the back link,
then **Reports**, then the H1.

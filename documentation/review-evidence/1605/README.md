# HRSA White callouts · #1605

Captured December 29, 2026 with Chromium 133 on Linux. Compare main at 8d97c1e20cbfb98c9c884afef2d9f880bc616bb1 with the HRSA White CSS on `benbrasso/hrsa-white-help-callouts`.

The synthetic fixture places Step 1 and Before you begin examples together for comparison. It uses the repository's shared, base, portrait, HRSA and HRSA White stylesheets, callout markup and contact and Adobe Reader SVGs. The 800 px layout and fallback fonts are for component comparison only. No uploaded document content is included.

| Icons | Original | Updated |
| --- | --- | --- |
| Standard | [Before](before.png) | [After](after.png) |
| Thin | [Before](beforethin.png) | [After](afterthin.png) |

Check both icon boxes in screen and print media. White on HRSA blue (#006699) measures 6.25:1 using WCAG relative luminance. The contact link remains underlined. Standard boxes stay pale blue (#e8f0f3) and the note keeps its tint. Chromium PDF vector colors were also inspected. Confirm the icons in Builder's Prince preview before release. A separate WeasyPrint 70 render did not apply the outer CSS to the SVGs.

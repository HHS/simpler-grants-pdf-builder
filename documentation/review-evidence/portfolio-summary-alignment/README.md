# Portfolio summary alignment

[Pull request #1542](https://github.com/HHS/simpler-grants-pdf-builder/pull/1542)

Captured December 15, 2026 in local Chromium using the report template from
`b90c7c3b` ([before](before.png)) and `codex/align-portfolio-summary`
([after](after.png)). Both images use synthetic data and a 1,228 CSS pixel viewport.

To reproduce, render the portfolio section of Saved readability metrics in the
Builder grid container with the report styles and local USWDS fonts. Use 42
NOFOs with typical values of 10.8, 8.4% and 11,250. Compare the top edges of
the values and descriptions with the Flesch-Kincaid label wrapping to two lines.
Both started 17 pixels lower in the second card before the change. They now
align across all four cards. The label row has 8 pixels of space below it,
up from 4 pixels. The gap below each value remains 4 pixels.

Playwright checked row counts, alignment within each row and horizontal overflow
at 320, 375, 639, 640, 768, 1023, 1024 and 1228 CSS pixels, including a zero-result
variant with unavailable metrics. These checks cover the isolated template
section and do not exercise production data or the rest of the report.

# Local layout stylesheet rehearsal

December 8, 2026. [#1148](https://github.com/HHS/simpler-grants-pdf-builder/issues/1148).
See the [candidate interface](../../design-pilot/DESIGN_CANDIDATE_INTERFACE.md)
for the current request format and [handoff guide](../../design-pilot/DESIGN_HANDOFF.md)
for the signed-transfer requirements.

On an isolated local issuer, a single proposal applied three layout rules to
the synthetic full FY27 fixture. On saved HTML in Chrome's print media mode,
the Contents heading spacing was 1 px; Funding details last-column cells
reported nowrap and 12 px start padding, and the targeted rows reported
`break-inside: avoid`. The neighboring checklist did not acquire the nowrap or
row-break settings. The saved HTML was byte-for-byte the preflight HTML, and
the structured source content was unchanged. The reviewer saw the scoped rules
and removal control on the candidate review screen.

An automated Word-to-draft test verifies that a signed, accepted design
preserves the exact stylesheet in the ordinary editable draft and that a
confirmation retry does not duplicate it. An unsigned package cannot use
the layout stylesheet format; a signed package with mismatched CSS is rejected
before the uploaded CSS can reach model validation. No production change or
final PDF pagination check was performed.

## Local dogfood on actual Word notices

The sources, screenshots, and HTML from the notices stayed in private local
scratch runs; they are not PR fixtures. The rehearsal used separate
review-only candidates and did not sign, transfer, or publish them.

- **Table rows:** The agent applied a targeted keep-together rule to the
  ten-row Step 1 table. Chrome in print media mode reported that rule on all
  ten rows, while all 29 rows across the four Step 3 tables were unchanged.
  The saved HTML matched preflight byte for byte, the visible text was
  identical, and the imported-content snapshot was unchanged.
- **Compact Contents:** The first preview contained the generated CSS
  but the theme won, so it did not visibly change. After switching the
  compiler to the validated section ID selector, an independent rerun
  reduced the top margin on 15 entries from 4.5 to 3 CSS pixels and the
  list height from about 807 to 789 CSS pixels. The wording, links,
  typography, surrounding styles, and original and imported content were
  unchanged. The saved HTML matched the inspected preflight byte for byte.

The [agent skill](../../../.agents/skills/iterate-nofo-design/SKILL.md) treats
these results as HTML verification only. Print media computed styles do not
verify DocRaptor page breaks. A matching baseline and revised PDF from the
existing Builder preview flow are still needed to verify pagination.

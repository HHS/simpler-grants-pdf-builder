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

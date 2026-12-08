# Synthetic local design acceptance verification

December 3, 2026. This is engineering evidence for the local acceptance slice
of [#1148](https://github.com/HHS/simpler-grants-pdf-builder/issues/1148).
For current operator steps, see the [local pilot guide](../../design-pilot/DESIGN_PILOT_LOCAL_HOST.md#record-a-local-design-acceptance).

- [Before](before.jpg) and [after](blocked.jpg): the same synthetic candidate
  at its initial review state at 1150 px in Chrome. The new page explains
  why acceptance is unavailable instead of saying the feature is absent.
- At 390 px the synthetic test operator recorded the two manual comparisons:
  [ready for acceptance](ready.jpg). Pressing Enter on the button persisted a
  [local acceptance receipt](accepted.jpg). No HTML preview or PDF was opened;
  PDF stayed disabled and the browser did not attempt a third-party request.
- The fixture uses the committed tables case with a heading adjusted to avoid
  a known consecutive-heading diagnostic. The real importer and unchanged
  diagnostics ran. This was a synthetic test, not an actual program approval,
  and no destination draft was created.
- Automated tests cover stale design and evidence, immutable retries, current
  owner authorization, CSRF, warnings, render errors, and handoff regressions.
  Known technical failures remain blocking.

## Local section table border

See the [bounded CSS rehearsal](table-border.md).

## Local layout stylesheet

See the [multi-rule stylesheet rehearsal](layout-stylesheet.md).

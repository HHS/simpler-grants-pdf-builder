# NOFO Builder pilot evidence for #1375

[Tracking issue](https://github.com/HHS/simpler-grants-pdf-builder/issues/1375) · [Pilot procedure and rubric](../../AI_CONTRIBUTION_EVALUATION.md) · [How to add a record](../../AI_CONTRIBUTION_EVALUATION.md#record-the-evidence)

**Progress as of December 16, 2026** — 4 of 12 pairs scored, 8 remaining.

Only **Scored** rows count toward the 12 pairs. The outcome compares the original
usual prompt and guide-pointer prompt. A patch passes when both the task and
the import documentation pass. Later PR corrections leave that result intact.

## Evidence by run date

| Date | Task and evidence | Status | Outcome or exclusion reason | Related PR |
| --- | --- | --- | --- | --- |
| 2026-11-16 | [Applicant notes](applicant-notes.md) | Dry run 1 | Neither passed | [#1349](https://github.com/HHS/simpler-grants-pdf-builder/pull/1349) |
| 2026-11-16 | [Word email links](word-email-dry-run.md) | Dry run 2 | Pointer only | [#1290](https://github.com/HHS/simpler-grants-pdf-builder/pull/1290) |
| 2026-11-17 | [Inline “Need help?” callouts](inline-help.md) | Excluded | Single rendering run | [#1393](https://github.com/HHS/simpler-grants-pdf-builder/pull/1393) |
| 2026-11-17 | [SAMHSA Word introduction](samhsa-byb.md) | Scored | Usual only | [#1397](https://github.com/HHS/simpler-grants-pdf-builder/pull/1397) |
| 2026-11-19 | [Basic information callout headings](callout-headings/paired-run.md) | Excluded | Retrospective replay | [#1406](https://github.com/HHS/simpler-grants-pdf-builder/pull/1406) |
| 2026-12-06 | [CMS Word cover default](cms-cover-text-default.md) | Scored | Both passed | [#1468](https://github.com/HHS/simpler-grants-pdf-builder/pull/1468) |
| 2026-12-07 | [Literal bullets](literal-bullets.md) | Excluded | Fix already present | [#1472](https://github.com/HHS/simpler-grants-pdf-builder/pull/1472) |
| 2026-12-10 | [Parenthesized notes](parenthesized-notes.md) | Scored | Both passed | [#1515](https://github.com/HHS/simpler-grants-pdf-builder/pull/1515) |
| 2026-12-16 | [Continued decimal lists](https://github.com/HHS/simpler-grants-pdf-builder/blob/363aedf345ae9e78c210a52bc5390513c03546a5/documentation/review-evidence/1375/continued-lists/README.md) | Scored | Neither passed | [#1550](https://github.com/HHS/simpler-grants-pdf-builder/pull/1550) |

## Add a record

Add one row in ascending run-date order, with the newest date at the bottom.
Link the task to its own record. Keep prompts, patches, scores, screenshots and
review decisions there. Follow the [record template](../../AI_CONTRIBUTION_EVALUATION.md#record-template).

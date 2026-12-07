# Synthetic FY27 presentation proposal rehearsal

Tracks the presentation proposal slice of [#1151](https://github.com/HHS/simpler-grants-pdf-builder/issues/1151).
See the [candidate interface](../../design-pilot/DESIGN_CANDIDATE_INTERFACE.md#preview-and-apply-a-batch)
for the protocol and limits.

On the private localhost profile with scratch SQLite and no provider credentials,
imported the committed `full_fy27.docx`. Seeded one already-existing synthetic
headingless box with a unique anchor so its treatment could be changed and the
candidate could pass the existing handoff validation. That extra box is not
evidence of Word import behavior.

1. The client discovered candidate choices, previewed a light CDC theme,
   section table width, and a break before Funding details, and retained the
   text-only cover.
2. It added the existing box-to-note change and previewed again. The stored
   revision and HTML remained unchanged until apply.
3. It applied the revised proposal through the candidate-only HTTP interface.
   The current revision's HTML exactly matched the second preview. Chromium
   confirmed the note styling, the page-break marker and table-width class.
4. The Django rehearsal compared the resulting settings and relevant HTML with
   the regular editor's actual save routes on a separate matching fixture. It
   also checked that the saved candidate exported a validated local handoff.

## Browser evidence

The theme, break marker and note are visible here. The table-width change is
verified by the section class and comparison with the editor; the screenshots
do not establish a larger table at this viewport or a different printed width.

![Before: standard theme, no break marker before Funding details, and a blue box.](funding-before.png)

![After: light theme, break marker before Funding details, and a note with a left rule.](funding-after.png)

No PDF, production deployment, real-data trial, asset or custom CSS coverage,
or autonomous acceptance is claimed.

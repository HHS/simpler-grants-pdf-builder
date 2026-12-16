# Delete an empty Endnotes section

A maintainer has repeatedly observed an unused section in the NOFO Builder.
This editor change follows the import work in [#1207](https://github.com/HHS/simpler-grants-pdf-builder/issues/1207)
and [#1304](https://github.com/HHS/simpler-grants-pdf-builder/issues/1304).
See [the editor task](../../../EDITOR_TASKS.md#task-endnotes-delete) for instructions.

Captured December 16, 2026 in local Chromium against Django with SQLite.
The Configure section comparison uses the same synthetic Draft NOFO content
on `fc2c831b` and `codex/delete-empty-endnotes`. No production records were changed.

| Configure section before | Configure section after |
| --- | --- |
| ![Only Add subsection is available](before.png) | ![Delete Endnotes section appears below the table](after.png) |

## New confirmation page

The first draft has no markers. I canceled and returned to Configure section.
The second has two distinct bracketed references at sentence endings in a
different section. I confirmed deletion with the warning visible.

| No reference evidence | Possible references |
| --- | --- |
| ![Confirmation without a warning](confirm.png) | ![Advisory warning above the question](warning.png) |

## After deletion

The existing success alert appeared at the bottom of the editor and dismissed
automatically. I opened NOFO actions, selected Add Endnotes and saved a new section.

| Success | Recovery |
| --- | --- |
| ![Endnotes section deleted](success.png) | ![Add Endnotes is available again](menu.png) |

## Narrow screen

At 390 × 844 and 1280 × 860 the pages fit without horizontal scrolling.
Chromium reported Merriweather for page headings (31.2 px, 700) and Source Sans Pro
for the warning heading (23.36 px, 700), matching the editor alert heading.

| Configure section | Confirmation |
| --- | --- |
| ![Delete link below the empty table](mobile-configure.png) | ![Wrapped warning and stacked actions](mobile.png) |

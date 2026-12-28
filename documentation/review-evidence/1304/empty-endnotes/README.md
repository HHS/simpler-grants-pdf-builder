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
| ![Only Add subsection is available](before.png) | ![Delete Endnotes section appears beside the heading](after.png) |

The link shares the heading row and wraps when space is tight. Chromium exposed
the table as “Endnotes” and the action as a separate link. Tab moved from the link
to Add subsection. Shift+Tab and Enter opened confirmation, and cancel returned
to Configure section.

Compared with the earlier placement in `82b8d60`, screenshots at 1280, 390 and
320 pixels wide were identical for Steps 1–6, Contacts and Support, Appendix,
Modifications, Footnotes and populated Endnotes. Both empty Endnote and Endnotes
showed the link. Enlarging the heading and link text at 320 pixels moved the link
to a second line without horizontal overflow.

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
| ![Delete link beside Endnotes](mobile-configure.png) | ![Wrapped warning and stacked actions](mobile.png) |

# Edit individual URLs from the external link checker

Evidence for [issue #1522](https://github.com/HHS/simpler-grants-pdf-builder/issues/1522).
See the [editor task](../../EDITOR_TASKS.md#task-link-check-external) for current instructions.

Captured December 10, 2026 in desktop Chromium at 1280 × 1000. The baseline
is upstream main at `4567abeeb7f1`. The implementation is on
`benbrasso/1522-inline-external-link-edit`.

| Capture | What to look for |
| --- | --- |
| [Before: checker](before-checker.png) | The checker shows the destination and subsection location. |
| [Before: subsection editor](before-subsection.png) | Find the destination in the subsection's Markdown and save the subsection. |
| [After: checker](after-checker.png) | **Edit link** appears for existing destinations. The warning directs editors to the affected subsection for missing destinations. |
| [After: editing a row](after-edit-url.png) | The first row has one labeled field and one save action. |
| [After: save](after-save.png) | The first row shows the replacement and the save confirmation. The second link still uses the original domain. |

The synthetic NOFO contains two links with the same destination in one subsection
and one link with a missing destination. Django's test client rendered the
screens with local assets and submitted the save, then Chromium displayed the
screenshots. Enter opened the disclosure, Tab reached the field and save button,
and opening the next row closed the first. The saved response showed the new
destination for the first row and the original destination for the second.
Link statuses were left off for these captures.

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
| [After: unsupported URL scheme](after-validation-error.png) | Builder shows an inline error for an address that passes the browser’s URL format check but uses an unsupported scheme. |
| [After: checking the new URL](after-checking.png) | The confirmation appears at the bottom of the screen while the edited row shows **Checking…**. The second row keeps its result. |
| [After: save](after-save.png) | The first row shows the replacement and its status, and the confirmation appears at the bottom of the screen. The second link still uses the original domain. |

The synthetic NOFO contains two links with the same destination in one subsection
and one link with a missing destination. Django's test client rendered the
checker and submitted the background save and separate status request. The
status responses were simulated, and Chromium used the captured JSON responses
with a delayed check to verify the interface. Enter opened the disclosure, Tab
reached the field and save button, and the second row's editor opened while the
first status read **Checking…**. The checker stayed on the same page and the
second row kept its URL and status.

The browser supplies the empty-field wording. The unsupported scheme was
submitted to Django to capture the actual validation response.

# Section heading levels on the NOFO edit page

Captured December 15, 2026 in local Chromium for the [section H2 pull request](https://github.com/HHS/simpler-grants-pdf-builder/pulls?q=is%3Apr+head%3Acodex%2Fsection-h2). The baseline uses the edit template from `b90c7c3b`. The change uses `codex/section-h2`.

| Viewport | Before | After |
| --- | --- | --- |
| 1280 px | [Section title and copy button](before1280.png) | [H2 beside the copy button](after1280.png) |
| 390 px | [Controls extend past the table edge](before390.png) | [Controls wrap below the title](after390.png) |

To reproduce, render the edit page for a synthetic NOFO with a section named “Step 1: Review the Opportunity” and an H3 subsection named “Key facts”. At each width, capture the first section table. These captures used the Django test client, local static assets and Playwright. Both level labels rendered in Source Sans Pro at the same size, weight and color.

See [Fix a skipped or wrong heading level](../../EDITOR_TASKS.md#task-heading-level). These images show the editor only. They do not test exported documents or assistive technology.

# PR #1505 review evidence

Local visual verification for [PR #1505](https://github.com/HHS/simpler-grants-pdf-builder/pull/1505), captured December 10, 2026 at a 1280px desktop viewport.

The landing-page comparison uses the PR head's original commit (`7e21d9ff`) for the before capture and the updated local branch for the after capture. The after capture also shows the dedicated requirements page. Both use a local development server with the public Checker switch enabled and no uploaded documents.

| View | Before | After |
| --- | --- | --- |
| Checker landing page | [before-landing.png](before-landing.png) | [after-landing.png](after-landing.png) |
| Document requirements | — | [after-document-requirements.png](after-document-requirements.png) |
| Readability report | [before-report.png](before-report.png) | [after-report.png](after-report.png) |

The report pair uses the existing synthetic PDF report fixture; no uploaded or
production document was used. The captures demonstrate the hierarchy change
only. They do not test deployment, document conversion, or permissions.

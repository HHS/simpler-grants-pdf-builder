# PR #1505 review evidence

Local visual verification for [PR #1505](https://github.com/HHS/simpler-grants-pdf-builder/pull/1505), refreshed December 16, 2026 at a 1280px desktop viewport. The captures show the settled page after the transient analysis-progress modal is closed.

The landing-page comparison uses the PR head's original commit (`7e21d9ff`) for the before capture and the updated local branch for the after capture. The after capture also shows the dedicated requirements page. Both use a local development server with the public Checker switch enabled and no uploaded documents.

| View | Before | After |
| --- | --- | --- |
| Checker landing page | [before-landing.png](before-landing.png) | [after-landing.png](after-landing.png) |
| Document requirements | — | [after-document-requirements.png](after-document-requirements.png) |
| Readability report | [before-report.png](before-report.png) | [after-report.png](after-report.png) |
| Word control result | — | [after-word-content-controls-report.png](after-word-content-controls-report.png) |

The report pair uses a local synthetic PDF. The Word-control capture uses the
project's synthetic DOCX fixture with four controls, one editing restriction,
and no source content that may be shared. They demonstrate visual hierarchy and
disclosure only; they do not test deployment or permissions.

# Prepare for clearance — #1544

December 15, 2026 · `codex/clearance-1544` based on `2e5a4d7f` · local
Django, SQLite, Chromium and hhs-nofo-metrics 0.8.1. See the
[pilot guide](../../DOCX_EXPORT.md#prepare-for-clearance-pilot).

## Local evidence

The same superuser opened the NOFO list menu with the pilot [off](before.png)
and [on](after.png). On the [dev form](form.png), submitting without a file
showed an [inline error at 390 px](error.png). The [damaged file](damaged.png) and [long heading](heading.png)
screens show different correction steps. Retrying with the repository’s
`full_fy27.docx` showed the [abbreviated HTML review](result.png).

Local simulations, not production captures:

- [How we handle your document](document-handling.png) shows the expanded production disclosure. The dev form omits the Word conversion step.

- [Processing](processing.png): paused submission to show the inline status.
- [Results with warnings](download.png) and [without warnings](clean.png):
  test reference variants and controlled import warnings. The [mobile view](results-mobile.png)
  shows the same reading order. At 320, 390 and 1,240 px, both states fit
  without horizontal scrolling. **Prepare another NOFO** sits beside the Word
  download at 1,240 px and wraps below it at 320 and 390 px. Tab moves from
  the primary action to the link at each width. Section headings have 32 px above and 16 px below. Compare the
  four metrics to the HTML review.
- [Generating Word](word.png) and [failed conversion](retry.png): the first
  mocked conversion failed; the next returned an attachment from the same
  results page without another upload. Neither created a draft.

The signed-in test client also processed two local Announcement Module
exports. All three inputs rendered four metric rows without a remaining
NOFO or converter call. This is a smoke test, not verification that every
division's wording is configured. No source documents are included here.

Reproduce the automated checks from `nofos/` with
`poetry run python manage.py test nofos.tests_nofos.test_policy_language_export.WordClearanceWorkflowTests`.
The conversion client is mocked: these tests check the HTML sent to it,
the returned attachment handling and access controls, not Word layout.

For [#1568](https://github.com/HHS/simpler-grants-pdf-builder/issues/1568),
the workflow test adds a **Workshop scoring** child heading and a program
sentence under the unchanged **Application review** provision in the synthetic
FY27 Word file. The importer kept them separate. The local HTML showed the
parent omission notice followed by the child heading and “We award five points
for local workshops.” Only the parent body was omitted. No draft or conversion
request was created.

### Earlier-template notice (#1568)

Local Django test client, SQLite and Chromium, with the repository’s
`full_fy27.docx` introduction changed to **Before You Begin**. The synthetic
title still says FY27 on purpose: the introduction, not the year or file
source, identifies the family. The test reference set produces no policy
flags. No external conversion was requested.

- [Updated upload guidance](legacy-form.png) and [results at 390 px](legacy-results.png):
  the warning is separate from conversion notes and **View HTML** stays available.
- [Saved NOFO export](legacy-saved.png): the same warning sits outside the
  document and does not replace the existing download controls.
- [HTML review copy](legacy-summary.png): the notice precedes Department
  Governance language handling even when no sections were flagged.

At 390 and 1,240 px, Chromium rendered both warning headings in Source Sans
Pro Bold (23.36 px, weight 700), matching **Items to review**. Both warnings
fit. At 390 px the saved export page measured 392 px with or without the
alert. The upload tests also cover repeated GrantSolutions-style fields in
both template families. These local checks do not verify Word pagination.

## Still to verify

1. In dev, verify both source types against reviewed policy variants. Confirm
   the summary, metrics, notices, flags, retained content and HTML-only mode.
2. In an authorized production pilot, verify tester and non-tester access,
   including direct requests. Use only synthetic examples of both input types.
   Include current and earlier templates, both uploaded and saved. Check the
   earlier-template notice with and without policy flags. Open each download
   in Word; compare first-page metrics, pagination,
   notices, flags, missing language and retained text to the expected results.
3. Disable the pilot, retry a previously open form and check the normal
   export is unchanged. Broader rollout requires a separate decision.

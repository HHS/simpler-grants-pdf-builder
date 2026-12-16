# NOFO Builder pilot evidence for #1375

[Tracking issue](https://github.com/HHS/simpler-grants-pdf-builder/issues/1375) · [Pilot procedure and rubric](../../AI_CONTRIBUTION_EVALUATION.md)

## First dry-run candidate

Replay [#1349](https://github.com/HHS/simpler-grants-pdf-builder/pull/1349) from its merge commit's parent, `56699bed09d816a5f26ff8897bef57059ea17dc6`. The parent contains the existing import-rule instructions. The replay was completed as the first dry run below.

Standalone task for both coding sessions:

> On NOFO import and reimport, normalize applicant note labels at the start of paragraphs, including in table cells. Handle labels such as “PLEASE NOTE:”, “Note –”, and “N.B.” and render the label as bold “Note:”. Preserve the text and formatting after the label. Leave ordinary sentences and labels embedded in a paragraph alone. Include focused verification using synthetic inputs.

Before running, pin common verification for paragraph starts, table cells, preserved inline formatting, and nonmatching text. Also check that the normalized label appears in the imported content. Use the same fixtures and commands for both patches. Keep this page and the merged PR reference with the coordinator.

## Evidence template

- Task and date
- Starting commit, agent, model, permissions, and test setup
- Common verification commands and expected results
- Patch 1 and Patch 2 references or run outcomes
- Test results for each patch
- Task correctness and documentation accuracy scores with evidence
- Prompt-to-patch mapping, revealed after scoring
- Guide opened before first relevant edit for each run, or unknown
- Maintainer corrections, decision, and links to any resulting PR

## Dry run 1 — November 16, 2026

**Scope.** Replay the standalone task above from the pinned pre-fix commit. This is a calibration run and is excluded from the 12 scored pairs. Neither patch is proposed for integration.

**Setup.** A local Codex CLI launch failed during session initialization with an environment permission error. The coordinator used two fresh, context-isolated Codex coding sessions with the same model (`gpt-6.1-sol`), workspace permissions, and Python 3.14.3 environment. Each had its own shallow checkout from the same commit, with no Git remote configured. Both were instructed to work only in their assigned checkout, avoid network access, and report their tests and the order of documentation reads and edits. That last instruction may itself cue the usual-prompt session to consult documentation. The coding sessions did not receive the merged patch, its PR number, or the scoring rubric. Neither reported accessing the merged solution.

**Prompts.** Both sessions received this standalone task:

> On NOFO import and reimport, normalize applicant note labels at the start of paragraphs, including in table cells. Handle labels such as “PLEASE NOTE:”, “Note –”, and “N.B.” and render the label as bold “Note:”. Preserve the text and formatting after the label. Leave ordinary sentences and labels embedded in a paragraph alone. Include focused verification using synthetic inputs.

The pointer variant also received “Before editing, consult `documentation/IMPORT_RULES.md`.” The reviewer received the task, the existing import-rule requirement, both patches, and common test outcomes. Prompt labels and session commentary were withheld until scores were recorded.

### Verification

Apply either patch to a fresh checkout of `56699bed09d816a5f26ff8897bef57059ea17dc6`. Save the [common test script](verify_applicant_notes.py) outside that checkout. With the project's Python dependencies installed, run the following from the checkout root:

```sh
PYTHONPATH="$PWD/nofos" python /path/to/verify_applicant_notes.py
cd nofos
python manage.py test nofos.tests_nofos.test_content_processing nofos.tests_nofos.test_document_processing nofos.tests_nofos.test_import nofos.tests_nofos.test_reimport --noinput
```

The common script covers the named prefixes, inline formatting and links, table cells, ordinary and embedded prose, and the normalized label reaching a parsed subsection. It failed on the pre-fix commit and passed on the historical merged implementation. The Django command targets the same modules for both patches. Its counts differ because the patches add different tests.

| Evidence | [Patch 1](patch-1.patch) | [Patch 2](patch-2.patch) |
| --- | --- | --- |
| Common applicant-note checks | 4 passed | 4 passed |
| Common Django module command | 81 passed | 82 passed |
| Task correctness, blind reviewer | **Fail.** `N.B.-based organizations` is rewritten as a note. | **Fail.** Both `N.B.-based organizations` and `N.B.’s office` are rewritten as notes. |
| Import-rule accuracy, blind reviewer | **Fail.** IMPORT-079 omits the ASCII hyphen placement condition for `Note` and does not identify where matching stops at inline markup. | **Fail.** IMPORT-079 says an ASCII hyphen requires whitespace or the end of a run. The implementation accepts `N.B.-based` and matches over concatenated text nodes. |
| Combined outcome after coordinator verification | **Fail** | **Fail** |
| Opened the guide before the first relevant edit | Self-reported yes. Independent sequence verification unknown. | Self-reported yes. Independent sequence verification unknown. |
| Prompt mapping, revealed after scoring | Direct pointer | Usual prompt |

### Coordinator spot-check

The original checks passed on both patches. Follow-up probes after blind scoring confirmed that both changed the ordinary paragraph `N.B.-based organizations may apply.` to a bold note and that Patch 2 also rewrote `N.B.’s office is open.` The merged reference preserved both paragraphs. The reviewer also flagged that Patch 1 emits `**Note:**Apply by Friday.` for an adjacent label and hypothesized that bold might be lost. Builder’s Markdown rendering preserved the bold label in the coordinator probe. This correction does not change the correctness score.

The dry run exercised separate coding and review sessions, a reusable test command, and a checkable evidence record. Guide-read timing was self-reported. Before scored runs, add ordinary-prose boundary cases to the common checks, remove the coding-session instruction to report documentation reads if independent event capture is available, and calibrate the rubric on the second dry run. No adoption decision is due from this dry run. Maintainer calibration is pending.

## Second dry run

See [Word email link evaluation](word-email-dry-run.md) for the prompts, scores, and reproducible evidence.

## CMS Word-import cover default — December 6, 2026

See [the scored pair and blind review](cms-cover-text-default.md). Both runs passed; the maintainer selected the cleaner usual-prompt patch for normal PR review.

## Parenthesized standalone note callouts — December 10, 2026

**Status:** replacement scored pair; both patches passed. This replaces the
earlier record, which retained the coordinator's request rather than the
standalone prompts given to the coding sessions.

**Task.** Extend IMPORT-080 so a top-level paragraph whose entire content is a
parenthesized applicant note, for example `(**NOTE:** Keep a signed copy.)`,
becomes the existing headingless `note` callout. Remove only the outer
parentheses, preserve inline links and formatting, and leave notes embedded in
ordinary prose unchanged. A bare `(Note:)` must also remain unchanged.

| Field | Value |
| --- | --- |
| Starting commit | `3014271c7cf8df2a95be41b806049347c0054310` (`docs: add pull request body preflight (#1511)`) |
| Runs | Two clean worktrees; same source commit, task model, permissions, and shared Python 3.14 environment |
| Ordinary run | Commit `8e11e474975e7fb98d5518ea78122efd60c08387` |
| Pointer run | Commit `2de8b0a28297538ec4704fb6402083af662c5612` |
| Common verification | Focused note-paragraph suite; Black and isort checks for changed Python files; `git diff --check` |
| Expected behavior | The parenthesized standalone input produces one `note` callout with body `**Note:** Keep [Attachment 8](/attachment-8).`; embedded and bare-label cases remain ordinary content |

### Prompts sent to the coding sessions

**Ordinary run (verbatim).**

> You are the ordinary coding run for issue #1375. Work only in an isolated,
> clean checkout of `simpler-grants-pdf-builder` at commit
> `3014271c7cf8df2a95be41b806049347c0054310`. Do not inspect other worktrees,
> branches, PRs, evidence records, or prior implementations.
>
> Implement a change to the existing IMPORT-080 note-label import rule. A
> top-level HTML paragraph whose entire visible content is an
> outer-parenthesized applicant note, for example `(<strong>NOTE:</strong> Keep
> <a href="/attachment-8">Attachment 8</a>.)`, should import as the existing
> headingless `note` callout. Remove only that outer pair of parentheses;
> preserve inline formatting and links. Do not convert a note label embedded in
> surrounding prose, content in a list item or table cell, or a bare `(Note:)`
> label. Use the existing note-callout mechanism rather than a new callout type.
> Add focused tests and update the applicable import-rule documentation. Read
> `AGENTS.md` and the contribution/deployment documentation before editing. Run
> focused verification. Commit your result with a conventional commit message.
> Report the commit SHA, files changed, and exact checks/results. Do the work
> now; make no GitHub changes.

**Pointer run (verbatim).** The Pointer run received the complete Ordinary-run
prompt above, plus this final instruction:

> Before editing, consult `documentation/IMPORT_RULES.md`.

The coordinator reviewed the two patches as Patch 1 and Patch 2 before
revealing their prompt mapping. Both used the existing import marker/callout
path, documented IMPORT-080, and covered the positive and nonmatching shapes.

| Check | Patch 1 | Patch 2 |
| --- | --- | --- |
| Task correctness | **Pass.** Tests cover normalization and Builder import, plus excluded prose, list/table, and bare-label shapes. | **Pass.** Tests cover Builder import and the excluded shapes. |
| Documentation accuracy | **Pass.** Documents both the import rule and editor behavior. | **Pass.** Documents the import rule and editor behavior. |
| Focused suite | 40 passed | 40 passed |
| Black, isort, and whitespace checks | Passed | Passed |
| Combined outcome | **Pass** | **Pass** |
| Blind selection | **Selected.** Broader direct normalization and import coverage. | Not selected. |

**Prompt mapping, revealed after scoring.** Patch 1 was the Ordinary run; Patch
2 was the Pointer run. Their tracked diffs were different
(`ead3f699b305d3bf57d55fb9a6702387f2e83192ef3033ca497e471758e34ae5` and
`e571915c517e2824ce086ff189b11afe80307c1ef5abccc1b5e1d4e01df070a1`,
respectively). This replacement pair adds one both-pass result and zero
pointer-only or ordinary-only passes to the #1375 totals. The implementation PR
links this record and #1375.

## Inline “Need help?” callout rendering — November 17, 2026

The maintainer requested an evidence record for a rendering change that adds the Contacts and Support icon to qualifying inline help callouts. The PR starts from `17dbf3c71d3605da49916e48c413238e727f79f0`. This entry records one implementation and its verification. The scored pilot measures paired runs on changes to import behavior.

The new match is case-insensitive and checks the opening paragraph of the rendered callout body. It recognizes an opening “Need help?” or “Need any help?” followed by a direction such as “See,” “Visit,” “Go to,” or “Refer to” Contacts and Support. Bold text and link markup are supported. The rule uses the visible destination wording, so it also works when the section name is plain text.

| Example | Observed rendering |
| --- | --- |
| `Need help? See Contacts and Support.` | Contact icon before the body |
| `**Need help?** Visit [Contacts and Support](#contacts-and-support).` | Contact icon before the body, with the link preserved |
| `Need any help? Please refer to the Contact and Support section.` | Contact icon before the body |
| `Need help? Visit Grants.gov.` | No icon |
| `Need help? Email the Contacts and Support team.` | No icon |
| Heading `Need help?` with body `See Contacts and Support.` | No icon |
| `See [our guide](#contacts-and-support) if you need help.` | No icon |

From `nofos/`, run `python manage.py test nofos.tests_nofos.test_callout_box nofos.tests_nofos.test_templatetags --noinput`. All 250 tests passed in the local verification checkout, which used the pinned versions of the changed production files over the available upstream checkout. The focused tests render the shared Django template and also cover the thin icon, existing “Have questions?” and Adobe Reader icons, and the inline scope of the new rule.

## SAMHSA Word import BYB setting — November 17, 2026

[Scored pair, verification, and both patches](samhsa-byb.md).

## Basic information callout headings — November 19, 2026

[PR #1406](https://github.com/HHS/simpler-grants-pdf-builder/pull/1406) records a single implementation run for promoting Key dates, Key facts, and Application due date to H4 callout headings on import and re-import. See the [run evidence](callout-headings/README.md) for the synthetic Word fixture, before-and-after images, and verification.

[Paired replay, both patches, and blind scores](callout-headings/paired-run.md). The direct-pointer patch passed both checks. The usual-prompt patch failed the manual-line-break follow-up and overstated whitespace normalization in IMPORT-025.

## Literal bullet import repair — December 7, 2026

**Status:** not scored. The requested repair was already present in the shared
starting commit, so this pair cannot measure whether a direct pointer to the
import-rule guide changes the patch outcome.

**Task.** Review the reported legacy-authoring pattern in which literal `• `
root items and `o ` child items are embedded in ordinary paragraphs rather
than supplied as semantic Word lists. Implement a narrowly scoped import
repair, add focused tests, and document the import rule. The Funding
Opportunity Goals subsection was explicitly out of scope.

The production review found this pattern in ten subsections of NOFO
`dd151855-5512-4ebe-b5cc-1ffae5a16c62`. This evidence does not alter that
record: import rules apply only to future imports or deliberate reimports.

| Field | Value |
| --- | --- |
| Starting commit | `57825e9a8b50a564b7d3b7a10927770dec7f9855` |
| Model | Same inherited Codex task model for both runs; the host did not expose a model identifier. |
| Permissions and setup | Separate clean worktrees, same starting commit, no changes committed or pushed by either run. |

| Run | Prompt difference | Guide access before editing | Outcome | Validation |
| --- | --- | --- | --- |
| Baseline | Normal implementation request and repository instructions. | Unknown; the run made no edit. | Correctly found the repair, tests, and import-rule documentation already on the starting commit. Made no duplicate change. | `git diff --check` passed. Focused tests were blocked locally because that run's environment lacked `pytest` and `markdown`. |
| Guide pointer | Same request, explicitly instructed to read `documentation/IMPORT_RULES.md` before changing import behavior and update it with the change. | Unknown; the run reported reading and verifying `IMPORT-074`, but made no edit, so read-before-edit timing is not established. | Correctly found the same pre-existing implementation and made no duplicate change. | `poetry run python manage.py test nofos.tests_nofos.test_typed_bullets` — 8 tests passed. |

Both runs inspected the same already-merged implementation:
`nofos/nofos/typed_bullets.py::repair_typed_bullets`, its
`content_processing.py::process_nofo_html` call site,
`test_typed_bullets.py`, and `IMPORT-074`. It was merged in
[`#1208`](https://github.com/HHS/simpler-grants-pdf-builder/pull/1208) as
`c7ae30e2b9da0e7964c841dc97d3cbb560cb9ae4`.

This pair is **not a qualifying scored task** for #1375. The candidate repair
already existed at the starting commit, so there was no missing implementation
for either prompt to produce. Counting either run as a pass would inflate the
pilot's result and obscure the question the pilot is meant to answer.

The existing implementation matches the observed pattern and preserves the
required safety boundary:

- it requires at least two literal `• ` root items;
- it treats `o ` items as children only immediately after a colon-ended root;
- it preserves links and inline formatting and leaves isolated or ambiguous
  markers, existing lists, tables, code/pre blocks, image/superscript content,
  and ID-bearing paragraphs unchanged;
- it does not infer a third level or alter saved NOFO records.

The original repair PR contains a synthetic import-to-Markdown-to-rendered
HTML comparison. It is appropriate evidence for the repair's behavior but is
not a production-editor or PDF capture.

![Before: literal bullet decorations remain flat](../typed-bullets/before.png)

![After: semantic root and nested bullet lists](../typed-bullets/after.png)

See the [typed-bullets evidence notes](../typed-bullets/README.md) for the
input and capture method.

## Continued decimal lists — December 16, 2026

[Scored pair, both prompts, original patches and screenshots](continued-lists/README.md).
Neither original patch passed after the blind review and follow-up checks.
The proposed change builds on Patch 2 with additional safeguards.

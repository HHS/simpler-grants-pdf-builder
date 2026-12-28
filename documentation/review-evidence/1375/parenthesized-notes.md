# Parenthesized standalone note callouts — December 10, 2026

[Evidence index](README.md)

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

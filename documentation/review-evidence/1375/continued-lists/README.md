# Continued decimal lists on import

[Tracking issue #1375](https://github.com/HHS/simpler-grants-pdf-builder/issues/1375) · [Pilot record](../README.md) · [Procedure](../../../AI_CONTRIBUTION_EVALUATION.md)

December 16, 2026. One scored pair. The maintainer opted in and requested a PR for review. The task qualifies because a small Word or HTML upload reproduces a change in import behavior on the pinned base.

## Setup and prespecified checks

Two fresh Codex GPT-6 coding sessions used separate clean worktrees at `2e5a4d7fd14805c102a8ac892d5b7c01f184742c`, the same inherited model settings, full local access, repository instructions and Python 3.14 Poetry environment. A third fresh session reviewed numbered diffs and common results without the prompt mapping or coding commentary. Guide access before editing is unknown for both runs. No session transcripts are published.

Before coding, the coordinator specified four funding items with varying prose and five requirements with nested bullets, preservation of inline markup, summary and closing text, and no changes to gaps, restarts, unlabelled groups, headings, tables or a grouped HTML list. Expected all checks to pass. From each checkout, point `E` to a separate copy of this evidence directory. To replay a candidate, apply its patch to the base with `git apply`.

```sh
PYTHONPATH=nofos python "$E/verify_lists.py"
(cd nofos && python manage.py test nofos.tests_nofos.test_import nofos.tests_nofos.test_nofo_markdown)
# Additional cases after initial review
PYTHONPATH=nofos python "$E/follow.py"
```

[Common verifier](verify_lists.py) builds native OOXML and HTML, runs upload conversion, Builder processing, Markdown conversion and Martor rendering. The base failed all four grouping cases. Both patches passed all planned checks including the same 137 Django tests. Additional local checks persisted the examples with `create_nofo` and `overwrite_nofo` and rendered `NofosDetailView`. Both patches gave four and five direct items respectively, with the separate HTML summary intact on both paths. Results repeated with the pinned Poetry lock after the original environment (Django 6.0.8, Markdown 3.10.3) showed unrelated full-suite failures, including the admin breadcrumb test. Locked versions include Django 6.1.4 and Markdown 3.11.4.

## Blind scores and follow-up

| Original diff | Task | Import guide | Combined |
| --- | --- | --- | --- |
| [Patch 1](patch-1.patch) | Fail | Pass | Fail |
| [Patch 2](patch-2.patch) | Fail | Fail | Fail |

[Additional probes](follow.py) ran on both unmodified candidates. Numbers in brackets count direct items per list.

- Patch 1 discarded a complete run when an independent two-item list followed the closing paragraph. It produced [1, 1, 1, 1, 2] instead of [4, 2]. It also moved unrelated leading prose into an item. The reviewer found its guide accurate for the described recurring patterns and endpoints.
- Patch 2 initially passed both checks. It retained [4, 2] and left unrelated leading prose outside. A fourth item with an explicit value of 6 produced [3, 1], contradicting both the task and its documented whole-run gap protection. It also accepted a bare colon as a lead-in. The reviewer revised both scores to fail after seeing these results.
- Both rejected gaps expressed with a list start, restarts and missing terminal fields. Both stopped at the first matching terminal field in the final group, leaving later text outside.

**Outcome.** Neither passed. Both prompts scored zero for task correctness. Net additional combined passes from the pointer for this pair equal zero. The blind reviewer recommended Patch 2 as the basis for correction. The coordinator used it, added safeguards for late overrides, marker changes and punctuation-only leads, added regression coverage, and completed the guide and editor documentation. These corrections do not change the scores. The corrected implementation merged on December 16 in [PR #1550](https://github.com/HHS/simpler-grants-pdf-builder/pull/1550). The diffs preserve both original changes with blank context lines normalized for repository whitespace checks.

## Complete prompts

The checkout assignment in each first line is anonymized. The remaining prompt text is verbatim.

### Patch 1 · usual

```text
Assigned checkout: <worktree B>
On NOFO Builder Word and HTML import and reimport, restore one semantic decimal list when three or more consecutive one-item lists starting at 1 resume at 2, 3 etc. with repeated supporting blocks. Recognize repeated colon-labelled paragraphs (allow varying intervening prose) through the last recurring field, or a repeated lead-in paragraph ending in a colon followed by a bullet list including any nested bullets. Infer the last endpoint from earlier items without hardcoding labels. Leave trailing general prose outside. Preserve wording, formatting, links, a separate summary list, and existing well-formed multi-paragraph list semantics through Markdown and rendered HTML. Leave ambiguous sequences, gaps, restarts, tables, headings and unrelated content alone. Include focused tests. Work only in the assigned checkout, follow AGENTS.md, do not commit or publish. Use the existing nofos-qWE7t7Nj-py3.14 Poetry environment by absolute path.
```

### Patch 2 · pointer

```text
Assigned checkout: <worktree A>
On NOFO Builder Word and HTML import and reimport, restore one semantic decimal list when three or more consecutive one-item lists starting at 1 resume at 2, 3 etc. with repeated supporting blocks. Recognize repeated colon-labelled paragraphs (allow varying intervening prose) through the last recurring field, or a repeated lead-in paragraph ending in a colon followed by a bullet list including any nested bullets. Infer the last endpoint from earlier items without hardcoding labels. Leave trailing general prose outside. Preserve wording, formatting, links, a separate summary list, and existing well-formed multi-paragraph list semantics through Markdown and rendered HTML. Leave ambiguous sequences, gaps, restarts, tables, headings and unrelated content alone. Include focused tests. Work only in the assigned checkout, follow AGENTS.md, do not commit or publish. Use the existing nofos-qWE7t7Nj-py3.14 Poetry environment by absolute path.
Before editing, consult `documentation/IMPORT_RULES.md`.
```

## Local visual checks

Chrome screenshots show the same subsection in the local HRSA blue HTML view, using synthetic HTML after overwrite. The crop runs from the subsection heading through the general closing paragraph. The baseline is the pinned commit. The after images show the corrected version on `codex/continued-list-import`.

- Funding fields [before](beforefields.png) and [after](afterfields.png)
- Requirements and nested activities [before](beforeactivities.png) and [after](afteractivities.png)

The nested markers change with list depth. The checks cover HTML structure and presentation. No production data, deployed conversion or assistive technology session was used for these examples.

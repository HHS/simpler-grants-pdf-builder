# Literal bullet import repair — December 7, 2026

[Evidence index](README.md)

**Status:** not scored. The requested repair was already present in the shared
starting commit, so this pair cannot measure whether a direct pointer to the
import-rule guide changes the patch outcome.

**Task.** Review the reported legacy-authoring pattern in which literal `• `
root items and `o ` child items are embedded in ordinary paragraphs rather
than supplied as semantic Word lists. Implement a narrowly scoped import
repair, add focused tests, and document the import rule. The Funding
Opportunity Goals subsection was explicitly out of scope.

The production review found this pattern in ten subsections of one NOFO. This evidence does not alter that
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

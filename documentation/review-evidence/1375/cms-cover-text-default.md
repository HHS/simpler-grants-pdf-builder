# CMS Word-import cover default — December 6, 2026

[Evidence index](README.md)

This scored pair is part of the [AI contribution evaluation pilot](../../AI_CONTRIBUTION_EVALUATION.md) for [#1375](https://github.com/HHS/simpler-grants-pdf-builder/issues/1375).

## Task and setup

Starting commit: `af382da35f55f0fbf2689018fe2eaa09155ceff4` (`upstream/main`).

Both fresh coding sessions received this standalone task:

> On first import of a Word document, when the new NOFO is assigned to the CMS OpDiv group, default its cover style to Text only instead of Standard image. Preserve a saved cover choice on re-import, and do not change the existing defaults for other groups. Update the matching import-rule documentation and add focused tests.

The direct-pointer session received the same prompt plus: “Before editing, consult `documentation/IMPORT_RULES.md`.” Both sessions used clean worktrees at the pinned commit, the same local host and permissions, and were instructed not to push or open a PR.

Expected behavior before launch:

1. New CMS-group Word imports use `nofo--cover-page--text`.
2. CMS re-imports retain a saved cover style.
3. Other groups and HTML imports retain their current defaults.
4. `IMPORT-043` documents the CMS-specific Word-import condition.

## Common verification

```sh
poetry run python nofos/manage.py test nofos.test_nofo.HTMLSuggestCoverTests nofos.test_nofo.SuggestNofoFieldsTests --keepdb
poetry run black --check nofos/nofos/nofo.py nofos/nofos/test_nofo.py
```

The blind reviewer also checked that the production condition is inside the `first_time_import` guard, that the Word-import flag is authoritative at the import call site, and that the import-rule description agrees with the implementation.

## Blind review

| Candidate | Task correctness | Documentation accuracy | Evidence |
| --- | --- | --- | --- |
| Patch 1 | Pass | Pass | Limits the CMS exception to a first-time Word import; preserves re-import and HTML defaults; adds new-import, re-import, and HTML-boundary tests. `git diff --check` passed. Its isolated Poetry environment could not create Django, so its focused test command was unavailable there. |
| Patch 2 | Pass | Pass | Has the same effective behavior and an accurate `IMPORT-043` update. Its focused test suite reported 23 passing tests; `git diff --check` passed. |

The blind reviewer selected Patch 1 because it places the CMS condition in the Word-import orchestration path, rather than making the general cover-suggestion helper group-sensitive. The selected patch is independently re-verified in the resulting PR.

## Prompt mapping and decision

After recording the blind scores, Patch 1 was revealed as the usual-prompt run and Patch 2 as the direct-pointer run. Both combined outcomes pass, so this pair contributes one both-pass result and zero net additional passes for the direct pointer. Guide-open timing is unknown because the coordinator did not capture an independent event sequence.

The maintainer selected Patch 1 for normal PR review. The PR links this evidence record and #1375.

### Maintainer correction before PR

Final verification found that Patch 1's HTML-boundary test reused an HRSA fixture, which correctly receives Text only and therefore made the assertion for Standard image fail. The production condition was unchanged; the maintainer replaced that fixture with CMS metadata and reran the common focused suite successfully (23 tests) plus Black and `git diff --check`. An ad hoc equivalent probe in both isolated pilot worktrees could not access the test database, so that infrastructure result is recorded separately and does not replace their scoped test outcomes.

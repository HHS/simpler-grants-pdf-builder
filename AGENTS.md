# AGENTS.md

Guidance for AI coding agents (Claude Code, Codex, etc.) working in this repository.

Follow the workflow in [`documentation/CONTRIBUTION_WORKFLOW.md`](documentation/CONTRIBUTION_WORKFLOW.md):
issue, branch, PR with a Conventional Commit title, CI, then squash and merge. It links to what to
read at each step and lists the rules that apply only to agents.

## Before drafting or editing an upstream issue or PR

Read `AGENTS.md` and the relevant row in
[What to read at each step](documentation/CONTRIBUTION_WORKFLOW.md#what-to-read-at-each-step)
from current upstream `main`. Do this even if the checkout or task already supplies
a copy of these instructions. Read the files on GitHub or run `git fetch upstream main`
and inspect them with `git show upstream/main:<path>`. Compare the completed body
with the current template before submitting.

## Upstream PR preflight

Complete these steps before running `gh pr create` or `gh pr edit`:

1. Fetch upstream `main`. Read its [Open the PR workflow row](documentation/CONTRIBUTION_WORKFLOW.md#what-to-read-at-each-step),
   linked guidance, and [PR template](.github/pull_request_template.md). For example,
   run `git fetch upstream main` and `git show upstream/main:.github/pull_request_template.md`.
2. Copy the upstream template to a temporary body file. Fill in Summary, Test plan,
   UI evidence, and Checklist. Link the tracking issue, review Editor Tasks,
   include applicable screenshots or explain their absence, and leave unverified
   checks unchecked.
3. Run `python3 scripts/check_pr_body.py <body-file>` and compare the completed
   body file with the upstream template. Then pass that file to `gh pr create
   --body-file` or `gh pr edit --body-file`. When using a GitHub API or
   integration, validate the local file first and submit its exact contents as
   the PR body.

## Upstream issue preflight

Before drafting, filing, or revising an issue, follow the
[shared issue-drafting procedure](documentation/ISSUE_DRAFTING.md). If your agent
supports repository skills, use the [issue-create skill](.agents/skills/issue-create/SKILL.md).

1. Read the issue-drafting procedure, selected issue template, label guidance, and
   triage guidance from current upstream `main`.
2. Copy the selected upstream template to a temporary body file, remove the YAML
   front matter, and fill in the body. Compare the completed file with the template
   to verify that the headings and order match. Check for duplicate issues, verify
   the exact labels against the live repository, and screen the body for sensitive
   information.
3. For CLI submissions, pass that same file to `gh issue create --body-file` or
   `gh issue edit --body-file`. When using the GitHub integration, submit the
   same verified body.

## Reuse existing issue labels

Before creating or relabeling an issue, inspect the repository's current labels and use their
exact names, including capitalization and emoji. Do not create a new label or a synonym unless
the user explicitly requests it. Preserve unrelated labels when updating an existing issue.
See [issue labels](documentation/CONTRIBUTION_WORKFLOW.md#issue-labels) for the current conventions.

## PR titles must follow Conventional Commits

Every PR title must start with a type prefix — `feat:`, `fix:`, `chore:`, `docs:`, `refactor:`,
`test:`, `ci:`, etc. — per [Conventional Commits](https://www.conventionalcommits.org/). This is
checked by `.github/workflows/pr_title_lint.yml` (advisory only, not a required check).

[release-please](https://github.com/googleapis/release-please) does not read the PR title — it
reads the commit message(s) that actually land on `main`. This repo allows squash and rebase
merges (merge commits are disabled): under squash, GitHub sets the resulting commit's message to
the PR title, so a conventional title is what determines categorization; under rebase, each
individual commit lands as-is and must itself be conventional, or the PR can silently disappear
from CHANGELOG.md despite a valid title. If that happens, add a `BEGIN_COMMIT_OVERRIDE` /
`END_COMMIT_OVERRIDE` block to the merged PR's description to fix it retroactively.

**Always squash and merge.** Don't rebase-merge, even though the repository allows it.

See `DEPLOYMENT.md` for the full contribution workflow, branch protection rules, and the hotfix
title convention.

## Documentation belongs in `documentation/`

Follow [documentation placement and maintenance](documentation/README.md#where-documentation-belongs).
Update an existing guide before adding a file. Put reusable guidance in a guide or
established topic folder, architectural decisions in `documentation/adr/`, and
issue/PR-specific investigations, experiments, screenshots and validation records
in `documentation/review-evidence/`, with a README and supporting files together.
Split dated results from current guidance and link both ways. Link durable guides
or topic indexes from `documentation/README.md`; individual evidence records do
not need separate entries there. Never create a top-level `docs/` directory.

Keep the reusable ADR template at `documentation/template.md`; discover it through
the documentation and ADR indexes. Reconcile proposal/status notes as implementation
lands, preserve historical evidence, and name a replacement before archiving a guide.
Before opening a PR and after review changes, check placement, reuse, indexes and
links, including path-dependent scripts affected by moves.

## Keep editor tasks current

When a change affects how someone imports, edits, reviews, previews, or exports a NOFO,
review [`documentation/EDITOR_TASKS.md`](documentation/EDITOR_TASKS.md) and update affected
tasks in the same PR. This includes changes to labels, navigation, permissions, prerequisites,
warnings, recovery steps, and automatic behavior that affects the task's outcome. Add a task
when an uncovered workflow needs instructions; preserve existing task IDs and anchors.

Check this before opening the PR and recheck against the final behavior after review changes,
before merging. In the PR checklist, confirm the instructions were updated or explain why no
update is needed. Routine internal changes with no effect on editor instructions need only a
brief explanation; they do not require a documentation edit.

## Keep Word export docs current

When a change touches Word (DOCX) export code, review
[`documentation/DOCX_EXPORT.md`](documentation/DOCX_EXPORT.md) and update it in the same PR.
This covers the GrabzIt helper (`generate_docx_download_response`, `is_valid_docx` and
`is_grabzit_word_export_enabled` in `nofos/bloom_nofos/utils.py`), the export views, the export
templates, the `truncate_anchor_links_for_docx` template tags, the `GRABZIT_*` settings and the
gunicorn timeout. The full file list is in
[DOCX_EXPORT.md § Keeping this page current](documentation/DOCX_EXPORT.md#keeping-this-page-current).

This includes the Prepare for clearance upload, document and summary templates.
The `Word Export Docs Check` workflow fails a PR that changes these files without changing
`DOCX_EXPORT.md`. If nothing the page describes has changed, add the `docs-not-needed` label and
say why in the PR description instead of making a placeholder edit.

## Runtime feature switches

If a feature should be enabled or disabled by an administrator after deployment,
manage its switch through Django Constance and read it through `constance.config`
when the behavior runs. Do not require an environment change or worker restart
for an operational feature toggle.

- Default new optional features to disabled.
- Explain the effect and any enablement prerequisites in the admin help text.
- If an environment variable supplies the initial default, document that a saved
  Constance value takes precedence.
- Test both states and verify that changing the switch takes effect without
  restarting workers.
- Update rollout, rollback, and affected editor instructions in the same PR.

Keep credentials, infrastructure configuration, and settings that must be fixed
at application startup in environment-based settings. Do not expose them through
Constance. A feature switch does not replace permission checks or required data
preparation.

## UI patterns

Before adding or changing user-facing UI, read
[documentation/UI_PATTERNS.md](documentation/UI_PATTERNS.md) and reuse relevant
shared components and typography utilities. Before implementing the UI, identify
the closest existing screen and its shared components, including patterns not yet
cataloged. Reuse those components, or explain in the PR why a different
implementation is needed. On editor pages that load Bootstrap,
check computed heading/alert styles and actual rendered fonts against an existing
Builder page; stylesheet loading alone does not prove the typography matches.
Extend the catalog when introducing another verified pattern; do not assume
undocumented screens follow it.

## Word export safety

Do not test GrabzIt Word export from a non-production environment using production credentials.
`GRABZIT_WORD_EXPORT_ALLOWED_HOSTS` is enforced server-side; keep it empty outside production until
that environment has dedicated GrabzIt credentials. See `DEPLOYMENT.md` § Word export environment
isolation. Never include credential or authentication-cookie values in source control, logs,
screenshots, issues, or pull requests.

## Opt-in AI contribution evaluation

When the maintainer asks to “run the #1375 pilot” for a task, follow the
[AI contribution evaluation procedure](documentation/AI_CONTRIBUTION_EVALUATION.md).
Ordinary coding and PR requests follow the normal contribution workflow. Link
any PR produced by a pilot run to its evidence record.

## NOFO import rules

This repo automatically transforms content on NOFO import (`.docx`/HTML upload) — footnote/endnote
handling, list/table repair, link cleanup, metadata suggestion, and more. Every one of these rules
is cataloged with a stable ID in `documentation/IMPORT_RULES.md`.

**Before changing behavior in any of these files, read that document. After changing it, update
the matching entry in the same change:**

- `nofos/nofos/nofo.py`
- `nofos/nofos/utils.py` (the Mammoth style map)
- `nofos/nofos/import_transforms.py`
- `nofos/nofos/nofo_markdown.py`
- `nofos/nofos/policy_language.py`
- `nofos/nofos/pdf_metadata.py`
- `nofos/nofos/endnotes.py`
- `nofos/composer/models.py` (`extract_variables`)

See `DEPLOYMENT.md` § Updating Import Rules for the full contribution policy.

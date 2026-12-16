# Contribution workflow

How a change gets from an idea to `main` and into `CHANGELOG.md`, for people
and AI agents alike. The diagram shows the order and the decision points; the
table under it links to the document that explains each step in detail.

This page is the overview. The rules themselves live in
[`DEPLOYMENT.md`](../DEPLOYMENT.md) (contribution workflow, branch protection,
releases, hotfixes) and [`AGENTS.md`](../AGENTS.md) (agent-specific rules).
If this page and those documents disagree, they win: fix this page.

Before opening an issue, use [quality review and triage](QUALITY_REVIEW_AND_TRIAGE.md)
to investigate design/accessibility or application-experience findings, choose a
response and explain a proposed priority. It connects support observations to
this contribution workflow.

## The workflow

```mermaid
flowchart TD
    A([Idea, bug, or request]) --> B[Pick an issue template:<br/>bug report or feature request]
    B --> C[Create the GitHub issue]
    B -. Agent-assisted .-> IA[Agent drafts using ISSUE_DRAFTING.md]
    IA --> IR{Contributor asked to file now?}
    IR -- Draft or review requested --> ID([Return the draft])
    IR -- Yes --> IP{Agent can post?}
    IP -- Yes --> C
    IP -- No access --> IH[Hand over draft and filing link]
    IH --> C
    C --> D[Branch off main<br/>handle/short-description]
    D --> E[Read the docs for what you're touching]

    E --> E1{Changing import behavior?<br/>nofo.py, utils.py, import_transforms.py, ...}
    E1 -- Yes --> E1a[Read IMPORT_RULES.md]
    E1 -- No --> E2
    E1a --> E2{Changing user-facing<br/>import errors?}
    E2 -- Yes --> E2a[Read IMPORT_ERROR_CODES.md<br/>and the copy rules in import_errors.py]
    E2 -- No --> E3
    E2a --> E3{Adding or changing UI?}
    E3 -- Yes --> E3a[Read UI_PATTERNS.md<br/>identify the closest existing screen<br/>and its shared components]
    E3 -- No --> F
    E3a --> E3b[Reuse those components or explain<br/>the different implementation in the PR]
    E3b --> F

    F[Write the code and tests] --> G{Does it change documented<br/>behavior, or need new docs?}
    G -- Yes --> G1[Update the owning guide or topic index<br/>file dated results under review-evidence/]
    G -- No --> H
    G1 --> H

    H[Run checks locally<br/>make format, make lint, make test] --> H1[Review EDITOR_TASKS.md<br/>update affected tasks or explain no update]
    H1 --> H2[Check documentation placement,<br/>reuse, indexes and moved links]
    H2 --> I[Read the PR guidance and template<br/>from current upstream main]
    I --> I1[Fill in Summary, Test plan,<br/>UI evidence, and Checklist<br/>and link the issue]
    I1 --> I2[Compare the body with the template<br/>and check the Conventional Commit title]
    I2 --> I3[Open a PR targeting main]
    I3 --> J[Wait for CI<br/>ci is required, PR title and description lint are advisory]
    J --> K{CI green?}
    K -- No --> L[Fix the cause and push] --> J
    K -- Yes --> K1[Recheck Editor Tasks and documentation placement<br/>against final review changes]
    K1 --> M[Squash and merge<br/>the PR title becomes the commit message]
    M --> N[release-please updates the release PR<br/>and groups the change in CHANGELOG.md]
    N --> O([Release PR merged: tag and release])

    M -.->|PR missing from CHANGELOG.md?| P[Add BEGIN_COMMIT_OVERRIDE<br/>to the merged PR's description]
```

## What to read at each step

| Step | Read this |
| --- | --- |
| Create the issue | [Bug report](../.github/ISSUE_TEMPLATE/bug_report.md) and [feature request](../.github/ISSUE_TEMPLATE/feature_request.md) templates, [issue drafting procedure](ISSUE_DRAFTING.md), [label guidance](#issue-labels), and [triage guidance](QUALITY_REVIEW_AND_TRIAGE.md#review-finding). Read these from current upstream `main` and compare the completed body with the selected template before submitting. |
| Branch off `main` | [`DEPLOYMENT.md` § 1. Create a feature branch](../DEPLOYMENT.md#1-create-a-feature-branch) and [§ Branch Protection Rules](../DEPLOYMENT.md#branch-protection-rules) |
| Changing import behavior | [`IMPORT_RULES.md`](IMPORT_RULES.md), [`DOCUMENT_PROCESSING.md`](DOCUMENT_PROCESSING.md) for the shared processing boundary, and [`DEPLOYMENT.md` § Updating Import Rules](../DEPLOYMENT.md#updating-import-rules) |
| Changing user-facing import errors | [`IMPORT_ERROR_CODES.md`](IMPORT_ERROR_CODES.md), and the "Copy rules" at the top of [`nofos/bloom_nofos/import_errors.py`](../nofos/bloom_nofos/import_errors.py) |
| Adding or changing UI | [`UI_PATTERNS.md`](UI_PATTERNS.md): identify the closest existing screen and its shared components before implementing the UI. Reuse those components, or explain in the PR why a different implementation is needed. The catalog is not a complete inventory; inspect the existing screen even when its pattern is undocumented, and extend the catalog when introducing another verified pattern. |
| Updating docs | Follow [placement and maintenance](README.md#where-documentation-belongs): reuse a guide or topic folder, put issue-specific investigations/experiments/validation in `review-evidence/`, and index durable guides or topic indexes. Use the [ADR template](template.md) for architectural decisions. Check placement and moved links before opening the PR and after review changes. |
| Editor task changes | [`AGENTS.md` § Keep editor tasks current](../AGENTS.md#keep-editor-tasks-current) defines when to update [`EDITOR_TASKS.md`](EDITOR_TASKS.md). Applies to people and agents; preserve existing task IDs and anchors. |
| Run checks locally | [`DEPLOYMENT.md` § Before You Push](../DEPLOYMENT.md#before-you-push) |
| Open the PR | [`DEPLOYMENT.md` § 2. Open a pull request](../DEPLOYMENT.md#2-open-a-pull-request), [Conventional Commits](https://www.conventionalcommits.org/), and the [PR template](../.github/pull_request_template.md). Read the repository guidance and template from current upstream `main` and compare the completed body with the template before submitting. Complete the Editor Tasks check: update affected instructions in the same PR or explain why no update is needed. |
| Wait for CI | [`DEPLOYMENT.md` § 3. CI must pass](../DEPLOYMENT.md#3-ci-must-pass) |
| Merge | [`DEPLOYMENT.md` § 4. Merge](../DEPLOYMENT.md#4-merge). Recheck Editor Tasks against the final behavior, including changes made during review, before merging. |
| Changelog and releases | [`DEPLOYMENT.md` § Releases](../DEPLOYMENT.md#releases) and [`release-please-config.json`](../release-please-config.json) (which title prefixes go in which changelog section) |
| Urgent production fix | [`DEPLOYMENT.md` § Hotfixes](../DEPLOYMENT.md#hotfixes) |

## Prepare a PR body before submitting

GitHub's web form prepopulates the template, but CLI and API submissions must
provide it explicitly. Before opening or editing a PR, copy the current
upstream template, complete every section, and run the preflight check:

```bash
git fetch upstream main
git show upstream/main:.github/pull_request_template.md > /tmp/nofo-pr-body.md
# Edit /tmp/nofo-pr-body.md.
python3 scripts/check_pr_body.py /tmp/nofo-pr-body.md
gh pr create --base main --title "chore: describe the change" --body-file /tmp/nofo-pr-body.md
```

For an API or GitHub-integration submission, prepare and validate the same
local file, then submit its exact contents as the PR body. The checker confirms
that `Summary`, `Test plan`, `UI evidence`, and `Checklist` occur once and in
the required order. It does not confirm that the explanations or checklist
answers are complete or accurate.

The [PR description lint](../.github/workflows/pr_description_lint.yml) skips
Dependabot and qualifying Release Please PRs because those bots generate their
own descriptions.

## Issue labels

Before creating or relabeling an issue, inspect the repository's current labels in GitHub or run:

```bash
gh label list --repo HHS/simpler-grants-pdf-builder --limit 100
```

Reuse exact existing names, including capitalization and emoji. The established labels include:

- `Bug 🐛` for reported defects, rather than `bug`.
- `Feature request` for new features or improvements, rather than `enhancement`.
- `documentation` for documentation changes; the feature-request template also fits these requests.
- `Spike` for an experimental investigation rather than a committed feature change.
- `Priority: high`, `Priority: medium` and `Priority: low` for proposed priority, with rationale
  following [quality review and triage](QUALITY_REVIEW_AND_TRIAGE.md#review-priority).

Choose labels that fit the issue; not every issue needs every category. For documentation-only
requests, replace the feature template's default label with `documentation` when appropriate.
Do not create new labels or synonyms unless explicitly requested. When updating an issue,
preserve unrelated labels, assignees and other metadata. Recheck the live label list if a
name in this guide or a template no longer matches the repository.

## Always squash and merge

Merge every PR with **Squash and merge**.

release-please builds `CHANGELOG.md` from the commit messages that land on
`main`, not from PR titles. A squash merge makes the PR title the commit
message, so a Conventional Commit title (`fix: ...`) is all it takes for the
change to land in the right changelog section. A rebase merge lands each
commit as it is: if any of them isn't Conventional-Commit formatted, the PR can
go missing from the changelog even though its title passed the lint check.

The repository still allows rebase merges, so this is a convention, not
something GitHub enforces. If a PR does go missing from the changelog, fix it
after the fact with a `BEGIN_COMMIT_OVERRIDE` block, as described in
[`DEPLOYMENT.md` § 2](../DEPLOYMENT.md#2-open-a-pull-request).

## People and agents

The workflow is the same for everyone: issue, branch, PR, checks, squash
merge. The differences:

**AI agents**

- Use the [shared issue-drafting procedure](ISSUE_DRAFTING.md) when drafting or filing an issue. Invoke `/issue-create` in Claude Code or `$issue-create` in Codex.

- Read [`AGENTS.md`](../AGENTS.md) first (Claude Code loads it through
  [`CLAUDE.md`](../CLAUDE.md)), then this page.
- Never push to `main` or force-push a shared branch. Work on a branch and
  open a PR.
- Don't merge a PR unless a person has told you to.
- Never put credentials, tokens, or authentication-cookie values in code,
  logs, screenshots, issues, or PRs.
- When a check fails, find and fix the cause. Don't skip or disable the
  test.

**People**

- One-time setup: `poetry run pre-commit install` and a `.env` file. See the
  [local development guide](LOCAL_DEVELOPMENT.md#run-with-poetry).
- There are no required reviewers, so you can merge your own PR once CI is
  green. Ask for a review anyway when a change is risky or affects users.
- For an urgent production fix, use the hotfix title convention
  (`fix: [Hotfix] ...`) in [`DEPLOYMENT.md` § Hotfixes](../DEPLOYMENT.md#hotfixes).
  CI must still pass.

## Known gaps

- **UI guidance has partial coverage.** [`UI_PATTERNS.md`](UI_PATTERNS.md)
  documents selected patterns, including file-upload errors, loading progress
  modals, and import recovery controls. It is a starting point for people and
  agents, not a complete design system. Import-specific messages also have
  [`IMPORT_ERROR_CODES.md`](IMPORT_ERROR_CODES.md) and the copy rules in
  `import_errors.py`; other use cases can be added as they are reviewed.
- **Squash merge isn't enforced.** Turning off rebase merging in the
  repository settings would make the rule above automatic. That needs a
  repository admin.

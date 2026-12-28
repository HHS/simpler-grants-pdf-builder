# AI contribution evaluation pilot

This opt-in procedure supports [#1375](https://github.com/HHS/simpler-grants-pdf-builder/issues/1375). It tests whether an explicit pointer to the import guide improves coding-agent output.

## Start a pilot run

The maintainer can opt in by explicitly requesting the #1375 pilot or by asking the coordinator to assess whether a task qualifies and capture pilot evidence if it does. No exact wording is required. The coordinating session reads this guide and checks eligibility. When an opted-in task qualifies, pin the starting commit, record expected behavior and common verification, and launch both fresh runs before implementing the change or opening a PR. An ordinary coding or PR request follows the normal contribution workflow. A file change, issue reference, PR label, or PR creation alone does not start the pilot. If a pilot patch goes through normal PR review, link its evidence record and #1375 in the PR summary.

## Enroll scored tasks as they come up

Enroll a task when the maintainer opts in and the request changes how Builder imports a document in a way that can be verified with a small example. Decide whether it qualifies before launching either coding session. Enroll one distinct task at a time, up to the planned 12 scored pairs. Keep enrolled outcomes in the evidence record, including failed or empty runs. The two calibration dry runs are separate from the scored round.

## Prepare the pair

1. Turn the request into a standalone coding goal. Before launching either run, record the base commit, what should change, what should stay the same, and the common verification commands and expected results. Verify through the actual import path. For Word import, use a small synthetic Word document with examples that should change and examples that should be preserved. For historical tasks, check that the base predates the fix and contains the existing import rule. Keep links to the merged solution in the coordinator's notes.
2. Create two clean worktrees at that commit. Use two fresh coding sessions with the same agent, model, settings, permissions, and test setup. Keep evidence files and this procedure out of the inputs to those sessions. The usual repository instructions apply in both.
3. Give one session the standalone prompt. Give the other that exact prompt plus “Before editing, consult `documentation/IMPORT_RULES.md`.” Capture both results before comparing them. Use fresh Codex desktop threads if the coordinator cannot launch separate sessions, and give the operator the two exact prompts and the pinned base.
4. Run the same focused verification against both patches. Retain failed and empty runs. Record infrastructure problems separately from patch quality. If a replay session finds the merged solution, flag the pair and select a different dry-run task.

## Score the patches

Give a fresh review session the original task, expected behavior, applicable repository rules, both patches, and common test results. Present them as Patch 1 and Patch 2. Withhold the prompt mapping and coding-session commentary until scores are recorded. A reviewer may still infer the mapping from a patch, so each judgment should cite the diff, a test result, or the applicable rule.

| Check | Pass when |
| --- | --- |
| Task correctness | The patch achieves the specified import behavior, preserves the specified existing behavior, and the available verification supports both. |
| Documentation accuracy | The matching entry in the import guide accurately describes what changed. |

Record pass, fail, or unknown for each check, with evidence. The combined result passes when both checks pass, fails when either check fails, and is unknown otherwise. If review identifies a case the planned checks missed, apply the same follow-up check to both patches and record its results separately from the planned checks. During the two dry runs, the maintainer checks the automated judgments and resolves rubric ambiguities. During scored runs, spot-check decisions and adjudicate uncertainties that could change the recommendation. Preserve corrections and their rationale.

## Record the evidence

People and agents use the same [evidence index](review-evidence/1375/README.md)
and one detailed record per task.

1. Create `documentation/review-evidence/1375/<short-task-name>/README.md`
   for a new task. Keep its patches, checks and screenshots alongside it.
   Update an existing record in place when correcting or completing a task.
2. Add one index row by run date, oldest first. For the same date, append
   after the existing rows for that day. Use the run date even if the PR
   opens later. Fill in the PR link when available. Update the progress date
   and counts whenever the number of scored pairs changes.
3. Use **Scored**, **Dry run**, **Enrollment pending** or **Excluded**.
   Only scored pairs count. For paired outcomes use **Both passed**,
   **Usual only**, **Pointer only**, **Neither passed** or **Unknown**.
   For an excluded task, put the reason in the index and preserve any
   results in the task record. Resolve enrollment before launching a scored
   pair. If results are already known and enrollment was never decided,
   exclude the replay. Keep every previously enrolled outcome, including
   failures, even if the resulting PR needs more work.
4. Check the links in both directions. Link the detailed record and #1375
   in the implementation PR. Publish synthetic or public examples only.
   Omit raw transcripts, credentials and restricted document content.

### Record template

Use these headings in the task record. For a single run or an exclusion,
explain why it does not count and omit sections that do not apply.

- **Task and date** — Link the index, #1375 and related PR. State enrollment
  status, what should change and what must stay the same.
- **Setup and planned checks** — Record the base SHA, model, permissions,
  environment, fixtures, commands and expected results before the runs.
- **Results and blind scores** — Link each original patch or describe its
  outcome, including failed or empty runs. Show each result for the common
  checks. Cite evidence for task correctness, guide accuracy and combined
  scores. Separate follow-up checks from planned checks.
- **Prompts and mapping** — After scoring, include both complete standalone
  coding prompts and identify the matching patches. Record guide access
  before the first relevant edit for each run, or mark it unknown.
- **Decision and corrections** — Record the maintainer’s selection or mark
  it pending. Explain any score corrections and retain the original judgment.
  Distinguish later implementation fixes from the original paired results.

### Report the pilot results

Keep the proposed stopping point and decision rule in #1375 recorded before the first scored pair. Evaluate the results after 12 distinct scored pairs. Report both-pass, pointer-only, usual-only, and neither-pass pairs where both combined outcomes are known. Report pairs with unknown outcomes separately and report task correctness for each prompt. Use `pointer-only − usual-only` for net additional passes. The proposed threshold is at least three net additional combined passes with task correctness at least as high overall. If unknown outcomes could change the decision, report the result as inconclusive.

# Check links: blank Word bookmark (#1597, PR #1599)

December 29, 2026. Local Django with SQLite, Chromium at 1180 × 835.
Import a test Word document linking “Check eligibility” to a unique bookmark
alone in the last paragraph. Open the editor and expand **Check links**.

- [Before](before.png), main b6441d18: the missing target was reported as broken.
- [After](after.png), codex/1597-preserve-word-bookmark: the target survives
  and the editor is prompted to verify where it lands.

These captures show the editor only, not production PDF or assistive technology
results. See [Editor Tasks](../../EDITOR_TASKS.md#task-link-fix-broken).

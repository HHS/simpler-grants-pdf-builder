# Team edit dates

Captured December 28, 2026 for [issue #1589](https://github.com/HHS/simpler-grants-pdf-builder/issues/1589)
in local Chromium at 1440 × 900, using Django with SQLite and synthetic accounts.

1. Sign in as a superuser and open `/users/team` with the four sample accounts in email order.
2. Compare [before](before.png) on `0a0d6c4` with [after](after.png) on
   `benbrasso/team-last-edited`. The sample dates cover this year, a previous year
   and an account without recorded edits.
3. Sort Last edited twice. Missing dates came first in ascending order and last
   in descending order. At 390 pixels wide, the table scrolled within the page.

The screenshots show seeded dates. Django tests cover saving and reading dates.
These checks do not establish production data coverage or accessibility conformance.
See [how dates are recorded](../../BUILDER_METRICS.md#last-edited-on-the-team-page).

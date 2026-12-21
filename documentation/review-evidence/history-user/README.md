# NOFO history user column

Captured December 21, 2026 in local Chrome with Django and SQLite for
[PR #1562](https://github.com/HHS/simpler-grants-pdf-builder/pull/1562).
Compare [before](before.png) at `d30c9a31` with [after](after.png) on
`codex/history-user-attribution`. Both show the same **Latest Changes**
table on **See all updates** at a 1340 × 1000 viewport.

To reproduce, create four synthetic updates on one NOFO. Keep one account,
delete a second through Django after its edit, give the third event a retained
user ID without a matching account record, and leave the fourth unattributed.
Open the page as an authorized editor and capture the table. The three empty
cells now follow the [User column rules](../../DOCUMENT_HISTORY.md#user-attribution-in-nofo-history).
These captures do not establish which records survive in production.

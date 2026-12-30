# GrantSolutions intake: local verification (#1299, #1301)

December 28, 2026 (US Eastern), branch `mikec-ai/as-delivery-1299`.
See the [internal delivery contract](../../integrations/announcement-services/AUTOMATED_WORD_RETRIEVAL.md#internal-delivery-contract-1299-1301).

On PostgreSQL 17.11, from `nofos/`, the existing replacement race passed
before integration:

    python manage.py test nofos.tests_nofos.test_word_handoff_results.HandoffResultPostgresRaceTests

Run the delivery checks with:

    python manage.py test nofos.tests_nofos.test_word_handoff_import

These exercise claim fencing, receipt-level exclusion across two pins,
rollback, manual intervention, review warnings, permissions and replay.
A separate offline check supplied two simulated storage responses to #1486's
retrieval helper (7844dab9). Identical Word bytes yielded one draft, retained
the edited title and left the scratch directory empty. This was not a live
exchange, a scan, or an SDK retry test.

## Same editor, same draft

Use the repository FY27 fixture and the scenario in
`test_warnings_and_conflict_visible_only_in_group`. Compare the edit page
using the main template at 7c1b56a7 and the branch template with the same
Django test client and draft. Test inputs force two conversion warnings, a
list review message and a changed delivery. Chrome at 1080 × 660 used local
static assets. The new warning headings use the existing alert typography.
No private source document, production record or AWS service was used.

[Before: original edit template](before.png) · [After: source, conflict and list review](after.png)

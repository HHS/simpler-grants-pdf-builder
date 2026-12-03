# Synthetic local discard verification

December 3, 2026. This covers the local synthetic portion of
[#1150](https://github.com/HHS/simpler-grants-pdf-builder/issues/1150).
See the [current pilot procedure](../../design-pilot/DESIGN_PILOT_LOCAL_HOST.md#discard-an-unaccepted-local-candidate).

- In Chrome at 390 px, the signed-in synthetic owner opened
  [the discard confirmation](discard-confirmation.jpg), canceled, and returned
  to the same intact candidate.
- Confirming then showed [Candidate discarded](discarded.jpg); reopening the
  candidate returned 404 and retrying the same invented Word file did not
  recreate it. The original fixture on disk was not changed or erased.
- Django tests cover CSRF, cross-owner access, stale confirmation after a design
  edit, acceptance blocking later deletion, receipt retries, old agent keys,
  targeted historical audit cleanup, and rollback on a late cleanup failure.

No renderer, background worker, real document, shared database, destination
draft, or production environment was used for discard.

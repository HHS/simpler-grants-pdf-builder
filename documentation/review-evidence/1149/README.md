# JSON design handoff browser verification

December 3, 2026 • [Issue #1149](https://github.com/HHS/simpler-grants-pdf-builder/issues/1149) • [PR #1459](https://github.com/HHS/simpler-grants-pdf-builder/pull/1459)

Tested implementation commit `5b01f375a1359bc9a5a3310494d49d0b30a16407`
in Chrome against a local Django server with a fresh SQLite database. The
document, operator, and destination group were synthetic. This did not test a
deployed environment, assistive technology, or PDF rendering.

1. Sign in as a test operator with the handoff permission and a destination
   group. The NOFO import page [does not offer the upload](disabled-entry.jpg) with the
   feature off; [it appears](enabled-entry.jpg) when enabled, without a restart.
2. Upload invalid JSON. The form [reports the error inline](invalid-file.jpg)
   and marks the input invalid.
3. Upload an image-free version 1 JSON file like the example in the
   [handoff guide](../../design-pilot/DESIGN_HANDOFF.md). The
   [review screen](review.jpg) shows Assistance Listing number `93.123` without
   creating a record. At 390 pixels, the same screen
   [does not overflow horizontally](review-narrow.jpg).
4. Confirm the upload. The [ordinary draft editor](saved-draft.jpg) opens with
   `93.123` preserved. Confirm the same file again for the same group. Builder
   returns the same draft URL, and the database still contains just one draft.

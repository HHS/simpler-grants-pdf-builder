# JSON design handoff browser verification

See also the [bundled synthetic cover rehearsal](bundled-cover.md).

## FY27 export and import follow-up

December 3, 2026. The full synthetic fixture at
`nofos/nofos/fixtures/design_pilot/full_fy27.docx` was generated with
`scripts/generate_design_pilot_full_fixture.py`. It contains an editable
introduction, six steps, contacts, appendix, two tables, and a Word bookmark.

- Same current synthetic candidate in Chrome: [before](fy27-export-before.jpg)
  and [after](fy27-export-after.jpg) the owner-only download action. On the
  [390 px review page](fy27-export-narrow.jpg), focusing the button and
  pressing Enter downloaded the same JSON bytes as the authenticated server
  request at that revision.
- The combined development checkout included the standard page-break fix
  from [#1460](https://github.com/HHS/simpler-grants-pdf-builder/pull/1460).
  Scoped local design saved a theme and two full-width table settings.
  The older preview and export were rejected. The current export preserved
  all nine sections, the introduction's role and anchor, both tables, 22
  contents links, the authored appendix link, Assistance Listing `93.123`, and
  all three default page breaks in a second local SQLite Builder. The
  receiving preview saved nothing and a retry opened the same editable draft.
- This is a synthetic engineering run. It is not evidence of human
  acceptance, real-data approval, deployed behavior, or PDF rendering.

## Original receiving slice

December 3, 2026 • [Issue #1149](https://github.com/HHS/simpler-grants-pdf-builder/issues/1149) • [PR #1459](https://github.com/HHS/simpler-grants-pdf-builder/pull/1459)

## Confirmation design follow-up

After an independent design pass, repeated the flow in Chrome against a fresh
local SQLite database with the same synthetic document. On the NOFO import
page, the [updated entry label](entry-updated.jpg) was visible to the authorized
operator but absent for a signed-in user without handoff permission. The
[revised confirmation](confirmation-updated.jpg) puts the title, opportunity
number, and destination group first, with the settings and content collapsed.
Compare with the [original confirmation](review.jpg) in the same interaction
state.

At 390 pixels, the [expanded disclosures](confirmation-narrow-updated.jpg)
opened with the Enter key and did not overflow horizontally. The heading's
computed font family, size, and weight matched the existing import page.
The upload error remained associated with its file input. Choosing a different
file returned to upload. Confirming opened the ordinary editor, and repeating
the upload and confirmation returned the same NOFO. This was not a screen
reader or PDF rendering test.

## Initial implementation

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

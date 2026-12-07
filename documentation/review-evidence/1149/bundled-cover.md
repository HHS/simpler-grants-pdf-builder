# Bundled cover asset: sealed local rehearsal

December 7, 2026. [#1149](https://github.com/HHS/simpler-grants-pdf-builder/issues/1149).
See the [handoff guide](../../design-pilot/DESIGN_HANDOFF.md#bundled-synthetic-cover-image)
for the supported contract.

- Ran two isolated localhost Builder processes with different SQLite databases and
  separate synthetic users. Imported the repository's invented `full_fy27_review.docx`.
- The candidate HTTP client selected the bundled geometric PNG by ID and proposed
  alt text. Preflight left the revision unchanged; the saved candidate HTML
  matched preflight HTML exactly.
- Used the source review interface to record the synthetic comparisons, accept and
  seal. In the receiving browser, verified the asset label and alt text, then
  explicitly created an editable draft from the sealed file.
- Chromium loaded the image at both origins and verified that both served the same
  pinned SHA-256 bytes with the same native `alt` value. The filtered candidate
  renderer and ordinary draft renderer are not expected to be pixel-identical:
  the screenshots show minor differences in logo styling and typography.
- Automated tests also rejected unknown IDs, blank alt text, unsigned imports,
  and missing or changed installed bytes before saving a receipt or draft. They
  verified an exact confirmation retry and return to the version 2 text cover.

No external asset retrieval, production operation, arbitrary upload, CSS, or PDF
was tested or enabled.

![Before: the text-only cover of an invented FY27 funding notice.](cover-before.png)

![Source after apply: the same notice with a synthetic geometric cover.](cover-source.png)

![Receiver: the editable local draft renders the same synthetic cover image.](cover-destination.png)

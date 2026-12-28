# Local Word upload without a document-classification step

December 8, 2026 · [#1145](https://github.com/HHS/simpler-grants-pdf-builder/issues/1145) · [Local workspace guide](../../design-pilot/DESIGN_PILOT_LOCAL_HOST.md)

Local Chrome, same source upload screen and 1024px viewport. The pre-change
screen used the `cc92e10c` application code. Both use the shared file input.

| Before | After |
| --- | --- |
| ![Word upload with the invented-information checkbox](word-upload-before.png) | ![Word upload without the checkbox](word-upload-after.png) |

The after image was recaptured after Chrome confirmed the file chooser, the
`.docx` / 1 MB hint, and the submit button were all visible within the viewport.
The [upload controls close-up](word-upload-controls.png) shows all three at
their original scale rather than shrinking them with the full-page image.

At 390px there was no horizontal overflow. Submitting without a file showed
the inline field error; choosing the committed Word fixture then reopened its
candidate without the old form field. A fresh launcher run imported that
fixture without the old flag. No real document, shared receiver, or PDF was
used in this check.

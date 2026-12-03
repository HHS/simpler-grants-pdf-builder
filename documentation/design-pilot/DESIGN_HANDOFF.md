# Reviewed design JSON handoff

First image-free slice of [#1149](https://github.com/HHS/simpler-grants-pdf-builder/issues/1149).
It does not add production agent access, production transfer, or final PDF
verification. Use an invented fixture in a local test instance first.

## Download from the isolated pilot

On the current candidate review page, the owner can choose **Check and download
design file**. Builder rejects stale revisions and runs the same format
validation the receiver uses. This creates a version 2 file from the saved
candidate, not a second Word conversion. It does not grant acceptance or
associate a human approval with the resulting file. The receiving Builder
rechecks the file and the operator's destination access.

Version 2 preserves the editable **Before you get started** section, including
its fixed anchor and position, and the narrow table-header width markers
emitted by Builder's Word converter. It does not support raw HTML, images,
template variables, or arbitrary table attributes. Version 1 files are still
accepted without these version 2 fields and markers.

## Enable, review, and roll back

Enable **HHS_NOFO_DESIGN_HANDOFF_ENABLED** in Constance and grant selected
operators **Can import reviewed NOFO design handoffs**. The flag defaults to off
and takes effect without restarting. Superusers have the permission by default.
The signed-in operator can only create in their own group. Do not enable this
for real documents without the separate handling and operating approval in #1145.

Follow [Import a reviewed design file](../EDITOR_TASKS.md#task-design-handoff--import-a-reviewed-design-file).
Confirmation is bound to the authenticated user, destination group, exact payload
and a 15-minute preview lifetime. Re-uploading and confirming the same payload
for the same group opens the existing NOFO without overwriting it, or returns
an error if it is no longer available. The confirmation screen helps the operator
verify the destination and file contents; it does not attest to prior design
approval. The receipt retains the payload fingerprint, claimed source revision,
confirmation actor and time, not the file content. The current preview payload
is temporarily in the normal server-side session and removed on confirmation or
replacement; normal session cleanup applies to abandoned previews. Deployments
must retain server-side sessions for this pilot. Do not use the preview timestamp
as a physical deletion guarantee.

Turn the flag off to stop both review and confirmation immediately. Existing
drafts and receipts are retained. Disabling does not delete data or invalidate
the ability to edit an already saved draft through the ordinary editor.

## Minimum version 1 example

```json
{
  "version": 1,
  "source_revision": "1111111111111111111111111111111111111111111111111111111111111111",
  "nofo": {
    "title": "Synthetic design handoff",
    "number": "CDC-SYNTHETIC-001",
    "opdiv": "CDC",
    "assistance_listing_number": "93.123",
    "theme": "portrait-cdc-white",
    "cover": "nofo--cover-page--text",
    "inline_css": ".section--1 table { border-top: 3px solid #123456; }",
    "sections": [
      {
        "name": "Program description",
        "html_id": "program-description",
        "order": 1,
        "has_section_page": true,
        "html_class": "section--tables-full-width",
        "subsections": [
          {
            "name": "Criteria",
            "html_id": "criteria",
            "order": 1,
            "tag": "h2",
            "callout_box": false,
            "html_class": "page-break-before",
            "body": "See [criteria](#criteria).\n\n| A | B |\n| --- | --- |\n| One | Two |"
          }
        ]
      }
    ]
  }
}
```

The source revision is a 64-character lowercase hex identifier used for
traceability, not proof of authorship or prior approval. This is not a raw export
from the legacy Builder API. It explicitly includes the Assistance Listing
number (or an empty value when not provided) and excludes access, publication,
image/asset, and unsupported document fields. The pilot accepts plain Markdown
with supported links, no raw HTML or template variables, text-only covers, and
one narrowly scoped table top-border CSS rule. Unsupported content or layout is
rejected rather than guessed. Enabling the importer does not broaden the local
agent's permissions or require giving it any Builder credential.

See the [synthetic browser verification](../review-evidence/1149/README.md)
for the upload, preview, confirmation, and retry checks.

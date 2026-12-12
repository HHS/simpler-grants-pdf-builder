# Reviewed design JSON handoff

First image-free slice of [#1149](https://github.com/HHS/simpler-grants-pdf-builder/issues/1149).
It does not add production agent access, automatic transfer, or final PDF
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
emitted by Builder's Word converter. It also carries bounded subsection
list and table markup, including native list starts and marker types and
merged table cells. Builder checks elements, nesting, attributes, and links
at both ends and keeps the supported body unchanged. Plain comparison text
such as `> 3` doesn't require a special escape.

Arbitrary HTML, attributes, template variables, and ordinary-file images are
not supported. This is not full Word fidelity: for example, raw note and
bookmark markup is not added by the list/table change. Files containing the
newly supported markup require a receiver with matching support. Version 1
files are still accepted without the version 2 fields and markup.

## Synthetic pilot contract: carry an accepted snapshot between two local instances

This is the contract for the integrated synthetic walkthrough, not a deployed
feature or permission to connect to a real Builder environment.
Keep the existing format-validation download separate; a file that merely says
it was accepted never qualifies for the trusted path.

- **Source authority.** The signed-in candidate owner first accepts the current
  render and finding versions. A separate explicit seal-and-download action
  recomputes those versions, checks current ownership and the persisted acceptance,
  and runs existing format preflight. In the same SQLite transaction, store a
  single immutable transfer snapshot and freeze the candidate. Candidate-tool
  credentials never reach this action or the signing key.
- **Destination authority.** Carry the JSON by hand. The designated receiving
  instance holds only a pinned local source public key, and accepts only signed
  packages addressed to its own configured identifier. The signature binds the
  exact validated payload, source candidate/revision, acceptance evidence and
  transfer ID. Verify at both preview and confirmation, along with the receiving
  operator's current group and permission. The file does not grant group access.
- **Freshness and retries.** Before sealing, edits or changed evidence make an old
  acceptance unusable. After sealing, there is no edit, reopen or discard through
  either human or agent routes; a retry only returns the stored bytes. This is
  what makes offline verification possible without pretending that a signature
  can query current source state. A local issuer key/configuration reset takes
  outstanding packages out of trust; do not offer a per-file offline revocation
  promise. Receiver confirmation uses a unique transfer identity in its own
  database and read-back validation; an exact retry returns its one existing
  authorized draft, not a duplicate or an overwrite.
- **Discard and recovery.** Only unaccepted, unsealed local candidates can
  be discarded, with explicit confirmation and a stale-revision check. Cancel
  writes nothing. Confirm removes only the candidate and its owned draft from
  the source database. Verify transaction races with acceptance/sealing. Do not
  implement rollback by deleting a destination draft.
- **Scope.** Use the image-free payload or the isolated bundled cover exception
  below. Builder-owned static assets come from the receiving installation. Compare
  supported assets, fields and native HTML on both isolated instances, including
  internal links. Unsupported assets fail preflight. No shared database, API
  credentials, live service call, filesystem paths in packages, PDF or
  production runtime are required.

The signed artifact is evidence that this configured source sealed one accepted
snapshot. It is not clearance, a production approval, or general-purpose operator
identity federation. Product review should verify that the source freeze is clear
before the irreversible local seal action.

### Layout stylesheet handoff

A candidate with a scoped layout stylesheet uses handoff payload version 4.
The owner must accept its current revision and seal it; the unsigned
check-and-download flow cannot carry these styles. The receiving Builder must
support version 4 and be configured for signed import. Before saving, it
recompiles the signed layout rules for the document's valid section anchors
and checks that the compiled CSS exactly matches the reviewed stylesheet.
The result remains an editable draft. Nothing is published automatically.

A review-only workspace without a configured signer can still preview and
review the stylesheet, but it cannot transfer it.

Versions 1–3 retain their existing CSS and cover restrictions. A version 4
handoff is image-free. Remove the stylesheet, then review again, if you need
to switch to a bundled cover or send a design to an older receiver.

### Bundled synthetic cover image

A candidate that selects the single bundled synthetic image uses a sealed
version 3 payload. It carries the version 2 document, the asset ID, SHA-256
digest, and reviewed alt text, not image bytes or a path. The
receiving installation independently resolves the fixed image and verifies its
bytes both when previewing the file and before confirming the editable draft.
A missing or different image blocks import. The receiving confirmation displays
the cover and its alt text as details; it is not a rendered preview.

Both instances must run a compatible local pilot build with the same bundled
image. The regular importer and unsigned design download remain image-free.
Version 3 isn't a package for stock or user-uploaded covers, external URLs,
inline images, custom CSS, or production transfer. See the
[cover asset rehearsal](../review-evidence/1149/bundled-cover.md).

### Configure the two scratch profiles

Create two separate, owner-only (mode 0700) scratch directories and run the
existing isolated setup and migration steps for each. Set
`DESIGN_PILOT_ROOT` to the appropriate directory on every command. Use
`bloom_nofos.design_pilot_settings` for the source and
`bloom_nofos.design_pilot_receiver_settings` for the receiver. Start them on
distinct loopback ports.

An operator provisions an Ed25519 key pair and a random 32-character lowercase
hex receiver ID for this trial. The ID goes in the `handoff-recipient` text file
in both directories. Put the raw 32-byte private key in the mode-0600
`handoff-private-key` file in the source directory, and put only the raw
32-byte public key in `handoff-trusted-public-key` in the receiver directory.
Never share these scratch directories, use the same directory for both sides,
or reuse any production keys. The receiving instance refuses to trust a
directory containing a private key.

For repeated issuer runs, the isolated **source** can use an operator-managed
signing directory outside its private candidate directory. Set
`DESIGN_PILOT_ISSUER_ROOT`, `DESIGN_PILOT_ISSUER_RECIPIENT`, and
`DESIGN_PILOT_ISSUER_PUBLIC_SHA256` together on the source profile. The directory
holds the same fixed-name recipient and private-key files described above.
The fingerprint pins the raw Ed25519 public key (SHA-256, lowercase hex). The
issuer does not copy the key into the candidate directory. It refuses to seal
if the configured recipient or fingerprint no longer matches, including in a
run that was already started. This does not revoke a signed file already
downloaded; manage that trust on the receiving side.

On the receiver only, locally enable the handoff switch and grant the receiver
operator permission as described below. That profile requires a sealed file
even if the ordinary image-free importer is enabled. Applications running
without the explicit receiver profile retain the existing behavior; they
cannot substitute a plain handoff for a sealed local transfer.

## Enable, review, and roll back

### Receive signed image-free files in ordinary Builder

An approved receiving deployment can require a sealed design file without
running the isolated receiver profile. Use the same import screen and manual
confirmation. Configure all three startup settings for **one trusted source
and one destination group**:

- `NOFO_DESIGN_HANDOFF_RECIPIENT`: the same 32-character lowercase hex
  recipient identifier used when the source seals the file.
- `NOFO_DESIGN_HANDOFF_PUBLIC_KEY_HEX`: the 32-byte Ed25519 public key from
  the approved issuer, encoded as 64 hex characters. Never copy the signing
  private key to the receiver.
- `NOFO_DESIGN_HANDOFF_DESTINATION_GROUP`: the receiving Builder group code.
  The signed-in operator must belong to this group and have handoff permission.

When any of these values is set, ordinary Builder stops accepting unsigned
design files; a missing or invalid value does not fall back to the old import
mode. With none set, the existing unsigned image-free workflow is unchanged.
The isolated local receiver continues to use its own key files and retains its
separate bundled-cover rehearsal. Ordinary signed import accepts only
image-free files. Builder checks recipient, signature, content and current
operator before showing a preview and again before saving. Confirming the same
transfer returns its existing draft rather than duplicating it.

This configuration enables a receiving capability, not source authorization.
**Do not trust an agent-accessible launcher key in shared or production
Builder.** The current local launcher runs under the same OS identity as the
agent. File permissions and not copying the key into scratch do not isolate it
from that agent. A signature proves the configured key signed the file, not
that a separately authenticated person reviewed it. The local launcher is for
loopback rehearsal only. Before any shared pairing, use a signing service or OS
identity inaccessible to the agent and keep reviewer credentials outside the
agent's reach; that separation is not implemented by this receiver.

Keep the flag off until both the destination and signing-key operator are
approved. Turn it off to stop imports before removing or changing trust
configuration, then restart using the new settings. Outstanding signed previews
cannot be confirmed under different trust settings. Existing drafts and receipts
are unaffected. Do not strip a signature, switch to unsigned mode, or copy a
private key to recover from a rejected file.

See the [ordinary receiver browser rehearsal](../review-evidence/1149/README.md#signed-handoff-into-ordinary-builder)
for local verification and its limits.

### Administrator controls for all handoff modes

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
with supported links and bounded list/table HTML in version 2 subsection bodies
(no arbitrary markup or template variables), text-only covers, and
one narrowly scoped table top-border CSS rule. Unsupported content or layout is
rejected rather than guessed. Enabling the importer does not broaden the local
agent's permissions or require giving it any Builder credential.

See the [synthetic browser verification](../review-evidence/1149/README.md)
for the upload, preview, confirmation, and retry checks.

See the [integrated two-instance walkthrough](../review-evidence/1151/README.md)
for sealed transfer, receiver verification, and editable draft evidence.

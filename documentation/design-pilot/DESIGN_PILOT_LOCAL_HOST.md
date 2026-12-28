# Connected local design host

This is an isolated, human-operated local workspace under [#1147](https://github.com/HHS/simpler-grants-pdf-builder/issues/1147), built on the
[presentation-operation rules](DESIGN_CANDIDATE_OPERATIONS.md). It reuses Builder's
Word import, metadata suggestions, section graph, theme choices and HTML templates.
It does not run a model. The optional [candidate-only interface](DESIGN_CANDIDATE_INTERFACE.md)
adds narrow local HTTP tools without granting a broad human session.

## What it provides

- One manual Word upload, limited to 15 MiB, for permitted documents and test fixtures.
- Builder's standard automatic page breaks on new imports, applied before
  the candidate snapshot. They are not agent edits or applied retroactively
  to existing candidates.
- Original source bytes and SHA-256, a frozen imported-content snapshot, current
  presentation state and per-change reasons in an isolated SQLite database.
- Same-owner and current-group checks, duplicate-source retry protection, and
  transactional compare-and-swap for theme and section table-width changes.
- Optional HTML review links bound to the current candidate, rendered HTML,
  application/template/static bytes, lockfile and boolean feature flags. Old links
  and stale forms fail closed. Changes outside this workflow invalidate the run.
- An owner-only [design file download](DESIGN_HANDOFF.md) that preflights the
  exact current revision. Downloading does not accept or transfer anything.
- Disabled PDF controls. **DocRaptor stays disabled in all lower environments.**
  The optional offline proof below runs only in the workstation launcher.

The host reuses the bounded Word-container guard with readability recognition
disabled, then uses Builder's own structural and OpDiv validation. The standalone
readability uploader retains its existing recognition policy. Source documents do
not choose the owning user/group or grant additional operations.

## Start from Word in Codex or Claude Code

Open a trusted Builder checkout with the project's existing development
dependencies. Attach a permitted `.docx` (up to 15 MiB) in a new chat and say
**“Design my NOFO.”** The checkout ships the
[design-nofo skill](../../.agents/skills/design-nofo/SKILL.md) for both clients.
Opening the skill's GitHub URL only lets you read the instructions; it does
not install the skill or run Builder. For practice, use
[`full_fy27_review.docx`](../../nofos/nofos/fixtures/design_pilot/full_fy27_review.docx).

The skill uses `python3 scripts/design_nofo.py start --source /path/to/file.docx`
and the existing candidate tools. It doesn't need an existing candidate,
manual key creation, or a separate workstation skill. The checkout must not
contain application dotenv files; use the
[development dependency setup](../LOCAL_DEVELOPMENT.md#dependencies-for-local-word-design).
The launcher looks for an existing Python
environment; it doesn't install dependencies.

The skill saves design settings in a local output folder and can separately
return the localhost HTML review link. **Download design settings** creates
the same artifact, and the file survives stopping the preview server. Keep
the exact Word file from the final run (the corrected copy if supplied)
with it for [import into Builder](../EDITOR_TASKS.md#task-design-handoff--import-a-reviewed-design-file).

To practice a repair, duplicate the practice file above. In the duplicate,
change just the Eligibility heading to Normal, keeping the text. Ask the
agent to restore its heading level to match Program description. Compare
the first import with the fresh import of the corrected copy. Eligibility
should appear once as a navigable subsection, with its paragraph intact.
Check that the duplicate has not changed and that the exported JSON's
`source_sha256` matches the returned copy. Repeat with “settings only”
on the unmodified practice file and verify the settings match that file.

To use the optional preview, sign in using the local login note if prompted.
The server stops after an hour, or on `python3 scripts/design_nofo.py
stop --run <run>`. Candidate access can expire earlier. Stopping does not
erase source bytes or other scratch files; the operator owns their cleanup.
No signing identity or destination is configured by this launcher. For
documents whose approved handling requires a separate operator
workspace, use the scoped interface from outside that workspace; the
same-user launcher doesn't isolate the operator's files or credentials.

### Optional offline print proof

This is an opt-in tool for technical pilot workstations. Prince is the only
supported renderer. Without it, use the usual HTML review and settings
export, then check the final PDF in Builder.
That final review is still necessary even with a local proof.

Before enabling proofs, the operator must confirm permission to use Prince
locally for the intended work. Do not assume Builder's hosted PDF service
covers local use. The launcher checks the executable path, not licensing.

On an approved workstation, the technical operator installs a trusted,
appropriately licensed [Prince](https://www.princexml.com/) executable in
advance (tested with Prince 16). Neither the agent nor the launcher provisions
it. Set its absolute path before starting the agent, for example:

```sh
export NOFO_DESIGN_PRINCE="/absolute/path/to/prince"
```

Run the skill from the same Builder checkout throughout the session. The
agent's launcher commands must inherit this environment variable; setting it
in an unrelated terminal won't configure a running desktop app. Use matching system fonts
or set `NOFO_DESIGN_FONTS` to an absolute directory containing static TTFs:
`OpenSans-400.ttf` through `OpenSans-800.ttf` and `Lexend-400.ttf` through
`Lexend-700.ttf` in steps of 100. No fonts or tools are downloaded.

If you supplied `--python` at startup, pass the same path to `proof` and `export`.
When `start` reports `local_proof: true`, use a new filename per check:

```sh
python3 scripts/design_nofo.py proof --run <run> --revision <revision> --out <run>/before.pdf
python3 scripts/design_nofo.py proof --run <run> --revision <revision> --proposal <run>/proposal.json --out <run>/proposed.pdf
```

The first reads the current filtered HTML. The second repeats preflight without
saving; compare its digest with the preflight used for apply. Check the saved
revision again afterward. Each proof reports its renderer and consumes one
local tool request. Prince receives embedded local assets on stdin, with network and local file access
disabled and JavaScript off. Proofs stay in private scratch storage. Do not
upload them as design files. No deployed endpoint, PDF button or new permission.

Inspect page images for reflow. Links, logo styling, fonts and PDF-specific
Contents options can differ from production. Check diagnostics: a renderer can
emit a PDF despite rejecting PDF/UA tagging. Do not assume accessibility or
production parity. If unavailable, continue with HTML and flag unchecked layout.

<a id="run-locally-with-invented-documents-only"></a>

## Run the isolated local workspace

Use a test fixture for rehearsals. Use an actual document only where its
handling is permitted, including workstation storage, the agent workspace if
used, and cleanup. The upload form does not classify or approve documents.
See the [upload verification](../review-evidence/1145/README.md).

Use a clean checkout without dotenv files and the project's installed development
Python. Create a private scratch directory, then pass that exact absolute path as
`DESIGN_PILOT_ROOT` to every command. For example:

```sh
mktemp -d /tmp/builder-design-pilot-XXXXXX
```

Run each command with a clean environment. Replace the two bracketed paths below:

```sh
env -i PATH=/usr/bin:/bin:/usr/sbin:/sbin \
  DESIGN_PILOT_ROOT=/absolute/private/scratch-directory \
  DJANGO_SETTINGS_MODULE=bloom_nofos.design_pilot_settings \
  /absolute/development/python nofos/manage.py migrate --noinput
```

Create an ordinary local account in that scratch database with Builder's existing
user manager. Do not use production accounts, passwords or browser cookies.
Start the same profile with `nofos/manage.py runserver 127.0.0.1:8917 --noreload
--insecure`, then visit `http://127.0.0.1:8917/design-pilot/` and sign in.
`--insecure` serves repository static assets with DEBUG off; it does not disable
CSRF or authentication. `--noreload` is required because the profile intentionally
rejects inherited database/provider configuration.

The profile requires a user-owned mode-0700 root, rejects a linked database or key
file, generates a private session key, rejects ambient provider/AWS/database
configuration and clears export credentials. The request middleware accepts only
loopback requests to pilot, sign-in/out and static paths. Other Builder routes are
unreachable in this profile. Without this profile, pilot views return 404.
Python socket connection/send calls are denied as defense in depth. **These
checks are not an OS sandbox or proof of containment for arbitrary agent code.**

## Recover a candidate after an outside content edit

If the pilot reports that a candidate's content changed outside the pilot, stop
using that candidate and ask the developer running this local instance to clean
it up. Uploading the identical file again checks the existing candidate’s
integrity. A valid candidate reopens; an invalid candidate shows recovery guidance
without being replaced. Reuploading does not repair it. Ordinary theme and table-width changes do not cause this error.

For targeted recovery, stop the local server and open `nofos/manage.py shell`
using the same clean-environment command, Python and `DESIGN_PILOT_ROOT` used
above. In that shell, identify the candidate by the UUID in its review URL:

```python
from nofos.models import DesignPilotCandidate

run = DesignPilotCandidate.objects.select_related("nofo", "owner").get(
    pk="REPLACE_WITH_CANDIDATE_UUID"
)
print(run.pk, run.owner.email, run.source_name, run.nofo_id)
```

Verify that these identify the affected candidate and the intended local
account. This cleanup permanently removes its imported NOFO, saved
design changes and candidate history. Keep the original Word file for reupload.
Only after verifying the record, run:

```python
from django.db import transaction

with transaction.atomic():
    run.nofo.delete()
```

Deleting the associated NOFO also deletes its linked candidate through the
existing cascade. Deleting only the candidate would leave the NOFO behind.
Restart the server with the same profile, sign in and upload the original Word
file again. Other candidates and local accounts are retained.

Alternatively, start with a fresh private scratch directory, run migrations and
create a new test account as above. That starts an empty database with none of
the previous candidates or accounts. The old scratch directory still contains
its database, original source bytes and history until the developer removes it;
changing directories does not erase that data.

## Review limitations and remaining work

Theme choices are rebuilt on every read and write using the initiating person's
current authenticated group and Builder's `NofoThemeOptionsForm`. The imported
OpDiv does not grant theme permissions. The host validates the resulting theme
with the existing document and its unchanged cover, retains a permitted current
legacy theme only until changed away, and rejects forged selections server-side.
Owner/group changes invalidate access; agent-supplied group fields grant nothing.
The single-operation API still rejects cover mutations. The
[proposal API](DESIGN_CANDIDATE_INTERFACE.md#preview-and-apply-a-batch) can choose
the one bundled synthetic cover or return to text-only. The pure catalog alone
is not an authorization policy.

The preview removes scripts, forms, embedded frames, inline style sheets and
external navigation/resource URLs. Only local static resources, internal anchors
and PNG/JPEG data images are retained; a restrictive CSP also applies. Stored
source/content is not rewritten by this preview filter. Custom CSS and arbitrary
cover assets are rejected. Do not infer general asset or
external-link fidelity from the filtered preview. HTML review does not verify PDF
pagination, and opening it is not an acceptance prerequisite.

### Record a local design acceptance

The owner records the completed source-to-import and assets/links comparisons
on the review page. Compare the original Word file with the saved content and
metadata; explain allowed differences. Compare internal targets, local assets
and stored external addresses without fetching external resources. The form
records the reviewer's evidence; it does not turn the automated checks into
passes or permit overriding their failures. Resolve failed checks and review
nonblocking warnings before accepting. See [Editor Tasks](../EDITOR_TASKS.md#task-design-pilot-review).

The acceptance receipt records the authenticated owner, time, exact render
revision and a fingerprint of the current findings for that local candidate.
The completed-comparison notes are stored as linked review decisions for that
revision. Editing the design or changing its checks makes the receipt and its
comparison records historical; they do not apply to the new version. Retries of
a valid decision reuse the same receipt. Acceptance never creates or transfers
a destination NOFO and is not a production approval or a PDF QA result.

See the [December 3 synthetic acceptance evidence](../review-evidence/1148/README.md)
for the tested browser states and scope.

### Discard an unaccepted local candidate

Discard is an owner-only confirmation; opening the page or using Cancel does
not write anything. Confirm removes the exact current unaccepted draft and
its owned database artifacts, including the saved source copy and any old
pilot audit snapshots linked to that draft. If it cannot finish, the database
transaction rolls back. No rendering or PDF request is made. Accepted and sealed
candidates, incoming handoff results, unrelated drafts, and the original Word
file are not deleted.

The pilot is synchronous. A successful discard invalidates the candidate key
and keeps only a local owner-bound retry marker, not content or filename. It
prevents duplicate confirms and identical-source retries by that owner from
recreating the draft. To start again, import a revised Word file.
SQLite free pages, filesystem backups or snapshots, login events, and copies
outside the pilot are not guaranteed erased. The local operator controls
abandoned scratch directories and their eventual removal; no automatic
scheduled purge or shared retention policy is implied.

See the [December 3 discard verification](../review-evidence/1150/README.md)
for browser evidence and failure-path coverage.

No promotion, production transfer or model runtime is implemented.
An ordinary human login is **not** a candidate-scoped credential;
the optional HTTP interface uses separate expiring/revocable keys. Remaining
runtime and human-authority boundaries must be implemented and
independently reviewed before claiming #1147 complete or running agent/real-data
work. Processing is synchronous, not a cancellable worker. Governed retention and
full resource/time budgets are follow-up work; stopping the server does not erase
the scratch database, source bytes or local audit records.

The revision fingerprint is a freshness check, not an archived immutable HTML
artifact. Historical renderer reconstruction, broader fidelity support, trusted
transfer and governed retention remain follow-ups under #1148/#1149/#1150. This slice
does not close those issues or constitute operating approval.

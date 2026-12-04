# Deployment & Contribution Workflow

This document is intended for engineers onboarding to the [NOFO Builder](https://github.com/HHS/simpler-grants-pdf-builder) repository. It covers how to contribute code, what happens when you open a pull request, and how changes get deployed to production.

---

## Overview

The NOFO Builder follows a trunk-based development model. All work targets the `main` branch via pull requests. Direct pushes to `main` are not permitted.

Production deployments are triggered manually via GitHub Actions in a separate, related repository: [HHS/simpler-grants-gov](https://github.com/HHS/simpler-grants-gov).

---

## Branch Protection Rules

The `main` branch has the following rules enforced:

- **No direct pushes** — all changes must go through a pull request
- **No force pushes** — rewriting history on `main` is not permitted
- **No branch deletion**
- **CI must pass** — the `ci` status check must succeed before a PR can be merged
- **No required reviewers** — you can merge your own PR once CI is green

---

## Contribution Workflow

For a diagram of the whole flow, from issue to changelog, and links to what to read at each step, see [documentation/CONTRIBUTION_WORKFLOW.md](documentation/CONTRIBUTION_WORKFLOW.md).

### 1. Create a feature branch

Branch off of `main` and name your branch descriptively. There is no enforced naming convention in this repo, but aim for something like:

```
[your-handle]/[short-description]
```

### 2. Open a pull request

Open a PR targeting `main`. CI will run automatically on every PR.

Before opening the PR and again after review changes, follow the
[documentation placement and maintenance rules](documentation/README.md#where-documentation-belongs)
and complete the PR template documentation check.

**PR titles must follow [Conventional Commits](https://www.conventionalcommits.org/)** — start the title with a type prefix, e.g. `feat: ...`, `fix: ...`, `chore: ...`, `docs: ...`, `refactor: ...`, `test: ...`, `ci: ...`. This is enforced by `.github/workflows/pr_title_lint.yml` (not a required check, so it won't block merging) and, more importantly, is what [release-please](https://github.com/googleapis/release-please) uses to group merged PRs into CHANGELOG.md entries — see `release-please-config.json` for the type-to-section mapping. A title without a recognized prefix means the change is miscategorized or silently omitted from the changelog.

**This only works reliably under squash merge, so always squash and merge (see § 4).** Release-please reads the commit message(s) that actually land on `main`, not the PR title — squash merge is the one method where GitHub sets the resulting commit's message to the PR title, so those line up. Under rebase, your individual commits land as-is; if they aren't themselves Conventional-Commit-formatted, the PR can pass title lint and still be silently missing from the changelog. `pr_title_lint.yml` is advisory only (not a required check) — it nudges toward a good title, but doesn't by itself guarantee correct categorization under rebase. If a PR does go missing from the changelog, you can fix it after the fact: edit the *merged* PR's description to add
```
BEGIN_COMMIT_OVERRIDE
feat: whatever the PR actually did
END_COMMIT_OVERRIDE
```
and release-please will pick it up on its next run — no re-merge needed.

### 3. CI must pass

The Django CI workflow (`.github/workflows/django_ci.yml`) runs the full test suite:

```bash
poetry run python manage.py test
```

The PR cannot be merged until this check passes.

### 4. Merge

Once CI is green, you can merge your own PR. No human approval is required.

**Always use Squash and merge.** Squash merge makes the PR title the commit message on `main`, which is what release-please reads to build CHANGELOG.md (see § 2). The repository still allows rebase merges (merge commits are disabled), but don't use them: a rebase-merged PR whose individual commits aren't Conventional-Commit formatted silently drops out of the changelog.

---

## Releases

[release-please](https://github.com/googleapis/release-please) keeps a standing PR open with everything merged to `main` since the last release. Merging it isn't just internal bookkeeping — the resulting CHANGELOG.md entry is what users see via the "Latest updates" link in the app footer, so treat merging it as user-facing communication, not busywork to defer.

- **If a `feat:` in the batch improves the user experience**, merge the release PR (and request the corresponding production deploy — see below) as soon as it's ready. Don't wait for a fixed cadence just to sit on something users would benefit from seeing sooner.
- **If the batch is only `fix:`/`chore:`-type changes with no user-visible feature**, there's less urgency — it's fine to let those accumulate and merge on the regular cadence below, or bundle them into the next feature release, whichever comes first.
- **Otherwise, default to a weekly cadence** rather than letting the release PR sit open indefinitely. Merging it only cuts a CHANGELOG.md entry and a git tag — it does not deploy anything by itself (see Deployment below) — so there's no risk in merging promptly.
- **Merging the release PR also drives the "Latest release" banner.** Once a release is deployed, every page shows a banner linking to CHANGELOG.md, from the release date through the 5th business day after it. A newer release restarts the window. Superadmins can turn it off in Django admin (**Constance › Config › `CHANGELOG_BANNER_ENABLED`**). See [documentation/CHANGELOG_BANNER.md](documentation/CHANGELOG_BANNER.md).

---

## Updating Import Rules

The NOFO import pipeline (`.docx`/HTML → NOFO Builder) applies a large number of automatic content rules — footnote/endnote handling, list/table repair, link cleanup, metadata auto-suggestion, and more. Every one of these rules is cataloged in [`documentation/IMPORT_RULES.md`](documentation/IMPORT_RULES.md).

**If your PR adds, removes, or changes behavior in any of the following files, update `documentation/IMPORT_RULES.md` in the same PR** (add/edit/retire the matching `IMPORT-NNN` entry — see that document's own maintenance note for the exact convention):

- `nofos/nofos/nofo.py`
- `nofos/nofos/utils.py` (the Mammoth style map)
- `nofos/nofos/import_transforms.py`
- `nofos/nofos/nofo_markdown.py`
- `nofos/nofos/policy_language.py`
- `nofos/nofos/pdf_metadata.py`
- `nofos/nofos/endnotes.py`
- `nofos/composer/models.py` (`extract_variables`)

This isn't currently CI-enforced — it relies on the PR template checklist and reviewer judgment — so treat it as a hard expectation, not an optional nicety. If a change to one of these files is unrelated to import behavior (e.g. an unrelated bug fix or refactor), no doc update is needed; use judgment.

---

## Deployment

### Development

Merging to `main` does **not** automatically deploy the NOFO Builder to production. However, changes to infrastructure or workflow files may trigger an automatic deploy to the development environment via the `simpler-grants-gov` repository.

### Production

Production deployments are triggered manually. The deploy workflow lives in the [HHS/simpler-grants-gov](https://github.com/HHS/simpler-grants-gov) repository under `.github/workflows/`.

The deployment pipeline:

1. **CI runs** against the specified version
2. **Vulnerability scans** run after CI passes
3. **Deploy** runs only if both above pass, and includes:
   - Publishing the Docker image to the registry
   - Running database migrations
   - Deploying the release to the target environment

### Subsection conflict protection rollout

**For the first deployment of subsection save-conflict protection (#1075 / PR
#1076), deploy outside 9:00 a.m.–5:00 p.m. Eastern Time (`America/New_York`).**
This reduces interruptions for users with subsection edit forms open. Eastern
Time follows daylight-saving changes; the schedule is not a fixed UTC offset.

The change needs no database migration or existing-NOFO content rewrite. Open
pages are not automatically refreshed. A subsection form opened before the
deployment lacks the new hidden token: its next valid save is blocked, preserves
its submitted fields, and offers explicit review against the latest saved
version. The main NOFO edit page remains usable; opening a subsection loads the
new form. Do not bypass missing-token checks to accommodate old tabs or ask users
to refresh before preserving their work.

If old and new application instances overlap during rollout, old instances can
still accept unprotected saves. Protection is complete once the old instances
have been drained. After deployment, verify a normal save, a two-tab conflict,
and recovery of a form opened before deployment using a test NOFO. Confirm that
review does not save and that the eventual combined save checks again.

The [UI pattern](documentation/UI_PATTERNS.md#subsection-save-conflicts) describes
the recovery flow, and the [screenshot gallery](documentation/review-evidence/subsection-conflicts-1075/README.md)
shows its desktop and mobile states.

### Environments

| Environment | URL | Purpose | Notes |
|-------------|-----|---------|-------|
| `dev` | [nofos.dev.simpler.grants.gov](https://nofos.dev.simpler.grants.gov) | Primary development environment | Auto-deploys on changes to infra/workflow files |
| `staging` | No public URL | Likely unused | Has database and full infrastructure but no domain or HTTPS, and is not available as a manual deploy target. Likely created as a pre-prod validation environment but never adopted into the release workflow. Confirm with the team whether this environment is still needed. |
| `training` | [nofos.training.simpler.grants.gov](https://nofos.training.simpler.grants.gov) | Training and onboarding | Currently running a newer Postgres version (17.5) — may be testing a DB upgrade |
| `grantee1` | [nofos.grantee1.simpler.grants.gov](https://nofos.grantee1.simpler.grants.gov) | External stakeholder pilot | Dedicated environment for a specific grantee group |
| `prod` | [nofos.simpler.grants.gov](https://nofos.simpler.grants.gov) | Production | Clean domain, no environment subdomain |

### Word export environment isolation

See the [Word export runbook](documentation/WORD_EXPORT_RUNBOOK.md) for account ownership, credential rotation, and cutover verification.

GrabzIt stores the authentication cookies used for URL-to-DOCX conversion on the provider side. Production credentials must not be installed in another environment. Configure `GRABZIT_APPLICATION_KEY`, `GRABZIT_APPLICATION_SECRET`, and `GRABZIT_WORD_EXPORT_ALLOWED_HOSTS` together:

- Production uses its production-only credentials and allows only `nofos.simpler.grants.gov`.
- Development, staging, training, and grantee environments leave the allowlist empty until each environment has dedicated GrabzIt credentials. The UI reports that Word export is unavailable, and the server rejects direct requests before contacting GrabzIt.
- When dedicated non-production credentials are provisioned, configure only that environment's exact hostname in its allowlist. Never add a non-production hostname to the production deployment's allowlist.

If production Word exports fail after a provider configuration change, first remove or disable Word export in the non-production environment and verify through approved secret-management and deployment metadata that production references its production-only credentials. Never expose credential or authentication-cookie values in source control, command output, application logs, screenshots, issues, or pull requests; rotate credentials through the approved secret-management process if exposure is suspected. Invalid or blank provider output is rejected by the application rather than downloaded as a successful Word document.

Word export problems are logged as JSON to the application console through the `bloom_nofos` logger (warnings and errors only), so they reach log aggregation. Search for `GrabzIt Word export request failed`, `GrabzIt returned an invalid or empty DOCX`, or `GrabzIt Word export blocked for unconfigured host`. These entries include the export host, never credentials, cookie values, or document content.

### Monitoring

Each environment exposes a public health check endpoint that requires no authentication:

```GET /health```

This endpoint returns `{"status": "ok"}` with a `200` status code, and supports both `GET` and `HEAD` requests. It is used by UptimeRobot to monitor uptime across environments.

| Environment | Health check URL |
|-------------|-----------------|
| `prod` | `https://nofos.simpler.grants.gov/health` |
| `dev` | `https://nofos.dev.simpler.grants.gov/health` |
| `training` | `https://nofos.training.simpler.grants.gov/health` |
| `grantee1` | `https://nofos.grantee1.simpler.grants.gov/health` |

Live uptime and incident history are tracked on the [UptimeRobot status page](https://stats.uptimerobot.com/fSUIHr8Hva).

To trigger a deploy, a team member navigates to the **Actions** tab in the `simpler-grants-gov` repo, selects **Deploy NOFOs**, and clicks **Run workflow**, specifying the target environment and git ref (branch, tag, or commit SHA).

**Access requirements:** Triggering a production deploy requires admin access to the `simpler-grants-gov` repository. Admin access requires annual completion of HHS' Rules of Behavior (ROB) and Cybersecurity training modules, with certificates of completion on file.

---

## Trivy installation for CI scans

The Code Scans workflow downloads Trivy directly from GitHub Releases and verifies
its SHA-256 checksum before extraction, avoiding a dependency on `get.trivy.dev`.
The pinned Trivy action skips its built-in installation. To upgrade the scanner,
update `TRIVY_VERSION` in `.github/workflows/code_scans.yml` and verify the Linux
64-bit release archive and checksums are available. The Docker image continues
to pass between jobs as a workflow artifact.

## Before You Push

CI must pass before a PR can be merged, so it's worth running checks locally first to catch issues early.

**Run the test suite:**

```bash
make test
```

**Check linting** (without making changes):

```bash
make lint
```

**Auto-format code:**

```bash
make format
```

**Other useful commands:**

```bash
make migrate          # Run database migrations
make makemigrations   # Create new migrations
make showmigrations   # Check DB connection and show migrations
make build            # Build a Docker image
```

**Install pre-commit hooks** (one-time setup, runs formatting checks automatically on every commit):

```bash
poetry run pre-commit install
```

The following are excluded from formatting: static files, migration files, SVGs, and `.crt` files.

---

## Document history index rollout (#1142)

Keep `DOCUMENT_HISTORY_INDEX_ENABLED` unchecked in **Django admin → Constance →
Config** for initial rollout (default false). A saved Constance value overrides
the same-named environment fallback. Migration 0154
adds lookup tables; 0155 retains its identity but no longer runs a data backfill.
Do not fake/reverse migrations from the earlier deployment. After the rollout
has completed and all old workers have stopped, separately run
`poetry run python manage.py backfill_document_audit_index --chunk-size 100`
from `nofos/` in that environment. Measure load/duration on dev first; run only
one job at a time. Investigate unresolved ownership, then require a successful
`backfill_document_audit_index --check` before setting
`DOCUMENT_HISTORY_INDEX_ENABLED` to true in Constance and saving. This changes
subsequent requests without restarting workers or redeploying. Until then the
existing reader remains active, not an incomplete indexed history. Validate
first-page and Load More timing on the affected NOFO before sign-off. See
[document history deployment and rollback](documentation/DOCUMENT_HISTORY.md#migration-and-deployment).

## Hotfixes

If a fix needs to bypass the normal PR flow (e.g. a critical production bug), prefix the PR title with `fix: [Hotfix] ...` in lieu of an issue number — keep the `fix:` type prefix so the change still categorizes correctly in CHANGELOG.md, with `[Hotfix]` flagging why it skipped the normal flow. CI must still pass before merging.

---

## Key Files

| File | Purpose |
|------|---------|
| `.github/workflows/django_ci.yml` | Runs the test suite on every PR |
| `.github/workflows/main.yml` | Orchestrates CI on PRs and pushes to main |
| `nofos/bloom_nofos/.env.example` | Template for local environment variables |

---

## Related Resources

- [HHS/simpler-grants-gov](https://github.com/HHS/simpler-grants-gov) — monorepo where deploy workflows live
- [DEVELOPMENT.md (simpler-grants-gov)](https://github.com/HHS/simpler-grants-gov/blob/main/DEVELOPMENT.md) — broader development lifecycle documentation
- [Local development setup](documentation/LOCAL_DEVELOPMENT.md) — how to run the NOFO Builder locally

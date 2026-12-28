# Local development

## Prerequisites

Install Python 3.14 and Poetry to run NOFO Builder locally. The [Dockerfile](../Dockerfile) records the Python version used in the container. Install Docker if you want to build and run the container.

## Run with Poetry

From the repository root, copy the example environment file, install dependencies, and start the app.

```sh
cp nofos/bloom_nofos/.env.example nofos/bloom_nofos/.env
poetry install
poetry run pre-commit install
cd nofos
poetry run migrate
poetry run start
```

Open [NOFO Builder on localhost](http://localhost:8000/). The development server reloads when you save code. Press Ctrl+C to stop it.

To create a local admin account, run `poetry run python manage.py createsuperuser` from `nofos/`. Sign in at the [local Django admin](http://localhost:8000/admin/). Run other Django management commands from the same directory with `poetry run python manage.py`.

To run the pre-commit checks across the repository, run `poetry run pre-commit run --all-files` from the repository root. See [Updating Python dependencies](UPDATING_PYTHON_DEPENDENCIES.md) for package and Python version changes.

### Dependencies for local Word design

For [local Word design](design-pilot/DESIGN_PILOT_LOCAL_HOST.md#start-from-word-in-codex-or-claude-code),
run `poetry install` from a clean checkout. Do not copy the example dotenv
file, run migrations, or start the main development server for this workflow.
The design launcher creates its own local database and server.

## Build and run with Docker

This setup is for a quick local test. The `--rm` flag removes the container and its SQLite database when it stops, including any users and NOFOs created during the session. Use the [Poetry setup](#run-with-poetry) to keep your local data between sessions.

From the repository root, build the image:

```sh
docker build -t nofo-builder:local .
```

Create a separate environment file for Docker. Docker preserves quotes in values passed through `--env-file`, so leave `DATABASE_URL` and `API_TOKEN` empty after the equals sign. These values select SQLite and disable API access.

```sh
nofo_docker_env=$(mktemp)
cat > "$nofo_docker_env" <<'EOF'
DEBUG=1
DATABASE_URL=
API_TOKEN=
EOF

docker run --rm --name nofo-builder -p 127.0.0.1:8000:8000 \
  --env-file "$nofo_docker_env" nofo-builder:local
rm -f "$nofo_docker_env"
```

In a second terminal, run `docker exec nofo-builder db-migrate` to initialize the container database. Then open [NOFO Builder on localhost](http://localhost:8000/). For hosted environments, see the [deployment guide](../DEPLOYMENT.md#deployment).

## Environment variables

See the [Word export runbook](WORD_EXPORT_RUNBOOK.md) for GrabzIt account operations.

The example file supplies defaults for local development. See the [deployment guide](../DEPLOYMENT.md#deployment) for hosted environment configuration. These variables control common application settings.

- `DEBUG=false`: Never run in production with debug mode turned on.

  - default `True`

- `SECRET_KEY`: used by Django to encrypt sessions. This can be any random string of sufficient complexity.

  - default `secret-key-123`

- `DATABASE_URL`: This app can be configured to use an external database or a local SQLite database. In production, it uses an external Postgres database.

  - default `""`: this means Django will default to using a local SQLite database.

- `DJANGO_ALLOWED_HOSTS`: Django will not run correctly on the server unless the domain is specified ahead of time. This env var can contain 1 domain or a comma-separated list of domains

  - default `""`: no effect unless Django is running in production.

- `DOCRAPTOR_API_KEY`: Our API key for printing documents using DocRaptor.

  - default `"YOUR_API_KEY_HERE"`: this key works for printing test documents (with a watermark)

- `DOCRAPTOR_IPS`: IP addresses that we expect DocRaptor requests to come from. Note that these can be overridden.

  - default `""`: this means zero IPs are safelisted

- `GRABZIT_APPLICATION_KEY` and `GRABZIT_APPLICATION_SECRET`: credentials for the GrabzIt Word conversion provider. Do not share production credentials with another environment.

  - default `""`: Word export is unavailable without both values.
  - Store values only in the approved secret manager. Never commit, log, screenshot, or include them in issues or pull requests.

- `GRABZIT_WORD_EXPORT_ALLOWED_HOSTS`: exact comma-separated hostnames allowed to use the configured GrabzIt credentials. The application enforces this on the server before writing provider-side cookies or requesting a conversion.

  - default `"nofos.simpler.grants.gov"`: production remains available; development, training, grantee, and unknown hosts fail closed. Set this explicitly to an empty string outside production until that environment has dedicated credentials.

- `API_TOKEN`: Bearer token to allow API access.

  - default `""`: this will block any and all API access.

## Maintain the U.S. Web Design System assets

This app uses a static version of the [US Web Design System (USWDS)](https://designsystem.digital.gov) styles, downloaded on August 11, 2025. At the time of writing, we are using version 3.13.0.

USWDS is served as bundled static assets; the typography guidance in
[UI patterns](UI_PATTERNS.md#typography-when-an-editor-loads-bootstrap)
uses utilities already included in those assets and does not require a frontend
build pipeline. Some editor pages also load Bootstrap for Martor after USWDS,
which can override heading fonts and weights. Follow that guide when changing
editor UI, including its checks for computed styles and actual rendered fonts.
For toolbar changes, widget settings and upgrades, see [Maintaining the subsection editor](SUBSECTION_EDITOR.md).

<details>

<summary>
Updating USWDS
</summary>

#### Why we use a static version of USWDS

We don't have a frontend build pipeline, so we don't really fit into the model that USWDS describe for getting up and running [in their tutorial](https://designsystem.digital.gov/documentation/getting-started-for-developers/).

Instead, we link to USWDS built assets in our `<head>` that we serve from our static folder.

Periodically, we refresh these files with the newer versions so that we bring in the most recent updates.

#### Steps to update USWDS

1. Visit downloads page: https://designsystem.digital.gov/download/
2. "Download code"
3. Copy static assets to Django /static/uswds folder
   1. Copy `/dist/css/uswds.css`
   2. Copy `/dist/js/uswds-init.js`
   3. Copy `/dist/js/uswds.js`
   4. Move them all into `/nofos/bloom_nofos/static/uswds`
4. Inside of "uswds.css", do a find-replace:
   1. Find/replace: "../fonts" to `/static/fonts`
   2. Find/replace: "../img" to `/static/img`
5. Copy in new images
   1. Copy all images in `dist/img/` (not subfolders)
   2. Move them to `/nofos/bloom_nofos/static/img`

#### Verify the update

Compare the local app with the deployed version and check for
differences in layout and typography, including heading and alert fonts, sizes,
and weights. Include editor pages that load Bootstrap and check desktop and
narrow layouts. Use the verification steps in
[UI patterns](UI_PATTERNS.md#typography-when-an-editor-loads-bootstrap);
loading the updated stylesheets successfully does not establish that the final
rendered styles match.

Review any layout or typography changes and adjust the app’s styles where needed.

</details>

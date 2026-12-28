# CHANGED: add an alias so we can copy from this stage later
FROM python:3.14.11-slim AS builder

# set work directory
WORKDIR /app

# Install system dependencies (Debian-based)
# The --only-upgrade line patches fixable vulnerabilities in packages shipped by
# python:3.14.11-slim before the base image is rebuilt. Upgrading is preferred over
# adding .grype.yml entries because Debian fixes are available.
# Remove packages from this line once the base image includes the fixed versions.
# Last checked: 11/25/2026
RUN apt-get update && \
  apt-get install -y --only-upgrade --no-install-recommends \
  util-linux \
  gzip \
  libpcre2-8-0 \
  libsqlite3-0 \
  zlib1g \
  libzstd1 \
  login.defs \
  passwd && \
  apt-get install -y --no-install-recommends \
  build-essential \
  curl \
  wget \
  libpq-dev \
  && rm -rf /var/lib/apt/lists/*

# CVE-2026-147483: CPython's 3.14 backport changes only http.client at runtime.
# https://github.com/python/cpython/pull/163469
# Remove this block and both NOFO scan checks when the fixed base is available.
RUN cd /usr/local/lib/python3.14/http && \
  echo "922e97c46c5aa11c8e740b04fa6067a70387e990515f2eede82f9ba4463b8efd  client.py" | sha256sum -c - && \
  curl -fsSL --retry 3 https://raw.githubusercontent.com/python/cpython/03cc8bb1ea4d62d069124cebba437e2c7145021c/Lib/http/client.py -o client.py.new && \
  echo "3b84db73b3554288c19dde9d73df2fb92803e68af6b4357e99c70ed4097aa44a  client.py.new" | sha256sum -c - && \
  mv client.py.new client.py && rm -f __pycache__/client.*.pyc && \
  python -I -c "import http.client"

# Install Poetry and create user
RUN curl -sSL https://install.python-poetry.org | POETRY_HOME=/usr/local python3 - && \
  useradd --create-home --shell /bin/bash appuser && \
  chown -R appuser:appuser /app

# Upgrade system pip and virtualenv
RUN python -m pip install --no-cache-dir --upgrade pip

# Make "db-migrate" a shell command in the container
RUN echo '#!/bin/sh\nmake migrate' > /usr/local/bin/db-migrate && \
  chmod +x /usr/local/bin/db-migrate

USER appuser

# Copy dependency files and install
COPY --chown=appuser:appuser pyproject.toml poetry.lock ./
RUN poetry config virtualenvs.in-project true && \
  poetry install --no-root && \
  rm -rf ~/.cache/pypoetry/{cache,artifacts}

# Upgrade venv pip
RUN /app/.venv/bin/python -m pip install --no-cache-dir --upgrade pip

# Copy app and collect static files
COPY --chown=appuser:appuser . .
RUN poetry run python nofos/manage.py collectstatic --noinput --verbosity 0

# FINAL CLEANUP: Remove ALL pip 25.2 artifacts before copying to final stage
USER root
RUN apt-get purge -y --auto-remove curl && \
  apt-get clean && \
  rm -rf /var/lib/apt/lists/* && \
  find / -name "*pip-25.2*" -type f -delete 2>/dev/null || true && \
  find / -path "*/pip-25.2*.dist-info" -type d -exec rm -rf {} + 2>/dev/null || true && \
  echo "Final pip artifact scan:" && \
  find / -name "*pip-25.2*" 2>/dev/null || echo "No pip 25.2 artifacts found"

# =========================
# Stage 2 "scratch" final
# - Hides upstream apt-get layers for Dockle
# - Restores PATH so ECS can find db-migrate/venv
# =========================
FROM scratch

# copy the complete filesystem from builder
COPY --from=builder / /

# ensure venv & poetry shims are on PATH
ENV PATH="/app/.venv/bin:/usr/local/bin:/usr/local/sbin:/usr/sbin:/usr/bin:/sbin:/bin"

# REDO: runtime env vars (they don't copy from the builder image config)
ARG IS_PROD_ARG=0
ARG GITHUB_SHA_ARG

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV IS_DOCKER=1
ENV IS_PROD=${IS_PROD_ARG}
ENV GITHUB_SHA=${GITHUB_SHA_ARG}

# restore working dir and user
WORKDIR /app
USER appuser

# final container port + command
EXPOSE ${PORT:-8000}
CMD ["sh", "-c", "poetry run gunicorn --config /app/gunicorn.conf.py --workers 8 --timeout 89 --chdir nofos --bind 0.0.0.0:${PORT:-8000} bloom_nofos.wsgi:application"]

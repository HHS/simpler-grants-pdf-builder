"""Seed a throwaway SQLite database for the #1446 dashboard mockup.

Creates invented metrics facts (no real people, NOFOs or usage) so the existing
/nofos/metrics page renders populated charts, plus a synthetic superuser. Prints
a session key for capture_mockup.js. Run from ``nofos/``:

    DATABASE_URL=sqlite:////tmp/mockup-1446.sqlite3 \
        poetry run python ../documentation/review-evidence/1446/mockup_seed.py

The proposed active-time values are not stored anywhere: capture_mockup.js adds
them to the rendered page, because the feature does not exist yet.
"""

import os
import random
import sys
import uuid
from datetime import datetime, timedelta
from pathlib import Path

DB_URL = os.environ.get("DATABASE_URL", "")
if not DB_URL.startswith("sqlite:///") or Path(DB_URL[len("sqlite:///") :]).exists():
    sys.exit("Set DATABASE_URL to a new sqlite:/// file path (it must not exist yet).")

sys.path.insert(0, os.getcwd())
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "bloom_nofos.settings")

import django  # noqa: E402
from django.conf import settings  # noqa: E402

# Settings can ignore DATABASE_URL: when DB_HOST, DB_NAME, DB_USER and AWS_REGION
# are all set (including from a local .env), they select PostgreSQL instead.
# Check the database Django actually resolved before any connection or write.
database = settings.DATABASES["default"]
expected_path = Path(DB_URL[len("sqlite:///") :]).resolve()
if (
    database["ENGINE"] != "django.db.backends.sqlite3"
    or Path(database["NAME"]).resolve() != expected_path
    or expected_path.exists()
):
    sys.exit(
        "Django resolved a different database than the requested new SQLite file. "
        "Unset DB_HOST, DB_NAME, DB_USER and AWS_REGION (check bloom_nofos/.env)."
    )

django.setup()

from django.core.management import call_command  # noqa: E402
from django.test import Client  # noqa: E402
from django.utils import timezone  # noqa: E402
from users.models import BloomUser  # noqa: E402

from nofos.models import (  # noqa: E402
    ImportAttempt,
    MetricsActivity,
    MetricsActor,
    MetricsNofo,
)

rng = random.Random(1446)
GROUPS = ["cdc", "cdc", "cdc", "hrsa", "acf"]
MONTHS = [(2026, 9), (2026, 10), (2026, 11)]
# Median elapsed days per month, so the existing chart has a visible trend.
ELAPSED_DAYS = {9: 11.0, 10: 9.5, 11: 8.0}

call_command("migrate", verbosity=0)

actors = []
for i in range(40):
    actors.append(
        MetricsActor(
            id=uuid.uuid4(),
            joined_at=timezone.make_aware(datetime(2026, 8, 1 + i % 28)),
            included=True,
            group=GROUPS[i % len(GROUPS)],
        )
    )
MetricsActor.objects.bulk_create(actors)

for year, month in MONTHS:
    for actor in rng.sample(actors, 18 + month):
        MetricsActivity.objects.create(
            actor=actor, month=datetime(year, month, 1).date(), group=actor.group
        )
    for n in range(10 + month - 8):
        created = timezone.make_aware(datetime(year, month, 2 + n, 10))
        days = ELAPSED_DAYS[month] * rng.uniform(0.7, 1.3)
        MetricsNofo.objects.create(
            id=uuid.uuid4(),
            created_at=created,
            included=True,
            group=GROUPS[n % len(GROUPS)],
            first_live_at=created + timedelta(days=days),
        )
    for n in range(30):
        attempt = ImportAttempt.objects.create(
            warning_count=rng.randint(0, 4),
            error_code="IMPORT-NO-SECTIONS" if n % 12 == 0 else "",
        )
        # A save classifies eligibility from the (absent) user; set it afterwards.
        ImportAttempt.objects.filter(pk=attempt.pk).update(
            created_at=timezone.make_aware(datetime(year, month, 1 + n % 20, 12)),
            metrics_group=GROUPS[n % len(GROUPS)],
            metrics_included=True,
        )

viewer = BloomUser.objects.create_superuser(
    email="viewer@example.com", password=None, group="bloom"
)
client = Client()
client.force_login(viewer)
print(client.cookies["sessionid"].value)

from constance import config
from django.contrib.auth import get_user_model

from nofos.models import Nofo, Section, Subsection

U = get_user_model()
for email, su in (("editor@example.com", False), ("admin@example.com", True)):
    if not U.objects.filter(email=email).exists():
        U.objects.create_user(
            email=email,
            password="synthetic-pass-123",
            group="bloom",
            force_password_reset=False,
            is_superuser=su,
            is_staff=su,
        )
config.HHS_NOFO_AUTHENTICATED_PDF_METRICS_PILOT_ENABLED = True
config.CHANGELOG_BANNER_ENABLED = False
if not Nofo.objects.filter(number="NOFO-SYNTH-001").exists():
    n = Nofo.objects.create(
        title="Synthetic Community Health Grants",
        short_name="synthetic-health",
        number="NOFO-SYNTH-001",
        opdiv="Synthetic OpDiv",
        group="bloom",
        status="draft",
    )
    for i, name in enumerate(
        [
            "Basic information",
            "Program description",
            "Eligibility",
            "Application contents",
            "Application review",
        ],
        1,
    ):
        s = Section.objects.create(nofo=n, name=name, html_id=f"section-{i}", order=i)
        Subsection.objects.create(
            section=s,
            name=f"{name} details",
            order=1,
            tag="h3",
            html_id=f"sub-{i}",
            body="<p>Synthetic placeholder text for screenshots.</p>",
        )
print("NOFO", Nofo.objects.get(number="NOFO-SYNTH-001").pk)

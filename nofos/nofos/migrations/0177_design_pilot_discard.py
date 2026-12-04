import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("nofos", "0176_design_pilot_seal"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name="DesignPilotDiscard",
            fields=[
                (
                    "candidate_id",
                    models.UUIDField(editable=False, primary_key=True, serialize=False),
                ),
                ("owner_group", models.CharField(max_length=32)),
                ("revision", models.CharField(max_length=64)),
                ("source_fingerprint", models.CharField(max_length=64)),
                ("discarded_at", models.DateTimeField(auto_now_add=True)),
                (
                    "owner",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
            ],
            options={
                "indexes": [
                    models.Index(
                        fields=["owner", "source_fingerprint"],
                        name="nofos_desig_owner_i_9ccbd0_idx",
                    )
                ],
            },
        ),
    ]

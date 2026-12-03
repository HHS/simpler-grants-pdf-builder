import json
from unittest.mock import patch

from bs4 import BeautifulSoup
from constance.test import override_config
from django.contrib.auth.models import Permission
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.urls import reverse
from users.models import BloomUser

from nofos.models import DesignHandoffReceipt, Nofo


def package():
    return {
        "version": 1,
        "source_revision": "1" * 64,
        "nofo": {
            "title": "Synthetic handoff",
            "number": "CDC-SYNTHETIC-001",
            "assistance_listing_number": "93.123",
            "opdiv": "CDC",
            "theme": "portrait-cdc-white",
            "cover": "nofo--cover-page--text",
            "inline_css": ".section--1 table { border-top: 3px solid #123456; }",
            "sections": [
                {
                    "name": "Program description",
                    "html_id": "program-description",
                    "order": 1,
                    "has_section_page": True,
                    "html_class": "section--tables-full-width",
                    "subsections": [
                        {
                            "name": "Criteria",
                            "html_id": "criteria",
                            "order": 1,
                            "tag": "h2",
                            "html_class": "page-break-before",
                            "callout_box": False,
                            "body": "See [criteria](#criteria).\n\n| A | B |\n| --- | --- |\n| One | Two |",
                        }
                    ],
                }
            ],
        },
    }


@override_config(HHS_NOFO_DESIGN_HANDOFF_ENABLED=True)
class DesignHandoffTests(TestCase):
    def setUp(self):
        self.user = BloomUser.objects.create_user(
            email="handoff@example.test",
            password=None,
            group="bloom",
            force_password_reset=False,
        )
        self.user.user_permissions.add(
            Permission.objects.get(codename="import_design_handoff")
        )
        self.client.force_login(self.user)
        self.url = reverse("nofos:nofo_design_handoff")

    def preview(self, data=None):
        return self.client.post(
            self.url,
            {
                "action": "preview",
                "handoff": SimpleUploadedFile(
                    "handoff.json",
                    json.dumps(data if data is not None else package()).encode(),
                ),
            },
        )

    def confirm(self, token):
        return self.client.post(self.url, {"action": "confirm", "preview_token": token})

    def test_confirmation_puts_identity_first_and_collapses_design_details(self):
        upload = self.client.get(self.url)
        self.assertContains(upload, "Import a Builder design file")
        self.assertContains(upload, "Continue")
        preview = self.preview()
        self.assertContains(preview, "Confirm design import")
        self.assertContains(preview, "This does not publish anything.")
        self.assertContains(preview, "without overwriting it")
        html = BeautifulSoup(preview.content, "html.parser")
        self.assertEqual(
            [label.get_text() for label in html.select("main .grid-container > dl dt")],
            ["Title", "Opportunity number", "Destination group"],
        )
        details = html.find("summary", string="Design settings and content").parent
        self.assertFalse(details.has_attr("open"))
        self.assertIn("93.123", details.get_text())
        self.assertIn("Custom CSS", details.get_text())
        self.assertIn("See [criteria](#criteria).", details.get_text())

    def test_preview_and_confirm_preserve_required_data_and_retry(self):
        preview = self.preview()
        self.assertContains(preview, "93.123")
        self.assertContains(preview, "full-width tables")
        self.assertNotContains(preview, "<style>.section--1")
        self.assertEqual(Nofo.objects.count(), 0)
        self.assertEqual(DesignHandoffReceipt.objects.count(), 0)
        token = preview.context["token"]
        result = self.confirm(token)
        created = Nofo.objects.get()
        self.assertRedirects(
            result,
            reverse("nofos:nofo_edit", args=[created.pk]),
            fetch_redirect_response=False,
        )
        self.assertEqual(created.assistance_listing_number, "93.123")
        self.assertEqual(created.group, self.user.group)
        self.assertEqual(created.status, "draft")
        self.assertEqual(created.inline_css, package()["nofo"]["inline_css"])
        section = created.sections.get()
        self.assertEqual(section.html_class, "section--tables-full-width")
        sub = section.subsections.get()
        self.assertEqual(sub.html_class, "page-break-before")
        self.assertEqual(
            sub.body, package()["nofo"]["sections"][0]["subsections"][0]["body"]
        )
        self.assertEqual(DesignHandoffReceipt.objects.get().confirmed_by, self.user)
        rendered = self.client.get(reverse("nofos:nofo_view", args=[created.pk]))
        self.assertContains(rendered, package()["nofo"]["inline_css"])
        self.assertContains(rendered, 'href="#criteria"')
        self.assertContains(rendered, "<td>Two</td>", html=True)
        created.title = "Edited after import"
        created.save(update_fields=["title"])
        self.assertEqual(self.confirm(token).url, result.url)
        self.assertEqual(self.confirm(self.preview().context["token"]).url, result.url)
        created.refresh_from_db()
        self.assertEqual(created.title, "Edited after import")
        self.assertEqual(Nofo.objects.count(), 1)

    def test_replaced_preview_and_tampered_token_cannot_create(self):
        first = self.preview().context["token"]
        changed = package()
        changed["nofo"]["title"] = "Another draft"
        self.assertEqual(self.preview(changed).status_code, 200)
        self.assertEqual(self.confirm(first).status_code, 400)
        self.assertEqual(self.confirm(first + "bad").status_code, 400)
        self.assertFalse(Nofo.objects.exists())

    def test_cannot_confirm_after_group_or_permission_changes(self):
        token = self.preview().context["token"]
        self.user.group = "cdc"
        self.user.save(update_fields=["group"])
        self.assertEqual(self.confirm(token).status_code, 403)
        self.user.group = "bloom"
        self.user.save(update_fields=["group"])
        self.user.user_permissions.clear()
        self.assertEqual(self.confirm(token).status_code, 403)
        self.assertFalse(Nofo.objects.exists())

    def test_switch_disables_confirmation_without_restart(self):
        token = self.preview().context["token"]
        with override_config(HHS_NOFO_DESIGN_HANDOFF_ENABLED=False):
            self.assertEqual(self.confirm(token).status_code, 404)
            self.assertEqual(self.client.get(self.url).status_code, 404)
        self.assertFalse(Nofo.objects.exists())
        self.assertEqual(self.confirm(token).status_code, 302)

    def test_rejects_unsupported_fields_css_and_assets(self):
        for field, value in [
            ("group", "cdc"),
            ("cover_image", "image.png"),
            ("inline_css", ".section--1 table { display: none; }"),
        ]:
            with self.subTest(field=field):
                data = package()
                data["nofo"][field] = value
                self.assertEqual(self.preview(data).status_code, 400)
        data = package()
        data["nofo"]["sections"][0]["subsections"][0]["body"] = "![Example](image.png)"
        self.assertEqual(self.preview(data).status_code, 400)
        self.assertFalse(Nofo.objects.exists())

    def test_failed_persistence_rolls_back_draft_and_receipt(self):
        token = self.preview().context["token"]
        with patch(
            "nofos.design_handoff._build_document",
            side_effect=ValidationError("Failed"),
        ):
            self.assertEqual(self.confirm(token).status_code, 400)
        self.assertFalse(Nofo.objects.exists())
        self.assertFalse(DesignHandoffReceipt.objects.exists())

    def test_csrf_is_required_for_preview_and_confirmation(self):
        self.client.handler.enforce_csrf_checks = True
        self.assertEqual(self.preview().status_code, 403)
        self.assertEqual(self.confirm("no-token").status_code, 403)
        self.assertFalse(Nofo.objects.exists())

    def test_expired_preview_cannot_create(self):
        token = self.preview().context["token"]
        with patch("nofos.design_handoff_views.PREVIEW_TTL_SECONDS", -1):
            self.assertEqual(self.confirm(token).status_code, 400)
        self.assertFalse(Nofo.objects.exists())

    def test_retry_does_not_recreate_deleted_draft(self):
        token = self.preview().context["token"]
        self.assertEqual(self.confirm(token).status_code, 302)
        Nofo.objects.get().delete()
        self.assertEqual(self.confirm(token).status_code, 400)
        self.assertEqual(self.confirm(self.preview().context["token"]).status_code, 400)
        self.assertFalse(Nofo.objects.exists())
        self.assertEqual(DesignHandoffReceipt.objects.count(), 1)

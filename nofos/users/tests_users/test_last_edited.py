import json
from datetime import timedelta

from django.contrib.contenttypes.models import ContentType
from django.core.management import call_command
from django.test import RequestFactory, TestCase
from django.urls import reverse
from django.utils import timezone
from easyaudit.models import CRUDEvent
from freezegun import freeze_time
from users.models import BloomUser
from users.views import BloomUserTeamView

from nofos.last_edited import advance_last_edit
from nofos.models import MetricsActor, Nofo, Section, Subsection


@freeze_time("2026-12-28 16:00:00")
class LastEditedTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.admin = BloomUser.objects.create(
            email="admin@example.org",
            group="acf",
            is_opdiv_admin=True,
            force_password_reset=False,
        )
        cls.editor = BloomUser.objects.create(
            email="editor@example.org", group="acf", force_password_reset=False
        )
        cls.other = BloomUser.objects.create(
            email="other@example.org",
            group="bloom",
            is_superuser=True,
            force_password_reset=False,
        )
        cls.nofo = Nofo.objects.create(
            title="Original", group="acf", number="ABC", opdiv="ACF"
        )
        cls.section = Section.objects.create(
            nofo=cls.nofo, name="Start", order=1, html_id="start"
        )
        cls.subsection = Subsection.objects.create(
            section=cls.section, name="Overview", order=1, tag="h2", html_id="overview"
        )

    def last_edit(self):
        return MetricsActor.objects.get(user=self.editor).last_edited_at

    def test_saved_title_and_team_access(self):
        self.client.force_login(self.editor)
        self.assertIsNone(self.last_edit())
        url = reverse("nofos:nofo_edit_title", args=[self.nofo.pk])
        with self.captureOnCommitCallbacks(execute=True):
            response = self.client.post(url, {"title": "Revised"})
        self.assertEqual(response.status_code, 302)
        self.nofo.refresh_from_db()
        self.assertEqual(self.nofo.title, "Revised")
        self.assertEqual(self.last_edit(), timezone.now())
        self.client.force_login(self.admin)
        response = self.client.get(reverse("users:user_team"))
        self.assertContains(response, 'role="columnheader">Last edited')
        self.assertContains(response, "28 Dec")
        self.assertNotContains(response, self.other.email)
        self.assertEqual(list(response.context["team_users"]), [self.editor])

    def test_sort_key_empty_state_and_single_query(self):
        advance_last_edit(self.editor.pk, timezone.now() - timedelta(days=365))
        view = BloomUserTeamView()
        view.request = RequestFactory().get("/")
        view.request.user = self.other
        with self.assertNumQueries(1):
            dates = {user.pk: user.last_edited for user in view.get_queryset()}
        self.assertEqual(dates, {self.editor.pk: self.last_edit(), self.admin.pk: None})
        self.client.force_login(self.other)
        response = self.client.get(reverse("users:user_team"))
        self.assertContains(response, "Dec 2025")
        self.assertContains(response, 'data-sort-value="20251228')
        self.assertContains(response, "No edits recorded", count=1)

    def event(self, obj, fields, user=None):
        return CRUDEvent.objects.create(
            user=user or self.editor,
            content_type=ContentType.objects.get_for_model(obj),
            object_id=str(obj.pk),
            event_type=CRUDEvent.UPDATE,
            changed_fields=json.dumps(fields),
        )

    def test_history_keeps_each_editor_and_skips_import_days(self):
        with freeze_time("2026-12-20 16:00:00"):
            self.event(self.nofo, {"title": ["a", "b"]})
        with freeze_time("2026-12-21 16:00:00"):
            section = self.event(self.section, {"name": ["a", "b"]}, self.admin)
            saved = self.event(self.subsection, {"body": ["a", "b"]})
            self.event(self.subsection, {"body": ["b", "c"]}, self.admin)
        with freeze_time("2026-12-22 16:00:00"):
            self.event(self.nofo, {"action": "nofo_print"})
            self.event(self.nofo, {"updated": ["a", "b"], "updated_by": [1, 2]})
            self.event(self.section, {})
        self.event(self.nofo, {"action": "nofo_reimport"})
        self.event(self.subsection, {"body": ["x", "y"]})
        call_command("backfill_team_edits")
        self.assertEqual(self.last_edit(), saved.datetime)
        self.assertEqual(
            MetricsActor.objects.get(user=self.admin).last_edited_at, section.datetime
        )
        advance_last_edit(self.editor.pk, timezone.now())
        call_command("backfill_team_edits")
        self.assertEqual(self.last_edit(), timezone.now())

    def test_non_editor_requests_and_empty_changes_do_not_count(self):
        from unittest.mock import patch

        from django.urls import resolve

        for route, args, method, fields in [
            ("nofo_import", [], "post", {"title": ["a", "b"]}),
            ("nofo_import_overwrite", [self.nofo.pk], "post", {"body": ["a", "b"]}),
            ("print_pdf", [self.nofo.pk], "post", {"title": ["a", "b"]}),
            ("nofo_edit_title", [self.nofo.pk], "get", {"title": ["a", "b"]}),
            ("nofo_edit_title", [self.nofo.pk], "post", {"updated": ["a", "b"]}),
        ]:
            url = reverse("nofos:" + route, args=args)
            request = getattr(RequestFactory(), method)(url)
            request.resolver_match = resolve(url)
            with self.subTest(route=route, method=method), patch(
                "nofos.last_edited.get_current_request", return_value=request
            ):
                self.event(self.nofo, fields)
                self.assertIsNone(self.last_edit())

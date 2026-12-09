from datetime import timedelta
from unittest.mock import patch

from bs4 import BeautifulSoup
from constance.test import override_config
from django.contrib.auth.models import Permission
from django.core.exceptions import PermissionDenied
from django.http import Http404, HttpResponse
from django.template.loader import render_to_string
from django.test import RequestFactory, TestCase
from django.urls import reverse
from users.models import BloomUser

from nofos.models import Nofo, NofoReadabilityCheckpoint, NofoReadabilityScore
from nofos.readability import (
    INPUT_CONTRACT_VERSION,
    PROFILE_REFERENCE,
    get_metrics_package_version,
)
from nofos.readability_history_views import NofoReadabilityHistoryView


class ReadabilityHistoryUiTests(TestCase):
    def setUp(self):
        self.user = BloomUser.objects.create_user(
            email="history@example.com",
            password="synthetic",
            group="cdc",
            force_password_reset=False,
        )
        self.nofo = Nofo.objects.create(
            title="History test", opdiv="CDC", group="cdc", status="draft"
        )
        self.factory = RequestFactory()

    def checkpoint(
        self, index=0, partial=False, user=None, *, word_count=None, goals=None
    ):
        score = NofoReadabilityScore.objects.create(
            nofo=self.nofo,
            nofo_revision=self.nofo.updated + timedelta(seconds=index),
            profile_reference=PROFILE_REFERENCE,
            package_version=get_metrics_package_version(),
            input_contract_version=INPUT_CONTRACT_VERSION,
            schema_version="1",
            result_basis="structured",
            is_complete=not partial,
            goals=goals or {},
            result={
                "metrics": {
                    "word_count": {
                        "value": 100 + index if word_count is None else word_count,
                        "status": "calculated",
                    }
                }
            },
        )
        return NofoReadabilityCheckpoint.objects.create(
            score=score, saved_by=user, nofo_status_at_save="review"
        )

    def get_context(self, query="", user=None):
        request = self.factory.get("/history" + query)
        request.user = user or self.user
        with patch(
            "nofos.readability_history_views.render", return_value=HttpResponse()
        ) as renderer:
            response = NofoReadabilityHistoryView.as_view()(request, pk=self.nofo.pk)
        return renderer.call_args.args[2], response

    @override_config(HHS_NOFO_METRICS_ENABLED=True)
    def test_recent_fragment_shows_only_five_and_compares_sixth(self):
        for index in range(6):
            self.checkpoint(index)
        context, response = self.get_context("?fragment=1")
        self.assertEqual(len(context["readability_checkpoints"]), 5)
        self.assertNotEqual(
            context["readability_checkpoints"][-1]["change_summary"]["label"],
            "First snapshot",
        )
        self.assertEqual(response["Cache-Control"], "private, no-store")

    @override_config(HHS_NOFO_METRICS_ENABLED=True)
    def test_history_compares_word_counts_without_rewriting_old_goals(self):
        old_goals = {
            "word_count": [{"label": "Target", "operator": "at_most", "value": 13_500}]
        }
        old = self.checkpoint(word_count=12_501, goals=old_goals)
        self.checkpoint(1, word_count=12_500)

        context, _ = self.get_context("?fragment=1")
        latest = context["readability_checkpoints"][0]
        self.assertEqual(latest["change_summary"]["label"], "Improved on 1 metric")
        self.assertEqual(latest["metrics"][0]["display"], "12,500")
        old.score.refresh_from_db()
        self.assertEqual(old.score.goals, old_goals)

    @override_config(HHS_NOFO_METRICS_ENABLED=True)
    def test_pagination_predecessor_across_page_boundary(self):
        for index in range(51):
            self.checkpoint(index)
        first, _ = self.get_context()
        self.assertEqual(len(first["readability_checkpoints"]), 50)
        self.assertNotEqual(
            first["readability_checkpoints"][-1]["change_summary"]["label"],
            "First snapshot",
        )
        second, _ = self.get_context("?page=2")
        self.assertEqual(
            second["readability_checkpoints"][0]["change_summary"]["label"],
            "First snapshot",
        )

    @override_config(HHS_NOFO_METRICS_ENABLED=True)
    def test_history_pagination_preserves_metrics_group(self):
        for index in range(51):
            self.checkpoint(index)
        self.user.user_permissions.add(
            Permission.objects.get(codename="view_builder_metrics")
        )
        context, _ = self.get_context("?group=cdc")
        html = render_to_string("nofos/nofo_readability_history.html", context)

        self.assertIn("?group=cdc&amp;page=2", html)

    @override_config(HHS_NOFO_METRICS_ENABLED=True)
    def test_metrics_viewer_can_read_same_group_archive_without_edit_access(self):
        viewer = BloomUser.objects.create_user(
            email="viewer@example.com", password="synthetic", group="cdc"
        )
        viewer.user_permissions.add(
            Permission.objects.get(codename="view_builder_metrics")
        )
        self.nofo.archived = self.nofo.updated
        self.nofo.save()
        context, _ = self.get_context(user=viewer)
        self.assertFalse(context["can_edit_nofo"])

    @override_config(HHS_NOFO_METRICS_ENABLED=True)
    def test_metrics_viewer_cannot_read_other_group_history_or_fragments(self):
        viewer = BloomUser.objects.create_user(
            email="viewer@example.com", password="synthetic", group="hrsa"
        )
        viewer.user_permissions.add(
            Permission.objects.get(codename="view_builder_metrics")
        )

        for query in ("", "?fragment=1", "?fragment=panel"):
            with self.subTest(query=query), self.assertRaises(PermissionDenied):
                self.get_context(query, user=viewer)

    @override_config(HHS_NOFO_METRICS_ENABLED=True)
    def test_other_group_denied(self):
        outsider = BloomUser.objects.create_user(
            email="outsider@example.com", password="synthetic", group="hrsa"
        )
        with self.assertRaises(PermissionDenied):
            self.get_context(user=outsider)

    @override_config(HHS_NOFO_METRICS_ENABLED=False)
    def test_disabled_history_not_found(self):
        with self.assertRaises(Http404):
            self.get_context()

    @override_config(HHS_NOFO_METRICS_ENABLED=True)
    def test_partial_deleted_user_and_unavailable_values_in_fragment(self):
        self.checkpoint(partial=True)
        context, _ = self.get_context("?fragment=1")
        # Avoid depending on root's URL integration while testing this include.
        with patch("django.urls.reverse", return_value="/history"):
            html = render_to_string(
                "nofos/includes/readability_saved_snapshots.html", context
            )
        self.assertIn("Deleted user", html)
        self.assertNotIn("Partial results", html)
        self.assertIn("Unavailable", html)
        self.assertNotIn("Flesch Reading Ease", html)
        self.assertIn("Current NOFO", html)

    @override_config(HHS_NOFO_METRICS_ENABLED=True)
    def test_empty_panel_has_no_history_link_and_saved_panel_omits_status_and_completeness(
        self,
    ):
        context, _ = self.get_context("?fragment=1")
        with patch("django.urls.reverse", return_value="/history"):
            empty = render_to_string(
                "nofos/includes/readability_saved_snapshots.html", context
            )
        self.assertIn("No saved snapshots yet", empty)
        self.assertNotIn("See all snapshots", empty)
        self.checkpoint(user=self.user)
        context, _ = self.get_context("?fragment=1")
        with patch("django.urls.reverse", return_value="/history"):
            saved = render_to_string(
                "nofos/includes/readability_saved_snapshots.html", context
            )
        self.assertIn("See all snapshots", saved)
        self.assertNotIn("Complete results", saved)
        self.assertNotIn("In review", saved)
        self.assertEqual(len(context["readability_checkpoints"][0]["metrics"]), 5)

    @override_config(HHS_NOFO_METRICS_ENABLED=True)
    def test_history_has_five_metrics_and_expandable_calculation_version(self):
        from bs4 import BeautifulSoup

        self.checkpoint(user=self.user)
        context, _ = self.get_context()
        with patch("django.urls.reverse", return_value="/history"):
            html = render_to_string("nofos/nofo_readability_history.html", context)
        soup = BeautifulSoup(html, "html.parser")
        headers = [th.get_text() for th in soup.select("table thead th")]
        self.assertEqual(len(headers), 9)
        self.assertNotIn("Completeness", headers)
        self.assertNotIn("Status at save", headers)
        self.assertNotIn("Flesch Reading Ease", headers)
        self.assertIn("Calculation version", headers)
        self.assertEqual(
            len(
                soup.select(
                    "table tbody tr:first-child > th, table tbody tr:first-child > td"
                )
            ),
            9,
        )
        self.assertIsNotNone(soup.select_one("table td details summary"))

    @override_config(HHS_NOFO_METRICS_ENABLED=True)
    def test_metrics_viewer_history_returns_to_metrics_and_links_to_builder(self):
        self.checkpoint(user=self.user)
        self.user.user_permissions.add(
            Permission.objects.get(codename="view_builder_metrics")
        )
        context, _ = self.get_context()

        html = render_to_string("nofos/nofo_readability_history.html", context)
        soup = BeautifulSoup(html, "html.parser")

        self.assertEqual(
            soup.select_one(".back-link").get_text(strip=True),
            "Back to saved readability metrics",
        )
        self.assertIn("View NOFO in Builder", soup.get_text())

    @override_config(HHS_NOFO_METRICS_ENABLED=True)
    def test_editor_history_returns_to_an_accessible_nofo(self):
        self.checkpoint(user=self.user)
        context, _ = self.get_context()

        html = render_to_string("nofos/nofo_readability_history.html", context)
        soup = BeautifulSoup(html, "html.parser")

        self.assertEqual(
            soup.select_one(".back-link").get_text(strip=True), "Back to NOFO"
        )
        self.assertEqual(
            soup.select_one(".back-link a")["href"],
            reverse("nofos:nofo_edit", args=[self.nofo.pk]),
        )
        self.client.force_login(self.user)
        destination = self.client.get(soup.select_one(".back-link a")["href"])
        self.assertEqual(destination.status_code, 200)

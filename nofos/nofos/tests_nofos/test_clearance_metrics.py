from datetime import timedelta
from unittest.mock import patch

from bs4 import BeautifulSoup
from constance.test import override_config
from django.contrib.auth.models import Permission
from django.http import HttpResponse
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone
from easyaudit.signals.model_signals import should_audit
from users.models import BloomUser

from nofos.clearance_metrics import record_preparation
from nofos.models import ClearancePreparation, WordDownloadAttempt
from nofos.tests_nofos import test_policy_language_export as export
from nofos.tests_nofos.test_word_download_metrics_page import attempt


@override_config(
    HHS_NOFO_CLEARANCE_PILOT_ENABLED=True,
    CLEARANCE_PREPARATION_RECORDING_ENABLED=True,
    WORD_DOWNLOAD_ATTEMPT_RECORDING_ENABLED=True,
)
@override_settings(
    DEPLOYMENT_ENVIRONMENT="prod",
    IS_PROD=True,
    GRABZIT_WORD_EXPORT_ALLOWED_HOSTS=("testserver",),
    GRABZIT_APPLICATION_KEY="test",
    GRABZIT_APPLICATION_SECRET="test",
)
class ClearanceRecordingTests(TestCase):
    def setUp(self):
        export.WordClearanceWorkflowTests.setUp(self)

    def prepare(self):
        upload = export.WordClearanceWorkflowTests.upload(self)
        result = self.client.post(self.url, {"nofo-import": upload})
        self.assertEqual(result.status_code, 200)
        return result.context["report_token"]

    def test_upload_failed_download_retry_and_expiry(self):
        self.client.get(self.url)
        token = self.prepare()
        self.assertFalse(WordDownloadAttempt.objects.exists())
        failure = HttpResponse(status=502)
        failure.word_download_outcome = "invalid_docx"
        with patch(
            "nofos.views.generate_html_docx_download_response",
            side_effect=[failure, HttpResponse()],
        ):
            for status in (502, 200):
                self.assertEqual(
                    self.client.post(self.url, {"report": token}).status_code, status
                )
        self.assertEqual(
            self.client.post(self.url, {"report": token + "x"}).status_code, 410
        )
        self.assertEqual(ClearancePreparation.objects.get().outcome, "ready")
        rows = WordDownloadAttempt.objects.order_by("pk")
        self.assertEqual(
            list(rows.values_list("outcome", flat=True)),
            ["invalid_docx", "success", "results_expired"],
        )
        self.assertEqual(rows.filter(source="prepare_clearance", nofo=None).count(), 3)
        url = reverse("nofos:builder_metrics_clearance_usage")
        internal = self.client.get(
            url, {"group": "bloom"}, HTTP_ACCEPT="application/json"
        ).json()
        self.assertEqual(
            (internal["attempts"], internal["downloads"], internal["returned"]),
            (1, 3, 1),
        )
        agency = self.client.get(url, HTTP_ACCEPT="application/json").json()
        self.assertEqual((agency["attempts"], agency["downloads"]), (0, 0))
        word = self.client.get(
            reverse("nofos:builder_metrics_word_downloads"),
            HTTP_ACCEPT="application/json",
        ).json()
        self.assertEqual(word["total_attempts"], 0)
        self.assertEqual(word["clearance_pilot"], {"attempts": 3, "returned": 1})

    @override_settings(DEPLOYMENT_ENVIRONMENT="infra-dev", IS_PROD=False)
    def test_preview_and_denied_requests_do_not_count_as_downloads(self):
        token = self.prepare()
        self.assertEqual(self.client.post(self.url, {"report": token}).status_code, 200)
        with override_config(HHS_NOFO_CLEARANCE_PILOT_ENABLED=False):
            self.assertEqual(self.client.post(self.url).status_code, 404)
            self.assertEqual(
                self.client.post(self.url, {"report": token}).status_code, 404
            )
        self.assertEqual(ClearancePreparation.objects.count(), 1)
        self.assertFalse(WordDownloadAttempt.objects.exists())

    def test_rejected_upload_unavailable_service_and_switch(self):
        self.client.post(self.url)
        with override_settings(GRABZIT_WORD_EXPORT_ALLOWED_HOSTS=()):
            self.client.post(self.url)
        with override_config(CLEARANCE_PREPARATION_RECORDING_ENABLED=False):
            self.client.post(self.url)
            self.client.post(self.url, {"report": "expired"})
        self.assertEqual(
            list(
                ClearancePreparation.objects.order_by("pk").values_list(
                    "outcome", flat=True
                )
            ),
            ["invalid", "unavailable"],
        )
        self.assertEqual(WordDownloadAttempt.objects.get().source, "prepare_clearance")

    def test_content_free_record_and_failure_isolation(self):
        for group in ["staging", ""]:
            record_preparation(group, 200)
        self.assertFalse(ClearancePreparation.objects.exists())
        self.assertEqual(
            {f.name for f in ClearancePreparation._meta.fields},
            {"id", "day", "metrics_group", "outcome"},
        )
        self.assertFalse(should_audit(ClearancePreparation()))
        with patch.object(
            ClearancePreparation.objects, "create", side_effect=RuntimeError("private")
        ):
            self.assertEqual(self.client.post(self.url).status_code, 400)


class ClearanceUsageTests(TestCase):
    def setUp(self):
        self.viewer = BloomUser.objects.create_user(
            email="usage@example.com",
            password=None,
            group="bloom",
            force_password_reset=False,
        )
        self.client.force_login(self.viewer)
        self.url = reverse("nofos:builder_metrics_clearance_usage")
        self.permission = Permission.objects.get(codename="view_builder_metrics")

    def test_access(self):
        self.assertEqual(self.client.get(self.url).status_code, 403)
        self.viewer.user_permissions.add(self.permission)
        self.viewer.group = "hrsa"
        self.viewer.save()
        for accept in ("text/html", "application/json"):
            self.assertEqual(
                self.client.get(
                    self.url, {"group": "cdc"}, HTTP_ACCEPT=accept
                ).status_code,
                403,
            )
        dashboard = self.client.get(reverse("nofos:builder_metrics"))
        self.assertNotContains(dashboard, "Prepare for clearance usage")
        self.assertNotIn("clearanceUsageUrl", dashboard.context["metrics_data"])

    def test_history_filter_and_download_parity(self):
        self.viewer.user_permissions.add(self.permission)
        today = timezone.localdate()
        for group, outcome, days in [
            ("cdc", "ready", 0),
            ("cdc", "invalid", 0),
            ("cdc", "ready", 90),
            ("hrsa", "unavailable", 0),
        ]:
            ClearancePreparation.objects.create(
                day=today - timedelta(days=days), metrics_group=group, outcome=outcome
            )
        attempt(source="nofo_clearance")
        attempt(source="prepare_clearance")
        attempt(source="prepare_clearance", outcome="conversion_failed")
        attempt(source="prepare_clearance", metrics_group="hrsa")
        attempt(
            source="prepare_clearance", metrics_group="bloom", metrics_included=False
        )
        page = self.client.get(self.url, {"group": "cdc"})
        self.assertEqual(page["Cache-Control"], "private, no-store")
        self.assertContains(page, reverse("nofos:builder_metrics") + "?group=cdc")
        data = self.client.get(
            self.url, {"group": "cdc"}, HTTP_ACCEPT="application/json"
        ).json()
        self.assertEqual(
            (data["attempts"], data["ready"], data["invalid"], data["unavailable"]),
            (3, 2, 1, 0),
        )
        self.assertEqual(
            (data["downloads"], data["returned"], data["failed_downloads"]), (2, 1, 1)
        )
        self.assertEqual(len(data["weeks"]), 12)
        self.assertEqual(data["weeks"][0]["attempts"], 2)
        self.assertEqual(data["weeks"][0]["returned"], 1)
        self.assertIsNone(data["weeks"][1]["attempts"])
        link = BeautifulSoup(page.content, "html.parser").find(
            "a", string="Review Word downloads"
        )
        word = self.client.get(link["href"], HTTP_ACCEPT="application/json").json()
        self.assertEqual(word["total_attempts"], data["downloads"])
        self.assertEqual(word["successes"], data["returned"])
        all_data = self.client.get(self.url, HTTP_ACCEPT="application/json").json()
        self.assertEqual((all_data["attempts"], all_data["downloads"]), (4, 3))
        dashboard = self.client.get(reverse("nofos:builder_metrics"), {"group": "cdc"})
        self.assertEqual(
            dashboard.context["metrics_data"]["clearanceUsageUrl"],
            self.url + "?group=cdc",
        )
        self.assertEqual(dashboard.context["metrics_data"]["wordDownloads"][-1], 2)

    @override_config(
        CLEARANCE_PREPARATION_RECORDING_ENABLED=False,
        WORD_DOWNLOAD_ATTEMPT_RECORDING_ENABLED=False,
    )
    def test_empty_disabled_and_invalid_filter(self):
        self.viewer.user_permissions.add(self.permission)
        page = self.client.get(self.url)
        for message in (
            "No preparations recorded",
            "No Word downloads recorded",
            "Preparation recording is off",
            "Word download recording is off",
        ):
            self.assertContains(page, message)
        self.assertEqual(self.client.get(self.url, {"group": "bad"}).status_code, 400)

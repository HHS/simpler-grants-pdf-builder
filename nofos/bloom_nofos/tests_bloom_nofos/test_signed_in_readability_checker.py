"""Signed-in access on the single checker URL and content-free reporting.

The signed-in checker moved from /nofos/readability-checker/ to
/readability-checker/ (#1367). Access depends only on the public and signed-in
switches, and the usage label records whether the person was signed in.
"""

from datetime import timedelta
from importlib.metadata import version
from io import StringIO
from unittest.mock import patch

from bloom_nofos.tests_bloom_nofos.test_pdf_readability import REPORT
from constance.test import override_config
from django.contrib.auth.models import Group, Permission
from django.contrib.contenttypes.models import ContentType
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.db import DatabaseError
from django.test import Client, TestCase, override_settings
from django.urls import reverse
from django.utils import timezone
from users.models import BloomUser

from nofos.models import PdfReadabilityAttempt
from nofos.pdf_readability import PdfReadabilityError
from nofos.tests_nofos.draft_pdf_fixtures import draft_pdf


@override_config(
    HHS_NOFO_AUTHENTICATED_PDF_METRICS_PILOT_ENABLED=True,
    HHS_NOFO_PDF_METRICS_PILOT_ENABLED=False,
)
@override_settings(
    AUTHENTICATED_PDF_READABILITY_ATTEMPT_RECORDING_ENABLED=True,
    AUTHENTICATED_PDF_READABILITY_ATTEMPT_RETENTION_DAYS=7,
)
class SignedInCheckerTests(TestCase):
    def setUp(self):
        self.url = reverse("pdf_readability")
        self.user = BloomUser.objects.create_user(
            email="synthetic@example.com",
            password=None,
            group="bloom",
            force_password_reset=False,
        )

    def login(self):
        self.client.force_login(self.user)

    def upload(self):
        return SimpleUploadedFile(
            "SECRET-FILENAME.pdf",
            b"%PDF-1.7 SECRET-TEXT",
            content_type="application/pdf",
        )

    def test_new_nofo_import_links_to_checker_only_when_available(self):
        self.login()
        import_url = reverse("nofos:nofo_import")
        link = f'href="{self.url}"'
        for public, authenticated in ((False, False), (False, True), (True, False)):
            with (
                self.subTest(public=public, authenticated=authenticated),
                override_config(
                    HHS_NOFO_PDF_METRICS_PILOT_ENABLED=public,
                    HHS_NOFO_AUTHENTICATED_PDF_METRICS_PILOT_ENABLED=authenticated,
                ),
            ):
                page = self.client.get(import_url)
                if public or authenticated:
                    self.assertContains(page, link)
                else:
                    self.assertNotContains(page, link)

    def test_word_scope_report_shows_recognized_cover_and_contents_counts(self):
        self.login()
        for cover, toc in ((0, 0), (3, 5)):
            with self.subTest(cover=cover, toc=toc):
                report = {
                    **REPORT,
                    "profile": "word",
                    "word_exclusions": {
                        "cover": cover,
                        "table_of_contents": toc,
                    },
                }
                with patch(
                    "bloom_nofos.views.analyze_uploaded_pdf", return_value=report
                ):
                    response = self.client.post(
                        self.url, {"pdf": SimpleUploadedFile("synthetic.docx", b"docx")}
                    )
                self.assertContains(response, f"Cover page: {cover} words")
                self.assertContains(response, f"Table of contents: {toc} words")

    def test_signed_out_sees_unavailable_page_with_login_before_analysis(self):
        with patch("bloom_nofos.views.analyze_uploaded_pdf") as analyze:
            response = self.client.get(self.url)
            self.assertEqual(response.status_code, 200)
            self.assertTemplateUsed(response, "pdf_readability_unavailable.html")
            self.assertContains(
                response, f'href="{reverse("users:login")}?next={self.url}"'
            )
            response = self.client.post(self.url, {"pdf": self.upload()})
            self.assertEqual(response.status_code, 403)
            analyze.assert_not_called()
        # Public recording is off, so the anonymous disabled POST is not kept.
        self.assertFalse(PdfReadabilityAttempt.objects.exists())

    def test_any_signed_in_user_has_access_without_extra_permission(self):
        self.assertEqual(list(self.user.get_all_permissions()), [])
        self.login()
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "pdf_readability.html")
        self.client.logout()
        self.assertTemplateUsed(
            self.client.get(self.url), "pdf_readability_unavailable.html"
        )

    @override_config(
        HHS_NOFO_PDF_METRICS_PILOT_ENABLED=True,
        HHS_NOFO_AUTHENTICATED_PDF_METRICS_PILOT_ENABLED=False,
    )
    def test_public_switch_opens_checker_to_everyone(self):
        for signed_in in (False, True):
            if signed_in:
                self.login()
            with self.subTest(signed_in=signed_in):
                self.assertTemplateUsed(
                    self.client.get(self.url), "pdf_readability.html"
                )

    def test_switch_change_applies_without_restart(self):
        self.login()
        self.assertTemplateUsed(self.client.get(self.url), "pdf_readability.html")
        with override_config(HHS_NOFO_AUTHENTICATED_PDF_METRICS_PILOT_ENABLED=False):
            self.assertTemplateUsed(
                self.client.get(self.url), "pdf_readability_unavailable.html"
            )
        self.assertTemplateUsed(self.client.get(self.url), "pdf_readability.html")

    def test_header_shows_signed_in_email_and_never_prints(self):
        self.login()
        response = self.client.get(self.url)
        self.assertContains(response, "synthetic@example.com")
        self.assertContains(response, f'href="{reverse("users:user_view")}"')
        self.assertContains(response, 'class="usa-nav no-print"')
        self.assertNotContains(response, f'href="{reverse("users:login")}')

    def test_site_menu_links_checker_for_signed_in_users_only(self):
        # The site menu links the checker for signed-in users (#1453). The
        # anonymous route stays out of navigation (PDF_READABILITY_PILOT.md).
        menu_link = f'<a href="{self.url}" class="usa-nav-link">'
        self.assertNotContains(self.client.get(reverse("index")), menu_link)
        self.login()
        self.assertContains(
            self.client.get(reverse("nofos:nofo_index")), menu_link, count=1
        )
        with override_config(HHS_NOFO_AUTHENTICATED_PDF_METRICS_PILOT_ENABLED=False):
            # Never link to the unavailable page.
            self.assertNotContains(
                self.client.get(reverse("nofos:nofo_index")), f'href="{self.url}"'
            )

    def test_checker_menu_item_is_current_and_privacy_headers(self):
        self.login()
        response = self.client.get(self.url)
        # Page title, heading and the current site menu item.
        self.assertContains(response, "Readability Checker", count=3)
        self.assertContains(
            response,
            f'<a href="{self.url}" class="usa-nav-link usa-current" '
            'aria-current="page"><span>Readability Checker</span></a>',
            html=True,
        )
        self.assertContains(response, "How we handle your document")
        self.assertContains(response, "do not include your identity")
        self.assertEqual(response["Cache-Control"], "no-store")
        self.assertIn("noindex", response["X-Robots-Tag"])

    @override_config(HHS_NOFO_AUTHENTICATED_PDF_METRICS_PILOT_ENABLED=False)
    def test_disabled_get_not_counted_post_counted_without_analysis(self):
        self.login()
        with patch("bloom_nofos.views.analyze_uploaded_pdf") as analyze:
            # Disabled is an access state, not a service failure (#1250).
            response = self.client.get(self.url)
            self.assertEqual(response.status_code, 200)
            self.assertTemplateUsed(response, "pdf_readability_unavailable.html")
            self.assertFalse(PdfReadabilityAttempt.objects.exists())
            self.assertEqual(self.client.post(self.url).status_code, 403)
            analyze.assert_not_called()
        row = PdfReadabilityAttempt.objects.get()
        self.assertEqual((row.source, row.outcome), ("authenticated", "disabled"))

    def test_success_reuses_report_and_links_back_to_checker(self):
        self.login()
        with patch("bloom_nofos.views.analyze_uploaded_pdf", return_value=REPORT):
            response = self.client.post(self.url, {"pdf": self.upload()})
        self.assertContains(response, "Readability report")
        # Page title, heading and the site menu item.
        self.assertContains(response, "Readability Checker", count=3)
        self.assertNotContains(response, "PDF readability pilot")
        self.assertContains(
            response, "try uploading the original Word document instead"
        )
        self.assertContains(response, "Save as PDF")
        self.assertContains(response, f'href="{self.url}"')
        self.assertNotContains(response, "Print / Save as PDF")
        self.assertContains(response, "Copy metrics")
        self.assertContains(response, 'id="readability-draft-scope"')
        self.assertContains(response, "Keep instructions that applicants need.")
        self.assertContains(response, "Compare drafts with the same content scope.")
        row = PdfReadabilityAttempt.objects.get()
        self.assertEqual((row.source, row.outcome), ("authenticated", "success"))
        self.assertNotIn("SECRET", str(row.__dict__))
        self.assertFalse(self.user.has_perm("nofos.view_builder_metrics"))
        self.assertEqual(
            self.client.get(
                reverse("nofos:builder_metrics_readability_pilot")
            ).status_code,
            403,
        )

    def test_draft_requirements_explain_scope_without_requiring_design(self):
        self.login()
        response = self.client.get(self.url)
        self.assertContains(response, "Read document requirements")
        response = self.client.get(reverse("pdf_readability_requirements"))
        self.assertContains(response, "it does not need to be designed for publication")
        self.assertContains(response, "Blank templates without identifying details")

    def test_real_draft_upload_returns_reference_metrics_with_public_disabled(self):
        self.login()
        response = self.client.post(
            self.url,
            {
                "pdf": SimpleUploadedFile(
                    "synthetic-draft.pdf", draft_pdf(), content_type="application/pdf"
                )
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.context["report"]["version"], version("hhs-nofo-metrics")
        )
        self.assertEqual(response.context["report"]["scope"]["sentence_word_count"], 17)
        self.assertEqual(
            response.context["report"]["scope"]["complete_sentence_count"], 3
        )
        self.assertContains(response, "Keep instructions that applicants need.")

    def test_real_word_upload_records_only_content_free_outcome(self):
        from nofos.models import Nofo
        from nofos.tests_nofos.test_word_readability import synthetic_docx

        self.login()
        before = Nofo.objects.count()
        response = self.client.post(
            self.url, {"pdf": SimpleUploadedFile("SECRET-WORD.docx", synthetic_docx())}
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Readability Checker")
        self.assertNotContains(response, "Word readability pilot")
        self.assertEqual(
            response.context["report"]["version"], version("hhs-nofo-metrics")
        )
        self.assertNotContains(response, 'id="readability-draft-scope"')
        self.assertNotContains(response, "before exporting it")
        self.assertContains(response, "Compare drafts with the same content scope.")
        self.assertContains(response, "Word documents do not have a fixed page count")
        self.assertNotContains(response, "Reliability not assessed")
        self.assertNotContains(response, "Reliability has not been assessed")
        self.assertNotContains(response, "What this report includes")
        self.assertContains(
            response,
            "does not check how completely the Word document was converted",
            count=1,
        )
        self.assertContains(response, "This does not mean a problem was detected")
        self.assertContains(response, "<strong>Why “Estimated”?</strong>", html=False)
        self.assertContains(response, "Missing or changed text can affect the results")
        self.assertContains(response, "Keep important text in the main document body")
        self.assertContains(
            response, "Remove other writer notes and unused draft options"
        )
        self.assertNotContains(response, "Review the measurement scope")
        self.assertNotContains(response, "usa-alert--info readability-reliability")
        self.assertNotContains(response, "Low reliability")
        self.assertNotContains(response, "Reliability of these estimates: Low")
        self.assertNotContains(response, "Unknown reliability")
        self.assertContains(response, "shared metric formulas")
        self.assertContains(response, "use the same format and analysis method")
        self.assertNotContains(response, "Print / Save as PDF")
        self.assertContains(response, "Copy metrics")
        self.assertNotContains(response, "Usable PDF tags")
        self.assertNotContains(response, "words recovered from the PDF")
        self.assertNotContains(response, "HRSA-26-106")
        self.assertEqual(Nofo.objects.count(), before)
        self.assertEqual(response.content.decode().count("Scores can differ"), 1)
        row = PdfReadabilityAttempt.objects.get()
        self.assertEqual((row.source, row.outcome), ("authenticated", "success"))
        self.assertNotIn("SECRET", str(row.__dict__))

    def test_word_result_explains_detected_content_controls_without_text(self):
        from nofos.tests_nofos.test_word_readability import content_control_docx

        self.login()
        response = self.client.post(
            self.url,
            {"pdf": SimpleUploadedFile("controls.docx", content_control_docx())},
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'id="readability-content-controls"')
        self.assertContains(response, "Word content controls detected")
        self.assertContains(
            response, "4 content controls, including 1 with an editing restriction"
        )
        self.assertContains(
            response, "cannot verify whether all text inside them was recovered"
        )
        self.assertContains(
            response,
            "controls on recognized covers and tables of contents even though their text is excluded",
        )
        self.assertContains(response, "not treated as a template instruction")
        self.assertNotContains(response, "Locked label and value")
        self.assertEqual(
            response.context["report"]["content_controls"], {"detected": 4, "locked": 1}
        )

    def test_word_conversion_warning_is_separate_from_general_scope(self):
        self.login()
        report = {
            **REPORT,
            "profile": "word",
            "reliability": None,
            "metrics": {
                key: {**value, "reliability": None}
                for key, value in REPORT["metrics"].items()
            },
            "warnings": [
                "The Word converter reported unsupported content or formatting. Some text may be missing."
            ],
        }
        with patch("bloom_nofos.views.analyze_uploaded_pdf", return_value=report):
            response = self.client.post(self.url, {"pdf": self.upload()})
        self.assertContains(response, "Calculation notes (1)")
        self.assertContains(response, "The Word converter reported unsupported content")
        self.assertNotContains(response, "What this report includes")
        self.assertNotContains(response, "Reliability not assessed")

    def test_supplied_word_rating_is_not_suppressed_or_invented(self):
        self.login()
        report = {
            **REPORT,
            "profile": "word",
            "reliability": "low",
            "metrics": {key: {**value} for key, value in REPORT["metrics"].items()},
        }
        report["metrics"]["words_per_sentence"]["reliability"] = None
        with patch("bloom_nofos.views.analyze_uploaded_pdf", return_value=report):
            response = self.client.post(self.url, {"pdf": self.upload()})
        self.assertContains(response, "usa-alert--warning readability-reliability")
        self.assertContains(response, "Reliability of these estimates: Low")
        self.assertContains(response, "Low reliability")
        self.assertContains(response, "Reliability not assessed", count=1)

    def test_both_formats_rejected_for_signed_out_uploads(self):
        with patch("bloom_nofos.views.analyze_uploaded_pdf") as analyze, patch(
            "django.http.request.HttpRequest._load_post_and_files"
        ) as parse:
            for suffix in ("pdf", "docx"):
                response = self.client.post(
                    self.url,
                    {"pdf": SimpleUploadedFile(f"input.{suffix}", b"private")},
                )
                self.assertEqual(response.status_code, 403)
            analyze.assert_not_called()
            parse.assert_not_called()

    def test_form_copy_matches_supported_formats(self):
        self.login()
        response = self.client.get(self.url)
        for text in (
            "Check a document’s readability",
            "Choose a PDF or Word document",
            "One PDF file up to 5 MiB or Word (.docx) file up to 15 MiB",
            'accept=".pdf,.docx,',
            "as a PDF or Word (.docx) document",
            "Analyzing your document",
            "Read document requirements",
        ):
            self.assertContains(response, text)
        response = self.client.get(reverse("pdf_readability_requirements"))
        self.assertContains(
            response, "Legacy .doc and macro-enabled files are not supported"
        )

    def test_csrf_failure_has_no_analysis_or_outcome(self):
        self.login()
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.user)
        with patch("bloom_nofos.views.analyze_uploaded_pdf") as analyze:
            response = client.post(self.url, {"pdf": self.upload()})
        self.assertEqual(response.status_code, 403)
        self.assertIn("noindex", response["X-Robots-Tag"])
        analyze.assert_not_called()
        self.assertFalse(PdfReadabilityAttempt.objects.exists())

    def test_valid_csrf_upload(self):
        self.login()
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.user)
        client.get(self.url)
        with patch("bloom_nofos.views.analyze_uploaded_pdf", return_value=REPORT):
            response = client.post(
                self.url,
                {
                    "pdf": self.upload(),
                    "csrfmiddlewaretoken": client.cookies["csrftoken"].value,
                },
            )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(PdfReadabilityAttempt.objects.count(), 1)

    @override_config(HHS_NOFO_AUTHENTICATED_PDF_METRICS_PILOT_ENABLED=False)
    def test_disabled_post_rejected_before_csrf_or_parsing(self):
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.user)
        with patch("bloom_nofos.views.analyze_uploaded_pdf") as analyze, patch(
            "django.http.request.HttpRequest._load_post_and_files"
        ) as parse:
            response = client.post(self.url, {"pdf": self.upload()})
        self.assertEqual(response.status_code, 403)
        self.assertTemplateUsed(response, "pdf_readability_unavailable.html")
        analyze.assert_not_called()
        parse.assert_not_called()
        row = PdfReadabilityAttempt.objects.get()
        self.assertEqual((row.source, row.outcome), ("authenticated", "disabled"))

    def test_handled_errors_and_capacity_record_once(self):
        self.login()
        for code in (
            "invalid_pdf",
            "format_unsupported",
            "encrypted",
            "no_text",
            "too_large",
            "busy",
            "timeout",
            "unavailable",
        ):
            with self.subTest(code=code), patch(
                "bloom_nofos.views.analyze_uploaded_pdf",
                side_effect=PdfReadabilityError(code),
            ):
                error = PdfReadabilityError(code)
                response = self.client.post(self.url, {"pdf": self.upload()})
                self.assertEqual(response.status_code, error.http_status)
                self.assertEqual(PdfReadabilityAttempt.objects.get().outcome, code)
                if code == "busy":
                    self.assertEqual(response["Retry-After"], "15")
                PdfReadabilityAttempt.objects.all().delete()

    def test_unexpected_analysis_failure_is_sanitized_and_counted_once(self):
        self.login()
        with patch(
            "bloom_nofos.views.analyze_uploaded_pdf",
            side_effect=RuntimeError("SECRET-TEXT"),
        ), self.assertLogs("django.request.pdf_readability", level="WARNING") as logs:
            response = self.client.post(self.url, {"pdf": self.upload()})
        self.assertEqual(response.status_code, 500)
        self.assertNotIn(b"SECRET", response.content)
        self.assertEqual(PdfReadabilityAttempt.objects.get().outcome, "internal_error")
        self.assertNotIn("SECRET", repr(logs.records[0].__dict__))
        self.assertIsNone(logs.records[0].exc_info)

    def test_recording_failure_does_not_lose_report(self):
        self.login()
        with patch(
            "bloom_nofos.views.analyze_uploaded_pdf", return_value=REPORT
        ), patch(
            "nofos.pdf_readability_metrics.PdfReadabilityAttempt.objects.create",
            side_effect=DatabaseError("SECRET-TEXT"),
        ):
            response = self.client.post(self.url, {"pdf": self.upload()})
        self.assertEqual(response.status_code, 200)
        self.assertFalse(PdfReadabilityAttempt.objects.exists())

    def test_unexpected_report_formatting_failure_is_counted_once(self):
        self.login()
        with patch(
            "bloom_nofos.views.analyze_uploaded_pdf", return_value=REPORT
        ), patch("bloom_nofos.views._metric_rows", side_effect=RuntimeError("SECRET")):
            response = self.client.post(self.url, {"pdf": self.upload()})
        self.assertEqual(response.status_code, 500)
        self.assertNotIn(b"SECRET", response.content)
        self.assertEqual(response["Cache-Control"], "no-store")
        self.assertEqual(PdfReadabilityAttempt.objects.count(), 1)
        self.assertEqual(PdfReadabilityAttempt.objects.get().outcome, "internal_error")

    @override_settings(AUTHENTICATED_PDF_READABILITY_ATTEMPT_RECORDING_ENABLED=False)
    def test_signed_in_recording_independent_of_public_setting(self):
        self.login()
        with patch("bloom_nofos.views.analyze_uploaded_pdf", return_value=REPORT):
            self.assertEqual(
                self.client.post(self.url, {"pdf": self.upload()}).status_code, 200
            )
        self.assertFalse(PdfReadabilityAttempt.objects.exists())

    @override_config(HHS_NOFO_PDF_METRICS_PILOT_ENABLED=True)
    def test_retention_notice_matches_signed_in_state_and_recording_state(self):
        for signed_in, prefix in (
            (False, "PDF_READABILITY_ATTEMPT"),
            (True, "AUTHENTICATED_PDF_READABILITY_ATTEMPT"),
        ):
            if signed_in:
                self.login()
            for enabled, days in ((True, None), (True, 30), (False, None)):
                with self.subTest(
                    signed_in=signed_in, enabled=enabled, days=days
                ), override_settings(
                    **{
                        f"{prefix}_RECORDING_ENABLED": enabled,
                        f"{prefix}_RETENTION_DAYS": days,
                    }
                ):
                    response = self.client.get(self.url)
                    if not enabled:
                        self.assertNotContains(response, "Usage and error records")
                    elif days is None:
                        self.assertContains(
                            response,
                            "Usage and error records are kept without automatic expiration.",
                        )
                    else:
                        self.assertContains(
                            response,
                            "Usage and error records are retained for 30 days.",
                        )

    @override_settings(AUTHENTICATED_PDF_READABILITY_ATTEMPT_RETENTION_DAYS=None)
    def test_auth_recording_without_expiration(self):
        self.login()
        with patch("bloom_nofos.views.analyze_uploaded_pdf", return_value=REPORT):
            self.assertEqual(
                self.client.post(self.url, {"pdf": self.upload()}).status_code, 200
            )
        self.assertEqual(PdfReadabilityAttempt.objects.get().source, "authenticated")

    @override_config(HHS_NOFO_PDF_METRICS_PILOT_ENABLED=True)
    @override_settings(PDF_READABILITY_ATTEMPT_RECORDING_ENABLED=True)
    def test_label_records_whether_uploader_was_signed_in(self):
        with patch("bloom_nofos.views.analyze_uploaded_pdf", return_value=REPORT):
            self.client.post(self.url, {"pdf": self.upload()})
            self.login()
            self.client.post(self.url, {"pdf": self.upload()})
        self.assertEqual(
            list(
                PdfReadabilityAttempt.objects.order_by("pk").values_list(
                    "source", flat=True
                )
            ),
            ["public", "authenticated"],
        )


class RetiredSignedInRouteTests(TestCase):
    """The old signed-in URLs redirect once, and never forward an upload."""

    def test_old_urls_redirect_permanently_to_single_checker(self):
        for old_url in ("/nofos/readability-checker/", "/nofos/readability/"):
            for method in ("get", "post"):
                with self.subTest(url=old_url, method=method):
                    response = getattr(self.client, method)(old_url)
                    self.assertEqual(response.status_code, 301)
                    self.assertEqual(response["Location"], reverse("pdf_readability"))

    def test_pending_upload_is_not_read_or_analyzed(self):
        user = BloomUser.objects.create_user(
            email="stale@example.com",
            password=None,
            group="bloom",
            force_password_reset=False,
        )
        client = Client(enforce_csrf_checks=True)
        client.force_login(user)
        with patch("bloom_nofos.views.analyze_uploaded_pdf") as analyze, patch(
            "django.http.request.HttpRequest._load_post_and_files"
        ) as parse:
            response = client.post(
                "/nofos/readability-checker/",
                {"pdf": SimpleUploadedFile("stale.pdf", b"%PDF-1.7 private")},
            )
        self.assertEqual(response.status_code, 301)
        analyze.assert_not_called()
        parse.assert_not_called()
        self.assertFalse(PdfReadabilityAttempt.objects.exists())

    def test_pilot_permission_and_group_are_gone(self):
        self.assertFalse(
            Permission.objects.filter(codename="use_pdf_readability_pilot").exists()
        )
        self.assertFalse(
            Group.objects.filter(name="PDF readability pilot participants").exists()
        )

    def test_retirement_migration_removes_memberships_and_reverses(self):
        import importlib
        from types import SimpleNamespace

        from django.apps import apps
        from django.db import connection

        module = importlib.import_module(
            "nofos.migrations.0164_retire_pdf_readability_pilot_permission"
        )
        editor = SimpleNamespace(connection=connection)
        module.restore_pilot_access(apps, editor)
        user = BloomUser.objects.create_user(
            email="former-participant@example.com",
            password=None,
            group="bloom",
            force_password_reset=False,
        )
        user.groups.add(Group.objects.get(name="PDF readability pilot participants"))
        module.retire_pilot_access(apps, editor)
        self.assertFalse(user.groups.exists())
        self.assertFalse(
            Permission.objects.filter(
                content_type=ContentType.objects.get(app_label="nofos", model="nofo"),
                codename="use_pdf_readability_pilot",
            ).exists()
        )


class SourceDashboardTests(TestCase):
    def setUp(self):
        self.user = BloomUser.objects.create_user(
            email="viewer@example.com",
            password=None,
            group="bloom",
            force_password_reset=False,
        )
        self.user.user_permissions.add(
            Permission.objects.get(codename="view_builder_metrics")
        )
        self.client.force_login(self.user)
        self.url = reverse("nofos:builder_metrics_readability_pilot")
        for source, outcome in (
            ("authenticated", "success"),
            ("authenticated", "busy"),
            ("public", "success"),
            ("unknown", "timeout"),
        ):
            PdfReadabilityAttempt.objects.create(
                source=source,
                outcome=outcome,
                http_status=200 if outcome == "success" else 503,
                duration_ms=10,
            )

    def test_source_filter_html_json_and_rates(self):
        for source, count, rate in (
            ("all", 4, 50),
            ("authenticated", 2, 50),
            ("public", 1, 100),
            ("unknown", 1, 0),
        ):
            with self.subTest(source=source):
                data = self.client.get(
                    self.url, {"source": source}, HTTP_ACCEPT="application/json"
                ).json()
                self.assertEqual(
                    (data["source"], data["total_attempts"], data["success_rate_pct"]),
                    (source, count, rate),
                )
                self.assertEqual(sum(row["attempts"] for row in data["sources"]), 4)
                self.assertTrue(
                    source == "all"
                    or all(row["source"] == source for row in data["recent_attempts"])
                )
                page = self.client.get(self.url, {"source": source})
                self.assertEqual(
                    page.context["metrics"],
                    data
                    | {
                        "daily": page.context["metrics"]["daily"],
                        "chart_daily": page.context["metrics"]["chart_daily"],
                        "chart_weekly": page.context["metrics"]["chart_weekly"],
                        "weekly": page.context["metrics"]["weekly"],
                        "recent_attempts": page.context["metrics"]["recent_attempts"],
                    },
                )

    def test_pagination_preserves_selected_source(self):
        PdfReadabilityAttempt.objects.bulk_create(
            [
                PdfReadabilityAttempt(
                    source="authenticated",
                    outcome="success",
                    http_status=200,
                    duration_ms=1,
                )
                for _ in range(51)
            ]
        )
        page = self.client.get(self.url, {"source": "authenticated"})
        self.assertContains(
            page, "?source=authenticated&amp;file_category=all&amp;page=2"
        )
        data = self.client.get(
            self.url,
            {"source": "authenticated", "page": 2},
            HTTP_ACCEPT="application/json",
        ).json()
        self.assertEqual(len(data["recent_attempts"]), 3)

    @override_settings(
        PDF_READABILITY_ATTEMPT_RETENTION_DAYS=30,
        AUTHENTICATED_PDF_READABILITY_ATTEMPT_RETENTION_DAYS=7,
    )
    def test_cleanup_is_source_specific(self):
        PdfReadabilityAttempt.objects.update(
            created_at=timezone.now() - timedelta(days=10)
        )
        call_command(
            "cleanup_pdf_readability_attempts", source="public", stdout=StringIO()
        )
        self.assertEqual(PdfReadabilityAttempt.objects.count(), 4)
        call_command(
            "cleanup_pdf_readability_attempts",
            source="authenticated",
            dry_run=True,
            stdout=StringIO(),
        )
        self.assertEqual(PdfReadabilityAttempt.objects.count(), 4)
        call_command(
            "cleanup_pdf_readability_attempts",
            source="authenticated",
            stdout=StringIO(),
        )
        self.assertEqual(
            set(PdfReadabilityAttempt.objects.values_list("source", flat=True)),
            {"public", "unknown"},
        )

    def test_legacy_backfill_and_new_unknown_default(self):
        import importlib
        from types import SimpleNamespace

        from django.apps import apps
        from django.db import connection

        module = importlib.import_module(
            "nofos.migrations.0150_authenticated_pdf_readability_pilot"
        )
        # At migration time the pre-source implementation recorded only public
        # route outcomes. New direct inserts after migration remain unknown.
        module.prepare_pilot(apps, SimpleNamespace(connection=connection))
        self.assertFalse(
            PdfReadabilityAttempt.objects.filter(source="unknown").exists()
        )
        row = PdfReadabilityAttempt.objects.create(
            outcome="success", http_status=200, duration_ms=1
        )
        self.assertEqual(row.source, "unknown")

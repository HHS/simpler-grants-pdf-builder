"""Public Readability Checker; processing itself is tested in nofos tests."""

import tempfile
from pathlib import Path
from unittest.mock import patch

from bloom_nofos.views import _metric_rows, _safe_upload_name
from constance.test import override_config
from django.contrib.staticfiles import finders
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import RequestFactory, TestCase, override_settings
from django.urls import reverse

from nofos.pdf_readability import PdfReadabilityError


def sample_pdf(name="example.pdf"):
    return SimpleUploadedFile(
        name, b"%PDF-1.4\nexample", content_type="application/pdf"
    )


REPORT = {
    "profile": "generic",
    "reliability": "low",
    "pages_analyzed": 2,
    "pages_total": 3,
    "coverage": "Some text was not measured.",
    "warnings": ["A table may have been read out of order."],
    "version": "hhs-nofo-metrics 0.5.3",
    "metrics": {
        "word_count": {"value": 1234, "status": "estimated", "reliability": "low"},
        "words_per_sentence": {
            "value": 18.16,
            "status": "estimated",
            "reliability": "low",
        },
        "sentences_per_paragraph": {
            "value": None,
            "status": "unavailable",
            "reliability": "low",
        },
        "flesch_reading_ease": {
            "value": 44.25,
            "status": "estimated",
            "reliability": "low",
        },
        "flesch_kincaid_grade_level": {
            "value": 10.5,
            "status": "estimated",
            "reliability": "low",
        },
        "passive_sentence_percentage": {
            "value": 19.74,
            "status": "estimated",
            "reliability": "low",
        },
    },
}


class PdfReadabilityPageTests(TestCase):
    @override_config(HHS_NOFO_PDF_METRICS_PILOT_ENABLED=True)
    @override_settings(FILE_UPLOAD_MAX_MEMORY_SIZE=1)
    def test_disk_upload_and_analysis_share_workspace(self):
        from nofos.pdf_readability import analyze_uploaded_pdf
        from nofos.tests_nofos.test_pdf_readability import synthetic_nofo_pdf

        for payload, status in ((synthetic_nofo_pdf(), 200), (b"not a PDF", 400)):
            with (
                self.subTest(status=status),
                tempfile.TemporaryDirectory() as directory,
            ):
                root = Path(directory)

                def check_workspace(upload, *, workspace):
                    self.assertEqual(workspace.parent, root)
                    self.assertEqual(
                        Path(upload.temporary_file_path()).parent, workspace
                    )
                    self.assertNotIn("synthetic.pdf", upload.temporary_file_path())
                    return analyze_uploaded_pdf(upload, workspace=workspace)

                with (
                    patch("nofos.readability_scratch.scratch_root", return_value=root),
                    patch(
                        "bloom_nofos.views.analyze_uploaded_pdf",
                        side_effect=check_workspace,
                    ) as analyze,
                ):
                    response = self.client.post(
                        self.url, {"pdf": SimpleUploadedFile("synthetic.pdf", payload)}
                    )
                analyze.assert_called_once()
                self.assertEqual(response.status_code, status)
                self.assertEqual(list(root.iterdir()), [])

    @override_config(
        HHS_NOFO_PDF_METRICS_PILOT_ENABLED=True,
        HHS_NOFO_WORD_COMPARISONS_ENABLED=True,
    )
    def test_public_route_analyzes_word_without_saving_a_comparison(self):
        from nofos.tests_nofos.test_word_readability import synthetic_docx

        with patch("nofos.word_comparisons.stage_run") as stage_run:
            response = self.client.post(
                self.url,
                {"pdf": SimpleUploadedFile("synthetic.docx", synthetic_docx())},
            )
        self.assertContains(response, "Readability measures")
        self.assertTrue(response.context["source_word"])
        self.assertNotContains(response, "Save comparison")
        stage_run.assert_not_called()
        self.assertIn("no-store", response["Cache-Control"])

    @override_config(HHS_NOFO_PDF_METRICS_PILOT_ENABLED=True)
    @patch("nofos.pdf_readability.WORD_UPLOAD_BYTES", 6)
    @patch("nofos.pdf_readability.MAX_UPLOAD_BYTES", 4)
    def test_public_word_upload_uses_word_size_limit(self):
        with patch(
            "bloom_nofos.views.analyze_uploaded_pdf", return_value=REPORT
        ) as analyze:
            response = self.client.post(
                self.url, {"pdf": SimpleUploadedFile("test.docx", b"x" * 6)}
            )
            self.assertEqual(response.status_code, 200)
            response = self.client.post(
                self.url, {"pdf": SimpleUploadedFile("test.docx", b"x" * 7)}
            )
            self.assertEqual(response.status_code, 413)
        analyze.assert_called_once()

    def setUp(self):
        self.url = reverse("pdf_readability")

    def test_checker_url_and_public_legacy_redirect_preserve_uploads(self):
        from users.models import BloomUser

        self.client.force_login(
            BloomUser.objects.create_user(
                email="redirect@example.com",
                password=None,
                group="bloom",
                force_password_reset=False,
            )
        )
        self.assertEqual(self.url, "/readability-checker/")
        # The retired signed-in URLs are covered in test_signed_in_readability_checker.
        for old_url, new_url in (("/readability/", self.url),):
            for method in ("get", "post"):
                with self.subTest(url=old_url, method=method):
                    response = getattr(self.client, method)(old_url)
                    self.assertEqual(response.status_code, 308)
                    self.assertEqual(response["Location"], new_url)
                    self.assertEqual(response["Cache-Control"], "no-store")
                    self.assertIn("noindex", response["X-Robots-Tag"])

    def test_print_styles_hide_banner_and_footer(self):
        css_path = finders.find("pdf_readability.css")
        self.assertIsNotNone(css_path)
        css = Path(css_path).read_text()
        self.assertIn(".usa-banner, .usa-footer { display: none !important; }", css)

    def test_disabled_unsupported_methods_remain_405(self):
        for method in ("head", "put", "delete", "options"):
            with self.subTest(method=method):
                response = getattr(self.client, method)(self.url)
                self.assertEqual(response.status_code, 405)
                self.assertIn("no-store", response["Cache-Control"])
                self.assertIn("noindex", response["X-Robots-Tag"])

    def test_disabled_post_rejects_before_reading_request_body(self):
        from bloom_nofos.views import pdf_readability
        from django.contrib.auth.models import AnonymousUser

        request = RequestFactory().post(
            self.url,
            data=b"malformed synthetic multipart",
            content_type="multipart/form-data; boundary=missing",
        )
        request.user = AnonymousUser()
        with (
            patch.object(request, "read", side_effect=AssertionError("body read")),
            patch(
                "bloom_nofos.views.request_workspace",
                side_effect=AssertionError("scratch opened"),
            ),
            patch(
                "bloom_nofos.views._pdf_readability_form",
                side_effect=AssertionError("form called"),
            ),
        ):
            response = pdf_readability(request)
        self.assertEqual(response.status_code, 403)
        self.assertFalse(hasattr(request, "_files"))

    def test_flag_is_off_by_default_for_get_and_post(self):
        self.assertEqual(self.client.get(self.url).status_code, 200)
        response = self.client.post(self.url, {"pdf": sample_pdf()})
        self.assertEqual(response.status_code, 403)
        self.assertContains(response, "Service status", status_code=403)
        self.assertContains(response, "NOFO Builder", status_code=403)
        self.assertContains(response, "Back to top", status_code=403)
        self.assertContains(response, "Latest updates", status_code=403)
        self.assertContains(
            response,
            "contact your agency's grants policy office first",
            status_code=403,
        )
        self.assertContains(response, "NOFO Builder Feedback Form", status_code=403)
        self.assertContains(
            response,
            'href="https://forms.office.com/r/KH4icQuZ0S"',
            status_code=403,
        )
        self.assertContains(response, 'target="_blank"', status_code=403)
        self.assertContains(
            response,
            'rel="nofollow noopener noreferrer"',
            status_code=403,
        )
        self.assertNotContains(
            response, "the team that provided this link", status_code=403
        )
        self.assertNotContains(response, 'type="file"', status_code=403)
        self.assertNotIn("Retry-After", response)
        self.assertIn("no-store", response["Cache-Control"])

    @override_config(HHS_NOFO_PDF_METRICS_PILOT_ENABLED=True)
    def test_signed_out_form_has_csrf_file_label_and_login_link(self):
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Readability Checker", count=2)
        self.assertContains(response, "Check a document’s readability")
        self.assertContains(response, "pdf_readability.css")
        self.assertContains(response, "styles.css")
        self.assertNotContains(response, "theme-base.css")
        self.assertNotContains(response, "fonts.googleapis.com")
        self.assertContains(response, '<a href="/">NOFO Builder</a>', html=True)
        self.assertContains(response, "Back to top")
        self.assertContains(response, "Latest updates")
        self.assertContains(response, 'for="pdf"')
        self.assertContains(response, "usa-file-input__input")
        self.assertContains(response, 'name="csrfmiddlewaretoken"')
        self.assertContains(
            response, "One PDF file up to 5 MiB or Word (.docx) file up to 15 MiB"
        )
        self.assertContains(response, 'accept=".pdf,.docx,')
        self.assertContains(response, "Upload an HHS notice of funding opportunity")
        self.assertNotContains(response, "Upload one draft NOFO PDF")
        self.assertContains(response, "Read document requirements")
        self.assertNotContains(response, "make a clearance decision")
        # Same site menu as the Builder header; Sign in returns to the checker.
        self.assertContains(
            response,
            '<a href="/users/login/?next=/readability-checker/" class="usa-nav-link">'
            "<span>Sign in</span></a>",
            html=True,
        )
        self.assertNotContains(response, "All NOFOs")
        self.assertIn("no-store", response["Cache-Control"])

    @override_config(HHS_NOFO_PDF_METRICS_PILOT_ENABLED=True)
    def test_upload_form_shows_notice_and_details_before_submission(self):
        response = self.client.get(self.url)
        content = response.content.decode()
        self.assertContains(response, 'id="readability-privacy-notice"')
        self.assertContains(response, "How we handle your document")
        self.assertContains(response, "optical character recognition (OCR)")
        self.assertContains(
            response, 'href="/readability-checker/document-requirements/"'
        )
        self.assertNotContains(
            response, "<summary><span>Document requirements</span></summary>"
        )
        self.assertContains(
            response,
            "<summary><span>How we handle your document</span></summary>",
            html=True,
        )
        # The upload condition and its handling details are read before the
        # file input, as a non-interrupting slim informational alert (#1329).
        self.assertContains(
            response,
            '<div class="usa-alert usa-alert--info usa-alert--slim margin-top-0" '
            'role="note" id="readability-privacy-notice">',
        )
        notice_start = content.index('id="readability-privacy-notice"')
        self.assertLess(
            notice_start, content.index("<summary><span>How we handle your document")
        )
        self.assertLess(
            content.index("<summary><span>How we handle your document"),
            content.index('id="pdf"'),
        )
        self.assertLess(
            content.index('id="pdf"'), content.index('id="analyze-pdf-button"')
        )
        self.assertContains(
            response,
            "Follow your agency’s rules for sharing pre-decisional NOFO content.",
        )
        self.assertContains(
            response,
            "Your document is processed temporarily on HHS-operated systems; "
            "no report history is kept.",
        )
        self.assertContains(
            response,
            "Your document isn’t sent to any outside service or added to NOFO Builder.",
        )
        self.assertContains(
            response,
            '<a class="usa-link usa-link--external" '
            'href="https://www.hhs.gov/privacy/privacy-policy/index.html" '
            'target="_blank" rel="noopener noreferrer">',
        )
        self.assertContains(
            response, 'href="https://forms.office.com/r/KH4icQuZ0S" target="_blank"'
        )
        self.assertEqual(content.count("(opens in a new tab)"), 2)
        # Essential notice and optional handling details precede submission.
        self.assertNotContains(response, "no report history is retained")
        self.assertLess(
            content.index('id="readability-privacy-notice"'),
            content.index('id="analyze-pdf-button"'),
        )

    @override_config(HHS_NOFO_PDF_METRICS_PILOT_ENABLED=True)
    def test_document_requirements_have_a_dedicated_page(self):
        response = self.client.get("/readability-checker/document-requirements/")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Document requirements")
        self.assertContains(
            response, 'class="back-link font-body-md margin-bottom-105"'
        )
        self.assertContains(response, "usa-button--arrow_back")
        self.assertNotContains(response, "readability-form")
        self.assertContains(
            response,
            "A review copy contains the content you want the Readability Checker to measure",
        )
        self.assertContains(response, "Use a text-based HHS NOFO PDF")
        self.assertContains(
            response,
            "Keep the agency name, opportunity number, Assistance Listing number, and Grants.gov reference in the first five pages when possible",
        )
        self.assertContains(response, "Back to Readability Checker", count=2)
        self.assertIn("no-store", response["Cache-Control"])

    def test_noindex_headers_cover_disabled_errors_and_unsupported_methods(self):
        directives = "noindex, nofollow, noarchive, nosnippet"
        for enabled in (False, True):
            with override_config(HHS_NOFO_PDF_METRICS_PILOT_ENABLED=enabled):
                client = self.client_class(enforce_csrf_checks=True)
                page = client.get(self.url)
                self.assertContains(
                    page, f'<meta name="robots" content="{directives}">', html=True
                )
                for response in (
                    page,
                    client.post(self.url),
                    client.put(self.url),
                ):
                    self.assertEqual(
                        response["X-Robots-Tag"],
                        directives,
                    )
                    self.assertIn("no-store", response["Cache-Control"])

    def test_metric_values_use_panel_precision(self):
        values = {row["label"]: row["value"] for row in _metric_rows(REPORT)}
        self.assertEqual(values["Word count"], "1,234")
        self.assertEqual(values["Words per sentence"], "18.16")
        self.assertEqual(values["Flesch-Kincaid Grade Level"], "10.5")
        self.assertEqual(values["Passive sentences"], "19.74%")
        self.assertEqual(values["Sentences per paragraph"], "Not available")

    def test_public_metric_policy_omits_reading_ease(self):
        rows = _metric_rows(REPORT)
        self.assertEqual(len(rows), 5)
        self.assertNotIn("Flesch Reading Ease", [row["label"] for row in rows])

    @override_config(HHS_NOFO_PDF_METRICS_PILOT_ENABLED=True)
    def test_post_rejects_missing_or_multiple_files(self):
        response = self.client.post(self.url)
        self.assertEqual(response.status_code, 400)
        self.assertContains(response, "usa-form-group--error", status_code=400)
        self.assertContains(response, 'id="pdf--error"', status_code=400)
        self.assertContains(response, 'aria-invalid="true"', status_code=400)
        self.assertNotContains(response, "readability-error-summary", status_code=400)
        with patch("bloom_nofos.views.analyze_uploaded_pdf") as analyze:
            response = self.client.post(
                self.url, {"pdf": [sample_pdf("one.pdf"), sample_pdf("two.pdf")]}
            )
        self.assertEqual(response.status_code, 400)
        analyze.assert_not_called()
        self.assertContains(response, "Choose one PDF", status_code=400)

    @override_config(HHS_NOFO_PDF_METRICS_PILOT_ENABLED=True)
    def test_reliability_alert_matches_estimate_confidence(self):
        for level, alert_type in (
            ("high", "info"),
            ("moderate", "info"),
            ("low", "warning"),
        ):
            with self.subTest(reliability=level):
                report = {**REPORT, "profile": "tagged", "reliability": level}
                with patch(
                    "bloom_nofos.views.analyze_uploaded_pdf", return_value=report
                ):
                    response = self.client.post(self.url, {"pdf": sample_pdf()})
                self.assertContains(
                    response,
                    f'class="usa-alert usa-alert--{alert_type} readability-reliability"',
                )
                self.assertContains(
                    response, f"Reliability of these estimates: {level.capitalize()}"
                )
                self.assertContains(response, "especially in columns and tables")
                self.assertContains(response, "may not reflect the entire PDF")

    @override_config(HHS_NOFO_PDF_METRICS_PILOT_ENABLED=True)
    def test_public_pdf_recovery_advice_matches_supported_uploads(self):
        with patch("bloom_nofos.views.analyze_uploaded_pdf", return_value=REPORT):
            response = self.client.post(self.url, {"pdf": sample_pdf()})
        self.assertContains(response, "The tool could not reliably determine the order")
        self.assertContains(response, "Save as PDF")
        self.assertContains(response, "Print to PDF")
        self.assertContains(response, "try uploading the original Word document")

    @override_config(HHS_NOFO_PDF_METRICS_PILOT_ENABLED=True)
    @patch("bloom_nofos.views.analyze_uploaded_pdf", return_value=REPORT)
    def test_report_is_immediate_printable_and_escaped(self, analyze):
        response = self.client.post(
            self.url, {"pdf": sample_pdf("<img src=x onerror=alert(1)>.pdf")}
        )
        self.assertEqual(response.status_code, 200)
        analyze.assert_called_once()
        self.assertContains(response, "Readability report")
        self.assertContains(response, "Readability Checker", count=2)
        self.assertNotContains(response, "PDF readability pilot")
        self.assertContains(response, "How to read these results")
        self.assertContains(
            response, "not a compliance, accessibility, or clearance determination"
        )
        content = response.content.decode()
        self.assertContains(response, "How these estimates were calculated")
        self.assertContains(response, "Text was reconstructed from page layout")
        self.assertLess(
            content.index('id="readability-reliability"'),
            content.index('id="readability-method-details"'),
        )
        self.assertNotContains(response, "theme-base.css")
        self.assertNotContains(response, "Print / Save as PDF")
        self.assertContains(response, "1,234")
        self.assertContains(response, "Not available")
        self.assertNotContains(response, "Unavailable · Low reliability")
        self.assertContains(response, "Unavailable")
        self.assertContains(response, "the scores may be less reliable")
        self.assertContains(response, "Copy metrics")
        self.assertContains(
            response,
            '<a class="usa-link text-bold" href="/readability-checker/">Analyze another document</a>',
            html=True,
        )
        self.assertNotContains(
            response,
            'class="usa-button usa-button--outline" href="/readability-checker/"',
        )
        self.assertContains(response, "NOFO Builder")
        self.assertContains(response, "Calculation notes (1)")
        self.assertNotContains(response, 'id="readability-calculation-notes" open')
        self.assertNotContains(response, "Flesch Reading Ease")
        self.assertContains(response, "2 of 3 pages processed")
        self.assertNotContains(response, "2 of 3 pages analyzed")
        self.assertContains(response, "Some text was not measured.")
        self.assertContains(response, "A table may have been read out of order.")
        self.assertContains(response, "hhs-nofo-metrics 0.5.3")
        self.assertContains(response, "&lt;img src=x onerror=alert(1)&gt;.pdf")
        self.assertNotContains(response, "<img src=x onerror=alert(1)>.pdf")
        self.assertContains(response, 'class="usa-nav no-print"')
        self.assertIn("no-store", response["Cache-Control"])

    @override_config(HHS_NOFO_PDF_METRICS_PILOT_ENABLED=True)
    @patch("bloom_nofos.views.analyze_uploaded_pdf")
    def test_busy_error_is_safe_and_retryable(self, analyze):
        analyze.side_effect = PdfReadabilityError("busy")
        response = self.client.post(self.url, {"pdf": sample_pdf()})
        self.assertEqual(response.status_code, 429)
        self.assertEqual(response["Retry-After"], "15")
        self.assertContains(response, "The analyzer is busy", status_code=429)
        self.assertContains(response, 'aria-invalid="true"', status_code=429)
        self.assertContains(
            response, 'aria-describedby="pdf--hint pdf--error"', status_code=429
        )
        self.assertIn("no-store", response["Cache-Control"])

    @override_config(HHS_NOFO_PDF_METRICS_PILOT_ENABLED=True)
    @patch("bloom_nofos.views.analyze_uploaded_pdf")
    def test_format_decisions_never_show_normal_results(self, analyze):
        for code, status, phrase in (
            ("format_unsupported", 400, "could not confirm this PDF is an HHS notice"),
            ("format_indeterminate", 400, "not find enough extractable information"),
            ("format_unavailable", 503, "recognition is temporarily unavailable"),
        ):
            with self.subTest(code=code):
                analyze.side_effect = PdfReadabilityError(code)
                response = self.client.post(self.url, {"pdf": sample_pdf()})
                self.assertContains(response, phrase, status_code=status)
                self.assertContains(response, 'id="pdf--error"', status_code=status)
                self.assertNotContains(
                    response, "Readability measures", status_code=status
                )
                self.assertIn("no-store", response["Cache-Control"])
                self.assertEqual(
                    response["X-Robots-Tag"],
                    "noindex, nofollow, noarchive, nosnippet",
                )

    @override_config(HHS_NOFO_PDF_METRICS_PILOT_ENABLED=True)
    def test_csrf_is_enforced_for_public_post(self):
        client = self.client_class(enforce_csrf_checks=True)
        response = client.post(self.url, {"pdf": sample_pdf()})
        self.assertEqual(response.status_code, 403)
        self.assertIn("no-store", response["Cache-Control"])

    @override_config(HHS_NOFO_PDF_METRICS_PILOT_ENABLED=True)
    def test_streaming_upload_limit_accepts_exactly_five_mib(self):
        limit = 5 * 1024 * 1024
        for extra, expected_status in ((0, 429), (1, 413)):
            with self.subTest(extra=extra):
                upload = SimpleUploadedFile(
                    "boundary.pdf",
                    b"x" * (limit + extra),
                    content_type="application/pdf",
                )
                with patch(
                    "bloom_nofos.views.analyze_uploaded_pdf",
                    side_effect=PdfReadabilityError("busy"),
                ) as analyze:
                    response = self.client.post(self.url, {"pdf": upload})
                self.assertEqual(response.status_code, expected_status)
                if extra:
                    self.assertContains(response, "up to 5 MiB", status_code=413)
                    analyze.assert_not_called()
                else:
                    analyze.assert_called_once()

    def test_filename_is_bounded_and_metric_values_must_be_finite(self):
        self.assertEqual(_safe_upload_name("C:\\private\\sample.pdf"), "sample.pdf")
        self.assertEqual(len(_safe_upload_name("x" * 300 + ".pdf")), 180)
        report = {**REPORT, "metrics": {"word_count": {"value": float("nan")}}}
        self.assertEqual(_metric_rows(report)[0]["value"], "Not available")

    @override_config(HHS_NOFO_PDF_METRICS_PILOT_ENABLED=True)
    @patch("bloom_nofos.views.analyze_uploaded_pdf", return_value=REPORT)
    def test_long_hostile_filename_is_bounded_and_escaped_in_report(self, analyze):
        name = "<script>" + "x" * 200 + ".pdf"
        response = self.client.post(self.url, {"pdf": sample_pdf(name)})

        self.assertEqual(response.status_code, 200)
        analyze.assert_called_once()
        self.assertEqual(len(response.context["filename"]), 180)
        self.assertContains(response, "&lt;script&gt;" + "x" * 172)
        self.assertNotContains(response, "<script>")

    @override_config(HHS_NOFO_PDF_METRICS_PILOT_ENABLED=True)
    @patch("bloom_nofos.views.analyze_uploaded_pdf")
    def test_report_keeps_unavailable_measure_and_many_long_warnings(self, analyze):
        warnings = [
            f"Extraction note {index:02d}. " + "More detail. " * 40
            for index in range(20)
        ]
        warnings.append("A <fragment> was excluded.")
        analyze.return_value = {**REPORT, "warnings": warnings}

        response = self.client.post(self.url, {"pdf": sample_pdf()})

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Not available")
        self.assertNotContains(response, "Unavailable · Low reliability")
        for warning in warnings[:-1]:
            self.assertContains(response, warning)
        self.assertContains(response, "A &lt;fragment&gt; was excluded.")
        self.assertNotContains(response, "<fragment>")

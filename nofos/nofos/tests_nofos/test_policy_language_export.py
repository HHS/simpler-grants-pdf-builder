import re
from io import BytesIO
from pathlib import Path
from unittest.mock import patch
from zipfile import ZipFile

from bs4 import BeautifulSoup
from constance.test import override_config
from django.contrib.staticfiles import finders
from django.core.files.uploadedfile import SimpleUploadedFile
from django.http import HttpResponse
from django.test import Client, TestCase, override_settings
from django.urls import reverse
from users.models import BloomUser

from nofos.import_preparation import prepare_new_word_nofo
from nofos.models import (
    Nofo,
    PolicyLanguageSlot,
    PolicyLanguageVariant,
    Section,
    Subsection,
)
from nofos.nofo import WORD_DOCUMENT_CONTENT_TYPE, _build_document
from nofos.readability import (
    ReadabilityMetricsAnalysisError,
    ReadabilityMetricsUnavailable,
)
from nofos.views import duplicate_nofo


@override_settings(
    DEPLOYMENT_ENVIRONMENT="infra-dev",
    GRABZIT_WORD_EXPORT_ALLOWED_HOSTS=("testserver",),
    GRABZIT_APPLICATION_KEY="test",
    GRABZIT_APPLICATION_SECRET="test",
)
class WordClearanceWorkflowTests(TestCase):
    """Exercise the existing upload and clearance rendering together (#1544)."""

    def setUp(self):
        self.url = reverse("nofos:prepare_clearance")
        self.user = BloomUser.objects.create_user(
            email="review@example.com",
            password=None,
            group="bloom",
            force_password_reset=False,
        )
        self.user.is_superuser = True
        self.user.save()
        self.client.force_login(self.user)
        self.intact = (
            "The fictional review team checks eligibility before it scores the work plan. "
            "It considers whether the project can start on time and reach the intended audience."
        )
        self.prior = (
            "In this practice example, a funding decision follows the internal review. "
            "A recommendation is not permission to start work."
        )
        for name, text, current in [
            ("Application review", self.intact, True),
            ("Selection", self.prior, False),
            ("Selection", "Current selection language.", True),
            ("Eligibility", "Current eligibility language.", True),
            ("Missing requirement", "Required language.", True),
        ]:
            slot = PolicyLanguageSlot.objects.create(
                slot_key=name.lower().replace(" ", "-"),
                name=name,
                slot_type="fixed",
                template_version="v2" if current else "v1",
                is_current=current,
                required=True,
            )
            PolicyLanguageVariant.objects.create(slot=slot, canonical_text=text)

        self.source = (
            Path(__file__).resolve().parents[1] / "fixtures/design_pilot/full_fy27.docx"
        )

    def upload(self):
        return SimpleUploadedFile(
            self.source.name,
            self.source.read_bytes(),
            content_type=WORD_DOCUMENT_CONTENT_TYPE,
        )

    def upload_with_replacement(self, target, replacement, *, legacy=False):
        stream = BytesIO()
        with ZipFile(self.source) as original, ZipFile(stream, "w") as changed:
            for item in original.infolist():
                data = original.read(item)
                if item.filename == "word/document.xml":
                    self.assertEqual(data.count(target), 1)
                    data = data.replace(target, replacement)
                    if legacy:
                        data = data.replace(
                            b"Before You Get Started", b"Before You Begin"
                        )
                changed.writestr(item, data)
        return SimpleUploadedFile(
            self.source.name, stream.getvalue(), content_type=WORD_DOCUMENT_CONTENT_TYPE
        )

    @override_config(HHS_NOFO_CLEARANCE_PILOT_ENABLED=True)
    @patch("bloom_nofos.utils.GrabzItClient.GrabzItClient")
    def test_omitting_parent_keeps_added_child_heading_and_program_text(
        self, converter
    ):
        end = self.intact.encode() + b"</w:t></w:r></w:p>"
        upload = self.upload_with_replacement(
            end,
            end + b'<w:p><w:pPr><w:pStyle w:val="Heading3"/></w:pPr>'
            b"<w:r><w:t>Workshop scoring</w:t></w:r></w:p>"
            b"<w:p><w:r><w:t>We award five points for local workshops.</w:t></w:r></w:p>",
        )
        result = self.client.post(self.url, {"nofo-import": upload})
        self.assertEqual(result.context["clearance_summary"]["stripped_count"], 1)
        copy = self.client.post(self.url, {"report": result.context["report_token"]})
        document = BeautifulSoup(copy.content, "html.parser").select_one(
            "#download_target"
        )
        self.assertNotIn(self.intact, document.get_text())
        notice = document.select_one(".policy-language-stripped-box")
        self.assertEqual(notice.find_previous("h3").text, "Application review")
        child = notice.find_next("h4")
        self.assertEqual(child.text, "Workshop scoring")
        self.assertEqual(
            child.find_next("p").text, "We award five points for local workshops."
        )
        self.assertFalse(Nofo.objects.exists())
        converter.assert_not_called()

    @override_config(
        HHS_NOFO_CLEARANCE_PILOT_ENABLED=True, HHS_NOFO_POLICY_EXPORT_ENABLED=False
    )
    @patch("bloom_nofos.utils.GrabzItClient.GrabzItClient")
    def test_word_to_clearance_html_without_conversion(self, converter):
        form = self.client.get(self.url)
        self.assertContains(form, "Prepare for clearance")
        self.assertContains(form, "Current and earlier templates are accepted")
        self.assertContains(form, "Word downloads are disabled")
        self.assertContains(form, "How we handle your document")
        self.assertNotContains(form, "outside service")
        self.assertNotContains(form, "first page of the Word document")
        response = self.client.post(self.url, {"nofo-import": self.upload()})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "View HTML")
        self.assertNotContains(response, "Download for Clearance")
        self.assertContains(response, "Missing requirement")
        self.assertNotContains(response, self.prior)
        self.assertContains(
            response, "We removed 1 section of pre-approved HHS language"
        )
        self.assertContains(response, "May have changed")
        self.assertContains(response, "Matches an earlier approved version")
        self.assertContains(response, "Expected HHS language was not found")
        results = BeautifulSoup(response.content, "html.parser")
        response = self.client.post(
            self.url, {"report": response.context["report_token"]}
        )
        document = BeautifulSoup(response.content, "html.parser").select_one(
            "#download_target"
        )
        summary = document.select_one(".clearance-summary").get_text(" ", strip=True)
        self.assertEqual(
            [c.text for c in results.select(".clearance-summary-table td")],
            [c.text for c in document.select(".clearance-summary-table td")],
        )
        self.assertIn("Readability metrics", summary)
        self.assertIn("Total Words", summary)
        self.assertEqual(len(document.select(".clearance-summary-table tr")), 5)
        self.assertIn("original Word document", document.get_text())
        self.assertIn("Missing requirement", summary)
        self.assertIn("May be altered", summary)
        self.assertIn("Matches a prior canonical version", summary)
        self.assertIn("Missing expected Department Governance language", summary)
        self.assertIn("stripped from this copy", summary)
        text = document.get_text(" ", strip=True)
        self.assertNotIn(self.intact, text)
        self.assertIn("omitted from this abbreviated review copy", text)
        self.assertIn(self.prior, text)
        self.assertIn("matches a prior version of Selection", text)
        self.assertIn("corresponds to Eligibility", text)
        self.assertIn("Public libraries and local public agencies can apply", text)
        self.assertIn("Describe how you will identify the workshop topics", text)
        self.assertFalse(Nofo.objects.exists())
        self.assertIn("no-store", response["Cache-Control"])
        converter.assert_not_called()

        self.client.post(reverse("nofos:nofo_import"), {"nofo-import": self.upload()})
        url = reverse("nofos:nofo_export", args=[Nofo.objects.get().pk])
        self.assertContains(self.client.get(url, {"policy_stripped": "1"}), self.intact)

    @override_config(HHS_NOFO_CLEARANCE_PILOT_ENABLED=True)
    @override_settings(DEPLOYMENT_ENVIRONMENT="prod", IS_PROD=True)
    @patch("bloom_nofos.utils.GrabzItClient.GrabzItClient")
    def test_word_download_posts_only_document_and_keeps_no_draft(self, converter):
        form = self.client.get(self.url)
        self.assertNotContains(form, "Download for Clearance")
        page = BeautifulSoup(form.content, "html.parser")
        self.assertIn(
            "readability metrics and a review copy", page.select_one(".usa-intro").text
        )
        self.assertIsNotNone(page.select_one("form.maxw-mobile-lg #nofo-import"))
        notice = page.select_one("form .usa-alert--info.usa-alert--slim[role=note]")
        self.assertIn("authorized to share", notice.text)
        disclosure = notice.find_next_sibling("details")
        self.assertEqual(disclosure.summary.text, "How we handle your document")
        self.assertIn("send your clearance copy to an outside service", disclosure.text)
        self.assertNotIn("GrabzIt", disclosure.text)
        self.assertIsNotNone(disclosure.find_next("input", id="nofo-import"))
        self.assertContains(form, "Readability Checker separately")
        self.assertContains(form, "first page of the Word document")
        self.assertContains(form, ".docx, up to 15 MB")
        converter.return_value.SaveTo.return_value = self.source.read_bytes()
        response = self.client.post(self.url, {"nofo-import": self.upload()})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Download for Clearance")
        self.assertContains(response, "Prepare another NOFO")
        converter.assert_not_called()
        report = response.context["report_token"]
        with patch(
            "nofos.views.generate_html_docx_download_response",
            return_value=HttpResponse(status=502),
        ):
            self.assertEqual(
                self.client.post(self.url, {"report": report}).status_code, 502
            )
        response = self.client.post(self.url, {"report": report})
        self.assertIn(".docx", response["Content-Disposition"])
        html = converter.return_value.HTMLToDOCX.call_args.args[0]
        self.assertIn("Readability metrics", html)
        self.assertIn("clearance-summary", html)
        self.assertNotIn(self.intact, html)
        self.assertNotIn(self.user.email, html)
        converter.return_value.SetCookie.assert_not_called()
        self.assertFalse(Nofo.objects.exists())
        with override_settings(GRABZIT_WORD_EXPORT_ALLOWED_HOSTS=()):
            response = self.client.post(self.url, {"nofo-import": self.upload()})
            self.assertEqual(response.status_code, 503)
        converter.assert_called_once()

    @override_config(HHS_NOFO_CLEARANCE_PILOT_ENABLED=True)
    @override_settings(DEPLOYMENT_ENVIRONMENT="prod")
    @patch("bloom_nofos.utils.GrabzItClient.GrabzItClient")
    def test_invalid_word_and_mixed_demo_policy_never_reach_conversion(self, converter):
        for field, replacement, message in [
            (b"Opportunity name:", b"Missing name:", "Opportunity name:"),
            (b"Opportunity number:", b"Missing number:", "Opportunity number:"),
            (b"Step 1: Review the Opportunity", b"???", "letters or numbers"),
        ]:
            with self.subTest(field=field):
                upload = self.upload_with_replacement(field, replacement)
                response = self.client.post(self.url, {"nofo-import": upload})
                self.assertContains(response, message, status_code=422)
                self.assertFalse(Nofo.objects.exists())
        PolicyLanguageSlot.objects.filter(name="Eligibility").update(
            slot_key="DEMO-001"
        )
        response = self.client.post(self.url, {"nofo-import": self.upload()})
        self.assertNotContains(response, "Demo", status_code=503)
        self.assertContains(response, "mailto:", status_code=503)
        converter.assert_not_called()

    @override_config(HHS_NOFO_CLEARANCE_PILOT_ENABLED=True)
    def test_actionable_import_warnings_reach_the_review_copy(self):
        prepared = prepare_new_word_nofo(self.upload())
        prepared.warning_count = 2
        prepared.review_warnings = ("Check retained boxes.",)
        prepared.list_review_warnings = ("Check numbering.",)
        with patch("nofos.views.prepare_new_word_nofo", return_value=prepared):
            response = self.client.post(self.url, {"nofo-import": self.upload()})
        page = BeautifulSoup(response.content, "html.parser")
        warning = page.select_one(".usa-alert--warning[role=alert]")
        self.assertEqual(warning.h2.text, "Items to review")
        self.assertEqual(len(warning.select("li")), 3)
        self.assertContains(response, "View HTML")
        self.assertContains(response, "Check retained boxes.")
        self.assertContains(response, "Check numbering.")
        self.assertContains(response, "2 formatting issues")
        copy = self.client.post(self.url, {"report": response.context["report_token"]})
        self.assertContains(copy, "2 formatting issues")
        self.assertContains(copy, "Check against the original Word document")
        self.assertNotContains(copy, "Items to review")

    @override_config(HHS_NOFO_CLEARANCE_PILOT_ENABLED=True)
    def test_no_import_alert_when_only_policy_findings_are_present(self):
        prepared = prepare_new_word_nofo(self.upload())
        prepared.warning_count = 0
        prepared.review_warnings = prepared.list_review_warnings = ()
        with patch("nofos.views.prepare_new_word_nofo", return_value=prepared):
            response = self.client.post(self.url, {"nofo-import": self.upload()})
        self.assertNotContains(response, "Items to review")
        self.assertContains(response, "Missing requirement")

    @override_config(HHS_NOFO_CLEARANCE_PILOT_ENABLED=True)
    def test_no_policy_reference_or_unknown_environment(self):
        with override_settings(DEPLOYMENT_ENVIRONMENT="staging"):
            self.assertContains(
                self.client.post(self.url, {"nofo-import": self.upload()}),
                "Word download is unavailable",
                status_code=503,
            )
        PolicyLanguageSlot.objects.update(is_current=False)
        self.assertContains(
            self.client.post(self.url, {"nofo-import": self.upload()}),
            "check standard language",
            status_code=503,
        )

    @override_config(
        HHS_NOFO_CLEARANCE_PILOT_ENABLED=True, HHS_NOFO_POLICY_EXPORT_ENABLED=True
    )
    def test_partial_matches_have_the_same_notice_in_both_clearance_copies(self):
        self.client.post(reverse("nofos:nofo_import"), {"nofo-import": self.upload()})
        url = reverse("nofos:nofo_export", args=[Nofo.objects.get().pk])
        notice = (
            "Review “Application review”. We kept the full subsection because it may "
            "include program text alongside standard HHS language."
        )
        slot = PolicyLanguageSlot.objects.get(name="Application review")
        first_sentence = self.intact.split(". ")[0] + "."
        for scope, reference in [
            ("span_within_subsection", first_sentence),
            ("whole_subsection", first_sentence + " {program text}"),
        ]:
            with self.subTest(scope=scope):
                slot.match_scope = scope
                slot.save()
                slot.variants.update(canonical_text=reference)
                result = self.client.post(self.url, {"nofo-import": self.upload()})
                self.assertContains(result, notice, count=1)
                upload = self.client.post(
                    self.url, {"report": result.context["report_token"]}
                )
                saved = self.client.get(url, {"policy_stripped": "1"})
                for copy in (saved, upload):
                    self.assertContains(copy, self.intact)
                    summary = BeautifulSoup(copy.content, "html.parser").select_one(
                        ".clearance-summary"
                    )
                    self.assertEqual(summary.get_text().count(notice), 1)
                    self.assertIn("0 sections matched", " ".join(summary.text.split()))
                self.assertNotContains(
                    saved, "Check against the original Word document"
                )
                self.assertNotContains(self.client.get(url), notice)
                for page in (result, saved):
                    summary = page.context["clearance_summary"]
                    self.assertNotIn(slot, summary["missing_slots"])
                    self.assertNotIn(slot.name, [s.name for s in summary["flagged"]])

    @override_config(HHS_NOFO_CLEARANCE_PILOT_ENABLED=True)
    def test_prepared_copy_requires_current_access_and_same_login(self):
        result = self.client.post(self.url, {"nofo-import": self.upload()})
        token = result.context["report_token"]
        with override_config(HHS_NOFO_CLEARANCE_PILOT_ENABLED=False):
            self.assertEqual(
                self.client.post(self.url, {"report": token}).status_code, 404
            )
        with patch("django.core.signing.time.time", return_value=4_000_000_000):
            self.assertContains(
                self.client.post(self.url, {"report": token}),
                "expired",
                status_code=410,
            )
        self.assertEqual(
            self.client.post(self.url, {"report": token + "x"}).status_code, 410
        )
        other = Client()
        other.force_login(self.user)
        self.assertEqual(other.post(self.url, {"report": token}).status_code, 410)
        self.assertFalse(Nofo.objects.exists())

    @override_config(HHS_NOFO_CLEARANCE_PILOT_ENABLED=True)
    def test_access_and_kill_switch(self):
        index = reverse("nofos:nofo_index")
        self.assertContains(self.client.get(index), self.url)
        with override_config(HHS_NOFO_CLEARANCE_PILOT_ENABLED=False):
            self.assertNotContains(self.client.get(index), self.url)
            self.assertEqual(self.client.get(self.url).status_code, 404)
            self.assertEqual(self.client.post(self.url).status_code, 404)
        self.user.is_superuser = False
        self.user.save()
        self.assertNotContains(self.client.get(index), self.url)
        self.assertEqual(self.client.get(self.url).status_code, 404)
        self.assertEqual(self.client.post(self.url).status_code, 404)
        self.client.logout()
        self.assertEqual(self.client.get(self.url).status_code, 302)

    @override_config(HHS_NOFO_CLEARANCE_PILOT_ENABLED=True)
    def test_basic_information_fields_already_in_copy_are_not_repeated(self):
        end = b"Basic information</w:t></w:r></w:p>"
        name = "Opportunity name: Synthetic FY27 Community Learning Pilot"
        repeated = (
            end
            + f"<w:p><w:r><w:t>{name}</w:t></w:r></w:p>".encode()
            + b"<w:p><w:r><w:t>Opportunity number: SYNTHETIC-FY27-FULL-01</w:t></w:r></w:p>"
            + b"<w:p><w:r><w:t>Tagline: _________</w:t></w:r></w:p>"
        )
        for legacy in (True, False):
            with self.subTest(legacy=legacy):
                upload = self.upload_with_replacement(end, repeated, legacy=legacy)
                result = self.client.post(self.url, {"nofo-import": upload})
                self.assertEqual(result.status_code, 200)
                self.assertEqual(
                    "This NOFO appears to use an earlier template"
                    in result.content.decode(),
                    legacy,
                )
                copy = self.client.post(
                    self.url, {"report": result.context["report_token"]}
                )
                doc = BeautifulSoup(copy.content, "html.parser").select_one(
                    "#download_target"
                )
                self.assertEqual(
                    "Template review recommended" in doc.get_text(), legacy
                )
                self.assertEqual(doc.get_text().count(name), 1)
                self.assertNotIn("_________", doc.get_text())
                self.assertFalse(Nofo.objects.exists())

    @override_config(
        HHS_NOFO_CLEARANCE_PILOT_ENABLED=True, HHS_NOFO_POLICY_EXPORT_ENABLED=True
    )
    def test_legacy_notice_without_policy_flags_for_upload_and_saved_export(self):
        PolicyLanguageSlot.objects.exclude(name="Missing requirement").delete()
        PolicyLanguageSlot.objects.update(required=False)
        upload = self.upload_with_replacement(
            b"Before You Get Started", b"Before You Begin"
        )
        result = self.client.post(self.url, {"nofo-import": upload})
        self.assertContains(result, "This NOFO appears to use an earlier template")
        self.assertContains(result, "View HTML")
        preview = self.client.post(self.url, {"report": result.context["report_token"]})
        upload.seek(0)
        self.client.post(reverse("nofos:nofo_import"), {"nofo-import": upload})
        url = reverse("nofos:nofo_export", args=[Nofo.objects.get().pk])
        page = self.client.get(url)
        self.assertContains(page, "Download for Clearance")
        self.assertContains(page, "This NOFO appears to use an earlier template")
        self.assertNotContains(page, "Template review recommended")
        for response in (preview, self.client.get(url, {"policy_stripped": "1"})):
            doc = BeautifulSoup(response.content, "html.parser").select_one(
                "#download_target"
            )
            self.assertNotIn("grants management office", doc.get_text())
            self.assertEqual(doc.find("h2").text, "Clearance Review Summary")
            summary = doc.select_one(".clearance-summary")
            self.assertIn("No sections were flagged for review.", summary.text)
            self.assertIn("Readability metrics", summary.text)
            self.assertEqual(
                [h.text for h in summary.find_all("h3")][-2:],
                [
                    "Template review recommended",
                    "Department Governance language handling",
                ],
            )
        with override_config(HHS_NOFO_POLICY_EXPORT_ENABLED=False):
            self.assertNotContains(
                self.client.get(url), "This NOFO appears to use an earlier template"
            )

    @override_config(HHS_NOFO_CLEARANCE_PILOT_ENABLED=True)
    def test_basic_information_program_text_is_not_silently_lost(self):
        end = b"Basic information</w:t></w:r></w:p>"
        upload = self.upload_with_replacement(
            end,
            end + b"<w:p><w:r><w:t>Include a signed budget.</w:t></w:r></w:p>",
        )
        result = self.client.post(self.url, {"nofo-import": upload})
        self.assertContains(result, "keep all the program text", status_code=422)
        self.assertFalse(Nofo.objects.exists())

    @override_config(HHS_NOFO_CLEARANCE_PILOT_ENABLED=True)
    def test_bad_input_still_blocks_clearance(self):
        self.assertContains(
            self.client.post(self.url), "Choose one Word", status_code=400
        )
        bad = SimpleUploadedFile(
            "broken.docx", b"bad", content_type=WORD_DOCUMENT_CONTENT_TYPE
        )
        self.assertContains(
            self.client.post(self.url, {"nofo-import": bad}),
            "IMPORT-DOCX-CONVERSION",
            status_code=422,
        )
        self.assertFalse(Nofo.objects.exists())

    @override_config(HHS_NOFO_CLEARANCE_PILOT_ENABLED=True)
    @patch("bloom_nofos.utils.GrabzItClient.GrabzItClient")
    def test_metrics_failure_keeps_html_and_policy_checks(self, converter):
        for failure in (
            ReadabilityMetricsUnavailable,
            ReadabilityMetricsAnalysisError({"message": "Analysis failed"}),
            None,
        ):
            with self.subTest(failure=failure), patch(
                "nofos.views.analyze_nofo_readability",
                side_effect=failure,
                return_value={"metrics": {"word_count": {"value": 42}}},
            ):
                result = self.client.post(self.url, {"nofo-import": self.upload()})
                self.assertContains(result, "Readability metrics unavailable")
                self.assertContains(result, "view your clearance document as HTML")
                self.assertContains(result, "View HTML")
                self.assertNotContains(result, "Total Words")
                copy = self.client.post(
                    self.url, {"report": result.context["report_token"]}
                )
                self.assertContains(
                    copy, "Policy language checks were still performed."
                )
                self.assertContains(copy, "Missing requirement")
                self.assertNotContains(copy, self.intact)
                self.assertNotContains(copy, "Total Words")
                self.assertFalse(Nofo.objects.exists())
        converter.assert_not_called()

    @override_config(HHS_NOFO_CLEARANCE_PILOT_ENABLED=True)
    @override_settings(DEPLOYMENT_ENVIRONMENT="prod", IS_PROD=True)
    @patch(
        "nofos.views.analyze_nofo_readability",
        side_effect=ReadabilityMetricsUnavailable,
    )
    @patch("bloom_nofos.utils.GrabzItClient.GrabzItClient")
    def test_metrics_failure_allows_word_download(self, converter, analyze):
        converter.return_value.SaveTo.return_value = self.source.read_bytes()
        result = self.client.post(self.url, {"nofo-import": self.upload()})
        self.assertContains(result, "You can still download your clearance document.")
        self.assertContains(
            result,
            "Try again later or use Microsoft Word to calculate readability metrics.",
        )
        self.assertContains(result, "Download for Clearance")
        response = self.client.post(
            self.url, {"report": result.context["report_token"]}
        )
        self.assertIn(".docx", response["Content-Disposition"])
        html = converter.return_value.HTMLToDOCX.call_args.args[0]
        self.assertIn("Readability metrics unavailable", html)
        self.assertIn("Policy language checks were still performed.", html)
        self.assertNotIn("Total Words", html)
        self.assertNotIn("Try again later", html)
        self.assertFalse(Nofo.objects.exists())


class PolicyLanguageImportTaggingTests(TestCase):
    """Import-time detection must be gated by HHS_NOFO_POLICY_EXPORT_ENABLED
    itself, not just by the model having the field - a disabled flag should
    mean zero extra work on a normal import, not just a hidden export
    button."""

    @classmethod
    def setUpTestData(cls):
        cls.slot = PolicyLanguageSlot.objects.create(
            slot_key="TEST-IMPORT-TAG",
            name="Import Tag Test Slot",
            slot_type="fixed",
            required=False,
            flag_prominently=False,
            template_version="v1",
        )
        PolicyLanguageVariant.objects.create(
            slot=cls.slot,
            canonical_text="This exact canonical sentence must be present.",
        )

    @staticmethod
    def _section_input(subsection_name, body):
        return [
            {
                "name": "Section One",
                "order": 1,
                "has_section_page": False,
                "subsections": [
                    {
                        "name": subsection_name,
                        "order": 1,
                        "body": body,
                        "tag": "h4",
                    }
                ],
            }
        ]

    @override_config(HHS_NOFO_POLICY_EXPORT_ENABLED=False)
    def test_flag_off_does_not_tag_even_on_exact_match(self):
        nofo = Nofo.objects.create(
            title="Flag off import",
            short_name="flag-off-import",
            number="TEST-TAG-001",
            opdiv="TEST",
            group="bloom",
            status="draft",
        )
        _build_document(
            nofo,
            self._section_input(
                "Import Tag Test Slot", "This exact canonical sentence must be present."
            ),
            SectionModel=Section,
            SubsectionModel=Subsection,
        )
        subsection = Subsection.objects.get(section__nofo=nofo)
        self.assertEqual(subsection.policy_language_status, "none")
        self.assertIsNone(subsection.policy_language_slot)

    @override_config(HHS_NOFO_POLICY_EXPORT_ENABLED=True)
    def test_flag_on_tags_exact_match_as_intact(self):
        nofo = Nofo.objects.create(
            title="Flag on import",
            short_name="flag-on-import",
            number="TEST-TAG-002",
            opdiv="TEST",
            group="bloom",
            status="draft",
        )
        _build_document(
            nofo,
            self._section_input(
                "Import Tag Test Slot", "This exact canonical sentence must be present."
            ),
            SectionModel=Section,
            SubsectionModel=Subsection,
        )
        subsection = Subsection.objects.get(section__nofo=nofo)
        self.assertEqual(subsection.policy_language_status, "intact")
        self.assertEqual(subsection.policy_language_slot_id, self.slot.id)

    @override_config(HHS_NOFO_POLICY_EXPORT_ENABLED=True)
    def test_flag_on_ordinary_content_stays_none(self):
        nofo = Nofo.objects.create(
            title="Ordinary import",
            short_name="ordinary-import",
            number="TEST-TAG-003",
            opdiv="TEST",
            group="bloom",
            status="draft",
        )
        _build_document(
            nofo,
            self._section_input(
                "Program Summary", "This program funds community health workers."
            ),
            SectionModel=Section,
            SubsectionModel=Subsection,
        )
        subsection = Subsection.objects.get(section__nofo=nofo)
        self.assertEqual(subsection.policy_language_status, "none")


@override_settings(
    GRABZIT_APPLICATION_KEY="synthetic-key",
    GRABZIT_APPLICATION_SECRET="synthetic-secret",
    GRABZIT_WORD_EXPORT_ALLOWED_HOSTS=("testserver",),
)
class NofoExportPolicyLanguageRenderingTests(TestCase):
    """Full export-view rendering: flag on/off, stripped vs. flagged vs.
    ordinary content, the watermark, and the generated clearance summary."""

    @classmethod
    def setUpTestData(cls):
        cls.user = BloomUser.objects.create_user(
            email="policy-export-test@example.com",
            password="testpass123",
            group="bloom",
            force_password_reset=False,
        )

        cls.sam_slot = PolicyLanguageSlot.objects.create(
            slot_key="TEST-SAM-SLOT",
            name="SAM.gov registration requirement",
            slot_type="fixed",
            template_version="v1",
        )
        PolicyLanguageVariant.objects.create(
            slot=cls.sam_slot,
            canonical_text=(
                "Your organization must have an active account with SAM.gov "
                "to apply unless you are exempt under 2 CFR 25. SAM.gov "
                "registration can take several weeks."
            ),
        )

        cls.altered_slot = PolicyLanguageSlot.objects.create(
            slot_key="TEST-ALTERED-SLOT",
            name="Initial review",
            slot_type="fixed",
            template_version="v1",
        )
        PolicyLanguageVariant.objects.create(
            slot=cls.altered_slot, canonical_text="Standard initial-review text."
        )

        cls.prominent_slot = PolicyLanguageSlot.objects.create(
            slot_key="TEST-PROMINENT-SLOT",
            name="Funding preferences/priorities for alignment with agency priorities",
            slot_type="fixed",
            flag_prominently=True,
            template_version="v1",
        )
        PolicyLanguageVariant.objects.create(
            slot=cls.prominent_slot, canonical_text="Standard funding-preferences text."
        )

        # Required, but deliberately never matched by any subsection below -
        # exercises the clearance summary's missing-required-slot listing.
        cls.missing_required_slot = PolicyLanguageSlot.objects.create(
            slot_key="TEST-MISSING-REQUIRED-SLOT",
            name="Missing Required Slot",
            slot_type="fixed",
            required=True,
            template_version="v1",
        )
        PolicyLanguageVariant.objects.create(
            slot=cls.missing_required_slot, canonical_text="Text nobody imported."
        )

        cls.nofo = Nofo.objects.create(
            title="Policy export view test NOFO",
            short_name="policy-export-view-test",
            number="TEST-VIEW-001",
            opdiv="TEST",
            group="bloom",
            status="draft",
        )
        section = Section.objects.create(
            nofo=cls.nofo,
            name="Before You Get Started",
            html_id="before-you-get-started",
            order=1,
        )
        Subsection.objects.create(
            section=section,
            name=cls.sam_slot.name,
            tag="h4",
            body=cls.sam_slot.variants.first().canonical_text,
            order=1,
            policy_language_status="intact",
            policy_language_slot=cls.sam_slot,
        )
        Subsection.objects.create(
            section=section,
            name=cls.altered_slot.name,
            tag="h4",
            body="This text has clearly been rewritten by the program office.",
            order=2,
            policy_language_status="may_be_altered",
            policy_language_slot=cls.altered_slot,
        )
        Subsection.objects.create(
            section=section,
            name=cls.prominent_slot.name,
            tag="h4",
            body="A modified version of the funding preferences language.",
            order=3,
            policy_language_status="may_be_altered",
            policy_language_slot=cls.prominent_slot,
        )
        Subsection.objects.create(
            section=section,
            name="Program Summary",
            tag="h4",
            body="This program funds community health workers in rural areas.",
            order=4,
            policy_language_status="none",
        )

    def setUp(self):
        self.client = Client()
        self.client.force_login(self.user)
        self.export_url = reverse("nofos:nofo_export", kwargs={"pk": self.nofo.pk})

    # --- Flag off: completely unaffected, regardless of query param -------

    @override_config(HHS_NOFO_POLICY_EXPORT_ENABLED=False)
    def test_flag_off_export_is_unaffected(self):
        resp = self.client.get(self.export_url)
        self.assertEqual(resp.status_code, 200)
        body = resp.content.decode()
        self.assertNotIn("PRE-DECISIONAL", body)
        self.assertNotIn("Download for Clearance", body)
        self.assertIn(self.sam_slot.variants.first().canonical_text, body)

    @override_config(HHS_NOFO_POLICY_EXPORT_ENABLED=False)
    def test_flag_off_query_param_is_ignored(self):
        resp = self.client.get(self.export_url + "?policy_stripped=1")
        body = resp.content.decode()
        self.assertNotIn("PRE-DECISIONAL", body)
        self.assertIn(self.sam_slot.variants.first().canonical_text, body)

    @override_config(HHS_NOFO_POLICY_EXPORT_ENABLED=False)
    def test_flag_off_download_stripped_action_rejected(self):
        resp = self.client.post(self.export_url, {"export_action": "download_stripped"})
        self.assertEqual(resp.status_code, 400)

    # --- Flag on, plain export: still unaffected ---------------------------

    @override_config(HHS_NOFO_POLICY_EXPORT_ENABLED=True)
    def test_flag_on_plain_export_unaffected(self):
        resp = self.client.get(self.export_url)
        body = resp.content.decode()
        self.assertIn("Download for Clearance", body)
        self.assertNotIn("PRE-DECISIONAL", body)
        self.assertIn(self.sam_slot.variants.first().canonical_text, body)

    @override_config(HHS_NOFO_POLICY_EXPORT_ENABLED=True)
    def test_current_and_unknown_families_do_not_trigger_legacy_warnings(self):
        for family in ("get_started", ""):
            self.nofo.introductory_page_family = family
            self.nofo.save()
            response = self.client.get(self.export_url, {"policy_stripped": "1"})
            self.assertContains(response, "Download for Clearance")
            self.assertNotContains(
                response, "This NOFO appears to use an earlier template"
            )
            self.assertNotContains(response, "Template review recommended")

    # --- Flag on, stripped export: the actual feature -----------------------

    @override_config(HHS_NOFO_POLICY_EXPORT_ENABLED=True)
    def test_fragment_does_not_strip_program_text(self):
        sub = self.nofo.sections.get().subsections.get(order=1)
        sub.body = "Local introduction. Read the **guide**. Local instructions."
        sub.save()
        self.sam_slot.match_scope = "span_within_subsection"
        self.sam_slot.save()
        self.sam_slot.variants.update(canonical_text="Read the guide.")
        response = self.client.get(self.export_url + "?policy_stripped=1")
        self.assertContains(response, "Local instructions.")
        self.assertEqual(response.context["clearance_summary"]["stripped_count"], 0)

    @override_config(HHS_NOFO_POLICY_EXPORT_ENABLED=True)
    def test_titled_box_does_not_end_parent_context(self):
        section = self.nofo.sections.get()
        self.sam_slot.parent_heading = section.name
        self.sam_slot.save()
        section.subsections.exclude(order=1).delete()
        section.subsections.update(order=3)
        section.subsections.create(name="Parent", tag="h3", order=1)
        section.subsections.create(
            name="Reminder", tag="h3", order=2, callout_box=True, body="Note."
        )
        response = self.client.get(self.export_url + "?policy_stripped=1")
        self.assertContains(response, self.sam_slot.variants.get().canonical_text)

    def _check_single_provision(self, *, omitted):
        response = self.client.get(self.export_url + "?policy_stripped=1")
        soup = BeautifulSoup(response.content, "html.parser")
        summary = " ".join(soup.select_one(".clearance-summary").get_text(" ").split())
        self.assertEqual(
            len(soup.select(".policy-language-stripped-box")), int(omitted)
        )
        self.assertEqual(
            len(soup.select(".policy-language-flag-box")), int(not omitted)
        )
        self.assertIn("1 section matched" if omitted else "0 sections matched", summary)
        self.assertIn(
            "No sections were flagged" if omitted else "1 section flagged", summary
        )
        return soup, summary

    @override_config(HHS_NOFO_POLICY_EXPORT_ENABLED=True)
    def test_clearance_checks_parent_and_links_before_omission(self):
        section = self.nofo.sections.get()
        section.subsections.all().delete()
        slot = self.altered_slot
        slot.link_policy = "required"
        slot.required_link_label = "guide"
        slot.approved_destination = "https://example.org/guide"
        slot.variants.update(canonical_text="Read the guide.")
        item = section.subsections.create(name=slot.name, tag="h3", order=1)
        section.subsections.create(
            name="Local rules", tag="h4", order=2, body="Submit a local form."
        )
        fixed = "Read the [guide](https://example.org/guide)."
        for family, parent, body, omitted in (
            ("get_started", "", fixed, True),
            ("legacy", section.name, fixed, True),
            ("legacy", "", fixed, False),
            ("legacy", section.name, fixed.replace("/guide", "/other"), False),
            ("legacy", section.name, fixed + " File by Friday.", False),
            ("legacy", section.name, "", False),
        ):
            with self.subTest(family=family, parent=parent, body=body):
                self.nofo.introductory_page_family = family
                self.nofo.save()
                slot.parent_heading = parent
                slot.save()
                item.body = body
                item.save()
                soup, summary = self._check_single_provision(omitted=omitted)
                self.assertIn("Submit a local form.", soup.get_text())
                heading = soup.find("h3", string=slot.name)
                self.assertIsNotNone(heading)
                if omitted:
                    self.assertNotIn("Read the guide.", soup.get_text())
                else:
                    self.assertIn("May be altered", summary)
                    self.assertIn("Review:", heading.find_next("table").get_text())
                    if body:
                        self.assertIn("Read the guide.", soup.get_text())
                    else:
                        plain = self.client.get(self.export_url)
                        self.assertContains(plain, slot.name)
                        self.assertNotContains(plain, "Review: This section")

    @override_config(HHS_NOFO_POLICY_EXPORT_ENABLED=True)
    def test_historical_parent_keeps_review_flag_and_current_requirement_missing(self):
        self.nofo.introductory_page_family = "legacy"
        self.nofo.save()
        section = self.nofo.sections.get()
        section.subsections.all().delete()
        slot = self.altered_slot
        slot.parent_heading = "Current parent"
        slot.save()
        old = PolicyLanguageSlot.objects.create(
            slot_key=slot.slot_key,
            name=slot.name,
            slot_type="fixed",
            parent_heading=section.name,
            is_current=False,
            superseded_by=slot,
        )
        old.variants.create(canonical_text="Earlier wording.")
        item = section.subsections.create(name=slot.name, tag="h3", order=1)
        for body, flag in (
            ("Earlier wording.", "Matches a prior canonical version"),
            ("Unrelated text.", "May be altered"),
        ):
            with self.subTest(body=body):
                item.body = body
                item.save()
                soup, summary = self._check_single_provision(omitted=False)
                self.assertIn(flag, summary)
                self.assertIn(
                    slot.name, soup.select_one(".policy-language-flag-note").get_text()
                )
                self.assertIn(body, soup.get_text())

    @override_config(HHS_NOFO_POLICY_EXPORT_ENABLED=True)
    def test_repeated_heading_under_wrong_parent_remains_visible(self):
        self.altered_slot.parent_heading = "Parent A"
        self.altered_slot.save()
        section = self.nofo.sections.get()
        section.subsections.all().delete()
        for order, name, tag, body in [
            (1, "Parent A", "h3", ""),
            (2, "Local rules", "h4", "Unrelated program text."),
            (3, "Parent B", "h3", ""),
            (4, "Initial review", "h4", "Standard initial-review text."),
        ]:
            Subsection.objects.create(
                section=section, order=order, name=name, tag=tag, body=body
            )
        response = self.client.get(self.export_url + "?policy_stripped=1")
        self.assertContains(response, "Standard initial-review text.")
        self.assertNotContains(response, "Possible heading change")
        missing = BeautifulSoup(response.content, "html.parser").select_one(
            "li.policy-language-flag-note"
        )
        self.assertIn("Initial review", missing.get_text())

    @override_config(HHS_NOFO_POLICY_EXPORT_ENABLED=True)
    def test_ambiguous_heading_and_body_do_not_satisfy_either_requirement(self):
        other = PolicyLanguageSlot.objects.create(
            name="Another obligation",
            approved_headings=self.sam_slot.name,
            slot_key="DUPLICATE",
            slot_type="fixed",
        )
        text = self.sam_slot.variants.get().canonical_text
        PolicyLanguageVariant.objects.create(slot=other, canonical_text=text)
        response = self.client.get(self.export_url + "?policy_stripped=1")
        self.assertContains(response, text)
        self.assertContains(response, "No single provision could be verified")
        missing = BeautifulSoup(response.content, "html.parser").select_one(
            "li.policy-language-flag-note"
        )
        self.assertIn(self.sam_slot.name, missing.get_text())
        self.assertIn(other.name, missing.get_text())

    @override_config(HHS_NOFO_POLICY_EXPORT_ENABLED=True)
    def test_clearance_checks_imported_word_and_html_against_current_context(self):
        from django.core.files.uploadedfile import SimpleUploadedFile

        from nofos.import_preparation import prepare_new_word_nofo, prepare_upload
        from nofos.nofo import WORD_DOCUMENT_CONTENT_TYPE
        from nofos.tests_nofos.test_word_lists import docx, paragraph

        self.altered_slot.parent_heading = "Step 4"
        self.altered_slot.save()
        self.altered_slot.variants.update(canonical_text="Read the guide.")
        styles = "".join(
            f'<w:style w:type="paragraph" w:styleId="Heading{i}"><w:name w:val="heading {i}"/></w:style>'
            for i in (1, 2, 3)
        )
        word = docx(
            paragraph("Step 4", num=None, style="Heading1")
            + paragraph("Initial review", num=None, style="Heading2")
            + paragraph(
                "",
                num=None,
                runs=(
                    '<w:r><w:t xml:space="preserve">Read the </w:t></w:r>'
                    "<w:r><w:rPr><w:b/></w:rPr><w:t>guide</w:t></w:r><w:r><w:t>.</w:t></w:r>"
                ),
            )
            + paragraph("Local rules", num=None, style="Heading3")
            + paragraph("Submit a local form.", num=None),
            styles=styles,
        )
        html = b"<h1>Step 4</h1><h2>Initial review</h2><p>Read the <em>guide</em>.</p><h3>Local rules</h3><p>Submit a local form.</p>"
        for prepared in (
            prepare_new_word_nofo(
                SimpleUploadedFile(
                    "example.docx",
                    word.getvalue(),
                    content_type=WORD_DOCUMENT_CONTENT_TYPE,
                )
            ),
            prepare_upload(
                SimpleUploadedFile("example.html", html, content_type="text/html"),
                builder_import=True,
            ),
        ):
            with self.subTest(source=prepared.content.sections[0]["name"]):
                self.nofo.sections.all().delete()
                _build_document(
                    self.nofo,
                    prepared.content.sections,
                    SectionModel=Section,
                    SubsectionModel=Subsection,
                )
                item = Subsection.objects.get(
                    section__nofo=self.nofo, name="Initial review"
                )
                self.assertEqual(item.policy_language_status, "intact", item.body)
                url = self.export_url + "?policy_stripped=1"
                response = self.client.get(url)
                self.assertContains(
                    response, "omitted from this abbreviated review copy"
                )
                self.assertNotContains(response, "Read the")
                self.assertContains(response, "Submit a local form.")
                self.assertNotContains(response, "Possible heading change")
                item.name = "A different heading"
                item.save()
                response = self.client.get(url)
                self.assertContains(response, "Possible heading change")
                self.assertContains(response, "A different heading")
                self.assertContains(response, "Read the")
                missing = BeautifulSoup(response.content, "html.parser").select_one(
                    "li.policy-language-flag-note"
                )
                self.assertNotIn("Initial review", missing.get_text())
                item.name = "Initial review"
                item.body = "Read the [guide](https://example.org/unapproved)."
                item.save()
                response = self.client.get(url)
                self.assertContains(response, "https://example.org/unapproved")
                self.assertContains(response, "May be altered")

    @override_config(HHS_NOFO_POLICY_EXPORT_ENABLED=True)
    def test_flag_on_stripped_export_strips_intact_sections(self):
        resp = self.client.get(self.export_url + "?policy_stripped=1")
        body = resp.content.decode()
        self.assertNotIn(self.sam_slot.variants.first().canonical_text, body)
        self.assertIn("policy-language-stripped-box", body)

    @override_config(HHS_NOFO_POLICY_EXPORT_ENABLED=True)
    def test_flag_on_stripped_export_flags_altered_sections(self):
        # The "Review:" label renders inside its own <strong>, so a raw-HTML
        # substring check would break on the tag boundary - check the text
        # content instead (see test_flag_on_stripped_export_flag_box_is_table_cell
        # for the label/box-structure assertion).
        resp = self.client.get(self.export_url + "?policy_stripped=1")
        soup = BeautifulSoup(resp.content, "html.parser")
        text = soup.get_text(" ", strip=True)
        self.assertIn("This text has clearly been rewritten", text)
        self.assertIn("Review: This section corresponds to", text)

    @override_config(HHS_NOFO_POLICY_EXPORT_ENABLED=True)
    def test_flag_on_stripped_export_elevates_prominent_slot(self):
        resp = self.client.get(self.export_url + "?policy_stripped=1")
        soup = BeautifulSoup(resp.content, "html.parser")
        text = soup.get_text(" ", strip=True)
        self.assertIn("Priority review: This section corresponds to HHS-locked", text)

    @override_config(HHS_NOFO_POLICY_EXPORT_ENABLED=True)
    def test_flag_on_stripped_export_leaves_ordinary_content_untouched(self):
        resp = self.client.get(self.export_url + "?policy_stripped=1")
        body = resp.content.decode()
        self.assertIn("This program funds community health workers", body)

    @override_config(HHS_NOFO_POLICY_EXPORT_ENABLED=True)
    def test_flag_on_stripped_export_includes_watermark(self):
        resp = self.client.get(self.export_url + "?policy_stripped=1")
        body = resp.content.decode()
        self.assertIn("PRE-DECISIONAL", body)
        self.assertIn("NOT THE OFFICIAL SUBMISSION COPY", body)

    @override_config(HHS_NOFO_POLICY_EXPORT_ENABLED=True)
    def test_flag_on_stripped_export_watermark_is_table_cell(self):
        # A plain div/p with background-color/border doesn't survive
        # GrabzIt's HTML->DOCX conversion - only table-cell shading does
        # (see the CSS comment on .policy-export-watermark td).
        resp = self.client.get(self.export_url + "?policy_stripped=1")
        soup = BeautifulSoup(resp.content, "html.parser")
        watermark = soup.select_one("table.policy-export-watermark")
        self.assertIsNotNone(watermark)
        self.assertIn("PRE-DECISIONAL", watermark.select_one("td").get_text())

    @override_config(HHS_NOFO_POLICY_EXPORT_ENABLED=True)
    def test_flag_on_stripped_export_stripped_note_is_table_cell(self):
        resp = self.client.get(self.export_url + "?policy_stripped=1")
        soup = BeautifulSoup(resp.content, "html.parser")
        box = soup.select_one("table.policy-language-stripped-box")
        self.assertIsNotNone(box)
        self.assertIn(
            "omitted from this abbreviated review copy", box.select_one("td").get_text()
        )

    @override_config(HHS_NOFO_POLICY_EXPORT_ENABLED=True)
    def test_flag_on_stripped_export_flag_box_is_table_cell(self):
        resp = self.client.get(self.export_url + "?policy_stripped=1")
        soup = BeautifulSoup(resp.content, "html.parser")
        boxes = soup.select("table.policy-language-flag-box")
        self.assertTrue(boxes)
        self.assertIn("Review:", boxes[0].select_one("td").get_text())

    @override_config(HHS_NOFO_POLICY_EXPORT_ENABLED=True)
    def test_flag_on_stripped_export_only_the_label_is_bold(self):
        # "Review:"/"Priority review:" stays bold, but the sentence after it
        # shouldn't - only the label sits inside <strong>.
        resp = self.client.get(self.export_url + "?policy_stripped=1")
        soup = BeautifulSoup(resp.content, "html.parser")
        td = soup.select_one("table.policy-language-flag-box td")
        strong = td.find("strong")
        self.assertIsNotNone(strong)
        self.assertEqual(strong.get_text(strip=True), "Review:")
        self.assertIn("This section corresponds to", td.get_text())
        self.assertNotIn("This section corresponds to", strong.get_text())

    @override_config(HHS_NOFO_POLICY_EXPORT_ENABLED=True)
    def test_flag_on_stripped_export_prominent_flag_box_has_priority_class(self):
        resp = self.client.get(self.export_url + "?policy_stripped=1")
        soup = BeautifulSoup(resp.content, "html.parser")
        priority_box = soup.select_one("table.policy-language-flag-box--priority")
        self.assertIsNotNone(priority_box)
        self.assertIn("Priority review:", priority_box.select_one("td").get_text())

    @override_config(HHS_NOFO_POLICY_EXPORT_ENABLED=True)
    def test_flag_on_stripped_export_page_breaks_after_clearance_summary(self):
        # The watermark/clearance-summary "cover page" content should end on
        # its own page, separate from the actual NOFO content that follows -
        # not run directly into the first real section.
        resp = self.client.get(self.export_url + "?policy_stripped=1")
        soup = BeautifulSoup(resp.content, "html.parser")
        summary = soup.select_one(".clearance-summary")
        page_break = summary.find_next_sibling()
        self.assertEqual(page_break.name, "span")
        self.assertIn("page-break", page_break.get("class", []))

    @override_config(HHS_NOFO_POLICY_EXPORT_ENABLED=True)
    def test_flag_on_plain_export_has_no_cover_page_break(self):
        # The page break is part of the stripped-export cover content - a
        # plain export (no cover page at all) shouldn't have one injected.
        resp = self.client.get(self.export_url)
        body = resp.content.decode()
        self.assertNotIn("page-break", body)

    # --- The generated page-1 clearance summary -----------------------------

    @override_config(HHS_NOFO_POLICY_EXPORT_ENABLED=True)
    def test_clearance_summary_says_nofo_builder_not_builder(self):
        resp = self.client.get(self.export_url + "?policy_stripped=1")
        body = resp.content.decode()
        self.assertIn("Clearance Review Summary", body)
        self.assertIn("NOFO Builder", body)

    @override_config(HHS_NOFO_POLICY_EXPORT_ENABLED=True)
    def test_clearance_summary_heading_has_no_generated_suffix(self):
        resp = self.client.get(self.export_url + "?policy_stripped=1")
        soup = BeautifulSoup(resp.content, "html.parser")
        heading = soup.select_one(".clearance-summary h2")
        self.assertEqual(heading.get_text(strip=True), "Clearance Review Summary")

    @override_config(HHS_NOFO_POLICY_EXPORT_ENABLED=True)
    def test_clearance_summary_date_sentence_has_no_double_period(self):
        # The date renders via Django's "a" format (e.g. "5:21 p.m."), which
        # already ends in a period - a literal "." straight after it in the
        # template would double up ("p.m..").
        resp = self.client.get(self.export_url + "?policy_stripped=1")
        soup = BeautifulSoup(resp.content, "html.parser")
        intro = soup.select_one(".clearance-summary p.text-italic").get_text(
            " ", strip=True
        )
        self.assertNotIn("..", intro)
        self.assertIn("m. ET. This is a NOFO Builder-generated aid", intro)

    @override_config(HHS_NOFO_POLICY_EXPORT_ENABLED=True)
    def test_clearance_summary_timestamp_is_labeled_eastern_time(self):
        resp = self.client.get(self.export_url + "?policy_stripped=1")
        soup = BeautifulSoup(resp.content, "html.parser")
        intro = soup.select_one(".clearance-summary p.text-italic").get_text(
            " ", strip=True
        )
        self.assertIn("ET.", intro)

    @override_config(HHS_NOFO_POLICY_EXPORT_ENABLED=True)
    def test_clearance_summary_shows_nofo_title_opdiv_and_number(self):
        resp = self.client.get(self.export_url + "?policy_stripped=1")
        soup = BeautifulSoup(resp.content, "html.parser")
        summary_text = soup.select_one(".clearance-summary").get_text(" ", strip=True)
        self.assertIn(self.nofo.title, summary_text)
        self.assertIn(f"Opdiv: {self.nofo.opdiv}", summary_text)
        self.assertIn(f"Opportunity number: {self.nofo.number}", summary_text)
        # This fixture NOFO has no agency set - the line shouldn't render.
        self.assertNotIn("Agency:", summary_text)

    @override_config(HHS_NOFO_POLICY_EXPORT_ENABLED=True)
    def test_clearance_summary_reports_correct_stripped_and_flagged_counts(self):
        resp = self.client.get(self.export_url + "?policy_stripped=1")
        soup = BeautifulSoup(resp.content, "html.parser")
        summary_text = " ".join(
            soup.select_one(".clearance-summary").get_text(" ", strip=True).split()
        )
        self.assertIn(
            "1 section matched current HHS Department Governance language", summary_text
        )
        self.assertIn("2 sections flagged for review", summary_text)

    @override_config(HHS_NOFO_POLICY_EXPORT_ENABLED=True)
    def test_clearance_summary_lists_missing_required_slots(self):
        resp = self.client.get(self.export_url + "?policy_stripped=1")
        body = resp.content.decode()
        self.assertIn("Missing expected Department Governance language", body)

    @override_config(HHS_NOFO_POLICY_EXPORT_ENABLED=True)
    def test_clearance_summary_flagged_entries_are_plain_text_not_links(self):
        # GrabzIt's HTML->DOCX conversion doesn't turn a same-document
        # #anchor link into a working "jump to bookmark" link in Word - it
        # was landing readers somewhere unrelated instead. The flag is
        # still visible inline at the actual section (see
        # test_flag_on_stripped_export_flags_altered_sections), so the
        # summary just names it rather than offering a link that doesn't
        # work in the exported document.
        resp = self.client.get(self.export_url + "?policy_stripped=1")
        soup = BeautifulSoup(resp.content, "html.parser")
        self.assertFalse(soup.select(".clearance-summary a"))
        summary_text = soup.select_one(".clearance-summary").get_text(" ", strip=True)
        self.assertIn(self.altered_slot.name, summary_text)

    @override_config(HHS_NOFO_POLICY_EXPORT_ENABLED=True)
    def test_clearance_summary_includes_readability_metrics_when_available(self):
        resp = self.client.get(self.export_url + "?policy_stripped=1")
        body = resp.content.decode()
        self.assertIn("Readability metrics", body)
        self.assertIn("Total Words", body)

    @override_config(HHS_NOFO_POLICY_EXPORT_ENABLED=True)
    def test_clearance_summary_omits_metrics_gracefully_when_unavailable(self):
        with patch(
            "nofos.views.analyze_nofo_readability",
            side_effect=ReadabilityMetricsUnavailable("not installed"),
        ):
            resp = self.client.get(self.export_url + "?policy_stripped=1")
        self.assertEqual(resp.status_code, 200)
        body = resp.content.decode()
        self.assertIn("Readability metrics unavailable", body)
        self.assertIn("Policy language checks were still performed.", body)
        self.assertNotIn("Total Words", body)
        self.assertNotContains(
            self.client.get(self.export_url), "Readability metrics unavailable"
        )
        self.assertIn("Clearance Review Summary", body)

    # --- Buttons: label, style, aria-label, modal notice --------------------

    def _get_export_nav_buttons(self, response):
        soup = BeautifulSoup(response.content, "html.parser")
        buttons = soup.select("nav.usa-nav button[type=submit]")
        return {b.get_text(" ", strip=True): b for b in buttons}

    @override_config(HHS_NOFO_POLICY_EXPORT_ENABLED=True)
    def test_download_word_is_primary_and_clearance_is_secondary_button(self):
        resp = self.client.get(self.export_url)
        labels = self._get_export_nav_buttons(resp)
        self.assertIn("Download Word", labels)
        self.assertIn("Download for Clearance", labels)
        self.assertNotIn("usa-button--outline", labels["Download Word"]["class"])
        self.assertIn("usa-button--outline", labels["Download for Clearance"]["class"])

    @override_config(HHS_NOFO_POLICY_EXPORT_ENABLED=True)
    def test_clearance_button_has_descriptive_aria_label(self):
        resp = self.client.get(self.export_url)
        labels = self._get_export_nav_buttons(resp)
        aria_label = labels["Download for Clearance"].get("aria-label", "")
        self.assertIn("clearance review", aria_label.lower())

    @override_config(HHS_NOFO_POLICY_EXPORT_ENABLED=True)
    def test_clearance_modal_shows_pre_decisional_notice(self):
        resp = self.client.get(self.export_url)
        body = resp.content.decode()
        self.assertIn("Pre-decisional", body)

    @override_config(HHS_NOFO_POLICY_EXPORT_ENABLED=False)
    def test_clearance_button_absent_when_flag_disabled(self):
        resp = self.client.get(self.export_url)
        labels = self._get_export_nav_buttons(resp)
        self.assertIn("Download Word", labels)
        self.assertNotIn("Download for Clearance", labels)


class NofoExportPolicyLanguagePostTests(TestCase):
    """POST /export builds a different GrabzIt export_url/filename per
    action - verified here without touching the real GrabzIt integration."""

    @classmethod
    def setUpTestData(cls):
        cls.user = BloomUser.objects.create_user(
            email="policy-export-post-test@example.com",
            password="testpass123",
            group="bloom",
            force_password_reset=False,
        )
        cls.nofo = Nofo.objects.create(
            title="Policy export POST test",
            short_name="policy-export-post-test",
            number="TEST-POST-001",
            opdiv="TEST",
            group="bloom",
            status="draft",
        )

    def setUp(self):
        self.client = Client()
        self.client.force_login(self.user)
        self.export_url = reverse("nofos:nofo_export", kwargs={"pk": self.nofo.pk})

    @staticmethod
    def _fake_generate(captured):
        def fake(*, request, export_url, target_element, filename_base):
            captured["export_url"] = export_url
            captured["filename_base"] = filename_base
            return HttpResponse(b"fake-docx-bytes")

        return fake

    @override_config(HHS_NOFO_POLICY_EXPORT_ENABLED=True)
    def test_download_action_builds_plain_export_url(self):
        captured = {}
        with patch(
            "nofos.views.generate_docx_download_response",
            side_effect=self._fake_generate(captured),
        ):
            resp = self.client.post(self.export_url, {"export_action": "download"})

        self.assertEqual(resp.status_code, 200)
        self.assertNotIn("policy_stripped", captured["export_url"])
        self.assertEqual(captured["filename_base"], self.nofo.short_name)

    @override_config(HHS_NOFO_POLICY_EXPORT_ENABLED=True)
    @override_settings(
        GRABZIT_APPLICATION_KEY="synthetic-key",
        GRABZIT_APPLICATION_SECRET="synthetic-secret",
        GRABZIT_WORD_EXPORT_ALLOWED_HOSTS=("nofos.simpler.grants.gov",),
    )
    @patch("bloom_nofos.utils.GrabzItClient.GrabzItClient")
    def test_direct_post_is_rejected_on_unconfigured_host(self, client_class):
        resp = self.client.post(self.export_url, {"export_action": "download"})

        self.assertEqual(resp.status_code, 503)
        client_class.assert_not_called()

    @override_config(HHS_NOFO_POLICY_EXPORT_ENABLED=True)
    def test_download_stripped_action_builds_stripped_export_url(self):
        captured = {}
        with patch(
            "nofos.views.generate_docx_download_response",
            side_effect=self._fake_generate(captured),
        ):
            resp = self.client.post(
                self.export_url, {"export_action": "download_stripped"}
            )

        self.assertEqual(resp.status_code, 200)
        self.assertTrue(captured["export_url"].endswith("?policy_stripped=1"))
        self.assertEqual(
            captured["filename_base"],
            f"{self.nofo.short_name} (Policy Language Stripped)",
        )

    @override_config(HHS_NOFO_POLICY_EXPORT_ENABLED=False)
    def test_download_stripped_action_rejected_when_flag_off(self):
        resp = self.client.post(self.export_url, {"export_action": "download_stripped"})
        self.assertEqual(resp.status_code, 400)

    @override_config(HHS_NOFO_POLICY_EXPORT_ENABLED=True)
    def test_unknown_action_rejected(self):
        resp = self.client.post(self.export_url, {"export_action": "bogus"})
        self.assertEqual(resp.status_code, 400)


class NofoExportPolicyLanguageFreshnessTests(TestCase):
    """
    The clearance export must never trust the stored policy_language_status
    for its own sake - nothing else in Builder keeps that column up to date
    after import. These reproduce the three ways it goes stale and confirm
    export still gets it right by recomputing fresh instead.
    """

    @classmethod
    def setUpTestData(cls):
        cls.user = BloomUser.objects.create_user(
            email="policy-freshness-test@example.com",
            password="testpass123",
            group="bloom",
            force_password_reset=False,
        )
        cls.sam_slot = PolicyLanguageSlot.objects.create(
            slot_key="TEST-FRESHNESS-SLOT",
            name="SAM.gov registration requirement",
            slot_type="fixed",
            template_version="v1",
        )
        PolicyLanguageVariant.objects.create(
            slot=cls.sam_slot,
            canonical_text=(
                "Your organization must have an active account with SAM.gov "
                "to apply unless you are exempt under 2 CFR 25. SAM.gov "
                "registration can take several weeks."
            ),
        )

    def setUp(self):
        self.client = Client()
        self.client.force_login(self.user)

    @staticmethod
    def _make_nofo(short_name, number):
        nofo = Nofo.objects.create(
            title=f"Freshness test {short_name}",
            short_name=short_name,
            number=number,
            opdiv="TEST",
            group="bloom",
            status="draft",
        )
        section = Section.objects.create(
            nofo=nofo,
            name="Before You Get Started",
            html_id="before-you-get-started",
            order=1,
        )
        return nofo, section

    @override_config(HHS_NOFO_POLICY_EXPORT_ENABLED=True)
    def test_subsection_edited_after_import_is_reflected_at_export(self):
        # Imported intact (matches canonical text exactly)...
        nofo, section = self._make_nofo("edit-staleness", "TEST-FRESH-001")
        subsection = Subsection.objects.create(
            section=section,
            name=self.sam_slot.name,
            tag="h4",
            body=self.sam_slot.variants.first().canonical_text,
            order=1,
            policy_language_status="intact",
            policy_language_slot=self.sam_slot,
        )

        # ...then edited afterward, the way a program office would in the
        # normal editor - nothing re-runs detection on save, so the stored
        # column still says "intact" even though the content no longer
        # matches. Confirm that's really the state before testing export.
        subsection.body = "This paragraph has been substantively rewritten."
        subsection.save(update_fields=["body"])
        subsection.refresh_from_db()
        self.assertEqual(subsection.policy_language_status, "intact")

        export_url = reverse("nofos:nofo_export", kwargs={"pk": nofo.pk})
        resp = self.client.get(export_url + "?policy_stripped=1")
        body = resp.content.decode()

        # If export trusted the stale stored status, this altered text
        # would be silently stripped. It must instead render visible with
        # a review flag.
        self.assertIn("This paragraph has been substantively rewritten.", body)
        self.assertIn(
            "Review: This section corresponds to",
            BeautifulSoup(resp.content, "html.parser").get_text(" ", strip=True),
        )
        self.assertNotIn("policy-language-stripped-box", body)

    @override_config(HHS_NOFO_POLICY_EXPORT_ENABLED=True)
    def test_duplicated_nofo_reflects_edits_made_after_duplication(self):
        original, section = self._make_nofo("dup-original", "TEST-FRESH-002")
        Subsection.objects.create(
            section=section,
            name=self.sam_slot.name,
            tag="h4",
            body=self.sam_slot.variants.first().canonical_text,
            order=1,
            policy_language_status="intact",
            policy_language_slot=self.sam_slot,
        )

        duplicate = duplicate_nofo(original)

        duplicated_subsection = Subsection.objects.get(section__nofo=duplicate)
        # duplicate_nofo() copies the stored field verbatim via
        # model_to_dict - confirm that's really what happened here, so
        # this test is exercising the real gap, not a mocked-up one.
        self.assertEqual(duplicated_subsection.policy_language_status, "intact")

        duplicated_subsection.body = "The duplicated content was then rewritten."
        duplicated_subsection.save(update_fields=["body"])

        export_url = reverse("nofos:nofo_export", kwargs={"pk": duplicate.pk})
        resp = self.client.get(export_url + "?policy_stripped=1")
        body = resp.content.decode()

        self.assertIn("The duplicated content was then rewritten.", body)
        self.assertIn(
            "Review: This section corresponds to",
            BeautifulSoup(resp.content, "html.parser").get_text(" ", strip=True),
        )
        self.assertNotIn("policy-language-stripped-box", body)

    @override_config(HHS_NOFO_POLICY_EXPORT_ENABLED=True)
    def test_canonical_slot_revision_is_reflected_without_reimporting(self):
        nofo, section = self._make_nofo("canonical-revision", "TEST-FRESH-003")
        old_canonical_text = self.sam_slot.variants.first().canonical_text
        Subsection.objects.create(
            section=section,
            name=self.sam_slot.name,
            tag="h4",
            body=old_canonical_text,
            order=1,
            policy_language_status="intact",
            policy_language_slot=self.sam_slot,
        )

        # HHS revises this slot's wording - supersede it, the same way
        # ingest_canonical_policy_language would for a real template
        # update, without ever re-importing this NOFO.
        self.sam_slot.is_current = False
        self.sam_slot.save(update_fields=["is_current"])
        new_slot = PolicyLanguageSlot.objects.create(
            slot_key=self.sam_slot.slot_key,
            name=self.sam_slot.name,
            slot_type="fixed",
            required=True,
            template_version="TEST-REVISED",
        )
        PolicyLanguageVariant.objects.create(
            slot=new_slot,
            canonical_text="A deliberately revised version of the text.",
        )
        self.sam_slot.superseded_by = new_slot
        self.sam_slot.save(update_fields=["superseded_by"])

        export_url = reverse("nofos:nofo_export", kwargs={"pk": nofo.pk})
        resp = self.client.get(export_url + "?policy_stripped=1")
        body = resp.content.decode()

        # The subsection's text still matches the OLD wording, which is now
        # superseded rather than current - it should be flagged as matching
        # a prior version (content stays visible, same as any other
        # non-intact status), not silently stripped as "intact".
        self.assertNotIn("policy-language-stripped-box", body)
        self.assertIn(
            "Review: This section matches a prior version of",
            BeautifulSoup(resp.content, "html.parser").get_text(" ", strip=True),
        )
        self.assertIn(old_canonical_text, body)  # visible, not stripped


class ClearanceSummaryMissingSlotsBulletStyleTests(TestCase):
    """The 'Missing expected Department Governance language' bullet on the
    clearance summary should match the font size of the plain bullets
    around it (12pt), not the smaller 12px it was previously set to."""

    def test_missing_slots_bullet_uses_12pt_not_12px(self):
        css_path = finders.find("theme-export.css")
        self.assertIsNotNone(
            css_path, "theme-export.css not found by staticfiles finders"
        )
        with open(css_path, encoding="utf-8") as f:
            css = f.read()

        rule_match = re.search(
            r"\.nofo_view \.policy-language-flag-note\s*\{([^}]*)\}", css
        )
        self.assertIsNotNone(
            rule_match, "No .policy-language-flag-note rule found in theme-export.css"
        )
        self.assertIn("font-size: 12pt", rule_match.group(1))


class ExportDocumentPageBreakCssTests(TestCase):
    """Every <section> forcing break-after: page - including the last one -
    left a trailing blank page with nothing on it, in both the plain and
    stripped exports (a pre-existing rule, not specific to policy-language
    content). The last section should keep break-inside: avoid but not
    force a break after itself."""

    def test_last_section_does_not_force_a_break_after(self):
        css_path = finders.find("theme-export.css")
        self.assertIsNotNone(
            css_path, "theme-export.css not found by staticfiles finders"
        )
        with open(css_path, encoding="utf-8") as f:
            css = f.read()

        self.assertIn("section:not(:last-child)", css)
        # The old blanket rule applying break-after: page to every <section>
        # (with no :not(:last-child) qualifier) should be gone.
        self.assertNotRegex(css, r"section,\s*\n\s*span\.page-break\s*\{")

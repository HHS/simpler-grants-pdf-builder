from io import BytesIO
from zipfile import ZipFile

from constance.test import override_config
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings

from nofos.models import Nofo
from nofos.nofo import WORD_DOCUMENT_CONTENT_TYPE
from nofos.tests_nofos import test_policy_language_export as export


@override_settings(DEPLOYMENT_ENVIRONMENT="infra-dev")
class ClearanceErrorTests(TestCase):
    @override_config(HHS_NOFO_CLEARANCE_PILOT_ENABLED=True)
    def test_document_recovery(self):
        export.WordClearanceWorkflowTests.setUp(self)
        for target, replacement, code, detail, absent in [
            (None, None, "IMPORT-DOCX-CONVERSION", "Save As", "Headings to fix"),
            (
                b"Step 1: Review the Opportunity",
                b"Check this long heading " * 60,
                "IMPORT-HEADING-TOO-LONG",
                "Check this long heading",
                "Opportunity name:",
            ),
            (
                b"Opportunity name:",
                b"Missing name:",
                "IMPORT-VALIDATION-OTHER",
                "Opportunity name:",
                "Opportunity number:",
            ),
            (
                b"Opportunity number: SYNTHETIC-FY27-FULL-01",
                b"Opportunity number:",
                "IMPORT-VALIDATION-OTHER",
                "Opportunity number:",
                "Opportunity name:",
            ),
        ]:
            with self.subTest(target=target):
                body = b"damaged"
                if target:
                    stream = BytesIO()
                    with ZipFile(self.source) as src, ZipFile(stream, "w") as dst:
                        for item in src.infolist():
                            data = src.read(item)
                            if item.filename == "word/document.xml":
                                self.assertIn(target, data)
                                data = data.replace(target, replacement)
                            dst.writestr(item, data)
                    body = stream.getvalue()
                file = SimpleUploadedFile(
                    self.source.name, body, content_type=WORD_DOCUMENT_CONTENT_TYPE
                )
                response = self.client.post(self.url, {"nofo-import": file})
                self.assertTemplateUsed(response, "import_error.html")
                self.assertEqual(response.context["retry_url"], self.url)
                self.assertContains(response, code, status_code=422)
                self.assertContains(response, detail, status_code=422)
                self.assertNotContains(response, absent, status_code=422)
                self.assertFalse(Nofo.objects.exists())

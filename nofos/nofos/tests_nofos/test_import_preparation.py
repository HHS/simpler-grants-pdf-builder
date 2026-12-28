from pathlib import Path
from unittest.mock import patch

from compare.utils import create_compare_document
from composer.utils import create_content_guide_document
from constance.test import override_config
from django.contrib.messages import get_messages
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse
from users.models import BloomUser

from nofos.content_processing import process_document_content
from nofos.import_preparation import prepare_upload
from nofos.models import (
    DocumentAuditEvent,
    ExternalSourceHandoff,
    ExternalSourceHandoffResult,
    ImportAttempt,
    Nofo,
    NofoReadabilityCheckpoint,
)
from nofos.nofo import WORD_DOCUMENT_CONTENT_TYPE, create_nofo

FIXTURES = Path(__file__).resolve().parents[1] / "fixtures"


def word_upload(relative_path):
    path = FIXTURES / relative_path
    return SimpleUploadedFile(
        path.name, path.read_bytes(), content_type=WORD_DOCUMENT_CONTENT_TYPE
    )


@override_settings(DEBUG=False)
@override_config(WORD_IMPORT_STRICT_MODE=False)
class PrepareUploadTests(TestCase):
    def test_repeated_section_titles_keep_their_own_subsections(self):
        html = (
            "<h1>Application</h1><h2>Plan</h2><p>First plan.</p>"
            "<h2>Budget</h2><p>First budget.</p>"
            "<h1>Application</h1><h2>Plan</h2><p>Second plan.</p>"
            "<h2>Budget</h2><p>Second budget.</p>"
        )
        for create in (
            create_nofo,
            create_compare_document,
            create_content_guide_document,
        ):
            with self.subTest(create=create.__name__):
                sections = process_document_content(html).sections
                document = create("Repeated headings", sections, "TEST")
                first, second = document.sections.order_by("order")
                for section, label in ((first, "First"), (second, "Second")):
                    self.assertEqual(section.name, "Application")
                    self.assertEqual(
                        [
                            (child.order, child.name, child.body.strip())
                            for child in section.subsections.order_by("order")
                        ],
                        [
                            (1, "Plan", f"{label} plan."),
                            (2, "Budget", f"{label} budget."),
                        ],
                    )

    def prepare_new_word(self, upload):
        return prepare_upload(
            upload,
            omit_leading_title=True,
            remove_instruction_boxes=True,
            extract_scoped_tagline=True,
            builder_import=True,
            editable_intro="detect",
        )

    def test_prepares_real_word_outline_and_content_without_saving(self):
        prepared = self.prepare_new_word(
            word_upload("design_pilot/full_fy27_review.docx")
        )
        sections = prepared.content.sections
        self.assertGreaterEqual(len(sections), 5)
        checklist = next(
            subsection
            for section in sections
            for subsection in section["subsections"]
            if subsection["name"] == "Application checklist"
        )
        self.assertIn(
            "Use the table to confirm which files are required", str(checklist["body"])
        )
        for model in (
            Nofo,
            ExternalSourceHandoff,
            ExternalSourceHandoffResult,
            ImportAttempt,
            DocumentAuditEvent,
            NofoReadabilityCheckpoint,
        ):
            with self.subTest(model=model.__name__):
                self.assertFalse(model.objects.exists())

    def test_keeps_real_word_conversion_warning_count(self):
        prepared = self.prepare_new_word(
            word_upload("docx/lists--mammoth-warning.docx")
        )
        self.assertGreater(prepared.warning_count, 0)
        self.assertFalse(Nofo.objects.exists())
        self.assertFalse(ImportAttempt.objects.exists())

    def test_upload_keeps_warning_categories_and_order_when_section_parse_fails(self):
        user = BloomUser.objects.create_user(
            email="word-import@example.test",
            password=None,
            group="bloom",
            force_password_reset=False,
        )
        self.client.force_login(user)

        def convert(upload, *, review_warnings, list_review_warnings, **kwargs):
            review_warnings.append("Check the original Word instruction box.")
            list_review_warnings.append("Check the original Word list.")
            return "<p>Not a section heading</p>", 2

        with patch(
            "nofos.import_preparation.parse_uploaded_file_as_html_string",
            side_effect=convert,
        ):
            response = self.client.post(
                reverse("nofos:nofo_import"),
                {"nofo-import": word_upload("design_pilot/full_fy27_review.docx")},
            )
        self.assertContains(response, "IMPORT-NO-SECTIONS", status_code=422)
        self.assertEqual(
            [
                (item.extra_tags, str(item))
                for item in get_messages(response.wsgi_request)
            ],
            [
                ("word-import-review", "Check the original Word instruction box."),
                ("word-list-review", "Check the original Word list."),
            ],
        )
        attempt = ImportAttempt.objects.get()
        self.assertEqual(attempt.error_code, "IMPORT-NO-SECTIONS")
        self.assertIsNone(attempt.nofo)
        self.assertFalse(Nofo.objects.exists())

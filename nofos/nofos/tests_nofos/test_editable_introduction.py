"""Ownership, source structure, rendering and editor contracts for IMPORT-065."""

from io import BytesIO
from unittest.mock import patch
from zipfile import ZIP_DEFLATED, ZipFile

from bs4 import BeautifulSoup
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import IntegrityError, transaction
from django.template.loader import render_to_string
from django.test import SimpleTestCase, TestCase
from django.urls import reverse
from users.models import BloomUser

from nofos.content_processing import ContentProcessingError, process_document_content
from nofos.forms import SubsectionEditForm
from nofos.introductory_page import INTRO_ANCHOR, imported_introduction
from nofos.models import Nofo, Section
from nofos.nofo import (
    add_headings_to_document,
    create_nofo,
    find_broken_links,
    suggest_all_nofo_fields,
)
from nofos.nofo_document_context import get_nofo_document_context
from nofos.subsection_conflicts import version_token
from nofos.tests_nofos.test_introductory_page import introductory_docx
from nofos.views import duplicate_nofo


def source_html(name="Before You Get Started", level=1, guidance=False):
    return f"""<h{level} id="original-intro">{name}</h{level}>
<p>Authored introductory opening. <a href="https://sam.gov">Registration</a>.</p>
<h{level + 1} id="authored-child">Get registered</h{level + 1}>
<p>Keep this authored deadline: October 30.</p><ul><li>Register now.</li><li>Check your account.</li></ul>
<table><tr><td>Agency</td><td>Instructions</td></tr><tr><td>HHS</td><td>Keep this table.</td></tr></table>
{'<p>In Adobe Reader, press Alt + Left Arrow on your keyboard.</p>' if guidance else ''}
<h{level}>Step 1: Review the Opportunity</h{level}><h{level + 1}>Basic information</h{level + 1}>
<p>Program description.</p><table><tr><td><h{level + 2}>Application due date</h{level + 2}><p>October 30, 2027</p></td></tr></table>
<h{level}>Step 2: Get Ready to Apply</h{level}><h{level + 1}>Registration</h{level + 1}>
<p>See <a href="#original-intro">the introduction</a> and <a href="#authored-child">registration</a>.</p>
<h{level}>Appendix A</h{level}><p>Retain appendix.</p>
<h{level + 2}>Metadata</h{level + 2}><p>OpDiv: HRSA</p><p>Opportunity name: Synthetic editable introduction</p><p>Opportunity number: HRSA-27-001</p><p>Metadata author: HHS</p>
"""


def fy27_docx(name="Before You Get Started", prefix="", agency=""):
    """Small Word fixture using the cleared master's three independent signals."""
    old = ZipFile(BytesIO(introductory_docx(name=name)))
    output = BytesIO()
    with ZipFile(output, "w", ZIP_DEFLATED) as archive:
        for item in old.infolist():
            value = old.read(item.filename)
            if item.filename == "word/document.xml":
                value = value.replace(b"<w:body>", b"<w:body>" + prefix.encode(), 1)
                value = value.replace(
                    b"Distinctive source text MUST NOT publish.",
                    b"Distinctive source text is editable after import.",
                )
                for text in (
                    "Opportunity Number: HRSA-27-001",
                    "Opdiv: HRSA",
                    "Opportunity Name: Synthetic introductory page review",
                    "Application Deadline: October 30, 2027",
                ):
                    value = value.replace(
                        f"<w:p><w:r><w:t>{text}</w:t></w:r></w:p>".encode(), b""
                    )
                value = value.replace(
                    b"</w:body>",
                    b'<w:p><w:pPr><w:pStyle w:val="Heading3"/></w:pPr><w:r><w:t>Metadata</w:t></w:r></w:p><w:p><w:r><w:t>OpDiv: HRSA</w:t></w:r></w:p><w:p><w:r><w:t>Opportunity number: HRSA-27-001</w:t></w:r></w:p><w:p><w:r><w:t>Opportunity name: Synthetic editable introduction</w:t></w:r></w:p><w:p><w:r><w:t>Application deadline: October 30, 2027</w:t></w:r></w:p><w:p><w:r><w:t>Metadata author: HHS</w:t></w:r></w:p></w:body>',
                )
                if agency:
                    value = value.replace(
                        b"</w:body>",
                        f"<w:p><w:r><w:t>Agency: {agency}</w:t></w:r></w:p></w:body>".encode(),
                    )
            archive.writestr(item, value)
    return output.getvalue()


class EditableIntroductionProcessingTests(SimpleTestCase):
    def process(self, html=None, policy="detect"):
        return process_document_content(
            html or source_html(),
            builder_import=True,
            editable_intro=policy,
            extract_scoped_tagline=True,
        )

    def test_intro_role_and_link_survive_word_bookmark_placement(self):
        for heading in (
            '<p><a id="original-intro"></a></p><h1>Before You Get Started</h1>',
            '<h1><a id="original-intro"></a>Before You Get Started</h1>',
        ):
            with self.subTest(heading=heading):
                html = source_html().replace(
                    '<h1 id="original-intro">Before You Get Started</h1>', heading
                )
                result = self.process(html)
                introduction = result.sections[0]
                self.assertEqual(introduction["role"], "introduction")
                self.assertEqual(introduction["html_id"], INTRO_ANCHOR)
                self.assertFalse(introduction["has_section_page"])
                self.assertIsNotNone(result.soup.find("a", href=f"#{INTRO_ANCHOR}"))

    def test_intro_redirects_adjacent_bookmarks_and_leaves_duplicate_links_unlinked(
        self,
    ):
        html = (
            source_html()
            .replace(
                '<h1 id="original-intro">Before You Get Started</h1>',
                '<p><a id="original-intro"></a></p><a id="second-intro"></a>'
                '<p><a id="duplicate-intro"></a></p><h1>Before You Get Started</h1>',
            )
            .replace(
                "<p>Retain appendix.</p>",
                '<p>Retain appendix. <a id="duplicate-intro"></a>'
                '<a href="#second-intro">second bookmark</a> '
                '<a href="#duplicate-intro">duplicate bookmark</a></p>',
            )
        )
        result = self.process(html)
        self.assertEqual(result.sections[0]["role"], "introduction")
        self.assertEqual(result.sections[0]["html_id"], INTRO_ANCHOR)
        self.assertEqual(
            [
                link.get_text(strip=True)
                for link in result.soup.find_all("a", href=f"#{INTRO_ANCHOR}")
            ],
            ["the introduction", "second bookmark"],
        )
        self.assertIn("duplicate bookmark", result.soup.get_text())
        self.assertIsNone(result.soup.find("a", string="duplicate bookmark"))

    def test_compound_structure_preserves_source_and_orders_without_shifting_steps(
        self,
    ):
        for level in (1, 2):
            with self.subTest(level=level):
                result = self.process(source_html(level=level))
                self.assertTrue(imported_introduction(result.soup))
                self.assertEqual(
                    [(s["order"], s.get("role", "")) for s in result.sections],
                    [(0, "introduction"), (1, ""), (2, ""), (3, "")],
                )
                self.assertEqual(result.sections[0]["name"], "Before you get started")
                self.assertFalse(result.sections[0]["has_section_page"])
                self.assertEqual(result.sections[0]["subsections"][0]["tag"], "")
                self.assertEqual(
                    result.sections[0]["subsections"][1]["name"], "Get registered"
                )
                self.assertIn("Keep this table.", str(result.sections[0]))
                self.assertIn("OpDiv: HRSA", str(result.soup))
                self.assertNotIn("Metadata author", str(result.sections))
                self.assertIn("Retain appendix", str(result.sections[-1]))

    def test_recognized_unsafe_introductory_headings_block_before_cleanup(self):
        for level in (1, 2):
            for child_level in range(1, level + 1):
                for policy in ("detect", "required"):
                    with self.subTest(
                        level=level, child_level=child_level, policy=policy
                    ):
                        html = source_html(level=level).replace(
                            f'<h{level + 1} id="authored-child">Get registered</h{level + 1}>',
                            f'<h{child_level} id="authored-child">Get registered</h{child_level}>',
                        )
                        with self.assertRaises(ContentProcessingError) as caught:
                            self.process(html, policy=policy)
                        self.assertEqual(
                            caught.exception.code, "introductory_content_unsafe"
                        )
                        self.assertIn("Get registered", str(caught.exception))
                        self.assertIn(f"Heading {child_level}", str(caught.exception))
                        self.assertIn("In Word", str(caught.exception))
                        self.assertIn("import it again", str(caught.exception))
        # Correctly nested sources still retain their authored introduction.
        for level in (1, 2):
            result = self.process(source_html(level=level))
            self.assertTrue(imported_introduction(result.soup))
            self.assertIn("Authored introductory opening", str(result.sections))

    def test_heading_or_hierarchy_alone_never_selects_editable_mode(self):
        cases = [
            source_html().replace("<h3>Metadata</h3>", "<p>Metadata</p>"),
            source_html(name="Before You Begin"),
            source_html().replace("Basic information", "Unrecognized heading"),
            source_html().replace("Before You Get Started", "Different introduction"),
            source_html().replace(
                '<h1 id="original-intro">Before You Get Started</h1>',
                "<h1>Before You Get Started</h1><h1>Before You Get Started</h1>",
            ),
        ]
        for html in cases:
            with self.subTest(html=html[:90]):
                self.assertFalse(imported_introduction(self.process(html).soup))

    def test_default_consumers_and_generated_policy_keep_existing_removal(self):
        for builder in (True, False):
            result = process_document_content(
                source_html(name="Before You Begin"), builder_import=builder
            )
            self.assertFalse(imported_introduction(result.soup))
            self.assertNotIn("Authored introductory opening", str(result.sections))

    def test_uploaded_private_mode_attribute_cannot_override_workflow_policy(self):
        forged = (
            '<body data-nofo-introductory-content-mode="imported">'
            + source_html(name="Before You Begin")
            + "</body>"
        )
        for builder in (False, True):
            result = process_document_content(forged, builder_import=builder)
            self.assertFalse(imported_introduction(result.soup))
            self.assertNotIn("Authored introductory opening", str(result.sections))

    def test_required_reimport_accepts_legacy_name_but_rejects_missing_repeated_empty(
        self,
    ):
        self.assertTrue(
            imported_introduction(
                self.process(
                    source_html(name="Before You Begin"), policy="required"
                ).soup
            )
        )
        for html in (
            "<h1>Step 1: Review</h1><p>Only body</p>",
            "<h1>Before You Begin</h1><h1>Step 1: Review</h1>",
            source_html().replace("<h1>Step 1", "<h1>Before You Begin</h1><h1>Step 1"),
        ):
            with self.subTest(html=html[:70]), self.assertRaises(
                ContentProcessingError
            ) as caught:
                self.process(html, policy="required")
            self.assertEqual(caught.exception.code, "introductory_content_unsafe")

    def test_positive_structure_with_unmapped_prefix_rejects_instead_of_discarding(
        self,
    ):
        for prefix in (
            "<p>Important authored preface.</p>",
            "<h1>Preface</h1><p>Keep this.</p>",
        ):
            for policy in ("detect", "required"):
                with self.subTest(prefix=prefix, policy=policy), self.assertRaises(
                    ContentProcessingError
                ):
                    self.process(prefix + source_html(), policy=policy)

    def test_only_redundant_cover_and_contents_are_consumed(self):
        source = source_html().replace(
            "<p>OpDiv: HRSA</p>",
            "<p>OpDiv: HRSA</p><p>Agency: Example Bureau</p>"
            "<p>Application deadline: October 30, 2027</p>",
        )
        cover = (
            "<p>Notice of Funding Opportunity</p><p>Application due October 30, 2027</p>"
            '<p><img alt="HRSA" src="hrsa.png"></p><p>EXAMPLE BUREAU</p>'
            "<p>Synthetic editable introduction</p><p>Opportunity Number: HRSA-27-001</p>"
            '<p><img alt="HHS" src="hhs.png"></p>'
        )
        contents = (
            "<p>Table of Contents</p>"
            '<p><a href="#original-intro">Before You Get Started\t2</a></p>'
            '<p><a href="#authored-child">Get registered\t3</a></p>'
        )
        expected = self.process(source).sections
        for prefix in (cover, contents, cover + contents):
            with self.subTest(prefix=prefix):
                result = self.process(prefix + source)
                self.assertEqual(result.sections, expected)
                self.assertNotIn("Table of Contents", result.soup.get_text())
                self.assertNotIn(
                    "Notice of Funding Opportunity", result.soup.get_text()
                )
        for code, name in (
            ("ACF", "Administration for Children and Families"),
            ("CMS", "Centers for Medicare and Medicaid Services"),
            ("FDA", "Food & Drug Administration"),
            ("CDC", "Centers for Disease Control and Prevention"),
            ("SAMHSA", "Substance Abuse and Mental Health Services Administration"),
            ("HRSA", "Health Resources and Services Administration"),
        ):
            branded = cover.replace("HRSA", code)
            for opdiv in (code, name, f"{name} ({code})"):
                with self.subTest(opdiv=opdiv):
                    document = source.replace("HRSA", code).replace(
                        f"OpDiv: {code}", f"OpDiv: {opdiv}"
                    )
                    self.assertEqual(
                        self.process(branded + contents + document).sections,
                        self.process(document).sections,
                    )
        # Even a matching opportunity number cannot resolve ambiguous metadata.
        for opdiv in (
            "Health Resources and Services Administration (CDC)",
            "Centers for Disease Control and Prevention (HRSA)",
            "HRSA and CDC",
            "HRSA program instructions",
            "",
        ):
            with self.subTest(opdiv=opdiv), self.assertRaises(ContentProcessingError):
                self.process(cover + source.replace("OpDiv: HRSA", f"OpDiv: {opdiv}"))
        for prefix in (
            cover.replace('alt="HRSA"', 'alt="CDC"'),
            cover.replace('alt="HHS"', 'alt="HRSA"'),
            cover.replace("October 30", "October 31"),
            cover.replace("HRSA-27-001", "HRSA-27-002"),
            cover.replace('alt="HRSA"', 'alt="Application timeline"'),
            cover + "<p>Apply by noon.</p>" + contents,
            contents.replace("Get registered", "Submit a letter"),
            contents.replace("#authored-child", "https://example.org"),
            contents + "<p>Additional requirement.</p>",
        ):
            with self.subTest(prefix=prefix), self.assertRaises(ContentProcessingError):
                self.process(prefix + source)
        with self.assertRaises(ContentProcessingError):
            self.process(
                cover
                + source
                + "<table><tr><td><h3>Metadata</h3><p>Application deadline: November 1</p></td></tr></table>"
            )
        with self.assertRaises(ContentProcessingError):
            self.process(
                cover.replace("<p>Application", '<p id="due">Application')
                + source
                + '<p><a href="#due">Deadline</a></p>'
            )

    def test_leading_recognized_metadata_is_extracted_not_introductory_body(self):
        result = self.process(
            "<h1>Metadata</h1><p>OpDiv: HRSA</p><p>Metadata author: HHS</p>"
            + source_html()
        )
        self.assertTrue(imported_introduction(result.soup))
        self.assertEqual(result.sections[0]["role"], "introduction")
        self.assertNotIn("Metadata author", str(result.sections))

    def test_prefix_details_identify_first_content_after_metadata_and_bound_excerpt(
        self,
    ):
        text = "General instructions " + "guidance " * 40
        prefix = (
            "<h1>Metadata</h1><p>OpDiv: HRSA</p>"
            f"<table><tr><td>{text}</td></tr></table>"
            "<p>Later preface.</p>"
        )
        for policy in ("detect", "required"):
            with self.subTest(policy=policy), self.assertRaises(
                ContentProcessingError
            ) as caught:
                self.process(prefix + source_html(), policy=policy)
            message = str(caught.exception)
            self.assertEqual(caught.exception.code, "introductory_content_unsafe")
            self.assertIn(text.strip()[:157] + "...", message)
            self.assertNotIn(text.strip(), message)
            self.assertNotIn("Later preface", message)
            self.assertNotIn("OpDiv: HRSA", message)
            self.assertIn("does not mean your heading styles are incorrect", message)

    def test_image_only_prefix_has_readable_location(self):
        with self.assertRaises(ContentProcessingError) as caught:
            self.process('<p><img src="example.png" alt=""></p>' + source_html())
        self.assertIn("The first item is an image", str(caught.exception))


class EditableIntroductionWorkflowTests(TestCase):
    def setUp(self):
        self.user = BloomUser.objects.create_user(
            email="editable-intro@example.com",
            password=None,
            group="bloom",
            force_password_reset=False,
            is_superuser=True,
        )
        self.client.force_login(self.user)

    def create_document(self, guidance=False):
        result = process_document_content(
            source_html(guidance=guidance), builder_import=True, editable_intro="detect"
        )
        nofo = create_nofo("Synthetic editable introduction", result.sections, "HRSA")
        add_headings_to_document(nofo)
        suggest_all_nofo_fields(nofo, result.soup, first_time_import=True)
        nofo.save()
        return nofo

    def upload(self, url, data=None, filename="synthetic-fy27.docx"):
        return self.client.post(
            url,
            {
                "nofo-import": SimpleUploadedFile(
                    filename,
                    data or fy27_docx(),
                    content_type=(
                        "text/html"
                        if filename.endswith(".html")
                        else "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
                    ),
                )
            },
        )

    def test_real_docx_new_import_selects_mode_and_retains_authored_body(self):
        response = self.upload(reverse("nofos:nofo_import"))
        self.assertEqual(response.status_code, 302)
        nofo = Nofo.objects.latest("created")
        self.assertTrue(nofo.has_imported_introduction)
        self.assertEqual(nofo.sections.first().role, "introduction")
        self.assertIn(
            "Distinctive source", nofo.sections.first().subsections.first().body
        )

    def test_word_contents_paragraphs_and_contents_control(self):
        row = (
            '<w:p><w:pPr><w:pStyle w:val="TOC2"/></w:pPr>'
            '<w:hyperlink w:anchor="_Toc12345"><w:r><w:t>Before You Get Started</w:t>'
            "<w:tab/><w:t>2</w:t></w:r></w:hyperlink></w:p>"
        )
        for entries in (row, f"<w:sdt><w:sdtContent>{row}</w:sdtContent></w:sdt>"):
            with self.subTest(entries=entries):
                doc = fy27_docx(
                    prefix="<w:p><w:r><w:t>Table of Contents</w:t></w:r></w:p>"
                    + entries
                )
                response = self.upload(reverse("nofos:nofo_import"), doc)
                self.assertEqual(response.status_code, 302)
                nofo = Nofo.objects.latest("created")
                self.assertTrue(nofo.has_imported_introduction)
                self.assertEqual(nofo.author, "HHS")
                self.assertIn(
                    "Distinctive source", nofo.sections.first().subsections.first().body
                )

    def test_conflicting_cover_does_not_replace_draft(self):
        nofo = self.create_document()
        before = list(nofo.sections.values_list("pk", flat=True))
        prefix = "".join(
            f"<w:p><w:r><w:t>{line}</w:t></w:r></w:p>"
            for line in (
                "Notice of Funding Opportunity",
                "Application due November 1",
                "Example Bureau",
                "Synthetic editable introduction",
                "Opportunity Number: HRSA-27-001",
            )
        )
        response = self.upload(
            reverse("nofos:nofo_import_overwrite", args=[nofo.pk]),
            fy27_docx(prefix=prefix, agency="Example Bureau"),
        )
        self.assertContains(response, "IMPORT-INTRODUCTION-STRUCTURE", status_code=422)
        self.assertEqual(list(nofo.sections.values_list("pk", flat=True)), before)
        self.assertFalse(Nofo.objects.filter(successor=nofo).exists())

    def test_general_instruction_table_names_content_and_preserves_saved_nofo(self):
        nofo = self.create_document()
        original = list(nofo.sections.values_list("id", "name"))
        original_body = list(
            nofo.sections.first().subsections.values_list("id", "body")
        )
        count = Nofo.objects.count()
        for fill in ("FFFFFF", "DCEAF7"):
            prefix = (
                '<w:tbl><w:tblPr><w:shd w:fill="' + fill + '"/></w:tblPr>'
                "<w:tr><w:tc><w:p><w:r><w:t>General instructions</w:t></w:r></w:p>"
                "<w:p><w:r><w:t>Overview</w:t></w:r></w:p>"
                "<w:p><w:r><w:t>Follow the instructions in the NOFO Guidance."
                "</w:t></w:r></w:p></w:tc></w:tr></w:tbl>"
            )
            for url in (
                reverse("nofos:nofo_import"),
                reverse("nofos:nofo_import_overwrite", args=[nofo.pk]),
            ):
                with self.subTest(fill=fill, url=url):
                    response = self.upload(url, fy27_docx(prefix=prefix))
                    for text in (
                        "IMPORT-INTRODUCTION-STRUCTURE",
                        "General instructions Overview Follow the instructions",
                        "does not mean your heading styles are incorrect",
                        "Changing a table&#x27;s background color",
                        "No content was saved or replaced.",
                    ):
                        self.assertContains(response, text, status_code=422)
                    self.assertEqual(Nofo.objects.count(), count)
                    self.assertEqual(
                        list(nofo.sections.values_list("id", "name")), original
                    )
                    self.assertEqual(
                        list(
                            nofo.sections.first().subsections.values_list("id", "body")
                        ),
                        original_body,
                    )

    def test_prefix_excerpt_is_escaped_on_error_page(self):
        prefix = (
            "<w:p><w:r><w:t>&lt;script&gt;alert(1)&lt;/script&gt;</w:t></w:r></w:p>"
        )
        response = self.upload(reverse("nofos:nofo_import"), fy27_docx(prefix=prefix))
        self.assertContains(
            response, "&lt;script&gt;alert(1)&lt;/script&gt;", status_code=422
        )
        self.assertNotContains(response, "<script>alert(1)</script>", status_code=422)

    def test_word_heading_error_names_problem_and_preserves_existing_record(self):
        output = BytesIO()
        with ZipFile(BytesIO(fy27_docx())) as source, ZipFile(
            output, "w", ZIP_DEFLATED
        ) as target:
            for item in source.infolist():
                value = source.read(item.filename)
                if item.filename == "word/document.xml":
                    value = value.replace(
                        b"<w:p><w:r><w:t>To register:</w:t></w:r></w:p>",
                        b'<w:p><w:pPr><w:pStyle w:val="Heading2"/></w:pPr><w:r><w:t>Get registered</w:t></w:r></w:p>',
                    )
                target.writestr(item, value)
        nofo = self.create_document()
        original = list(nofo.sections.values_list("id", "name"))
        count = Nofo.objects.count()
        for url in (
            reverse("nofos:nofo_import"),
            reverse("nofos:nofo_import_overwrite", args=[nofo.pk]),
        ):
            with self.subTest(url=url):
                response = self.upload(url, output.getvalue())
                self.assertEqual(response.status_code, 422)
                for text in (
                    "IMPORT-INTRODUCTION-STRUCTURE",
                    "What we found",
                    "Get registered",
                    "Heading 2",
                    "Heading 3",
                    "In Word",
                    "Home &gt; Styles",
                    "Save the document, then import it again.",
                ):
                    self.assertContains(response, text, status_code=422)
                self.assertEqual(Nofo.objects.count(), count)
                self.assertEqual(
                    list(nofo.sections.values_list("id", "name")), original
                )
                self.assertFalse(Nofo.objects.filter(successor=nofo).exists())

    def test_legacy_word_without_intro_defaults_to_full_generated_byb(self):
        from xml.etree import ElementTree

        output = BytesIO()
        with ZipFile(
            BytesIO(introductory_docx(number="CDC-LEGACY-001"))
        ) as source, ZipFile(output, "w", ZIP_DEFLATED) as target:
            for item in source.infolist():
                value = source.read(item.filename)
                if item.filename == "word/document.xml":
                    root = ElementTree.fromstring(value)
                    body = root.find(
                        "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}body"
                    )
                    # Remove the source intro heading and its three prose paragraphs.
                    # Keep legacy first-page metadata, Step 1 and Step 2.
                    for paragraph in list(body)[:4]:
                        body.remove(paragraph)
                    value = ElementTree.tostring(root).replace(b"HRSA", b"CDC")
                target.writestr(item, value)
        response = self.upload(reverse("nofos:nofo_import"), output.getvalue())
        self.assertEqual(response.status_code, 302)
        nofo = Nofo.objects.latest("created")
        self.assertFalse(nofo.has_imported_introduction)
        self.assertEqual(nofo.before_you_begin, "full")
        self.assertFalse(nofo.sections.filter(role="introduction").exists())
        page = self.client.get(reverse("nofos:nofo_view", args=[nofo.pk]))
        soup = BeautifulSoup(page.content, "html.parser")
        self.assertEqual(len(soup.find_all(id=INTRO_ANCHOR)), 1)
        intro = soup.find(id=INTRO_ANCHOR)
        self.assertEqual(intro.h2.get_text(), "Before you begin")
        self.assertIn("SAM.gov registration", intro.get_text())
        self.assertIn("Grants.gov registration", intro.get_text())
        self.assertNotIn("before-you-begin--imported", intro.get("class", []))
        settings = self.client.get(reverse("nofos:nofo_edit_byb", args=[nofo.pk]))
        self.assertEqual(settings.status_code, 200)
        selected = BeautifulSoup(settings.content, "html.parser").select_one(
            "option[selected]"
        )
        self.assertEqual(selected.get_text(), "Full BYB page")

    def test_html_upload_retains_generated_workflow(self):
        self.client.post(
            reverse("nofos:nofo_import"),
            {
                "nofo-import": SimpleUploadedFile(
                    "test.html", source_html().encode(), content_type="text/html"
                )
            },
        )
        self.assertFalse(Nofo.objects.latest("created").has_imported_introduction)

    def test_forged_html_attribute_cannot_change_new_or_existing_record_mode(self):
        forged = (
            '<body data-nofo-introductory-content-mode="imported">'
            + source_html()
            + "</body>"
        ).encode()
        response = self.upload(
            reverse("nofos:nofo_import"), forged, filename="forged.html"
        )
        self.assertEqual(response.status_code, 302)
        nofo = Nofo.objects.latest("created")
        self.assertFalse(nofo.has_imported_introduction)
        response = self.upload(
            reverse("nofos:nofo_import_overwrite", args=[nofo.pk]),
            forged,
            filename="forged.html",
        )
        self.assertEqual(response.status_code, 302)
        nofo.refresh_from_db()
        self.assertFalse(nofo.has_imported_introduction)
        self.assertFalse(nofo.sections.filter(role="introduction").exists())

    def test_legacy_noncontiguous_orders_keep_loop_numbering_and_export_metadata(self):
        nofo = Nofo.objects.create(
            title="Legacy gaps", opdiv="HRSA", before_you_begin="none", group="bloom"
        )
        for order in (3, 9):
            Section.objects.create(
                nofo=nofo,
                name=f"Step {order}: Existing",
                order=order,
                html_id=f"old-{order}",
                has_section_page=False,
            )
        html = self.client.get(
            reverse("nofos:nofo_view", args=[nofo.pk])
        ).content.decode()
        soup = BeautifulSoup(html, "html.parser")
        self.assertIn("section--1", soup.find(id="section--old-3")["class"])
        self.assertIn("section--2", soup.find(id="section--old-9")["class"])
        self.assertNotIn("section--appendix", soup.find(id="section--old-9")["class"])
        exported = render_to_string(
            "nofos/includes/nofo_export_document.html", {"nofo": nofo}
        )
        self.assertEqual(exported.count("Opdiv: HRSA"), 1)

    def test_existing_families_variants_blank_numbers_reimport_stay_generated(self):
        for family in ("", "legacy", "get_started"):
            for variant in ("none", "full", "era", "hrsa", "sole_source"):
                with self.subTest(family=family, variant=variant):
                    nofo = Nofo.objects.create(
                        title="Existing",
                        opdiv="HRSA",
                        group="bloom",
                        number="HRSA-27-001",
                        introductory_page_family=family,
                        before_you_begin=variant,
                    )
                    response = self.upload(
                        reverse("nofos:nofo_import_overwrite", args=[nofo.pk])
                    )
                    self.assertEqual(response.status_code, 302)
                    nofo.refresh_from_db()
                    self.assertFalse(nofo.has_imported_introduction)
                    self.assertEqual(
                        (nofo.introductory_page_family, nofo.before_you_begin),
                        (family, variant),
                    )
                    self.assertEqual(
                        self.client.get(
                            reverse("nofos:nofo_edit_byb", args=[nofo.pk])
                        ).status_code,
                        200,
                    )
                    copied = duplicate_nofo(nofo)
                    self.assertEqual(
                        (
                            copied.introductory_content_mode,
                            copied.introductory_page_family,
                            copied.before_you_begin,
                        ),
                        ("generated", family, variant),
                    )

    def test_imported_reimport_rejects_missing_intro_without_archive_or_mutation(self):
        nofo = self.create_document()
        before = list(nofo.sections.values_list("id", "name"))
        response = self.upload(
            reverse("nofos:nofo_import_overwrite", args=[nofo.pk]),
            b"<h1>Step 1: Review</h1><p>body</p>",
            filename="replacement.html",
        )
        self.assertEqual(response.status_code, 422)
        self.assertContains(response, "IMPORT-INTRODUCTION-STRUCTURE", status_code=422)
        self.assertEqual(list(nofo.sections.values_list("id", "name")), before)
        self.assertEqual(Nofo.objects.filter(successor=nofo).count(), 0)

    def test_reimport_duplicate_and_archive_preserve_mode_and_role(self):
        nofo = self.create_document()
        response = self.upload(
            reverse("nofos:nofo_import_overwrite", args=[nofo.pk]),
            fy27_docx(name="Before You Begin"),
        )
        self.assertEqual(response.status_code, 302)
        if "confirm" in response.url:
            response = self.client.post(response.url)
            self.assertEqual(response.status_code, 302)
        nofo.refresh_from_db()
        self.assertTrue(nofo.has_imported_introduction)
        self.assertEqual(nofo.introductory_page_family, "get_started")
        for copied in (duplicate_nofo(nofo), Nofo.objects.get(successor=nofo)):
            self.assertTrue(copied.has_imported_introduction)
            self.assertTrue(copied.sections.first().is_introduction)

    def test_settings_hidden_and_direct_get_post_rejected(self):
        nofo = self.create_document()
        page = self.client.get(reverse("nofos:nofo_edit", args=[nofo.pk]))
        self.assertNotContains(page, reverse("nofos:nofo_edit_byb", args=[nofo.pk]))
        for method in (self.client.get, self.client.post):
            self.assertEqual(
                method(
                    reverse("nofos:nofo_edit_byb", args=[nofo.pk]),
                    {"before_you_begin": "none"},
                ).status_code,
                403,
            )
        nofo.refresh_from_db()
        self.assertNotEqual(nofo.before_you_begin, "none")

    def test_parent_role_and_position_are_fixed_and_unique(self):
        nofo = self.create_document()
        intro = nofo.sections.first()
        intro.name = "Rename attempt"
        with self.assertRaises(ValidationError):
            intro.save()
        with transaction.atomic(), self.assertRaises(IntegrityError):
            Section.objects.create(
                nofo=nofo,
                name="Another",
                order=99,
                role="introduction",
                html_id="other",
            )

    def test_add_endnotes_preserves_intro_order_and_first_step(self):
        nofo = self.create_document()
        nofo.sections.filter(name="Appendix A").update(
            name="Appendix", html_id="appendix"
        )
        response = self.client.post(
            reverse("nofos:section_add_end_notes", args=[nofo.pk]),
            {"body": "Synthetic citation."},
        )
        self.assertEqual(response.status_code, 302)
        self.assertEqual(nofo.sections.get(role="introduction").order, 0)
        self.assertEqual(nofo.sections.get(name__startswith="Step 1").order, 1)
        self.assertEqual(
            list(nofo.sections.values_list("name", flat=True))[-2:],
            ["Endnotes", "Appendix"],
        )

    def test_body_editor_is_headingless_and_guards_direct_heading_manipulation(self):
        nofo = self.create_document()
        body = nofo.sections.first().subsections.first()
        url = reverse("nofos:subsection_edit", args=[nofo.pk, body.section_id, body.pk])
        response = self.client.get(url)
        soup = BeautifulSoup(response.content, "html.parser")
        self.assertTrue(soup.find("input", id="name").has_attr("disabled"))
        self.assertTrue(soup.find("input", id="callout_box").has_attr("disabled"))
        self.assertIsNone(soup.find("select", attrs={"name": "tag"}))
        values = {
            "name": "",
            "tag": "",
            "body": "Updated authored opening.",
            "callout_box": False,
            "html_class": "",
            "edit_version": version_token(body),
        }
        self.assertEqual(self.client.post(url, values).status_code, 302)
        body.refresh_from_db()
        self.assertEqual(body.body, "Updated authored opening.")
        for changes in (
            {"name": "Duplicate parent", "tag": "h2"},
            {"callout_box": True},
        ):
            body.refresh_from_db()
            form = SubsectionEditForm(data={**values, **changes}, instance=body)
            self.assertFalse(form.is_valid())
        child = body.section.subsections.exclude(tag="").first()
        form = SubsectionEditForm(
            data={**values, "name": "Edited child", "tag": child.tag}, instance=child
        )
        self.assertTrue(form.is_valid(), form.errors)

    def test_rendering_single_body_toc_icon_step_integrity_and_links(self):
        nofo = self.create_document()
        nofo.before_you_begin = "none"
        nofo.save()
        page = self.client.get(reverse("nofos:nofo_view", args=[nofo.pk]))
        self.assertEqual(page.status_code, 200)
        soup = BeautifulSoup(page.content, "html.parser")
        intro = soup.find(id=INTRO_ANCHOR)
        self.assertEqual(len(soup.find_all(id=INTRO_ANCHOR)), 1)
        self.assertEqual(intro.h2.text, "Before you get started")
        self.assertIn("Authored introductory opening", intro.text)
        self.assertNotIn("If you believe you are a good candidate", intro.text)
        self.assertIsNone(intro.find(class_="section--title-page"))
        toc = soup.find(class_="toc--imported-introduction")
        self.assertIsNone(toc.find("svg"))
        self.assertIsNotNone(intro.find(class_="section--before-you-begin--icon").svg)
        self.assertIsNone(toc.find("ol"))
        step1 = soup.find(class_="section--1")
        self.assertIn("Basic information", step1.text)
        self.assertIn("Application due date", step1.text)
        self.assertNotIn("Program description", intro.text)
        ids = [tag["id"] for tag in soup.find_all(id=True)]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertEqual(find_broken_links(nofo), [])

    def test_introductory_toc_has_no_icon_but_page_and_numbered_steps_keep_icons(self):
        nofo = self.create_document()
        for theme in ("portrait-acl-white", "portrait-hrsa-blue", "landscape-cdc-blue"):
            for icon_style, _ in Nofo.ICON_STYLE_CHOICES:
                nofo.theme = theme
                nofo.icon_style = icon_style
                nofo.save()
                for template in ("nofos/nofo_view.html", "nofos/nofo_pdf.html"):
                    with self.subTest(
                        theme=theme, icon_style=icon_style, template=template
                    ):
                        soup = BeautifulSoup(
                            render_to_string(
                                template,
                                {"nofo": nofo, **get_nofo_document_context(nofo)},
                            ),
                            "html.parser",
                        )
                        toc = soup.select_one(
                            "#section--toc .toc--imported-introduction"
                        )
                        self.assertIn("toc--no-icon", toc["class"])
                        self.assertIsNone(toc.find(["svg", "img"]))
                        self.assertIsNone(toc.find(class_="toc--section-name--img"))
                        self.assertEqual(toc.a["href"], f"#{INTRO_ANCHOR}")
                        self.assertIsNotNone(
                            soup.select_one(
                                f"#{INTRO_ANCHOR} .section--before-you-begin--icon svg"
                            )
                        )
                        self.assertIsNotNone(
                            soup.select_one("#section--toc .toc--section-name--img svg")
                        )

    def test_guidance_suppression_preserves_authored_text_and_export_policy(self):
        for guidance in (False, True):
            nofo = self.create_document(guidance=guidance)
            intro = nofo.sections.first()
            self.assertEqual(intro.needs_navigation_help, not guidance)
            page = self.client.get(
                reverse("nofos:nofo_view", args=[nofo.pk])
            ).content.decode()
            self.assertEqual(page.count("callout-box--keyboard"), 0 if guidance else 1)
            for readability in (False, True):
                html = render_to_string(
                    "nofos/includes/nofo_export_document.html",
                    {
                        "nofo": nofo,
                        "for_readability_metrics": readability,
                        **get_nofo_document_context(nofo),
                    },
                )
                self.assertEqual(html.count("Authored introductory opening"), 1)
                self.assertNotIn("callout-box--keyboard", html)
                self.assertNotIn("If you believe you are a good candidate", html)
                self.assertEqual(html.count("Opdiv: HRSA"), 1)

    def test_formatted_authored_guidance_does_not_add_a_duplicate_callout(self):
        nofo = self.create_document()
        intro = nofo.sections.first()
        body = intro.subsections.first()
        variants = (
            "In Adobe **Reader**, press Alt + Left Arrow on your keyboard.",
            "In *Adobe* Reader, press Alt + Left Arrow on your keyboard.",
            "In [Adobe Reader](https://example.org/reader), press Alt + Left Arrow.",
            "In Adobe <strong>Reader</strong>, press Alt + Left Arrow.",
            "In Adobe Rea<strong>der</strong>, press Alt + Left Arrow.",
            "In Adobe\u00a0  Reader, press Alt + Left\nArrow on your keyboard.",
            "<p>In Adobe<br>Reader, press Alt + Left Arrow.</p>",
        )
        for text in variants:
            with self.subTest(text=text):
                body.body = text
                body.save()
                self.assertFalse(intro.needs_navigation_help)
                page = self.client.get(reverse("nofos:nofo_view", args=[nofo.pk]))
                self.assertNotContains(page, "callout-box--keyboard")
                body.refresh_from_db()
                self.assertEqual(body.body, text)
        # URL/title attributes are not visible guidance and must not suppress it.
        body.body = '[Instructions](https://example.org/ "Adobe Reader keyboard")'
        body.save()
        self.assertTrue(intro.needs_navigation_help)
        self.assertContains(
            self.client.get(reverse("nofos:nofo_view", args=[nofo.pk])),
            "callout-box--keyboard",
            count=1,
        )

    def test_metadata_edits_do_not_rewrite_source_body(self):
        nofo = self.create_document()
        before = list(nofo.sections.first().subsections.values_list("body", flat=True))
        nofo.application_deadline = "December 31, 2028"
        nofo.save()
        self.assertEqual(
            list(nofo.sections.first().subsections.values_list("body", flat=True)),
            before,
        )

    def test_native_note_reference_inside_intro_and_return_target_survive_once(self):
        html = (
            source_html()
            .replace(
                "Authored introductory opening.",
                'Authored introductory opening.<sup><a id="footnote-ref-1" href="#footnote-1">1</a></sup>',
            )
            .replace(
                "<h3>Metadata</h3>",
                '<h1>Endnotes</h1><ol><li id="footnote-1"><p>Synthetic citation. <a href="#footnote-ref-1">↑</a></p></li></ol><h3>Metadata</h3>',
            )
        )
        result = process_document_content(
            html, builder_import=True, editable_intro="detect"
        )
        nofo = create_nofo("Synthetic notes", result.sections, "HRSA")
        add_headings_to_document(nofo)
        suggest_all_nofo_fields(nofo, result.soup, first_time_import=True)
        nofo.save()
        self.assertEqual(find_broken_links(nofo), [])
        soup = BeautifulSoup(
            self.client.get(reverse("nofos:nofo_view", args=[nofo.pk])).content,
            "html.parser",
        )
        for target in ("footnote-1", "footnote-ref-1"):
            self.assertEqual(len(soup.find_all(id=target)), 1)
        self.assertIsNotNone(soup.find(id=INTRO_ANCHOR).find("a", href="#footnote-1"))

    def test_blank_and_default_existing_numbers_never_select_imported_ownership(self):
        for number in ("", "NOFO #999", "XXX-XX-XXX"):
            nofo = Nofo.objects.create(
                title="Historical",
                group="bloom",
                opdiv="HRSA",
                number=number,
                before_you_begin="none",
                introductory_page_family="legacy",
            )
            response = self.upload(
                reverse("nofos:nofo_import_overwrite", args=[nofo.pk])
            )
            self.assertEqual(response.status_code, 302)
            if "confirm" in response.url:
                self.assertEqual(self.client.post(response.url).status_code, 302)
            nofo.refresh_from_db()
            self.assertFalse(nofo.has_imported_introduction)
            self.assertEqual(nofo.before_you_begin, "none")
            self.assertEqual(nofo.introductory_page_family, "legacy")

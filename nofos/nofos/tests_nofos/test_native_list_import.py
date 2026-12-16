"""Native Word list semantics survive real upload, persistence and reimport."""

from bs4 import BeautifulSoup
from compare.models import CompareDocument
from composer.models import ContentGuide
from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse
from martor.templatetags.martortags import safe_markdown

from nofos.models import Nofo
from nofos.tests_nofos.test_word_lists import docx, level, paragraph


def native_list_source(*, custom=False):
    styles = (
        '<w:style w:type="paragraph" w:styleId="Heading1">'
        '<w:name w:val="heading 1"/></w:style>'
        '<w:style w:type="paragraph" w:styleId="Heading2">'
        '<w:name w:val="heading 2"/></w:style>'
    )
    body = "".join(
        paragraph(text, num=None)
        for text in (
            "Opdiv: CDC",
            "Opportunity number: SYNTHETIC-LISTS-1121",
            "Opportunity name: Native list verification",
        )
    )
    body += paragraph("Step 1: Review the opportunity", num=None, style="Heading1")
    body += paragraph("Activities", num=None, style="Heading2")
    body += paragraph("Read the activities before applying.", num=None)
    body += paragraph("First activity", level=1)
    body += paragraph("First subactivity", level=2)
    body += paragraph("First criterion", level=3)
    body += paragraph("Additional criterion explanation.", num=None, indent=2880)
    body += paragraph("Second criterion", level=3)
    body += paragraph("Second activity", level=1)
    body += paragraph(
        "Inline 1) one option and 2) another option stay prose.", num=None
    )
    return docx(
        body,
        levels=level(1, "lowerLetter", text="Section %2" if custom else None)
        + level(2, "lowerRoman")
        + level(3),
        styles=styles,
    )


@override_settings(DEBUG=False)
class NativeListImportTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(
            email="native-list-test@example.com",
            password="local-test-only",
            group="bloom",
            force_password_reset=False,
            is_composer_admin=True,
        )
        self.client.force_login(self.user)

    def upload(self, source=None, url=None):
        source = source or native_list_source()
        return self.client.post(
            url or reverse("nofos:nofo_import"),
            {
                "nofo-import": SimpleUploadedFile(
                    "synthetic-native-lists.docx",
                    source.getvalue(),
                    content_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                )
            },
        )

    def assert_saved_tree(self, document):
        body = document.sections.get().subsections.get(name="Activities").body
        rendered = BeautifulSoup(safe_markdown(body), "html.parser")
        self.assertEqual(
            [node["type"] for node in rendered.find_all("ol")], ["a", "i", "1"]
        )
        self.assertEqual(len(rendered.find_all("li")), 5)
        self.assertIsNotNone(rendered.find("li", string="Second criterion"))
        continuation = rendered.find("p", string="Additional criterion explanation.")
        self.assertIsNotNone(continuation.find_parent("li"))
        self.assertIn("First criterion", continuation.parent.get_text())
        self.assertIsNotNone(
            rendered.find(
                "p", string="Inline 1) one option and 2) another option stay prose."
            )
        )
        self.assertNotIn("data-nofo-source-list", body)
        self.assertNotIn("nofo-native-list-", body)
        return body

    def test_actual_word_import_persists_source_types_and_continuation(self):
        response = self.upload()
        self.assertEqual(response.status_code, 302)
        document = Nofo.objects.latest("created")
        before = self.assert_saved_tree(document)
        response = self.client.get(reverse("nofos:nofo_edit", args=[document.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'type="a"')
        self.assertEqual(self.assert_saved_tree(document), before)

    def _render_resumed_lists(self, support):
        styles = "".join(
            f'<w:style w:type="paragraph" w:styleId="Heading{i}">'
            f'<w:name w:val="heading {i}"/></w:style>'
            for i in (1, 2)
        )
        metadata = ["Opdiv: CDC", "Opportunity number: SYNTHETIC-RESUMED"]
        word = "".join(paragraph(text, num=None) for text in metadata)
        html = "".join(f"<p>{text}</p>" for text in metadata)
        for i, title in enumerate(("Step 1: Review the opportunity", "Activities"), 1):
            word += paragraph(title, num=None, style=f"Heading{i}")
            html += f"<h{i}>{title}</h{i}>"
        for i in range(1, 4):
            word += paragraph(f"Activity {i}")
            html += f'<ol start="{i}"><li>Activity {i}</li></ol>'
            for text in support(i):
                word += paragraph(text, num=None)
                html += f"<p>{text}</p>"
        word += paragraph("After.", num=None)
        html += "<p>After.</p>"
        for filename, data in (
            ("activities.docx", docx(word, styles=styles).getvalue()),
            ("activities.html", html.encode()),
        ):
            url = reverse("nofos:nofo_import")
            for overwrite in (False, True):
                response = self.client.post(
                    url,
                    {
                        "nofo-import": SimpleUploadedFile(
                            filename,
                            data,
                            content_type=(
                                "text/html"
                                if filename.endswith("html")
                                else "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
                            ),
                        )
                    },
                )
                self.assertEqual(response.status_code, 302)
                if not overwrite:
                    document = Nofo.objects.latest("created")
                    url = reverse(
                        "nofos:nofo_import_overwrite", kwargs={"pk": document.pk}
                    )
                body = document.sections.get().subsections.get(name="Activities").body
                yield filename, overwrite, BeautifulSoup(
                    safe_markdown(body), "html.parser"
                )

    def test_resumed_fields_survive_word_and_html_import_and_overwrite(self):
        def support(i):
            return (f"Timing: week {i}", f"Owner: team {i}")

        for filename, overwrite, rendered in self._render_resumed_lists(support):
            with self.subTest(filename=filename, overwrite=overwrite):
                self.assertEqual(len(rendered.find_all("ol")), 1)
                self.assertEqual(len(rendered.select("ol > li > p")), 6)
                self.assertEqual(rendered.ol.find_next_sibling("p").text, "After.")

    def test_clock_times_alone_do_not_establish_recurring_fields(self):
        def support(i):
            return ("9:00 am registration", "11:00 am training")

        for filename, overwrite, rendered in self._render_resumed_lists(support):
            with self.subTest(filename=filename, overwrite=overwrite):
                self.assertEqual(len(rendered.find_all("ol")), 3)
                self.assertFalse(rendered.select("li p"))

    def test_clock_times_in_prose_and_field_values(self):
        def support(i):
            return ("Audience: Everyone", f"Join at {i}:30 p.m.", "Deadline: 9:00 am")

        for filename, overwrite, rendered in self._render_resumed_lists(support):
            with self.subTest(filename=filename, overwrite=overwrite):
                self.assertEqual(len(rendered.find_all("ol")), 1)
                items = rendered.select("ol > li")
                self.assertEqual(len(items), 3)
                for i, item in enumerate(items, 1):
                    self.assertEqual(
                        tuple(p.text for p in item.find_all("p")), support(i)
                    )
                self.assertEqual(rendered.ol.find_next_sibling("p").text, "After.")

    def test_adjacent_mixed_word_lists_survive_import_and_reimport(self):
        styles = (
            '<w:style w:type="paragraph" w:styleId="Heading1">'
            '<w:name w:val="heading 1"/></w:style>'
            '<w:style w:type="paragraph" w:styleId="Heading2">'
            '<w:name w:val="heading 2"/></w:style>'
        )
        numbers = (
            '<w:num w:numId="1"><w:abstractNumId w:val="0"/></w:num>'
            '<w:abstractNum w:abstractNumId="1">' + level(0) + "</w:abstractNum>"
            '<w:num w:numId="2"><w:abstractNumId w:val="1"/></w:num>'
        )
        for ids, tags in ((("1", "2"), ["ul", "ol"]), (("2", "1"), ["ol", "ul"])):
            with self.subTest(tags=tags):
                source = docx(
                    paragraph("Opdiv: CDC", num=None)
                    + paragraph("Opportunity number: SYNTHETIC-MIXED-1203", num=None)
                    + paragraph(
                        "Step 1: Review the opportunity", num=None, style="Heading1"
                    )
                    + paragraph("Activities", num=None, style="Heading2")
                    + paragraph("First group", num=ids[0])
                    + paragraph("Second group", num=ids[1]),
                    levels=level(0, "bullet"),
                    numbers=numbers,
                    styles=styles,
                )
                self.assertEqual(self.upload(source).status_code, 302)
                document = Nofo.objects.latest("created")
                saved = document.sections.get().subsections.get(name="Activities").body
                for reimport in (False, True):
                    if reimport:
                        response = self.upload(
                            source,
                            reverse(
                                "nofos:nofo_import_overwrite",
                                kwargs={"pk": document.pk},
                            ),
                        )
                        self.assertEqual(response.status_code, 302)
                    body = (
                        document.sections.get().subsections.get(name="Activities").body
                    )
                    self.assertEqual(body, saved)
                    rendered = BeautifulSoup(safe_markdown(body), "html.parser")
                    lists = rendered.find_all(["ul", "ol"], recursive=False)
                    self.assertEqual([tag.name for tag in lists], tags)
                    self.assertEqual(
                        [tag.li.text for tag in lists], ["First group", "Second group"]
                    )
                    self.assertNotIn("data-nofo-source-list", body)
                    self.assertNotIn("nofo-native-list-", body)

    def test_unsupported_custom_marker_shows_nonblocking_review_guidance(self):
        response = self.upload(native_list_source(custom=True))
        self.assertEqual(response.status_code, 302)
        response = self.client.get(response.url)
        self.assertContains(response, "Check list numbering")
        self.assertContains(
            response, "Some Word list numbering could not be preserved automatically."
        )
        self.assertContains(response, "Save subsection")
        self.assertNotContains(response, "Check for leftover template instructions")

    def test_reimport_does_not_compound_list_wrappers_or_duplicate_markers(self):
        self.assertEqual(self.upload().status_code, 302)
        document = Nofo.objects.latest("created")
        original = self.assert_saved_tree(document)
        for _ in range(2):
            response = self.upload(
                url=reverse("nofos:nofo_import_overwrite", kwargs={"pk": document.pk})
            )
            self.assertEqual(response.status_code, 302)
            document.refresh_from_db()
            self.assertEqual(self.assert_saved_tree(document), original)

    def test_adjacent_native_decimal_instances_restart_after_persistence(self):
        source = native_list_source()
        from io import BytesIO
        from zipfile import ZipFile

        revised = BytesIO()
        with ZipFile(source) as original, ZipFile(revised, "w") as output:
            for entry in original.infolist():
                data = original.read(entry)
                if entry.filename == "word/document.xml":
                    text = data.decode()
                    start = text.index(paragraph("First activity", level=1))
                    end = text.index("</w:body>")
                    text = (
                        text[:start]
                        + (
                            paragraph("First group")
                            + paragraph("Restarted group", num="2")
                        )
                        + text[end:]
                    )
                    data = text.encode()
                elif entry.filename == "word/numbering.xml":
                    data = (
                        f'<w:numbering xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
                        f'<w:abstractNum w:abstractNumId="0">{level(0)}</w:abstractNum>'
                        '<w:num w:numId="1"><w:abstractNumId w:val="0"/></w:num>'
                        '<w:num w:numId="2"><w:abstractNumId w:val="0"/></w:num>'
                        "</w:numbering>"
                    ).encode()
                output.writestr(entry, data)
        response = self.upload(revised)
        self.assertEqual(response.status_code, 302)
        document = Nofo.objects.latest("created")
        body = document.sections.get().subsections.get(name="Activities").body
        rendered = BeautifulSoup(safe_markdown(body), "html.parser")
        lists = rendered.find_all("ol", recursive=False)
        self.assertEqual(len(lists), 2)
        self.assertEqual(
            [el.li.text for el in lists], ["First group", "Restarted group"]
        )
        self.assertTrue(all(el.get("start", "1") == "1" for el in lists))
        self.assertNotIn("data-nofo-source-list", body)

    def test_actual_word_upload_retains_lists_in_shared_consumers(self):
        for route, model in (
            ("composer:composer_import", ContentGuide),
            ("compare:compare_import", CompareDocument),
        ):
            with self.subTest(route=route):
                self.assertEqual(self.upload(url=reverse(route)).status_code, 302)
                self.assert_saved_tree(model.objects.get())

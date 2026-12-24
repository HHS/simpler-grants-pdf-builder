"""Run with python3 -m unittest discover -s scripts -p test_design_word_review.py."""

import unittest
from io import BytesIO
from zipfile import ZipFile

from design_word_review import RID, WP, W, bad_destination, review


def source(content, comments=False, target="https://example.org"):
    stream = BytesIO()
    with ZipFile(stream, "w") as package:
        package.writestr(
            "word/document.xml",
            f"""
        <w:document xmlns:w="{W[1:-1]}" xmlns:r="{RID[1:].split('}')[0]}" xmlns:wp="{WP[1:-1]}">
          <w:body>{content}</w:body>
        </w:document>""",
        )
        package.writestr(
            "word/_rels/document.xml.rels",
            f'<Relationships><Relationship Id="ref" Target="{target}"/></Relationships>',
        )
        if comments:
            package.writestr("word/comments.xml", "<comments><comment/></comments>")
    return stream


class ReviewTests(unittest.TestCase):
    def test_table_and_control_paragraphs_in_reading_order(self):
        doc = source("""
        <w:p><w:r><w:t>Unchanged</w:t></w:r></w:p>
        <w:tbl><w:tr><w:tc><w:p><w:r><w:t>☐  Optional</w:t></w:r></w:p></w:tc></w:tr></w:tbl>
        <w:sdt><w:sdtContent><w:p><w:r><w:t>{Ins</w:t></w:r><w:r><w:t>ert name}</w:t></w:r></w:p></w:sdtContent></w:sdt>
        <w:p><w:r><w:t>Metadata author: </w:t></w:r></w:p>""")
        before = doc.getvalue()
        self.assertEqual(
            list(review(doc)),
            [
                (2, ["checkbox", "spacing"]),
                (3, ["placeholder"]),
                (4, ["blank-metadata"]),
            ],
        )
        self.assertEqual(doc.getvalue(), before)

    def test_review_activity_without_exposing_content(self):
        doc = source(
            """<w:p><w:ins><w:r><w:t>Contact us@example.org</w:t></w:r></w:ins>
        <w:r><w:drawing><wp:docPr descr=" "/></w:drawing></w:r></w:p>""",
            comments=True,
        )
        self.assertEqual(
            list(review(doc)),
            [
                ("document", ["comments"]),
                ("document", ["tracked-changes"]),
                (1, ["check-image-purpose", "plain-email"]),
            ],
        )

    def test_link_edges_and_unresolved_relationships(self):
        doc = source(
            """
        <w:p><w:r><w:t>G</w:t></w:r><w:hyperlink r:id="ref"><w:r><w:t>rants</w:t></w:r></w:hyperlink></w:p>
        <w:p><w:hyperlink r:id="ref"><w:r><w:t>Grant</w:t></w:r></w:hyperlink><w:r><w:t>s</w:t></w:r></w:p>
        <w:p><w:hyperlink r:id="missing"><w:r><w:t>Click here</w:t></w:r></w:hyperlink></w:p>
        <w:p><w:hyperlink w:anchor="budget"><w:r><w:t>Budget</w:t></w:r></w:hyperlink><w:r><w:t>.</w:t></w:r></w:p>"""
        )
        self.assertEqual(
            list(review(doc)),
            [
                (1, ["partial-link"]),
                (2, ["partial-link"]),
                (3, ["link-destination", "link-label"]),
            ],
        )

    def test_valid_links_and_explicit_bold_off(self):
        doc = source(
            """<w:p><w:hyperlink r:id="ref"><w:r><w:t>us@example.org</w:t></w:r></w:hyperlink>
        <w:r><w:rPr><w:b w:val="0"/></w:rPr><w:t>.</w:t></w:r></w:p>""",
            target="mailto:us@example.org",
        )
        self.assertEqual(list(review(doc)), [])

    def test_break_and_tab_separate_link_from_contact_text(self):
        doc = source(
            """
        <w:p><w:r><w:t>Contact</w:t><w:br/></w:r>
        <w:hyperlink r:id="ref"><w:r><w:t>us@example.org</w:t></w:r></w:hyperlink>
        <w:r><w:tab/><w:t>Phone</w:t></w:r></w:p>""",
            target="mailto:us@example.org",
        )
        self.assertEqual(list(review(doc)), [])

    def test_formatting_signals(self):
        doc = source("""
        <w:p><w:pPr><w:pStyle w:val="Heading1"/></w:pPr><w:r><w:t> ___ </w:t></w:r></w:p>
        <w:p><w:pPr><w:pStyle w:val="Heading2"/></w:pPr><w:r><w:t>Footnotes</w:t></w:r></w:p>
        <w:p><w:pPr><w:rPr><w:b/></w:rPr></w:pPr><w:r><w:t>Tagline</w:t></w:r>
        <w:r><w:rPr><w:b/></w:rPr><w:t>:</w:t></w:r></w:p>""")
        self.assertEqual(
            list(review(doc)),
            [
                (1, ["divider", "heading-space"]),
                (2, ["footnotes-heading"]),
                (3, ["bold-punctuation", "paragraph-mark-bold", "tagline"]),
            ],
        )

    def test_offline_url_syntax(self):
        for value in (
            "https://",
            "https://[",
            "https://example.org:99999",
            "https://example.org/%zz",
            "mailto:bad",
            "http://a b",
        ):
            self.assertTrue(bad_destination(value), value)
        self.assertFalse(bad_destination("https://example.org/a%20b#part"))

    def test_reject_doctype(self):
        doc = BytesIO()
        with ZipFile(doc, "w") as package:
            package.writestr("word/document.xml", "<!DOCTYPE doc><doc/>")
        with self.assertRaises(ValueError):
            list(review(doc))

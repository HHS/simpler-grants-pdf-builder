"""Run with PYTHONPATH=nofos from repository root."""

import os
import unittest
from pathlib import Path

import django

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "bloom_nofos.settings")
from django.conf import settings

settings.CONSTANCE_BACKEND = "constance.backends.memory.MemoryBackend"
django.setup()
from bs4 import BeautifulSoup
from django.core.files.uploadedfile import SimpleUploadedFile
from martor.templatetags.martortags import safe_markdown

from nofos.document_processing import process_document_content
from nofos.nofo import (
    WORD_DOCUMENT_CONTENT_TYPE,
    get_as_markdown,
    parse_uploaded_file_as_html_string,
)
from nofos.tests_nofos.test_word_lists import docx, level, paragraph

CLOSE = "All awards depend on available funds."
HEAD = "<h1>Opportunity</h1><h2>Details</h2>"
LABELS = [
    "Community workshops",
    "Local partnerships",
    "Regional training",
    "Public outreach",
    "Technical support",
]


def example(kind, word=False, order=None):
    parts = []
    if word:
        parts.extend(
            paragraph(t, num=None, style=f"Heading{i}")
            for i, t in enumerate(["Opportunity", "Details"], 1)
        )
    else:
        parts.append(HEAD)

    def prose(t):
        parts.append(paragraph(t, num=None) if word else f"<p>{t}</p>")

    if kind == "activities" and not word:
        parts.append("<ol>" + "".join(f"<li>{t}</li>" for t in LABELS) + "</ol>")
        prose("Each area has the following requirements.")
    for i, n in enumerate(order or range(1, 6 if kind == "activities" else 5)):
        start = f' start="{n}"' if n != 1 else ""
        title = LABELS[i]
        parts.append(
            paragraph(title)
            if word
            else f"<ol{start}><li><strong>{title}</strong></li></ol>"
        )
        if kind == "activities":
            prose("Key tasks:")
            if word:
                parts.extend(
                    [
                        paragraph("Offer training", level=1),
                        paragraph("Online sessions", level=2),
                        paragraph("Report progress", level=1),
                    ]
                )
            else:
                parts.append(
                    "<ul><li>Offer training<ul><li>Online sessions</li></ul></li><li>Report progress</li></ul>"
                )
        elif kind == "fields":
            prose(f"Amount: Up to ${n*1000:,}.")
            prose("Goal: Reach more residents.")
            if n == 2:
                prose("Work with local groups.")
            prose(
                "How to apply: "
                + (
                    "Read the guide."
                    if word
                    else 'Read the <a href="https://example.org/guide">guide</a>.'
                )
            )
        else:
            prose("Independent prose.")
    prose(CLOSE)
    if word:
        styles = "".join(
            f'<w:style w:type="paragraph" w:styleId="Heading{i}"><w:name w:val="Heading {i}"/></w:style>'
            for i in [1, 2]
        )
        return docx(
            "".join(parts),
            styles=styles,
            levels=level(0) + level(1, "bullet") + level(2, "bullet"),
        ).getvalue()
    return "".join(parts)


def render(data):
    upload = (
        SimpleUploadedFile("test.html", data.encode(), "text/html")
        if isinstance(data, str)
        else SimpleUploadedFile("test.docx", data, WORD_DOCUMENT_CONTENT_TYPE)
    )
    raw, _ = parse_uploaded_file_as_html_string(upload)
    result = process_document_content(raw, builder_import=True)
    bodies = [
        get_as_markdown(sub["body"])
        for sec in result.sections
        for sub in sec["subsections"]
    ]
    return BeautifulSoup("".join(safe_markdown(b) for b in bodies), "html.parser")


class Check(unittest.TestCase):
    def test_group(self):
        for kind in ("fields", "activities"):
            for word in (True, False):
                with self.subTest(kind=kind, word=word):
                    soup = render(example(kind, word))
                    if os.getenv("CAPTURE") and not word:
                        Path(os.environ["CAPTURE"] + kind + ".html").write_text(
                            str(soup)
                        )
                    lists = soup.find_all("ol", recursive=False)
                    summary = kind == "activities" and not word
                    self.assertEqual(
                        [len(l.find_all("li", recursive=False)) for l in lists],
                        ([5] if summary else []) + [4 if kind == "fields" else 5],
                        str(soup)[:360],
                    )
                    if summary:
                        self.assertFalse(lists[0].find("ul"))
                    for i, item in enumerate(lists[-1].find_all("li", recursive=False)):
                        self.assertIn(LABELS[i], item.text)
                        if not word:
                            self.assertEqual(item.strong.text, LABELS[i])
                        if kind == "fields":
                            self.assertIn(f"Amount: Up to ${(i+1)*1000:,}.", item.text)
                            self.assertIn("How to apply:", item.text)
                            if i == 1:
                                self.assertIn("Work with local groups.", item.text)
                            if not word:
                                self.assertEqual(
                                    item.a["href"], "https://example.org/guide"
                                )
                        else:
                            self.assertIn("Key tasks:", item.text)
                            self.assertEqual(
                                item.select_one("ul > li > ul > li").text,
                                "Online sessions",
                            )
                            self.assertIn("Report progress", item.text)
                    self.assertEqual(lists[-1].find_next_sibling().text.strip(), CLOSE)

    def test_preserve(self):
        for data in (
            example("fields", order=[1, 2, 4]),
            example("fields", order=[1, 2, 1]),
            example("plain"),
            example("plain", True),
            example("fields", order=[1, 2, 3]).replace(
                '<ol start="3">', '<h2>Next</h2><ol start="3">'
            ),
            HEAD
            + "<table><tr><td>"
            + example("fields").removeprefix(HEAD)
            + "</td></tr></table>",
        ):
            with self.subTest(case=str(data)[:80]):
                soup = render(data)
                self.assertGreaterEqual(len(soup.find_all("ol")), 3)
                self.assertFalse(soup.select("ol li p"))

    def test_grouped(self):
        soup = render(
            HEAD
            + "<ol>"
            + "".join(f"<li><p>{t}</p><p>Body text.</p></li>" for t in LABELS)
            + "</ol>"
        )
        self.assertEqual(len(soup.select("ol > li")), 5)
        self.assertTrue(all("Body text." in li.text for li in soup.select("ol > li")))


if __name__ == "__main__":
    unittest.main()

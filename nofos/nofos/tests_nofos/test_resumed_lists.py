from bs4 import BeautifulSoup
from django.test import SimpleTestCase
from martor.templatetags.martortags import safe_markdown

from nofos.content_processing import process_nofo_html
from nofos.nofo_markdown import md
from nofos.tests_nofos.test_word_lists import convert, docx, paragraph


def fragments(support, numbers=(1, 2, 3)):
    return "".join(
        f'<ol start="{i}"><li><strong>Title {i}</strong></li></ol>\n{support}'
        for i in numbers
    )


class ResumedListTests(SimpleTestCase):
    def render(self, html):
        soup, _ = process_nofo_html(BeautifulSoup(html, "html.parser"), "h1")
        body = md(str(soup))
        self.assertNotIn("data-nofo-source-list", body)
        return BeautifulSoup(safe_markdown(body), "html.parser")

    def test_native_word_fields_and_variable_prose(self):
        source = "".join(
            paragraph(f"Title {i}")
            + paragraph(f"Audience: group {i}", num=None)
            + paragraph("More details.", num=None) * i
            + paragraph(f"Deadline: day {i}", num=None)
            for i in range(4)
        )
        soup, _ = convert(docx(source + paragraph("Contact us.", num=None)))
        result = self.render(str(soup))
        self.assertEqual(len(result.find_all("ol")), 1)
        self.assertEqual(
            [len(item.find_all("p")) for item in result.ol.find_all("li")], [2, 3, 4, 5]
        )
        self.assertEqual(result.ol.find_next_sibling("p").text, "Contact us.")

    def test_nested_bullets_and_summary(self):
        summary = "<ol><li>Overview</li><li>Summary</li></ol>"
        support = '<p><em>Include:</em></p><ul><li>Details<ul><li><a href="https://example.org/">Guide</a></li></ul></li></ul>'
        result = self.render(summary + fragments(support) + "<p>After.</p>")
        overview, details = result.find_all("ol")
        self.assertEqual(len(overview.find_all("li")), 2)
        self.assertEqual(len(details.select("li > ul > li > ul > li > a")), 3)
        self.assertEqual(details.a["href"], "https://example.org/")
        self.assertEqual(details.em.text, "Include:")
        self.assertEqual(details.strong.text, "Title 1")
        self.assertEqual(details.find_next_sibling("p").text, "After.")

    def test_later_independent_list_keeps_its_items(self):
        result = self.render(
            fragments("<p>When: today</p><p>Where: here</p>")
            + "<p>General instructions.</p><ol><li>East</li><li>West</li></ol>"
        )
        first, second = result.find_all("ol")
        self.assertEqual(len(first.find_all("li")), 3)
        self.assertEqual(first.find_next_sibling().text, "General instructions.")
        self.assertEqual([li.text for li in second.find_all("li")], ["East", "West"])

    def test_existing_loose_items(self):
        source = "<ol><li><p>First</p><p>Details</p></li><li>Second</li></ol>"
        result = self.render(source)
        self.assertEqual(
            [p.text for p in result.ol.li.find_all("p")], ["First", "Details"]
        )
        self.assertEqual(len(result.ol.find_all("li")), 2)

    def test_ambiguous_runs_are_unchanged(self):
        support = "<p>When: today</p><p>Where: here</p>"
        source = fragments(support)
        for html in (
            fragments(support, (1, 2)),
            source + '<ol start="4"><li value="6">Later</li></ol>' + support,
            source + '<ol start="4" type="a"><li>Later</li></ol>' + support,
            fragments("<p>:</p><ul><li>Details</li></ul>"),
            fragments("<p>General instructions.</p>" + support),
            source.removesuffix(support) + "<p>When: today</p>",
            fragments(support, (1, 2, 4)),
            fragments(support, (1, 2, 3, 1)),
            fragments("<p>Just prose.</p>"),
            source.replace("Where:", "Other:", 1),
            source.replace('start="2"', 'start="2" type="a"'),
            source.replace(support, support + "<h2>Boundary</h2>", 1),
            source.replace(
                support, support + "<table><tr><td>Data</td></tr></table>", 1
            ),
            f"<table><tr><td>{source}</td></tr></table>",
        ):
            with self.subTest(html=html):
                soup, _ = process_nofo_html(BeautifulSoup(html, "html.parser"), "h1")
                self.assertEqual(len(soup.find_all("ol")), html.count("<ol"))

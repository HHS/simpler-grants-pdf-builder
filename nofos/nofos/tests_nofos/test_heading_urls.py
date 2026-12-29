from unittest import TestCase

from bs4 import BeautifulSoup

from nofos.content_processing import process_nofo_html


class HeadingUrlTests(TestCase):
    def normalize(self, html):
        soup, _ = process_nofo_html(BeautifulSoup(html, "html.parser"), "h1")
        return soup

    def test_preserves_link_after_plain_heading_at_each_level(self):
        url = "https://example.org/help?a=1&b=2#form"
        for level in range(1, 7):
            with self.subTest(level=level):
                tag = f"h{level}"
                soup = self.normalize(
                    f'<{tag} id="help"><a href="{url}"><strong>Get help</strong></a>'
                    f'</{tag}><p>Hours</p><p><a href="#help">Back</a></p>'
                )
                heading = soup.find(tag)
                self.assertEqual(heading.string, "Get help")
                self.assertEqual(heading["id"], "help")
                self.assertIsNone(heading.find("a"))
                self.assertEqual(len(soup.find_all("a", href=url)), 1)
                link = heading.find_next_sibling("p").a
                self.assertEqual((link.text, link["href"]), ("Get help", url))
                self.assertEqual(link.parent.find_next_sibling("p").text, "Hours")
                self.assertEqual(soup.find("a", href="#help").text, "Back")

    def test_deduplicates_within_heading_and_body_not_across_headings(self):
        soup = self.normalize(
            '<h2><a href="https://example.org/a">One</a> and '
            '<a href="https://example.org/b">Two</a> '
            '<a href="https://example.org/b">again</a></h2>'
            '<p>Hours</p><p><a href="https://example.org/a">Existing</a></p>'
            '<h2>Next</h2><p><a href="https://example.org/b">Other</a></p>'
        )
        self.assertEqual(
            [a.text for a in soup.select("a")], ["Two", "Existing", "Other"]
        )

    def test_no_extra_paragraph_for_fragments_empty_or_non_web_links(self):
        soup = self.normalize(
            '<h2><a href="#local">Local</a> <a href="file:///tmp/a">File</a>'
            '<a href="https://example.org"></a> <a href="http://">Empty</a></h2>'
            '<p id="local">Content</p>'
        )
        self.assertEqual([p.text for p in soup.select("p")], ["Content"])

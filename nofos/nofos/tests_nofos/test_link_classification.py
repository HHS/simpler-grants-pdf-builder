"""
End-to-end coverage for how link destinations outside a NOFO are classified.

Google Docs URLs and the destination-less "about:blank" placeholder used to be
reported as broken *internal* links, which was misleading (neither is an anchor
into the NOFO) and, for Google Docs, a duplicate of the external-link report.
See GitHub issue #908.
"""

from unittest.mock import patch

from bs4 import BeautifulSoup
from django.test import Client, TestCase
from django.urls import reverse
from martor.utils import markdownify
from users.models import BloomUser

from nofos import design_link
from nofos.design_candidate import DesignRequestError
from nofos.models import Nofo, Section, Subsection

GOOGLE_DOCS_URL = "https://docs.google.com/document/d/some-document"


class LinkClassificationViewTests(TestCase):
    def setUp(self):
        self.user = BloomUser.objects.create_user(
            email="link-classification@example.com",
            password="testpass123",
            group="bloom",
            force_password_reset=False,
        )
        self.client = Client()
        self.client.force_login(self.user)

        self.nofo = Nofo.objects.create(
            title="Link classification test NOFO",
            short_name="link-classification-test",
            number="TEST-908",
            opdiv="TEST",
            group="bloom",
            status="draft",
        )
        self.section = Section.objects.create(
            nofo=self.nofo, name="Test Section", html_id="test-section", order=1
        )
        Subsection.objects.create(
            section=self.section,
            name="Links",
            tag="h3",
            order=1,
            html_id="links",
            body=(
                "A [Google Docs link]({}) and an [empty link](about:blank) "
                'and <a href="">a blank one</a> and <a>an href-less one</a> '
                "and a [truly broken link](#h.gone)."
            ).format(GOOGLE_DOCS_URL),
        )

        self.edit_url = reverse("nofos:nofo_edit", kwargs={"pk": self.nofo.id})
        self.check_links_url = reverse(
            "nofos:nofo_check_links", kwargs={"pk": self.nofo.id}
        )

    def test_blank_bookmark_needs_review_not_a_broken_link_repair(self):
        source = self.section.subsections.get()
        target = self.section.subsections.create(
            name="Eligibility",
            tag="h3",
            order=2,
            html_id="eligibility",
            body='<a id="original"></a>',
        )
        response = self.save_body(source, "[Eligibility](#original)")
        self.assertEqual(response.context["broken_links"], [])
        self.assertEqual(response.context["missing_destination_links"], [])
        soup = BeautifulSoup(response.content, "html.parser")
        panel = soup.find(id="tabpanel-1")
        self.assertIn("1 link issue to fix", panel.summary.get_text())
        self.assertIn("Link to a blank paragraph", panel.li.get_text())
        self.assertEqual(panel.li.a["href"], "#links")
        with self.assertRaises(DesignRequestError):
            design_link.review(self.nofo, ["links", "#original", "#eligibility"])

        response = self.save_body(
            source, "[Eligibility](#original) and [Requirements](#original)"
        )
        self.assertContains(response, "2 link issues to fix")

        response = self.save_body(
            target, '<a id="original"></a>Public agencies may apply.'
        )
        self.assertEqual(response.context["link_warning_count"], 0)

    def test_edit_page_broken_links_panel_excludes_google_docs_and_about_blank(self):
        response = self.client.get(self.edit_url)

        broken_hrefs = [link["link_href"] for link in response.context["broken_links"]]
        self.assertEqual(broken_hrefs, ["#h.gone"])

        soup = BeautifulSoup(response.content, "html.parser")
        panel = soup.find(id="tabpanel-1")
        self.assertIsNotNone(panel)
        panel_text = panel.get_text(" ", strip=True)
        self.assertIn("1 link issue to fix", panel_text)
        self.assertIsNone(panel.details.p)
        for absent in (
            "Google Docs link",
            "empty link",
            "a blank one",
            "an href-less one",
        ):
            self.assertNotIn(absent, panel_text)

        missing_panel = soup.find(id="tabpanel-5")
        self.assertEqual(
            [row.a.get_text() for row in missing_panel.find_all("li")],
            ["empty link", "a blank one", "an href-less one"],
        )

    def test_edit_page_counts_every_offsite_destination_as_external(self):
        response = self.client.get(self.edit_url)

        external = response.context["external_links"]
        self.assertEqual(
            sorted(link["link_text"] for link in external),
            [
                "Google Docs link",
                "a blank one",
                "an href-less one",
                "empty link",
            ],
        )
        self.assertTrue(response.context["has_external_links"])

    def test_edit_page_highlights_no_destination_links_in_the_body(self):
        """
        The inline highlight remains alongside the missing-destination panel.
        """
        response = self.client.get(self.edit_url)
        soup = BeautifulSoup(response.content, "html.parser")

        flagged = {
            link.get_text(strip=True): link.get("title")
            for link in soup.select("a.nofo_edit--broken-link")
        }

        # All three no-destination shapes get the same highlight and message.
        # Note "empty link" is the about:blank one: martor's sanitizer strips
        # the "about:" scheme, so it reaches the template href-less, exactly
        # like the anchor that never had an href.
        self.assertEqual(flagged.get("empty link"), "Link with no destination")
        self.assertEqual(flagged.get("a blank one"), "Link with no destination")
        self.assertEqual(flagged.get("an href-less one"), "Link with no destination")
        self.assertNotIn("Google Docs link", flagged)

    def test_check_links_page_lists_google_docs_as_a_normal_external_link(self):
        response = self.client.get(self.check_links_url)

        google_docs_link = next(
            link for link in response.context["links"] if link["url"] == GOOGLE_DOCS_URL
        )
        self.assertEqual(google_docs_link["domain"], "docs.google.com")
        self.assertFalse(google_docs_link["invalid_destination"])
        self.assertContains(response, "docs.google.com")

    def test_check_links_page_flags_about_blank_as_having_no_destination(self):
        response = self.client.get(self.check_links_url)

        invalid_links = response.context["invalid_destination_links"]
        self.assertEqual(
            sorted(link["link_text"] for link in invalid_links),
            ["a blank one", "an href-less one", "empty link"],
        )

        page_text = BeautifulSoup(response.content, "html.parser").get_text(
            " ", strip=True
        )
        self.assertIn("3 links are missing a destination", page_text)
        self.assertIn("Not checked", page_text)

    def test_check_links_page_has_no_invalid_banner_without_about_blank(self):
        Subsection.objects.filter(section=self.section).update(
            body="Just a [Google Docs link]({}).".format(GOOGLE_DOCS_URL)
        )

        response = self.client.get(self.check_links_url)

        self.assertEqual(response.context["invalid_destination_links"], [])
        page_text = BeautifulSoup(response.content, "html.parser").get_text(
            " ", strip=True
        )
        self.assertNotIn("no destination", page_text)

    def save_body(self, subsection, body):
        url = reverse(
            "nofos:subsection_edit",
            args=[self.nofo.pk, self.section.pk, subsection.pk],
        )
        form = self.client.get(url).context["form"]
        response = self.client.post(
            url,
            {
                "name": subsection.name,
                "tag": subsection.tag,
                "html_class": subsection.html_class,
                "body": body,
                "edit_version": form["edit_version"].value(),
            },
            follow=True,
        )
        self.assertRedirects(response, self.edit_url + "#" + subsection.html_id)
        subsection.refresh_from_db()
        self.assertEqual(subsection.body, body)
        return response

    def missing_rows(self, response):
        soup = BeautifulSoup(response.content, "html.parser")
        panel = soup.find(id="tabpanel-5")
        self.assertIsNotNone(panel)
        return panel.find_all("li")

    @patch("nofos.nofo.requests.get")
    def test_empty_destination_stays_actionable_after_edit_save(self, request):
        subsection = self.section.subsections.get()
        subsection.body = "[See eligibility](#nonexistent-heading)"
        subsection.save()
        before = self.client.get(self.edit_url)
        self.assertEqual(len(before.context["broken_links"]), 1)

        response = self.save_body(subsection, "[See eligibility]()")
        self.assertEqual(response.context["broken_links"], [])
        rows = self.missing_rows(response)
        self.assertEqual(len(rows), 1)
        self.assertIn("See eligibility", rows[0].get_text())
        self.assertIn("Test Section, Links", rows[0].get_text())
        self.assertEqual(rows[0].a["href"], "#links")
        self.assertContains(response, "Check missing link destinations (1)")
        self.assertContains(response, "Link with no destination")
        request.assert_not_called()

        response = self.save_body(subsection, "[See eligibility](#links)")
        self.assertEqual(response.context["missing_destination_links"], [])
        self.assertNotContains(response, 'id="tab-5"')

    def test_multiple_instances_clear_individually_after_saving(self):
        subsection = self.section.subsections.get()
        response = self.save_body(
            subsection,
            "[First]() [Second]() [Third](#missing)",
        )
        self.assertEqual(len(self.missing_rows(response)), 2)
        self.assertEqual(len(response.context["broken_links"]), 1)

        response = self.save_body(subsection, "[First](#links) [Second]() Third")
        self.assertEqual(response.context["broken_links"], [])
        rows = self.missing_rows(response)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0].a.get_text(), "Second")

        response = self.save_body(subsection, "[First](#links) Second Third")
        self.assertEqual(response.context["missing_destination_links"], [])
        self.assertNotContains(response, 'id="tab-5"')

    def test_missing_destination_warning_always_has_a_rendered_location_target(self):
        subsection = self.section.subsections.get()
        for name, html_id in (
            ("Links", "links"),
            ("Basic information", "suppressed-basic-information"),
            ("", ""),
        ):
            with self.subTest(name=name, html_id=html_id):
                subsection.name = name
                subsection.html_id = html_id
                subsection.body = "[Find this missing destination]()"
                subsection.save()
                response = self.client.get(self.edit_url)
                soup = BeautifulSoup(response.content, "html.parser")
                link = soup.select_one("#tabpanel-5 li a")
                expected = html_id if name == "Links" else self.section.html_id
                self.assertEqual(link["href"], "#" + expected)
                self.assertIsNotNone(soup.find(id=expected))
                self.assertEqual(link.get_text(), "Find this missing destination")

    @patch("nofos.nofo.requests.get")
    def test_missing_destination_alone_keeps_warning_summary_in_review(self, request):
        # External-link checking is hidden in this status. Complete metadata
        # and valid heading levels leave missing destinations as the sole warning.
        self.nofo.status = "review"
        self.nofo.author = "Test author"
        self.nofo.subject = "Test subject"
        self.nofo.keywords = "test"
        self.nofo.save()
        subsection = self.section.subsections.get()
        response = self.save_body(
            subsection,
            '[Only missing]() <a id="bookmark">Bookmark target</a>',
        )
        self.assertFalse(response.context["has_external_links"])
        self.assertFalse(response.context["has_broken_links"])
        self.assertFalse(response.context["has_heading_errors"])
        self.assertFalse(response.context["has_unconverted_footnotes"])
        self.assertFalse(response.context["has_missing_metadata"])
        self.assertTrue(response.context["has_warnings"])
        self.assertEqual(len(self.missing_rows(response)), 1)
        self.assertContains(response, "Before publishing, address the following:")
        request.assert_not_called()

    def test_email_warning_links_to_subsection_and_clears_after_save(self):
        self.nofo.status = "review"
        self.nofo.title = "title@example.gov"
        self.nofo.author = "Test author"
        self.nofo.subject = "Funding"
        self.nofo.keywords = "test"
        self.nofo.save()
        subsection = self.section.subsections.get()
        subsection.name = "heading@example.gov"
        subsection.save()

        response = self.save_body(
            subsection,
            "Contact **grants+help@example.gov**. Again: grants+help@example.gov. "
            "[team@example.org](https://example.org/contact) "
            r"\_grants%team@example.gov. "
            "[wrong@example.gov](mailto:other@example.gov) "
            "[staff@example.gov][staff] and <auto@example.gov>. "
            "[Email us](mailto:hidden@example.gov) "
            "https://example.gov/?email=url@example.gov "
            "`code@example.gov`\n\n"
            "[staff]: mailto:staff@example.gov?subject=Grants",
        )
        self.assertTrue(response.context["has_warnings"])
        self.assertFalse(response.context["has_broken_links"])
        self.assertFalse(response.context["has_external_links"])
        self.assertEqual(
            [issue["address"] for issue in response.context["email_link_warnings"]],
            [
                "grants+help@example.gov",
                "team@example.org",
                "_grants%team@example.gov",
                "wrong@example.gov",
            ],
        )

        soup = BeautifulSoup(response.content, "html.parser")
        self.assertEqual(soup.find(id="tab-1")["aria-label"], "Check links (4)")
        panel = soup.find(id="tabpanel-1")
        self.assertEqual(panel.h3.get_text(), "Warning: review links")
        self.assertEqual(panel.find("button").get_text(strip=True), "Copy links")
        href = panel.li.a["href"]
        self.assertEqual(href, f"#{subsection.html_id}")
        target = soup.find(id=href[1:])
        self.assertIsNotNone(target)
        edit_url = reverse(
            "nofos:subsection_edit",
            args=[self.nofo.pk, self.section.pk, subsection.pk],
        )
        self.assertIsNotNone(target.find_parent("tr").find("a", href=edit_url))
        self.assertEqual(
            panel.li.code.get_text(),
            "[grants+help@example.gov](mailto:grants+help@example.gov)",
        )

        response = self.save_body(
            subsection,
            "\n\n".join(
                issue["markdown"] for issue in response.context["email_link_warnings"]
            ),
        )
        self.assertFalse(response.context["has_warnings"])
        self.assertNotContains(response, 'id="tabpanel-1"')

    def test_email_repairs_preserve_the_complete_recipient(self):
        subsection = self.section.subsections.get()
        response = self.save_body(
            subsection,
            "Contact o'connor@example.gov, ann&lee@example.gov, "
            "or intake--team@example.gov. Skip help!desk@example.gov and "
            'someone’s@example.gov and "old@example.gov"@example.org. '
            'Ordinary punctuation: (parentheses@example.gov), "quoted@example.gov". '
            "These already have email links: "
            "[o'connor@example.org](mailto:o'connor@example.org), "
            "[ann&lee@example.org](mailto:ann%26lee@example.org), "
            "[grants@example.gov](mailto:grants@example.gov,team@example.gov).",
        )
        repairs = response.context["email_link_warnings"]
        self.assertEqual(
            [(repair["address"], repair["markdown"]) for repair in repairs],
            [
                (
                    "o'connor@example.gov",
                    "[o&#39;connor@example.gov](mailto:o%27connor@example.gov)",
                ),
                (
                    "ann&lee@example.gov",
                    "[ann&lee@example.gov](mailto:ann%26lee@example.gov)",
                ),
                (
                    "intake--team@example.gov",
                    "[intake&#45;&#45;team@example.gov](mailto:intake--team@example.gov)",
                ),
                (
                    "parentheses@example.gov",
                    "[parentheses@example.gov](mailto:parentheses@example.gov)",
                ),
                (
                    "quoted@example.gov",
                    "[quoted@example.gov](mailto:quoted@example.gov)",
                ),
            ],
        )

        for repair in repairs:
            link = BeautifulSoup(markdownify(repair["markdown"]), "html.parser").a
            self.assertEqual(link.get_text(), repair["address"])

        response = self.save_body(
            subsection, "\n\n".join(repair["markdown"] for repair in repairs)
        )
        self.assertEqual(response.context["email_link_warnings"], [])

    def test_email_warnings_keep_broken_internal_links_in_the_same_panel(self):
        response = self.save_body(
            self.section.subsections.get(),
            "Contact grants@example.gov or team@example.gov. [See eligibility](#missing).",
        )
        soup = BeautifulSoup(response.content, "html.parser")
        self.assertEqual(soup.find(id="tab-1")["aria-label"], "Check links (3)")
        panel = soup.find(id="tabpanel-1")
        self.assertEqual(
            [heading.get_text() for heading in panel.find_all("h3")],
            ["Warning: review links"],
        )
        self.assertEqual(len(panel.find_all("details")), 1)
        self.assertEqual(panel.summary.get_text(), "3 link issues to fix")
        broken, first_email, second_email = panel.select("details ol li")
        self.assertIn("Broken internal link", broken.get_text())
        self.assertEqual(broken.a["href"], "#links")
        self.assertEqual(first_email.a["href"], broken.a["href"])
        self.assertEqual(second_email.a["href"], broken.a["href"])
        self.assertIn("Email link needed for", first_email.get_text())
        self.assertEqual(
            first_email.code.get_text(),
            "[grants@example.gov](mailto:grants@example.gov)",
        )
        self.assertEqual(
            second_email.code.get_text(),
            "[team@example.gov](mailto:team@example.gov)",
        )
        self.assertEqual(len(panel.details.find_all("p")), 1)
        self.assertEqual(panel.details.ol.find_next_sibling().name, "p")
        self.assertIn("then select Edit", panel.details.p.get_text())

    def test_editing_duplicate_destination_updates_only_selected_occurrence(self):
        subsection = self.section.subsections.get()
        subsection.body = f"[First]({GOOGLE_DOCS_URL}) and [Second]({GOOGLE_DOCS_URL})"
        subsection.save()
        response = self.client.get(self.check_links_url)
        first, second = response.context["links"]
        self.assertNotEqual(first["edit_token"], second["edit_token"])

        replacement = "https://example.com/new?a=1&b=2"
        response = self.client.post(
            self.check_links_url,
            {"occurrence": second["edit_token"], "destination": replacement},
        )
        self.assertRedirects(
            response,
            f"{self.check_links_url}#{second['row_id']}",
            fetch_redirect_response=False,
        )
        response = self.client.get(self.check_links_url)
        self.assertContains(response, "Link updated")
        self.assertEqual(
            [link["url"] for link in response.context["links"]],
            [GOOGLE_DOCS_URL, replacement],
        )

    @patch("nofos.views.check_external_link_status")
    @patch("nofos.nofo._update_link_statuses")
    def test_background_save_checks_only_the_saved_destination(
        self, check_all, check_one
    ):
        subsection = self.section.subsections.get()
        subsection.body = f"[First]({GOOGLE_DOCS_URL}) and [Second]({GOOGLE_DOCS_URL})"
        subsection.save()
        first, second = self.client.get(self.check_links_url).context["links"]
        url = f"{self.check_links_url}?with_status=True"

        response = self.client.post(
            url,
            {
                "occurrence": first["edit_token"],
                "destination": "https://example.com/new",
            },
            HTTP_ACCEPT="application/json",
        )
        self.assertEqual(response.status_code, 200)
        saved = response.json()
        check_all.assert_not_called()
        check_one.assert_not_called()
        subsection.refresh_from_db()
        self.assertIn("https://example.com/new", subsection.body)
        self.assertIn(f"[Second]({GOOGLE_DOCS_URL})", subsection.body)

        # A second link from the same subsection can be edited without a page reload.
        second_response = self.client.post(
            self.check_links_url,
            {
                "occurrence": saved["tokens"][second["row_id"]],
                "destination": "https://example.com/second",
            },
            HTTP_ACCEPT="application/json",
        )
        self.assertEqual(second_response.status_code, 200)
        self.assertIsNone(second_response.json()["check_token"])

        check_one.return_value = {"status": 404, "redirect_url": ""}
        result = self.client.post(
            url,
            {"action": "check", "check_token": saved["check_token"]},
            HTTP_ACCEPT="application/json",
        )
        self.assertEqual(result.json(), {"status": 404, "redirected": False})
        check_all.assert_not_called()
        check_one.assert_called_once_with(
            {"url": "https://example.com/new", "status": None, "redirect_url": ""}
        )

    @patch("nofos.views.check_external_link_status")
    def test_single_check_requires_a_signed_save_token(self, check_one):
        result = self.client.post(
            self.check_links_url,
            {"action": "check", "check_token": "invalid"},
            HTTP_ACCEPT="application/json",
        )
        self.assertEqual(result.status_code, 400)
        check_one.assert_not_called()

    def test_missing_destinations_have_no_inline_editor(self):
        response = self.client.get(self.check_links_url)
        missing = response.context["invalid_destination_links"]
        self.assertTrue(missing)
        self.assertTrue(all("edit_token" not in link for link in missing))

    def test_validation_error_does_not_reopen_a_different_link_after_insertion(self):
        original = self.client.get(self.check_links_url).context["links"][0]
        subsection = self.section.subsections.get()
        subsection.body = "[Inserted](https://example.com/inserted) " + subsection.body
        subsection.save()

        response = self.client.post(
            self.check_links_url,
            {"occurrence": original["edit_token"], "destination": "invalid"},
        )
        self.assertContains(response, "This subsection changed", status_code=400)
        self.assertIsNone(response.context["failed_link_row"])
        self.assertNotContains(response, 'value="invalid"', status_code=400)

        retry = self.client.post(
            self.check_links_url,
            {
                "occurrence": original["edit_token"],
                "destination": "https://example.com/new",
            },
        )
        self.assertContains(retry, "This subsection changed", status_code=400)
        self.assertEqual(self.section.subsections.get().body, subsection.body)

    def test_validation_error_preserves_token_and_input_for_the_same_link(self):
        original = self.client.get(self.check_links_url).context["links"][0]
        response = self.client.post(
            self.check_links_url,
            {"occurrence": original["edit_token"], "destination": "invalid"},
        )
        self.assertContains(response, "Enter a full external URL", status_code=400)
        self.assertEqual(response.context["failed_link_row"], original["row_id"])
        self.assertEqual(
            response.context["links"][0]["edit_token"], original["edit_token"]
        )
        self.assertContains(response, 'value="invalid"', status_code=400)

    def test_stale_link_editor_preserves_newer_subsection_content(self):
        link = self.client.get(self.check_links_url).context["links"][0]
        subsection = self.section.subsections.get()
        subsection.body = "New content"
        subsection.save()

        response = self.client.post(
            self.check_links_url,
            {"occurrence": link["edit_token"], "destination": "https://example.com"},
        )
        self.assertContains(response, "This subsection changed", status_code=400)
        subsection.refresh_from_db()
        self.assertEqual(subsection.body, "New content")

    def test_shared_markdown_reference_requires_subsection_editor(self):
        subsection = self.section.subsections.get()
        original = (
            "[First][shared] and [Second][shared]\n\n[shared]: https://example.com"
        )
        subsection.body = original
        subsection.save()
        link = self.client.get(self.check_links_url).context["links"][0]

        response = self.client.post(
            self.check_links_url,
            {
                "occurrence": link["edit_token"],
                "destination": "https://example.com/new",
            },
        )
        self.assertContains(response, "Open the subsection", status_code=400)
        subsection.refresh_from_db()
        self.assertEqual(subsection.body, original)

    def test_published_nofo_rejects_existing_edit_token(self):
        link = self.client.get(self.check_links_url).context["links"][0]
        Nofo.objects.filter(pk=self.nofo.pk).update(status="published")

        response = self.client.post(
            self.check_links_url,
            {"occurrence": link["edit_token"], "destination": "https://example.com"},
        )
        self.assertEqual(response.status_code, 403)
        response = self.client.get(self.check_links_url)
        self.assertNotContains(response, 'name="occurrence"')

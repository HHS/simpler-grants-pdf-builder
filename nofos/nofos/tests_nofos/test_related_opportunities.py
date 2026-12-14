from bs4 import BeautifulSoup
from django.test import TestCase
from django.urls import reverse
from users.models import BloomUser

from nofos.models import Nofo
from nofos.nofo import suggest_all_nofo_fields, suggest_nofo_related_opportunities


class RelatedOpportunitiesImportTests(TestCase):
    def soup(self, content):
        return BeautifulSoup(content, "html.parser")

    def test_extracts_contiguous_unlabeled_paragraphs_after_opportunity_number(self):
        soup = self.soup(
            "<p>Opportunity Number: HRSA-26-216</p>"
            "<p>HRSA-26-217 NOFO Title 2</p>"
            "<p>HRSA-26-218  NOFO Title 3</p>"
            "<p>Application Deadline: May 1, 2027</p>"
            "<p>Not cover metadata</p>"
        )

        self.assertEqual(
            suggest_nofo_related_opportunities(soup),
            "HRSA-26-217 NOFO Title 2\nHRSA-26-218  NOFO Title 3",
        )

    def test_blank_or_labeled_paragraph_ends_the_related_opportunity_block(self):
        for content in (
            "<p>Opportunity Number: TEST-1</p><p></p><p>TEST-2</p>",
            "<p>Opportunity Number: TEST-1</p><p>Application Deadline: May 1</p>",
        ):
            with self.subTest(content=content):
                self.assertIsNone(
                    suggest_nofo_related_opportunities(self.soup(content))
                )

    def test_preserves_word_soft_line_breaks_within_a_related_opportunity_block(self):
        soup = self.soup(
            "<p>Opportunity Number: TEST-1</p>"
            "<p>TEST-2<br/>TEST-3</p>"
            "<p>Application Deadline: May 1</p>"
        )

        self.assertEqual(suggest_nofo_related_opportunities(soup), "TEST-2\nTEST-3")

    def test_new_word_import_exposes_blank_optional_field_when_no_block_is_present(
        self,
    ):
        nofo = Nofo(title="New", number="OLD", opdiv="HHS")
        suggest_all_nofo_fields(
            nofo,
            self.soup("<p>Opportunity Number: TEST-1</p><p>Opdiv: HHS</p>"),
            first_time_import=True,
            word_import=True,
        )

        self.assertTrue(nofo.related_opportunities_enabled)
        self.assertEqual(nofo.related_opportunities, "")

    def test_matching_word_reimport_exposes_and_updates_legacy_record(self):
        nofo = Nofo(title="Existing", number="OLD", opdiv="HHS")
        nofo.related_opportunities_enabled = False
        suggest_all_nofo_fields(
            nofo,
            self.soup(
                "<p>Opportunity Number: TEST-1</p><p>TEST-2</p>"
                "<p>Opportunity Name: Example</p>"
            ),
            first_time_import=False,
            word_import=True,
        )

        self.assertTrue(nofo.related_opportunities_enabled)
        self.assertEqual(nofo.related_opportunities, "TEST-2")

    def test_nonmatching_reimport_does_not_expose_a_legacy_record(self):
        nofo = Nofo(title="Existing", number="OLD", opdiv="HHS")
        nofo.related_opportunities_enabled = False
        suggest_all_nofo_fields(
            nofo,
            self.soup("<p>Opportunity Number: TEST-1</p><p>Opdiv: HHS</p>"),
            first_time_import=False,
            word_import=True,
        )

        self.assertFalse(nofo.related_opportunities_enabled)


class RelatedOpportunitiesEditAndCoverTests(TestCase):
    def setUp(self):
        self.user = BloomUser.objects.create_user(
            email="related-opportunities@example.com",
            password="test-password",
            group="bloom",
            force_password_reset=False,
        )
        self.client.force_login(self.user)
        self.nofo = Nofo.objects.create(
            title="Example opportunity title",
            number="HRSA-26-216",
            opdiv="HRSA",
            related_opportunities="HRSA-26-217\nHRSA-26-218 with a long related opportunity title that wraps on the cover page",
        )

    def test_edit_page_uses_requested_heading_and_save_button(self):
        response = self.client.get(
            reverse("nofos:nofo_edit_related_opportunities", args=[self.nofo.pk])
        )

        self.assertContains(response, "Related opportunity numbers")
        self.assertContains(response, "Save text")

    def test_legacy_record_does_not_expose_edit_link_or_route(self):
        self.nofo.related_opportunities_enabled = False
        self.nofo.save(update_fields=["related_opportunities_enabled"])

        edit_page = self.client.get(reverse("nofos:nofo_edit", args=[self.nofo.pk]))
        route = self.client.get(
            reverse("nofos:nofo_edit_related_opportunities", args=[self.nofo.pk])
        )

        self.assertNotContains(edit_page, "Related opportunities")
        self.assertEqual(route.status_code, 404)

    def test_text_and_standard_image_covers_render_the_related_opportunities(self):
        for cover in ("nofo--cover-page--text", "nofo--cover-page--medium"):
            with self.subTest(cover=cover):
                self.nofo.cover = cover
                self.nofo.save(update_fields=["cover"])
                response = self.client.get(
                    reverse("nofos:nofo_view", args=[self.nofo.pk])
                )

                self.assertContains(response, "Related opportunities:")
                self.assertContains(
                    response,
                    "nofo--cover-page--title--related-opportunities",
                )

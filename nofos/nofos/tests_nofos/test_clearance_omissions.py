from django.core.exceptions import ValidationError
from django.db.models import prefetch_related_objects
from django.template.loader import render_to_string
from django.test import TestCase

from nofos.models import Nofo, PolicyLanguageSlot, Section, Subsection
from nofos.policy_language import (
    get_policy_language_export_summary,
    refresh_policy_language_tags,
)
from nofos.views import _retain_uncertain_subsections


class ClearanceOmissionTests(TestCase):
    def setUp(self):
        self.nofo = Nofo.objects.create(
            title="Test", group="bloom", number="TEST-01", opdiv="TEST"
        )
        section = Section.objects.create(nofo=self.nofo, name="Apply", order=1)
        self.sub = Subsection.objects.create(
            section=section,
            name="Eligibility",
            tag="h4",
            body="Submit the form. Include a signed budget.",
            order=1,
        )
        self.slot = PolicyLanguageSlot.objects.create(
            slot_key="TEST",
            name=self.sub.name,
            slot_type="fixed",
            template_version="v1",
            required=True,
        )

    def prepare(self):
        prefetch_related_objects([self.nofo], "sections__subsections")
        refresh_policy_language_tags(self.nofo)
        warnings = _retain_uncertain_subsections(self.nofo, upload=True)
        summary = get_policy_language_export_summary(self.nofo)
        self.assertEqual(summary["missing_slots"], [])
        html = render_to_string(
            "nofos/includes/nofo_export_document.html",
            dict(
                nofo=self.nofo,
                clearance_upload=True,
                strip_policy_language=True,
                clearance_summary=summary,
                clearance_warnings=warnings,
            ),
        )
        return summary["stripped_count"], warnings, html

    def test_fixed_match_with_unrelated_placeholder_variant(self):
        self.slot.variants.create(canonical_text="Different {text}.")
        self.slot.variants.create(canonical_text=self.sub.body)
        count, warnings, html = self.prepare()
        self.assertEqual(count, 1)
        self.assertEqual(warnings, [])
        self.assertNotIn(self.sub.body, html)

    def test_matching_placeholder_is_not_hidden_by_unrelated_fixed_variant(self):
        self.slot.variants.create(canonical_text="Different text.")
        self.slot.variants.create(canonical_text="Submit the form. {details}")
        count, warnings, html = self.prepare()
        self.assertEqual(count, 0)
        self.assertIn(self.sub.name, warnings[0])
        self.assertIn(warnings[0], html)
        self.assertIn(self.sub.body, html)

    def test_basic_information_rejects_conflicts_duplicates_and_rich_content(self):
        self.sub.name = "Basic information"
        for body in (
            "Opportunity number: OTHER",
            "Opportunity number: TEST-01\n\nOpportunity number: TEST-01",
            "Opportunity number: TEST-01\n\nLocal requirement.",
            "Opportunity number: [TEST-01](https://example.org)",
            "Opportunity number: TEST-01 ![Chart](https://example.org/chart.png)",
            "<table><tr><td>Opportunity number: TEST-01</td></tr></table>",
        ):
            with self.subTest(body=body):
                self.sub.body = body
                self.sub.save()
                self.nofo.refresh_from_db()
                with self.assertRaises(ValidationError) as error:
                    self.prepare()
                self.assertEqual(error.exception.code, "partial_omission")

    def test_stop_if_template_would_skip_the_retained_body(self):
        self.sub.name = "Basic information"
        self.sub.save()
        self.slot.match_scope = "span_within_subsection"
        self.slot.save()
        self.slot.variants.create(canonical_text="Submit the form.")
        with self.assertRaises(ValidationError) as error:
            self.prepare()
        self.assertEqual(error.exception.code, "partial_omission")

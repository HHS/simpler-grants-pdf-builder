from unittest.mock import patch

from django.core.management import call_command
from django.db import IntegrityError
from django.test import TestCase
from django.urls import reverse
from users.models import BloomUser

from nofos.models import (
    Nofo,
    PolicyLanguageSlot,
    PolicyLanguageVariant,
    Section,
    Subsection,
)
from nofos.policy_language import (
    detect_policy_language_status,
    get_missing_required_slots,
    get_policy_language_export_note,
    get_policy_language_export_summary,
    normalize_for_comparison,
)


class NormalizeForComparisonTests(TestCase):
    def test_collapses_whitespace(self):
        self.assertEqual(normalize_for_comparison("a   b\n\nc"), "a b c")

    def test_normalizes_smart_quotes_and_dashes(self):
        self.assertEqual(
            normalize_for_comparison("“Hello” — it’s a test"),
            '"Hello" - it\'s a test',
        )

    def test_none_input_is_empty_string(self):
        self.assertEqual(normalize_for_comparison(None), "")


class DetectPolicyLanguageStatusTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.fixed_slot = PolicyLanguageSlot.objects.create(
            slot_key="TEST-FIXED",
            name="Fixed Test Slot",
            slot_type="fixed",
            match_scope="whole_subsection",
            required=True,
            flag_prominently=False,
            template_version="test",
        )
        PolicyLanguageVariant.objects.create(
            slot=cls.fixed_slot,
            canonical_text="This is fixed canonical text with no blanks.",
        )

        cls.placeholder_slot = PolicyLanguageSlot.objects.create(
            slot_key="TEST-PLACEHOLDER",
            name="Placeholder Test Slot",
            slot_type="fixed_with_placeholders",
            match_scope="whole_subsection",
            required=False,
            flag_prominently=True,
            template_version="test",
        )
        PolicyLanguageVariant.objects.create(
            slot=cls.placeholder_slot,
            canonical_text="Insert your {amount} here for the {program} program.",
        )

        cls.span_slot = PolicyLanguageSlot.objects.create(
            slot_key="TEST-SPAN",
            name="Span Test Slot",
            slot_type="fixed",
            match_scope="span_within_subsection",
            required=False,
            flag_prominently=False,
            template_version="test",
        )
        PolicyLanguageVariant.objects.create(
            slot=cls.span_slot,
            canonical_text="This exact fragment must appear somewhere in the body.",
        )

    def test_exact_match_is_intact(self):
        status, slot = detect_policy_language_status(
            "Fixed Test Slot", "This is fixed canonical text with no blanks."
        )
        self.assertEqual(status, "intact")
        self.assertEqual(slot, self.fixed_slot)

    def test_cosmetic_whitespace_difference_is_still_intact(self):
        status, slot = detect_policy_language_status(
            "Fixed Test Slot", "This is fixed canonical   text\nwith no blanks."
        )
        self.assertEqual(status, "intact")

    def test_substantive_edit_is_may_be_altered(self):
        status, slot = detect_policy_language_status(
            "Fixed Test Slot", "This is completely different rewritten content."
        )
        self.assertEqual(status, "may_be_altered")
        self.assertEqual(slot, self.fixed_slot)

    def test_unrelated_name_and_content_is_none(self):
        status, slot = detect_policy_language_status(
            "Some Unrelated Subsection", "Totally unrelated program-specific content."
        )
        self.assertEqual(status, "none")
        self.assertIsNone(slot)

    def test_no_name_is_none(self):
        status, slot = detect_policy_language_status("", "Some content.")
        self.assertEqual(status, "none")
        self.assertIsNone(slot)

    def test_placeholder_spans_are_ignored(self):
        status, slot = detect_policy_language_status(
            "Placeholder Test Slot",
            "Insert your $500,000 here for the Community Health program.",
        )
        self.assertEqual(status, "intact")
        self.assertEqual(slot, self.placeholder_slot)

    def test_extra_content_beyond_canonical_is_altered_for_whole_subsection(self):
        status, slot = detect_policy_language_status(
            "Fixed Test Slot",
            "This is fixed canonical text with no blanks. Plus some extra sentence.",
        )
        self.assertEqual(status, "may_be_altered")

    def test_span_scoped_slot_matches_as_fragment_regardless_of_name(self):
        status, slot = detect_policy_language_status(
            "Totally Different Heading",
            "Intro text. This exact fragment must appear somewhere in the body. Trailing text.",
        )
        self.assertEqual(status, "intact")
        self.assertEqual(slot, self.span_slot)

    def test_span_scoped_slot_no_match_is_none_not_altered(self):
        # A subsection that simply doesn't contain the fragment shouldn't be
        # penalized - only whole_subsection slots get 'may_be_altered' for a
        # name match with no content match.
        status, slot = detect_policy_language_status(
            "Some Other Heading", "Nothing related here at all."
        )
        self.assertEqual(status, "none")


class WholePolicyMatchingTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.slot = PolicyLanguageSlot.objects.create(
            slot_key="CHECK",
            name="Review guide",
            slot_type="fixed",
            approved_headings="Guide review\nReview instructions",
            parent_heading="Step 4",
        )
        cls.body = "Read the guide. You must file 15.5% by May 1 under 2 CFR 25."
        PolicyLanguageVariant.objects.create(slot=cls.slot, canonical_text=cls.body)

    def check(self, body, status, name="Review guide", parent="Step 4"):
        self.assertEqual(
            detect_policy_language_status(name, body, parent_heading=parent),
            (status, self.slot if status != "none" else None),
        )

    def test_approved_names_still_require_valid_wording(self):
        for name in ("Review guide", " REVIEW   guide ", "Review instructions"):
            with self.subTest(name=name):
                self.check(self.body, "intact", name)
                self.check(self.body.replace("must", "may"), "may_be_altered", name)

    def test_rename_requires_unique_body_in_expected_context(self):
        self.check(self.body, "possible_rename", "Other heading")
        self.check(self.body, "none", parent="Other parent")
        self.check("Program text", "none", "Other heading")
        other = PolicyLanguageSlot.objects.create(
            slot_key="OTHER", name="Other", slot_type="fixed", parent_heading="Step 4"
        )
        PolicyLanguageVariant.objects.create(slot=other, canonical_text=self.body)
        self.assertEqual(
            detect_policy_language_status(
                "Unknown", self.body, parent_heading="Step 4"
            ),
            ("may_be_altered", None),
        )

    def test_only_the_matching_revision_controls_scope_and_location(self):
        old = PolicyLanguageSlot.objects.create(
            slot_key="CHECK",
            name="Legacy",
            slot_type="fixed",
            is_current=False,
            match_scope="span_within_subsection",
        )
        old.variants.create(canonical_text="Legacy text.")
        self.check("Intro. Legacy text. Outro.", "matches_prior_version", "Other")
        old.parent_heading = "Step 2"
        for prior, current in (
            ("span_within_subsection", "whole_subsection"),
            ("whole_subsection", "whole_subsection"),
            ("whole_subsection", "span_within_subsection"),
        ):
            with self.subTest(prior=prior, current=current):
                old.match_scope = prior
                old.save()
                self.slot.match_scope = current
                self.slot.save()
                self.check("Legacy text.", "none", "Other")
                self.assertEqual(
                    detect_policy_language_status(
                        "Legacy", "Legacy text.", parent_heading="Step 2"
                    ),
                    ("matches_prior_version", old),
                )

    def test_historical_heading_is_not_an_alias(self):
        old = PolicyLanguageSlot.objects.create(
            slot_key="CHECK",
            name="Earlier heading",
            slot_type="fixed",
            is_current=False,
        )
        PolicyLanguageVariant.objects.create(slot=old, canonical_text="Old wording.")
        self.check(self.body, "possible_rename", old.name)
        self.check("Old wording.", "matches_prior_version", old.name)

    def test_prose(self):
        for change in (
            "**guide**.",
            "*guide*.",
            "<u>guide</u>.",
            "guide.\n\n",
            "guide.<br>",
        ):
            with self.subTest(change=change):
                self.check(self.body.replace("guide.", change), "intact")
        for before, after in (
            ("15.5%", "155%"),
            ("15.5%", "15.5"),
            ("May 1", "May 2"),
            ("2 CFR 25", "2 CFR 26"),
            ("the guide", "the<strong>guide</strong>"),
            ("guide.", "guide"),
            ("file", ""),
            ("file", "also file"),
        ):
            with self.subTest(after=after):
                self.check(self.body.replace(before, after), "may_be_altered")

    def test_links(self):
        url = "https://example.org/a"
        linked = self.body.replace("guide", f"[guide]({url})")
        self.check(linked, "may_be_altered")
        self.slot.link_policy = "optional"
        self.slot.save()
        self.check(linked, "intact")
        self.check(self.body, "intact")
        self.slot.link_policy = "required"
        self.slot.required_link_label = "guide"
        self.slot.save()
        self.check(linked, "may_be_altered")
        self.slot.approved_destination = url
        self.slot.save()
        self.check(linked, "intact")
        self.check(self.body, "may_be_altered")
        self.check(linked.replace(url, url + "b"), "may_be_altered")
        self.check(self.body.replace("Read", f"[Read]({url})"), "may_be_altered")

    def test_plain_text_cannot_verify_list_structure(self):
        self.slot.variants.update(canonical_text="First Second")
        for body in (
            "- First\n- Second",
            "1. First\n2. Second",
            "- Second\n- First",
            "- First\n    - Second",
        ):
            with self.subTest(body=body):
                self.check(body, "may_be_altered")


class SupersessionVersioningTests(TestCase):
    def test_two_current_rows_for_same_slot_key_violates_constraint(self):
        PolicyLanguageSlot.objects.create(
            slot_key="TEST-DUP", name="A", slot_type="fixed", template_version="v1"
        )
        with self.assertRaises(IntegrityError):
            PolicyLanguageSlot.objects.create(
                slot_key="TEST-DUP", name="B", slot_type="fixed", template_version="v2"
            )

    def test_matches_prior_version_returns_current_slot_not_stale_one(self):
        old = PolicyLanguageSlot.objects.create(
            slot_key="TEST-VERSIONED",
            name="Versioned Slot",
            slot_type="fixed",
            template_version="v1",
        )
        PolicyLanguageVariant.objects.create(
            slot=old, canonical_text="Old canonical text."
        )

        old.is_current = False
        old.save(update_fields=["is_current"])
        new = PolicyLanguageSlot.objects.create(
            slot_key="TEST-VERSIONED",
            name="Versioned Slot",
            slot_type="fixed",
            template_version="v2",
        )
        PolicyLanguageVariant.objects.create(
            slot=new, canonical_text="New canonical text."
        )
        old.superseded_by = new
        old.save(update_fields=["superseded_by"])

        status, slot = detect_policy_language_status(
            "Versioned Slot", "Old canonical text."
        )
        self.assertEqual(status, "matches_prior_version")
        # The current revision is returned, not the stale row that matched.
        self.assertEqual(slot, new)

    def test_span_scoped_prior_version_also_returns_current_slot(self):
        # Regression test: span-scoped slots must check all versions of a
        # slot_key together (current first), not one version in isolation -
        # otherwise a superseded row (always created before its replacement)
        # could out-race the current row and get returned instead.
        old = PolicyLanguageSlot.objects.create(
            slot_key="TEST-SPAN-VERSIONED",
            name="Span Versioned Slot",
            slot_type="fixed",
            match_scope="span_within_subsection",
            template_version="v1",
        )
        PolicyLanguageVariant.objects.create(
            slot=old, canonical_text="Old span fragment text."
        )
        old.is_current = False
        old.save(update_fields=["is_current"])
        new = PolicyLanguageSlot.objects.create(
            slot_key="TEST-SPAN-VERSIONED",
            name="Span Versioned Slot",
            slot_type="fixed",
            match_scope="span_within_subsection",
            template_version="v2",
        )
        PolicyLanguageVariant.objects.create(
            slot=new, canonical_text="New span fragment text."
        )
        old.superseded_by = new
        old.save(update_fields=["superseded_by"])

        status, slot = detect_policy_language_status(
            "Any Heading", "Intro. Old span fragment text. Outro."
        )
        self.assertEqual(status, "matches_prior_version")
        self.assertEqual(slot, new)

    def test_span_scoped_current_version_match_is_intact_not_stale_match(self):
        old = PolicyLanguageSlot.objects.create(
            slot_key="TEST-SPAN-CURRENT",
            name="Span Current Slot",
            slot_type="fixed",
            match_scope="span_within_subsection",
            template_version="v1",
        )
        PolicyLanguageVariant.objects.create(
            slot=old, canonical_text="Old span fragment text."
        )
        old.is_current = False
        old.save(update_fields=["is_current"])
        new = PolicyLanguageSlot.objects.create(
            slot_key="TEST-SPAN-CURRENT",
            name="Span Current Slot",
            slot_type="fixed",
            match_scope="span_within_subsection",
            template_version="v2",
        )
        PolicyLanguageVariant.objects.create(
            slot=new, canonical_text="New span fragment text."
        )
        old.superseded_by = new
        old.save(update_fields=["superseded_by"])

        status, slot = detect_policy_language_status(
            "Any Heading", "Intro. New span fragment text. Outro."
        )
        self.assertEqual(status, "intact")
        self.assertEqual(slot, new)

    def test_whole_subsection_aligns_by_any_versions_name_after_rename(self):
        # Regression test: a slot can be renamed across a supersession even
        # when its canonical text doesn't change. Alignment must check every
        # version's name, not just whichever version happens to be first in
        # the (unordered) candidate list - otherwise a subsection correctly
        # retitled to the new name fails to align at all and falls through
        # to "none", silently treating real canonical text as ordinary
        # content.
        old = PolicyLanguageSlot.objects.create(
            slot_key="TEST-RENAMED",
            name="Old Heading",
            slot_type="fixed",
            template_version="v1",
        )
        PolicyLanguageVariant.objects.create(slot=old, canonical_text="Canonical text.")
        old.is_current = False
        old.save(update_fields=["is_current"])
        new = PolicyLanguageSlot.objects.create(
            slot_key="TEST-RENAMED",
            name="New Heading",
            slot_type="fixed",
            template_version="v2",
        )
        PolicyLanguageVariant.objects.create(slot=new, canonical_text="Canonical text.")
        old.superseded_by = new
        old.save(update_fields=["superseded_by"])

        status, slot = detect_policy_language_status("New Heading", "Canonical text.")
        self.assertEqual(status, "intact")
        self.assertEqual(slot, new)


class MultipleSlotKeysShareNameTests(TestCase):
    """Two distinct slot_keys can legitimately share one real-world heading
    - e.g. two mutually-exclusive versions of a "Cost sharing" section.
    Alignment must try every slot_key matching that name, not just whichever
    happens to be first in dict iteration order."""

    @classmethod
    def setUpTestData(cls):
        cls.slot_a = PolicyLanguageSlot.objects.create(
            slot_key="TEST-SHARED-A",
            name="Cost sharing",
            slot_type="fixed",
            template_version="v1",
        )
        PolicyLanguageVariant.objects.create(
            slot=cls.slot_a,
            canonical_text="This program has no cost sharing requirement.",
        )

        cls.slot_b = PolicyLanguageSlot.objects.create(
            slot_key="TEST-SHARED-B",
            name="Cost sharing",
            slot_type="fixed",
            template_version="v1",
        )
        PolicyLanguageVariant.objects.create(
            slot=cls.slot_b,
            canonical_text="This program requires you to contribute 15%.",
        )

    def test_content_matching_second_slot_is_intact_not_altered(self):
        # A naive "stop at the first name match" loop would find TEST-SHARED-A
        # first (it doesn't match this content) and incorrectly report
        # may_be_altered instead of trying TEST-SHARED-B, which does match.
        status, slot = detect_policy_language_status(
            "Cost sharing", "This program requires you to contribute 15%."
        )
        self.assertEqual(status, "intact")
        self.assertEqual(slot, self.slot_b)

    def test_content_matching_first_slot_is_still_intact(self):
        status, slot = detect_policy_language_status(
            "Cost sharing", "This program has no cost sharing requirement."
        )
        self.assertEqual(status, "intact")
        self.assertEqual(slot, self.slot_a)

    def test_content_matching_neither_slot_is_may_be_altered(self):
        status, slot = detect_policy_language_status(
            "Cost sharing", "Some entirely different, unrecognized wording."
        )
        self.assertEqual(status, "may_be_altered")
        self.assertIsNone(slot)


class MissingRequiredSlotsTests(TestCase):
    def test_required_slot_with_no_matching_subsection_is_missing(self):
        required_slot = PolicyLanguageSlot.objects.create(
            slot_key="TEST-REQUIRED",
            name="Required Slot",
            slot_type="fixed",
            required=True,
            template_version="v1",
        )
        PolicyLanguageVariant.objects.create(
            slot=required_slot, canonical_text="Required text."
        )

        nofo = Nofo.objects.create(
            title="Missing slot test",
            short_name="missing-slot-test",
            number="TEST-MISSING-001",
            opdiv="TEST",
            group="bloom",
            status="draft",
        )
        section = Section.objects.create(
            nofo=nofo, name="Section", html_id="section", order=1
        )
        Subsection.objects.create(
            section=section, name="Something Else", tag="h4", body="Unrelated.", order=1
        )

        missing = get_missing_required_slots(nofo)
        self.assertIn(required_slot, missing)

    def test_matched_required_slot_is_not_missing(self):
        required_slot = PolicyLanguageSlot.objects.create(
            slot_key="TEST-REQUIRED-2",
            name="Required Slot 2",
            slot_type="fixed",
            required=True,
            template_version="v1",
        )
        PolicyLanguageVariant.objects.create(
            slot=required_slot, canonical_text="Required text."
        )

        nofo = Nofo.objects.create(
            title="Matched slot test",
            short_name="matched-slot-test",
            number="TEST-MATCHED-001",
            opdiv="TEST",
            group="bloom",
            status="draft",
        )
        section = Section.objects.create(
            nofo=nofo, name="Section", html_id="section", order=1
        )
        Subsection.objects.create(
            section=section,
            name="Required Slot 2",
            tag="h4",
            body="Required text.",
            order=1,
            policy_language_status="intact",
            policy_language_slot=required_slot,
        )

        missing = get_missing_required_slots(nofo)
        self.assertNotIn(required_slot, missing)


class PolicyLanguageExportNoteTests(TestCase):
    def test_intact_and_none_have_no_note(self):
        nofo = Nofo.objects.create(
            title="Note test",
            short_name="note-test",
            number="TEST-NOTE-001",
            opdiv="TEST",
            group="bloom",
            status="draft",
        )
        section = Section.objects.create(
            nofo=nofo, name="Section", html_id="section", order=1
        )
        intact_sub = Subsection.objects.create(
            section=section,
            name="A",
            tag="h4",
            body="x",
            order=1,
            policy_language_status="intact",
        )
        none_sub = Subsection.objects.create(
            section=section,
            name="B",
            tag="h4",
            body="y",
            order=2,
            policy_language_status="none",
        )
        self.assertIsNone(get_policy_language_export_note(intact_sub))
        self.assertIsNone(get_policy_language_export_note(none_sub))

    def test_routine_flag_note_for_non_prominent_slot(self):
        slot = PolicyLanguageSlot.objects.create(
            slot_key="TEST-ROUTINE",
            name="Routine Slot",
            slot_type="fixed",
            flag_prominently=False,
            template_version="v1",
        )
        nofo = Nofo.objects.create(
            title="Routine note test",
            short_name="routine-note-test",
            number="TEST-ROUTINE-001",
            opdiv="TEST",
            group="bloom",
            status="draft",
        )
        section = Section.objects.create(
            nofo=nofo, name="Section", html_id="section", order=1
        )
        sub = Subsection.objects.create(
            section=section,
            name="Routine Slot",
            tag="h4",
            body="altered",
            order=1,
            policy_language_status="may_be_altered",
            policy_language_slot=slot,
        )
        note = get_policy_language_export_note(sub)
        self.assertIn("Review:", note)
        self.assertNotIn("Priority review", note)
        self.assertIn("Routine Slot", note)

    def test_elevated_note_for_prominent_slot(self):
        slot = PolicyLanguageSlot.objects.create(
            slot_key="TEST-PROMINENT",
            name="Prominent Slot",
            slot_type="fixed_with_placeholders",
            flag_prominently=True,
            template_version="v1",
        )
        nofo = Nofo.objects.create(
            title="Elevated note test",
            short_name="elevated-note-test",
            number="TEST-ELEVATED-001",
            opdiv="TEST",
            group="bloom",
            status="draft",
        )
        section = Section.objects.create(
            nofo=nofo, name="Section", html_id="section", order=1
        )
        sub = Subsection.objects.create(
            section=section,
            name="Prominent Slot",
            tag="h4",
            body="altered",
            order=1,
            policy_language_status="may_be_altered",
            policy_language_slot=slot,
        )
        note = get_policy_language_export_note(sub)
        self.assertIn("Priority review", note)


class PolicyLanguageExportSummaryTests(TestCase):
    def test_summary_counts_flags_and_missing_slots(self):
        required_slot = PolicyLanguageSlot.objects.create(
            slot_key="TEST-SUMMARY-REQ",
            name="Required Summary Slot",
            slot_type="fixed",
            required=True,
            template_version="v1",
        )
        PolicyLanguageVariant.objects.create(slot=required_slot, canonical_text="text")

        matched_slot = PolicyLanguageSlot.objects.create(
            slot_key="TEST-SUMMARY-MATCHED",
            name="Matched Slot",
            slot_type="fixed",
            template_version="v1",
        )
        matched_slot.variants.create(canonical_text="x")

        nofo = Nofo.objects.create(
            title="Summary test",
            short_name="summary-test",
            number="TEST-SUMMARY-001",
            opdiv="TEST",
            group="bloom",
            status="draft",
        )
        section = Section.objects.create(
            nofo=nofo, name="Section", html_id="section", order=1
        )
        Subsection.objects.create(
            section=section,
            name="Intact",
            tag="h4",
            body="x",
            order=1,
            policy_language_status="intact",
            policy_language_slot=matched_slot,
        )
        flagged_sub = Subsection.objects.create(
            section=section,
            name="Flagged",
            tag="h4",
            body="y",
            order=2,
            policy_language_status="may_be_altered",
            policy_language_slot=matched_slot,
        )
        Subsection.objects.create(
            section=section,
            name="Ordinary",
            tag="h4",
            body="z",
            order=3,
            policy_language_status="none",
        )

        summary = get_policy_language_export_summary(nofo)
        self.assertEqual(summary["stripped_count"], 1)
        self.assertEqual(summary["flagged"], [flagged_sub])
        self.assertIn(required_slot, summary["missing_slots"])


SAMPLE_SLOTS = [
    {
        "slot_key": "TEST-SAMPLE-001",
        "name": "Sample Slot One",
        "slot_type": "fixed",
        "required": True,
        "flag_prominently": False,
        "variants": [{"canonical_text": "Sample canonical text for slot one."}],
    },
    {
        "slot_key": "TEST-SAMPLE-002",
        "name": "Sample Slot Two",
        "slot_type": "fixed",
        "required": False,
        "flag_prominently": False,
        "variants": [{"canonical_text": "Sample canonical text for slot two."}],
    },
]


@patch("nofos.management.commands.ingest_canonical_policy_language.SLOTS", SAMPLE_SLOTS)
@patch(
    "nofos.management.commands.ingest_canonical_policy_language.TEMPLATE_VERSION",
    "TEST-SAMPLE-V1",
)
class IngestCanonicalPolicyLanguageCommandTests(TestCase):
    """Exercises the ingest command's own behavior (creation, idempotency,
    dry-run, supersession, in-place version updates) against a small
    synthetic sample data set - never the real production canonical text -
    so this test suite carries no dependency on what the (separately
    published, possibly still-empty) canonical data module contains."""

    def test_first_run_creates_all_slots(self):
        call_command("ingest_canonical_policy_language")
        self.assertEqual(
            PolicyLanguageSlot.objects.filter(is_current=True).count(),
            len(SAMPLE_SLOTS),
        )

    def test_rerun_is_idempotent(self):
        call_command("ingest_canonical_policy_language")
        count_after_first = PolicyLanguageSlot.objects.count()

        call_command("ingest_canonical_policy_language")
        self.assertEqual(PolicyLanguageSlot.objects.count(), count_after_first)

    def test_dry_run_writes_nothing(self):
        call_command("ingest_canonical_policy_language", "--dry-run")
        self.assertEqual(PolicyLanguageSlot.objects.count(), 0)

    def test_revised_data_supersedes_rather_than_edits_in_place(self):
        call_command("ingest_canonical_policy_language")
        original = PolicyLanguageSlot.objects.get(
            slot_key="TEST-SAMPLE-001", is_current=True
        )
        original_id = original.id

        revised_slots = [
            {
                "slot_key": "TEST-SAMPLE-001",
                "name": original.name,
                "slot_type": "fixed",
                "required": True,
                "flag_prominently": False,
                "variants": [
                    {"canonical_text": "A deliberately revised version of the text."}
                ],
            }
        ]

        with patch(
            "nofos.management.commands.ingest_canonical_policy_language.SLOTS",
            revised_slots,
        ), patch(
            "nofos.management.commands.ingest_canonical_policy_language.TEMPLATE_VERSION",
            "TEST-REVISED",
        ):
            call_command("ingest_canonical_policy_language")

        original.refresh_from_db()
        self.assertFalse(original.is_current)
        self.assertIsNotNone(original.superseded_by_id)

        new_current = PolicyLanguageSlot.objects.get(
            slot_key="TEST-SAMPLE-001", is_current=True
        )
        self.assertNotEqual(new_current.id, original_id)
        self.assertEqual(new_current.id, original.superseded_by_id)
        self.assertEqual(
            new_current.variants.first().canonical_text,
            "A deliberately revised version of the text.",
        )

    def test_version_only_change_updates_in_place_without_superseding(self):
        call_command("ingest_canonical_policy_language")
        original = PolicyLanguageSlot.objects.get(
            slot_key="TEST-SAMPLE-001", is_current=True
        )
        original_id = original.id
        original_variant_id = original.variants.first().id

        same_slots = [
            {
                "slot_key": "TEST-SAMPLE-001",
                "name": original.name,
                "slot_type": original.slot_type,
                "required": original.required,
                "flag_prominently": original.flag_prominently,
                "variants": [
                    {"canonical_text": original.variants.first().canonical_text}
                ],
            }
        ]

        with patch(
            "nofos.management.commands.ingest_canonical_policy_language.SLOTS",
            same_slots,
        ), patch(
            "nofos.management.commands.ingest_canonical_policy_language.TEMPLATE_VERSION",
            "TEST-NEW-VERSION-LABEL",
        ):
            call_command("ingest_canonical_policy_language")

        original.refresh_from_db()
        self.assertTrue(original.is_current)
        self.assertIsNone(original.superseded_by_id)
        self.assertEqual(original.id, original_id)
        self.assertEqual(original.template_version, "TEST-NEW-VERSION-LABEL")
        self.assertEqual(original.variants.first().id, original_variant_id)
        self.assertEqual(
            PolicyLanguageSlot.objects.filter(slot_key="TEST-SAMPLE-001").count(), 1
        )


SAMPLE_DEMO_SLOTS = [
    {
        "slot_key": "TEST-DEMO-001",
        "name": "Test Demo Slot One",
        "slot_type": "fixed",
        "required": False,
        "flag_prominently": False,
        "variants": [{"canonical_text": "Test demo canonical text one."}],
    },
]

SAMPLE_VERSIONED_PAIR = {
    "slot_key": "TEST-DEMO-VERSIONED",
    "name": "Test Demo Versioned Slot",
    "slot_type": "fixed",
    "required": False,
    "flag_prominently": False,
    "old_template_version": "TEST-DEMO-V0",
    "old_canonical_text": "Old test demo canonical text.",
    "new_canonical_text": "New test demo canonical text.",
}


@patch(
    "nofos.management.commands.seed_demo_policy_language_slots.SLOTS",
    SAMPLE_DEMO_SLOTS,
)
@patch(
    "nofos.management.commands.seed_demo_policy_language_slots.TEMPLATE_VERSION",
    "TEST-DEMO-V1",
)
@patch(
    "nofos.management.commands.seed_demo_policy_language_slots.VERSIONED_PAIR",
    SAMPLE_VERSIONED_PAIR,
)
class SeedDemoPolicyLanguageSlotsCommandTests(TestCase):
    """Exercises the demo-seed command's own mechanics (creation, the
    versioned-pair path, idempotency, dry-run) against a small synthetic
    sample data set, not the real fictional DEMO-* fixture content, so this
    suite doesn't churn if the demo copy's wording changes."""

    def test_first_run_creates_slots_and_versioned_pair(self):
        call_command("seed_demo_policy_language_slots")

        self.assertEqual(
            PolicyLanguageSlot.objects.filter(
                slot_key="TEST-DEMO-001", is_current=True
            ).count(),
            1,
        )

        old = PolicyLanguageSlot.objects.get(
            slot_key="TEST-DEMO-VERSIONED", is_current=False
        )
        current = PolicyLanguageSlot.objects.get(
            slot_key="TEST-DEMO-VERSIONED", is_current=True
        )
        self.assertEqual(old.superseded_by_id, current.id)
        self.assertEqual(
            old.variants.first().canonical_text, "Old test demo canonical text."
        )
        self.assertEqual(
            current.variants.first().canonical_text, "New test demo canonical text."
        )

    def test_rerun_is_idempotent(self):
        call_command("seed_demo_policy_language_slots")
        count_after_first = PolicyLanguageSlot.objects.count()

        call_command("seed_demo_policy_language_slots")
        self.assertEqual(PolicyLanguageSlot.objects.count(), count_after_first)

    def test_dry_run_writes_nothing(self):
        call_command("seed_demo_policy_language_slots", "--dry-run")
        self.assertEqual(PolicyLanguageSlot.objects.count(), 0)


@patch(
    "nofos.management.commands.seed_demo_policy_language_slots.SLOTS",
    SAMPLE_DEMO_SLOTS,
)
@patch(
    "nofos.management.commands.seed_demo_policy_language_slots.TEMPLATE_VERSION",
    "TEST-DEMO-V1",
)
@patch(
    "nofos.management.commands.seed_demo_policy_language_slots.VERSIONED_PAIR",
    SAMPLE_VERSIONED_PAIR,
)
class SeedDemoPolicyLanguageSlotsAdminButtonTests(TestCase):
    """Exercises the 'Seed demo policy-language slots' changelist button - a
    dedicated view rather than a Django admin bulk action, since a bulk
    action can't run without an existing row selected, which is exactly the
    state this table starts in (see test_button_works_on_empty_table)."""

    def setUp(self):
        self.admin_user = BloomUser.objects.create_user(
            email="policy-admin-test@example.com",
            password="testpass123",
            group="bloom",
            is_staff=True,
            is_superuser=True,
            force_password_reset=False,
        )
        self.client.force_login(self.admin_user)
        self.seed_url = reverse("admin:nofos_policylanguageslot_seed_demo")

    def test_button_works_on_empty_table(self):
        self.assertEqual(PolicyLanguageSlot.objects.count(), 0)

        response = self.client.post(self.seed_url, follow=True)

        self.assertEqual(response.status_code, 200)
        self.assertTrue(
            PolicyLanguageSlot.objects.filter(
                slot_key="TEST-DEMO-001", is_current=True
            ).exists()
        )
        self.assertTrue(
            PolicyLanguageSlot.objects.filter(
                slot_key="TEST-DEMO-VERSIONED", is_current=True
            ).exists()
        )

    def test_changelist_shows_button_on_empty_table(self):
        changelist_url = reverse("admin:nofos_policylanguageslot_changelist")
        response = self.client.get(changelist_url)
        self.assertContains(response, self.seed_url)

    def test_get_is_rejected(self):
        response = self.client.get(self.seed_url)
        self.assertEqual(response.status_code, 405)
        self.assertEqual(PolicyLanguageSlot.objects.count(), 0)

    def test_anonymous_user_is_redirected_to_login(self):
        self.client.logout()
        response = self.client.post(self.seed_url)
        self.assertEqual(response.status_code, 302)
        self.assertEqual(PolicyLanguageSlot.objects.count(), 0)

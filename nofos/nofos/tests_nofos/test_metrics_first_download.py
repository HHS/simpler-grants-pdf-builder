"""Time to first PDF from import to the first Download PDF (#1448)."""

import json
from datetime import datetime
from io import StringIO
from unittest import mock

from django.contrib.auth.models import Permission
from django.contrib.contenttypes.models import ContentType
from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone
from easyaudit.models import CRUDEvent
from freezegun import freeze_time
from users.models import BloomUser

from nofos.management.commands.backfill_metrics_first_download import Command
from nofos.metrics import (
    month_boundaries,
    time_to_first_download_by_month,
    time_to_first_live_pdf_by_month,
)
from nofos.models import MetricsNofo, Nofo


class FirstDownloadTests(TestCase):
    def setUp(self):
        self.months = month_boundaries(timezone.make_aware(datetime(2026, 9, 1)), 3)
        self.user = BloomUser.objects.create_user(
            email="designer@example.com", password=None, group="cdc"
        )
        with freeze_time("2026-09-10 12:00:00"):
            self.nofo = self.make_nofo("CDC-001")
            self.event(self.nofo, {"action": "nofo_import"})

    def make_nofo(self, number, group="cdc"):
        return Nofo.objects.create(
            title=f"Synthetic {number}", number=number, opdiv="CDC", group=group
        )

    def event(self, nofo, fields, user=None):
        return CRUDEvent.objects.create(
            content_type=ContentType.objects.get_for_model(Nofo),
            object_id=str(nofo.pk),
            event_type=CRUDEvent.UPDATE,
            user=user or self.user,
            changed_fields=json.dumps(fields),
        )

    def print_event(self, nofo, print_mode="live", mode=None, user=None):
        fields = {"action": "nofo_print", "print_mode": [print_mode]}
        if mode:
            fields["mode"] = [mode]
        return self.event(nofo, fields, user=user)

    def internal_user(self, group="bloom"):
        return BloomUser.objects.create_user(
            email=f"{group}@example.com", password=None, group=group
        )

    def fact(self, nofo=None):
        return MetricsNofo.objects.get(pk=(nofo or self.nofo).pk)

    # --- Live capture ----------------------------------------------------------

    def test_import_event_sets_imported_at(self):
        self.assertEqual(
            self.fact().imported_at,
            timezone.make_aware(datetime(2026, 9, 10, 12)),
        )

    def test_live_preview_never_sets_the_download_time(self):
        with freeze_time("2026-09-11 12:00:00"):
            self.print_event(self.nofo, "live", "inline")
        fact = self.fact()
        # The old measure still counts it; the new one doesn't.
        self.assertIsNotNone(fact.first_live_at)
        self.assertIsNone(fact.first_download_at)
        self.assertEqual(
            time_to_first_download_by_month(self.months), [None, None, None]
        )
        self.assertEqual(
            time_to_first_live_pdf_by_month(self.months), [24.0, None, None]
        )

    def test_download_sets_the_end_point(self):
        with freeze_time("2026-09-11 12:00:00"):
            self.print_event(self.nofo, "live", "inline")
        with freeze_time("2026-09-13 12:00:00"):
            self.print_event(self.nofo, "live", "attachment")
        self.assertEqual(
            time_to_first_download_by_month(self.months), [72.0, None, None]
        )

    def test_test_prints_never_count(self):
        with freeze_time("2026-09-11 12:00:00"):
            self.print_event(self.nofo, "test", "attachment")
            self.print_event(self.nofo, "test", "inline")
        self.assertIsNone(self.fact().first_download_at)

    def test_live_print_without_a_recorded_mode_counts_as_a_download(self):
        with freeze_time("2026-09-12 12:00:00"):
            self.print_event(self.nofo, "live")
        self.assertEqual(
            time_to_first_download_by_month(self.months), [48.0, None, None]
        )

    def test_earliest_download_is_kept_when_events_arrive_out_of_order(self):
        with freeze_time("2026-10-10 12:00:00"):
            self.print_event(self.nofo, "live", "attachment")
        with freeze_time("2026-09-12 12:00:00"):
            self.print_event(self.nofo, "live", "attachment")
        with freeze_time("2026-11-01"):
            self.print_event(self.nofo, "live", "attachment")
        self.assertEqual(
            self.fact().first_download_at,
            timezone.make_aware(datetime(2026, 9, 12, 12)),
        )

    def test_bloomworks_and_staging_downloads_are_not_the_end_point(self):
        with freeze_time("2026-09-11 12:00:00"):
            self.print_event(self.nofo, "live", "attachment", self.internal_user())
        with freeze_time("2026-09-12 12:00:00"):
            self.print_event(
                self.nofo, "live", "attachment", self.internal_user("staging")
            )
        self.assertIsNone(self.fact().first_download_at)
        with freeze_time("2026-09-13 12:00:00"):
            self.print_event(self.nofo, "live", "attachment")
        self.assertEqual(
            time_to_first_download_by_month(self.months), [72.0, None, None]
        )

    def test_reimport_does_not_move_the_start(self):
        with freeze_time("2026-09-20"):
            self.event(self.nofo, {"action": "nofo_reimport"})
            self.event(self.nofo, {"action": "nofo_import"})
        self.assertEqual(
            self.fact().imported_at,
            timezone.make_aware(datetime(2026, 9, 10, 12)),
        )

    def test_copies_are_left_out(self):
        with freeze_time("2026-09-15 12:00:00"):
            copy = self.make_nofo("CDC-001 (copy)")
        with freeze_time("2026-09-16 12:00:00"):
            self.print_event(copy, "live", "attachment")
        self.assertIsNone(self.fact(copy).imported_at)
        self.assertEqual(
            time_to_first_download_by_month(self.months), [None, None, None]
        )
        # The old measure counted the copy.
        self.assertEqual(
            time_to_first_live_pdf_by_month(self.months), [24.0, None, None]
        )

    def test_cohort_is_the_import_month_and_follows_the_opdiv_filter(self):
        with freeze_time("2026-10-01 12:00:00"):
            hrsa = self.make_nofo("HRSA-001", group="hrsa")
            self.event(hrsa, {"action": "nofo_import"})
        with freeze_time("2026-10-03 12:00:00"):
            self.print_event(hrsa, "live", "attachment")
            self.print_event(self.nofo, "live", "attachment")
        self.assertEqual(
            time_to_first_download_by_month(self.months), [552.0, 48.0, None]
        )
        self.assertEqual(
            time_to_first_download_by_month(self.months, "hrsa"), [None, 48.0, None]
        )
        self.assertEqual(
            time_to_first_download_by_month(self.months, "cdc"), [552.0, None, None]
        )

    def test_excluded_groups_stay_excluded(self):
        with freeze_time("2026-09-15 12:00:00"):
            internal = self.make_nofo("BLOOM-001", group="bloom")
            self.event(internal, {"action": "nofo_import"})
        with freeze_time("2026-09-16 12:00:00"):
            self.print_event(internal, "live", "attachment")
        self.assertEqual(
            time_to_first_download_by_month(self.months), [None, None, None]
        )

    @freeze_time("2026-09-30 12:00:00")
    def test_metrics_command_prints_both_measures(self):
        with freeze_time("2026-09-11 12:00:00"):
            self.print_event(self.nofo, "live", "inline")
        with freeze_time("2026-09-13 12:00:00"):
            self.print_event(self.nofo, "live", "attachment")
        out = StringIO()
        call_command("builder_metrics", "--since", "2026-09", stdout=out)
        header, row = out.getvalue().splitlines()[:2]
        columns = dict(zip(header.split("\t"), row.split("\t")))
        self.assertEqual(columns["median_hours_to_live_pdf"], "24.0")
        self.assertEqual(columns["median_hours_to_first_download"], "72.0")

    # --- Backfill --------------------------------------------------------------

    def run_backfill(self, *args):
        out = StringIO()
        call_command("backfill_metrics_first_download", *args, stdout=out)
        return out.getvalue()

    def clear_facts(self):
        MetricsNofo.objects.update(imported_at=None, first_download_at=None)

    def test_backfill_fills_history_and_reports_what_it_used(self):
        with freeze_time("2026-09-11 12:00:00"):
            self.print_event(self.nofo, "live", "inline")
        with freeze_time("2026-09-12 12:00:00"):
            self.print_event(self.nofo, "live")
        self.clear_facts()

        output = self.run_backfill()

        fact = self.fact()
        self.assertEqual(
            fact.imported_at, timezone.make_aware(datetime(2026, 9, 10, 12))
        )
        self.assertEqual(
            fact.first_download_at, timezone.make_aware(datetime(2026, 9, 12, 12))
        )
        self.assertIn(
            "live prints with no recorded mode, counted as downloads: 1", output
        )
        self.assertIn("live Preview PDFs, not counted: 1", output)
        self.assertIn("Updated first_download_at on 1 NOFOs", output)

    def test_backfill_dry_run_writes_nothing(self):
        with freeze_time("2026-09-12 12:00:00"):
            self.print_event(self.nofo, "live", "attachment")
        self.clear_facts()

        output = self.run_backfill("--dry-run")

        self.assertIn("Would update imported_at on 1 NOFOs", output)
        self.assertIn("Would update first_download_at on 1 NOFOs", output)
        fact = self.fact()
        self.assertIsNone(fact.imported_at)
        self.assertIsNone(fact.first_download_at)

    def test_backfill_since_uses_the_true_earliest_import_for_the_cohort(self):
        with freeze_time("2026-08-10 12:00:00"):
            old = self.make_nofo("CDC-OLD")
            self.event(old, {"action": "nofo_import"})
        with freeze_time("2026-08-12 12:00:00"):
            self.print_event(old, "live", "attachment")
        with freeze_time("2026-09-11 12:00:00"):
            self.event(old, {"action": "nofo_import"})
        with freeze_time("2026-09-12 12:00:00"):
            self.print_event(old, "live", "attachment")
            self.print_event(self.nofo, "live", "attachment")
        self.clear_facts()

        self.run_backfill("--since", "2026-09-01")

        self.assertIsNone(self.fact(old).imported_at)
        self.assertIsNone(self.fact(old).first_download_at)
        self.assertEqual(
            self.fact().imported_at, timezone.make_aware(datetime(2026, 9, 10, 12))
        )
        self.assertEqual(
            self.fact().first_download_at,
            timezone.make_aware(datetime(2026, 9, 12, 12)),
        )

    def test_backfill_is_idempotent_and_only_moves_times_earlier(self):
        with freeze_time("2026-09-12 12:00:00"):
            self.print_event(self.nofo, "live", "attachment")
        earlier = timezone.make_aware(datetime(2026, 9, 11, 9))
        MetricsNofo.objects.filter(pk=self.nofo.pk).update(first_download_at=earlier)

        first = self.run_backfill()
        second = self.run_backfill()

        self.assertEqual(self.fact().first_download_at, earlier)
        self.assertIn("Updated first_download_at on 0 NOFOs", first)
        self.assertIn("Updated imported_at on 0 NOFOs", second)

    def bloom_download_stored_as_first(self):
        """History from before Bloomworks downloads were excluded."""
        with freeze_time("2026-09-11 12:00:00"):
            self.print_event(self.nofo, "live", "attachment", self.internal_user())
        bloom_time = timezone.make_aware(datetime(2026, 9, 11, 12))
        MetricsNofo.objects.filter(pk=self.nofo.pk).update(first_download_at=bloom_time)
        return bloom_time

    def test_backfill_skips_bloomworks_downloads(self):
        with freeze_time("2026-09-11 12:00:00"):
            self.print_event(self.nofo, "live", "attachment", self.internal_user())
        with freeze_time("2026-09-12 12:00:00"):
            self.print_event(self.nofo, "live", "attachment")
        self.clear_facts()

        output = self.run_backfill()

        self.assertEqual(
            self.fact().first_download_at,
            timezone.make_aware(datetime(2026, 9, 12, 12)),
        )
        self.assertIn(
            "downloads by Bloomworks or staging accounts, not counted: 1", output
        )

    def test_backfill_replaces_a_stored_bloomworks_first_download(self):
        self.bloom_download_stored_as_first()
        with freeze_time("2026-09-12 12:00:00"):
            self.print_event(self.nofo, "live", "attachment")

        output = self.run_backfill()

        fact = self.fact()
        eligible = timezone.make_aware(datetime(2026, 9, 12, 12))
        self.assertEqual(fact.first_download_at, eligible)
        # Recorded editing time was recalculated for the new window.
        self.assertEqual(fact.totals_until, eligible)
        self.assertIn("Replaced a Bloomworks or staging first download on 1", output)
        self.assertIn(
            "Replaced a Bloomworks or staging first download on 0",
            self.run_backfill(),
        )

    def test_backfill_clears_a_bloomworks_first_download_with_no_eligible_one(self):
        bloom_time = self.bloom_download_stored_as_first()
        MetricsNofo.objects.filter(pk=self.nofo.pk).update(
            staff_seconds=600,
            totals_from=self.fact().imported_at,
            totals_until=bloom_time,
            active_method="saves-v1",
        )

        dry = self.run_backfill("--dry-run")
        self.assertIn("Would replace a Bloomworks or staging first download on 1", dry)
        self.assertEqual(self.fact().first_download_at, bloom_time)

        self.run_backfill()

        fact = self.fact()
        self.assertIsNone(fact.first_download_at)
        self.assertIsNone(fact.staff_seconds)
        self.assertIsNone(fact.totals_until)
        self.assertEqual(fact.active_method, "")

    def test_backfill_uses_an_eligible_download_recorded_after_its_scan(self):
        """A download committed between the scan and the correction is kept."""
        self.bloom_download_stored_as_first()
        original = Command.replace_excluded_download

        def download_lands_first(command, fact, excluded_time):
            with freeze_time("2026-09-14 12:00:00"):
                self.print_event(self.nofo, "live", "attachment")
            # Live capture kept the earlier, excluded time.
            self.assertEqual(self.fact().first_download_at, excluded_time)
            return original(command, fact, excluded_time)

        with mock.patch.object(
            Command, "replace_excluded_download", download_lands_first
        ):
            output = self.run_backfill()

        self.assertIn("Replaced a Bloomworks or staging first download on 1", output)
        self.assertEqual(
            self.fact().first_download_at,
            timezone.make_aware(datetime(2026, 9, 14, 12)),
        )

    def test_backfill_commits_each_nofo_on_its_own(self):
        """Row locks end with each NOFO's transaction, not with the whole run.

        A failure on a later NOFO leaves earlier corrections committed, which is
        only true when each NOFO has its own transaction.
        """
        bloom = self.internal_user()
        nofos = [self.nofo]
        with freeze_time("2026-09-10 13:00:00"):
            nofos.append(self.make_nofo("CDC-002"))
            self.event(nofos[1], {"action": "nofo_import"})
        bloom_time = timezone.make_aware(datetime(2026, 9, 11, 12))
        with freeze_time(bloom_time):
            for nofo in nofos:
                self.print_event(nofo, "live", "attachment", bloom)
        MetricsNofo.objects.update(first_download_at=bloom_time)
        original = Command.replace_excluded_download
        calls = []

        def fail_on_second(command, fact, excluded_time):
            calls.append(fact.pk)
            original(command, fact, excluded_time)
            if len(calls) == 2:
                raise RuntimeError("interrupted")

        with mock.patch.object(Command, "replace_excluded_download", fail_on_second):
            with self.assertRaises(RuntimeError):
                self.run_backfill()

        first, second = calls
        self.assertIsNone(self.fact(Nofo(pk=first)).first_download_at)
        self.assertEqual(self.fact(Nofo(pk=second)).first_download_at, bloom_time)

    def test_backfill_keeps_a_stored_time_that_is_not_a_bloomworks_download(self):
        with freeze_time("2026-09-11 12:00:00"):
            self.print_event(self.nofo, "live", "attachment", self.internal_user())
        with freeze_time("2026-09-12 12:00:00"):
            self.print_event(self.nofo, "live", "attachment")
        # Captured from an audit event that has since been deleted.
        earlier = timezone.make_aware(datetime(2026, 9, 10, 18))
        MetricsNofo.objects.filter(pk=self.nofo.pk).update(first_download_at=earlier)

        self.run_backfill()

        self.assertEqual(self.fact().first_download_at, earlier)

    def test_backfill_skips_malformed_payloads(self):
        for payload in ("null", "[]", "bad-json nofo_print"):
            CRUDEvent.objects.create(
                content_type=ContentType.objects.get_for_model(Nofo),
                object_id=str(self.nofo.pk),
                event_type=CRUDEvent.UPDATE,
                changed_fields=payload,
            )
        self.run_backfill()
        self.assertIsNone(self.fact().first_download_at)


class FirstDownloadDashboardTests(TestCase):
    def setUp(self):
        self.viewer = BloomUser.objects.create_user(
            email="viewer@example.com",
            password="testpass123",
            group="bloom",
            force_password_reset=False,
        )
        self.viewer.user_permissions.add(
            Permission.objects.get(codename="view_builder_metrics")
        )
        self.client.force_login(self.viewer)

    def test_card_uses_the_download_end_point(self):
        response = self.client.get(reverse("nofos:builder_metrics"))
        self.assertContains(response, "Import → first PDF download: elapsed time")
        self.assertContains(response, "first time someone selects Download PDF")
        self.assertContains(response, "Preview PDFs and copies of NOFOs don")
        self.assertContains(
            response, "neither do downloads by internal and staging accounts"
        )
        self.assertNotContains(response, "Import → first live PDF")

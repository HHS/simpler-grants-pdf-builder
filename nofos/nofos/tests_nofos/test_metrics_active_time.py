"""Recorded editing time from import to the first Download PDF (#1448)."""

import json
from datetime import datetime, timedelta
from io import StringIO
from unittest.mock import patch

from constance.test import override_config
from django.contrib.auth.models import Permission
from django.contrib.contenttypes.models import ContentType
from django.core import serializers
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import SimpleTestCase, TestCase
from django.urls import reverse
from django.utils import timezone
from easyaudit.models import CRUDEvent
from freezegun import freeze_time
from users.models import BloomUser

from nofos import metrics_active_time as active
from nofos.metrics import month_boundaries, recorded_editing_time_by_month
from nofos.models import DocumentAuditEvent, MetricsNofo, Nofo, Section, Subsection


def at(day, hour, minute=0):
    return timezone.make_aware(datetime(2026, 9, day, hour)) + timedelta(minutes=minute)


class EstimatorTests(SimpleTestCase):
    start, end = at(1, 9), at(1, 17)

    def test_single_save_gets_the_lead_in(self):
        result = active.estimate([("a", at(1, 10))], self.start, self.end)
        self.assertEqual(result["staff_seconds"], 300)

    def test_close_saves_join_and_long_gaps_break(self):
        saves = [("a", at(1, 10)), ("a", at(1, 10, 10)), ("a", at(1, 11))]
        result = active.estimate(saves, self.start, self.end)
        # 5 min lead-in + 10 min joined + 5 min lead-in after a 50-minute gap.
        self.assertEqual(result["staff_seconds"], 20 * 60)
        self.assertEqual(result["gap_uncertain_seconds"], 50 * 60)
        self.assertEqual(result["gap_total_seconds"], 60 * 60)

    def test_lead_in_is_clamped_to_the_window(self):
        result = active.estimate([("a", at(1, 9, 2))], self.start, self.end)
        self.assertEqual(result["staff_seconds"], 120)

    def test_staff_time_adds_people_and_team_time_counts_overlap_once(self):
        saves = [(person, at(1, 10, m)) for person in "ab" for m in range(0, 61, 10)]
        result = active.estimate(saves, self.start, self.end)
        self.assertEqual(result["contributors"], 2)
        self.assertEqual(result["team_seconds"], 65 * 60)
        self.assertEqual(result["staff_seconds"], 2 * 65 * 60)
        self.assertEqual(active.invariant_failures(result, self.start, self.end), [])

    def test_invariant_failures_catch_team_time_beyond_elapsed(self):
        saves = [("a", at(1, 9, m)) for m in range(0, 31, 5)]
        result = active.estimate(saves, at(1, 9), at(1, 9, 30))
        self.assertEqual(active.invariant_failures(result, at(1, 9), at(1, 9, 30)), [])
        result["team_seconds"] = 3600
        self.assertIn(
            "team time exceeds elapsed time",
            active.invariant_failures(result, at(1, 9), at(1, 9, 30)),
        )


class ActiveTimeTestCase(TestCase):
    """Fixtures only. Saves count from import up to, not including, the download."""

    def setUp(self):
        self.designer = self.user("designer@example.com", "cdc")
        self.nofo, self.sub = self.make_nofo("CDC-001", self.designer, at(1, 9))

    def user(self, email, group):
        return BloomUser.objects.create_user(email=email, password=None, group=group)

    def record(self, user, obj, when, fields):
        # Live recalculation runs after the transaction commits; a test's
        # transaction never commits, so run those callbacks here.
        with freeze_time(when), self.captureOnCommitCallbacks(execute=True):
            CRUDEvent.objects.create(
                event_type=CRUDEvent.UPDATE,
                object_id=str(obj.pk),
                content_type=ContentType.objects.get_for_model(obj),
                object_repr=str(obj),
                object_json_repr=serializers.serialize("json", [obj]),
                changed_fields=json.dumps(fields),
                user=user,
                user_pk_as_string=str(user.pk),
            )

    def make_nofo(self, number, importer, when, group="cdc", imported=True):
        with freeze_time(when):
            nofo = Nofo.objects.create(
                title=f"Synthetic {number}", number=number, opdiv="CDC", group=group
            )
            section = Section.objects.create(nofo=nofo, name="Section", order=1)
            sub = Subsection.objects.create(
                section=section, name="Body", body="Text", order=1, tag="h2"
            )
        if imported:
            self.record(importer, nofo, when, {"action": "nofo_import"})
        return nofo, sub

    def edit(self, user, sub, *times):
        for when in times:
            self.record(user, sub, when, {"body": ["old", "new"]})

    def download(self, user, nofo, when, mode="attachment"):
        self.record(
            user,
            nofo,
            when,
            {"action": "nofo_print", "print_mode": ["live"], "mode": [mode]},
        )

    def fact(self, nofo=None):
        return MetricsNofo.objects.get(pk=(nofo or self.nofo).pk)

    def backfill(self, *args):
        out = StringIO()
        call_command("backfill_active_time", *args, stdout=out)
        return out.getvalue()


class ActiveTimeCaptureTests(ActiveTimeTestCase):
    # --- Live capture ----------------------------------------------------------

    def test_first_download_fills_the_totals(self):
        self.edit(self.designer, self.sub, at(1, 9, 10), at(1, 9, 20), at(1, 9, 30))
        self.download(self.designer, self.nofo, at(1, 9, 31))
        fact = self.fact()
        # Import at 9:00 and saves joined to 9:30; the download click isn't counted.
        self.assertEqual(fact.staff_seconds, 30 * 60)
        self.assertEqual(fact.team_seconds, 30 * 60)
        self.assertEqual(fact.contributors, 1)
        self.assertEqual(fact.active_method, active.METHOD)
        self.assertGreater(fact.source_events, 0)

    def test_live_preview_doesnt_fill_totals(self):
        self.edit(self.designer, self.sub, at(1, 9, 10))
        self.download(self.designer, self.nofo, at(1, 9, 31), mode="inline")
        self.assertIsNone(self.fact().staff_seconds)

    def test_bloomworks_saves_are_excluded(self):
        helper = self.user("helper@example.com", "bloom")
        self.edit(helper, self.sub, at(1, 10), at(1, 10, 10))
        self.download(self.designer, self.nofo, at(1, 11))
        fact = self.fact()
        # Only the importer counts; an import at the window's start adds no time.
        self.assertEqual(fact.contributors, 1)
        self.assertEqual(fact.staff_seconds, 0)

    def test_earlier_download_recalculates_the_shorter_window(self):
        self.edit(self.designer, self.sub, *[at(1, 9, m) for m in range(5, 56, 5)])
        self.download(self.designer, self.nofo, at(1, 10))
        self.assertEqual(self.fact().staff_seconds, 55 * 60)
        # An older download recorded later (for example by a backfill).
        self.download(self.designer, self.nofo, at(1, 9, 30))
        fact = self.fact()
        self.assertEqual(fact.first_download_at, at(1, 9, 30))
        self.assertEqual(fact.staff_seconds, 25 * 60)
        self.assertLessEqual(fact.team_seconds, 30 * 60)
        self.assertIn(
            "Missed triggers (updated; expected 0 after live capture): 0",
            self.backfill(),
        )

    def test_later_group_moves_dont_change_earlier_months(self):
        self.edit(self.designer, self.sub, at(1, 9, 10))
        self.download(self.designer, self.nofo, at(1, 9, 20))
        before = self.fact().staff_seconds
        self.designer.group = "bloom"
        self.designer.save()
        self.backfill()
        self.assertEqual(self.fact().staff_seconds, before)

    def test_same_month_group_change_updates_downloaded_nofo(self):
        mover = self.user("mover@example.com", "bloom")
        self.edit(mover, self.sub, at(2, 10), at(2, 10, 10))
        self.download(self.designer, self.nofo, at(2, 11))
        self.assertEqual(self.fact().contributors, 1)
        mover.group = "cdc"
        mover.save()
        other, other_sub = self.make_nofo("CDC-002", self.designer, at(3, 9))
        self.edit(mover, other_sub, at(3, 10))
        # The mover's first eligible activity this month counts their earlier saves.
        self.assertEqual(self.fact().contributors, 2)
        self.assertIn(
            "Missed triggers (updated; expected 0 after live capture): 0",
            self.backfill(),
        )

    def test_late_save_made_before_the_download_is_counted(self):
        self.edit(self.designer, self.sub, at(1, 9, 10))
        self.download(self.designer, self.nofo, at(1, 10))
        self.assertEqual(self.fact().staff_seconds, 10 * 60)
        # A save made at 9:20 that's recorded after the download's recalculation,
        # as with two overlapping requests.
        self.edit(self.designer, self.sub, at(1, 9, 20))
        self.assertEqual(self.fact().staff_seconds, 20 * 60)
        output = self.backfill()
        self.assertIn(
            "Missed triggers (updated; expected 0 after live capture): 0", output
        )

    def test_saves_after_the_download_dont_recalculate(self):
        self.edit(self.designer, self.sub, at(1, 9, 10))
        self.download(self.designer, self.nofo, at(1, 10))
        before = {f: getattr(self.fact(), f) for f in active.STORED_FIELDS}
        self.edit(self.designer, self.sub, at(1, 11))
        after = {f: getattr(self.fact(), f) for f in active.STORED_FIELDS}
        self.assertEqual(after, before)

    def test_late_import_event_fills_the_totals(self):
        nofo, sub = self.make_nofo("CDC-LATE", self.designer, at(4, 9), imported=False)
        self.edit(self.designer, sub, at(4, 9, 10), at(4, 9, 20))
        self.download(self.designer, nofo, at(4, 10))
        self.assertIsNone(self.fact(nofo).staff_seconds)
        # The import event, made at 9:00, is recorded after the download.
        self.record(self.designer, nofo, at(4, 9), {"action": "nofo_import"})
        fact = self.fact(nofo)
        self.assertEqual(fact.imported_at, at(4, 9))
        self.assertEqual(fact.staff_seconds, 20 * 60)
        self.assertEqual((fact.totals_from, fact.totals_until), (at(4, 9), at(4, 10)))

    def test_recalculation_waits_for_the_commit(self):
        self.edit(self.designer, self.sub, at(1, 9, 10))
        with freeze_time(at(1, 10)), self.captureOnCommitCallbacks() as callbacks:
            CRUDEvent.objects.create(
                event_type=CRUDEvent.UPDATE,
                object_id=str(self.nofo.pk),
                content_type=ContentType.objects.get_for_model(Nofo),
                changed_fields=json.dumps(
                    {
                        "action": "nofo_print",
                        "print_mode": ["live"],
                        "mode": ["attachment"],
                    }
                ),
                user=self.designer,
                user_pk_as_string=str(self.designer.pk),
            )
            # The end point is set at once; the totals wait for the commit.
            self.assertEqual(self.fact().first_download_at, at(1, 10))
            self.assertIsNone(self.fact().staff_seconds)
        self.assertTrue(callbacks)
        for callback in callbacks:
            callback()
        self.assertEqual(self.fact().staff_seconds, 10 * 60)

    @patch("nofos.metrics_active_time._schedule_month")
    def test_month_discovery_waits_for_the_commit(self, schedule):
        with self.captureOnCommitCallbacks() as callbacks:
            active.recalculate_for_new_month(self.designer.pk, at(1, 9).date())
            schedule.assert_not_called()
        self.assertEqual(len(callbacks), 1)
        callbacks[0]()
        schedule.assert_called_once_with(self.designer.pk, at(1, 9).date(), "default")

    # --- Deletion --------------------------------------------------------------

    def captured(self):
        helper = self.user("second@example.com", "cdc")
        self.edit(self.designer, self.sub, at(1, 9, 10), at(1, 9, 20))
        self.edit(helper, self.sub, at(1, 9, 10), at(1, 9, 40))
        self.download(self.designer, self.nofo, at(1, 10))
        return helper, self.fact()

    def test_deleted_account_keeps_stored_totals(self):
        helper, before = self.captured()
        helper.delete()
        output = self.backfill()
        self.assertEqual(self.fact().staff_seconds, before.staff_seconds)
        self.assertIn("Source loss (records deleted): 1 kept", output)
        # Kept totals still count toward the medians, as on the dashboard.
        self.assertIn(f"  cdc: {before.staff_seconds / 3600:.1f} (1)", output)
        self.assertIn(
            "Missed triggers (updated; expected 0 after live capture): 0", output
        )

    def test_deleted_audit_events_keep_stored_totals(self):
        _, before = self.captured()
        CRUDEvent.objects.filter(object_id=str(self.sub.pk)).delete()
        self.backfill()
        self.assertEqual(self.fact().staff_seconds, before.staff_seconds)
        self.assertEqual(self.fact().source_events, before.source_events)

    def test_deleted_event_is_detected_when_a_later_event_keeps_the_count(self):
        _, before = self.captured()
        deleted = DocumentAuditEvent.objects.filter(
            document_id=self.nofo.pk, datetime=at(1, 9, 20)
        ).first()
        deleted_id = str(deleted.pk)
        deleted.delete()
        # This replacement keeps the event count unchanged but not the source
        # population. Stored totals must remain authoritative after source loss.
        self.edit(self.designer, self.sub, at(1, 9, 50))
        fact = self.fact()
        self.assertEqual(fact.staff_seconds, before.staff_seconds)
        self.assertIn(deleted_id, fact.source_event_ids)

    def test_calculation_keeps_one_snapshot_when_an_event_is_deleted_mid_read(self):
        _, fact = self.captured()
        deleted = DocumentAuditEvent.objects.filter(
            document_id=self.nofo.pk, datetime=at(1, 9, 20)
        ).first()
        deleted_id = str(deleted.pk)
        original = active._eligible_events

        def delete_after_snapshot(rows, using):
            deleted.delete()
            return original(rows, using)

        with patch("nofos.metrics_active_time._eligible_events", delete_after_snapshot):
            result = active.calculate(
                fact,
                active.window_snapshot(
                    fact.pk, fact.imported_at, fact.first_download_at
                ),
            )

        self.assertIn(deleted_id, result["source_event_ids"])

    def test_earlier_download_after_deletion_recalculates_within_the_new_window(self):
        helper, _ = self.captured()
        helper.delete()
        outcome, _ = active.recalculate(self.nofo.pk)
        self.assertEqual(outcome, active.KEPT_AFTER_LOSS)
        self.download(self.designer, self.nofo, at(1, 9, 15))
        fact = self.fact()
        self.assertEqual(fact.first_download_at, at(1, 9, 15))
        self.assertLessEqual(fact.team_seconds, 15 * 60)
        self.assertLessEqual(fact.staff_seconds, 15 * 60)

    def test_first_download_backfill_recalculates_the_shorter_window(self):
        self.edit(self.designer, self.sub, *[at(1, 9, m) for m in range(5, 56, 5)])
        self.download(self.designer, self.nofo, at(1, 10))
        stored = {
            f: getattr(self.fact(), f)
            for f in (*active.STORED_FIELDS, *active.WINDOW_FIELDS)
        }
        self.assertEqual(stored["staff_seconds"], 55 * 60)
        # An older download that only the first-download backfill has seen: the
        # live capture recorded it, so put the fact back as it was before that.
        self.download(self.designer, self.nofo, at(1, 9, 30))
        MetricsNofo.objects.filter(pk=self.nofo.pk).update(
            first_download_at=at(1, 10), **stored
        )

        call_command("backfill_metrics_first_download", stdout=StringIO())

        fact = self.fact()
        self.assertEqual(fact.first_download_at, at(1, 9, 30))
        self.assertEqual(fact.staff_seconds, 25 * 60)
        self.assertLessEqual(fact.team_seconds, 30 * 60)
        output = self.backfill()
        self.assertIn(
            "Missed triggers (updated; expected 0 after live capture): 0", output
        )
        self.assertIn("Source loss (records deleted): 0 kept, 0 recalculated", output)

    # --- Backfill ---------------------------------------------------------------

    def test_backfill_fills_and_dry_run_writes_nothing(self):
        self.edit(self.designer, self.sub, at(1, 9, 10))
        self.download(self.designer, self.nofo, at(1, 9, 20))
        fields = {
            field: None for field in (*active.STORED_FIELDS, *active.WINDOW_FIELDS)
        }
        MetricsNofo.objects.filter(pk=self.nofo.pk).update(active_method="", **fields)

        output = self.backfill("--dry-run")
        self.assertIn("filled: 1", output)
        self.assertIsNone(self.fact().staff_seconds)

        output = self.backfill()
        self.assertIn("filled: 1", output)
        self.assertEqual(self.fact().staff_seconds, 10 * 60)
        self.assertIn("unchanged: 1", self.backfill())

    def test_dry_run_calculates_without_a_write_transaction(self):
        self.edit(self.designer, self.sub, at(1, 9, 10))
        self.download(self.designer, self.nofo, at(1, 9, 20))

        with patch("nofos.metrics_active_time.transaction.atomic") as atomic:
            outcome, result = active.recalculate(self.nofo.pk, dry_run=True)

        self.assertEqual(outcome, active.UNCHANGED)
        self.assertIsNotNone(result)
        atomic.assert_not_called()

    def test_backfill_reports_gaps_and_no_names(self):
        self.edit(self.designer, self.sub, at(1, 9, 10), at(1, 9, 50))
        self.download(self.designer, self.nofo, at(1, 9, 55))
        output = self.backfill()
        self.assertIn("15 to 60 minutes: 1 gaps, 40 minutes", output)
        self.assertNotIn("designer@example.com", output)
        self.assertIn("Invariant failures:\n  none", output)

    def test_backfill_stops_when_the_history_index_is_incomplete(self):
        self.edit(self.designer, self.sub, at(1, 9, 10))
        DocumentAuditEvent.objects.all().delete()
        with self.assertRaises(CommandError):
            self.backfill()
        self.assertIn(
            "Warning: History index is missing",
            self.backfill("--allow-incomplete-index"),
        )

    def test_backfill_ignores_unindexed_events_before_the_metrics_window(self):
        self.edit(self.designer, self.sub, at(1, 9, 10))
        self.download(self.designer, self.nofo, at(1, 9, 20))
        old = CRUDEvent.objects.create(
            event_type=CRUDEvent.UPDATE,
            object_id=str(self.nofo.pk),
            content_type=ContentType.objects.get_for_model(Nofo),
            object_repr=str(self.nofo),
            object_json_repr=serializers.serialize("json", [self.nofo]),
            changed_fields='{"title": ["old", "new"]}',
        )
        CRUDEvent.objects.filter(pk=old.pk).update(
            datetime=timezone.make_aware(datetime(2026, 8, 31, 12))
        )
        DocumentAuditEvent.objects.filter(event=old).delete()

        self.assertIn("unchanged: 1", self.backfill("--dry-run"))
        with self.assertRaises(CommandError):
            self.backfill("--since", "2026-08-01")


class ActiveTimeDashboardTests(ActiveTimeTestCase):
    def setUp(self):
        super().setUp()
        self.months = month_boundaries(timezone.make_aware(datetime(2026, 9, 1)), 2)
        viewer = BloomUser.objects.create_user(
            email="viewer@example.com",
            password="testpass123",
            group="bloom",
            force_password_reset=False,
        )
        viewer.user_permissions.add(
            Permission.objects.get(codename="view_builder_metrics")
        )
        self.client.force_login(viewer)

    def completed(self, count, group="cdc"):
        for n in range(count):
            nofo, sub = self.make_nofo(f"{group}-{n}", self.designer, at(5, 9), group)
            self.edit(self.designer, sub, at(5, 9, 10))
            self.download(self.designer, nofo, at(5, 9, 10 + n))

    def payload(self, group="all"):
        url = reverse("nofos:builder_metrics") + f"?group={group}"
        return self.client.get(url, HTTP_ACCEPT="application/json").json()

    def test_median_and_gap_share_are_hidden_below_five_nofos(self):
        self.completed(4)
        result = recorded_editing_time_by_month(self.months)
        self.assertEqual(result["nofos"], [4, 0])
        self.assertEqual(result["hours"], [None, None])
        self.assertEqual(result["gapSharePct"], [None, None])
        self.completed(1)
        result = recorded_editing_time_by_month(self.months)
        self.assertEqual(result["nofos"], [5, 0])
        self.assertIsNotNone(result["hours"][0])

    def test_opdiv_filter(self):
        self.completed(5)
        self.completed(2, group="hrsa")
        self.assertEqual(
            recorded_editing_time_by_month(self.months, "cdc")["nofos"][0], 5
        )
        hrsa = recorded_editing_time_by_month(self.months, "hrsa")
        self.assertEqual(hrsa["nofos"][0], 2)
        self.assertIsNone(hrsa["hours"][0])

    def test_switch_controls_the_card_without_a_restart(self):
        self.completed(5)
        with override_config(BUILDER_METRICS_ACTIVE_TIME_ENABLED=False):
            data = self.payload()
            self.assertFalse(data["activeTimeEnabled"])
            self.assertIsNone(data["activeTime"])
        with override_config(BUILDER_METRICS_ACTIVE_TIME_ENABLED=True):
            data = self.payload()
            self.assertTrue(data["activeTimeEnabled"])
            self.assertEqual(data["activeTime"]["nofos"][0], 5)
            self.assertEqual(self.payload("hrsa")["activeTime"]["nofos"][0], 0)

    def test_totals_are_calculated_while_the_switch_is_off(self):
        with override_config(BUILDER_METRICS_ACTIVE_TIME_ENABLED=False):
            self.completed(1)
        self.assertEqual(MetricsNofo.objects.exclude(staff_seconds=None).count(), 1)

    def test_page_links_to_the_guide(self):
        response = self.client.get(reverse("nofos:builder_metrics"))
        self.assertContains(response, "BUILDER_METRICS.md#recorded-editing-time")
        self.assertContains(response, "Typical recorded editing time")
        self.assertContains(response, "Time from uncertain pauses between saves")
        self.assertContains(
            response,
            "only five minutes counts toward the estimate because we cannot tell",
        )
        self.assertContains(
            response,
            "using full pause durations rather than credited editing minutes",
        )
        self.assertContains(
            response,
            "A NOFO joins its import month's result after its first Download PDF",
        )

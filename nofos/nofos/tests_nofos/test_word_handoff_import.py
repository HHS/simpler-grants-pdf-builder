from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from threading import Barrier
from unittest.mock import patch

from constance.test import override_config
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import connection, connections
from django.test import TestCase, TransactionTestCase
from django.utils import timezone

from nofos import word_handoff_import as intake
from nofos.models import (
    ExternalSourceHandoffResult,
    ImportAttempt,
    Nofo,
    NofoReadabilityCheckpoint,
    WordHandoffAttempt,
)
from nofos.tests_nofos.test_import_preparation import word_upload
from nofos.word_handoff_identity import (
    TrustedHandoffPrincipal,
    link_handoff_to_nofo,
    record_handoff,
)

OWNER = TrustedHandoffPrincipal("fixture", "hrsa")


def deliver(version="v7", principal=OWNER, data=None):
    if data is None:
        data = word_upload("design_pilot/full_fy27_review.docx").read()
    return intake.import_word_delivery(
        principal=principal,
        source_record_id="example",
        source_version=version,
        data=data,
    )


@override_config(HHS_NOFO_METRICS_ENABLED=True)
class WordDeliveryTests(TestCase):
    def test_replay_preserves_designer_edits_and_versions_are_separate(self):
        result = deliver()
        draft = result.nofo
        self.assertEqual(
            (draft.group, draft.status, draft.short_name),
            ("hrsa", "draft", "example (v7)"),
        )
        self.assertTrue(
            draft.sections.filter(subsections__name="Application checklist").exists()
        )
        draft.title = "Designer edit"
        draft.save()
        with patch.object(intake, "prepare_new_word_nofo", side_effect=AssertionError):
            self.assertEqual(deliver().nofo.title, "Designer edit")
            with self.assertRaises(ValidationError) as error:
                deliver(data=b"different")
            self.assertEqual(error.exception.code, "source_conflict")
        self.assertIsNone(ImportAttempt.objects.get().user_id)
        self.assertIsNone(NofoReadabilityCheckpoint.objects.get().saved_by_id)
        self.assertNotEqual(deliver("v8").nofo_id, draft.pk)
        self.assertEqual(Nofo.objects.count(), 2)

    def _link_manual_draft(self):
        receipt, _ = record_handoff(
            principal=OWNER, source_record_id="example", source_version="v7"
        )
        existing = Nofo.objects.create(title="Manual", group="hrsa", opdiv="HRSA")
        link_handoff_to_nofo(
            principal=OWNER, handoff_id=receipt.pk, nofo_id=existing.pk
        )

    def test_manual_link_requires_review(self):
        self._link_manual_draft()
        with self.assertRaises(ValidationError) as error:
            deliver()
        self.assertEqual(error.exception.code, "review_required")
        self.assertEqual(Nofo.objects.count(), 1)

    def test_manual_link_during_preparation_wins(self):
        prepare = intake.prepare_new_word_nofo

        def link_while_preparing(upload):
            self._link_manual_draft()
            return prepare(upload)

        with patch.object(intake, "prepare_new_word_nofo", link_while_preparing):
            with self.assertRaises(ValidationError) as error:
                deliver()
        self.assertEqual(error.exception.code, "review_required")
        self.assertEqual(Nofo.objects.get().title, "Manual")
        self.assertFalse(ImportAttempt.objects.exists())

    def test_recheck_authorized_group(self):
        draft = deliver().nofo
        with self.assertRaises(PermissionDenied):
            deliver(principal=TrustedHandoffPrincipal("fixture", "cdc"))
        draft.group = "cdc"
        draft.save()
        with self.assertRaises(PermissionDenied):
            deliver()

    def test_interruption_after_link_rolls_back_then_recovers(self):
        original = WordHandoffAttempt.save

        def interrupt(obj, *args, **kwargs):
            if obj.result_id:
                raise RuntimeError("interrupted")
            return original(obj, *args, **kwargs)

        with patch.object(WordHandoffAttempt, "save", interrupt), self.assertRaises(
            RuntimeError
        ):
            deliver()
        for model in (
            Nofo,
            ImportAttempt,
            NofoReadabilityCheckpoint,
            ExternalSourceHandoffResult,
        ):
            self.assertFalse(model.objects.exists())
        first = WordHandoffAttempt.objects.get()
        with self.assertRaises(ValidationError) as error:
            deliver()
        self.assertEqual(error.exception.code, "busy")
        with patch.object(
            intake.timezone, "now", return_value=timezone.now() + timedelta(minutes=6)
        ):
            deliver()
        with self.assertRaises(ValidationError) as error:
            intake._save_draft(OWNER, first, None)
        self.assertEqual(error.exception.code, "stale_claim")
        self.assertEqual(Nofo.objects.count(), 1)


class ConcurrentDeliveryTests(TransactionTestCase):
    def test_one_draft_for_two_workers(self):
        if connection.vendor != "postgresql":
            self.skipTest("Requires row locks")
        start = Barrier(2)

        def worker():
            try:
                start.wait(timeout=10)
                return deliver().pk
            except ValidationError as error:
                if error.code != "busy":
                    raise
                return None
            finally:
                connections.close_all()

        with ThreadPoolExecutor(max_workers=2) as pool:
            results = [pool.submit(worker) for _ in range(2)]
            ids = {f.result(timeout=30) for f in results}
        ids.discard(None)
        self.assertEqual(ids, {ExternalSourceHandoffResult.objects.get().pk})
        self.assertEqual(Nofo.objects.count(), 1)

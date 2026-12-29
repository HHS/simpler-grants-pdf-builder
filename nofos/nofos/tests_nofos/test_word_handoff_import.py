from concurrent.futures import ThreadPoolExecutor
from contextlib import nullcontext
from datetime import timedelta
from hashlib import sha256
from io import BytesIO
from threading import Barrier, Event
from types import SimpleNamespace
from unittest.mock import patch

from constance.test import override_config
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import connection, connections
from django.test import TestCase, TransactionTestCase
from django.urls import reverse
from django.utils import timezone
from users.models import BloomUser

from nofos import word_handoff_import as intake
from nofos.models import (
    ExternalSourceHandoffResult,
    ImportAttempt,
    Nofo,
    NofoReadabilityCheckpoint,
    WordDiscovery,
    WordHandoffAttempt,
    WordObservation,
)
from nofos.tests_nofos.test_import_preparation import word_upload
from nofos.word_delivery import (
    Source,
    _claim_next,
    begin_page,
    commit_page,
    fail,
    operator_claim,
)
from nofos.word_handoff_identity import (
    TrustedHandoffPrincipal,
    link_handoff_to_nofo,
    record_handoff,
)

OWNER = TrustedHandoffPrincipal("fixture", "hrsa")


def observe(version="v7", pin="1", principal=OWNER):
    page = begin_page(principal, "fixture", "incoming/")
    source = Source("example", version, "incoming/" + version, version_id=pin)
    commit_page(principal, "fixture", "incoming/", page, [source], None)


def process(attempt, data=None, principal=OWNER):
    if data is None:
        data = word_upload("design_pilot/full_fy27_review.docx").read()

    def retrieve(**kwargs):
        assert kwargs["version_id"] == attempt.observation.version_id
        return nullcontext(
            SimpleNamespace(file=BytesIO(data), sha256=sha256(data).hexdigest())
        )

    return intake.process_delivery(
        principal, attempt, retrieve=retrieve, validate=lambda obj, body: body == data
    )


def deliver(version="v7", principal=OWNER, data=None, pin="1"):
    observe(version, pin, principal)
    attempt = _claim_next(principal)
    if not attempt:
        attempt = WordHandoffAttempt.objects.get(
            observation__version_id=pin, observation__handoff__source_version=version
        )
    return process(attempt, data, principal)


@override_config(HHS_NOFO_METRICS_ENABLED=True, HHS_AS_WORD_INTAKE_ENABLED=True)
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
                deliver(data=b"different", pin="changed")
            self.assertEqual(error.exception.code, "source_conflict")
        conflict = WordHandoffAttempt.objects.get(failure="source_conflict")
        self.assertEqual(conflict.sha256, sha256(b"different").hexdigest())
        self.assertEqual(deliver().nofo.title, "Designer edit")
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

        self.client.force_login(
            BloomUser.objects.create_user(
                email="editor@example.org",
                password=None,
                group="hrsa",
                force_password_reset=False,
            )
        )
        response = self.client.get(
            reverse("nofos:nofo_edit", kwargs={"pk": Nofo.objects.get().pk})
        )
        self.assertContains(response, "Check the source version")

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
        self.assertIsNone(_claim_next(OWNER))
        operator = BloomUser.objects.create_user(
            email="operator@example.org",
            group="bloom",
            password=None,
            is_superuser=True,
        )
        retry = operator_claim(
            OWNER, first.observation_id, user=operator, reason="Confirmed rollback"
        )
        process(retry)
        self.assertEqual(retry.operator, operator)
        with self.assertRaises(ValidationError) as error:
            process(first)
        self.assertEqual(error.exception.code, "stale_claim")
        self.assertEqual(Nofo.objects.count(), 1)

    def test_warnings_and_conflict_visible_only_in_group(self):
        original = intake.prepare_new_word_nofo

        def prepare(file):
            prepared = original(file)
            prepared.warning_count = 2
            prepared.list_review_warnings = ("Compare the numbering.",)
            return prepared

        with patch.object(intake, "prepare_new_word_nofo", prepare):
            draft = deliver().nofo
        with self.assertRaises(ValidationError):
            deliver(pin="other", data=b"changed")
        url = reverse("nofos:nofo_edit", kwargs={"pk": draft.pk})
        for group in ["hrsa", "cdc"]:
            self.client.force_login(
                BloomUser.objects.create_user(
                    email=group + "@example.org",
                    password=None,
                    group=group,
                    force_password_reset=False,
                )
            )
            response = self.client.get(url)
            if group == "hrsa":
                self.assertContains(response, "GrantSolutions: example (version v7)")
                self.assertContains(response, "Compare the numbering.")
                self.assertContains(response, "Word conversion warnings at import: 2")
                self.assertContains(response, "Check the source version")
            else:
                self.assertEqual(response.status_code, 403)

    def test_operator_fallback_uses_same_claim_and_preserves_edits(self):
        observe()
        obj = WordObservation.objects.get()
        user = BloomUser.objects.create_user(
            email="admin@example.org", password=None, group="bloom"
        )
        with self.assertRaises(PermissionDenied):
            operator_claim(OWNER, obj.pk, user=user, reason="manual")
        user.is_superuser = True
        user.save()
        attempt = operator_claim(OWNER, obj.pk, user=user, reason="manual")
        self.assertIsNone(_claim_next(OWNER))
        observe(pin="another")
        self.assertIsNone(_claim_next(OWNER))
        draft = process(attempt).nofo
        draft.title = "Reviewed"
        draft.save()
        observe()
        self.assertEqual(deliver(pin="another").nofo.title, "Reviewed")
        self.assertEqual(Nofo.objects.count(), 1)

    def test_switch_and_metrics(self):
        with override_config(HHS_AS_WORD_INTAKE_ENABLED=False), self.assertRaises(
            PermissionDenied
        ):
            observe()
        with override_config(HHS_NOFO_METRICS_ENABLED=False):
            deliver()
        self.assertFalse(NofoReadabilityCheckpoint.objects.exists())
        with patch.object(
            intake, "record_readability_snapshot", return_value=({}, None)
        ), self.assertRaises(ValidationError):
            deliver("v8")
        self.assertEqual(Nofo.objects.count(), 1)
        self.assertEqual(ImportAttempt.objects.count(), 1)


@override_config(HHS_AS_WORD_INTAKE_ENABLED=True)
class DiscoveryTests(TestCase):
    def test_atomic_page_and_expired_listing(self):
        args = (OWNER, "fixture", "incoming/")
        page = begin_page(*args)
        one = Source("a", "v1", "incoming/a", version_id="1")
        bad = Source("b", "v1", "outside", version_id="2")
        with self.assertRaises(ValidationError):
            commit_page(*args, page, [one, bad], "two")
        self.assertFalse(WordObservation.objects.exists())
        self.assertEqual(WordDiscovery.objects.get().token, "")
        with self.assertRaises(ValidationError):
            begin_page(*args)
        with patch.object(
            timezone, "now", return_value=timezone.now() + timedelta(minutes=6)
        ):
            other = begin_page(*args)
            with self.assertRaises(ValidationError):
                commit_page(*args, page, [one], "stale")
            commit_page(*args, other, [one, one], "two")
            next_page = begin_page(*args)
            self.assertEqual(next_page.token, "two")
            commit_page(*args, next_page, [], None)
        self.assertEqual(WordObservation.objects.count(), 1)
        self.assertEqual(WordDiscovery.objects.get().token, "")

    def test_oldest_first_and_retry_budget_survives_rediscovery(self):
        observe()
        observe("v8")
        first = _claim_next(OWNER)
        self.assertEqual(first.observation.handoff.source_version, "v7")
        fail(OWNER, first, "transient")
        other = _claim_next(OWNER)
        self.assertEqual(other.observation.handoff.source_version, "v8")
        fail(OWNER, other, "invalid_document")
        self.assertIsNone(_claim_next(OWNER))
        now = timezone.now()
        for minutes in [2, 5]:
            with patch.object(
                timezone, "now", return_value=now + timedelta(minutes=minutes)
            ):
                retry = _claim_next(OWNER)
                fail(OWNER, retry, "transient")
        observe()
        observe(pin="duplicate")
        with patch.object(timezone, "now", return_value=now + timedelta(days=1)):
            self.assertIsNone(_claim_next(OWNER))
        self.assertEqual(first.observation.attempts.count(), 3)

    def test_stale_worker_cannot_commit_or_record_failure(self):
        observe()
        old = _claim_next(OWNER)
        with patch.object(
            timezone, "now", return_value=timezone.now() + timedelta(minutes=6)
        ):
            new = _claim_next(OWNER)
            with self.assertRaises(ValidationError):
                intake._save_draft(OWNER, old, None, "")
            with self.assertRaises(ValidationError):
                fail(OWNER, old, "transient")
            process(new)
        self.assertEqual(Nofo.objects.count(), 1)

    def test_recheck_switch_before_save(self):
        observe()
        attempt = _claim_next(OWNER)
        with override_config(HHS_AS_WORD_INTAKE_ENABLED=False), self.assertRaises(
            PermissionDenied
        ):
            intake._save_draft(OWNER, attempt, None, "")
        self.assertFalse(Nofo.objects.exists())

    def test_connection_failures_exhaust_the_budget_on_the_same_pin(self):
        observe()
        now = timezone.now()
        calls = []

        def interrupted(**pin):
            calls.append(pin)
            raise ConnectionError

        for minute in (0, 1, 3):
            with patch.object(
                timezone, "now", return_value=now + timedelta(minutes=minute)
            ):
                attempt = _claim_next(OWNER)
                with self.assertRaises(ConnectionError):
                    intake.process_delivery(
                        OWNER,
                        attempt,
                        retrieve=interrupted,
                        validate=lambda *_: self.fail("unexpected validation"),
                    )
                self.assertIsNone(_claim_next(OWNER))
        self.assertEqual(
            calls,
            [dict(bucket="fixture", key="incoming/v7", version_id="1", etag=None)] * 3,
        )
        attempt.observation.refresh_from_db()
        self.assertIsNone(attempt.observation.eligible_at)
        self.assertFalse(Nofo.objects.exists())

    def test_only_retrieval_timeouts_retry(self):
        def timeout(*args, **kwargs):
            raise TimeoutError

        observe()
        attempt = _claim_next(OWNER)
        with self.assertRaises(TimeoutError):
            intake.process_delivery(OWNER, attempt, retrieve=timeout, validate=timeout)
        attempt.observation.refresh_from_db()
        self.assertIsNotNone(attempt.observation.eligible_at)
        observe("v8")
        other = _claim_next(OWNER)
        with self.assertRaises(TimeoutError):
            intake.process_delivery(
                OWNER,
                other,
                retrieve=lambda **kw: nullcontext(
                    SimpleNamespace(file=BytesIO(b"x"), sha256=sha256(b"x").hexdigest())
                ),
                validate=timeout,
            )
        other.observation.refresh_from_db()
        self.assertIsNone(other.observation.eligible_at)

    def test_unapproved_bytes_do_not_reach_parser(self):
        observe()
        attempt = _claim_next(OWNER)
        with patch.object(
            intake, "prepare_new_word_nofo", side_effect=AssertionError
        ), self.assertRaises(ValidationError):
            intake.process_delivery(
                OWNER,
                attempt,
                retrieve=lambda **kwargs: nullcontext(
                    SimpleNamespace(file=BytesIO(b"x"), sha256=sha256(b"x").hexdigest())
                ),
                validate=lambda obj, data: False,
            )
        self.assertIsNone(_claim_next(OWNER))


@override_config(HHS_AS_WORD_INTAKE_ENABLED=True)
class ConcurrentDeliveryTests(TransactionTestCase):
    def run_delivery(self, principal, retrieve):
        if connection.vendor != "postgresql":
            self.skipTest("Requires PostgreSQL advisory locks")
        return intake.process_next_delivery(
            principal, retrieve=retrieve, validate=lambda obj, body: True
        )

    def test_other_group_waits_without_claiming_even_after_lease_expiry(self):
        if connection.vendor != "postgresql":
            self.skipTest("Requires PostgreSQL advisory locks")
        other = TrustedHandoffPrincipal("fixture", "cdc")
        observe()
        observe("v8", principal=other)
        started, release = Event(), Event()

        def blocked(**pin):
            self.assertFalse(connection.in_atomic_block)
            started.set()
            self.assertTrue(release.wait(10))
            raise TimeoutError

        with ThreadPoolExecutor(max_workers=1) as pool:
            first = pool.submit(self.run_delivery, OWNER, blocked)
            try:
                self.assertTrue(started.wait(10))
                self.assertIsNone(self.run_delivery(other, self.fail))
                WordHandoffAttempt.objects.update(expires_at=timezone.now())
                WordObservation.objects.filter(handoff__group="hrsa").update(
                    eligible_at=timezone.now()
                )
                self.assertIsNone(self.run_delivery(OWNER, self.fail))
                self.assertIsNone(self.run_delivery(other, self.fail))
                self.assertEqual(WordHandoffAttempt.objects.count(), 1)
            finally:
                release.set()
            with self.assertRaisesMessage(ValidationError, "Inactive attempt"):
                first.result(timeout=10)

        data = word_upload("design_pilot/full_fy27_review.docx").read()

        def retrieve(**pin):
            return nullcontext(
                SimpleNamespace(file=BytesIO(data), sha256=sha256(data).hexdigest())
            )

        self.assertEqual(self.run_delivery(other, retrieve).nofo.group, "cdc")
        self.assertEqual(self.run_delivery(OWNER, retrieve).nofo.group, "hrsa")

    def test_reconnected_worker_cannot_save_under_a_lost_lock(self):
        observe()
        data = word_upload("design_pilot/full_fy27_review.docx").read()

        def reconnect(**pin):
            connection.close()
            connection.ensure_connection()
            return nullcontext(
                SimpleNamespace(file=BytesIO(data), sha256=sha256(data).hexdigest())
            )

        with self.assertRaisesMessage(RuntimeError, "lost its worker session"):
            self.run_delivery(OWNER, reconnect)
        self.assertFalse(Nofo.objects.exists())

    def test_one_draft_for_two_workers(self):
        if connection.vendor != "postgresql":
            self.skipTest("Requires row locks")
        observe()
        observe(pin="second")
        start = Barrier(2)
        claimed = Barrier(2)

        def worker():
            try:
                start.wait(timeout=10)
                attempt = _claim_next(OWNER)
                claimed.wait(timeout=10)
                return process(attempt).pk if attempt else None
            finally:
                connections.close_all()

        with ThreadPoolExecutor(max_workers=2) as pool:
            results = [pool.submit(worker) for _ in range(2)]
            ids = {f.result(timeout=30) for f in results}
        ids.discard(None)
        self.assertEqual(WordHandoffAttempt.objects.count(), 1)
        self.assertEqual(ids, {ExternalSourceHandoffResult.objects.get().pk})
        self.assertIn(process(_claim_next(OWNER)).pk, ids)
        self.assertEqual(Nofo.objects.count(), 1)

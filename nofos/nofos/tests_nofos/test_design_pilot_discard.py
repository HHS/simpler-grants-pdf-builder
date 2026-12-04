import json
from unittest.mock import patch

from django.contrib.contenttypes.models import ContentType
from django.db import OperationalError
from django.test import Client, TestCase
from django.urls import reverse
from easyaudit.models import CRUDEvent

from nofos import design_pilot_host as host
from nofos import design_pilot_review as review
from nofos import design_pilot_tools as tools
from nofos.models import (
    AuditObjectDocument,
    DesignPilotCandidate,
    DesignPilotDiscard,
    DocumentAuditEvent,
    Nofo,
    Section,
    Subsection,
)
from nofos.tests_nofos import test_design_pilot_review as fixtures


class PilotDiscardTests(TestCase):
    setUp = fixtures.CandidateReviewTests.setUp
    upload = fixtures.CandidateReviewTests.upload
    candidate = fixtures.CandidateReviewTests.candidate
    command = fixtures.CandidateReviewTests.command
    acceptance_candidate = fixtures.CandidateReviewTests.acceptance_candidate
    acceptance = fixtures.CandidateReviewTests.acceptance
    acknowledgment = fixtures.CandidateReviewTests.acknowledgment
    verify_comparisons = fixtures.CandidateReviewTests.verify_comparisons

    def form(self, run):
        return {"expected_revision": run.revision, "confirm": "discard"}

    def test_cancel_then_discard_only_target_and_retry_without_recreating(self):
        run = self.candidate()
        original_word = self.source
        self.client.force_login(self.other)
        unrelated = host.import_candidate(self.other, self.upload())
        self.client.force_login(self.user)
        token, _ = tools.issue_access(self.user, run.pk)
        late_command = self.command(run)
        document_id = run.nofo_id
        section_ids = list(run.nofo.sections.values_list("pk", flat=True))
        ids = {str(document_id), *(str(pk) for pk in section_ids)}
        document_type = ContentType.objects.get_for_model(Nofo)
        legacy_event = CRUDEvent.objects.create(
            content_type=document_type,
            object_id=str(document_id),
            event_type=CRUDEvent.CREATE,
            object_repr="Older synthetic audit snapshot",
        )
        other_event = CRUDEvent.objects.create(
            content_type=ContentType.objects.get_for_model(type(self.user)),
            object_id=str(document_id),
            event_type=CRUDEvent.CREATE,
        )

        url = reverse("design_pilot:discard", args=[run.pk])
        response = self.client.get(url)
        self.assertContains(response, "Cancel and keep candidate")
        cancel = reverse("design_pilot:review", args=[run.pk])
        self.assertContains(response, cancel)
        self.assertEqual(self.client.get(cancel).status_code, 200)
        self.assertTrue(Nofo.objects.filter(pk=document_id).exists())
        self.assertFalse(DesignPilotDiscard.objects.exists())

        for _ in range(2):
            response = self.client.post(url, self.form(run), follow=True)
            self.assertContains(response, "Candidate discarded")
        self.assertFalse(DesignPilotCandidate.objects.filter(pk=run.pk).exists())
        self.assertFalse(Nofo.objects.filter(pk=document_id).exists())
        self.assertFalse(Section.objects.filter(pk__in=section_ids).exists())
        self.assertFalse(Subsection.objects.filter(section_id__in=section_ids).exists())
        self.assertFalse(CRUDEvent.objects.filter(pk=legacy_event.pk).exists())
        self.assertFalse(
            CRUDEvent.objects.filter(object_id__in=ids)
            .exclude(pk=other_event.pk)
            .exists()
        )
        self.assertTrue(CRUDEvent.objects.filter(pk=other_event.pk).exists())
        self.assertFalse(
            DocumentAuditEvent.objects.filter(
                document_id=document_id, document_content_type=document_type
            ).exists()
        )
        self.assertFalse(
            AuditObjectDocument.objects.filter(
                document_id=document_id, document_content_type=document_type
            ).exists()
        )
        self.assertTrue(Nofo.objects.filter(pk=unrelated.nofo_id).exists())
        self.assertEqual(DesignPilotDiscard.objects.count(), 1)
        self.assertEqual(self.source, original_word)
        response = self.client.post(
            reverse("design_pilot:index"), {"synthetic": "yes", "source": self.upload()}
        )
        self.assertContains(response, "source was already discarded", status_code=400)
        self.assertEqual(Nofo.objects.count(), 1)
        late = Client(enforce_csrf_checks=True).post(
            reverse("design_pilot:tool_operation", args=[run.pk]),
            json.dumps(late_command),
            content_type="application/json",
            HTTP_AUTHORIZATION="Bearer " + token,
        )
        self.assertEqual(late.status_code, 401)
        self.assertEqual(Nofo.objects.count(), 1)

    def test_stale_unauthorized_and_accepted_confirmations_do_not_delete(self):
        run = self.acceptance_candidate()
        url = reverse("design_pilot:discard", args=[run.pk])
        old = self.form(run)
        self.client.force_login(self.other)
        self.assertEqual(self.client.post(url, old).status_code, 404)
        self.client.force_login(self.user)
        csrf = Client(enforce_csrf_checks=True)
        csrf.force_login(self.user)
        self.assertEqual(csrf.post(url, old).status_code, 403)
        revised = host.update_candidate(self.user, run.pk, self.command(run))
        self.assertContains(
            self.client.post(url, old), "candidate changed", status_code=409
        )
        self.verify_comparisons(revised)
        review.accept(self.user, revised.pk, self.acceptance(revised))
        response = self.client.post(url, self.form(revised))
        self.assertContains(response, "Accepted or sealed designs", status_code=409)
        self.assertFalse(DesignPilotDiscard.objects.exists())
        self.assertTrue(Nofo.objects.filter(pk=run.nofo_id).exists())

    def test_late_cleanup_failure_rolls_back_the_draft_and_retry_marker(self):
        run = self.candidate()
        url = reverse("design_pilot:discard", args=[run.pk])
        with patch(
            "nofos.design_pilot_discard.MetricsNofo.objects.filter",
            side_effect=OperationalError("busy"),
        ):
            response = self.client.post(url, self.form(run))
        self.assertContains(response, "could not complete the discard", status_code=409)
        self.assertTrue(Nofo.objects.filter(pk=run.nofo_id).exists())
        self.assertTrue(DesignPilotCandidate.objects.filter(pk=run.pk).exists())
        self.assertFalse(DesignPilotDiscard.objects.exists())
        self.assertEqual(self.client.post(url, self.form(run)).status_code, 302)

import json
from pathlib import Path
from tempfile import TemporaryDirectory

from constance.test import override_config
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from django.core.files.uploadedfile import SimpleUploadedFile
from django.http import HttpResponse
from django.test import (
    Client,
    RequestFactory,
    SimpleTestCase,
    TestCase,
    override_settings,
)
from django.urls import reverse

from nofos import design_pilot_host as host
from nofos import design_pilot_review as review
from nofos import design_pilot_tools as tools
from nofos.design_candidate import DesignRequestError
from nofos.design_handoff_seal import make_envelope, verify_envelope
from nofos.design_pilot_views import LocalReceiverBoundary
from nofos.models import DesignHandoffReceipt, DesignPilotSeal, Nofo
from nofos.tests_nofos.test_design_handoff import DesignHandoffTests, v2_package
from nofos.tests_nofos.test_design_pilot_review import CandidateReviewTests

RECIPIENT = "a" * 32


class LocalReceiverBoundaryTests(SimpleTestCase):
    def test_local_browser_responses_do_not_allow_remote_resources(self):
        view = LocalReceiverBoundary(lambda _request: HttpResponse("local"))
        rf = RequestFactory()
        self.assertEqual(view(rf.get("/", REMOTE_ADDR="192.0.2.2")).status_code, 404)
        self.assertEqual(
            view(rf.get("/", HTTP_AUTHORIZATION="Bearer synthetic")).status_code, 404
        )
        response = view(rf.get("/", REMOTE_ADDR="127.0.0.1"))
        self.assertIn("default-src 'self'", response["Content-Security-Policy"])
        self.assertIn("font-src 'self'", response["Content-Security-Policy"])
        self.assertEqual(response["Referrer-Policy"], "same-origin")
        self.assertEqual(
            view(
                rf.post("/nofos/synthetic/print", REMOTE_ADDR="127.0.0.1")
            ).status_code,
            403,
        )


def provision(root, key, filename):
    (root / "handoff-recipient").write_text(RECIPIENT)
    target = root / filename
    target.touch(mode=0o600)
    target.write_bytes(key)
    return target


@override_settings(DESIGN_PILOT_HANDOFF_ROLE="issuer", IS_PROD=False)
class LocalIssuerTests(TestCase):
    setUp = CandidateReviewTests.setUp
    candidate = CandidateReviewTests.candidate
    upload = CandidateReviewTests.upload
    acceptance_candidate = CandidateReviewTests.acceptance_candidate
    acceptance = CandidateReviewTests.acceptance
    acknowledgment = CandidateReviewTests.acknowledgment
    verify_comparisons = CandidateReviewTests.verify_comparisons
    command = CandidateReviewTests.command

    def test_stale_or_unaccepted_fails_then_fresh_seal_freezes_and_retries(self):
        key = Ed25519PrivateKey.generate()
        provision(
            Path(self.directory.name), key.private_bytes_raw(), "handoff-private-key"
        )
        run = self.acceptance_candidate()
        url = reverse("design_pilot:sealed_file", args=[run.pk])
        self.verify_comparisons(run)
        initial = self.acceptance(run)
        request = {"expected_revision": initial["expected_revision"], "confirm": "seal"}
        self.assertEqual(self.client.post(url, request).status_code, 409)
        review.accept(self.user, run.pk, initial)
        revised = host.update_candidate(self.user, run.pk, self.command(run))
        self.assertEqual(self.client.post(url, request).status_code, 409)
        self.verify_comparisons(revised)
        current = self.acceptance(revised)
        review.accept(self.user, revised.pk, current)
        tools.issue_access(self.user, revised.pk)
        request["expected_revision"] = current["expected_revision"]
        self.assertEqual(self.client.get(url).status_code, 405)
        csrf = Client(enforce_csrf_checks=True)
        csrf.force_login(self.user)
        self.assertEqual(csrf.post(url, request).status_code, 403)
        self.client.force_login(self.other)
        self.assertEqual(self.client.post(url, request).status_code, 404)
        self.client.force_login(self.user)
        response = self.client.post(url, request)
        self.assertEqual(response.status_code, 200, response.content[:250])
        self.assertEqual(response.content, self.client.post(url, request).content)
        self.assertEqual(DesignPilotSeal.objects.count(), 1)
        claims, package = verify_envelope(
            json.loads(response.content), recipient=RECIPIENT, key=key.public_key()
        )
        self.assertEqual(claims["evidence_revision"], current["evidence_revision"])
        self.assertEqual(package["source_revision"], current["expected_revision"])
        revised.refresh_from_db()
        self.assertIsNone(revised.tool_token_digest)
        with self.assertRaisesRegex(DesignRequestError, "sealed"):
            host.update_candidate(self.user, revised.pk, self.command(revised))
        with self.assertRaisesRegex(DesignRequestError, "sealed"):
            tools.issue_access(self.user, revised.pk)


@override_config(HHS_NOFO_DESIGN_HANDOFF_ENABLED=True)
@override_settings(DESIGN_PILOT_HANDOFF_ROLE="receiver", DEBUG=False, IS_PROD=False)
class LocalReceiverTests(TestCase):
    def setUp(self):
        DesignHandoffTests.setUp(self)
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        local = override_settings(DESIGN_PILOT_ROOT=directory.name)
        local.enable()
        self.addCleanup(local.disable)
        self.key = Ed25519PrivateKey.generate()
        self.pinned = provision(
            Path(directory.name),
            self.key.public_key().public_bytes_raw(),
            "handoff-trusted-public-key",
        )
        self.package = v2_package()
        self.artifact = make_envelope(
            self.package,
            recipient=RECIPIENT,
            transfer_id="b" * 32,
            candidate_id="c" * 32,
            evidence="d" * 64,
            key=self.key,
        )

    def preview(self, data):
        return self.client.post(
            self.url,
            {
                "action": "preview",
                "handoff": SimpleUploadedFile(
                    "handoff.json", json.dumps(data).encode()
                ),
            },
        )

    confirm = DesignHandoffTests.confirm

    def test_receiver_rejects_unsigned_then_accepts_once_and_retries(self):
        self.assertEqual(self.preview(self.package).status_code, 400)
        preview = self.preview(self.artifact)
        self.assertContains(preview, "trusted local source sealed this accepted design")
        self.assertFalse(Nofo.objects.exists())
        token = preview.context["token"]
        first = self.confirm(token)
        self.assertEqual(first.status_code, 302)
        self.assertEqual(first.url, self.confirm(token).url)
        receipt = DesignHandoffReceipt.objects.get()
        self.assertEqual(receipt.seal_id.hex, "b" * 32)
        self.assertEqual(Nofo.objects.count(), 1)
        self.assertEqual(receipt.nofo.sections.get(role="introduction").order, 0)
        self.assertEqual(
            first.url, self.confirm(self.preview(self.artifact).context["token"]).url
        )

    def test_receiver_rechecks_trust_at_confirmation_and_receipt_retry(self):
        token = self.preview(self.artifact).context["token"]
        self.pinned.write_bytes(
            Ed25519PrivateKey.generate().public_key().public_bytes_raw()
        )
        self.assertContains(
            self.confirm(token), "trust settings changed", status_code=400
        )
        self.assertFalse(Nofo.objects.exists())
        self.pinned.write_bytes(self.key.public_key().public_bytes_raw())
        self.assertEqual(self.confirm(token).status_code, 302)
        self.pinned.unlink()
        self.assertEqual(self.confirm(token).status_code, 400)
        self.assertEqual(Nofo.objects.count(), 1)

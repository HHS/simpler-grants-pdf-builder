import hashlib
import json
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from zipfile import ZipFile

from bs4 import BeautifulSoup
from constance.test import override_config
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from django.contrib.auth.models import Permission
from django.core.exceptions import ValidationError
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
from users.models import BloomUser

from nofos import design_cover_asset as cover
from nofos import design_handoff
from nofos import design_handoff_local as handoff_local
from nofos import design_pilot_host as host
from nofos import design_pilot_review as review
from nofos import design_pilot_tools as tools
from nofos.design_candidate import DesignRequestError
from nofos.design_handoff_seal import make_envelope, verify_envelope
from nofos.design_pilot_export import export_design
from nofos.design_pilot_views import LocalReceiverBoundary
from nofos.models import (
    DesignHandoffReceipt,
    DesignPilotCandidate,
    DesignPilotSeal,
    Nofo,
)
from nofos.tests_nofos.test_design_handoff import DesignHandoffTests, v2_package
from nofos.tests_nofos.test_design_pilot_review import CandidateReviewTests

RECIPIENT = "a" * 32


@override_settings(DESIGN_PILOT_HANDOFF_ROLE="issuer", DEBUG=False, IS_PROD=False)
class PinnedIssuerTests(SimpleTestCase):
    def test_requires_the_exact_external_identity_without_fallback(self):
        with TemporaryDirectory() as run, TemporaryDirectory() as issuer:
            key = Ed25519PrivateKey.generate()
            public = key.public_key().public_bytes_raw()
            fingerprint = hashlib.sha256(public).hexdigest()
            issuer_key = provision(
                Path(issuer), key.private_bytes_raw(), "handoff-private-key"
            )
            # An older scratch-local identity must not become a fallback.
            provision(Path(run), key.private_bytes_raw(), "handoff-private-key")
            with self.settings(
                DESIGN_PILOT_ROOT=run,
                DESIGN_PILOT_PINNED_ISSUER=(issuer, RECIPIENT, fingerprint),
            ):
                recipient, loaded_key, found = handoff_local.trust("issuer")
                self.assertEqual((recipient, found), (RECIPIENT, fingerprint))
                self.assertEqual(loaded_key.public_key().public_bytes_raw(), public)
                issuer_key.write_bytes(Ed25519PrivateKey.generate().private_bytes_raw())
                with self.assertRaises(ValidationError):
                    handoff_local.trust("issuer")
            with self.settings(
                DESIGN_PILOT_ROOT=run,
                DESIGN_PILOT_PINNED_ISSUER=(issuer, RECIPIENT, ""),
            ):
                with self.assertRaises(ValidationError):
                    handoff_local.trust("issuer")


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

    def test_full_fy27_agent_revision_round_trips_to_one_ordinary_draft(self):
        self.full_fy27_round_trip(with_stylesheet=False)

    def test_scoped_stylesheet_round_trips_to_one_ordinary_draft(self):
        self.full_fy27_round_trip(with_stylesheet=True)

    @override_config(
        HHS_NOFO_DESIGN_HANDOFF_ENABLED=True, HHS_NOFO_ASSISTANCE_LISTING_ENABLED=True
    )
    def full_fy27_round_trip(self, *, with_stylesheet):
        source = (
            Path(__file__).resolve().parents[1]
            / "fixtures/design_pilot/full_fy27_review.docx"
        ).read_bytes()
        # Author this heading in the source for the accepted-design rehearsal.
        # Otherwise ordinary import intentionally adds the stock H5 callout,
        # which the separate local acceptance checker flags after an H3.
        step4 = (
            b'<w:p><w:pPr><w:pStyle w:val="Heading1"/></w:pPr>'
            b"<w:r><w:t>Step 4: Learn About Review and Award"
        )
        public_info = (
            b'<w:p><w:pPr><w:pStyle w:val="Heading3"/></w:pPr>'
            b"<w:r><w:t>Important: public information</w:t></w:r></w:p>"
            b"<w:p><w:r><w:t>Prepare the sample public description.</w:t></w:r></w:p>"
        )
        rewritten = BytesIO()
        with ZipFile(BytesIO(source)) as original, ZipFile(rewritten, "w") as output:
            for entry in original.infolist():
                data = original.read(entry)
                if entry.filename == "word/document.xml":
                    self.assertIn(step4, data)
                    data = data.replace(step4, public_info + step4, 1)
                output.writestr(entry, data)
        self.source = rewritten.getvalue()
        start = self.client.post(
            reverse("design_pilot:index"),
            {"source": self.upload()},
        )
        self.assertEqual(start.status_code, 302)
        run = DesignPilotCandidate.objects.get()
        original = run.content_json
        funding = run.nofo.sections.get(subsections__name="Funding details")
        checklist = run.nofo.sections.get(subsections__name="Application checklist")
        token, _ = tools.issue_access(self.user, run.pk)
        agent = Client(enforce_csrf_checks=True)

        rules = [
            {
                "root": "section--toc",
                "target": ".toc--subsection-name",
                "declarations": {"margin-block-start": 1},
            },
            {
                "root": f"section--{funding.html_id}",
                "target": "td:last-child",
                "declarations": {"white-space": "nowrap", "padding-inline-start": 12},
            },
            {
                "root": f"section--{funding.html_id}",
                "target": "tr",
                "declarations": {"break-inside": "avoid"},
            },
        ]

        def propose(changes, *, add_stylesheet=False):
            proposal = {
                "version": 1,
                "expected_revision": host.review_artifact(run)[0],
                "changes": [
                    {
                        "operation": "set_table_width",
                        "section_id": str(section.pk),
                        "value": wide,
                        "reason": "Check the table width in this synthetic trial.",
                    }
                    for section, wide in changes
                ],
            }
            if add_stylesheet:
                proposal["changes"].append(
                    {
                        "operation": "set_layout_stylesheet",
                        "value": rules,
                        "reason": "Fit contents entries and improve the funding table layout.",
                    }
                )

            def send(action, data):
                return agent.post(
                    reverse(f"design_pilot:tool_{action}", args=[run.pk]),
                    json.dumps(data),
                    content_type="application/json",
                    HTTP_AUTHORIZATION=f"Bearer {token}",
                )

            preview = send("preflight", proposal)
            self.assertEqual(preview.status_code, 200, preview.content[:260])
            result = send(
                "apply",
                {
                    "proposal": proposal,
                    "preview_digest": preview.json()["preview_digest"],
                },
            )
            self.assertEqual(result.status_code, 200, result.content[:260])
            run.refresh_from_db()
            self.assertEqual(host.review_artifact(run)[1], preview.json()["html"])
            self.assertEqual(run.content_json, original)

        propose([(funding, True), (checklist, True)], add_stylesheet=with_stylesheet)
        propose([(checklist, False)])
        css = run.nofo.inline_css
        if with_stylesheet:
            preview = BeautifulSoup(host.review_artifact(run)[1], "html.parser")
            self.assertEqual(
                preview.select_one("style[data-design-layout-stylesheet]").string, css
            )
            with self.assertRaisesMessage(ValidationError, "Accept and seal"):
                export_design(self.user, run.pk, host.review_artifact(run)[0])
        self.verify_comparisons(run)
        for item in review.report(run)["findings"]:
            if item["severity"] == "warning" and not item["decision"]:
                self.assertEqual(
                    self.client.post(
                        reverse("design_pilot:acknowledge", args=[run.pk]),
                        self.acknowledgment(run, item["id"]),
                    ).status_code,
                    302,
                )
        accepted = self.acceptance(run)
        self.assertEqual(
            self.client.post(
                reverse("design_pilot:accept", args=[run.pk]), accepted
            ).status_code,
            302,
        )
        key = Ed25519PrivateKey.generate()
        provision(
            Path(self.directory.name), key.private_bytes_raw(), "handoff-private-key"
        )
        sealed = self.client.post(
            reverse("design_pilot:sealed_file", args=[run.pk]),
            {"expected_revision": accepted["expected_revision"], "confirm": "seal"},
        )
        self.assertEqual(sealed.status_code, 200, sealed.content[:260])
        payload = json.loads(sealed.content)["payload"]
        if with_stylesheet:
            self.assertEqual(payload["version"], design_handoff.STYLESHEET_VERSION)
            self.assertEqual(payload["layout_stylesheet"], rules)
            self.assertEqual(payload["nofo"]["inline_css"], css)

        receiver = BloomUser.objects.create_user(
            email="roundtrip-receiver@example.test",
            password=None,
            group=self.user.group,
            force_password_reset=False,
        )
        receiver.user_permissions.add(
            Permission.objects.get(codename="import_design_handoff")
        )
        client = Client()
        client.force_login(receiver)
        url = reverse("nofos:nofo_design_handoff")
        with self.settings(
            DESIGN_PILOT_ENABLED=False,
            DESIGN_PILOT_HANDOFF_ROLE=None,
            DESIGN_HANDOFF_RECEIVER=(
                RECIPIENT,
                key.public_key().public_bytes_raw().hex(),
                receiver.group,
            ),
        ):
            self.assertEqual(Nofo.objects.count(), 1)
            destinations = []
            for expected_nofo_count in (1, 2):
                preview = client.post(
                    url,
                    {
                        "action": "preview",
                        "handoff": SimpleUploadedFile("design.json", sealed.content),
                    },
                )
                self.assertEqual(preview.status_code, 200, preview.content[:260])
                self.assertEqual(Nofo.objects.count(), expected_nofo_count)
                confirmed = client.post(
                    url,
                    {"action": "confirm", "preview_token": preview.context["token"]},
                )
                self.assertEqual(confirmed.status_code, 302, confirmed.content[:260])
                destinations.append(confirmed.url)
            draft = DesignHandoffReceipt.objects.get().nofo
            self.assertEqual(Nofo.objects.count(), 2)
            self.assertEqual(draft.status, "draft")
            self.assertEqual(draft.assistance_listing_number, "93.123")
            destination = reverse("nofos:nofo_edit", args=[draft.pk])
            self.assertEqual(destinations, [destination, destination])
            self.assertEqual(client.get(destination).status_code, 200)
            if with_stylesheet:
                self.assertEqual(draft.inline_css, css)
                rendered = client.get(reverse("nofos:nofo_view", args=[draft.pk]))
                self.assertEqual(rendered.status_code, 200)
                styles = BeautifulSoup(rendered.content, "html.parser").find_all(
                    "style"
                )
                self.assertIn(css, [style.string for style in styles])
            self.assertEqual(
                list(
                    draft.sections.filter(
                        html_class__contains=host.WIDTH_CLASS
                    ).values_list("name", flat=True)
                ),
                [funding.name],
            )
            self.assertEqual(
                [
                    list(s.subsections.values_list("name", "body"))
                    for s in draft.sections.all()
                ],
                [
                    list(s.subsections.values_list("name", "body"))
                    for s in run.nofo.sections.all()
                ],
            )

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


@override_config(HHS_NOFO_DESIGN_HANDOFF_ENABLED=True)
@override_settings(DESIGN_PILOT_HANDOFF_ROLE="")
class ConfiguredReceiverTests(TestCase):
    def setUp(self):
        DesignHandoffTests.setUp(self)
        self.key = Ed25519PrivateKey.generate()
        self.public_hex = self.key.public_key().public_bytes_raw().hex()
        self.package = v2_package()
        self.artifact = make_envelope(
            self.package,
            recipient=RECIPIENT,
            transfer_id="b" * 32,
            candidate_id="c" * 32,
            evidence="d" * 64,
            key=self.key,
        )
        config = override_settings(
            DESIGN_HANDOFF_RECEIVER=(RECIPIENT, self.public_hex, "bloom")
        )
        config.enable()
        self.addCleanup(config.disable)

    preview = DesignHandoffTests.preview
    confirm = DesignHandoffTests.confirm

    def stylesheet_artifact(self, css):
        payload = v2_package()
        payload["version"] = design_handoff.STYLESHEET_VERSION
        payload["layout_stylesheet"] = [
            {
                "root": "section--toc",
                "target": "li",
                "declarations": {"margin-block-start": 2},
            }
        ]
        payload["nofo"]["inline_css"] = css
        artifact = make_envelope(
            payload,
            recipient=RECIPIENT,
            transfer_id="b" * 32,
            candidate_id="c" * 32,
            evidence="d" * 64,
            key=self.key,
        )
        return payload, artifact

    def test_signed_stylesheet_must_match_rules_before_model_validation(self):
        payload, artifact = self.stylesheet_artifact(
            "#section--toc li { margin-block-start: 3px; }"
        )
        with self.assertRaisesMessage(ValidationError, "requires a signed handoff"):
            design_handoff.validate(payload, self.user)
        with patch(
            "nofos.models.cssutils.CSSParser",
            side_effect=AssertionError("unexpected CSS parse"),
        ):
            self.assertContains(
                self.preview(artifact),
                "does not match its validated rules",
                status_code=400,
            )
        self.assertFalse(DesignHandoffReceipt.objects.exists())
        self.assertFalse(Nofo.objects.exists())

    def test_configured_receiver_preserves_a_verified_stylesheet(self):
        css = "#section--toc li { margin-block-start: 2px; }"
        _, artifact = self.stylesheet_artifact(css)
        preview = self.preview(artifact)
        self.assertContains(preview, "Custom CSS")
        self.assertFalse(Nofo.objects.exists())
        result = self.confirm(preview.context["token"])
        self.assertEqual(result.status_code, 302)
        draft = Nofo.objects.get()
        self.assertEqual(draft.inline_css, css)
        self.assertEqual(draft.status, "draft")

    def test_verified_preview_creates_one_editable_draft_only_on_confirmation(self):
        self.assertContains(self.client.get(self.url), "Choose a sealed design JSON")
        self.assertEqual(self.preview(self.package).status_code, 400)
        preview = self.preview(self.artifact)
        self.assertContains(preview, "trusted source sealed this accepted design")
        self.assertFalse(Nofo.objects.exists())
        self.assertFalse(DesignHandoffReceipt.objects.exists())
        first = self.confirm(preview.context["token"])
        self.assertEqual(first.status_code, 302)
        self.assertEqual(self.confirm(preview.context["token"]).url, first.url)
        self.assertEqual(
            self.confirm(self.preview(self.artifact).context["token"]).url, first.url
        )
        receipt = DesignHandoffReceipt.objects.get()
        self.assertEqual(receipt.seal_id.hex, "b" * 32)
        self.assertEqual(first.url, reverse("nofos:nofo_edit", args=[receipt.nofo_id]))
        self.assertEqual(Nofo.objects.count(), 1)
        self.assertEqual(self.client.get(first.url).status_code, 200)

    def test_requires_correct_group_even_with_import_permission(self):
        token = self.preview(self.artifact).context["token"]
        self.user.group = "cdc"
        self.user.save(update_fields=["group"])
        self.assertEqual(self.client.get(self.url).status_code, 403)
        self.assertEqual(self.preview(self.artifact).status_code, 403)
        self.assertEqual(self.confirm(token).status_code, 403)
        self.assertNotContains(
            self.client.get(reverse("nofos:nofo_import")),
            "Import a Builder design file",
        )
        self.assertFalse(Nofo.objects.exists())

    def test_incomplete_configuration_fails_closed(self):
        with self.settings(DESIGN_HANDOFF_RECEIVER=(RECIPIENT, "", "bloom")):
            self.assertContains(
                self.preview(self.package),
                "receiver is not configured",
                status_code=400,
            )
        self.assertFalse(Nofo.objects.exists())

    def test_rejects_a_different_recipient_or_modified_payload(self):
        with self.settings(
            DESIGN_HANDOFF_RECEIVER=("e" * 32, self.public_hex, "bloom")
        ):
            self.assertContains(
                self.preview(self.artifact),
                "different receiving Builder",
                status_code=400,
            )
        self.package["nofo"]["title"] = "A changed title"
        self.assertContains(
            self.preview(self.artifact), "do not match", status_code=400
        )
        self.assertFalse(Nofo.objects.exists())

    def test_rechecks_enablement_and_pinned_key_between_preview_and_confirm(self):
        token = self.preview(self.artifact).context["token"]
        with override_config(HHS_NOFO_DESIGN_HANDOFF_ENABLED=False):
            self.assertEqual(self.confirm(token).status_code, 404)
        rotated = Ed25519PrivateKey.generate().public_key().public_bytes_raw().hex()
        for trust in [(RECIPIENT, rotated, "bloom"), ("", "", "")]:
            with self.settings(DESIGN_HANDOFF_RECEIVER=trust):
                self.assertContains(
                    self.confirm(token), "trust settings changed", status_code=400
                )
        self.assertFalse(Nofo.objects.exists())

    def test_unsigned_preview_cannot_confirm_after_receiver_is_configured(self):
        with self.settings(DESIGN_HANDOFF_RECEIVER=("", "", "")):
            token = self.preview(self.package).context["token"]
        self.assertContains(
            self.confirm(token), "trust settings changed", status_code=400
        )
        self.assertFalse(Nofo.objects.exists())

    def test_valid_signature_does_not_grant_access_or_enable_bundled_covers(self):
        self.user.user_permissions.clear()
        self.assertEqual(self.preview(self.artifact).status_code, 403)
        self.user.user_permissions.add(
            Permission.objects.get(codename="import_design_handoff")
        )
        self.package["version"] = 3
        self.package["cover_asset"] = {}
        artifact = make_envelope(
            self.package,
            recipient=RECIPIENT,
            transfer_id="b" * 32,
            candidate_id="c" * 32,
            evidence="d" * 64,
            key=self.key,
        )
        self.assertContains(
            self.preview(artifact), "isolated local pilot", status_code=400
        )
        self.assertFalse(Nofo.objects.exists())


@override_config(HHS_NOFO_DESIGN_HANDOFF_ENABLED=True)
@override_settings(DESIGN_PILOT_HANDOFF_ROLE="issuer", IS_PROD=False)
class LocalCoverAssetTests(TestCase):
    setUp = CandidateReviewTests.setUp
    candidate = CandidateReviewTests.candidate
    upload = CandidateReviewTests.upload
    acceptance_candidate = CandidateReviewTests.acceptance_candidate
    acceptance = CandidateReviewTests.acceptance
    acknowledgment = CandidateReviewTests.acknowledgment
    verify_comparisons = CandidateReviewTests.verify_comparisons
    alt = "Blue geometric shapes on a light background."

    def prepare(self):
        self.run = self.acceptance_candidate()
        self.token, _ = tools.issue_access(self.user, self.run.pk)
        self.agent = Client(enforce_csrf_checks=True)
        self.baseline = host.review_artifact(self.run)
        self.proposal = {
            "version": 1,
            "expected_revision": self.baseline[0],
            "changes": [
                {
                    "operation": "set_cover_asset",
                    "value": {"id": cover.ASSET_ID, "alt_text": self.alt},
                    "reason": "Rehearse a standard image cover.",
                }
            ],
        }

    def send(self, tool, data=None):
        url = reverse(f"design_pilot:tool_{tool}", args=[self.run.pk])
        headers = {"HTTP_AUTHORIZATION": f"Bearer {self.token}"}
        if data is None:
            return self.agent.get(url, **headers)
        return self.agent.post(
            url, json.dumps(data), content_type="application/json", **headers
        )

    def apply(self):
        preview = self.send("preflight", self.proposal)
        self.assertEqual(preview.status_code, 200, preview.content[:260])
        preview = preview.json()
        self.assertEqual(
            host.review_artifact(host.owned_candidate(self.user, self.run.pk)),
            self.baseline,
        )
        saved = self.send(
            "apply",
            {"proposal": self.proposal, "preview_digest": preview["preview_digest"]},
        )
        self.assertEqual(saved.status_code, 200, saved.content[:260])
        self.run.refresh_from_db()
        revision, html = host.review_artifact(self.run)
        self.assertEqual(html, preview["html"])
        return revision, html

    def check_image(self, html):
        cover_markup = BeautifulSoup(html, "html.parser").select_one(
            "#section--cover-page"
        )
        images = cover_markup.select(f'img[src$="/{cover.PATH}"]')
        self.assertTrue(images)
        self.assertTrue(all(img["alt"] == self.alt for img in images))
        self.assertIn(cover.IMAGE, cover_markup["class"])

    def test_asset_round_trips_only_in_accepted_sealed_local_handoff(self):
        self.prepare()
        source = self.run.content_json
        catalog = self.send("capabilities").json()["proposal"]
        self.assertEqual(catalog["cover_assets"][0]["id"], cover.ASSET_ID)
        revision, html = self.apply()
        self.assertEqual(self.run.content_json, source)
        self.check_image(html)
        self.assertContains(
            self.client.get(reverse("design_pilot:review", args=[self.run.pk])),
            self.alt,
        )
        with self.assertRaisesRegex(ValidationError, "Accept and seal"):
            export_design(self.user, self.run.pk, revision)
        self.verify_comparisons(self.run)
        accepted = self.acceptance(self.run)
        review.accept(self.user, self.run.pk, accepted)

        key = Ed25519PrivateKey.generate()
        provision(
            Path(self.directory.name), key.private_bytes_raw(), "handoff-private-key"
        )
        sealed = self.client.post(
            reverse("design_pilot:sealed_file", args=[self.run.pk]),
            {"expected_revision": revision, "confirm": "seal"},
        )
        self.assertEqual(sealed.status_code, 200, sealed.content[:260])
        payload = json.loads(sealed.content)["payload"]
        self.assertEqual(payload["version"], 3)
        self.assertEqual(
            payload["cover_asset"],
            {"id": cover.ASSET_ID, "sha256": cover.SHA256, "alt_text": self.alt},
        )
        self.assertNotIn("cover_image", payload["nofo"])
        self.assertEqual(self.send("read").status_code, 401)

        receiver = BloomUser.objects.create_user(
            email="local-cover-receiver@example.test",
            password=None,
            group=self.user.group,
            force_password_reset=False,
        )
        receiver.user_permissions.add(
            Permission.objects.get(codename="import_design_handoff")
        )
        client = Client()
        client.force_login(receiver)
        url = reverse("nofos:nofo_design_handoff")

        def preview(content):
            return client.post(
                url,
                {
                    "action": "preview",
                    "handoff": SimpleUploadedFile("design.json", content),
                },
            )

        self.assertEqual(preview(json.dumps(payload).encode()).status_code, 400)
        with TemporaryDirectory() as root, override_settings(
            DESIGN_PILOT_HANDOFF_ROLE="receiver",
            DESIGN_PILOT_ROOT=root,
            DESIGN_PILOT_ENABLED=False,
        ):
            provision(
                Path(root),
                key.public_key().public_bytes_raw(),
                "handoff-trusted-public-key",
            )
            response = preview(sealed.content)
            self.assertContains(response, self.alt)
            data = {"action": "confirm", "preview_token": response.context["token"]}
            with patch.object(cover.finders, "find", return_value=None):
                self.assertContains(
                    client.post(url, data), "image is missing", status_code=400
                )
            wrong = Path(root) / "different.png"
            wrong.write_bytes(b"Different local bytes")
            with patch.object(cover.finders, "find", return_value=str(wrong)):
                self.assertContains(
                    client.post(url, data), "does not match", status_code=400
                )
            self.assertFalse(DesignHandoffReceipt.objects.exists())
            self.assertEqual(Nofo.objects.count(), 1)
            imported = client.post(url, data)
            self.assertEqual(imported.status_code, 302, imported.content[:260])
            self.assertEqual(client.post(url, data).url, imported.url)
            draft = DesignHandoffReceipt.objects.get().nofo
            self.assertEqual(draft.status, "draft")
            self.assertEqual(draft.cover_image_alt_text, self.alt)
            self.assertEqual(draft.cover_image, cover.MARKER)
            self.check_image(
                client.get(reverse("nofos:nofo_view", args=[draft.pk])).content
            )
            self.assertContains(
                client.get(reverse("nofos:nofo_edit_cover_image", args=[draft.pk])),
                self.alt,
            )

    def test_bad_asset_and_blank_alt_are_rejected_and_cover_can_return_to_text(self):
        self.prepare()
        choice = self.proposal["changes"][0]["value"]
        for invalid in [
            {"id": "not-bundled", "alt_text": self.alt},
            {"id": cover.ASSET_ID, "alt_text": " "},
        ]:
            self.proposal["changes"][0]["value"] = invalid
            self.assertEqual(self.send("preflight", self.proposal).status_code, 409)
        self.proposal["changes"][0]["value"] = choice
        revision, _ = self.apply()
        self.baseline = host.review_artifact(self.run)
        self.proposal = {
            "version": 1,
            "expected_revision": revision,
            "changes": [
                {
                    "operation": "set_cover",
                    "value": cover.TEXT,
                    "reason": "Return to text-only.",
                }
            ],
        }
        revised, _ = self.apply()
        self.assertEqual(self.run.nofo.cover_image, "")
        self.assertEqual(self.run.nofo.cover_image_alt_text, "")
        self.assertEqual(
            json.loads(export_design(self.user, self.run.pk, revised))["version"], 2
        )

    @patch("nofos.design_candidate.MAX_OPERATIONS", 3)
    def test_combined_cover_and_border_are_preserved_locally_but_cannot_be_sealed(self):
        self.prepare()
        section = self.run.nofo.sections.filter(subsections__body__contains="|").first()
        self.proposal["changes"].append(
            {
                "operation": "set_table_top_border",
                "section_id": str(section.pk),
                "value": {"width_px": 4, "color": "#ae263e"},
                "reason": "Compare the two local presentation features.",
            }
        )
        with patch("nofos.design_candidate.MAX_OPERATIONS", 2):
            rejected = self.send("preflight", self.proposal)
            self.assertContains(
                rejected, "The last design change is reserved", status_code=409
            )
            self.run.refresh_from_db()
            self.assertEqual(host.review_artifact(self.run), self.baseline)

        revision, html = self.apply()
        self.assertEqual(self.run.sequence, 2)
        with self.assertRaisesMessage(
            DesignRequestError, "The last design change is reserved"
        ):
            host.update_candidate(
                self.user,
                self.run.pk,
                {
                    "operation": "set_table_width",
                    "candidate_id": str(self.run.pk),
                    "section_id": str(section.pk),
                    "expected_revision": revision,
                    "value": host.WIDTH_CLASS not in section.html_class.split(),
                    "reason": "Do not consume the final recovery change.",
                },
            )
        self.check_image(html)
        self.assertIn("border-top: 4px solid #ae263e", html)
        warning = (
            "A bundled cover and a section table border cannot be handed off together."
        )
        review_url = reverse("design_pilot:review", args=[self.run.pk])
        seal_url = reverse("design_pilot:sealed_file", args=[self.run.pk])
        key = Ed25519PrivateKey.generate()
        provision(
            Path(self.directory.name), key.private_bytes_raw(), "handoff-private-key"
        )
        self.verify_comparisons(self.run)
        review.accept(self.user, self.run.pk, self.acceptance(self.run))
        page = self.client.get(review_url)
        self.assertContains(page, warning)
        self.assertNotContains(page, "Seal and download accepted design")
        self.assertContains(
            self.client.post(
                seal_url, {"expected_revision": revision, "confirm": "seal"}
            ),
            warning,
            status_code=409,
        )
        self.assertFalse(DesignPilotSeal.objects.exists())
        self.assertEqual(host.review_artifact(self.run), (revision, html))

        removed = self.client.post(
            reverse("design_pilot:operation", args=[self.run.pk]),
            {
                "operation": "remove_table_top_border",
                "section_id": str(section.pk),
                "expected_revision": revision,
            },
        )
        self.assertEqual(removed.status_code, 302)
        self.run.refresh_from_db()
        self.assertEqual(self.run.sequence, 3)
        changed_revision, changed_html = host.review_artifact(self.run)
        self.check_image(changed_html)
        self.assertIsNone(self.run.nofo.inline_css)
        self.assertIsNone(review.report(self.run)["acceptance"])
        self.verify_comparisons(self.run)
        review.accept(self.user, self.run.pk, self.acceptance(self.run))
        sealed = self.client.post(
            seal_url, {"expected_revision": changed_revision, "confirm": "seal"}
        )
        self.assertEqual(sealed.status_code, 200, sealed.content[:260])
        payload = json.loads(sealed.content)["payload"]
        self.assertEqual(payload["cover_asset"]["alt_text"], self.alt)
        self.assertNotIn("inline_css", payload["nofo"])

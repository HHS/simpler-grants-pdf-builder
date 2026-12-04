from copy import deepcopy

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from django.core.exceptions import ValidationError
from django.test import SimpleTestCase

from nofos.design_handoff_seal import make_envelope, verify_envelope


class EnvelopeTests(SimpleTestCase):
    def setUp(self):
        self.key = Ed25519PrivateKey.generate()
        self.receiver = "a" * 32
        self.package = {
            "version": 2,
            "source_revision": "b" * 64,
            "nofo": {"title": "Invented synthetic opportunity"},
        }
        self.envelope = make_envelope(
            deepcopy(self.package),
            recipient=self.receiver,
            transfer_id="c" * 32,
            candidate_id="d" * 32,
            evidence="e" * 64,
            key=self.key,
        )

    def verify(self, envelope, **options):
        return verify_envelope(
            envelope,
            **{
                "recipient": self.receiver,
                "key": self.key.public_key(),
                **options,
            },
        )

    def test_valid_envelope_returns_exact_package_and_receipt_claims(self):
        claims, payload = self.verify(self.envelope)
        self.assertEqual(payload, self.package)
        self.assertEqual(claims["evidence_revision"], "e" * 64)
        self.assertEqual(claims["transfer_id"], "c" * 32)

    def test_plain_package_wrong_source_and_wrong_destination_are_refused(self):
        for envelope, options in (
            (self.package, {}),
            (self.envelope, {"key": None}),
            (self.envelope, {"key": Ed25519PrivateKey.generate().public_key()}),
            (self.envelope, {"recipient": "f" * 32}),
        ):
            with self.subTest(options=options), self.assertRaises(ValidationError):
                self.verify(envelope, **options)

    def test_changed_payload_revision_or_acceptance_claims_are_refused(self):
        for field, key, value in (
            ("claims", "transfer_id", "f" * 32),
            ("claims", "evidence_revision", "f" * 64),
            ("claims", "candidate_id", "f" * 32),
            ("payload", "source_revision", "f" * 64),
            ("payload", "nofo", {"title": "Different bytes"}),
        ):
            changed = deepcopy(self.envelope)
            changed[field][key] = value
            with self.subTest(field=field, key=key), self.assertRaises(ValidationError):
                self.verify(changed)

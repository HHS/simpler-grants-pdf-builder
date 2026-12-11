"""Offline, recipient-bound envelope for a trusted local design snapshot.

Signing is not authorization. The caller must already hold a verified, frozen
source acceptance. The receiver must independently validate the inner handoff
and its operator's access before any write.
"""

import json
import re

from cryptography.exceptions import InvalidSignature
from django.core.exceptions import ValidationError

from .design_handoff import ASSET_VERSION, HEX_DIGEST, STYLESHEET_VERSION, V2, digest

KIND = "builder-local-accepted-design-v1"
ID = re.compile(r"[0-9a-f]{32}")
SIGNATURE = re.compile(r"[0-9a-f]{128}")
FIELDS = {
    "kind",
    "recipient",
    "transfer_id",
    "candidate_id",
    "source_revision",
    "evidence_revision",
    "payload_digest",
}


def _message(claims):
    return json.dumps(claims, sort_keys=True, separators=(",", ":")).encode("ascii")


def make_envelope(package, *, recipient, transfer_id, candidate_id, evidence, key):
    claims = {
        "kind": KIND,
        "recipient": recipient,
        "transfer_id": transfer_id,
        "candidate_id": candidate_id,
        "source_revision": package["source_revision"],
        "evidence_revision": evidence,
        "payload_digest": digest(package),
    }
    _validate_claims(claims, recipient)
    return {
        "claims": claims,
        "payload": package,
        "signature": key.sign(_message(claims)).hex(),
    }


def _matches(pattern, value):
    return isinstance(value, str) and pattern.fullmatch(value) is not None


def _validate_claims(claims, recipient):
    if (
        not isinstance(claims, dict)
        or set(claims) != FIELDS
        or claims["kind"] != KIND
        or any(
            not _matches(ID, claims[k])
            for k in ("recipient", "transfer_id", "candidate_id")
        )
        or any(
            not _matches(HEX_DIGEST, claims[k])
            for k in ("source_revision", "evidence_revision", "payload_digest")
        )
    ):
        raise ValidationError("Choose a valid sealed local design file.")
    if claims["recipient"] != recipient:
        raise ValidationError(
            "This design was sealed for a different receiving Builder."
        )


def verify_envelope(envelope, *, recipient, key):
    if not isinstance(envelope, dict) or set(envelope) != {
        "claims",
        "payload",
        "signature",
    }:
        raise ValidationError("An accepted and sealed local design file is required.")
    if key is None:
        raise ValidationError("No trusted local source is configured.")
    claims, payload, signature = (
        envelope["claims"],
        envelope["payload"],
        envelope["signature"],
    )
    _validate_claims(claims, recipient)
    if not _matches(SIGNATURE, signature):
        raise ValidationError("The design signature could not be verified.")
    try:
        key.verify(bytes.fromhex(signature), _message(claims))
    except InvalidSignature:
        raise ValidationError("The design signature could not be verified.") from None

    if (
        not isinstance(payload, dict)
        or type(payload.get("version")) is not int
        or payload["version"] not in {V2, ASSET_VERSION, STYLESHEET_VERSION}
        or payload.get("source_revision") != claims["source_revision"]
        or digest(payload) != claims["payload_digest"]
    ):
        raise ValidationError("The design contents do not match the accepted snapshot.")
    return claims, payload

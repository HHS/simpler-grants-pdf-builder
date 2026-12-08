"""Select operator-configured trust for the existing handoff endpoint."""

import hashlib
import re

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
from django.conf import settings
from django.core.exceptions import ValidationError

from . import design_handoff_local as local
from .design_handoff_seal import ID

PUBLIC_KEY_HEX = re.compile(r"[0-9a-fA-F]{64}")


def signed_only():
    return local.receiver_mode() or any(settings.DESIGN_HANDOFF_RECEIVER)


def group_allows(user):
    if local.receiver_mode() or not signed_only():
        return True
    group = settings.DESIGN_HANDOFF_RECEIVER[2]
    return bool(group) and getattr(user, "group", None) == group


def trust():
    if local.receiver_mode():
        return local.trust("receiver")
    if not signed_only():
        return None
    recipient, public_hex, group = settings.DESIGN_HANDOFF_RECEIVER
    if (
        not ID.fullmatch(recipient)
        or not PUBLIC_KEY_HEX.fullmatch(public_hex)
        or group not in dict(settings.GROUP_CHOICES)
    ):
        raise ValidationError(
            "The signed design receiver is not configured. Contact your Builder administrator."
        )
    public = bytes.fromhex(public_hex)
    return (
        recipient,
        Ed25519PublicKey.from_public_bytes(public),
        hashlib.sha256(public).hexdigest(),
    )

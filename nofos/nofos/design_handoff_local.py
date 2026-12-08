"""Operator-provisioned trust settings for the two isolated local instances."""

import hashlib
import os
import stat
from pathlib import Path

from cryptography.hazmat.primitives.asymmetric.ed25519 import (
    Ed25519PrivateKey,
    Ed25519PublicKey,
)
from django.conf import settings
from django.core.exceptions import ValidationError
from django.http import Http404

from .design_handoff import HEX_DIGEST
from .design_handoff_seal import ID


def receiver_mode():
    return getattr(settings, "DESIGN_PILOT_HANDOFF_ROLE", "") == "receiver"


def _read(root, filename, *, private=False):
    # Operator-owned fixed paths; packages and requests cannot select key files.
    fd = os.open(root / filename, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, "rb") as stream:
        mode = os.fstat(stream.fileno())
        if (
            not stat.S_ISREG(mode.st_mode)
            or mode.st_uid != os.getuid()
            or mode.st_mode & (0o077 if private else 0o022)
        ):
            raise ValueError("Unsafe local pilot key file")
        return stream.read(65)


def trust(role):
    if (
        getattr(settings, "DESIGN_PILOT_HANDOFF_ROLE", "") != role
        or settings.IS_PROD
        or settings.DEBUG
        or settings.DATABASES["default"]["ENGINE"] != "django.db.backends.sqlite3"
    ):
        raise Http404
    run_root = Path(settings.DESIGN_PILOT_ROOT)
    pinned = getattr(settings, "DESIGN_PILOT_PINNED_ISSUER", ("", "", ""))
    use_pin = role == "issuer" and any(pinned)
    root = Path(pinned[0]) if use_pin else run_root
    if not use_pin and (not root.is_dir() or root.is_symlink()):
        raise Http404
    try:
        if use_pin and (
            not root.is_absolute()
            or not ID.fullmatch(pinned[1])
            or not HEX_DIGEST.fullmatch(pinned[2])
        ):
            raise ValueError("Incomplete pinned issuer")
        # Recheck the directory with every seal; disabling or rotating the
        # pinned key must affect currently running issuers too.
        if root.is_symlink() or not root.is_dir():
            raise ValueError("Invalid handoff key directory")
        if use_pin and root.resolve() == run_root.resolve():
            raise ValueError("The pinned issuer must be separate from the candidate")
        info = root.stat()
        if info.st_uid != os.getuid() or info.st_mode & 0o077:
            if not use_pin:
                raise Http404
            raise ValueError("Unsafe handoff key directory")
        recipient = _read(root, "handoff-recipient").decode("ascii").strip()
        if not ID.fullmatch(recipient):
            raise ValueError("Invalid local receiver identifier")
        if role == "issuer":
            key = Ed25519PrivateKey.from_private_bytes(
                _read(root, "handoff-private-key", private=True)
            )
            public = key.public_key().public_bytes_raw()
        else:
            private_key_path = root / "handoff-private-key"
            if private_key_path.exists() or private_key_path.is_symlink():
                raise ValueError("The receiving instance must not hold a private key")
            public = _read(root, "handoff-trusted-public-key")
            key = Ed25519PublicKey.from_public_bytes(public)
        fingerprint = hashlib.sha256(public).hexdigest()
        if use_pin and (recipient, fingerprint) != pinned[1:]:
            raise ValueError("The signing identity no longer matches its pin")
    except (OSError, ValueError):
        raise ValidationError("Local design handoff trust is not configured.") from None
    return recipient, key, fingerprint

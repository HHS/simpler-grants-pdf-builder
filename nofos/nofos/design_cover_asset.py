"""One pinned, invented cover image for the isolated Builder pilot."""

import hashlib
from pathlib import Path

from django.conf import settings
from django.contrib.staticfiles import finders
from django.core.exceptions import ValidationError

ASSET_ID = "synthetic-cover-v1"
LABEL = "Synthetic geometric cover"
PATH = "img/design-pilot/synthetic-cover-v1.png"
MARKER = f"design-pilot:{ASSET_ID}"
SHA256 = "747eec1cb9f901177a828ce0b0bbc31f06a22575e31a24af5d5060c2530ca954"
TEXT = "nofo--cover-page--text"
IMAGE = "nofo--cover-page--medium"


def profile_allows(*roles):
    return (
        getattr(settings, "DESIGN_PILOT_HANDOFF_ROLE", "") in roles
        and not settings.IS_PROD
        and not settings.DEBUG
        and not settings.DOCRAPTOR_API_KEY
        and settings.DATABASES["default"]["ENGINE"] == "django.db.backends.sqlite3"
    )


def verify_image():
    """Resolve only the code-owned static asset, not a path from the caller."""
    found = finders.find(PATH)
    try:
        if not found:
            raise OSError
        with Path(found).open("rb") as image:
            actual = hashlib.sha256(image.read(64 * 1024 + 1)).hexdigest()
    except OSError:
        raise ValidationError("The bundled synthetic cover image is missing.") from None
    if actual != SHA256:
        raise ValidationError(
            "The bundled synthetic cover image does not match the accepted asset."
        )
    return PATH


def selection(asset_id, alt_text):
    if asset_id != ASSET_ID:
        raise ValidationError("Choose the bundled synthetic cover image by its ID.")
    if not isinstance(alt_text, str) or not alt_text.strip() or len(alt_text) > 511:
        raise ValidationError(
            "Provide non-empty cover image alt text (at most 511 characters)."
        )
    verify_image()
    return {"id": ASSET_ID, "sha256": SHA256, "alt_text": alt_text.strip()}


def verify_selection(payload):
    if not isinstance(payload, dict) or set(payload) != {"id", "sha256", "alt_text"}:
        raise ValidationError(
            "The covered design needs an asset ID, digest and alt text."
        )
    if payload != selection(payload["id"], payload["alt_text"]):
        raise ValidationError(
            "Cover asset digest or alt text does not match the accepted asset."
        )

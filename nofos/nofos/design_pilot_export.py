"""Build a validated handoff from the current owned local candidate."""

import json
import uuid

from django.core.exceptions import ValidationError
from django.db import transaction

from . import design_handoff as handoff
from . import design_handoff_local as local
from . import design_pilot_host as host
from . import design_pilot_review as candidate_review
from .design_candidate import DesignRequestError
from .design_handoff_seal import make_envelope, verify_envelope
from .models import DesignPilotSeal


@transaction.atomic
def export_design(user, candidate_id, expected_revision, *, for_seal=False):
    run = host.owned_candidate(user, candidate_id)
    revision, _ = host.review_artifact(run)
    if expected_revision != revision:
        raise DesignRequestError(
            "This design has changed. Return to the current candidate before downloading."
        )

    return _encode_design(
        run.nofo,
        host.snapshot(run).read()["presentation"],
        revision,
        user,
        for_seal=for_seal,
    )


def _encode_design(nofo, presentation, revision, user, *, for_seal=False):
    """Encode the same handoff from a saved or an in-memory staged document."""
    if nofo.status != "draft" or nofo.archived or nofo.successor_id:
        raise handoff.HandoffValidationError(
            "Only a current local draft can be downloaded."
        )
    asset = presentation.get("cover_asset")
    layout = presentation.get("layout_stylesheet")
    if asset and nofo.inline_css:
        raise handoff.HandoffValidationError(
            "A bundled cover and a section table border cannot be handed off together. "
            "Remove the border or return to a text-only cover, then review the new version."
        )
    if asset and not for_seal:
        raise handoff.HandoffValidationError(
            "Accept and seal this design to hand off its bundled cover image."
        )
    if layout and not for_seal:
        raise handoff.HandoffValidationError(
            "Accept and seal this design to hand off its layout stylesheet."
        )
    if (
        not asset and (nofo.cover_image or nofo.cover_image_alt_text)
    ) or nofo.modifications:
        raise handoff.HandoffValidationError(
            "This handoff cannot preserve cover assets or publication changes."
        )

    document = {}
    for field in sorted(handoff.NOFO_FIELDS | handoff.INTRO_FIELDS):
        value = getattr(nofo, field)
        if value is None or (
            field == "pdf_contents_layout"
            and value == nofo._meta.get_field(field).get_default()
        ):
            continue
        document[field] = value
    # A new queryset would drop the proposal's unsaved prefetched changes.
    document["sections"] = [
        {
            **{
                field: getattr(section, field)
                for field in sorted(
                    (handoff.SECTION_FIELDS - {"subsections"}) | {"role"}
                )
            },
            "subsections": [
                {
                    field: getattr(subsection, field)
                    for field in sorted(handoff.SUBSECTION_FIELDS)
                }
                for subsection in sorted(
                    section.subsections.all(), key=lambda s: s.order
                )
            ],
        }
        for section in sorted(nofo.sections.all(), key=lambda s: s.order)
    ]

    package = {"version": handoff.V2, "source_revision": revision, "nofo": document}
    if asset:
        package.update(version=handoff.ASSET_VERSION, cover_asset=asset)
    if layout:
        package.update(
            version=handoff.STYLESHEET_VERSION, layout_stylesheet=layout["rules"]
        )
    handoff.validate(
        package, user, allow_cover_asset=for_seal, allow_stylesheet=for_seal
    )
    payload = (json.dumps(package, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    if len(payload) > handoff.MAX_BYTES:
        raise handoff.HandoffValidationError(
            "The design file is too large to hand off (256 KB maximum)."
        )
    return payload


def export_error_message(error):
    if isinstance(error, handoff.HandoffValidationError):
        return error.messages[0]
    return "Builder cannot preserve this document in an ordinary design file."


def check_ordinary_export(nofo, presentation, revision, user):
    try:
        _encode_design(nofo, presentation, revision, user)
    except ValidationError as error:
        return {"ready": False, "reason": export_error_message(error)}
    return {"ready": True}


@transaction.atomic
def seal_design(user, candidate_id, expected_revision):
    run = host.owned_candidate(user, candidate_id)
    recipient, key, _ = local.trust("issuer")
    previous = getattr(run, "seal", None)
    if previous is not None:
        if previous.acceptance.revision != expected_revision:
            raise DesignRequestError("Return to review to download the sealed version.")
        # A changed pilot trust configuration must not silently issue a new seal.
        artifact = bytes(previous.artifact)
        verify_envelope(json.loads(artifact), recipient=recipient, key=key.public_key())
        return artifact

    current = candidate_review.report(run)
    if current["revision"] != expected_revision or current["acceptance"] is None:
        raise DesignRequestError(
            "Accept the current design and resolve its findings before sealing it."
        )
    package = json.loads(
        export_design(user, candidate_id, expected_revision, for_seal=True)
    )
    transfer_id = uuid.uuid4()
    artifact = json.dumps(
        make_envelope(
            package,
            recipient=recipient,
            transfer_id=transfer_id.hex,
            candidate_id=run.pk.hex,
            evidence=current["evidence_revision"],
            key=key,
        ),
        ensure_ascii=False,
        separators=(",", ":"),
    ).encode("utf-8")
    if len(artifact) > handoff.MAX_BYTES:
        raise ValidationError("The sealed design exceeds the 256 KB upload limit.")
    DesignPilotSeal.objects.create(
        id=transfer_id,
        candidate=run,
        acceptance=current["acceptance"],
        artifact=artifact,
    )
    type(run).objects.filter(pk=run.pk).update(
        tool_token_digest=None, tool_expires_at=None
    )
    return artifact

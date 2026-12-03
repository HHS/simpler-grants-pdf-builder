"""Build a validated handoff from the current owned synthetic candidate."""

import json

from django.core.exceptions import ValidationError
from django.db import transaction

from . import design_handoff as handoff
from . import design_pilot_host as host
from .design_candidate import DesignRequestError


@transaction.atomic
def export_design(user, candidate_id, expected_revision):
    run = host.owned_candidate(user, candidate_id)
    revision, _ = host.review_artifact(run)
    if expected_revision != revision:
        raise DesignRequestError(
            "This design has changed. Return to the current candidate before downloading."
        )

    nofo = run.nofo
    if nofo.status != "draft" or nofo.archived or nofo.successor_id:
        raise ValidationError("Only a current synthetic draft can be downloaded.")
    if nofo.cover_image or nofo.cover_image_alt_text or nofo.modifications:
        raise ValidationError(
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
                for subsection in section.subsections.order_by("order")
            ],
        }
        for section in nofo.sections.order_by("order")
    ]

    package = {"version": handoff.V2, "source_revision": revision, "nofo": document}
    handoff.validate(package, user)
    payload = (json.dumps(package, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    if len(payload) > handoff.MAX_BYTES:
        raise ValidationError(
            "The design file is too large to hand off (256 KB maximum)."
        )
    return payload

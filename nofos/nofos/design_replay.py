"""Replay design settings on a normal import of the same Word source."""

import hashlib
import json
import re
from collections import defaultdict

from django.db import transaction

from . import design_pilot_host as host
from . import design_proposal as proposal
from .design_candidate import DesignCandidate, DesignRequestError
from .models import Nofo

VERSION = 1
MAX_BYTES = 16 * 1024
SHA256 = re.compile(r"[0-9a-f]{64}")
OPERATIONS = {
    "set_theme",
    "set_cover",
    "set_table_width",
    "set_page_break",
    "set_callout_style",
    "set_layout_stylesheet",
}
METADATA = (
    "title",
    "number",
    "opdiv",
    "agency",
    "subagency",
    "subagency2",
    "assistance_listing_number",
    "application_deadline",
    "tagline",
    "author",
    "subject",
    "keywords",
    "introductory_page_family",
    "introductory_content_mode",
    "before_you_begin",
)


def fingerprint(content):
    """Bind stable imported fields, not row IDs, ownership or presentation."""

    def without(record, *keys):
        return {key: value for key, value in record.items() if key not in keys}

    sections = [
        {
            **without(section, "id", "nofo", "subsections"),
            "subsections": [
                without(sub, "id", "section", "policy_language_slot")
                for sub in section["subsections"]
            ],
        }
        for section in content["sections"]
    ]
    identity = [[content["nofo"][field] for field in METADATA], sections]
    return hashlib.sha256(json.dumps(identity, sort_keys=True).encode()).hexdigest()


def _targets(content):
    """Use Builder's rendered anchors, scoped by section/subsection type."""
    by_id = {}
    candidates = defaultdict(list)

    def add(record, kind):
        anchor = record["html_id"]
        if anchor:
            by_id[record["id"]] = anchor
            candidates[kind, anchor].append(record["id"])

    for section in content["sections"]:
        add(section, "section_id")
        for sub in section["subsections"]:
            add(sub, "subsection_id")
    return by_id, {key: ids[0] for key, ids in candidates.items() if len(ids) == 1}


def encode(snapshot, *, build=""):
    """Emit current design settings from the verified saved candidate."""
    state = snapshot.read()
    content = state["content"]
    design = state["presentation"]
    if design.get("cover_asset"):
        raise DesignRequestError(
            "Switch to a text cover before downloading the design."
        )
    ids, unique = _targets(content)
    latest = {}
    for change in state["changes"]:
        operation = change["operation"]
        if operation not in {"set_table_width", "set_page_break", "set_callout_style"}:
            continue
        target = ids.get(change["target"])
        if unique.get((proposal.TARGETS[operation], target)) != change["target"]:
            raise DesignRequestError(
                "A design target is not unique in the imported Word file."
            )
        latest[operation, target] = {
            "operation": operation,
            "target": target,
            "value": change["after"],
        }
    changes = [
        {"operation": "set_theme", "value": design["theme"]},
        {"operation": "set_cover", "value": design["cover"]},
        *latest.values(),
    ]
    if layout := design.get("layout_stylesheet"):
        changes.append({"operation": "set_layout_stylesheet", "value": layout["rules"]})
    elif border := design.get("table_top_border"):
        settings = border.get("settings")
        if not settings:
            raise DesignRequestError(
                "Preview the table border again before downloading."
            )
        section = next(
            s for s in content["sections"] if s["id"] == border["section_id"]
        )
        changes.append(
            {
                "operation": "set_layout_stylesheet",
                "value": [
                    {
                        "root": f"section--{section['html_id']}",
                        "target": "table",
                        "declarations": {
                            "border-top-width": settings["width_px"],
                            "border-top-style": "solid",
                            "border-top-color": settings["color"].lower(),
                        },
                    }
                ],
            }
        )
    data = json.dumps(
        {
            "version": VERSION,
            "source_sha256": snapshot.source_sha256,
            "import_sha256": fingerprint(content),
            "source_build": build,
            "changes": changes,
        }
    ).encode()
    _changes(decode(data), content)
    return data


def decode(data):
    if len(data) > MAX_BYTES:
        raise DesignRequestError("The design settings file is too large.")
    try:
        settings = json.loads(data)
    except (ValueError, RecursionError):
        raise DesignRequestError("Choose a Builder design settings file.") from None
    if (
        not isinstance(settings, dict)
        or set(settings)
        != {"version", "source_sha256", "import_sha256", "source_build", "changes"}
        or type(settings["version"]) is not int
        or settings["version"] != VERSION
        or any(
            not isinstance(settings[key], str) or not SHA256.fullmatch(settings[key])
            for key in ("source_sha256", "import_sha256")
        )
        or not isinstance(settings["source_build"], str)
        or len(settings["source_build"]) > 64
        or not isinstance(settings["changes"], list)
        or not 1 <= len(settings["changes"]) <= proposal.MAX_CHANGES
    ):
        raise DesignRequestError("Choose a supported Builder design settings file.")
    return settings


def _changes(settings, content):
    _, unique = _targets(content)
    changes = []
    for change in settings["changes"]:
        operation = change.get("operation") if isinstance(change, dict) else None
        if not isinstance(operation, str) or operation not in OPERATIONS:
            raise DesignRequestError(
                "The file contains an unsupported design operation."
            )
        target_field = proposal.TARGETS[operation]
        fields = {"operation", "value"} | ({"target"} if target_field else set())
        if set(change) != fields:
            raise DesignRequestError("The file contains unexpected design settings.")
        adapted = {
            "operation": operation,
            "value": change["value"],
            "reason": "Replay Word design.",
        }
        if target_field:
            target = change["target"]
            if not isinstance(target, str) or (target_field, target) not in unique:
                raise DesignRequestError(
                    "A design target could not be matched uniquely."
                )
            adapted[target_field] = unique[target_field, target]
        changes.append(adapted)
    proposal.validate_changes(changes)
    return changes


def export_candidate(user, candidate_id, expected_revision, *, build=""):
    run = host.owned_candidate(user, candidate_id)
    if host.review_artifact(run)[0] != expected_revision:
        raise DesignRequestError(
            "The design has changed. Preview the current draft first."
        )
    if run.nofo.status != "draft" or run.nofo.archived or run.nofo.successor_id:
        raise DesignRequestError("Only a current local draft can be downloaded.")
    return encode(host.snapshot(run), build=build)


def apply_to_import(user, nofo, source_sha256, settings):
    """Apply inside the transaction creating the ordinary draft, not to an edit."""
    if not transaction.get_connection().in_atomic_block:
        raise RuntimeError("Design replay must run inside draft creation.")
    if source_sha256 != settings["source_sha256"]:
        raise DesignRequestError("Choose the original Word file used for this design.")
    content = json.loads(host.content_snapshot(nofo))
    if fingerprint(content) != settings["import_sha256"]:
        raise DesignRequestError(
            "This Word file imports differently here. Run Design my NOFO against this Builder release and try again."
        )
    current = DesignCandidate.create(
        str(nofo.pk),
        source_sha256,
        content,
        {
            "theme": nofo.theme,
            "cover": nofo.cover,
            "section_table_width": {
                str(section.pk): host.WIDTH_CLASS in section.html_class.split()
                for section in nofo.sections.all()
            },
        },
    )
    detached = Nofo.objects.prefetch_related("sections__subsections").get(pk=nofo.pk)
    proposed = proposal.stage_design(
        user, current, detached, _changes(settings, content)
    )
    layout = proposed.read()["presentation"].get("layout_stylesheet")
    if layout:
        host._safe_document(detached, layout=layout)
    proposal.save_design_fields(nofo, current, proposed)

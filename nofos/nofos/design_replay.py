"""Replay design settings on a normal import of the same Word source."""

import hashlib
import json
import re
from collections import defaultdict

from bloom_nofos.version import get_version
from django.conf import settings as app_settings
from django.db import transaction

from . import design_link
from . import design_pilot_host as host
from . import design_proposal as proposal
from .design_candidate import DesignCandidate, DesignRequestError
from .models import Nofo

VERSION = 1
MAX_BYTES = 16 * 1024
SHA256 = re.compile(r"[0-9a-f]{64}")
BUILD_SHA = re.compile(r"[0-9a-f]{7,64}")
RELEASE_VERSION = re.compile(r"[0-9]+\.[0-9]+\.[0-9]+")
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
SECTION_FIELDS = ("name", "order", "html_id", "html_class", "has_section_page", "role")
SUBSECTION_FIELDS = (
    "name",
    "order",
    "html_id",
    "html_class",
    "tag",
    "body",
    "callout_box",
    "callout_style",
    "policy_language_status",
)


def fingerprint(content):
    """Bind the imported content, anchors and defaults needed for replay."""
    identity = {
        "metadata": {field: content["nofo"][field] for field in METADATA},
        "sections": [
            {
                **{field: section[field] for field in SECTION_FIELDS},
                "subsections": [
                    {field: sub[field] for field in SUBSECTION_FIELDS}
                    for sub in section["subsections"]
                ],
            }
            for section in content["sections"]
        ],
    }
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


def encode(snapshot, *, build="", link_suggestion=None):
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
        section_id = border.get("section_id")
        anchor = ids.get(section_id)
        if not anchor or unique.get(("section_id", anchor)) != section_id:
            raise DesignRequestError(
                "The table border's section is missing or ambiguous. Review the border and download the design again."
            )
        changes.append(
            {
                "operation": "set_layout_stylesheet",
                "value": [
                    {
                        "root": f"section--{anchor}",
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
            **({"link_suggestion": link_suggestion} if link_suggestion else {}),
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
        or set(settings) - {"link_suggestion"}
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


def export_candidate(
    user, candidate_id, expected_revision, *, build="", link_suggestion=None
):
    run = host.owned_candidate(user, candidate_id)
    if host.review_artifact(run)[0] != expected_revision:
        raise DesignRequestError(
            "The design has changed. Preview the current draft first."
        )
    if run.nofo.status != "draft" or run.nofo.archived or run.nofo.successor_id:
        raise DesignRequestError("Only a current local draft can be downloaded.")
    if link_suggestion is not None:
        design_link.review(run.nofo, link_suggestion)
    return encode(
        host.snapshot(run),
        build=build or _current_build(),
        link_suggestion=link_suggestion,
    )


def _build_label(value):
    if not isinstance(value, str):
        return ""
    if BUILD_SHA.fullmatch(value):
        return value[:12]
    return value if RELEASE_VERSION.fullmatch(value) else ""


def _current_build():
    return (
        _build_label(app_settings.GITHUB_SHA)
        or _build_label(get_version())
        or "unknown"
    )


def _drift_message(source_build):
    source = _build_label(source_build) or "unknown"
    receiving = _current_build()
    return (
        "This Word file imports differently here. Run Design my NOFO against the "
        f"receiving Builder again. Design build: {source}. Receiving Builder: {receiving}. "
        "If the builds match, check that the Word import options and group defaults match."
    )


def apply_to_import(user, nofo, source_sha256, settings):
    """Apply inside the transaction creating the ordinary draft, not to an edit."""
    if not transaction.get_connection().in_atomic_block:
        raise RuntimeError("Design replay must run inside draft creation.")
    if source_sha256 != settings["source_sha256"]:
        raise DesignRequestError("Choose the original Word file used for this design.")
    content = json.loads(host.content_snapshot(nofo))
    if fingerprint(content) != settings["import_sha256"]:
        raise DesignRequestError(_drift_message(settings["source_build"]))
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

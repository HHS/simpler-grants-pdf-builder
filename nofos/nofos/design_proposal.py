"""Atomic, locally scoped presentation proposals for a synthetic candidate."""

import hashlib
import json
from dataclasses import dataclass

from django.core.exceptions import ValidationError
from django.db import connection, transaction
from django.http import Http404
from django.utils.crypto import constant_time_compare

from . import design_pilot_host as host
from . import design_table_border as table_border
from .design_candidate import (
    DesignCandidate,
    DesignRequestError,
    apply_design_request,
    record_change,
)
from .forms import NofoThemeOptionsForm
from .models import DesignPilotCandidate, Nofo

VERSION = 1
MAX_CHANGES = 12
MAX_BYTES = 8192
TEXT_COVER = "nofo--cover-page--text"
BREAK = "page-break-before"
TARGETS = {
    "set_theme": None,
    "set_cover": None,
    "set_table_width": "section_id",
    "set_page_break": "subsection_id",
    "set_callout_style": "subsection_id",
    "set_table_top_border": "section_id",
}


def _read_only(execute, sql, params, many, context):
    # The pilot runs on SQLite. In particular, do not allow lazily initialized
    # Constance defaults to write during preflight.
    if sql.split(None, 1)[0].upper() != "SELECT":
        raise DesignRequestError("Preflight could not render without a database write.")
    return execute(sql, params, many, context)


def _page_break_target(sub):
    return (
        bool(sub.tag)
        and not sub.callout_box
        and not sub.section.is_introduction
        and sub.name.lower() != "basic information"
        and sub.html_class in ("", BREAK)
    )


def _callout_target(sub):
    return (
        sub.callout_box
        and not sub.name
        and not sub.tag
        and not sub.section.is_introduction
        and sub.callout_style in ("box", "note")
    )


def describe(run):
    try:
        host.require_unsealed(run)
    except DesignRequestError:
        return {"supported": False}
    sections = run.nofo.sections.prefetch_related("subsections")
    return {
        "supported": True,
        "version": VERSION,
        "max_changes": MAX_CHANGES,
        "max_bytes": MAX_BYTES,
        "covers": [TEXT_COVER],
        "table_top_border": {
            "max_rules": 1,
            "width_px": [1, 2, 3, 4],
            "color_format": "#rrggbb",
            "sections": [
                {"section_id": str(section.pk), "name": section.name}
                for section in sections
                if not section.is_introduction
                and table_border.SLUG.fullmatch(section.html_id or "")
            ],
        },
        "page_break_targets": [
            {
                "subsection_id": str(sub.pk),
                "name": sub.name,
                "enabled": sub.html_class == BREAK,
            }
            for section in sections
            for sub in section.subsections.all()
            if _page_break_target(sub)
        ],
        "callout_targets": [
            {
                "subsection_id": str(sub.pk),
                "section_id": str(section.pk),
                "order": sub.order,
                "style": sub.callout_style,
                "choices": ["box", "note"],
            }
            for section in sections
            for sub in section.subsections.all()
            if _callout_target(sub)
        ],
    }


def _validate_request(command):
    if (
        not isinstance(command, dict)
        or set(command) != {"version", "expected_revision", "changes"}
        or type(command["version"]) is not int
        or command["version"] != VERSION
        or not isinstance(command["expected_revision"], str)
        or not isinstance(command["changes"], list)
        or not 1 <= len(command["changes"]) <= MAX_CHANGES
    ):
        raise DesignRequestError(
            "Expected a version 1 proposal for the current revision."
        )
    seen = set()
    for change in command["changes"]:
        if not isinstance(change, dict) or not isinstance(change.get("operation"), str):
            raise DesignRequestError("Every change must name a supported operation.")
        operation = change["operation"]
        if operation not in TARGETS:
            raise DesignRequestError("Unknown presentation operation.")
        target_field = TARGETS[operation]
        fields = {"operation", "value", "reason"}
        if target_field:
            fields.add(target_field)
        if (
            set(change) != fields
            or not isinstance(change["reason"], str)
            or not change["reason"].strip()
            or len(change["reason"]) > 500
            or (target_field and not isinstance(change[target_field], str))
        ):
            raise DesignRequestError("A change has missing or invalid fields.")
        key = (
            operation,
            None if operation == "set_table_top_border" else change.get(target_field),
        )
        if key in seen:
            raise DesignRequestError("A proposal may change each setting only once.")
        seen.add(key)


def _stage(run, current, detached, changes):
    updated = current
    sections = {str(s.pk): s for s in detached.sections.all()}
    subsections = {
        str(sub.pk): sub
        for section in sections.values()
        for sub in section.subsections.all()
    }
    design = current.read()["presentation"]
    requested_theme = next(
        (c["value"] for c in changes if c["operation"] == "set_theme"), design["theme"]
    )
    requested_cover = next(
        (c["value"] for c in changes if c["operation"] == "set_cover"), design["cover"]
    )
    if any(c["operation"] in {"set_theme", "set_cover"} for c in changes):
        if not isinstance(requested_theme, str) or requested_cover != TEXT_COVER:
            raise DesignRequestError("Only the text-only cover is supported.")
        form = NofoThemeOptionsForm(
            data={"theme": requested_theme, "cover": requested_cover},
            instance=detached,
            user=run.owner,
            include_contents_layout=False,
        )
        try:
            form.fields["theme"].clean(requested_theme)
            form.fields["cover"].clean(requested_cover)
        except ValidationError:
            raise DesignRequestError(
                "Theme or cover is not an available editor choice."
            ) from None

    for change in changes:
        operation = change["operation"]
        value = change["value"]
        if operation == "set_table_top_border":
            key = change["section_id"]
            if key not in sections:
                raise DesignRequestError("Section is not in this candidate.")
            state = updated.read()
            design = state["presentation"]
            if state["content"]["nofo"]["inline_css"]:
                raise DesignRequestError(
                    "An existing custom stylesheet cannot be replaced by a proposal."
                )
            before = design.pop("table_top_border", None)
            if value is None:
                if before and before["section_id"] != key:
                    raise DesignRequestError(
                        "The saved border belongs to a different section."
                    )
                after = None
            else:
                after = {
                    "section_id": key,
                    "css": table_border.compile_rule(sections[key], value),
                }
                design["table_top_border"] = after
            updated = record_change(
                updated,
                design,
                operation,
                key,
                before["css"] if before else "",
                after["css"] if after else "",
                change["reason"],
            )
            continue
        if operation in {"set_theme", "set_cover", "set_table_width"}:
            updated = apply_design_request(
                updated,
                {
                    **change,
                    "candidate_id": str(run.pk),
                    "expected_revision": updated.revision,
                },
                choices={"theme": [requested_theme], "cover": [requested_cover]},
            )
            continue

        key = change["subsection_id"]
        sub = subsections.get(key)
        if sub is None:
            raise DesignRequestError("Subsection is not in this candidate.")
        if operation == "set_page_break":
            if type(value) is not bool or not _page_break_target(sub):
                raise DesignRequestError(
                    "Choose an eligible subsection heading and a boolean page break."
                )
            field = "html_class"
            before = sub.html_class == BREAK
            replacement = BREAK if value else ""
        else:
            if not _callout_target(sub) or value not in ("box", "note"):
                raise DesignRequestError(
                    "Choose an existing headingless body callout and box or note."
                )
            field = "callout_style"
            before = sub.callout_style
            replacement = value
        if before == value:
            continue
        setattr(sub, field, replacement)
        try:
            sub.clean()
        except ValidationError:
            raise DesignRequestError(
                "The subsection would be invalid in Builder."
            ) from None
        design = updated.read()["presentation"]
        design.setdefault("subsection_design", {}).setdefault(key, {})[
            field
        ] = replacement
        updated = record_change(
            updated, design, operation, key, before, value, change["reason"]
        )

    design = updated.read()["presentation"]
    detached.theme, detached.cover = design["theme"], design["cover"]
    detached.inline_css = _inline_css(updated, design)
    for key, section in sections.items():
        section.html_class = host.section_width_classes(
            section.html_class, design["section_table_width"][key]
        )
    return updated


def _inline_css(candidate, design):
    border = design.get("table_top_border")
    return (
        border["css"]
        if border
        else json.loads(candidate.content_json)["nofo"]["inline_css"]
    )


@dataclass(frozen=True)
class Preview:
    run: DesignPilotCandidate
    current: DesignCandidate
    proposed: DesignCandidate
    html: str
    result_revision: str
    receipt: str

    def response(self):
        return {
            "preview_digest": self.receipt,
            "html": self.html,
            "changes": self.proposed.read()["changes"][self.current.sequence :],
            "limits": [
                "HTML only; does not verify PDF pagination.",
                "No human acceptance or transfer.",
            ],
        }


@transaction.atomic
def preflight(user, candidate_id, command):
    _validate_request(command)
    with connection.execute_wrapper(_read_only):
        run = host.owned_candidate(user, candidate_id)
        host.require_unsealed(run)
        revision, _ = host.review_artifact(run)
        if command["expected_revision"] != revision:
            raise DesignRequestError(
                "Candidate or render inputs changed; read and preview again."
            )
        current = host.snapshot(run)
        detached = Nofo.objects.prefetch_related("sections__subsections").get(
            pk=run.nofo_id
        )
        proposed = _stage(run, current, detached, command["changes"])
        html = host._safe_document(detached)
        fresh = host.owned_candidate(user, candidate_id)
        if host.review_artifact(fresh)[0] != revision:
            raise DesignRequestError(
                "Candidate or render inputs changed; read and preview again."
            )
        result_revision = host.render_revision(
            run, proposed, html, host._render_inputs()
        )
    receipt = hashlib.sha256(
        json.dumps([str(run.pk), command, result_revision], sort_keys=True).encode()
    ).hexdigest()
    return Preview(run, current, proposed, html, result_revision, receipt)


@transaction.atomic
def apply(user, candidate_id, command, receipt):
    checked = preflight(user, candidate_id, command)
    if not isinstance(receipt, str) or not constant_time_compare(
        receipt, checked.receipt
    ):
        raise DesignRequestError("The submitted proposal does not match the preview.")
    run, current, proposed = checked.run, checked.current, checked.proposed
    if proposed == current:
        return run
    if not DesignPilotCandidate.objects.filter(
        pk=run.pk, revision=current.revision, seal__isnull=True
    ).update(
        presentation_json=proposed.presentation_json,
        changes_json=proposed.changes_json,
        revision=proposed.revision,
        sequence=proposed.sequence,
    ):
        raise DesignRequestError("Candidate changed before saving; preview again.")

    design = proposed.read()["presentation"]
    previous = current.read()["presentation"]
    for scope in ("theme", "cover"):
        if design[scope] != previous[scope]:
            setattr(run.nofo, scope, design[scope])
    if (design["theme"], design["cover"]) != (previous["theme"], previous["cover"]):
        run.nofo.save(update_fields=["theme", "cover"])
    if design.get("table_top_border") != previous.get("table_top_border"):
        run.nofo.inline_css = _inline_css(proposed, design)
        run.nofo.save(update_fields=["inline_css"])
    changed_sections = {
        key
        for key, value in design["section_table_width"].items()
        if previous["section_table_width"][key] != value
    }
    for section in run.nofo.sections.all():
        if str(section.pk) in changed_sections:
            section.html_class = host.section_width_classes(
                section.html_class, design["section_table_width"][str(section.pk)]
            )
            section.save(update_fields=["html_class"])
        for sub in section.subsections.all():
            key = str(sub.pk)
            fields = {
                field: value
                for field, value in design.get("subsection_design", {})
                .get(key, {})
                .items()
                if previous.get("subsection_design", {}).get(key, {}).get(field)
                != value
            }
            if fields:
                for field, value in fields.items():
                    setattr(sub, field, value)
                sub.save(update_fields=list(fields))
    try:
        saved = host.owned_candidate(user, candidate_id)
    except Http404:
        raise DesignRequestError("Candidate ownership changed before saving.") from None
    if host.review_artifact(saved) != (checked.result_revision, checked.html):
        raise DesignRequestError(
            "The saved result differed from preflight; no changes were saved."
        )
    return saved

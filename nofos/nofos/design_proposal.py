"""Atomic, locally scoped presentation proposals for a synthetic candidate."""

import hashlib
import json
from dataclasses import dataclass

from django.core.exceptions import ValidationError
from django.db import connection, transaction
from django.http import Http404
from django.utils.crypto import constant_time_compare

from . import design_cover_asset as pilot_cover
from . import design_layout_stylesheet as stylesheet
from . import design_pilot_host as host
from . import design_table_border as table_border
from .design_candidate import (
    DesignCandidate,
    DesignRequestError,
    apply_design_request,
    record_change,
    require_handoff_recovery_slot,
)
from .design_pilot_export import check_ordinary_export
from .forms import NofoThemeOptionsForm
from .models import DesignPilotCandidate, Nofo

VERSION = 1
MAX_CHANGES = 12
MAX_BYTES = 8192
TEXT_COVER = pilot_cover.TEXT
BREAK = "page-break-before"
TARGETS = {
    "set_theme": None,
    "set_cover": None,
    "set_cover_asset": None,
    "set_table_width": "section_id",
    "set_page_break": "subsection_id",
    "set_callout_style": "subsection_id",
    "set_table_top_border": "section_id",
    "set_layout_stylesheet": None,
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
    cover_assets = []
    if pilot_cover.profile_allows("issuer"):
        try:
            pilot_cover.verify_image()
        except ValidationError:
            pass
        else:
            cover_assets = [{"id": pilot_cover.ASSET_ID, "label": pilot_cover.LABEL}]
    return {
        "supported": True,
        "version": VERSION,
        "max_changes": MAX_CHANGES,
        "max_bytes": MAX_BYTES,
        "covers": [TEXT_COVER],
        "layout_stylesheet": stylesheet.catalog(
            stylesheet.roots(s.html_id for s in sections if not s.is_introduction)
        ),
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
        "cover_assets": cover_assets,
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
            "set_cover" if operation == "set_cover_asset" else operation,
            None if operation == "set_table_top_border" else change.get(target_field),
        )
        if key in seen:
            raise DesignRequestError("A proposal may change each setting only once.")
        seen.add(key)


def stage_design(user, current, detached, changes):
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
    asset_change = next(
        (c for c in changes if c["operation"] == "set_cover_asset"), None
    )
    if asset_change:
        if not pilot_cover.profile_allows("issuer"):
            raise DesignRequestError(
                "Cover assets are only available in the local issuer profile."
            )
        requested_cover = pilot_cover.IMAGE
    if asset_change or any(
        c["operation"] in {"set_theme", "set_cover"} for c in changes
    ):
        if not isinstance(requested_theme, str) or (
            any(c["operation"] == "set_cover" for c in changes)
            and requested_cover != TEXT_COVER
        ):
            raise DesignRequestError(
                "Use the bundled asset operation for an image cover."
            )
        form = NofoThemeOptionsForm(
            data={"theme": requested_theme, "cover": requested_cover},
            instance=detached,
            user=user,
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
        if operation == "set_layout_stylesheet":
            state = updated.read()
            design = state["presentation"]
            if state["content"]["nofo"]["inline_css"] or design.get("table_top_border"):
                raise DesignRequestError(
                    "Remove the existing table border or custom CSS before setting a layout stylesheet."
                )
            before = design.pop("layout_stylesheet", None)
            after = None
            if value != []:
                css = stylesheet.compile_rules(
                    value,
                    allowed_roots=stylesheet.roots(
                        s.html_id for s in sections.values() if not s.is_introduction
                    ),
                )
                after = {"rules": value, "css": css}
                design["layout_stylesheet"] = after
            updated = record_change(
                updated,
                design,
                operation,
                "document",
                before["css"] if before else "",
                after["css"] if after else "",
                change["reason"],
            )
            continue
        if operation == "set_table_top_border":
            key = change["section_id"]
            if key not in sections:
                raise DesignRequestError("Section is not in this candidate.")
            state = updated.read()
            design = state["presentation"]
            if design.get("layout_stylesheet"):
                raise DesignRequestError(
                    "Use the layout stylesheet to design tables in this candidate."
                )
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
                    "settings": value,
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
        if operation in {"set_cover", "set_cover_asset"}:
            design = updated.read()["presentation"]
            before = design.pop("cover_asset", None)
            if operation == "set_cover_asset":
                if not isinstance(value, dict) or set(value) != {"id", "alt_text"}:
                    raise DesignRequestError("Provide the cover asset ID and alt text.")
                try:
                    after = pilot_cover.selection(value["id"], value["alt_text"])
                except ValidationError as exc:
                    raise DesignRequestError(exc.messages[0]) from None
                design["cover_asset"] = after
            else:
                after = None
            design["cover"] = requested_cover
            updated = record_change(
                updated,
                design,
                operation,
                "cover",
                before or pilot_cover.TEXT,
                after or pilot_cover.TEXT,
                change["reason"],
            )
            continue
        if operation in {"set_theme", "set_table_width"}:
            updated = apply_design_request(
                updated,
                {
                    **change,
                    "candidate_id": current.candidate_id,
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

    require_handoff_recovery_slot(updated)
    design = updated.read()["presentation"]
    if design.get("layout_stylesheet") and design.get("cover_asset"):
        raise DesignRequestError(
            "Use a text-only cover with the layout stylesheet for signed handoff."
        )
    for field, value in _document_design(updated, design).items():
        setattr(detached, field, value)
    for key, section in sections.items():
        section.html_class = host.section_width_classes(
            section.html_class, design["section_table_width"][key]
        )
    return updated


def _document_design(candidate, design):
    asset = design.get("cover_asset")
    css = design.get("layout_stylesheet") or design.get("table_top_border")
    return {
        "theme": design["theme"],
        "cover": design["cover"],
        "cover_image": pilot_cover.MARKER if asset else "",
        "cover_image_alt_text": asset["alt_text"] if asset else "",
        "inline_css": (
            css["css"]
            if css
            else json.loads(candidate.content_json)["nofo"]["inline_css"]
        ),
    }


@dataclass(frozen=True)
class Preview:
    run: DesignPilotCandidate
    current: DesignCandidate
    proposed: DesignCandidate
    html: str
    result_revision: str
    receipt: str
    ordinary_export: dict | None

    def response(self):
        return {
            "preview_digest": self.receipt,
            "html": self.html,
            "changes": self.proposed.read()["changes"][self.current.sequence :],
            "ordinary_export": self.ordinary_export,
            "limits": [
                "HTML only; does not verify PDF pagination.",
                "No human acceptance or transfer.",
            ],
        }


@transaction.atomic
def preflight(user, candidate_id, command, *, check_export=True):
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
        proposed = stage_design(user, current, detached, command["changes"])
        presentation = proposed.read()["presentation"]
        html = host._safe_document(
            detached, layout=presentation.get("layout_stylesheet")
        )
        fresh = host.owned_candidate(user, candidate_id)
        if host.review_artifact(fresh)[0] != revision:
            raise DesignRequestError(
                "Candidate or render inputs changed; read and preview again."
            )
        result_revision = host.render_revision(
            run, proposed, html, host._render_inputs()
        )
        ordinary_export = (
            check_ordinary_export(detached, presentation, result_revision, user)
            if check_export
            else None
        )
    receipt = hashlib.sha256(
        json.dumps([str(run.pk), command, result_revision], sort_keys=True).encode()
    ).hexdigest()
    return Preview(
        run, current, proposed, html, result_revision, receipt, ordinary_export
    )


@transaction.atomic
def apply(user, candidate_id, command, receipt):
    checked = preflight(user, candidate_id, command, check_export=False)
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

    save_design_fields(run.nofo, current, proposed)
    try:
        saved = host.owned_candidate(user, candidate_id)
    except Http404:
        raise DesignRequestError("Candidate ownership changed before saving.") from None
    if host.review_artifact(saved) != (checked.result_revision, checked.html):
        raise DesignRequestError(
            "The saved result differed from preflight; no changes were saved."
        )
    return saved


def save_design_fields(nofo, current, proposed):
    """Persist only staged design fields inside the caller's transaction."""
    design = proposed.read()["presentation"]
    previous = current.read()["presentation"]
    document_fields = {
        field: value
        for field, value in _document_design(proposed, design).items()
        if getattr(nofo, field) != value
    }
    if document_fields:
        for field, value in document_fields.items():
            setattr(nofo, field, value)
        nofo.save(update_fields=list(document_fields))
    changed_sections = {
        key
        for key, value in design["section_table_width"].items()
        if previous["section_table_width"][key] != value
    }
    for section in nofo.sections.all():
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

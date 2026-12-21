import json
import re
import uuid
from collections import OrderedDict

from constance import config
from django.contrib.auth import get_user_model
from django.contrib.contenttypes.models import ContentType
from django.core.exceptions import ValidationError
from django.core.validators import validate_email
from django.db.models import Q
from easyaudit.models import CRUDEvent

from .models import DocumentAuditEvent, Subsection


def deduplicate_audit_events_by_day_and_object(events):
    """
    Deduplicate audit events so that only the most recent event
    for a given object (type + description) on a given day is kept.

    Args:
        events (list of dict): A list of audit event dictionaries, each with
        'object_type', 'object_description', and 'timestamp' keys.

    Returns:
        list: Deduplicated list of events, keeping the latest per object per day.
    """
    deduplicated = OrderedDict()

    for event in events:
        key = (
            event["object_type"],
            event["object_description"],
            event["timestamp"].date(),  # Use only the date
        )
        deduplicated[key] = event  # Overwrites earlier events on same object + day

    return list(deduplicated.values())


def remove_model_from_description(description, model_name):
    return re.sub(
        r"\(" + re.escape(model_name) + r"\)", "", description, flags=re.IGNORECASE
    )


def format_audit_event(event, formatting_options=None):
    """
    Takes a CRUDEvent and returns a formatted dictionary for display in the UI.
    Includes enhanced labels and object details.
    """
    BASE_DOCUMENT_TYPES = ["nofo", "contentguide", "contentguideinstance"]

    def format_name(field_name):
        return " ".join(word.title() for word in field_name.split("_"))

    formatting_options = formatting_options or {}
    SubsectionModel = formatting_options.get("SubsectionModel", Subsection)
    document_display_prefix = formatting_options.get("document_display_prefix", "NOFO")

    event_details = {
        "event_id": event.id,
        "event_type": event.get_event_type_display(),
        "object_type": event.content_type.model.title(),
        "object_description": event.object_repr,
        "user": event.user,
        "timestamp": event.datetime,
        "raw_event": event,
    }

    # Get html_id if it's available (safe fallback)
    try:
        event_details["object_html_id"] = (
            json.loads(event.object_json_repr)[0].get("fields", {}).get("html_id", "")
        )
    except Exception:
        event_details["object_html_id"] = ""

    # Improve object description for subsection edits
    if event.content_type.model.endswith("subsection"):
        event_details["object_exists"] = False
        try:
            if "subsections" in formatting_options:
                subsection = formatting_options["subsections"].get(event.object_id)
                if subsection is None:
                    raise SubsectionModel.DoesNotExist
            else:
                subsection = SubsectionModel.objects.select_related("section").get(
                    id=event.object_id
                )
            name = subsection.name or "#{}".format(subsection.order)
            event_details["object_description"] = f"{subsection.section.name} - {name}"
            event_details["object_exists"] = True
        except SubsectionModel.DoesNotExist:
            pass

    # Handle custom audit events
    changed_fields = safe_get_changed_fields(event)
    if changed_fields:
        event_details["changed_fields"] = changed_fields
        if isinstance(changed_fields, dict):
            # Handle custom actions
            if "action" in changed_fields:
                event_details["object_description"] = remove_model_from_description(
                    event_details["object_description"],
                    event.content_type.model,
                )
                action = changed_fields["action"]
                if action == "nofo_import":
                    event_details["event_type"] = f"{document_display_prefix} imported"
                elif action == "nofo_print":
                    event_details["event_type"] = f"{document_display_prefix} printed"
                    if "print_mode" in changed_fields:
                        event_details[
                            "event_type"
                        ] += f" ({changed_fields['print_mode'][0]} mode)"
                elif action == "nofo_reimport":
                    event_details["event_type"] = (
                        f"{document_display_prefix} re-imported"
                    )

            # Improve object description for Nofo field changes if changed_fields is not empty
            elif event.content_type.model in BASE_DOCUMENT_TYPES:
                field_name = next(iter(changed_fields.keys()))
                event_details["object_description"] = format_name(field_name)

    # Still do event object formatting for "created" (event_type == 1) events
    elif event.event_type == 1:
        if event.content_type.model in BASE_DOCUMENT_TYPES:
            # Remove '([model])' in object repr string, to ensure consistency with display name
            event_details["object_description"] = remove_model_from_description(
                event_details["object_description"],
                event.content_type.model,
            )
    return event_details


def get_audit_events_for_nofo(nofo, reverse=True):
    return get_audit_events_for_document(
        nofo,
        document_model="nofo",
        section_model="section",
        subsection_model="subsection",
        reverse=reverse,
    )


def _legacy_audit_events_for_document(
    document, document_model, section_model, subsection_model, reverse=True
):
    """
    Return all audit events related to the given NOFO: the NOFO object,
    its sections, and its subsections.
    """

    def _filter_events(events):
        """
        Remove events that should not be displayed to the user:
            - where 'changed_fields' is null
            - where only excluded fields were changed. These are excluded because they are
                either not relevant to the user (e.g. updated, status) or can never be
                changed after initial update (e.g. filename, conditional_questions).
        """
        EXCLUDED_FIELDS = set(
            [
                "updated",
                "status",
                "hidden",
                "optional",
                "conditional_questions",
                "filename",
            ]
        )
        filtered_events = []
        for event in events:
            # Include all CREATED/DELETE events
            if event.event_type != CRUDEvent.UPDATE:
                filtered_events.append(event)
                continue

            # Exclude UPDATE events with changed fields == 'null'
            if event.changed_fields == "null" or not event.changed_fields:
                continue

            # Exclude UPDATE events that only changed excluded fields
            changed = safe_get_changed_fields(event)
            changed_keys = set(changed.keys())
            if changed_keys and changed_keys.issubset(EXCLUDED_FIELDS):
                continue

            # Otherwise, include
            filtered_events.append(event)

        return filtered_events

    # Get audit events for the NOFO
    document_events = CRUDEvent.objects.filter(
        object_id=document.id, content_type__model=document_model
    )
    document_events = _filter_events(document_events)

    # Get audit events for Sections
    section_ids = list(document.sections.values_list("id", flat=True))
    section_events = CRUDEvent.objects.filter(
        object_id__in=[str(sid) for sid in section_ids],
        content_type__model=section_model,
    )
    section_events = _filter_events(section_events)

    # Get audit events for Subsections (even if they have been deleted)
    subsection_filter = Q()
    for section_id in section_ids:
        subsection_filter |= Q(object_json_repr__contains=str(section_id))

    subsection_events = (
        CRUDEvent.objects.filter(content_type__model=subsection_model).filter(
            subsection_filter
        )
        if section_ids
        else CRUDEvent.objects.none()
    )

    subsection_events = _filter_events(subsection_events)

    # Sort and combine all events. If key datetime is the same, order by event type
    def sort_key(event):
        """
        Sort by datetime first (excluding seconds/ms), then prioritize nofo_import events.
        When datetime is equal (same minute), nofo_import actions should come first.
        """
        # Truncate datetime to minute level (exclude microseconds)
        dt_truncated = event.datetime.replace(second=0, microsecond=0)

        # For events in the same minute, sort based on custom event priority:
        # 1. nofo_import events (priority 0)
        # 2. create events
        # 3. update events
        # 4. delete events
        if event.event_type == CRUDEvent.DELETE:
            event_priority = 3
        elif event.event_type == CRUDEvent.UPDATE:
            event_priority = 2
        elif event.event_type == CRUDEvent.CREATE:
            event_priority = 1

        changed_fields = safe_get_changed_fields(event)
        if (
            changed_fields
            and isinstance(changed_fields, dict)
            and changed_fields.get("action") == "nofo_import"
        ):
            event_priority = 0

        # Return tuple: (datetime_truncated, priority_flag)
        # Lower priority_flag means higher priority, so comes first in sorting
        return (dt_truncated, event_priority)

    combined_events = (
        list(document_events) + list(section_events) + list(subsection_events)
    )
    return sorted(combined_events, key=sort_key, reverse=reverse)


def document_audit_entries(document, reverse=True):
    """Indexed, payload-free scope shared by paginated and full-history consumers."""
    content_type = ContentType.objects.get_for_model(document)
    ordering = ("-datetime", "-event_id") if reverse else ("datetime", "event_id")
    return DocumentAuditEvent.objects.filter(
        document_content_type=content_type, document_id=document.pk, visible=True
    ).order_by(*ordering)


def _load_audit_events(event_ids):
    events = CRUDEvent.objects.select_related("content_type", "user").in_bulk(event_ids)
    return [events[event_id] for event_id in event_ids if event_id in events]


def get_audit_events_page(document, offset=0, limit=25):
    """Use bounded indexed reads after cutover; retain legacy reads until then."""
    if not config.DOCUMENT_HISTORY_INDEX_ENABLED:
        names = {
            "nofo": ("nofo", "section", "subsection"),
            "contentguide": (
                "contentguide",
                "contentguidesection",
                "contentguidesubsection",
            ),
            "contentguideinstance": (
                "contentguideinstance",
                "contentguidesection",
                "contentguidesubsection",
            ),
        }
        return _legacy_audit_events_for_document(
            document, *names[document._meta.model_name]
        )[offset : offset + limit + 1]
    ids = list(
        document_audit_entries(document).values_list("event_id", flat=True)[
            offset : offset + limit + 1
        ]
    )
    return _load_audit_events(ids)


def get_audit_events_for_document(
    document, document_model, section_model, subsection_model, reverse=True
):
    """Full history for explicit full-history consumers, without global JSON searches.

    Model-name arguments remain for compatibility. The actual document content type
    scopes ownership, including the separate Composer and Writer document families.
    Interactive history pages must use get_audit_events_page instead.
    """
    if not config.DOCUMENT_HISTORY_INDEX_ENABLED:
        return _legacy_audit_events_for_document(
            document, document_model, section_model, subsection_model, reverse=reverse
        )
    return _load_audit_events(
        list(
            document_audit_entries(document, reverse=reverse).values_list(
                "event_id", flat=True
            )
        )
    )


def _deleted_user_email(payload, user_id):
    """Accept only the deleted account's structured email, never its display string."""
    try:
        [snapshot] = json.loads(payload)
        if (
            snapshot["model"] != get_user_model()._meta.label_lower
            or str(snapshot["pk"]) != user_id
        ):
            return None
        email = snapshot["fields"]["email"]
        if not isinstance(email, str):
            return None
        validate_email(email)
        return email
    except (ValueError, TypeError, KeyError, ValidationError, RecursionError):
        return None


def annotate_removed_users(rows):
    """Resolve only the removed actors on this page in one batched lookup."""
    removed = {}
    for row in rows:
        event = row["raw_event"]
        if event.user_id is None and event.user_pk_as_string:
            row["user_removed"] = True
            removed.setdefault(event.user_pk_as_string, []).append(row)
    if not removed:
        return

    # The deleted account is the object. The actor on this record may be an admin.
    deletions = (
        CRUDEvent.objects.filter(
            content_type=ContentType.objects.get_for_model(get_user_model()),
            event_type=CRUDEvent.DELETE,
            object_id__in=removed.keys(),
        )
        .order_by()
        .values_list("object_id", "datetime", "object_json_repr")
    )
    matches = {}
    for user_id, deleted_at, payload in deletions:
        # Multiple deletions for an ID make attribution ambiguous.
        matches[user_id] = None if user_id in matches else (deleted_at, payload)
    for user_id, match in matches.items():
        if match:
            deleted_at, payload = match
            email = _deleted_user_email(payload, user_id)
            for row in removed[user_id]:
                if row["timestamp"] <= deleted_at:
                    row["removed_user_email"] = email


def audit_event_formatting_options(events, options=None):
    """Batch live subsection labels; deleted objects retain their audit description."""
    options = dict(options or {})
    subsection_model = options.get("SubsectionModel", Subsection)
    ids = [
        event.object_id
        for event in events
        if event.content_type.model == subsection_model._meta.model_name
    ]
    # Audit object IDs are strings. Invalid historical IDs must not break the page.
    valid_ids = []
    for object_id in ids:
        try:
            valid_ids.append(uuid.UUID(object_id))
        except (ValueError, TypeError, AttributeError):
            continue
    options["subsections"] = {
        str(subsection.pk): subsection
        for subsection in subsection_model.objects.select_related("section").filter(
            pk__in=valid_ids
        )
    }
    return options


def get_audit_event_by_id(event_id):
    """
    Retrieve a CRUDEvent by its ID.
    """
    try:
        event = CRUDEvent.objects.get(id=event_id)
        return event
    except CRUDEvent.DoesNotExist:
        return None


def safe_get_changed_fields(event):
    """
    Safely parse the changed_fields of a CRUDEvent.
    Returns an empty dict if parsing fails.
    """
    try:
        changed = json.loads(event.changed_fields) if event.changed_fields else {}
        return changed if isinstance(changed, dict) else {}
    except Exception:
        return {}

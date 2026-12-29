"""Keep the team list independent of the size of document audit history."""

import json

from django.db.models import Q
from easyaudit.middleware.easyaudit import get_current_request
from easyaudit.models import CRUDEvent

from .history_index import EXCLUDED_FIELDS
from .models import MetricsActor

# Imports and prints also save models. Only count changes from editor requests.
EDITOR_ACTIONS = {
    "nofo_check_links",
    "nofo_find_replace",
    "nofo_remove_page_breaks",
    "nofo_modifications",
    "nofo_upload_cover_image",
    "nofo_delete_cover_image",
}


def parse_changes(fields):
    try:
        changes = json.loads(fields)
    except (TypeError, ValueError):
        return {}
    return changes if isinstance(changes, dict) else {}


def changed_content(changes):
    if "action" in changes:
        return False
    return bool(
        changes.keys() - EXCLUDED_FIELDS - {"updated_by", "archived", "successor"}
    )


def advance_last_edit(user_id, when, using="default"):
    # Overlapping requests and historical backfills must never move a date backward.
    return (
        MetricsActor.objects.using(using)
        .filter(
            Q(last_edited_at__isnull=True) | Q(last_edited_at__lt=when), user_id=user_id
        )
        .update(last_edited_at=when)
    )


def record_edit(event, using):
    """Called for attributed NOFO, section and subsection audit writes only."""
    request = get_current_request()
    match = getattr(request, "resolver_match", None)
    if not match or match.namespace != "nofos" or request.method != "POST":
        return
    name = match.url_name or ""
    if not (
        name.startswith(("nofo_edit", "section_", "subsection_"))
        or name in EDITOR_ACTIONS
    ):
        return
    if event.event_type == CRUDEvent.UPDATE:
        if not changed_content(parse_changes(event.changed_fields)):
            return
    elif event.event_type not in (CRUDEvent.CREATE, CRUDEvent.DELETE):
        return
    advance_last_edit(event.user_id, event.datetime, using)

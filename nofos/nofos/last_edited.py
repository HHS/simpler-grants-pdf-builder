"""Keep the team list independent of the size of document audit history."""

import json

from django.db.models import Q
from django.db.models.signals import post_save
from django.dispatch import receiver
from easyaudit.middleware.easyaudit import get_current_request
from easyaudit.models import CRUDEvent
from users.models import BloomUser

from .history_index import EXCLUDED_FIELDS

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


@receiver(post_save, sender=CRUDEvent)
def record_edit(sender, instance, created, raw, using, **kwargs):
    """Record only new audit events from Builder editor requests."""
    if raw or not created or not instance.user_id:
        return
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
    content_type = instance.content_type
    if content_type.app_label != "nofos" or content_type.model not in {
        "nofo",
        "section",
        "subsection",
    }:
        return
    if instance.event_type == CRUDEvent.UPDATE:
        if not changed_content(parse_changes(instance.changed_fields)):
            return
    elif instance.event_type not in (CRUDEvent.CREATE, CRUDEvent.DELETE):
        return
    # Avoid a second audit event and never move the date backwards on overlapping saves.
    BloomUser.objects.using(using).filter(
        Q(last_edited_at__isnull=True) | Q(last_edited_at__lt=instance.datetime),
        pk=instance.user_id,
    ).update(last_edited_at=instance.datetime)

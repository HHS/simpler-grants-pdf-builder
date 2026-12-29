"""Recover dates from indexed history without reading audit snapshots on page load."""

from itertools import groupby

from django.contrib.contenttypes.models import ContentType
from django.core.management.base import BaseCommand
from django.utils import timezone
from easyaudit.models import CRUDEvent

from nofos.last_edited import advance_last_edit, changed_content, parse_changes
from nofos.models import DocumentAuditEvent, Nofo


def document_user_day(row):
    document, user, when, _ = row
    return document, user, timezone.localdate(when)


def historical_edits():
    rows = (
        DocumentAuditEvent.objects.filter(
            document_content_type=ContentType.objects.get_for_model(Nofo),
            event__user_id__isnull=False,
            event__event_type=CRUDEvent.UPDATE,
        )
        .order_by("document_id", "event__user_id", "datetime")
        .values_list(
            "document_id", "event__user_id", "datetime", "event__changed_fields"
        )
        .iterator(chunk_size=100)
    )
    latest = {}
    # Old audit rows lack request paths. Import workflows also emit ordinary
    # field updates, so skip ambiguous days for this person on this document.
    for (_, user, _), events in groupby(rows, document_user_day):
        candidate = None
        for _, _, when, fields in events:
            data = parse_changes(fields)
            if data.get("action") in ("nofo_import", "nofo_reimport"):
                candidate = None
                break
            if changed_content(data):
                candidate = when
        if candidate and (user not in latest or candidate > latest[user]):
            latest[user] = candidate
    return latest


class Command(BaseCommand):
    help = "Seed Last edited after verifying the document audit index."

    def handle(self, **options):
        latest = historical_edits()
        count = sum(advance_last_edit(user, when) for user, when in latest.items())
        self.stdout.write(f"Updated {count} team edit dates.")

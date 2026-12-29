"""Capture metric facts at write time, never by refreshing a report.

Bulk inserts bypass Django signals. Imports of historical/bulk data must explicitly
populate the metric facts, as the baseline migration does.
"""

import json
from uuid import UUID

from django.db import transaction
from django.db.models import Q
from django.db.models.signals import post_save, pre_save
from django.dispatch import receiver
from django.utils import timezone
from easyaudit.models import CRUDEvent
from users.models import BloomUser

from .last_edited import record_edit
from .metrics_active_time import (
    check_event_after_commit,
    recalculate_after_commit,
    recalculate_for_new_month,
)
from .models import ImportAttempt, MetricsActivity, MetricsActor, MetricsNofo, Nofo

EXCLUDED_GROUPS = {"bloom", "staging"}


def actor_for(user, using):
    actor, _ = MetricsActor.objects.using(using).get_or_create(
        user_id=user.pk,
        defaults={
            "joined_at": user.date_joined,
            "included": user.group not in EXCLUDED_GROUPS,
            "group": user.group,
        },
    )
    return actor


@receiver(post_save, sender=BloomUser)
def record_signup(sender, instance, created, raw, using, **kwargs):
    if created and not raw:
        actor_for(instance, using)


@receiver(post_save, sender=Nofo)
def record_nofo(sender, instance, created, raw, using, **kwargs):
    if created and not raw:
        MetricsNofo.objects.using(using).get_or_create(
            id=instance.pk,
            defaults={
                "created_at": instance.created,
                "included": instance.group not in EXCLUDED_GROUPS,
                "group": instance.group,
            },
        )


@receiver(pre_save, sender=ImportAttempt)
def classify_import(sender, instance, raw, using, **kwargs):
    if instance._state.adding and not raw:
        group = (
            BloomUser.objects.using(using)
            .filter(pk=instance.user_id)
            .values_list("group", flat=True)
            .first()
        )
        instance.metrics_group = group or ""
        instance.metrics_included = (
            None if group is None else group not in EXCLUDED_GROUPS
        )


@receiver(post_save, sender=CRUDEvent)
def record_activity(sender, instance, created, raw, using, **kwargs):
    if not created or raw:
        return
    content_type = instance.content_type
    if content_type.app_label != "nofos" or content_type.model not in {
        "nofo",
        "section",
        "subsection",
    }:
        return
    if instance.user_id:
        user = BloomUser.objects.using(using).get(pk=instance.user_id)
        record_edit(instance, using)
        if user.group not in EXCLUDED_GROUPS:
            month = timezone.localtime(instance.datetime).date().replace(day=1)
            _, created = MetricsActivity.objects.using(using).get_or_create(
                actor=actor_for(user, using),
                group=user.group,
                month=month,
            )
            if created:
                # Monthly eligibility just expanded: this user's earlier saves
                # this month can now count on NOFOs already downloaded (#1448).
                recalculate_for_new_month(user.pk, month, using)
    # A save recorded after a NOFO's totals were calculated, but made before its
    # first Download PDF (for example from an overlapping request), changes them.
    check_event_after_commit(instance.pk, using)
    if content_type.model != "nofo" or instance.event_type != CRUDEvent.UPDATE:
        return
    try:
        fields = json.loads(instance.changed_fields)
        nofo_id = UUID(str(instance.object_id))
    except (TypeError, ValueError):
        return
    if not isinstance(fields, dict):
        return
    record_nofo_milestones(
        nofo_id, fields, instance.datetime, using, user_id=instance.user_id
    )


def is_live_print(fields):
    return fields.get("action") == "nofo_print" and fields.get("print_mode") == ["live"]


def is_download(fields):
    """A live print that wasn't a Preview PDF (#1448).

    Download PDF sends mode "attachment"; Preview PDF sends "inline", which is
    live only while DOCRAPTOR_LIVE_MODE is on. Print events recorded before the
    mode was stored have none, and count as downloads: Download PDF is always
    live, while a live preview needs the admin switch.
    """
    return is_live_print(fields) and fields.get("mode") != ["inline"]


def excluded_user_ids(user_ids, using="default"):
    """The given users who are Bloomworks or staging accounts.

    A download by one of them never sets a NOFO's first Download PDF: an internal
    support or QA download says nothing about how long the OpDiv took. The group
    is the account's current one, because Builder stores no group per event. An
    event with no user (its account was deleted) can't be judged and still counts.
    """
    ids = {user_id for user_id in user_ids if user_id is not None}
    if not ids:
        return set()
    return set(
        BloomUser.objects.using(using)
        .filter(pk__in=ids, group__in=EXCLUDED_GROUPS)
        .values_list("pk", flat=True)
    )


def keep_earliest(queryset, field, when):
    """Set ``field`` to ``when`` unless an earlier value is already stored.

    The conditional update makes concurrent or out-of-order events keep the
    earliest time.
    """
    return queryset.filter(
        Q(**{f"{field}__isnull": True}) | Q(**{f"{field}__gt": when})
    ).update(**{field: when})


def record_nofo_milestones(nofo_id, fields, when, using="default", user_id=None):
    """Apply one NOFO audit event's import and print times to its fact row.

    ``user_id`` is the event's user. A Download PDF by a Bloomworks or staging
    account is not the end point (see ``excluded_user_ids``).
    """
    facts = MetricsNofo.objects.using(using).filter(id=nofo_id)
    moved = False
    if fields.get("action") == "nofo_import":
        moved |= bool(keep_earliest(facts, "imported_at", when))
    if is_live_print(fields):
        keep_earliest(facts.filter(created_at__lte=when), "first_live_at", when)
    if is_download(fields) and not excluded_user_ids([user_id], using):
        with transaction.atomic(using=using):
            # Lock the row even when this download is later than the stored one.
            # The backfill holds the same lock while it rereads the audit log
            # and replaces an excluded first download, so it either sees this
            # event or this update sees its replacement.
            facts.select_for_update().first()
            moved |= bool(
                keep_earliest(
                    facts.filter(created_at__lte=when), "first_download_at", when
                )
            )
    if moved:
        # The window changed: recalculate recorded editing time once this
        # transaction commits, so it sees every event committed by then (#1448).
        recalculate_after_commit(nofo_id, using)

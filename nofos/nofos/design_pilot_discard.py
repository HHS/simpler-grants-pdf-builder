"""Guarded removal of one unaccepted synthetic candidate in the local database."""

from django.contrib.contenttypes.models import ContentType
from django.db import transaction
from django.db.models import Q
from django.http import Http404
from easyaudit.models import CRUDEvent

from . import design_pilot_host as host
from .design_candidate import DesignRequestError
from .models import (
    AuditObjectDocument,
    DesignHandoffReceipt,
    DesignPilotDiscard,
    DocumentAuditEvent,
    MetricsNofo,
    Nofo,
    Section,
    Subsection,
)


def _check(run):
    snapshot = host.snapshot(run)
    if run.acceptances.exists() or hasattr(run, "seal"):
        raise DesignRequestError("Accepted or sealed designs cannot be discarded here.")
    nofo = run.nofo
    if (
        nofo.status != "draft"
        or nofo.archived
        or nofo.successor_id
        or nofo.cover_image
        or Nofo.objects.filter(successor=nofo).exists()
        or nofo.external_source_handoff_results.exists()
        or DesignHandoffReceipt.objects.filter(nofo=nofo).exists()
    ):
        raise DesignRequestError(
            "This is not an isolated draft owned by this candidate."
        )
    return snapshot.revision


def preview(user, candidate_id):
    run = host.owned_candidate(user, candidate_id)
    return run, _check(run)


def _audit_targets(run):
    nofo = run.nofo
    models_and_ids = (
        (Nofo, [nofo.pk]),
        (Section, nofo.sections.values_list("pk", flat=True)),
        (
            Subsection,
            Subsection.objects.filter(section__nofo=nofo).values_list("pk", flat=True),
        ),
        (type(run), [run.pk]),
        (run.review_decisions.model, run.review_decisions.values_list("pk", flat=True)),
    )
    targets = Q()
    for model, ids in models_and_ids:
        targets |= Q(
            content_type=ContentType.objects.get_for_model(model),
            object_id__in=[str(value) for value in ids],
        )
    return targets


@transaction.atomic
def confirm(user, candidate_id, revision):
    owner = host.current_owner(user)
    try:
        run, current = preview(owner, candidate_id)
    except Http404:
        if DesignPilotDiscard.objects.filter(
            candidate_id=candidate_id,
            owner=owner,
            owner_group=owner.group,
            revision=revision,
        ).exists():
            return
        raise
    if revision != current:
        raise DesignRequestError(
            "This candidate changed. Review the current candidate before discarding it."
        )

    # Write before deletion in the same SQLite transaction. A racing accept,
    # edit or import cannot commit from a stale database snapshot.
    DesignPilotDiscard.objects.create(
        candidate_id=run.pk,
        owner=owner,
        owner_group=owner.group,
        revision=current,
        source_fingerprint=host.source_retry_fingerprint(owner, run.source_sha256),
    )
    targets = _audit_targets(run)
    document_id = run.nofo_id
    document_type = ContentType.objects.get_for_model(Nofo)
    run.nofo.delete()
    # Old pilot databases may have stored content in generic audit rows. Remove
    # exact current-object rows plus rows already indexed to this same document,
    # never by filename, title, group, or matching text.
    CRUDEvent.objects.filter(
        targets
        | Q(
            document_index__document_id=document_id,
            document_index__document_content_type=document_type,
        )
    ).delete()
    AuditObjectDocument.objects.filter(
        document_id=document_id, document_content_type=document_type
    ).delete()
    DocumentAuditEvent.objects.filter(
        document_id=document_id, document_content_type=document_type
    ).delete()
    MetricsNofo.objects.filter(pk=document_id).delete()

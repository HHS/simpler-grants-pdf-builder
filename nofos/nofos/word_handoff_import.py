"""Internal draft persistence for a trusted, prevalidated Word delivery.

No discovery or external caller. The caller owns authorization, scanning,
size limits and retry policy. Both transactions lock the same receipt as
manual linking. Never infer a match from a title, filename or FON alone.
"""

from datetime import timedelta
from hashlib import sha256

from constance import config
from django.core.exceptions import PermissionDenied, ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import transaction
from django.utils import timezone

from .import_preparation import (
    apply_import_section_defaults,
    create_imported_nofo,
    prepare_new_word_nofo,
)
from .models import (
    ExternalSourceHandoffCurrent,
    ImportAttempt,
    Nofo,
    NofoReadabilityCheckpoint,
)
from .nofo import WORD_DOCUMENT_CONTENT_TYPE
from .readability import record_readability_snapshot
from .utils import create_nofo_audit_event
from .word_handoff_identity import link_handoff_to_nofo, lock_handoff, record_handoff


@transaction.atomic
def _claim(principal, source_record_id, source_version, digest):
    receipt, _ = record_handoff(
        principal=principal,
        source_record_id=source_record_id,
        source_version=source_version,
    )
    receipt = lock_handoff(principal, receipt.pk)
    last = receipt.word_attempts.order_by("-pk").first()
    if last and last.sha256 != digest:
        raise ValidationError(
            "Source version has changed bytes.", code="source_conflict"
        )

    current = ExternalSourceHandoffCurrent.objects.filter(handoff=receipt).first()
    if current:
        if not last or last.result_id != current.result_id:
            raise ValidationError(
                "Reconcile the existing link.", code="review_required"
            )
        if (
            not Nofo.objects.select_for_update()
            .filter(pk=current.result.nofo_id, group=receipt.group, archived=None)
            .exists()
        ):
            raise PermissionDenied("Linked draft is unavailable.")
        return last

    now = timezone.now()
    if last and last.expires_at > now:
        raise ValidationError("Delivery already in progress.", code="busy")
    return receipt.word_attempts.create(
        sha256=digest, claimed_at=now, expires_at=now + timedelta(minutes=5)
    )


def import_word_delivery(*, principal, source_record_id, source_version, data):
    """Use only approved immutable bytes. Return the original result on replay."""
    if not isinstance(data, bytes) or not data:
        raise ValidationError("Expected nonempty Word bytes.", code="invalid_input")
    attempt = _claim(
        principal, source_record_id, source_version, sha256(data).hexdigest()
    )
    if attempt.result_id:
        return attempt.result

    upload = SimpleUploadedFile(
        "delivery.docx", data, content_type=WORD_DOCUMENT_CONTENT_TYPE
    )
    prepared = prepare_new_word_nofo(upload)
    apply_import_section_defaults(prepared.content.sections)
    return _save_draft(principal, attempt, prepared)


@transaction.atomic
def _save_draft(principal, attempt, prepared):
    receipt = lock_handoff(principal, attempt.handoff_id)
    latest = receipt.word_attempts.order_by("-pk").first()
    if latest != attempt or latest.result_id or latest.expires_at <= timezone.now():
        raise ValidationError("Claim no longer active.", code="stale_claim")
    if ExternalSourceHandoffCurrent.objects.filter(handoff=receipt).exists():
        raise ValidationError("Reconcile the existing link.", code="review_required")

    content = prepared.content
    draft = create_imported_nofo(
        soup=content.soup,
        sections=content.sections,
        group=receipt.group,
        imported_tagline=content.imported_tagline,
        word_import=True,
    )
    draft.filename = "delivery.docx"
    draft.short_name = f"{receipt.source_record_id} ({receipt.source_version})"
    draft.save()
    create_nofo_audit_event("nofo_import", draft, user=None)
    ImportAttempt.objects.create(
        nofo=draft, filename=draft.filename, warning_count=prepared.warning_count
    )
    if config.HHS_NOFO_METRICS_ENABLED:
        _, score = record_readability_snapshot(draft)
        NofoReadabilityCheckpoint.objects.create(
            score=score,
            trigger=NofoReadabilityCheckpoint.TRIGGER_IMPORT,
            nofo_status_at_save=draft.status,
        )
    latest.result = link_handoff_to_nofo(
        principal=principal, handoff_id=receipt.pk, nofo_id=draft.pk
    )
    latest.save(update_fields=["result"])
    return latest.result

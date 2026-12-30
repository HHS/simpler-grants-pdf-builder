"""Import a pinned, validated Word delivery. No S3 client or network endpoint."""

from hashlib import sha256

from constance import config
from django.core.exceptions import PermissionDenied, ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import connection, transaction
from django.utils import timezone

from .import_preparation import (
    apply_import_section_defaults,
    create_imported_nofo,
    prepare_new_word_nofo,
    record_new_import,
    theme_warning,
)
from .models import (
    ExternalSourceHandoffCurrent,
    Nofo,
    NofoReadabilityCheckpoint,
    WordHandoffAttempt,
)
from .nofo import WORD_DOCUMENT_CONTENT_TYPE
from .readability import record_readability_snapshot
from .word_delivery import (
    _claim_next,
    check_operator,
    enabled,
    fail,
    locked_observation,
)
from .word_handoff_identity import link_handoff_to_nofo, lock_handoff


def _existing(receipt, digest):
    attempts = WordHandoffAttempt.objects.filter(observation__handoff=receipt)
    if (
        attempts.exclude(failure="source_conflict")
        .exclude(sha256="")
        .exclude(sha256=digest)
        .exists()
    ):
        raise ValidationError(
            "Source version has changed bytes.", code="source_conflict"
        )
    current = ExternalSourceHandoffCurrent.objects.filter(handoff=receipt).first()
    if current:
        if not attempts.filter(result=current.result, sha256=digest).exists():
            raise ValidationError(
                "Reconcile the existing link.", code="review_required"
            )
        if (
            not Nofo.objects.select_for_update()
            .filter(pk=current.result.nofo_id, group=receipt.group, archived=None)
            .exists()
        ):
            raise PermissionDenied("Linked draft is unavailable.")
        return current.result


@transaction.atomic
def _bind(principal, attempt, digest):
    enabled(principal)
    obj, receipt, latest = locked_observation(principal, attempt)
    result = _existing(receipt, digest)
    latest.sha256 = digest
    latest.save(update_fields=["sha256"])
    if result:
        return _complete(obj, latest, result)


def _complete(obj, latest, result):
    if not config.HHS_AS_WORD_INTAKE_ENABLED or latest.expires_at <= timezone.now():
        raise ValidationError("Delivery stopped.", code="stale_claim")
    latest.result = result
    latest.save(update_fields=["result", "warnings"])
    obj.eligible_at = None
    obj.save(update_fields=["eligible_at"])
    return result


def process_next_delivery(principal, *, retrieve, validate):
    """Run one automated import on a dedicated, direct PostgreSQL worker session."""
    enabled(principal)
    if (
        connection.vendor != "postgresql"
        or connection.settings_dict["OPTIONS"].get("pool")
        or not connection.get_autocommit()
    ):
        raise RuntimeError(
            "Automated delivery requires unpooled PostgreSQL autocommit."
        )

    # A session lock spans retrieval and conversion without an open transaction.
    # Closing the worker session releases it even on exceptions or worker exit.
    session = connection.connection

    def require_session(execute, sql, params, many, context):
        if connection.connection is not session:
            raise RuntimeError("Delivery lost its worker session.")
        return execute(sql, params, many, context)

    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT pg_try_advisory_lock(1299, 1303)")
            if not cursor.fetchone()[0]:
                return None
        with connection.execute_wrapper(require_session):
            attempt = _claim_next(principal)
            if attempt is None:
                return None
            return process_delivery(
                principal, attempt, retrieve=retrieve, validate=validate
            )
    finally:
        connection.close()


def process_delivery(principal, attempt, *, retrieve, validate):
    """Both callbacks are trusted. Only transient retrieval failures are retried.

    retrieve accepts the same pin keywords as retrieve_word and returns its
    context manager. validate must approve the exact bytes against source policy.
    """
    enabled(principal)
    with transaction.atomic():
        saved = WordHandoffAttempt.objects.select_related("observation").get(
            pk=attempt.pk
        )
        if saved.result_id:
            receipt = lock_handoff(principal, saved.observation.handoff_id)
            return _existing(receipt, saved.sha256)
        obj, _, _ = locked_observation(principal, attempt)
    received = False
    try:
        with retrieve(
            bucket=obj.bucket,
            key=obj.key,
            version_id=obj.version_id or None,
            etag=obj.etag or None,
        ) as word:
            received = True
            data = word.file.read()
            digest = sha256(data).hexdigest()
            if not data or digest != word.sha256:
                raise ValidationError("Unverified source.", code="invalid_source")
        if validate(obj, data) is not True:
            raise ValidationError("Unverified source.", code="invalid_source")
    except Exception as error:
        # After the transport yields, local reads and validation are not S3 retries.
        retry = not received and isinstance(error, (TimeoutError, ConnectionError))
        fail(
            principal,
            attempt,
            "transient" if retry else "retrieval_or_validation_failed",
        )
        raise
    try:
        if result := _bind(principal, attempt, digest):
            return result
        upload = SimpleUploadedFile(
            "delivery.docx", data, content_type=WORD_DOCUMENT_CONTENT_TYPE
        )
        prepared = prepare_new_word_nofo(upload)
        apply_import_section_defaults(prepared.content.sections)
        return _save_draft(principal, attempt, prepared, digest)
    except ValidationError as error:
        code = getattr(error, "code", None)
        if code != "stale_claim":
            fail(
                principal,
                attempt,
                (
                    code
                    if code in {"source_conflict", "review_required"}
                    else "invalid_document"
                ),
                digest=digest if code == "source_conflict" else None,
            )
        raise
    except Exception:
        fail(principal, attempt, "processing_failed")
        raise


@transaction.atomic
def _save_draft(principal, attempt, prepared, digest):
    enabled(principal)
    obj, receipt, latest = locked_observation(principal, attempt)
    if latest.sha256 != digest:
        raise ValidationError("Digest changed.", code="source_conflict")
    if result := _existing(receipt, digest):
        return _complete(obj, latest, result)
    if latest.operator_id:
        check_operator(latest.operator_id)
    content = prepared.content
    draft = create_imported_nofo(
        soup=content.soup,
        sections=content.sections,
        group=receipt.group,
        imported_tagline=content.imported_tagline,
        word_import=True,
    )
    draft.filename = "delivery.docx"
    # Both opaque labels may be 255 characters; keep the version intact.
    draft.short_name = f"{receipt.source_record_id} ({receipt.source_version})"
    if len(draft.short_name) > 511:
        draft.short_name = f"{receipt.source_record_id}/{receipt.source_version}"
    draft.save()
    record_new_import(draft, user=None, warning_count=prepared.warning_count)
    if config.HHS_NOFO_METRICS_ENABLED:
        _, score = record_readability_snapshot(draft)
        if score is None:
            raise ValidationError("Draft changed.", code="revision_changed")
        NofoReadabilityCheckpoint.objects.create(
            score=score,
            trigger=NofoReadabilityCheckpoint.TRIGGER_IMPORT,
            nofo_status_at_save=draft.status,
        )
    latest.warnings = [
        *(
            {"tags": "word-import-review", "message": str(w)}
            for w in prepared.review_warnings
        ),
        *(
            {"tags": "word-list-review", "message": str(w)}
            for w in prepared.list_review_warnings
        ),
    ]
    if warning := theme_warning(draft):
        latest.warnings.append({"tags": "import-opdiv-mismatch", "message": warning})
    result = link_handoff_to_nofo(
        principal=principal, handoff_id=receipt.pk, nofo_id=draft.pk
    )
    return _complete(obj, latest, result)

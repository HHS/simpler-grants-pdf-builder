"""Database coordination for trusted AS adapters; no network or request handling."""

import json
from dataclasses import asdict, dataclass
from datetime import timedelta
from hashlib import sha256

from constance import config
from django.contrib.auth import get_user_model
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from django.db.models import Exists, OuterRef, Q
from django.utils import timezone

from .models import WordDiscovery, WordObservation
from .word_handoff_identity import _validate_principal, lock_handoff, record_handoff

LEASE = timedelta(minutes=5)
MAX_ATTEMPTS = 3


@dataclass(frozen=True)
class Source:
    record_id: str
    version: str
    key: str
    version_id: str = ""
    etag: str = ""


def enabled(principal):
    _validate_principal(principal)
    if not config.HHS_AS_WORD_INTAKE_ENABLED:
        raise PermissionDenied("Word intake is disabled.")


def _identity(*parts):
    return sha256(json.dumps(parts).encode()).hexdigest()


def _scope(principal, bucket, prefix):
    enabled(principal)
    if not bucket or not prefix:
        raise ValidationError("Missing listing scope.", code="invalid_scope")
    return _identity(asdict(principal), bucket, prefix)


@transaction.atomic
def begin_page(principal, bucket, prefix):
    scope = _scope(principal, bucket, prefix)
    cursor, _ = WordDiscovery.objects.select_for_update().get_or_create(scope=scope)
    now = timezone.now()
    if cursor.expires_at and cursor.expires_at > now:
        raise ValidationError("Listing in progress.", code="busy")
    cursor.revision += 1
    cursor.expires_at = now + LEASE
    cursor.save()
    return cursor


@transaction.atomic
def commit_page(principal, bucket, prefix, cursor, sources, next_token):
    """Commit a complete page, or an empty page with no token for a restart."""
    current = WordDiscovery.objects.select_for_update().get(pk=cursor.pk)
    if (
        current.scope != _scope(principal, bucket, prefix)
        or current.revision != cursor.revision
        or not current.expires_at
        or current.expires_at <= timezone.now()
    ):
        raise ValidationError("Listing claim expired.", code="stale_claim")
    for source in sorted(sources, key=lambda s: (s.record_id, s.version, s.key)):
        if (
            not source.key.startswith(prefix)
            or bool(source.version_id) == bool(source.etag)
            or source.version_id == "null"
            or not (source.version_id or source.etag).strip()
        ):
            raise ValidationError("Expected a pinned source.", code="invalid_source")
        receipt, _ = record_handoff(
            principal=principal,
            source_record_id=source.record_id,
            source_version=source.version,
        )
        obj, _ = WordObservation.objects.get_or_create(
            identity=_identity(bucket, source.key, source.version_id, source.etag),
            defaults=dict(
                handoff=receipt,
                bucket=bucket,
                key=source.key,
                version_id=source.version_id,
                etag=source.etag,
            ),
        )
        if obj.handoff_id != receipt.pk:
            raise ValidationError("Object already mapped.", code="source_conflict")
    enabled(principal)
    if current.expires_at <= timezone.now():
        raise ValidationError("Listing claim expired.", code="stale_claim")
    current.token = next_token or ""
    current.expires_at = None
    current.save()


def _start(obj, operator=None, reason=""):
    now = timezone.now()
    obj.eligible_at = now + LEASE
    obj.failure = ""
    obj.save(update_fields=["eligible_at", "failure"])
    return obj.attempts.create(
        claimed_at=now, expires_at=obj.eligible_at, operator=operator, reason=reason
    )


def _blocked_siblings():
    # A different pin must not bypass an active lease, backoff or terminal stop.
    return WordObservation.objects.filter(
        Q(eligible_at__isnull=False) | ~Q(failure=""),
        handoff_id=OuterRef("handoff_id"),
        attempts__isnull=False,
    ).exclude(pk=OuterRef("pk"))


@transaction.atomic
def _claim_next(principal):
    """Skip locked work. Expired claims consume the same budget as interruptions."""
    enabled(principal)
    now = timezone.now()
    pending = (
        WordObservation.objects.select_related("handoff")
        .filter(
            ~Exists(_blocked_siblings()),
            handoff__source_system=principal.source_system,
            handoff__group=principal.authorized_group,
            eligible_at__lte=now,
        )
        .order_by("observed_at", "pk")
    )
    while obj := pending.select_for_update(skip_locked=True).first():
        # Recheck after acquiring the receipt lock: another pin may have just won.
        if not pending.filter(pk=obj.pk).exists():
            continue
        last = obj.attempts.order_by("-pk").first()
        if last and not last.failure:
            last.failure = "processing_timeout"
            last.save(update_fields=["failure"])
            if last.operator_id or obj.attempts.count() >= MAX_ATTEMPTS:
                obj.failure = last.failure
                obj.eligible_at = None
                obj.save(update_fields=["failure", "eligible_at"])
                continue
        return _start(obj)


def locked_observation(principal, attempt):
    obj = WordObservation.objects.select_for_update().get(pk=attempt.observation_id)
    receipt = lock_handoff(principal, obj.handoff_id)
    latest = obj.attempts.order_by("-pk").first()
    if (
        latest != attempt
        or latest.failure
        or latest.result_id
        or latest.expires_at <= timezone.now()
    ):
        raise ValidationError("Inactive attempt.", code="stale_claim")
    return obj, receipt, latest


@transaction.atomic
def fail(principal, attempt, code, *, digest=None):
    obj, _, latest = locked_observation(principal, attempt)
    latest.failure = obj.failure = code
    if digest:
        latest.sha256 = digest
    latest.save(update_fields=["failure", "sha256"])
    count = obj.attempts.count()
    obj.eligible_at = None
    if code == "transient" and not latest.operator_id and count < MAX_ATTEMPTS:
        obj.eligible_at = timezone.now() + timedelta(minutes=2 ** (count - 1))
    obj.save(update_fields=["eligible_at", "failure"])


def check_operator(operator_id):
    operator = get_user_model().objects.select_for_update().get(pk=operator_id)
    if not (operator.is_active and operator.is_superuser and operator.group == "bloom"):
        raise PermissionDenied("A Builder administrator is required.")
    return operator


@transaction.atomic
def operator_claim(principal, observation_id, *, user, reason):
    """Claim a pending manual fallback or authorize one retry after intervention."""
    enabled(principal)
    obj = WordObservation.objects.select_for_update().get(pk=observation_id)
    lock_handoff(principal, obj.handoff_id)
    operator = check_operator(user.pk)
    if WordObservation.objects.filter(Exists(_blocked_siblings()), pk=obj.pk).exists():
        raise ValidationError(
            "Another delivery needs attention.", code="review_required"
        )
    pending = obj.eligible_at is not None and not obj.attempts.exists()
    retryable = obj.eligible_at is None and obj.failure in {
        "processing_timeout",
        "transient",
        "processing_failed",
        "retrieval_or_validation_failed",
        "invalid_document",
    }
    if not (pending or retryable) or not reason.strip() or len(reason) > 255:
        raise ValidationError("Cannot resume this delivery.", code="review_required")
    return _start(obj, operator, reason)

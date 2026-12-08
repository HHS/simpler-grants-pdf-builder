"""Authenticated, CSRF-protected preview and confirmation for a handoff file."""

from constance import config
from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.core import signing
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import OperationalError, transaction
from django.http import Http404
from django.shortcuts import redirect, render
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods

from . import design_cover_asset as pilot_cover
from . import design_handoff as service
from . import design_handoff_local as local
from . import design_handoff_receiver as receiver
from .design_handoff_seal import verify_envelope
from .models import DesignHandoffReceipt, Nofo

SALT = "nofos.design-handoff.v1"
SESSION_KEY = "nofo_design_handoff"
PREVIEW_TTL_SECONDS = 15 * 60
PERMISSION = "nofos.import_design_handoff"


def _authorize(user):
    if (
        not config.HHS_NOFO_DESIGN_HANDOFF_ENABLED
        or settings.SESSION_ENGINE == "django.contrib.sessions.backends.signed_cookies"
    ):
        raise Http404
    if (
        not user.is_active
        or not user.has_perm(PERMISSION)
        or not receiver.group_allows(user)
    ):
        raise PermissionDenied


def _page(request, *, error="", proposal=None, cover_asset=None, token="", status=200):
    metadata = [
        (Nofo._meta.get_field(field).verbose_name.capitalize(), value)
        for field, value in sorted((proposal or {}).items())
        if field
        not in {
            "title",
            "number",
            "opdiv",
            "assistance_listing_number",
            "theme",
            "cover",
            "inline_css",
            "introductory_content_mode",
            "introductory_page_family",
            "sections",
        }
    ]
    return render(
        request,
        "nofos/design_handoff.html",
        {
            "error": error,
            "proposal": proposal,
            "metadata": metadata,
            "cover_asset_label": pilot_cover.LABEL if cover_asset else "",
            "cover_alt_text": cover_asset["alt_text"] if cover_asset else "",
            "token": token,
            "trusted_receiver": receiver.signed_only(),
            "local_receiver": local.receiver_mode(),
            "upload_hint": (
                "Choose a sealed design JSON from the trusted source (up to 256 KB)."
                if receiver.signed_only()
                else "Choose a Builder design JSON file with no images, up to 256 KB."
            ),
        },
        status=status,
    )


def _binding(artifact, user, claims=None, trust_identity=None):
    binding = {
        "user": str(user.pk),
        "group": user.group,
        "digest": service.digest(artifact),
    }
    if claims is not None:
        binding.update(seal_id=claims["transfer_id"], trust=trust_identity)
    return binding


def _unpack(artifact, trust_configuration):
    if trust_configuration is None:
        return None, artifact, None
    recipient, key, fingerprint = trust_configuration
    claims, package = verify_envelope(artifact, recipient=recipient, key=key)
    return claims, package, f"{recipient}:{fingerprint}"


@login_required
@never_cache
@require_http_methods(["GET", "POST"])
def handoff(request):
    _authorize(request.user)
    if request.method == "GET":
        return _page(request)
    action = request.POST.get("action")
    if action == "preview":
        request.session.pop(SESSION_KEY, None)
        try:
            trust = receiver.trust()
            uploads = request.FILES.getlist("handoff")
            artifact = service.read_upload(uploads[0] if len(uploads) == 1 else None)
            claims, package, identity = _unpack(artifact, trust)
            service.validate(
                package,
                request.user,
                allow_cover_asset=claims is not None and local.receiver_mode(),
                allow_stylesheet=claims is not None,
            )
        except ValidationError as exc:
            return _page(request, error=exc.messages[0], status=400)
        request.session[SESSION_KEY] = artifact
        token = signing.dumps(
            _binding(artifact, request.user, claims, identity), salt=SALT
        )
        return _page(
            request,
            proposal=package["nofo"],
            cover_asset=package.get("cover_asset"),
            token=token,
        )
    if action != "confirm":
        return _page(
            request, error="Choose a handoff file and review it first.", status=400
        )
    token = request.POST.get("preview_token", "")
    try:
        binding = signing.loads(token, salt=SALT, max_age=PREVIEW_TTL_SECONDS)
    except signing.BadSignature:
        return _page(
            request,
            error="This preview is no longer valid. Upload the file again.",
            status=400,
        )
    proposal = cover_asset = None
    try:
        with transaction.atomic():
            user = get_user_model().objects.select_for_update().get(pk=request.user.pk)
            _authorize(user)
            if binding["user"] != str(user.pk) or binding["group"] != user.group:
                raise PermissionDenied
            trust = receiver.trust()
            if ("seal_id" in binding) != bool(trust) or (
                trust and binding.get("trust") != f"{trust[0]}:{trust[2]}"
            ):
                raise ValidationError(
                    "The handoff trust settings changed. Upload the file again."
                )
            artifact = request.session.get(SESSION_KEY)
            if artifact is not None:
                claims, package, identity = _unpack(artifact, trust)
                if _binding(artifact, user, claims, identity) != binding:
                    raise ValidationError(
                        "A different preview is open. Review the intended file again."
                    )
                proposal = package["nofo"]
                cover_asset = package.get("cover_asset")
                nofo = service.confirm(
                    package,
                    user,
                    seal_id=binding.get("seal_id"),
                    artifact_digest=binding["digest"],
                )
            else:
                # A successful confirmation clears the document from the session;
                # an exact retry can still retrieve its existing, authorized draft.
                receipt = (
                    DesignHandoffReceipt.objects.filter(
                        destination_group=user.group,
                        digest=binding["digest"],
                        seal_id=binding.get("seal_id"),
                    )
                    .select_related("nofo")
                    .first()
                )
                if (
                    not receipt
                    or not receipt.nofo
                    or receipt.nofo.archived
                    or receipt.nofo.group != user.group
                ):
                    raise ValidationError(
                        "This preview is no longer available. Upload the file again."
                    )
                nofo = receipt.nofo
    except ValidationError as exc:
        return _page(request, error=exc.messages[0], status=400)
    except OperationalError:
        return _page(
            request,
            error="Builder could not confirm the import. Try again.",
            proposal=proposal,
            cover_asset=cover_asset,
            token=token,
            status=503,
        )
    request.session.pop(SESSION_KEY, None)
    return redirect("nofos:nofo_edit", pk=nofo.pk)

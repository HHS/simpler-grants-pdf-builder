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

from . import design_handoff as service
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
    if not user.is_active or not user.has_perm(PERMISSION):
        raise PermissionDenied


def _page(request, *, error="", proposal=None, token="", status=200):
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
        {"error": error, "proposal": proposal, "metadata": metadata, "token": token},
        status=status,
    )


def _binding(package, user):
    return {
        "user": str(user.pk),
        "group": user.group,
        "digest": service.digest(package),
    }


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
            uploads = request.FILES.getlist("handoff")
            package = service.read_upload(uploads[0] if len(uploads) == 1 else None)
            service.validate(package, request.user)
        except ValidationError as exc:
            return _page(request, error=exc.messages[0], status=400)
        request.session[SESSION_KEY] = package
        token = signing.dumps(_binding(package, request.user), salt=SALT)
        return _page(request, proposal=package["nofo"], token=token)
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
    try:
        with transaction.atomic():
            user = get_user_model().objects.select_for_update().get(pk=request.user.pk)
            _authorize(user)
            if binding["user"] != str(user.pk) or binding["group"] != user.group:
                raise PermissionDenied
            package = request.session.get(SESSION_KEY)
            if package is not None and _binding(package, user) == binding:
                nofo = service.confirm(package, user)
            elif package is not None:
                raise ValidationError(
                    "A different preview is open. Review the intended file again."
                )
            else:
                # A successful confirmation clears the document from the session;
                # an exact retry can still retrieve its existing, authorized draft.
                receipt = (
                    DesignHandoffReceipt.objects.filter(
                        destination_group=user.group, digest=binding["digest"]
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
        package = request.session.get(SESSION_KEY)
        has_preview = package is not None and _binding(package, request.user) == binding
        return _page(
            request,
            error="Builder could not confirm the import. Try again.",
            proposal=package["nofo"] if has_preview else None,
            token=token,
            status=503,
        )
    request.session.pop(SESSION_KEY, None)
    return redirect("nofos:nofo_edit", pk=nofo.pk)

import hashlib
import io
import json
import logging
import re
import time
import uuid
from contextlib import nullcontext
from datetime import datetime
from urllib.parse import urlparse

from bloom_nofos.error_helpers import (
    MistaggedHeadingError,
    render_import_error,
    render_import_server_error,
    render_mistagged_heading_error,
)
from bloom_nofos.html_diff import has_diff, html_diff
from bloom_nofos.import_errors import IMPORT_ERROR_CATALOG
from bloom_nofos.logs import log_exception
from bloom_nofos.utils import (
    cast_to_boolean,
    generate_docx_download_response,
    generate_html_docx_download_response,
    is_grabzit_word_export_enabled,
    with_word_download_outcome,
)
from bloom_nofos.views import checker_access
from bs4 import BeautifulSoup
from constance import config
from django.conf import settings
from django.contrib import messages
from django.contrib.admin.views.decorators import staff_member_required
from django.contrib.auth import get_user_model
from django.core import signing
from django.core.exceptions import PermissionDenied, ValidationError
from django.core.management import call_command
from django.core.paginator import Paginator
from django.core.validators import URLValidator
from django.db import transaction
from django.db.models import Q, prefetch_related_objects
from django.forms.models import model_to_dict
from django.http import Http404, HttpResponse, HttpResponseBadRequest, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.template.loader import render_to_string
from django.urls import reverse, reverse_lazy
from django.utils import dateformat, dateparse, timezone
from django.utils.html import format_html
from django.utils.safestring import mark_safe
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods, require_POST
from django.views.generic import (
    CreateView,
    DeleteView,
    DetailView,
    FormView,
    ListView,
    TemplateView,
    UpdateView,
    View,
)
from martor.utils import markdownify

from nofos.nofo_compare import extract_new_diff, extract_old_diff

from . import design_link, design_replay
from .audits import (
    annotate_removed_users,
    audit_event_formatting_options,
    deduplicate_audit_events_by_day_and_object,
    format_audit_event,
    get_audit_event_by_id,
    get_audit_events_for_nofo,
    get_audit_events_page,
    safe_get_changed_fields,
)
from .content_processing import DEFAULT_NOFO_OPPORTUNITY_NUMBER
from .design_candidate import DesignRequestError
from .document_processing import get_sections_and_subsections_from_soup
from .email_link_warnings import find_email_link_warnings
from .forms import (
    NIH_ALLOWED_CHOICES,
    NIH_THEME_DEFAULTS,
    CheckNOFOLinkSingleForm,
    EndNotesSectionCreateForm,
    InsertOrderSpaceForm,
    NofoAgencyForm,
    NofoApplicationDeadlineForm,
    NofoAssistanceListingNumberForm,
    NofoBeforeYouBeginForm,
    NofoCoachDesignerForm,
    NofoCoverImageForm,
    NofoGroupForm,
    NofoImportTitleForm,
    NofoMetadataForm,
    NofoNumberForm,
    NofoOpDivForm,
    NofoRelatedOpportunitiesForm,
    NofoSearchForm,
    NofoShortNameForm,
    NofoStatusForm,
    NofoSubagency2Form,
    NofoSubagencyForm,
    NofoTaglineForm,
    NofoThemeOptionsForm,
    NofoTitleForm,
    SubsectionCreateForm,
    SubsectionEditForm,
)
from .import_preparation import (
    apply_import_section_defaults,
    create_imported_nofo,
    prepare_new_word_nofo,
    prepare_upload,
)
from .link_destination import body_revision, render_link_body, replace_link_destination
from .metrics import (
    METRICS_SINCE,
    active_users_by_month,
    avg_warnings_by_month,
    import_error_rate_by_month,
    import_errors_by_code,
    months_from,
    nofos_created_by_month,
    opdiv_choices,
    recent_import_errors,
    recorded_editing_time_by_month,
    time_to_first_download_by_month,
    total_users_by_month,
    word_downloads_by_month,
)
from .mixins import (
    GroupAccessObjectMixinFactory,
    JsonResponseBadRequestMixin,
    MetricsViewerRequiredMixin,
    PreventIfArchivedOrCancelledMixin,
    PreventIfPublishedMixin,
    SuperuserRequiredMixin,
    has_group_permission_func,
)
from .models import (
    THEME_CHOICES,
    ImportAttempt,
    Nofo,
    NofoReadabilityCheckpoint,
    PolicyLanguageSlot,
    Section,
    Subsection,
)
from .nofo import (
    END_NOTES_PLACEHOLDER_BODY,
    END_NOTES_SECTION_HTML_ID,
    END_NOTES_SECTION_NAME,
    WORD_DOCUMENT_CONTENT_TYPE,
    _is_underscore_placeholder,
    add_headings_to_document,
    add_page_breaks_to_headings,
    builder_import_content,
    can_delete_end_notes,
    check_external_link_status,
    count_page_breaks_nofo,
    count_page_breaks_subsection,
    extract_page_break_context,
    find_broken_links,
    find_endnote_issues,
    find_external_link,
    find_external_links,
    find_incorrectly_nested_heading_levels,
    find_matches_with_context,
    find_same_or_higher_heading_levels_consecutive,
    find_subsections_with_nofo_field_value,
    get_nofo_action_links,
    get_side_nav_links,
    get_subsection_action_availability,
    get_theme_warning_opdiv,
    has_external_destination,
    has_saved_note_references,
    is_external_link,
    is_hrsa_nofo_import,
    modifications_update_announcement_text,
    nofo_has_appendix_section,
    nofo_has_end_notes_section,
    normalize_fy27_key_facts_spacing,
    overwrite_nofo,
    preserve_subsection_metadata,
    remove_cover_image_from_s3,
    remove_page_breaks_from_subsection,
    replace_value_in_subsections,
    resolve_section_heading_level,
    restore_subsection_metadata,
    suggest_all_nofo_fields,
    suggest_nofo_opportunity_number,
    upload_cover_image_to_s3,
)
from .nofo_document_context import get_document_cover_image, get_nofo_document_context
from .note_paragraphs import normalize_note_labels
from .pdf_metadata import PDF_METADATA_FIELDS, is_missing_pdf_metadata_value
from .pdf_service import PDFGenerationError, generate_nofo_pdf
from .policy_language import (
    PLACEHOLDER_PATTERN,
    _subsection_plain_text,
    _variant_matches,
    get_policy_language_export_summary,
    refresh_policy_language_tags,
)
from .readability import (
    ReadabilityMetricsAnalysisError,
    ReadabilityMetricsUnavailable,
    analyze_nofo_readability,
    normalize_readability_metric_goals,
    record_readability_snapshot,
    save_automatic_checkpoint,
)
from .readability_history import checkpoint_rows
from .readability_upload_limits import MIB, WORD_UPLOAD_BYTES
from .readability_word_export import (
    add_builder_report_header,
    builder_salt,
    download_report,
    word_export_enabled,
)
from .subsection_conflicts import (
    EDIT_FIELDS,
    matches_version,
    read_version,
    recovery_token,
    recovery_values,
    saved_values,
)
from .templatetags.policy_language_export import export_basic_information
from .utils import create_nofo_audit_event, create_subsection_html_id, user_is_nih_group
from .word_download_metrics import record_word_download

GroupAccessObjectMixin = GroupAccessObjectMixinFactory(Nofo)

###########################################################
######### NOFO UTILS (used in views and admin) ############
###########################################################


def duplicate_nofo(original_nofo, is_successor=False, duplicated_by=None):
    with transaction.atomic():
        # Clone the NOFO
        new_nofo = Nofo.objects.get(pk=original_nofo.pk)
        new_nofo.id = None  # Clear the id to create a new instance

        if is_successor:
            # the "new" nofo is an archive, so it is the "succeeded" by the original one
            new_nofo.successor = original_nofo
            # immediately archive this NOFO
            new_nofo.archived = timezone.now().date()

        else:
            # else, we are just duplicating it, no familial relationship is implied
            new_nofo.title += " (copy)"
            if new_nofo.short_name:
                # only add "copy" if the original has a short_name
                new_nofo.short_name += " (copy)"
            new_nofo.status = "draft"
            new_nofo.coach = ""
            new_nofo.designer = (getattr(duplicated_by, "full_name", "") or "").strip()

        new_nofo.save()

        # Clone all sections and then bulk create them
        original_sections = list(Section.objects.filter(nofo=original_nofo))
        section_map = {}

        new_sections = [
            Section(
                **model_to_dict(original_section, exclude=["id", "nofo"]),
                role=original_section.role,
                nofo=new_nofo,
            )
            for original_section in original_sections
        ]
        created_sections = Section.objects.bulk_create(new_sections)

        # Map old section IDs to new section objects
        for original, new in zip(original_sections, created_sections):
            section_map[original.id] = new

        # Clone all subsections and then bulk create them
        original_subsections = list(
            Subsection.objects.filter(section__in=original_sections)
        )

        new_subsections = [
            Subsection(
                **model_to_dict(
                    original_subsection,
                    exclude=["id", "section", "policy_language_slot"],
                ),
                section=section_map[original_subsection.section.id],
                # model_to_dict() returns a FK field as its raw pk, which the
                # model constructor rejects for the field's plain name (it
                # needs an instance, or the _id form) - same reason "section"
                # above is excluded and passed separately instead.
                policy_language_slot_id=original_subsection.policy_language_slot_id,
            )
            for original_subsection in original_subsections
        ]
        Subsection.objects.bulk_create(new_subsections)

        return new_nofo


@staff_member_required
def insert_order_space_view(request, section_id):
    section = get_object_or_404(Section, pk=section_id)  # Get the section or return 404
    initial_data = {"section": section}  # Pre-populate the form with the section

    if request.method == "POST":
        form = InsertOrderSpaceForm(request.POST, initial=initial_data)
        if form.is_valid():
            section = form.cleaned_data["section"]
            order = form.cleaned_data["order"]
            section.insert_order_space(order)
            messages.success(
                request, f'Space inserted at order {order} for section "{section}".'
            )

            return redirect("admin:nofos_section_change", object_id=section.id)
    else:
        form = InsertOrderSpaceForm(initial=initial_data)
        form.fields["section"].disabled = True  # Make the section field non-editable

    context = {"form": form, "title": "Insert Order Space", "section": section}
    return render(request, "admin/insert_order_space.html", context)


@staff_member_required
@require_POST
def seed_demo_policy_language_slots_view(request):
    # A changelist button rather than a Django admin bulk action: bulk
    # actions require selecting an existing row, which is exactly what's
    # unavailable the first time this runs against an empty table. Runs the
    # management command itself (not a reimplementation of it) so this
    # stays covered by that command's own tests.
    output = io.StringIO()
    call_command("seed_demo_policy_language_slots", stdout=output)
    messages.success(request, output.getvalue().replace("\n", " ").strip())
    return redirect("admin:nofos_policylanguageslot_changelist")


###########################################################
################### NOFO OBJECT VIEWS #####################
###########################################################


class NofosListView(ListView):
    model = Nofo
    template_name = "nofos/nofo_index.html"

    @property
    def group_choices(self):
        choices = [
            (value, label)
            for value, label in settings.GROUP_CHOICES
            if value != "staging" or not settings.IS_PROD
        ]
        return [*choices, ("all", "All")]

    def get_queryset(self):
        queryset = super().get_queryset()

        # Exclude archived NOFOs
        queryset = queryset.filter(archived__isnull=True)

        # status filter: defaults to returning unpublished nofos
        self.status = self.request.GET.get("status", "in progress")
        if self.status == "in progress":
            queryset = queryset.exclude(status__in=["published", "paused", "cancelled"])
        elif self.status == "all":
            pass
        else:
            queryset = queryset.filter(status=self.status)

        # group filter
        user_group = self.request.user.group
        if user_group == "bloom":
            self.group = self.request.GET.get("group", "all")
            if self.group not in dict(self.group_choices):
                self.group = "bloom"
            if self.group != "all":
                queryset = queryset.filter(group=self.group)
        else:
            # non-bloom users can only see their own group
            self.group = user_group
            queryset = queryset.filter(group=user_group)

        return queryset.order_by("-updated")

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["nofo_status"] = self.status
        context["nofo_group"] = self.group
        context["nofo_group_choices"] = self.group_choices
        return context


class NofosDetailView(DetailView):
    model = Nofo
    template_name = "nofos/nofo_view.html"

    def dispatch(self, request, *args, **kwargs):
        nofo = get_object_or_404(Nofo, pk=kwargs.get("pk"))

        # Most non-authed users are filtered out by middleware.py
        if request.user.is_authenticated:
            # do not let users from other groups print this nofo
            if not has_group_permission_func(request.user, nofo):
                raise PermissionDenied("You don’t have permission to view this NOFO.")

        # Continue with the normal flow for anonymous or authorized users
        return super().dispatch(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update(get_nofo_document_context(self.object))
        context["readability_metrics_enabled"] = config.HHS_NOFO_METRICS_ENABLED
        return context


def clearance_context(nofo, *, upload=False):
    # Recheck current wording even if import-time tagging was off or is stale.
    prefetch_related_objects([nofo], "sections__subsections")
    refresh_policy_language_tags(nofo)
    warnings = _retain_uncertain_subsections(nofo) if upload else []
    summary = get_policy_language_export_summary(nofo)
    try:
        metrics = analyze_nofo_readability(nofo)
    except (ReadabilityMetricsUnavailable, ReadabilityMetricsAnalysisError):
        if upload:
            raise
        # Saved NOFOs still support the historical summary without metrics.
        metrics = None
    return {
        "clearance_summary": summary,
        "clearance_metrics": metrics,
        "clearance_warnings": warnings,
    }


def can_prepare_clearance(user):
    return (
        user.is_authenticated
        and user.is_active
        and user.is_superuser
        and config.HHS_NOFO_CLEARANCE_PILOT_ENABLED
    )


def _basic_information_repeated_in_copy(nofo, body):
    """Allow only simple field paragraphs already represented in the export."""
    fields = {
        label.casefold(): " ".join(str(value).split())
        for label, value in export_basic_information(
            nofo, clearance_upload=True
        ).items()
    }
    source = BeautifulSoup(markdownify(body), "html.parser")
    if not source.p or source.find(
        lambda tag: tag.name not in {"p", "strong", "em", "b", "i"}
    ):
        return False
    seen = set()
    for row in source.contents:
        if not row.name and not row.strip():
            continue
        if row.name != "p":
            return False
        label, separator, value = " ".join(row.get_text().split()).partition(":")
        key = label.strip().casefold()
        if not separator or key in seen:
            return False
        seen.add(key)
        if key == "tagline" and _is_underscore_placeholder(value.strip()):
            continue
        if fields.get(key) != value.strip():
            return False
    return True


def _retain_uncertain_subsections(nofo):
    """Narrow omissions on the refreshed, prefetched upload only, before counting."""
    warnings = []
    for section in nofo.sections.all():
        for subsection in section.subsections.all():
            # The template rebuilds this heading from fields for both the
            # copy and metrics. It never renders a body directly under it.
            if (
                (subsection.body or "").strip()
                and (subsection.name or "").lower() == "basic information"
                and subsection == nofo.get_first_subsection()
                and not _basic_information_repeated_in_copy(nofo, subsection.body)
            ):
                raise ValidationError(
                    "Unrendered Basic information body", code="partial_omission"
                )
            if subsection.policy_language_status != "intact":
                continue
            slot = subsection.policy_language_slot
            text = _subsection_plain_text(subsection.body)
            if slot.match_scope == "whole_subsection" and any(
                not PLACEHOLDER_PATTERN.search(variant.canonical_text)
                and _variant_matches(variant.canonical_text, text, slot.match_scope)
                for variant in slot.variants.all()
            ):
                continue
            # Keep the slot so it isn't reported missing. A partial match
            # does not establish that the approved wording was altered.
            subsection.policy_language_status = "none"
            name = subsection.name or section.name
            warnings.append(
                f"Review “{name}”. We kept the full subsection because it may "
                "include program text alongside standard HHS language."
            )
    return warnings


def clearance_import_error(request, error, upload):
    """Use the import catalog, but send authors back to clearance, not the editor."""
    retry = {
        "retry_url": request.path,
        "retry_label": "Try preparing for clearance again",
    }
    if isinstance(error, MistaggedHeadingError):
        return render_mistagged_heading_error(request, error, **retry)
    fields = getattr(error, "error_dict", {})
    if any(item.code == "blank" for item in fields.get("opdiv", [])):
        return render_import_error(request, "IMPORT-OPDIV-BLANK", **retry)
    if fields:
        return render_import_error(
            request,
            "IMPORT-CREATE-INVALID",
            error_details=document_validation_details(error),
            **retry,
        )
    codes = {
        **SHARED_PARSE_VALIDATION_ERROR_CODES,
        **BUILDER_PARSE_VALIDATION_ERROR_CODES,
    }
    code = codes.get(getattr(error, "code", None), "IMPORT-VALIDATION-OTHER")
    return render_import_error(
        request, code, error_details=parse_error_details(error, code, upload), **retry
    )


def _clearance_html(upload, group):
    prepared = prepare_new_word_nofo(upload, capture_debug=False)
    content = prepared.content
    apply_import_section_defaults(content.sections)
    # The existing templates and matcher traverse saved related objects.
    # Roll back the entire graph before any network call, including on errors.
    with transaction.atomic():
        try:
            nofo = create_imported_nofo(
                soup=content.soup,
                sections=content.sections,
                group=group,
                imported_tagline=content.imported_tagline,
                word_import=True,
            )
        except ValueError as error:
            # Heading ID generation can reject punctuation-only headings.
            prefix = "html_id blank for section: "
            if not str(error).startswith(prefix):
                raise
            heading = str(error).removeprefix(prefix)
            raise ValidationError(
                f"Give the section heading “{heading}” a name with letters or numbers."
            ) from None
        # Clearance skips the editor where ordinary imports confirm these defaults.
        missing = []
        if not nofo.title or re.fullmatch(
            r"NOFO: \d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}", nofo.title
        ):
            missing.append("Opportunity name:")
        if not nofo.number or nofo.number == DEFAULT_NOFO_OPPORTUNITY_NUMBER:
            missing.append("Opportunity number:")
        if missing:
            raise ValidationError(
                [
                    f"Add the missing value on the same line as “{field}” in Metadata "
                    "or on page 1 if your template has no Metadata section."
                    for field in missing
                ]
            )
        context = clearance_context(nofo, upload=True)
        context["clearance_warnings"].extend(prepared.review_warnings)
        context["clearance_warnings"].extend(prepared.list_review_warnings)
        if prepared.warning_count:
            context["clearance_warnings"].append(
                f"Word conversion flagged {prepared.warning_count} formatting "
                f"{'issue' if prepared.warning_count == 1 else 'issues'}. Compare the formatting with the original."
            )
        metrics = (context["clearance_metrics"] or {}).get("metrics", {})
        if any(
            metrics.get(key, {}).get("value") is None
            for key in (
                "word_count",
                "flesch_reading_ease",
                "flesch_kincaid_grade_level",
                "passive_sentence_percentage",
            )
        ):
            raise ValidationError("Incomplete metrics", code="incomplete_metrics")
        if nofo.introductory_page_family:
            context.update(get_nofo_document_context(nofo))
        context.update(
            nofo=nofo,
            clearance_upload=True,
            strip_policy_language=True,
            export_css=(
                settings.BASE_DIR / "bloom_nofos/static/theme-export.css"
            ).read_text(),
        )
        html = render_to_string("nofos/clearance_document.html", context)
        transaction.set_rollback(True)
    return html, context


@never_cache
@require_http_methods(["GET", "POST"])
def prepare_clearance(request):
    if not can_prepare_clearance(request.user):
        raise Http404
    preview = settings.DEPLOYMENT_ENVIRONMENT in {"dev", "infra-dev"} or (
        not settings.DEPLOYMENT_ENVIRONMENT and settings.DEBUG and not settings.IS_PROD
    )

    def form(error=None, status=200, *, problem=None):
        return render(
            request,
            "nofos/prepare_clearance.html",
            {
                "preview": preview,
                "error": error,
                "problem": problem,
                "upload_hint": (
                    "Choose a completed Word NOFO or a Word export from the "
                    "GrantSolutions Announcement Module. Current and earlier templates "
                    f"are accepted (.docx, up to {WORD_UPLOAD_BYTES // MIB} MB)."
                ),
            },
            status=status,
        )

    if request.method == "GET":
        return form()
    if not preview and (
        settings.DEPLOYMENT_ENVIRONMENT != "prod"
        or not is_grabzit_word_export_enabled(request.get_host())
    ):
        return form(
            problem="Word download is unavailable. Please try again later.", status=503
        )
    if (
        not preview
        and PolicyLanguageSlot.objects.filter(slot_key__startswith="DEMO-").exists()
    ) or not PolicyLanguageSlot.objects.filter(
        is_current=True, variants__isnull=False
    ).exists():
        return form(
            problem="We can’t check standard language right now. Please try again later.",
            status=503,
        )

    # Keep the prepared copy in the no-store page, not a draft, session row
    # or worker-local cache. Only this login and environment can return it.
    salt = f"clearance.{settings.DEPLOYMENT_ENVIRONMENT}.{request.user.pk}.{request.session.session_key}"
    if "report" in request.POST:
        try:
            html = signing.loads(request.POST["report"], salt=salt, max_age=3600)
        except signing.BadSignature:
            return form(
                problem="These results expired or are no longer available. Choose the Word file and prepare it again.",
                status=410,
            )
        if preview:
            return HttpResponse(
                html,
                headers={
                    "Content-Security-Policy": "sandbox; default-src 'none'; style-src 'unsafe-inline'"
                },
            )
        started = time.monotonic()
        response = generate_html_docx_download_response(
            request=request, html=html, filename_base="NOFO clearance review"
        )
        record_word_download(
            request, source="nofo_clearance", response=response, started=started
        )
        if response.status_code != 200:
            return form(
                problem="We couldn’t create the Word file. Go back to the results and try the download again.",
                status=response.status_code,
            )
        return response

    files = request.FILES.getlist("nofo-import")
    if (
        len(files) != 1
        or not files[0].name.lower().endswith(".docx")
        or files[0].content_type != WORD_DOCUMENT_CONTENT_TYPE
    ):
        return form("Choose one Word document (.docx).", 400)
    if files[0].size > WORD_UPLOAD_BYTES:
        return form(
            f"Choose a Word document no larger than {WORD_UPLOAD_BYTES // MIB} MB.", 400
        )
    try:
        html, context = _clearance_html(files[0], request.user.group)
    except ValidationError as error:
        if getattr(error, "code", None) == "incomplete_metrics":
            return form(
                problem="We couldn’t calculate all four metrics. Check for complete sentences and try again.",
                status=422,
            )
        if getattr(error, "code", None) == "partial_omission":
            return form(
                problem="We stopped because we couldn’t keep all the program text. Keep your original and contact support.",
                status=422,
            )
        return clearance_import_error(request, error, files[0])
    except (ReadabilityMetricsUnavailable, ReadabilityMetricsAnalysisError):
        return form(
            problem="Readability metrics are temporarily unavailable. Try again later or contact support.",
            status=503,
        )
    if not can_prepare_clearance(request.user):
        raise Http404
    report = signing.dumps(html, salt=salt, compress=True)
    if (
        settings.DATA_UPLOAD_MAX_MEMORY_SIZE
        and len(report) + 1024 > settings.DATA_UPLOAD_MAX_MEMORY_SIZE
    ):
        return form(
            problem="This review copy is too large to download. Contact support for help.",
            status=413,
        )
    return render(
        request,
        "nofos/prepare_clearance.html",
        {**context, "preview": preview, "report_token": report},
    )


class NOFOsExportView(DetailView):
    model = Nofo
    template_name = "nofos/nofo_export.html"

    def dispatch(self, request, *args, **kwargs):
        nofo = get_object_or_404(Nofo, pk=kwargs.get("pk"))

        # Most non-authed users are filtered out by middleware.py
        if request.user.is_authenticated:
            # do not let users from other groups print this nofo
            if not has_group_permission_func(request.user, nofo):
                raise PermissionDenied("You don’t have permission to view this NOFO.")

        # Continue with the normal flow for anonymous or authorized users
        return super().dispatch(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)

        if self.object.introductory_page_family:
            context.update(get_nofo_document_context(self.object))

        context["policy_export_enabled"] = config.HHS_NOFO_POLICY_EXPORT_ENABLED
        context["strip_policy_language"] = (
            config.HHS_NOFO_POLICY_EXPORT_ENABLED
            and self.request.GET.get("policy_stripped") == "1"
        )

        if context["strip_policy_language"]:
            context.update(clearance_context(self.object))

        return context

    def post(self, request, *args, **kwargs):
        started = time.monotonic()
        nofo = self.get_object()
        action = request.POST.get("export_action")

        if action == "download":
            source = "nofo_export"
            export_url = request.build_absolute_uri(
                reverse_lazy("nofos:nofo_export", args=[nofo.pk])
            )
            filename_base = nofo.short_name or nofo.title
        elif action == "download_stripped" and config.HHS_NOFO_POLICY_EXPORT_ENABLED:
            source = "nofo_clearance"
            export_url = request.build_absolute_uri(
                "{}?policy_stripped=1".format(
                    reverse_lazy("nofos:nofo_export", args=[nofo.pk])
                )
            )
            filename_base = "{} (Policy Language Stripped)".format(
                nofo.short_name or nofo.title
            )
        elif action == "download_stripped":
            # A clearance download while the clearance export is turned off.
            response = with_word_download_outcome(
                HttpResponseBadRequest("Unknown action."), "export_disabled"
            )
            record_word_download(
                request,
                source="nofo_clearance",
                response=response,
                started=started,
                nofo=nofo,
            )
            return response
        else:
            # Not a Word download button: nothing to record.
            return HttpResponseBadRequest("Unknown action.")

        response = generate_docx_download_response(
            request=request,
            export_url=export_url,
            target_element="#download_target",
            filename_base=filename_base,
        )
        record_word_download(
            request, source=source, response=response, started=started, nofo=nofo
        )
        return response


class NofoReadabilityMetricsView(GroupAccessObjectMixin, View):
    """
    Calculate and store source-native metrics for the current Builder revision.

    POST rather than GET: a calculation creates a durable snapshot, so it is a
    mutating request and carries CSRF protection.
    """

    def post(self, request, *args, **kwargs):
        if not config.HHS_NOFO_METRICS_ENABLED:
            return JsonResponse(
                {
                    "code": "readability_metrics_disabled",
                    "message": "Readability metrics are not enabled in this environment.",
                },
                status=503,
            )

        nofo = get_object_or_404(Nofo, pk=kwargs["pk"])

        try:
            payload, _snapshot = record_readability_snapshot(nofo, user=request.user)
        except ReadabilityMetricsUnavailable as error:
            return JsonResponse(
                {
                    "code": "readability_metrics_unavailable",
                    "message": str(error),
                },
                status=503,
            )
        except ReadabilityMetricsAnalysisError as error:
            return JsonResponse(error.payload, status=422)

        # The response stays the package's verbatim payload, whether it was just
        # calculated or replayed from a stored snapshot for the same revision.
        response = JsonResponse(payload)
        add_builder_report_header(response, request, nofo, payload)
        response["Cache-Control"] = "no-store"
        return response


class NofoReadabilityWordExportView(GroupAccessObjectMixin, View):
    def post(self, request, *args, **kwargs):
        started = time.monotonic()
        nofo = get_object_or_404(Nofo, pk=kwargs["pk"])
        if not config.HHS_NOFO_METRICS_ENABLED:
            response = with_word_download_outcome(
                HttpResponse(
                    "Readability metrics are unavailable.",
                    status=503,
                    headers={"Cache-Control": "no-store"},
                ),
                "export_disabled",
            )
        else:
            response = download_report(
                request, salt=builder_salt(request, nofo), nofo=nofo
            )
        record_word_download(
            request,
            source="readability_panel",
            response=response,
            started=started,
            nofo=nofo,
        )
        return response


class NofoReadabilityMetricsSaveView(GroupAccessObjectMixin, View):
    """Explicit save; browser-supplied numbers are never accepted."""

    def post(self, request, *args, **kwargs):
        from .readability import ReadabilityRevisionChanged, save_readability_checkpoint
        from .readability_history import checkpoint_queryset, project_checkpoint

        if not config.HHS_NOFO_METRICS_ENABLED:
            response = JsonResponse(
                {
                    "code": "readability_metrics_disabled",
                    "message": "Readability metrics are not enabled in this environment.",
                },
                status=503,
            )
            response["Cache-Control"] = "no-store"
            return response
        nofo = get_object_or_404(Nofo, pk=kwargs["pk"])
        try:
            payload, checkpoint, created = save_readability_checkpoint(
                nofo, request.user
            )
        except ReadabilityMetricsUnavailable as error:
            response = JsonResponse(
                {"code": "readability_metrics_unavailable", "message": str(error)},
                status=503,
            )
        except ReadabilityMetricsAnalysisError as error:
            response = JsonResponse(error.payload, status=422)
        except ReadabilityRevisionChanged as error:
            response = JsonResponse(
                {"code": "readability_revision_changed", "message": str(error)},
                status=409,
            )
        else:
            row = checkpoint_queryset().get(pk=checkpoint.pk)
            previous = (
                checkpoint_queryset()
                .filter(score__nofo=nofo)
                .filter(
                    Q(saved_at__lt=checkpoint.saved_at)
                    | Q(saved_at=checkpoint.saved_at, pk__lt=checkpoint.pk)
                )
                .first()
            )
            response = JsonResponse(
                {
                    "result": payload,
                    "checkpoint": project_checkpoint(row, previous),
                    "already_saved": not created,
                }
            )
            add_builder_report_header(response, request, nofo, payload)
        response["Cache-Control"] = "no-store"
        return response


class NofosEditView(GroupAccessObjectMixin, DetailView):
    model = Nofo
    template_name = "nofos/nofo_edit.html"

    def pending_link(self, nofo):
        pending = self.request.session.get("design_link")
        if (
            pending
            and pending["draft"] == str(nofo.pk)
            and pending["operator"] == str(self.request.user.pk)
            and nofo.group == self.request.user.group
            and nofo.status == "draft"
            and not nofo.archived
            and not nofo.successor_id
            and NofosImportNewView.design_import_allowed(self.request.user)
        ):
            return pending

    def post(self, request, pk):
        try:
            with transaction.atomic():
                nofo = get_object_or_404(Nofo.objects.select_for_update(), pk=pk)
                pending = self.pending_link(nofo)
                if not pending or request.POST.get("review") != pending["nonce"]:
                    raise PermissionDenied
                if request.POST.get("decision") == "repair":
                    design_link.apply_confirmed(nofo, pending)
                elif request.POST.get("decision") != "skip":
                    return HttpResponseBadRequest("Choose whether to repair the link.")
        except DesignRequestError as error:
            messages.error(request, str(error))
        else:
            if request.POST["decision"] == "repair":
                logging.getLogger("django.request").info(
                    "Internal link repair recheck passed: draft=%s subsection=%s operator=%s",
                    pk,
                    pending["source"],
                    request.user.pk,
                )
                messages.success(
                    request, "Link updated and rechecked. Verify it in View HTML."
                )
        request.session.pop("design_link", None)
        return redirect("nofos:nofo_edit", pk=pk)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["readability_metrics_enabled"] = config.HHS_NOFO_METRICS_ENABLED
        context["readability_word_export_enabled"] = context[
            "readability_metrics_enabled"
        ] and word_export_enabled(self.request)
        if config.HHS_NOFO_METRICS_ENABLED:
            context["readability_checkpoints"] = checkpoint_rows(self.object, limit=5)
        context["readability_metric_goals"] = normalize_readability_metric_goals(
            settings.HHS_NOFO_METRIC_GOALS
        )
        context["assistance_listing_enabled"] = (
            config.HHS_NOFO_ASSISTANCE_LISTING_ENABLED
        )
        context["broken_links"] = find_broken_links(self.object)
        if pending := self.pending_link(self.object):
            try:
                repair = design_link.review(
                    self.object, pending["suggestion"], problems=context["broken_links"]
                )
            except DesignRequestError:
                repair = None
            if repair and design_link.binding(repair) == pending["binding"]:
                context["design_link"] = {"repair": repair, "nonce": pending["nonce"]}
            else:
                self.request.session.pop("design_link", None)
        context["email_link_warnings"] = find_email_link_warnings(self.object)
        context["link_warning_count"] = len(context["broken_links"]) + len(
            context["email_link_warnings"]
        )
        context["external_links"] = find_external_links(self.object, with_status=False)
        context["missing_destination_links"] = [
            {
                **link,
                "location_html_id": (
                    link["subsection"].html_id
                    if link["subsection"].name != "Basic information"
                    and link["subsection"].html_id
                    else link["section"].html_id
                ),
            }
            for link in context["external_links"]
            if link.get("invalid_destination")
        ]
        context["heading_errors"] = find_same_or_higher_heading_levels_consecutive(
            self.object
        ) + find_incorrectly_nested_heading_levels(self.object)
        context["unconverted_footnotes"] = find_endnote_issues(self.object)
        context["page_breaks_count"] = count_page_breaks_nofo(self.object)

        context["side_nav_headings"] = get_side_nav_links(self.object)

        context["error_heading"] = self.request.session.pop("error_heading", "Error")
        context["success_heading"] = self.request.session.pop(
            "success_heading", "NOFO saved successfully"
        )

        # Add status form for dropdown in template
        context["status_form"] = NofoStatusForm(instance=self.object)

        # Clean up stale reimport session data
        self.request.session.pop("reimport_data", None)

        # status-based nofo actions menu items
        context["action_links"] = get_nofo_action_links(self.object)

        # latest audit event (to show latest editor/user)
        context["updated_by"] = self.object.updated_by

        context["missing_metadata_fields"] = [
            label
            for field_name, label in PDF_METADATA_FIELDS
            if is_missing_pdf_metadata_value(getattr(self.object, field_name, ""))
        ]

        # booleans to show/hide our various warning messages
        context["has_missing_metadata"] = len(context["missing_metadata_fields"])
        context["has_broken_links"] = len(context["broken_links"])
        context["has_missing_destinations"] = len(context["missing_destination_links"])
        context["has_heading_errors"] = len(context["heading_errors"])
        context["has_unconverted_footnotes"] = len(context["unconverted_footnotes"])
        context["has_external_links"] = len(
            context["external_links"]
        ) and self.object.status in ("draft", "active", "ready-for-qa", "paused")
        context["has_warnings"] = (
            context["has_missing_metadata"]
            or context["link_warning_count"]
            or context["has_missing_destinations"]
            or context["has_heading_errors"]
            or context["has_unconverted_footnotes"]
            or context["has_external_links"]
        )

        # Use base template scroll to top button functionality
        context["include_scroll_to_top"] = True

        return context


class NofosArchiveView(
    PreventIfArchivedOrCancelledMixin, GroupAccessObjectMixin, UpdateView
):
    model = Nofo
    template_name = "nofos/nofo_confirm_delete.html"
    success_url = reverse_lazy("nofos:nofo_index")
    context_object_name = "nofo"
    fields = []  # We handle field updates manually

    archived_error_message = "This NOFO is already archived."

    def dispatch(self, request, *args, **kwargs):
        """Retrieve the NOFO object and validate its status before proceeding."""
        self.object = self.get_object()

        if self.object.status != "draft":
            return HttpResponseBadRequest("Only draft NOFOs can be deleted.")

        return super().dispatch(request, *args, **kwargs)

    def post(self, request, *args, **kwargs):
        """Archive the NOFO instead of deleting it."""
        nofo = self.get_object()
        nofo.archived = timezone.now()
        nofo.save(update_fields=["archived"])

        messages.error(
            request,
            format_html(
                "You deleted NOFO: ‘{}’.<br/>If this was a mistake, get in touch with the NOFO Builder team at <a href='mailto:SimplerNOFOs@agile6.com'>SimplerNOFOs@agile6.com</a>.",
                nofo.short_name or nofo.title,
            ),
        )
        return redirect(self.success_url)


# ValidationError.code -> the import error code it becomes.
#
# These three already produced a blocking error page in every import flow, so
# Composer and Compare keep getting them too.
SHARED_PARSE_VALIDATION_ERROR_CODES = {
    "docx_conversion": "IMPORT-DOCX-CONVERSION",
    "strict_formatting": "IMPORT-STRICT-FORMATTING",
    "ambiguous_heading_hierarchy": "IMPORT-AMBIGUOUS-HEADINGS",
}

# Failures that NOFO Builder's own import views now name specifically (#913),
# instead of folding them into one unnamed flash message. Composer and Compare
# keep their existing inline behaviour: they import different documents and
# carry their own COMPOSER-* / COMPARE-* codes, so naming a document problem
# for them is separate work.
BUILDER_PARSE_VALIDATION_ERROR_CODES = {
    "introductory_content_unsafe": "IMPORT-INTRODUCTION-STRUCTURE",
    "no_file": "IMPORT-NO-FILE",
    "unsupported_file_type": "IMPORT-FILE-TYPE",
    "no_sections": "IMPORT-NO-SECTIONS",
}

# Routine "the document (or the click) wasn't right" failures. They are worth a
# log line for the metrics trail, but they are not defects, so they don't page
# anyone at error level. IMPORT-DOCX-CONVERSION stays at error level, as before.
WARNING_LEVEL_IMPORT_ERROR_CODES = {
    "IMPORT-INTRODUCTION-STRUCTURE",
    "IMPORT-AMBIGUOUS-HEADINGS",
    "IMPORT-NO-FILE",
    "IMPORT-FILE-TYPE",
    "IMPORT-NO-SECTIONS",
}


def document_validation_details(error):
    """
    Turn a model-validation failure into detail rows a NOFO writer can act on.

    `_raise_document_validation_error` already flattens the field errors into
    readable sentences; this just caps how many we show, so a document with
    dozens of problems doesn't bury the recovery steps.
    """
    return [
        {"label": "What we found", "value": message}
        for message in getattr(error, "messages", [])[:5]
    ]


def parse_error_details(error, error_code, uploaded_file=None):
    """
    Build the per-failure detail rows shown above the recovery steps.

    The catalog owns the copy that is the same every time; this owns the part
    that is specific to the document in front of the user - the two headings
    that clash, the file type they actually picked.

    Deliberately absent: the style names behind IMPORT-STRICT-FORMATTING. Those
    are converter internals, and keeping them off the page is an existing
    decision this change leaves alone.
    """
    if error_code == "IMPORT-AMBIGUOUS-HEADINGS":
        h2_text = getattr(error, "h2_text", "")
        h1_text = getattr(error, "h1_text", "")
        if not (h2_text or h1_text):
            return []
        details = [
            {"label": "First Heading 2", "value": h2_text},
            {"label": "First Heading 1", "value": h1_text},
        ]
        preceding_h2_count = getattr(error, "preceding_h2_count", None)
        if preceding_h2_count is not None:
            details.append(
                {
                    "label": "Likely Word fix",
                    "value": (
                        f"“{h1_text}” uses Heading 1 after {preceding_h2_count} "
                        "headings that use Heading 2. If these are all main sections, "
                        f"in Word, select “{h1_text}” and apply the Heading 2 style. "
                        "Save the document, then import it again."
                    ),
                }
            )
        return details

    if error_code == "IMPORT-INTRODUCTION-STRUCTURE":
        return [
            {"label": "What we found", "value": message}
            for message in getattr(error, "messages", [])[:5]
        ]

    if error_code == "IMPORT-FILE-TYPE":
        details = []
        filename = getattr(uploaded_file, "name", "")
        content_type = getattr(uploaded_file, "content_type", "")
        if filename:
            details.append({"label": "File selected", "value": filename})
        if content_type:
            details.append({"label": "Detected file type", "value": content_type})
        return details

    if error_code == "IMPORT-VALIDATION-OTHER":
        return [
            {"label": "What we found", "value": message}
            for message in getattr(error, "messages", [])[:5]
        ]

    return []


def log_import_attempt(
    request, *, filename, is_reimport=False, nofo=None, error_code="", warning_count=0
):
    """Record one NOFO import attempt (success or failure) for the metrics dashboard."""
    ImportAttempt.objects.create(
        nofo=nofo,
        user=request.user if request.user.is_authenticated else None,
        filename=filename,
        is_reimport=is_reimport,
        error_code=error_code,
        warning_count=warning_count,
    )


class BaseNofoImportView(View):
    """
    Base class with common logic for parsing and processing NOFO uploads.
    Child classes can override:
      - get_template_name(): renders a template on GET request
      - handle_nofo_create(): method to handle creation/overwriting of NOFO object
    """

    template_name = "nofos/nofo_import.html"
    redirect_url_name = "nofos:nofo_import"
    # Marks NOFO Builder's own import views, as opposed to Composer's and
    # Compare's - those tools import different kinds of documents. It gates two
    # things: whether the attempt is recorded as an ImportAttempt, and whether a
    # parse failure gets one of NOFO Builder's catalogued error pages (#913).
    track_import_metrics = False
    # Overridden by NofosImportOverwriteView. Read by post()'s own failure
    # branches below so a parsing-stage failure during a reimport is logged
    # as a reimport (and tied to the NOFO being reimported), not as a failed
    # new import.
    is_reimport = False
    remove_word_instruction_boxes = False
    extract_scoped_tagline = False

    def get_template_name(self):
        """
        Allows child classes to override the template name if desired.
        """
        return self.template_name

    def get_redirect_url_name(self):
        """
        Return the URL name to use in case of ValidationError.
        """
        return self.redirect_url_name

    def get_redirect_url_kwargs(self):
        """
        Return any kwargs needed for the redirect.
        """
        return {}

    def get_retry_url(self):
        return reverse(
            self.get_redirect_url_name(), kwargs=self.get_redirect_url_kwargs()
        )

    def get(self, request, *args, **kwargs):
        """
        Default get method: just render a template.
        """
        return render(request, self.get_template_name(), self.get_context_data(request))

    def get_context_data(self, request):
        return {"WORD_IMPORT_STRICT_MODE": config.WORD_IMPORT_STRICT_MODE}

    def post(self, request, *args, **kwargs):
        """
        Common steps:
          1. Read uploaded file
          2. Parse string to HTML
          3. Clean/transform HTML
          4. Build sections and subsections as python dicts
        """
        # 1. Read uploaded file
        uploaded_file = request.FILES.get("nofo-import")
        # Best-effort filename for ImportAttempt logging if parsing fails below;
        # the real `filename` local (used on success) isn't computed until after.
        attempt_filename = getattr(uploaded_file, "name", "") or ""
        word_import = (
            getattr(uploaded_file, "content_type", "") == WORD_DOCUMENT_CONTENT_TYPE
        )

        def report_conversion_warnings(review_warnings, list_review_warnings):
            for warning in review_warnings:
                messages.warning(request, warning, extra_tags="word-import-review")
            for warning in list_review_warnings:
                messages.warning(request, warning, extra_tags="word-list-review")

        try:
            # 2–4. Shared upload conversion and section preparation.
            if isinstance(self, NofosImportNewView) and word_import:
                prepared = prepare_new_word_nofo(
                    uploaded_file,
                    section_parser=self.get_sections_and_subsections_from_soup,
                    report_conversion_warnings=report_conversion_warnings,
                )
            else:
                prepared = prepare_upload(
                    uploaded_file,
                    omit_leading_title=self.track_import_metrics,
                    remove_instruction_boxes=self.remove_word_instruction_boxes,
                    section_parser=self.get_sections_and_subsections_from_soup,
                    builder_import=isinstance(
                        self, (NofosImportNewView, NofosImportOverwriteView)
                    ),
                    extract_scoped_tagline=self.extract_scoped_tagline,
                    editable_intro=(
                        "required"
                        if self.is_reimport
                        and getattr(
                            getattr(self, "nofo", None),
                            "has_imported_introduction",
                            False,
                        )
                        else "generated"
                    ),
                    report_conversion_warnings=report_conversion_warnings,
                )
            content = prepared.content
            soup = content.soup
            sections = content.sections
            imported_tagline = content.imported_tagline

            # 5. Add instructions to subsections (only implemented in Composer)
            self.add_instructions_to_subsections(
                sections=sections, instructions_tables=content.instructions_tables
            )

        except ValidationError as e:
            error_codes = {
                error.code for error in getattr(e, "error_list", []) if error.code
            }

            known_codes = dict(SHARED_PARSE_VALIDATION_ERROR_CODES)
            if self.track_import_metrics:
                known_codes.update(BUILDER_PARSE_VALIDATION_ERROR_CODES)

            error_code = next(
                (
                    import_error_code
                    for code, import_error_code in known_codes.items()
                    if code in error_codes
                ),
                None,
            )

            if error_code is None:
                if not self.track_import_metrics:
                    # Composer and Compare still surface these inline on their
                    # own import form.
                    messages.error(request, ",".join(e.messages))
                    return redirect(
                        self.get_redirect_url_name(), **self.get_redirect_url_kwargs()
                    )

                # In NOFO Builder, the catch-all still gets a page and a code the
                # user can quote. It is the safety net, not the default: a failure
                # that keeps landing here has earned a code of its own. See
                # bloom_nofos/import_errors.py and documentation/IMPORT_ERROR_CODES.md.
                error_code = "IMPORT-VALIDATION-OTHER"

            log_exception(
                request,
                e,
                level=(
                    "warning"
                    if error_code in WARNING_LEVEL_IMPORT_ERROR_CODES
                    else "error"
                ),
                context=f"BaseNofoImportView:ValidationError:{error_code}",
                status=IMPORT_ERROR_CATALOG[error_code]["status"],
            )
            if self.track_import_metrics:
                log_import_attempt(
                    request,
                    filename=attempt_filename,
                    is_reimport=self.is_reimport,
                    nofo=getattr(self, "nofo", None),
                    error_code=error_code,
                )

            return render_import_error(
                request,
                error_code,
                error_details=parse_error_details(e, error_code, uploaded_file),
                retry_url=self.get_retry_url(),
            )

        except Exception as e:
            log_exception(
                request,
                e,
                context="BaseNofoImportView:Exception:IMPORT-UNEXPECTED",
                status=500,
            )
            if self.track_import_metrics:
                log_import_attempt(
                    request,
                    filename=attempt_filename,
                    is_reimport=self.is_reimport,
                    nofo=getattr(self, "nofo", None),
                    error_code="IMPORT-UNEXPECTED",
                )
            return render_import_server_error(request, retry_url=self.get_retry_url())

        filename = uploaded_file.name.strip()

        apply_import_section_defaults(sections)

        # 6. Hand off to child for nofo creation
        return self.handle_nofo_create(
            request,
            soup,
            sections,
            filename,
            *args,
            warning_count=prepared.warning_count,
            imported_tagline=imported_tagline,
            word_import=word_import,
            **kwargs,
        )

    @staticmethod
    def get_sections_and_subsections_from_soup(
        soup, top_heading_level, *, consume_scoped_tagline=False, consume_metadata=False
    ):
        """
        Parse a soup object to extract sections and subsections.
        Raise ValidationError if no sections are found.
        """
        return get_sections_and_subsections_from_soup(
            soup,
            top_heading_level,
            consume_scoped_tagline=consume_scoped_tagline,
            consume_metadata=consume_metadata,
        )

    def add_instructions_to_subsections(self, *, sections, instructions_tables) -> None:
        """
        Default behavior for BaseNofoImportView is to do nothing. Other views,
        specifically the Composer view, can override this to add instructions.
        """
        return

    def handle_nofo_create(self, request, soup, sections, filename, *args, **kwargs):
        """
        Child classes must override this method to create a new NOFO or overwrite an existing one.
        """
        raise NotImplementedError(
            "Child classes must implement handle_nofo_processing."
        )


class NofosImportNewView(BaseNofoImportView):
    """
    Handles importing a NEW NOFO from an uploaded file.
    """

    track_import_metrics = True
    remove_word_instruction_boxes = True
    extract_scoped_tagline = True

    def get_context_data(self, request):
        context = super().get_context_data(request)
        checker_enabled, _ = checker_access(request)
        context["show_readability_checker"] = checker_enabled
        context["show_design_settings"] = self.design_import_allowed(request.user)
        return context

    @staticmethod
    def design_import_allowed(user):
        return (
            config.HHS_NOFO_DESIGN_REPLAY_ENABLED
            and user.is_active
            and user.has_perm("nofos.import_design_handoff")
        )

    def design_import_error(self, request, filename, detail):
        code = "IMPORT-DESIGN-SETTINGS"
        log_import_attempt(request, filename=filename, error_code=code)
        return render_import_error(
            request,
            code,
            retry_url=self.get_retry_url(),
            error_details=[{"label": "Design settings", "value": detail}],
        )

    def post(self, request, *args, **kwargs):
        designs = request.FILES.getlist("nofo-design")
        if not designs:
            return super().post(request, *args, **kwargs)
        if not self.design_import_allowed(request.user):
            raise PermissionDenied
        words = request.FILES.getlist("nofo-import")
        filename = words[0].name if len(words) == 1 else ""
        try:
            if (
                len(words) != 1
                or not filename.lower().endswith(".docx")
                or words[0].content_type != WORD_DOCUMENT_CONTENT_TYPE
                or len(designs) != 1
                or not designs[0].name.lower().endswith(".json")
            ):
                raise DesignRequestError(
                    "Choose the original Word file and one design settings file."
                )
            design = design_replay.decode(designs[0].read(design_replay.MAX_BYTES + 1))
            digest = hashlib.sha256()
            for chunk in words[0].chunks():
                digest.update(chunk)
            words[0].seek(0)
            source_sha256 = digest.hexdigest()
            if source_sha256 != design["source_sha256"]:
                raise DesignRequestError(
                    "Choose the original Word file used for this design."
                )
        except DesignRequestError as exc:
            return self.design_import_error(request, filename, str(exc))
        return super().post(
            request, *args, design_upload=(source_sha256, design), **kwargs
        )

    def handle_nofo_create(self, request, soup, sections, filename, *args, **kwargs):
        """
        Create a new NOFO with the parsed data.
        """
        warning_count = kwargs.get("warning_count", 0)
        design_upload = kwargs.get("design_upload")
        try:
            with transaction.atomic() if design_upload else nullcontext():
                user = request.user
                if design_upload:
                    user = get_user_model().objects.select_for_update().get(pk=user.pk)
                    if (
                        user.group != request.user.group
                        or not self.design_import_allowed(user)
                    ):
                        raise PermissionDenied
                nofo = create_imported_nofo(
                    soup=soup,
                    sections=sections,
                    group=user.group,
                    imported_tagline=kwargs.get("imported_tagline"),
                    word_import=kwargs.get("word_import", False),
                    design_import=bool(design_upload),
                )
                nofo.filename = filename
                nofo.designer = (user.full_name or "").strip()
                nofo.save()
                if design_upload:
                    design_replay.apply_to_import(user, nofo, *design_upload)
                    repair = None
                    if "link_suggestion" in design_upload[1]:
                        try:
                            repair = design_link.review(
                                nofo, design_upload[1]["link_suggestion"]
                            )
                        except DesignRequestError:
                            raise DesignRequestError(
                                "The suggested link could not be verified. Export the design "
                                "without the suggestion and import again. Then use Check links."
                            ) from None

                create_nofo_audit_event(
                    event_type="nofo_import", document=nofo, user=user
                )
                log_import_attempt(
                    request,
                    filename=filename,
                    nofo=nofo,
                    warning_count=warning_count,
                )
                save_automatic_checkpoint(
                    request, nofo, NofoReadabilityCheckpoint.TRIGGER_IMPORT
                )

            source_opdiv = get_theme_warning_opdiv(nofo.opdiv)
            if (
                nofo.group in {"cdc", "fda", "oash"}
                and source_opdiv
                and source_opdiv != nofo.group
            ):
                messages.warning(
                    request,
                    f"The document’s OpDiv identifies {source_opdiv.upper()}. "
                    f"NOFO Builder applied the {nofo.group.upper()} theme "
                    "based on your group. "
                    "Check that you uploaded the intended document.",
                    extra_tags="import-opdiv-mismatch",
                )

            if design_upload:
                if repair:
                    request.session["design_link"] = {
                        "draft": str(nofo.pk),
                        "operator": str(user.pk),
                        "nonce": uuid.uuid4().hex,
                        "source": repair["source"],
                        "suggestion": repair["suggestion"],
                        "binding": design_link.binding(repair),
                    }
                messages.success(
                    request,
                    "Design applied to the new draft. Check the title and opportunity number.",
                )
                return redirect("nofos:nofo_edit", pk=nofo.id)
            return redirect("nofos:nofo_import_title", pk=nofo.id)

        except PermissionDenied:
            raise
        except DesignRequestError as e:
            return self.design_import_error(request, filename, str(e))
        except MistaggedHeadingError as e:
            log_exception(
                request,
                e,
                level="warning",
                context=(
                    "NofosImportNewView:MistaggedHeadingError:"
                    "IMPORT-HEADING-TOO-LONG"
                ),
                status=422,
            )
            log_import_attempt(
                request, filename=filename, error_code="IMPORT-HEADING-TOO-LONG"
            )
            return render_mistagged_heading_error(
                request,
                e,
                retry_url=self.get_retry_url(),
            )
        except ValidationError as e:
            opdiv_errors = getattr(e, "error_dict", {}).get("opdiv", [])
            is_blank_opdiv = any(error.code == "blank" for error in opdiv_errors)
            log_exception(
                request,
                e,
                context=(
                    "NofosImportNewView:ValidationError:IMPORT-OPDIV-BLANK"
                    if is_blank_opdiv
                    else "NofosImportNewView:ValidationError:IMPORT-CREATE-INVALID"
                ),
                status=400,
            )

            # Blank "Opdiv:" field gets a dedicated, actionable error page
            if is_blank_opdiv:
                log_import_attempt(
                    request, filename=filename, error_code="IMPORT-OPDIV-BLANK"
                )
                return render_import_error(
                    request,
                    "IMPORT-OPDIV-BLANK",
                    retry_url=self.get_retry_url(),
                )

            log_import_attempt(
                request, filename=filename, error_code="IMPORT-CREATE-INVALID"
            )
            return render_import_error(
                request,
                "IMPORT-CREATE-INVALID",
                error_details=document_validation_details(e),
                retry_url=self.get_retry_url(),
            )
        except Exception as e:
            log_exception(
                request,
                e,
                context="NofosImportNewView:Exception:IMPORT-UNEXPECTED",
                status=500,
            )
            log_import_attempt(
                request, filename=filename, error_code="IMPORT-UNEXPECTED"
            )
            return render_import_server_error(request, retry_url=self.get_retry_url())


class NofosImportOverwriteView(
    PreventIfArchivedOrCancelledMixin, GroupAccessObjectMixin, BaseNofoImportView
):
    """
    Handles overwriting an existing NOFO with new content.
    """

    template_name = "nofos/nofo_import_overwrite.html"
    redirect_url_name = "nofos:nofo_import_overwrite"
    archived_error_message = "Can’t reimport an archived NOFO."
    track_import_metrics = True
    remove_word_instruction_boxes = True
    is_reimport = True
    extract_scoped_tagline = True

    def dispatch(self, request, *args, **kwargs):
        """
        Grab the NOFO by pk so that it's available in get() and post() methods.
        """
        self.nofo = get_object_or_404(Nofo, pk=kwargs.get("pk"))
        return super().dispatch(request, *args, **kwargs)

    def get_redirect_url_kwargs(self):
        return {"pk": self.kwargs["pk"]}

    def get(self, request, *args, **kwargs):
        context = {
            "nofo": self.nofo,
            "WORD_IMPORT_STRICT_MODE": config.WORD_IMPORT_STRICT_MODE,
        }
        return render(request, self.get_template_name(), context)

    def handle_nofo_create(self, request, soup, sections, filename, *args, **kwargs):
        """
        Overwrite an existing NOFO with the new sections.
        """
        warning_count = kwargs.get("warning_count", 0)
        nofo = self.nofo
        if nofo.status in ["published", "review", "doge", "paused"]:
            log_import_attempt(
                request,
                filename=filename,
                is_reimport=True,
                nofo=nofo,
                error_code="REIMPORT-STATUS-BLOCKED",
            )
            return render_import_error(
                request,
                "REIMPORT-STATUS-BLOCKED",
                summary_context={"status": nofo.get_status_display()},
                retry_url=reverse("nofos:nofo_edit_status", kwargs={"pk": nofo.id}),
                retry_label="Change this NOFO’s status",
            )

        if_preserve_page_breaks = request.POST.get("preserve_page_breaks") == "on"

        new_opportunity_number = suggest_nofo_opportunity_number(soup)
        # If opportunity numbers do not match, redirect to "confirm" view
        if nofo.number.lower() != new_opportunity_number.lower():
            # If not, redirect to confirmation page
            request.session["reimport_data"] = {
                "soup": str(soup),
                "filename": filename,
                "new_opportunity_number": new_opportunity_number,
                "if_preserve_page_breaks": if_preserve_page_breaks,
                "warning_count": warning_count,
                "imported_tagline": kwargs.get("imported_tagline"),
                "word_import": kwargs.get("word_import", False),
            }
            return redirect("nofos:nofo_import_confirm_overwrite", pk=nofo.id)

        # Step 3: Proceed with reimport
        return self.reimport_nofo(
            request,
            nofo,
            soup,
            sections,
            filename,
            if_preserve_page_breaks,
            warning_count,
            imported_tagline=kwargs.get("imported_tagline"),
            word_import=kwargs.get("word_import", False),
        )

    @staticmethod
    def reimport_nofo(
        request,
        nofo,
        soup,
        sections,
        filename,
        if_preserve_page_breaks,
        warning_count=0,
        *,
        imported_tagline=None,
        word_import=False,
    ):
        """
        Handles the actual reimport logic, allowing external calls without requiring an instance.
        """
        if word_import:
            normalize_fy27_key_facts_spacing(soup, sections)
        try:
            with transaction.atomic():
                page_breaks = {}
                if if_preserve_page_breaks:
                    page_breaks = preserve_subsection_metadata(nofo, sections)

                # cloning a nofo creates a past revision and then archives it immediately
                duplicate_nofo(nofo, is_successor=True)

                nofo = overwrite_nofo(
                    nofo, sections, hrsa_import=is_hrsa_nofo_import(soup)
                )

                # restore page breaks
                if if_preserve_page_breaks and page_breaks:
                    nofo = restore_subsection_metadata(nofo, page_breaks)

                imported_tagline = add_headings_to_document(
                    nofo, extra_link_text=imported_tagline
                )
                add_page_breaks_to_headings(nofo)
                suggest_all_nofo_fields(
                    nofo,
                    soup,
                    first_time_import=False,
                    imported_tagline=imported_tagline,
                    word_import=word_import,
                )
                nofo.filename = filename
                nofo.save()

                create_nofo_audit_event(
                    event_type="nofo_reimport", document=nofo, user=request.user
                )
                log_import_attempt(
                    request,
                    filename=filename,
                    is_reimport=True,
                    nofo=nofo,
                    warning_count=warning_count,
                )

            # Outside the reimport transaction: a slow or failed calculation
            # must not hold the NOFO's rows or roll back the reimport.
            checkpoint = save_automatic_checkpoint(
                request, nofo, NofoReadabilityCheckpoint.TRIGGER_REIMPORT
            )
            message = f"Re-imported NOFO from file: {nofo.filename}"
            if checkpoint:
                message += (
                    ". Readability metrics were saved automatically as a snapshot,"
                    " so you can compare the current NOFO with earlier snapshots."
                )
            messages.success(request, message)
            return redirect("nofos:nofo_edit", pk=nofo.id)

        except MistaggedHeadingError as e:
            log_exception(
                request,
                e,
                level="warning",
                context=(
                    "NofosImportOverwriteView:MistaggedHeadingError:"
                    "IMPORT-HEADING-TOO-LONG"
                ),
                status=422,
            )
            log_import_attempt(
                request,
                filename=filename,
                is_reimport=True,
                nofo=nofo,
                error_code="IMPORT-HEADING-TOO-LONG",
            )
            return render_mistagged_heading_error(
                request,
                e,
                retry_url=reverse(
                    "nofos:nofo_import_overwrite", kwargs={"pk": nofo.id}
                ),
            )
        except ValidationError as e:
            log_exception(
                request,
                e,
                context="NofosImportOverwriteView:ValidationError:REIMPORT-DOCUMENT-INVALID",
                status=400,
            )
            log_import_attempt(
                request,
                filename=filename,
                is_reimport=True,
                nofo=nofo,
                error_code="REIMPORT-DOCUMENT-INVALID",
            )
            return render_import_error(
                request,
                "REIMPORT-DOCUMENT-INVALID",
                error_details=document_validation_details(e),
                retry_url=reverse(
                    "nofos:nofo_import_overwrite", kwargs={"pk": nofo.id}
                ),
            )
        except Exception as e:
            log_exception(
                request,
                e,
                context="NofosImportOverwriteView:Exception:IMPORT-UNEXPECTED",
                status=500,
            )
            log_import_attempt(
                request,
                filename=filename,
                is_reimport=True,
                nofo=nofo,
                error_code="IMPORT-UNEXPECTED",
            )
            return render_import_server_error(
                request,
                retry_url=reverse(
                    "nofos:nofo_import_overwrite", kwargs={"pk": nofo.id}
                ),
            )


class NofosConfirmReimportView(GroupAccessObjectMixin, View):
    """
    Renders a confirmation page if the uploaded NOFO ID doesn’t match the existing NOFO.
    """

    template_name = "nofos/nofo_import_confirm_overwrite.html"

    def get(self, request, pk, *args, **kwargs):
        nofo = get_object_or_404(Nofo, pk=pk)

        reimport_data = request.session.get("reimport_data", None)
        # Redirect if no session data
        if not reimport_data:
            return redirect("nofos:nofo_import_overwrite", pk=nofo.id)

        context = {
            "nofo": nofo,
            "filename": reimport_data.get("filename", ""),
            "new_opportunity_number": reimport_data.get("new_opportunity_number", ""),
        }
        return render(request, self.template_name, context)

    def post(self, request, pk, *args, **kwargs):
        nofo = get_object_or_404(Nofo, pk=pk)

        reimport_data = request.session.pop("reimport_data", None)
        # Redirect if no session data
        if not reimport_data:
            return redirect("nofos:nofo_import_overwrite", pk=nofo.id)

        soup = BeautifulSoup(reimport_data["soup"], "html.parser")
        # The stored HTML is already processed, but the import-only note marker
        # was removed before storage. Mark standalone notes again (IMPORT-080);
        # this is idempotent for labels that are already standardized.
        normalize_note_labels(soup)
        top_heading_level = resolve_section_heading_level(builder_import_content(soup))

        sections = BaseNofoImportView.get_sections_and_subsections_from_soup(
            soup, top_heading_level, consume_scoped_tagline=True, consume_metadata=True
        )

        filename = reimport_data["filename"]
        if_preserve_page_breaks = reimport_data["if_preserve_page_breaks"]
        warning_count = reimport_data.get("warning_count", 0)

        return NofosImportOverwriteView.reimport_nofo(
            request,
            nofo,
            soup,
            sections,
            filename,
            if_preserve_page_breaks,
            warning_count,
            imported_tagline=reimport_data.get("imported_tagline"),
            word_import=reimport_data.get("word_import", False),
        )


class NofoDuplicateView(
    PreventIfArchivedOrCancelledMixin, GroupAccessObjectMixin, DetailView
):
    model = Nofo

    def get(self, request, pk):
        original = get_object_or_404(Nofo, pk=pk)

        new_nofo = duplicate_nofo(original, duplicated_by=request.user)

        return redirect("nofos:nofo_duplicate_title", pk=new_nofo.pk)


class BaseNofoEditView(
    PreventIfArchivedOrCancelledMixin, GroupAccessObjectMixin, UpdateView
):
    model = Nofo

    archived_error_message = "Can’t update an archived NOFO."

    def get_success_url(self):
        return self.object.get_absolute_url()


class BaseNofoImportTitleView(BaseNofoEditView):
    """
    Base view for setting or updating a NOFO title and short name.
    Child classes decide what happens next.
    """

    success_message = None  # override in subclasses

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["page_title"] = "Name your NOFO"
        return context

    def save_title(self, form):
        nofo = self.object
        nofo.title = form.cleaned_data["title"]
        nofo.short_name = form.cleaned_data.get("short_name")
        nofo.save()
        return nofo

    def form_valid(self, form):
        nofo = self.save_title(form)

        message = self.get_success_message(nofo)
        if message:
            messages.success(self.request, message)

        return self.handle_success(nofo)

    def get_success_message(self, nofo):
        if not self.success_message:
            return None
        return self.success_message.format(
            nofo_id=nofo.id, nofo_name=nofo.short_name or nofo.title
        )

    def handle_success(self, nofo):
        """
        Subclasses must implement redirect behavior.
        """
        raise NotImplementedError


class NofoImportTitleView(BaseNofoImportTitleView):
    form_class = NofoImportTitleForm
    template_name = "nofos/nofo_import_title.html"

    success_message = "View NOFO: <a href='/nofos/{nofo_id}/edit'>{nofo_name}</a>"

    def get_success_message(self, nofo):
        message = super().get_success_message(nofo)
        # Only claim a save that happened: the import's checkpoint is best effort.
        if NofoReadabilityCheckpoint.objects.filter(
            score__nofo=nofo, trigger=NofoReadabilityCheckpoint.TRIGGER_IMPORT
        ).exists():
            message += ". Readability snapshot saved."
        return message

    def handle_success(self, nofo):
        if nofo.number.startswith("NOFO #"):
            return redirect("nofos:nofo_import_number", pk=nofo.id)

        return redirect("nofos:nofo_index")


class NofoDuplicateTitleView(BaseNofoImportTitleView):
    form_class = NofoImportTitleForm
    template_name = "nofos/nofo_import_title.html"

    success_message = (
        "View duplicated NOFO: <a href='/nofos/{nofo_id}/edit'>{nofo_name}</a>"
    )

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["page_title"] = "Name your duplicated NOFO"
        return context

    def handle_success(self, nofo):
        return redirect("nofos:nofo_index")


class NofoImportNumberView(BaseNofoEditView):
    form_class = NofoNumberForm
    template_name = "nofos/nofo_import_number.html"

    def get_success_url(self):
        return reverse_lazy("nofos:nofo_index")


###########################################################
################### NOFO METADATA VIEWS ###################
###########################################################


class NofoEditModificationView(
    PreventIfArchivedOrCancelledMixin, GroupAccessObjectMixin, UpdateView
):
    model = Nofo
    template_name = "nofos/nofo_edit_modifications.html"
    fields = ["modifications"]  # Allow only modifications to be edited
    context_object_name = "nofo"

    archived_error_message = "Can’t add modifications to an archived NOFO."

    def form_valid(self, form):
        """Handle NOFO modification update."""
        nofo = form.instance
        submitted_date = self.request.POST.get("modifications", "").strip()

        # Convert date format if needed
        if "/" in submitted_date:
            submitted_date = datetime.strptime(submitted_date, "%m/%d/%Y").strftime(
                "%Y-%m-%d"
            )

        parsed_date = dateparse.parse_date(submitted_date) if submitted_date else None

        if submitted_date and not parsed_date:
            messages.error(self.request, "Invalid date format.")
            return render(
                self.request,
                "nofos/nofo_edit_modifications.html",
                {"nofo": nofo},
                status=400,
            )

        modifications_update_announcement_text(nofo)

        nofo.modifications = parsed_date
        nofo.save()

        # Check if a "Modifications" section exists, create it if needed
        modifications_section, created = nofo.sections.get_or_create(
            name="Modifications",
            defaults={
                "html_id": "modifications",
                "order": Section.get_next_order(nofo),
                "has_section_page": False,
            },
        )

        if created:
            # Create initial subsection with modifications table
            Subsection.objects.create(
                section=modifications_section,
                name="",
                tag="",
                body=(
                    "| Modification description | Date updated |\n"
                    "|--------------------------|--------------|\n"
                    "|                          |              |\n"
                    "|                          |              |\n"
                    "|                          |              |\n"
                ),
                order=1,
            )
            messages.success(
                self.request,
                f"NOFO is ‘modified’. Added message to cover page and created new section: “<a href='#{modifications_section.html_id}'>{modifications_section.name}</a>”",
            )
        else:
            messages.success(
                self.request,
                f"New modification date: “{dateformat.format(nofo.modifications, 'F j, Y')}”",
            )

        return redirect("nofos:nofo_edit", pk=nofo.id)


class NofoEditTitleView(BaseNofoEditView):
    form_class = NofoTitleForm
    template_name = "nofos/nofo_edit_title.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["subsection_matches"] = find_subsections_with_nofo_field_value(
            self.object, "title"
        )
        return context

    @transaction.atomic
    def form_valid(self, form):
        old_title = Nofo.objects.get(pk=self.object.pk).title

        response = super().form_valid(form)

        new_title = form.cleaned_data.get("title")
        subsection_ids = self.request.POST.getlist("replace_subsections")

        updated_subsections = replace_value_in_subsections(
            subsection_ids,
            old_value=old_title,
            new_value=new_title,
        )

        success_message = "Updated title to “{}”".format(new_title)

        if updated_subsections:
            subsection_list_html = "".join(
                "<li><a href='#{}'>{}</a></li>".format(
                    sub.html_id, sub.name or "(#){}".format(sub.order)
                )
                for sub in updated_subsections
            )

            success_message += format_html(
                ", and {} subsection{}:</p><ol class='usa-list margin-top-1 margin-bottom-0'>{}</ol>",
                len(updated_subsections),
                "" if len(updated_subsections) == 1 else "s",
                mark_safe(subsection_list_html),
            )

        messages.success(self.request, success_message)

        return response


class NofoEditShortNameView(BaseNofoEditView):
    form_class = NofoShortNameForm
    template_name = "nofos/nofo_edit_short_name.html"


class NofoEditCoachDesignerView(BaseNofoEditView):
    form_class = NofoCoachDesignerForm
    template_name = "nofos/nofo_edit_coach_designer.html"

    def get_form_kwargs(self):
        kwargs = super(NofoEditCoachDesignerView, self).get_form_kwargs()
        kwargs["user"] = self.request.user
        return kwargs


class NofoEditNumberView(BaseNofoEditView):
    form_class = NofoNumberForm
    template_name = "nofos/nofo_edit_number.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["subsection_matches"] = find_subsections_with_nofo_field_value(
            self.object, "number"
        )
        return context

    @transaction.atomic
    def form_valid(self, form):
        old_number = Nofo.objects.get(pk=self.object.pk).number

        response = super().form_valid(form)

        new_number = form.cleaned_data.get("number")
        subsection_ids = self.request.POST.getlist("replace_subsections")

        updated_subsections = replace_value_in_subsections(
            subsection_ids,
            old_value=old_number,
            new_value=new_number,
        )

        success_message = "Updated opportunity number to “{}”".format(new_number)

        if updated_subsections:
            subsection_list_html = "".join(
                "<li><a href='#{}'>{}</a></li>".format(
                    sub.html_id, sub.name or "(#){}".format(sub.order)
                )
                for sub in updated_subsections
            )

            success_message += format_html(
                ", and {} subsection{}:</p><ol class='usa-list margin-top-1 margin-bottom-0'>{}</ol>",
                len(updated_subsections),
                "" if len(updated_subsections) == 1 else "s",
                mark_safe(subsection_list_html),
            )

        messages.success(self.request, success_message)

        return response


class NofoEditRelatedOpportunitiesView(BaseNofoEditView):
    form_class = NofoRelatedOpportunitiesForm
    template_name = "nofos/nofo_edit_related_opportunities.html"

    def dispatch(self, request, *args, **kwargs):
        self.object = self.get_object()
        if not self.object.related_opportunities_enabled:
            raise Http404
        return super().dispatch(request, *args, **kwargs)


class NofoEditAssistanceListingNumberView(BaseNofoEditView):
    form_class = NofoAssistanceListingNumberForm
    template_name = "nofos/nofo_edit_assistance_listing_number.html"

    def dispatch(self, request, *args, **kwargs):
        if not config.HHS_NOFO_ASSISTANCE_LISTING_ENABLED:
            raise Http404("Assistance listing number is not enabled.")

        return super().dispatch(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["subsection_matches"] = find_subsections_with_nofo_field_value(
            self.object, "assistance_listing_number"
        )
        return context

    @transaction.atomic
    def form_valid(self, form):
        old_value = Nofo.objects.get(pk=self.object.pk).assistance_listing_number

        response = super().form_valid(form)

        new_value = form.cleaned_data.get("assistance_listing_number")
        subsection_ids = self.request.POST.getlist("replace_subsections")

        updated_subsections = replace_value_in_subsections(
            subsection_ids,
            old_value=old_value,
            new_value=new_value,
        )

        success_message = "Updated assistance listing number to “{}”".format(new_value)

        if updated_subsections:
            subsection_list_html = "".join(
                "<li><a href='#{}'>{}</a></li>".format(
                    sub.html_id, sub.name or "(#){}".format(sub.order)
                )
                for sub in updated_subsections
            )

            success_message += format_html(
                ", and {} subsection{}:</p><ol class='usa-list margin-top-1 margin-bottom-0'>{}</ol>",
                len(updated_subsections),
                "" if len(updated_subsections) == 1 else "s",
                mark_safe(subsection_list_html),
            )

        messages.success(self.request, success_message)

        return response


class NofoEditGroupView(BaseNofoEditView):
    form_class = NofoGroupForm
    template_name = "nofos/nofo_edit_group.html"


class NofoEditApplicationDeadlineView(BaseNofoEditView):
    form_class = NofoApplicationDeadlineForm
    template_name = "nofos/nofo_edit_application_deadline.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["subsection_matches"] = find_subsections_with_nofo_field_value(
            self.object, "application_deadline"
        )
        return context

    @transaction.atomic
    def form_valid(self, form):
        old_deadline = Nofo.objects.get(pk=self.object.pk).application_deadline

        response = super().form_valid(form)

        new_deadline = form.cleaned_data.get("application_deadline")
        subsection_ids = self.request.POST.getlist("replace_subsections")

        updated_subsections = replace_value_in_subsections(
            subsection_ids,
            old_value=old_deadline,
            new_value=new_deadline,
        )

        success_message = "Updated application deadline to “{}”".format(new_deadline)

        if updated_subsections:
            # add list of changed subsections to success message
            subsection_list_html = "".join(
                [
                    "<li><a href='#{}'>{}</a></li>".format(
                        sub.html_id, sub.name or "(#){}".format(sub.order)
                    )
                    for sub in updated_subsections
                ]
            )

            success_message += format_html(
                ", and {} subsection{}:</p><ol class='usa-list margin-top-1 margin-bottom-0'>{}</ol>",
                len(updated_subsections),
                "" if len(updated_subsections) == 1 else "s",
                mark_safe(subsection_list_html),
            )

        messages.success(self.request, success_message)

        return response


class NofoEditTaglineView(BaseNofoEditView):
    form_class = NofoTaglineForm
    template_name = "nofos/nofo_edit_tagline.html"


class NofoEditMetadataView(BaseNofoEditView):
    form_class = NofoMetadataForm
    template_name = "nofos/nofo_edit_metadata.html"


class NofoEditOpDivView(BaseNofoEditView):
    form_class = NofoOpDivForm
    template_name = "nofos/nofo_edit_opdiv.html"


class NofoEditAgencyView(BaseNofoEditView):
    form_class = NofoAgencyForm
    template_name = "nofos/nofo_edit_agency.html"


class NofoEditSubagencyView(BaseNofoEditView):
    form_class = NofoSubagencyForm
    template_name = "nofos/nofo_edit_subagency.html"


class NofoEditSubagency2View(BaseNofoEditView):
    form_class = NofoSubagency2Form
    template_name = "nofos/nofo_edit_subagency2.html"


class NofoEditBeforeYouBeginPageView(BaseNofoEditView):
    form_class = NofoBeforeYouBeginForm
    template_name = "nofos/nofo_edit_byb.html"

    def dispatch(self, request, *args, **kwargs):
        nofo = get_object_or_404(Nofo, pk=kwargs.get("pk"))
        if nofo.has_imported_introduction:
            raise PermissionDenied(
                "This NOFO uses editable introductory content. Edit its subsections instead of selecting a template."
            )
        return super().dispatch(request, *args, **kwargs)


class NofoEditThemeOptionsView(BaseNofoEditView):
    form_class = NofoThemeOptionsForm
    template_name = "nofos/nofo_edit_theme_options.html"

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs["user"] = self.request.user  # pass user to form
        return kwargs

    def get(self, request, *args, **kwargs):
        self.object = self.get_object()
        if user_is_nih_group(request.user):
            fields_to_update = [
                field
                for field in NIH_THEME_DEFAULTS
                if getattr(self.object, field) not in NIH_ALLOWED_CHOICES[field]
            ]
            if fields_to_update:
                for field in fields_to_update:
                    setattr(self.object, field, NIH_THEME_DEFAULTS[field])
                self.object.save()
        form = self.get_form()
        return self.render_to_response(self.get_context_data(form=form))


class NofoEditCoverImageView(BaseNofoEditView):
    form_class = NofoCoverImageForm
    template_name = "nofos/nofo_edit_cover_image.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["nofo_cover_image"] = get_document_cover_image(self.object)
        messages.success(
            self.request, "NOFO cover image has been successfully updated."
        )
        return context


class NofoUploadCoverImageView(BaseNofoEditView):
    form_class = NofoCoverImageForm
    template_name = "nofos/nofo_upload_cover_image.html"
    context_object_name = "nofo"

    def post(self, request, *args, **kwargs):
        """Handle POST request with file upload using the upload_cover_image_to_s3 function."""

        self.object = self.get_object()

        uploaded_file = request.FILES.get("cover_image")
        alt_text = request.POST.get("cover_image_alt_text", "")

        if not uploaded_file:
            messages.error(request, "Please select a file to upload.")
            return self.get(request, *args, **kwargs)

        try:
            upload_cover_image_to_s3(self.object, uploaded_file, alt_text)
            messages.success(request, f"Cover image has been successfully uploaded.")
            return redirect("nofos:nofo_edit", pk=self.object.pk)
        except ValidationError as e:
            messages.error(request, f"Failed to upload cover image: {e.message}")
            return self.get(request, *args, **kwargs)
        except Exception as e:
            messages.error(
                request, f"Failed to upload cover image. Contact an administrator."
            )
            return self.get(request, *args, **kwargs)


class NofoDeleteCoverImageView(BaseNofoEditView):
    def post(self, request, *args, **kwargs):
        """Handle DELETE request to remove cover image."""
        self.object = self.get_object()
        try:
            remove_cover_image_from_s3(self.object)
            messages.success(request, "Cover image removed successfully.")
        except Exception as e:
            messages.error(request, f"Failed to remove cover image: {str(e)}")
        return redirect("nofos:nofo_edit", pk=self.object.pk)


class NofoEditStatusView(BaseNofoEditView):
    form_class = NofoStatusForm
    template_name = "nofos/nofo_edit_status.html"
    cancelled_error_message = (
        None  # setting None allows us to edit status for cancelled NOFOs
    )


###########################################################
##################### NOFO HISTORY ########################
###########################################################


class BaseNofoHistoryView(DetailView):
    """
    Mixin to provide common functionality for BaseNOFO-object history views.
    """

    events_per_page = 25  # Show 25 events per batch

    # Must be set by child classes
    model = None

    def get_event_formatting_options(self):
        """
        Allows child classes to specify options for formatting audit events.
        """
        return {}

    def get_document_model_name(self):
        """
        Allows child classes to specify the document model name for audit events.
        """
        return "nofo"

    def get_section_model_name(self):
        """
        Allows child classes to specify the section model name for audit events.
        """
        return "section"

    def get_subsection_model_name(self):
        """
        Allows child classes to specify the subsection model name for audit events.
        """
        return "subsection"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        try:
            offset = max(0, int(self.request.GET.get("offset", 0)))
        except (TypeError, ValueError):
            offset = 0
        if offset > 2**31 - 1:
            offset = 0
        limit = self.events_per_page
        self.document = self.object

        # Get audit events for this document
        page = get_audit_events_page(self.document, offset=offset, limit=limit)
        formatting_options = audit_event_formatting_options(
            page[:limit], self.get_event_formatting_options()
        )

        # Slice the results for pagination
        context["audit_events"] = [
            format_audit_event(e, formatting_options) for e in page[:limit]
        ]
        context["has_more"] = len(page) > limit
        context["next_offset"] = offset + limit

        return context


class NofoHistoryView(
    PreventIfArchivedOrCancelledMixin, GroupAccessObjectMixin, BaseNofoHistoryView
):
    model = Nofo
    template_name = "nofos/nofo_history.html"
    events_per_page = 25  # Show 25 events per batch

    archived_error_message = "Archived NOFOs don’t have an audit history."
    cancelled_error_message = None  # setting None allows us to view for cancelled NOFOs

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        self.nofo = self.document
        annotate_removed_users(context["audit_events"])

        # find previous versions, if any
        context["ancestor_nofos"] = Nofo.objects.filter(successor=self.object).order_by(
            "created"
        )

        context["audit_events"] = [
            self.annotate_event_with_should_link_to_diff(e)
            for e in context["audit_events"]
        ]

        return context

    @staticmethod
    def annotate_event_with_should_link_to_diff(event):
        """
        Annotate an audit event with a 'should_link_to_diff' boolean attribute.
        This indicates whether the event should link to a diff view.
        """
        event["should_link_to_diff"] = False

        # Events for non-subsections do not get diffs
        if "subsection" not in event["object_type"].lower():
            return event

        # Events where 'body' was not changed do not get diffs
        changed_fields = event.get("changed_fields", {})
        if "body" not in changed_fields:
            return event

        bodies = changed_fields.get("body")
        # A comparison belongs on the comparison page, not on every history row.
        # Deleted subsections retain history but have no live comparison destination.
        if (
            event.get("object_exists")
            and isinstance(bodies, (list, tuple))
            and len(bodies) == 2
            and bodies[0] != bodies[1]
        ):
            event["should_link_to_diff"] = True
        return event


class NofoHistoryCompareView(GroupAccessObjectMixin, View):
    """
    View to compare two versions of a subsection and show the diff
    between their bodies.
    URL: /nofos/<nofo_id>/history/compare/<event_id>
    """

    def get(self, request, pk, event_id):
        context = {}

        document = get_object_or_404(Nofo, pk=pk)
        event = get_audit_event_by_id(event_id)
        subsection = get_object_or_404(Subsection, pk=event.object_id)

        context["event"] = event
        context["document"] = document
        context["subsection"] = subsection

        context["back_url"] = reverse_lazy("nofos:nofo_history", kwargs={"pk": pk})

        changed_fields = safe_get_changed_fields(event)
        # We can assume presence of 'body' on the event -- we only link to
        # this page if 'body' was changed
        old_body, new_body = changed_fields.get("body")
        if has_diff(
            diff := html_diff(
                markdownify(old_body),
                markdownify(new_body),
            )
        ):
            context["diff_old"] = extract_old_diff(diff)
            context["diff_new"] = extract_new_diff(diff)

        return render(request, "nofos/nofo_history_compare.html", context)


class NofoModificationsHistoryView(
    PreventIfArchivedOrCancelledMixin, GroupAccessObjectMixin, DetailView
):
    model = Nofo
    template_name = "nofos/nofo_history_modifications.html"
    context_object_name = "nofo"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)

        all_events = get_audit_events_for_nofo(self.object, reverse=False)
        modifications_date = None

        for event in all_events:
            try:
                changed = json.loads(event.changed_fields)
            except Exception:
                continue

            # set modifications_date by finding the "modifications" change event
            if changed and "modifications" in changed:
                modifications_date = event.datetime
                break

        # If no modifications_date, there are no post-modification events, return nothing
        if not modifications_date:
            context["modification_events"] = []
            return context

        # Gather relevant events after the modifications flag was added
        filtered_events = []
        for event in all_events:
            # skip events happening before modifications date
            if event.datetime <= modifications_date:
                continue

            # Skip custom audit events
            try:
                changed = json.loads(event.changed_fields)
                if changed.get("action") in [
                    "nofo_import",
                    "nofo_print",
                    "nofo_reimport",
                ]:
                    continue
            except Exception:
                pass

            # Skip events related to "Modifications" section
            if event.content_type.model == "section":
                if "Modifications" in event.object_repr:
                    continue

            # Skip events for subsections belonging to "Modifications" section
            if event.content_type.model == "subsection":
                try:
                    subsection = Subsection.objects.get(id=event.object_id)
                    if subsection.section.name == "Modifications":
                        continue  # Skip this event
                except Subsection.DoesNotExist:
                    continue  # Skip if the subsection is gone

            filtered_events.append(format_audit_event(event))

        filtered_events = deduplicate_audit_events_by_day_and_object(filtered_events)

        context["modification_events"] = filtered_events
        context["modification_date"] = modifications_date

        # Find the first subsection under the "Modifications" section
        try:
            modifications_section = self.object.sections.get(name="Modifications")
            modifications_subsection = modifications_section.subsections.order_by(
                "order"
            ).first()
        except Section.DoesNotExist:
            modifications_subsection = None

        context["modifications_subsection"] = modifications_subsection
        return context


###########################################################
################## NOFO FUNCTION VIEWS ####################
###########################################################


class NofoFindReplaceView(
    PreventIfArchivedOrCancelledMixin,
    PreventIfPublishedMixin,
    GroupAccessObjectMixin,
    DetailView,
):
    model = Nofo
    template_name = "nofos/nofo_find_replace.html"
    context_object_name = "nofo"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)

        # Get find_text from either POST or GET parameters
        find_text = self.request.POST.get("find_text", "") or self.request.GET.get(
            "find_text", ""
        )
        if find_text:
            context["find_text"] = find_text
            context["replace_text"] = self.request.POST.get("replace_text", "")

            # Find matches if find_text is provided and at least 3 chars
            if len(find_text.strip()) > 2:
                context["subsection_matches"] = find_matches_with_context(
                    self.object, find_text, include_name=True
                )

        return context

    def post(self, request, *args, **kwargs):
        nofo = self.get_object()
        find_text = request.POST.get("find_text", "").strip()
        replace_text = request.POST.get("replace_text", "").strip()
        action = request.POST.get("action", "")

        if not find_text:
            messages.error(request, "Please enter text to find.")
            return self.get(request, *args, **kwargs)

        if len(find_text) <= 2:
            messages.error(
                request, "Error: Search terms must be at least 3 characters."
            )
            return self.get(request, *args, **kwargs)

        if action == "find":
            # Show preview with matches
            return self.get(request, *args, **kwargs)

        elif action == "replace":
            # Only validate replace_text if subsections are selected
            selected_subsections = request.POST.getlist("replace_subsections")
            if selected_subsections and not replace_text:
                messages.error(request, "Please enter text to replace with.")
                return self.get(request, *args, **kwargs)

            # Use the existing replace_value_in_subsections function with only selected subsections
            updated_subsections = replace_value_in_subsections(
                selected_subsections, find_text, replace_text, include_name=True
            )

            if updated_subsections:
                subsection_list_html = "".join(
                    "<li><a href='#{}'>{}</a></li>".format(
                        sub.html_id, sub.name or "(#){}".format(sub.order)
                    )
                    for sub in updated_subsections
                )

                success_message = format_html(
                    "Replaced all instances of '{}' with '{}' in {} subsection{}:</p><ol class='usa-list margin-top-1 margin-bottom-0'>{}</ol>",
                    find_text,
                    replace_text,
                    len(updated_subsections),
                    "" if len(updated_subsections) == 1 else "s",
                    mark_safe(subsection_list_html),
                )
                messages.success(request, success_message)
            else:
                messages.info(request, f"No instances of '{find_text}' were found.")

            return redirect("nofos:nofo_edit", pk=nofo.id)

        return self.get(request, *args, **kwargs)


class NofoRemovePageBreaksView(
    PreventIfArchivedOrCancelledMixin,
    PreventIfPublishedMixin,
    GroupAccessObjectMixin,
    DetailView,
):
    model = Nofo
    template_name = "nofos/nofo_remove_page_breaks.html"
    context_object_name = "nofo"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        nofo = self.get_object()

        # Count page breaks and collect subsections with page breaks
        pagebreak_count = 0
        subsections_with_breaks = []

        for section in nofo.sections.all():
            for subsection in section.subsections.all():
                # Look for CSS class pagebreaks
                css_breaks = 0
                if subsection.html_class:
                    css_breaks = sum(
                        1
                        for c in subsection.html_class.split()
                        if c.startswith("page-break")
                    )

                # Look for the word "page-break" in the subsection content
                word_breaks = subsection.body.lower().count("page-break")

                total_breaks = css_breaks + word_breaks
                if total_breaks > 0:
                    # Extract and highlight the context around page breaks
                    highlighted_body = extract_page_break_context(
                        subsection.body, subsection.html_class
                    )

                    subsections_with_breaks.append(
                        {
                            "section": section,
                            "subsection": subsection,
                            "subsection_body_highlight": highlighted_body,
                        }
                    )
                    pagebreak_count += total_breaks

        context["pagebreak_count"] = pagebreak_count
        context["subsection_matches"] = subsections_with_breaks
        return context

    def post(self, request, *args, **kwargs):
        nofo = self.get_object()

        # Get the list of subsection IDs that should have page breaks removed
        subsections_to_remove = request.POST.getlist("replace_subsections")

        # Convert string UUIDs to actual UUID objects for comparison
        subsections_to_remove = [uuid.UUID(id) for id in subsections_to_remove if id]

        # Remove pagebreaks from selected subsections
        pagebreaks_removed = 0
        for section in nofo.sections.all():
            for subsection in section.subsections.all():
                if subsection.id in subsections_to_remove:
                    # Count page breaks before removal
                    subsection_page_breaks = count_page_breaks_subsection(subsection)
                    if subsection_page_breaks > 0:
                        # Store the count of page breaks before removal
                        pagebreaks_removed += subsection_page_breaks

                        # Use the remove_page_breaks_from_subsection function and capture the returned subsection
                        subsection = remove_page_breaks_from_subsection(subsection)

                        # Save the updated subsection
                        subsection.save()

        # Restore the original page breaks that should be there
        add_page_breaks_to_headings(nofo)

        if pagebreaks_removed == 1:
            messages.success(request, "1 page break has been removed.")
        else:
            messages.success(
                request, f"{pagebreaks_removed} page breaks have been removed."
            )
        return redirect("nofos:nofo_edit", pk=nofo.id)


class NofoSearchView(ListView):
    model = Nofo
    template_name = "nofos/nofo_search.html"
    context_object_name = "nofo_list"

    def get_queryset(self):
        # Start with non-archived NOFOs
        queryset = Nofo.objects.filter(archived__isnull=True)

        # Non-bloom users can only search within their own group. Bloom users
        # retain their existing cross-group search visibility.
        if self.request.user.group != "bloom":
            queryset = queryset.filter(group=self.request.user.group)

        # Search query
        query = self.request.GET.get("query", "").strip()
        self.search_query = query

        if not query:
            # No query → show nothing
            return Nofo.objects.none()

        # Case-insensitive partial matches on these four fields
        queryset = queryset.filter(
            Q(short_name__icontains=query)
            | Q(title__icontains=query)
            | Q(opdiv__icontains=query)
            | Q(number__icontains=query)
        )

        return queryset.order_by("-updated")

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["form"] = NofoSearchForm(
            initial={"query": getattr(self, "search_query", "")}
        )
        context["query"] = getattr(self, "search_query", "")
        return context


class CheckNOFOLinkSingleView(SuperuserRequiredMixin, FormView):
    template_name = "nofos/nofo_check_link_single.html"
    form_class = CheckNOFOLinkSingleForm

    def form_valid(self, form):
        url = form.cleaned_data["url"]
        response_data = find_external_link(url)

        # Add information to the context
        context = self.get_context_data(form=form)
        context.update(response_data)

        return self.render_to_response(context)


class CheckNOFOLinksDetailView(GroupAccessObjectMixin, DetailView):
    model = Nofo
    template_name = "nofos/nofo_check_links.html"

    edit_token_salt = "nofo-link-destination"
    check_token_salt = "nofo-link-status"
    stale_link_message = "This subsection changed while you were editing. Review the current link before trying again."

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        with_status = cast_to_boolean(self.request.GET.get("with_status", ""))
        availability = get_subsection_action_availability(self.object)
        can_edit = availability["can_edit_subsections"]
        links = find_external_links(
            self.object, with_status, include_anchor_index=can_edit
        )
        if can_edit:
            revisions = {}
            for link in links:
                if link["invalid_destination"]:
                    continue
                subsection = link["subsection"]
                if subsection.pk not in revisions:
                    revisions[subsection.pk] = body_revision(subsection.body)
                index = link["anchor_index"]
                link["row_id"] = f"link-{subsection.pk}-{index}"
                link["revision"] = revisions[subsection.pk]
                link["edit_token"] = self.edit_token(
                    subsection.pk, index, link["revision"]
                )

        if failed_row := context.get("failed_link_row"):
            failed_link = next(
                (link for link in links if link.get("row_id") == failed_row), None
            )
            if (
                failed_link is not None
                and revisions[failed_link["subsection"].pk]
                == context["failed_revision"]
            ):
                failed_link["edit_token"] = context["failed_token"]
            else:
                context["failed_link_row"] = None
                context["link_edit_error"] = self.stale_link_message

        context.update(availability)
        context["links"] = links
        context["invalid_destination_links"] = [
            link for link in links if link["invalid_destination"]
        ]
        context["with_status"] = with_status
        return context

    def edit_token(self, subsection_id, index, revision):
        return signing.dumps(
            [str(subsection_id), index, revision], salt=self.edit_token_salt
        )

    def post(self, request, *args, **kwargs):
        self.object = self.get_object()
        if request.POST.get("action") == "check":
            return self.check_saved_destination(request.POST.get("check_token", ""))
        occurrence = request.POST.get("occurrence", "")
        try:
            subsection_id, index, revision = signing.loads(
                occurrence, salt=self.edit_token_salt
            )
        except signing.BadSignature:
            return self.link_edit_error("Choose a link from the external links table.")

        row_id = f"link-{subsection_id}-{index}"
        url = request.POST.get("destination", "").strip()
        try:
            URLValidator(schemes=["http", "https"])(url)
            if not has_external_destination(url):
                raise ValidationError("Enter an external URL.")
        except ValidationError:
            return self.link_edit_error(
                "Enter a full external URL starting with https:// or http://.",
                failed_link_row=row_id,
                attempted_destination=url,
                failed_revision=revision,
                failed_token=occurrence,
            )

        try:
            updated_body = self.save_destination(subsection_id, index, revision, url)
        except ValidationError as error:
            return self.link_edit_error(error.messages[0])

        with_status = cast_to_boolean(request.GET.get("with_status", ""))
        if request.headers.get("Accept") == "application/json":
            new_revision = body_revision(updated_body)
            tokens = {
                f"link-{subsection_id}-{anchor_index}": self.edit_token(
                    subsection_id, anchor_index, new_revision
                )
                for anchor_index, anchor in enumerate(
                    render_link_body(updated_body).find_all("a")
                )
                if is_external_link(anchor)
            }
            check_token = None
            if with_status:
                check_token = signing.dumps(
                    [str(self.object.pk), url], salt=self.check_token_salt
                )
            return JsonResponse(
                {
                    "url": url,
                    "domain": urlparse(url).hostname,
                    "revision": new_revision,
                    "tokens": tokens,
                    "check_token": check_token,
                }
            )

        messages.success(request, "The destination URL was saved.")
        status_query = "?with_status=True" if with_status else ""
        return redirect(f"{request.path}{status_query}#{row_id}")

    def link_edit_error(self, error, **context):
        if self.request.headers.get("Accept") == "application/json":
            return JsonResponse({"error": error}, status=400)
        return self.render_to_response(
            self.get_context_data(link_edit_error=error, **context), status=400
        )

    def check_saved_destination(self, token):
        if not get_subsection_action_availability(self.object)["can_edit_subsections"]:
            raise PermissionDenied
        try:
            nofo_id, url = signing.loads(token, salt=self.check_token_salt, max_age=300)
        except signing.BadSignature:
            return JsonResponse({"error": "This link check has expired."}, status=400)
        if nofo_id != str(self.object.pk):
            raise PermissionDenied

        link = check_external_link_status(
            {"url": url, "status": None, "redirect_url": ""}
        )
        return JsonResponse(
            {"status": link["status"], "redirected": bool(link["redirect_url"])}
        )

    @transaction.atomic
    def save_destination(self, subsection_id, index, revision, url):
        subsection = get_object_or_404(
            Subsection.objects.select_for_update(of=("self",)),
            pk=subsection_id,
            section__nofo=self.object,
        )
        nofo = Nofo.objects.select_for_update().get(pk=self.object.pk)
        if not has_group_permission_func(self.request.user, nofo):
            raise PermissionDenied
        if not get_subsection_action_availability(nofo)["can_edit_subsections"]:
            raise PermissionDenied
        if body_revision(subsection.body) != revision:
            raise ValidationError(self.stale_link_message)

        updated = replace_link_destination(
            subsection.body, index, url, is_external_link
        )
        if updated is None:
            raise ValidationError(
                "This link can’t be edited on its own here. Open the subsection to change it."
            )
        if updated != subsection.body:
            subsection.body = updated
            subsection.save(update_fields=["body"])
        return updated


class PrintNofoAsPDFView(GroupAccessObjectMixin, DetailView):
    model = Nofo

    # Printing is POST-only. Without this, a GET (eg. a browser extension or PDF
    # viewer re-requesting the print URL after the initial POST) falls through to
    # DetailView.get(), which tries to render a "nofos/nofo_detail.html" template
    # that doesn't exist, and 500s. Unsupported methods now get a 405 instead.
    http_method_names = ["post"]

    # NOTE: Uncomment to test the "print" audit event locally
    # def get(self, request, pk):
    #     nofo = self.get_object()
    #     create_nofo_audit_event(event_type="nofo_print", nofo=nofo, user=request.user)
    #     return HttpResponse("hello, {}".format(nofo.id))

    def post(self, request, pk):
        nofo = self.get_object()

        # the absolute uri points to the /edit page, so remove that from the path
        nofo_url = request.build_absolute_uri(nofo.get_absolute_url()).replace(
            "/edit", ""
        )

        nofo_filename = "{}.pdf".format(
            nofo.number or nofo.short_name or nofo.title
        ).lower()

        mode = request.GET.get(
            "mode", "attachment"
        )  # Default to inline if not specified
        if mode not in ["attachment", "inline"]:
            mode = "attachment"

        # DOCRAPTOR_LIVE_MODE config var can be set by superadmins, but is_test_pdf query param gets the last word
        is_test_pdf = not config.DOCRAPTOR_LIVE_MODE
        is_test_pdf = cast_to_boolean(request.GET.get("is_test_pdf", is_test_pdf))

        # NOTE: uncomment this to see current values in local development
        # return HttpResponse(
        #     f"mode={mode}, is_test_pdf={is_test_pdf}, url={nofo_url}, filename={nofo_filename}"
        # )

        if "localhost" in nofo_url:
            return HttpResponseBadRequest(
                "Server error printing NOFO. Can't print a NOFO on localhost."
            )

        try:
            generated = generate_nofo_pdf(
                nofo, base_url=nofo_url, is_test_pdf=is_test_pdf
            )
            pdf_file = io.BytesIO(generated.content)

            # Build response
            response = HttpResponse(pdf_file, content_type="application/pdf")
            response["Content-Disposition"] = '{}; filename="{}"'.format(
                mode, nofo_filename
            )

            # Create audit event for printing a nofo
            create_nofo_audit_event(
                event_type="nofo_print",
                document=nofo,
                user=request.user,
                is_test_pdf=is_test_pdf,
                mode=mode,
            )

            # Download PDF (a finished, non-watermarked attachment) also keeps a
            # readability snapshot. Preview PDF does not. Only a successful
            # download saves. An unchanged NOFO reuses its calculation, while
            # retaining separate import, manual and PDF-download checkpoints.
            if mode == "attachment" and not is_test_pdf:
                checkpoint = save_automatic_checkpoint(
                    request, nofo, NofoReadabilityCheckpoint.TRIGGER_DOWNLOAD
                )
                if config.HHS_NOFO_METRICS_ENABLED and request.user.is_authenticated:
                    response["X-Readability-Checkpoint"] = (
                        "saved" if checkpoint else "unavailable"
                    )

            return response
        except PDFGenerationError as error:
            # Vendor errors may echo submitted HTML or credentials. Record only
            # safe diagnostics, not the exception message or traceback.
            logging.getLogger("django.request").error(
                "DocRaptor PDF generation failed",
                extra={
                    "context": "PrintNofoAsPDFView:docraptor.rest.ApiException",
                    "exception_type": "PDFGenerationError",
                    "method": request.method,
                    "path": request.path,
                    "retryable": error.is_retryable,
                    "status": 400,
                    "user_id": str(request.user.pk),
                    "vendor_status": error.status_code,
                },
            )
            return HttpResponseBadRequest(
                "Server error printing NOFO. Check logs for error messages."
            )


###########################################################
##################### SECTION VIEWS #######################
###########################################################


def _order_trailing_sections(nofo):
    """Keep Endnotes, Appendix, then Modifications at the document's end.

    Called while the parent NOFO row is locked. Temporary, unused order values
    avoid colliding with the unique (nofo, order) constraint during reordering.
    """
    sections = list(
        nofo.sections.exclude(role="introduction")
        .select_for_update()
        .order_by("order", "pk")
    )
    tail_ids = ("endnotes", "appendix", "modifications")

    def tail_id(section):
        if section.html_id in tail_ids:
            return section.html_id
        # Imported sections can have generated IDs like "7--modifications".
        # The modifications action itself recognizes the section by name.
        if section.name.strip().casefold() in ("endnotes", "modifications"):
            return section.name.strip().casefold()
        return None

    ordered = [section for section in sections if tail_id(section) is None]
    ordered.extend(
        section
        for html_id in tail_ids
        for section in sections
        if tail_id(section) == html_id
    )
    if [section.pk for section in sections] == [section.pk for section in ordered]:
        return

    unused_order = max(section.order or 0 for section in sections) + 1
    for offset, section in enumerate(ordered):
        Section.objects.filter(pk=section.pk).update(order=unused_order + offset)
    for order, section in enumerate(ordered, start=1):
        Section.objects.filter(pk=section.pk).update(order=order)


class NofoAddEndNotesSectionView(
    GroupAccessObjectMixin,
    PreventIfArchivedOrCancelledMixin,
    PreventIfPublishedMixin,
    CreateView,
):
    """
    Creates a NOFO's "Endnotes" section along with its one initial
    Subsection, whose body is prepopulated with placeholder endnote content
    the user can edit before saving.

    The section's name/html_id are fixed here, not accepted from the
    request - this is intentionally the only way to create a Section from
    the UI, and it can only ever create this one specific section.
    """

    model = Subsection
    form_class = EndNotesSectionCreateForm
    template_name = "nofos/section_add_end_notes.html"

    published_error_message = "Endnotes can’t be added to published NOFOs."
    archived_error_message = "Endnotes can’t be added to archived NOFOs."

    def setup(self, request, *args, **kwargs):
        super().setup(request, *args, **kwargs)
        self.nofo = get_object_or_404(Nofo, pk=kwargs.get("pk"))

    def _guard_add_end_notes(self, request):
        # Unlike normal subsection editing after a modifications date is set,
        # this action is never available once the NOFO has been published.
        if self.nofo.status == "published":
            return self.render_response(self.published_error_message)

        if nofo_has_end_notes_section(self.nofo):
            messages.warning(request, "This NOFO already has an Endnotes section.")
            return redirect("nofos:nofo_edit", pk=self.nofo.pk)

        return None

    def get(self, request, *args, **kwargs):
        response = self._guard_add_end_notes(request)
        if response:
            return response
        return super().get(request, *args, **kwargs)

    def post(self, request, *args, **kwargs):
        response = self._guard_add_end_notes(request)
        if response:
            return response
        return super().post(request, *args, **kwargs)

    def get_initial(self):
        initial = super().get_initial()
        initial["body"] = END_NOTES_PLACEHOLDER_BODY
        return initial

    def form_valid(self, form):
        with transaction.atomic():
            # Serialize this single-purpose section creation and re-check after
            # acquiring the lock so concurrent submissions cannot create two
            # Endnotes sections.
            self.nofo = Nofo.objects.select_for_update().get(pk=self.nofo.pk)
            response = self._guard_add_end_notes(self.request)
            if response:
                return response

            self.section = Section.objects.create(
                nofo=self.nofo,
                name=END_NOTES_SECTION_NAME,
                html_id=END_NOTES_SECTION_HTML_ID,
                has_section_page=False,
                order=Section.get_next_order(self.nofo),
            )

            _order_trailing_sections(self.nofo)

            form.instance.section = self.section
            form.instance.name = ""
            form.instance.tag = ""
            form.instance.order = 1

            response = super().form_valid(form)

        messages.success(
            self.request,
            "Added new section: “<a href='#{}'>{}</a>”".format(
                self.section.html_id, self.section.name
            ),
        )

        return response

    def get_success_url(self):
        return "{}#{}".format(
            reverse_lazy("nofos:nofo_edit", kwargs={"pk": self.nofo.id}),
            self.section.html_id,
        )

    def get_cancel_url(self):
        return reverse_lazy("nofos:nofo_edit", kwargs={"pk": self.nofo.id})

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["nofo"] = self.nofo
        context["cancel_url"] = self.get_cancel_url()
        return context


class NofoAddAppendixSectionView(
    GroupAccessObjectMixin,
    PreventIfArchivedOrCancelledMixin,
    PreventIfPublishedMixin,
    View,
):
    """Create the fixed Appendix section directly from the NOFO actions menu."""

    http_method_names = ["post"]
    published_error_message = "Appendix can’t be added to published NOFOs."
    archived_error_message = "Appendix can’t be added to archived NOFOs."

    def setup(self, request, *args, **kwargs):
        super().setup(request, *args, **kwargs)
        self.nofo = get_object_or_404(Nofo, pk=kwargs.get("pk"))

    def post(self, request, *args, **kwargs):
        with transaction.atomic():
            # Lock the parent row, then repeat guards inside the transaction.
            # This serializes simultaneous requests for the same NOFO.
            nofo = Nofo.objects.select_for_update().get(pk=self.nofo.pk)
            if nofo.archived:
                return self.render_response(self.archived_error_message)
            if nofo.status == "cancelled":
                return self.render_response(self.cancelled_error_message)
            if nofo.status == "published":
                return self.render_response(self.published_error_message)
            if nofo_has_appendix_section(nofo):
                messages.warning(request, "This NOFO already has an Appendix section.")
                return redirect("nofos:nofo_edit", pk=nofo.pk)

            section = Section.objects.create(
                nofo=nofo,
                name="Appendix",
                html_id="appendix",
                has_section_page=False,
                order=Section.get_next_order(nofo),
            )
            _order_trailing_sections(nofo)

        messages.success(
            request,
            "Added new section: “<a href='#{}'>{}</a>”".format(
                section.html_id, section.name
            ),
        )
        return redirect(
            "{}#{}".format(reverse("nofos:nofo_edit", args=[nofo.pk]), section.html_id)
        )


class NofoDeleteEndNotesSectionView(GroupAccessObjectMixin, View):
    def get_section(self, lock=False):
        nofos = Nofo.objects.select_for_update() if lock else Nofo.objects.all()
        nofo = get_object_or_404(nofos, pk=self.kwargs["pk"])
        sections = nofo.sections.select_for_update() if lock else nofo.sections.all()
        section = get_object_or_404(sections, pk=self.kwargs["section_pk"])
        if not can_delete_end_notes(section):
            raise Http404
        return section

    def get(self, request, **kwargs):
        section = self.get_section()
        return render(
            request,
            "nofos/section_confirm_delete_end_notes.html",
            {
                "section": section,
                "nofo": section.nofo,
                "cancel_url": section.get_absolute_url(),
                "possible_references": has_saved_note_references(section.nofo),
            },
        )

    @transaction.atomic
    def post(self, request, **kwargs):
        # Recheck after locking in case another editor added content or changed status.
        section = self.get_section(lock=True)
        nofo = section.nofo
        order = section.order
        section.delete()
        # Close the gap in ascending order to preserve unique (nofo, order).
        for following in nofo.sections.filter(order__gt=order).order_by("order"):
            Section.objects.filter(pk=following.pk).update(order=following.order - 1)
        nofo.touch_updated()
        request.session["success_heading"] = "Endnotes section deleted"
        messages.success(request, "You can add it again from NOFO actions.")
        return redirect("nofos:nofo_edit", pk=nofo.pk)


class NofoSectionDetailView(GroupAccessObjectMixin, DetailView):
    model = Section
    template_name = "nofos/section_detail.html"

    def dispatch(self, request, *args, **kwargs):
        self.nofo_id = kwargs.get("pk")
        self.section = self.get_object()
        self.nofo = self.section.nofo

        if str(self.nofo.id) != str(self.nofo_id):
            return HttpResponseBadRequest("Oops, bad NOFO id")

        return super().dispatch(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["section"] = self.object
        context["nofo"] = self.nofo
        context["can_delete_end_notes"] = can_delete_end_notes(self.object)
        context.update(get_subsection_action_availability(self.nofo))
        context["error_heading"] = self.request.session.pop("error_heading", "Error")
        context["success_heading"] = self.request.session.pop("success_heading", "")
        return context

    def get_object(self):
        # Use section_pk to fetch the section
        section_pk = self.kwargs.get("section_pk")
        return get_object_or_404(Section, pk=section_pk)


class SectionToggleTablesView(
    JsonResponseBadRequestMixin,
    PreventIfPublishedMixin,
    PreventIfArchivedOrCancelledMixin,
    GroupAccessObjectMixin,
    View,
):
    """View to handle toggling table width for all tables in a section."""

    published_error_message = "Published NOFOs can't be edited. Change the status of this NOFO or add modifications to it."
    archived_error_message = "Archived NOFOs can't be edited."

    def dispatch(self, request, *args, **kwargs):
        self.nofo_id = kwargs.get("pk")
        section_pk = kwargs.get("section_pk")

        try:
            self.section = Section.objects.get(pk=section_pk, nofo_id=self.nofo_id)
        except Section.DoesNotExist:
            response = JsonResponse(
                {
                    "success": False,
                    "message": "Section with id {} not found".format(section_pk),
                },
                status=404,
            )
            return response

        self.nofo = self.section.nofo
        return super().dispatch(request, *args, **kwargs)

    def post(self, request, pk, section_pk):
        full_width_class = "section--tables-full-width"
        classes = (self.section.html_class or "").split()

        if full_width_class in classes:
            classes = [style for style in classes if style != full_width_class]
            message = f"Tables in '{self.section.name}' are now using default widths"
            new_state = "default"
        else:
            classes.append(full_width_class)
            message = f"Tables in '{self.section.name}' are now expanded to full width"
            new_state = "full-width"

        self.section.html_class = " ".join(classes)
        self.section.save()

        return JsonResponse({"success": True, "message": message, "state": new_state})


class SectionToggleCompactCalloutsView(SectionToggleTablesView):
    """Toggle compact text for the Step 1 portrait callout group."""

    compact_callouts_class = "section--callouts-compact"

    def post(self, request, pk, section_pk):
        if self.section.order != 1:
            return JsonResponse(
                {
                    "success": False,
                    "message": "Compact callout text is available only for Step 1.",
                },
                status=400,
            )

        classes = (self.section.html_class or "").split()

        if self.compact_callouts_class in classes:
            classes = [
                style for style in classes if style != self.compact_callouts_class
            ]
            message = "Step 1 callout boxes are now using the default text size"
            new_state = "default"
        else:
            classes.append(self.compact_callouts_class)
            message = "Step 1 callout boxes are now using compact text"
            new_state = "compact"

        self.section.html_class = " ".join(classes)
        self.section.save()

        return JsonResponse({"success": True, "message": message, "state": new_state})


###########################################################
################### SUBSECTION VIEWS ######################
###########################################################


class NofoSubsectionCreateView(
    PreventIfArchivedOrCancelledMixin,
    PreventIfPublishedMixin,
    GroupAccessObjectMixin,
    CreateView,
):
    model = Subsection
    form_class = SubsectionCreateForm
    template_name = "nofos/subsection_create.html"

    published_error_message = "Subsections can’t be added to published NOFOs."
    archived_error_message = "Subsections can’t be added to archived NOFOs."

    ALLOWED_RETURN_TO = ["subsection_edit", "section_detail"]

    def get_return_to(self):
        value = self.request.POST.get("return_to") or self.request.GET.get("return_to")
        if value in self.ALLOWED_RETURN_TO:
            return value
        return "subsection_edit"

    def dispatch(self, request, *args, **kwargs):
        self.nofo_id = kwargs.get("pk")
        self.section_pk = kwargs.get("section_pk")
        self.nofo = get_object_or_404(Nofo, pk=self.nofo_id)
        self.return_to = self.get_return_to()

        self.section = get_object_or_404(
            Section,
            pk=self.section_pk,
            nofo=self.nofo,
        )

        self.insert_order = request.POST.get("insert_order") or request.GET.get(
            "insert_order"
        )

        if self.insert_order is None:
            return HttpResponseBadRequest("No insert order provided.")

        try:
            self.insert_order = int(self.insert_order)
        except (TypeError, ValueError):
            return HttpResponseBadRequest("Invalid insert order.")

        if self.insert_order < 1:
            return HttpResponseBadRequest("Insert order must be 1 or greater.")

        # Optional: only for UI context / copy
        self.prev_subsection_id = request.POST.get(
            "prev_subsection_id"
        ) or request.GET.get("prev_subsection_id")
        self.prev_subsection = None
        self.prev_subsection_with_tag = None

        if self.prev_subsection_id:
            self.prev_subsection = get_object_or_404(
                Subsection,
                pk=self.prev_subsection_id,
                section=self.section,
            )

            self.prev_subsection_with_tag = self.prev_subsection
            while (
                self.prev_subsection_with_tag is not None
                and not self.prev_subsection_with_tag.tag
            ):
                self.prev_subsection_with_tag = (
                    self.prev_subsection_with_tag.get_previous_subsection()
                )

        return super().dispatch(request, *args, **kwargs)

    def form_valid(self, form):
        section = self.section
        order = self.insert_order

        # create a gap in the "order" count to insert this new subsection
        section.insert_order_space(order)

        form.instance.section = section
        form.instance.order = order
        # TODO: this could be duplicated if people keep creating + deleting subsections
        form.instance.html_id = create_subsection_html_id(
            section.subsections.count(), form.instance
        )

        response = super().form_valid(form)

        self.request.session["success_heading"] = "New subsection created"

        messages.success(
            self.request,
            "Created new subsection: “{}” in ‘{}’".format(
                form.instance.name or "(#{})".format(form.instance.order),
                section.name,
            ),
        )

        return response

    def get_success_url(self):
        if self.return_to == "section_detail":
            url = reverse_lazy(
                "nofos:section_detail",
                kwargs={
                    "pk": self.nofo.id,
                    "section_pk": self.section.id,
                },
            )
        else:
            url = reverse_lazy("nofos:nofo_edit", kwargs={"pk": self.nofo.id})

        return "{}#{}".format(url, self.object.html_id)

    def get_cancel_url(self):
        if self.return_to == "section_detail":
            url = reverse_lazy(
                "nofos:section_detail",
                kwargs={
                    "pk": self.nofo.id,
                    "section_pk": self.section.id,
                },
            )
            if self.prev_subsection and self.prev_subsection.html_id:
                return "{}#{}".format(url, self.prev_subsection.html_id)
            return url

        if self.prev_subsection:
            return reverse_lazy(
                "nofos:subsection_edit",
                kwargs={
                    "pk": self.nofo.id,
                    "section_pk": self.section.id,
                    "subsection_pk": self.prev_subsection.id,
                },
            )

        return reverse_lazy("nofos:nofo_edit", kwargs={"pk": self.nofo.id})

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["subsection"] = self.object
        context["nofo"] = self.nofo
        context["section"] = self.section
        context["insert_order"] = self.insert_order
        context["prev_subsection"] = self.prev_subsection
        context["prev_subsection_with_tag"] = self.prev_subsection_with_tag
        context["cancel_url"] = self.get_cancel_url()
        context["return_to"] = self.return_to
        return context


# Key facts/dates callouts are structured fact lists, not narrative content,
# and routinely exceed the word-count guidance by design.
CALLOUT_WORD_WARNING_EXEMPT_NAMES = ("Key facts", "Key Facts", "Key dates", "Key Dates")


class NofoSubsectionEditView(
    PreventIfArchivedOrCancelledMixin,
    PreventIfPublishedMixin,
    GroupAccessObjectMixin,
    UpdateView,
):
    model = Subsection
    form_class = SubsectionEditForm
    template_name = "nofos/subsection_edit.html"
    context_object_name = "subsection"
    pk_url_kwarg = "subsection_pk"

    published_error_message = "Published NOFOs can’t be edited. Change the status of this NOFO or add modifications to it."
    archived_error_message = "Archived NOFOs can’t be edited."

    def dispatch(self, request, *args, **kwargs):
        self.nofo_id = kwargs.get("pk")
        self.subsection = self.get_object()
        self.nofo = self.subsection.section.nofo

        if str(self.nofo.id) != str(self.nofo_id):
            return HttpResponseBadRequest("Oops, bad NOFO id")

        return super().dispatch(request, *args, **kwargs)

    def post(self, request, *args, **kwargs):
        if request.POST.get("action") == "review":
            self.object = self.get_object()
            preserved = recovery_values(request.POST.get("recovery"), self.object)
            if preserved is None:
                return HttpResponseBadRequest(
                    "Invalid recovery data. Return to the edit page."
                )
            # Start with the latest saved fields, never silently rebase stale text.
            form = self.get_form_class()(
                instance=self.object,
                initial={"recovery": request.POST["recovery"]},
            )
            return self.render_to_response(self.get_context_data(form=form))
        return super().post(request, *args, **kwargs)

    def form_valid(self, form):
        with transaction.atomic():
            current = get_object_or_404(
                Subsection.objects.select_for_update(), pk=self.object.pk
            )
            submitted = {field: form.cleaned_data[field] for field in EDIT_FIELDS}
            token = form.cleaned_data.get("edit_version")
            if read_version(token, current) and submitted == saved_values(current):
                # Retrying an already-saved form cannot discard any saved changes.
                return redirect(self.get_return_url(current))
            if not matches_version(token, current):
                context = self.get_context_data(form=form)
                context.update(
                    conflict=True,
                    missing_version=not token,
                    unsaved=submitted,
                    latest=saved_values(current),
                    recovery=recovery_token(current, submitted),
                    return_url=self.get_return_url(current),
                )
                return self.render_to_response(context, status=409)

            # Use the freshly locked instance, preserving non-form fields.
            for field, value in submitted.items():
                setattr(current, field, value)
            current.save(update_fields=[*EDIT_FIELDS, "html_id"])
            self.object = current

        messages.add_message(
            self.request,
            messages.SUCCESS,
            "Updated subsection: “<strong>{}</strong>” in ‘<strong>{}</strong>’".format(
                self.object.name or "(#{})".format(self.object.order),
                self.object.section.name,
            ),
        )
        url = reverse_lazy("nofos:nofo_edit", kwargs={"pk": self.nofo.id})
        return redirect("{}#{}".format(url, self.object.html_id))

    def get_return_url(self, subsection):
        url = reverse("nofos:nofo_edit", kwargs={"pk": self.nofo.pk})
        return "{}#{}".format(url, subsection.html_id)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["nofo"] = self.nofo
        context.update(get_subsection_action_availability(self.nofo))
        form = context["form"]
        context["preserved_unsaved"] = recovery_values(
            form["recovery"].value(), self.object
        )
        context["return_url"] = self.get_return_url(self.object)
        threshold = settings.CALLOUT_WORD_WARNING_THRESHOLD
        context["callout_word_warning_threshold"] = threshold
        name = (form["name"].value() or "").strip()
        # Use bound form values so a validation error preserves the guidance for
        # the submitted text and checkbox, rather than the previous saved state.
        context["show_callout_word_warning"] = (
            bool(form["callout_box"].value())
            and name not in CALLOUT_WORD_WARNING_EXEMPT_NAMES
            and len((form["body"].value() or "").split()) > threshold
        )
        return context


class NofoSubsectionDeleteView(
    PreventIfArchivedOrCancelledMixin, GroupAccessObjectMixin, DeleteView
):
    model = Subsection
    pk_url_kwarg = "subsection_pk"
    template_name = "nofos/subsection_confirm_delete.html"

    archived_error_message = "Subsections can’t be deleted from archived NOFOs."

    ALLOWED_RETURN_TO = ["subsection_edit", "section_detail"]

    def get_return_to(self):
        """
        Read the return target from POST first, then GET.
        Default to subsection_edit to preserve existing behaviour.
        """
        value = self.request.POST.get("return_to") or self.request.GET.get("return_to")
        if value in self.ALLOWED_RETURN_TO:
            return value
        return "subsection_edit"

    def get_return_anchor(self):
        previous_subsection = self.subsection.get_previous_subsection()
        if previous_subsection and previous_subsection.html_id:
            return previous_subsection.html_id
        return self.subsection.section.html_id

    def dispatch(self, request, *args, **kwargs):
        self.nofo_id = kwargs.get("pk")
        self.subsection = self.get_object()
        self.nofo = self.subsection.section.nofo

        if str(self.nofo.id) != str(self.nofo_id):
            return HttpResponseBadRequest("Oops, bad NOFO id")
        if self.nofo.status != "draft":
            return HttpResponseBadRequest(
                "Only subsections of draft NOFOs can be deleted."
            )

        self.return_to = self.get_return_to()
        self.return_anchor = self.get_return_anchor()

        return super().dispatch(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["nofo"] = self.nofo
        context["return_to"] = self.return_to
        context["cancel_url"] = self.get_cancel_url()
        context["back_text"] = (
            f"Back to section: {self.object.section.name}"
            if self.return_to == "section_detail"
            else f"Back to subsection: {self.object.name}"
        )
        return context

    def get_cancel_url(self):
        if self.return_to == "section_detail":
            url = reverse_lazy(
                "nofos:section_detail",
                kwargs={
                    "pk": self.nofo.id,
                    "section_pk": self.object.section.id,
                },
            )
        else:
            url = reverse_lazy(
                "nofos:subsection_edit",
                kwargs={
                    "pk": self.nofo.id,
                    "section_pk": self.object.section.id,
                    "subsection_pk": self.object.id,
                },
            )

        return f"{url}#{self.return_anchor}" if self.return_anchor else url

    def get_success_url(self):
        if self.return_to == "section_detail":
            url = reverse_lazy(
                "nofos:section_detail",
                kwargs={
                    "pk": self.nofo.id,
                    "section_pk": self.object.section.id,
                },
            )
        else:
            url = reverse_lazy("nofos:nofo_edit", kwargs={"pk": self.nofo.id})

        return f"{url}#{self.return_anchor}" if self.return_anchor else url

    def form_valid(self, form):
        self.request.session["error_heading"] = "Subsection deleted"

        messages.error(
            self.request,
            "You deleted subsection: “{}” from “{}”".format(
                self.object.name or self.object.id,
                self.object.section.name,
            ),
        )

        return super().form_valid(form)


class BuilderMetricsView(MetricsViewerRequiredMixin, TemplateView):
    """
    Usage & import-quality metrics for the NOFO Builder team. Gated by the
    "nofos.view_builder_metrics" permission (granted via the "Metrics viewers"
    group, or automatically to superusers).
    """

    template_name = "nofos/builder_metrics.html"

    # Shared with the import-errors drill-down so the two can't report over
    # different windows. See metrics.METRICS_SINCE.
    metrics_since = METRICS_SINCE

    def get(self, request, *args, **kwargs):
        self.selected_group = self.metrics_group_for_request(request)
        if self.selected_group not in {"all", *dict(opdiv_choices())}:
            return HttpResponseBadRequest("Choose a valid OpDiv group.")
        context = self.get_context_data(**kwargs)
        if request.headers.get("Accept") == "application/json":
            response = JsonResponse(context["metrics_data"])
        else:
            response = self.render_to_response(context)
        response["Cache-Control"] = "private, no-store"
        response["Vary"] = "Accept, Cookie"
        return response

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["readability_metrics_enabled"] = config.HHS_NOFO_METRICS_ENABLED

        start = timezone.make_aware(self.metrics_since)
        months = months_from(start)

        group = self.selected_group
        context["opdiv_choices"] = opdiv_choices()
        context["selected_group"] = group
        context["metrics_scope_locked"] = self.metrics_scope_is_locked(self.request)
        context["selected_group_label"] = (
            "All OpDivs" if group == "all" else group.upper()
        )
        context["central_metrics_available"] = not self.metrics_scope_is_locked(
            self.request
        )
        label = "All OpDivs" if group == "all" else group.upper()
        context["metrics_data"] = {
            "group": group,
            "groupLabel": label,
            "months": [month_start.strftime("%b '%y") for month_start, _ in months],
            "totalUsers": total_users_by_month(months, group),
            "activeUsers": active_users_by_month(months, group),
            "nofosCreated": nofos_created_by_month(months, group),
            "timeToPdfHours": time_to_first_download_by_month(months, group),
            "errorRatePct": import_error_rate_by_month(months, group),
            "avgWarnings": avg_warnings_by_month(months, group),
            # Carried in the payload, not hardcoded in the template's JS, so the
            # link keeps pointing at the OpDiv the reader is actually looking at
            # after the filter re-renders the cards.
            "importErrorsUrl": "{}?group={}".format(
                reverse("nofos:builder_metrics_import_errors"), group
            ),
            # Recorded editing time (#1448): computed only when its card is on.
            "activeTimeEnabled": config.BUILDER_METRICS_ACTIVE_TIME_ENABLED,
            "activeTime": (
                recorded_editing_time_by_month(months, group)
                if config.BUILDER_METRICS_ACTIVE_TIME_ENABLED
                else None
            ),
        }
        if context["central_metrics_available"]:
            context["metrics_data"].update(
                {
                    "wordDownloads": word_downloads_by_month(months, group),
                    "wordDownloadsUrl": "{}?group={}".format(
                        reverse("nofos:builder_metrics_word_downloads"), group
                    ),
                }
            )
        return context


class BuilderMetricsImportErrorsView(MetricsViewerRequiredMixin, TemplateView):
    """
    Which errors are behind the "Blocking import errors" rate (see #912).

    The chart says how often imports fail; this says why, so one recurring
    fixable problem can be told apart from a scatter of unrelated ones. Reads
    the same attempts, window and OpDiv filter as the chart, so the numbers
    reconcile.
    """

    template_name = "nofos/builder_metrics_import_errors.html"
    # What the OpDiv filter swaps in without a reload, so it re-renders the
    # tables through the same template as a full page load (#993).
    results_template_name = "nofos/includes/builder_metrics_import_errors_results.html"
    metrics_since = METRICS_SINCE

    # Enough to see a pattern without an unbounded table. The summary above it
    # counts every failure in the window regardless of this.
    attempts_per_page = 50

    def get(self, request, *args, **kwargs):
        self.selected_group = self.metrics_group_for_request(request)
        if self.selected_group not in {"all", *dict(opdiv_choices())}:
            return HttpResponseBadRequest("Choose a valid OpDiv group.")

        response = super().get(request, *args, **kwargs)
        response["Cache-Control"] = "private, no-store"
        response["Vary"] = "X-Requested-With, Cookie"
        return response

    def get_template_names(self):
        if self.request.headers.get("X-Requested-With") == "fetch":
            return [self.results_template_name]
        return super().get_template_names()

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)

        months = months_from(timezone.make_aware(self.metrics_since))
        group = self.selected_group

        summary = import_errors_by_code(months, group)
        for row in summary:
            entry = IMPORT_ERROR_CATALOG.get(row["code"])
            # A code with no catalog entry is either retired or never got one.
            # Say so rather than leaving the cell blank, so the gap is visible.
            row["meaning"] = entry["title"] if entry else "Not in the error catalog"

        page = Paginator(
            recent_import_errors(months, group), self.attempts_per_page
        ).get_page(self.request.GET.get("page"))
        for attempt in page:
            # The row remains in the historical OpDiv totals, but a scoped
            # viewer must not learn a reassigned NOFO's current metadata.
            if (
                self.metrics_scope_is_locked(self.request)
                and attempt.nofo
                and attempt.nofo.group != group
            ):
                attempt.nofo = None
            # Opening a NOFO still goes through the normal group check, so only
            # link where the viewer can open that document.
            attempt.viewer_can_open_nofo = bool(
                attempt.nofo
                and has_group_permission_func(self.request.user, attempt.nofo)
            )

        context.update(
            {
                "opdiv_choices": opdiv_choices(),
                "selected_group": group,
                "metrics_scope_locked": self.metrics_scope_is_locked(self.request),
                "selected_group_label": (
                    "All OpDivs" if group == "all" else group.upper()
                ),
                "group_label": "All OpDivs" if group == "all" else group.upper(),
                "since_month": months[0][0],
                "error_summary": summary,
                "total_failures": sum(row["attempts"] for row in summary),
                "attempts_page": page,
            }
        )
        return context

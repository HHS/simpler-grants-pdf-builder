"""Prepare a Builder upload without creating or changing a NOFO."""

from dataclasses import dataclass

from .content_processing import DEFAULT_NOFO_OPPORTUNITY_NUMBER
from .document_processing import ProcessedDocumentContent, process_document_content
from .introductory_page import introductory_family_from_soup
from .models import ImportAttempt
from .nofo import (
    add_final_subsection_to_step_3,
    add_headings_to_document,
    add_line_breaks_to_key_dates_values,
    add_page_breaks_to_headings,
    create_nofo,
    get_theme_warning_opdiv,
    is_hrsa_nofo_import,
    normalize_fy27_key_facts_spacing,
    parse_uploaded_file_as_html_string,
    suggest_all_nofo_fields,
    suggest_nofo_opdiv,
    suggest_nofo_title,
)
from .utils import create_nofo_audit_event


@dataclass
class PreparedUpload:
    content: ProcessedDocumentContent
    warning_count: int
    review_warnings: tuple[str, ...]
    list_review_warnings: tuple[str, ...]
    conversion_html: str


def prepare_upload(
    upload,
    *,
    omit_leading_title=False,
    remove_instruction_boxes=False,
    extract_scoped_tagline=False,
    builder_import=False,
    editable_intro="generated",
    section_parser=None,
    report_conversion_warnings=None,
    metadata_trace=None,
    mammoth_warnings=None,
):
    """Run the existing conversion and parser with the caller's import options.

    Report warnings immediately after conversion so a caller can retain them
    if section parsing subsequently fails. Results are in-memory parser data;
    this is not a saved-draft preview or a cross-request handoff format.
    """
    review_warnings = []
    list_review_warnings = []
    html, warning_count = parse_uploaded_file_as_html_string(
        upload,
        omit_leading_title=omit_leading_title,
        remove_instruction_boxes=remove_instruction_boxes,
        review_warnings=review_warnings,
        list_review_warnings=list_review_warnings,
        mammoth_warnings=mammoth_warnings,
        preserve_empty_paragraphs=extract_scoped_tagline,
    )
    review_warnings = tuple(review_warnings)
    list_review_warnings = tuple(list_review_warnings)
    if report_conversion_warnings is not None:
        report_conversion_warnings(review_warnings, list_review_warnings)

    content = process_document_content(
        html,
        section_parser=section_parser,
        builder_import=builder_import,
        extract_scoped_tagline=extract_scoped_tagline,
        editable_intro=editable_intro,
        metadata_trace=metadata_trace,
    )
    return PreparedUpload(
        content, warning_count, review_warnings, list_review_warnings, html
    )


def prepare_new_word_nofo(
    upload,
    *,
    section_parser=None,
    report_conversion_warnings=None,
    metadata_trace=None,
    mammoth_warnings=None,
):
    """Use ordinary new-Word-import rules in Builder and its design workspace."""
    return prepare_upload(
        upload,
        omit_leading_title=True,
        remove_instruction_boxes=True,
        extract_scoped_tagline=True,
        builder_import=True,
        editable_intro="detect",
        section_parser=section_parser,
        report_conversion_warnings=report_conversion_warnings,
        metadata_trace=metadata_trace,
        mammoth_warnings=mammoth_warnings,
    )


def apply_import_section_defaults(sections):
    """Apply the existing finishing rules after any caller-specific instructions."""
    add_final_subsection_to_step_3(sections)
    add_line_breaks_to_key_dates_values(sections)


def create_imported_nofo(
    *, soup, sections, group, imported_tagline, word_import, design_import=False
):
    """Create a new NOFO with common import defaults; the caller owns its save."""
    if word_import:
        normalize_fy27_key_facts_spacing(soup, sections)
    nofo = create_nofo(
        suggest_nofo_title(soup),
        sections,
        suggest_nofo_opdiv(soup),
        group=group,
        hrsa_import=is_hrsa_nofo_import(soup),
        introductory_page_family=introductory_family_from_soup(soup),
    )
    imported_tagline = add_headings_to_document(nofo, extra_link_text=imported_tagline)
    add_page_breaks_to_headings(nofo)
    nofo.group = group
    suggest_all_nofo_fields(
        nofo,
        soup,
        first_time_import=True,
        imported_tagline=imported_tagline,
        word_import=word_import,
    )
    if design_import and nofo.number and nofo.number != DEFAULT_NOFO_OPPORTUNITY_NUMBER:
        nofo.short_name = nofo.number
    return nofo


def record_new_import(nofo, *, user, warning_count):
    """Record a successful new draft, not reimports or temporary candidates."""
    create_nofo_audit_event("nofo_import", nofo, user=user)
    ImportAttempt.objects.create(
        nofo=nofo, user=user, filename=nofo.filename, warning_count=warning_count
    )


def theme_warning(nofo):
    source = get_theme_warning_opdiv(nofo.opdiv)
    if nofo.group in {"cdc", "fda", "oash"} and source and source != nofo.group:
        return (
            f"The document’s OpDiv identifies {source.upper()}. "
            f"NOFO Builder applied the {nofo.group.upper()} theme "
            "based on your group. Check that you uploaded the intended document."
        )

"""Prepare a Builder upload without creating or changing a NOFO."""

from dataclasses import dataclass

from .document_processing import ProcessedDocumentContent, process_document_content
from .nofo import parse_uploaded_file_as_html_string


@dataclass
class PreparedUpload:
    content: ProcessedDocumentContent
    warning_count: int
    review_warnings: tuple[str, ...]
    list_review_warnings: tuple[str, ...]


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
    )
    return PreparedUpload(content, warning_count, review_warnings, list_review_warnings)

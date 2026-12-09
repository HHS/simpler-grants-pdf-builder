"""Isolated, one-shot PDF analysis. Never write document data to logs."""

from __future__ import annotations

import json
import os
import signal
import sys
from pathlib import Path

from pypdf import PdfReader

from nofos.pdf_format_recognition import (
    DEFAULT_POLICY,
    RecognitionPolicy,
    recognition_fields,
    recognize_nofo,
    validate_policy,
)
from nofos.readability_upload_limits import MIB, PDF_UPLOAD_BYTES

TAGGED_PROFILE = "hhs-nofo-fy27-pdf-estimate@0.7.0"
GENERIC_PROFILE = "hhs-nofo-fy27-generic-pdf-estimate@0.6.0"
TAGGED_ADAPTER = "hhs-tagged-pdf-adapter@0.1.8"
WORD_PROFILE = "hhs-nofo-fy27-word@0.1.0"
METRIC_IDS = (
    "word_count",
    "words_per_sentence",
    "characters_per_word",
    "flesch_reading_ease",
    "flesch_kincaid_grade_level",
    "passive_sentence_percentage",
)


def _safe_result(result, profile_kind: str, page_count: int) -> dict:
    """Project the package result onto public, content-free fields."""
    from hhs_nofo_metrics.version import PACKAGE_VERSION

    payload = result.to_dict()
    coverage = payload.get("coverage", {})
    metrics = {}

    def count(value):
        return (
            value
            if isinstance(value, int) and not isinstance(value, bool) and value >= 0
            else None
        )

    recovered_words = count(payload["metrics"]["word_count"].get("value"))
    sentence_components = (
        payload["metrics"]["words_per_sentence"].get("components") or {}
    )
    sentence_words = count(sentence_components.get("word_count"))
    complete_sentences = count(sentence_components.get("sentence_count"))
    excluded_words = (
        recovered_words - sentence_words
        if recovered_words is not None
        and sentence_words is not None
        and recovered_words >= sentence_words
        else None
    )
    excluded_percentage = (
        round(100 * excluded_words / recovered_words, 1)
        if excluded_words is not None and recovered_words
        else None
    )
    scope = {
        "recovered_word_count": recovered_words,
        "sentence_word_count": sentence_words,
        "complete_sentence_count": complete_sentences,
        "passive_sentence_count": count(
            (
                payload["metrics"]
                .get("passive_sentence_percentage", {})
                .get("components")
                or {}
            ).get("passive_sentence_count")
        ),
        "excluded_word_count": excluded_words,
        "excluded_word_percentage": excluded_percentage,
    }
    reliability_rank = {"low": 0, "moderate": 1, "high": 2}
    levels = []
    for metric_id in METRIC_IDS:
        source = payload["metrics"][metric_id]
        reliability = source.get("reliability") or {}
        level = reliability.get("level")
        if level in reliability_rank:
            levels.append(level)
        value = source.get("value")
        metrics[metric_id] = {
            "value": (
                value
                if isinstance(value, (int, float)) and not isinstance(value, bool)
                else None
            ),
            "status": (
                source.get("status")
                if source.get("status")
                in {"calculated", "estimated", "unable_to_calculate", "not_configured"}
                else "unable_to_calculate"
            ),
            "reliability": level if level in reliability_rank else None,
            "unit": source.get("unit") if isinstance(source.get("unit"), str) else None,
        }

    # The component is calculated by the same metrics package, but is not a
    # separately reported metric in its six-metric result schema.
    sentence_metric = payload["metrics"].get("words_per_sentence", {})
    component = sentence_metric.get("components", {}).get("sentences_per_paragraph")
    if isinstance(component, (int, float)) and not isinstance(component, bool):
        metrics["sentences_per_paragraph"] = {
            "value": component,
            "status": "estimated",
            "reliability": metrics["words_per_sentence"]["reliability"],
            "unit": "sentences per paragraph",
        }

    pages_extracted = coverage.get("pages_extracted")
    pages_with_text = coverage.get("pages_with_text")
    if profile_kind != "word" and (
        not isinstance(pages_with_text, int) or pages_with_text < 1
    ):
        raise ValueError("no_text")
    pages_analyzed = (
        pages_extracted if isinstance(pages_extracted, int) else pages_with_text
    )
    reliability = min(levels, key=reliability_rank.get) if levels else None
    if profile_kind == "generic":
        reliability = "low"
    warnings = []
    if profile_kind == "generic":
        warnings.append(
            "This PDF has no usable text tags. Results are low-reliability estimates based on page layout."
        )
    if profile_kind != "word" and pages_with_text < page_count:
        warnings.append(
            "Some pages have no extractable text, so the results may not cover the full PDF."
        )
    if coverage.get("extraction_error_pages"):
        warnings.append("Text could not be extracted from every page.")
    warning_codes = {
        item.get("code")
        for item in payload.get("warnings", [])
        if isinstance(item, dict)
    }
    if "unterminated_semantic_fragments_excluded" in warning_codes:
        warnings.append(
            "Some sentence fragments were excluded from sentence-based measures."
        )
    if "adapter_warning" in warning_codes and profile_kind != "word":
        warnings.append("Some PDF content may not have been recovered reliably.")
    report = {
        "profile": profile_kind,
        "profile_id": (
            WORD_PROFILE
            if profile_kind == "word"
            else (TAGGED_PROFILE if profile_kind == "tagged" else GENERIC_PROFILE)
        ),
        "reliability": reliability,
        "pages_analyzed": pages_analyzed,
        "pages_with_text": pages_with_text,
        "pages_total": page_count,
        "coverage": f"{pages_with_text} of {page_count} pages contain extractable text",
        "warnings": warnings,
        "version": PACKAGE_VERSION,
        "scope": scope,
        "metrics": metrics,
    }
    if profile_kind == "word":
        exclusions = payload.get("excluded_word_content", {})
        report["word_exclusions"] = {
            key: count(exclusions.get(key, {}).get("words")) or 0
            for key in (
                "cover",
                "cover_position",
                "table_of_contents",
                "instruction",
                "metadata",
            )
        }
        report["word_exclusions"]["cover_total"] = (
            report["word_exclusions"]["cover"]
            + report["word_exclusions"]["cover_position"]
        )
        report.pop("pages_analyzed")
        report.pop("pages_with_text")
        report.pop("pages_total")
        report["coverage"] = (
            "Word body text converted to HTML; page counts are not available."
        )
        report["warnings"].append(
            "Word conversion may omit headers, footers, text boxes, images and other content. "
            "Recognized template instructions are excluded. Other instructions and draft options may still count. "
            "Review the Word source when interpreting these estimates."
        )
    return report


def analyze(
    path: Path, max_pages: int, *, policy: RecognitionPolicy = DEFAULT_POLICY
) -> dict:
    import hhs_nofo_metrics as metrics

    with path.open("rb") as stream:
        if stream.read(5) != b"%PDF-":
            raise ValueError("invalid_pdf")
    try:
        reader = PdfReader(str(path), strict=True)
        if reader.is_encrypted:
            raise ValueError("encrypted")
        page_count = len(reader.pages)
    except ValueError:
        raise
    except Exception as exc:
        raise ValueError("invalid_pdf") from exc
    if page_count < 1:
        raise ValueError("invalid_pdf")
    if page_count > max_pages:
        raise ValueError("too_many_pages")

    try:
        validate_policy(policy)
    except ValueError as exc:
        raise ValueError("format_unavailable") from exc

    first_pages_text = []
    for page in reader.pages[: policy.pages_to_inspect]:
        try:
            text = page.extract_text()
        except Exception:
            text = ""
        if isinstance(text, str):
            first_pages_text.append(text)
    decision = recognize_nofo(reader.metadata, "\n".join(first_pages_text), policy)
    if decision.status != "supported":
        raise ValueError(f"format_{decision.status}")

    source = metrics.SourceBundle.from_pdf(path)
    support = metrics.inspect_adapter_support(source, adapter=TAGGED_ADAPTER)[0][
        "assessment"
    ]["status"]
    report = _analyze_metrics(source, support, page_count)
    report.update(recognition_fields(decision))
    return report


def _analyze_metrics(source, support: str, page_count: int) -> dict:
    """Existing tagged/generic metric path, kept independently testable."""
    import hhs_nofo_metrics as metrics

    profile_kind = "tagged" if support == "supported" else "generic"
    profile = TAGGED_PROFILE if profile_kind == "tagged" else GENERIC_PROFILE
    try:
        result = metrics.analyze(
            source, profile=profile, production_path="pdf_readability_pilot"
        )
    except metrics.NofoMetricsError as exc:
        # Do not pass potentially content-bearing package details across the
        # boundary. The public parent maps only this fixed code.
        raise ValueError("invalid_pdf") from exc
    return _safe_result(result, profile_kind, page_count)


def analyze_word(path: Path) -> dict:
    """Measure converted Word text with verified source boundaries."""
    import hhs_nofo_metrics as metrics

    from nofos.word_readability import word_html

    boundaries = {}
    recognition = {}
    content_controls = {}
    html, conversion_warning = word_html(
        path,
        scope_boundaries=boundaries,
        recognition=recognition,
        content_controls=content_controls,
    )
    try:
        result = metrics.analyze(
            metrics.SourceBundle.from_html(html.encode("utf-8")),
            profile=WORD_PROFILE,
            adapter_config={"word_boundaries": boundaries},
            production_path="word_readability_pilot",
        )
    except metrics.NofoMetricsError:
        raise ValueError("invalid_word") from None
    report = _safe_result(result, "word", 0)
    report.update(recognition)
    report["content_controls"] = content_controls
    if conversion_warning:
        report["warnings"].append(
            "The Word converter reported unsupported content or formatting. Some text may be missing."
        )
    return report


def _exit_with_request_worker(request_worker_pid: int) -> None:
    import ctypes

    pr_set_pdeathsig = 1
    prctl = ctypes.CDLL(None).prctl
    prctl.argtypes = [ctypes.c_int, *([ctypes.c_ulong] * 4)]
    if prctl(pr_set_pdeathsig, signal.SIGKILL, 0, 0, 0) != 0:
        raise OSError("Could not monitor the request worker")
    # Catch a worker that died before the kernel registered the signal.
    if os.getppid() != request_worker_pid:
        raise OSError("Request worker already exited")


def main() -> int:
    try:
        path = Path(sys.argv[1])
        if sys.platform.startswith("linux"):
            import resource

            _exit_with_request_worker(int(sys.argv[3]))
            resource.setrlimit(resource.RLIMIT_CPU, (20, 20))
            resource.setrlimit(resource.RLIMIT_AS, (1536 * 1024 * 1024,) * 2)
            # Linux fast copy can probe for EOF at the destination offset.
            # Leave one byte beyond the upload cap so that probe can succeed.
            write_limit = PDF_UPLOAD_BYTES + 1 if path.suffix == ".pdf" else 2 * MIB
            resource.setrlimit(resource.RLIMIT_FSIZE, (write_limit, write_limit))
            resource.setrlimit(resource.RLIMIT_NOFILE, (64, 64))
        report = (
            analyze_word(path)
            if path.suffix == ".docx"
            else analyze(path, int(sys.argv[2]))
        )
        envelope = {"ok": True, "report": report}
    except ValueError as exc:
        code = str(exc)
        envelope = {
            "ok": False,
            "code": (
                code
                if code
                in {
                    "invalid_pdf",
                    "encrypted",
                    "too_many_pages",
                    "no_text",
                    "format_unavailable",
                    "format_unsupported",
                    "format_indeterminate",
                    "invalid_word",
                    "word_no_text",
                    "word_expanded_limit",
                    "word_format_unsupported",
                }
                else "invalid_pdf"
            ),
        }
    except Exception:
        envelope = {"ok": False, "code": "unavailable"}
    # stdout is a bounded, machine-only channel, not an application log.
    os.write(1, json.dumps(envelope, separators=(",", ":")).encode("utf-8"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

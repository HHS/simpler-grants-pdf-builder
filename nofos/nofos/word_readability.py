"""Bounded DOCX-to-HTML source adapter for ephemeral readability reports.

No framework setup, NOFO persistence, external file access or PDF conversion.
"""

from hashlib import sha256
from io import BytesIO
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

import mammoth
from bs4 import BeautifulSoup

from .import_transforms import _word_xml, transform_word_document
from .pdf_format_recognition import recognition_fields, recognize_word_nofo
from .word_instruction_boxes import clean_instruction_boxes

_WORD_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
_SCOPE_ATTR = "data-checker-instruction"
_RESTRICTIVE_CONTENT_CONTROL_LOCKS = {
    "sdtLocked",
    "contentLocked",
    "sdtContentLocked",
}

MAX_EXPANDED_BYTES = 45 * 1024 * 1024
MAX_ZIP_ENTRIES = 2000
DOCX_CONTENT_TYPE = (
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"
)


def content_control_summary(document) -> dict:
    """Return content-free facts about body controls in ``word/document.xml``.

    Word content controls (``w:sdt``) can wrap ordinary applicant-facing text.
    Their presence, including a ``w:lock`` editing restriction, does not prove
    that their text is an instruction or that Mammoth recovered it completely.
    The Checker therefore reports only aggregate source facts and deliberately
    does not use these controls as a scope exclusion.
    """
    controls = document.getElementsByTagNameNS(_WORD_NS, "sdt")
    locked = 0
    for control in controls:
        properties = next(
            (
                child
                for child in control.childNodes
                if child.namespaceURI == _WORD_NS and child.localName == "sdtPr"
            ),
            None,
        )
        if properties and any(
            child.namespaceURI == _WORD_NS
            and child.localName == "lock"
            and child.getAttributeNS(_WORD_NS, "val")
            in _RESTRICTIVE_CONTENT_CONTROL_LOCKS
            for child in properties.childNodes
        ):
            locked += 1
    return {"detected": len(controls), "locked": locked}


def word_html(
    path: Path,
    *,
    require_nofo_recognition=True,
    scope_boundaries=None,
    recognition=None,
    content_controls=None,
) -> tuple[str, bool]:
    """Validate the container before the installed converter reads any members.

    Pass a dict as ``recognition`` to receive the NOFO recognition result.
    """
    try:
        with ZipFile(path) as archive:
            entries = archive.infolist()
            names = [entry.filename for entry in entries]
            if (
                len(entries) > MAX_ZIP_ENTRIES
                or sum(entry.file_size for entry in entries) > MAX_EXPANDED_BYTES
            ):
                raise ValueError("word_expanded_limit")
            if (
                len(set(names)) != len(names)
                or any(entry.flag_bits & 1 for entry in entries)
                or "word/document.xml" not in names
                or "[Content_Types].xml" not in names
                or "_rels/.rels" not in names
                or any(name.lower().endswith("vbaproject.bin") for name in names)
            ):
                raise ValueError("invalid_word")
            # Relationships can select XML parts without .xml extensions. Scan
            # every bounded member, not just filenames that look like XML.
            for entry in entries:
                data = archive.read(entry)
                declarations = data.replace(b"\0", b"").upper()
                if b"<!DOCTYPE" in declarations or b"<!ENTITY" in declarations:
                    raise ValueError("invalid_word")
            # Do not validate a decoy canonical part while converting another
            # main document selected by the package's root relationship.
            relationships = _word_xml(archive.read("_rels/.rels"))
            main = [
                item
                for item in relationships.getElementsByTagNameNS(
                    "http://schemas.openxmlformats.org/package/2006/relationships",
                    "Relationship",
                )
                if item.getAttribute("Type")
                == "http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument"
            ]
            if (
                len(main) != 1
                or main[0].getAttribute("TargetMode") == "External"
                or main[0].getAttribute("Target")
                not in {"word/document.xml", "/word/document.xml"}
            ):
                raise ValueError("invalid_word")
            types = _word_xml(archive.read("[Content_Types].xml"))
            overrides = types.getElementsByTagNameNS(
                "http://schemas.openxmlformats.org/package/2006/content-types",
                "Override",
            )
            if not any(
                item.getAttribute("PartName") == "/word/document.xml"
                and item.getAttribute("ContentType") == DOCX_CONTENT_TYPE
                for item in overrides
            ):
                raise ValueError("invalid_word")
            if content_controls is not None:
                # Inspect the validated source, not the temporary conversion copy.
                # The latter can repair or clone DrawingML structures, which would
                # make a source-level count inaccurate.
                source_document = _word_xml(archive.read("word/document.xml"))
                try:
                    content_controls.update(content_control_summary(source_document))
                finally:
                    source_document.unlink()
        marked = None
        if scope_boundaries is not None:
            from hhs_nofo_metrics.adapters.word_structure import (
                mark_conversion_document,
            )

            def mark_box(box):
                for paragraph in box.getElementsByTagNameNS(_WORD_NS, "p"):
                    paragraph.setAttribute(_SCOPE_ATTR, marker)

            with path.open("rb") as original:
                marker = sha256(original.read()).hexdigest()
                original.seek(0)
                converted_copy, _ = clean_instruction_boxes(
                    original, mark_instruction_boxes=mark_box
                )
                with ZipFile(converted_copy) as archive:
                    source_xml = archive.read("word/document.xml")
                    document = _word_xml(source_xml)
                    paragraphs = document.getElementsByTagNameNS(_WORD_NS, "p")
                    marked_paragraphs = tuple(
                        i
                        for i, paragraph in enumerate(paragraphs)
                        if paragraph.getAttribute(_SCOPE_ATTR) == marker
                    )
                    for i in marked_paragraphs:
                        paragraphs[i].removeAttribute(_SCOPE_ATTR)
                    scope_boundaries.update(
                        mark_conversion_document(
                            document,
                            source_sha256=sha256(source_xml).hexdigest(),
                            instruction_paragraphs=marked_paragraphs,
                        )
                    )
                    if scope_boundaries or converted_copy is not original:
                        marked = BytesIO()
                        with ZipFile(marked, "w", ZIP_DEFLATED) as target:
                            for name in names:
                                target.writestr(
                                    name,
                                    (
                                        document.toxml(encoding="utf-8")
                                        if name == "word/document.xml"
                                        else archive.read(name)
                                    ),
                                )
                        marked.seek(0)
        with marked if marked is not None else path.open("rb") as stream:
            converted = mammoth.convert_to_html(
                stream,
                external_file_access=False,
                include_embedded_style_map=False,
                convert_image=lambda image: [],
                transform_document=transform_word_document,
            )
        html = converted.value
        text = BeautifulSoup(html, "html.parser").get_text(" ", strip=True)
        if not text:
            raise ValueError("word_no_text")
        # DOCX has no stable page boundaries. Reuse the same loose recognition
        # signals over a bounded leading text window, not a fictional page count.
        decision = recognize_word_nofo(text[:50000])
        if require_nofo_recognition and decision.status != "supported":
            raise ValueError("word_format_unsupported")
        if recognition is not None:
            recognition.update(recognition_fields(decision))
        return html, bool(converted.messages)
    except ValueError:
        raise
    except Exception:
        # Never return raw conversion errors or document fragments to the parent.
        raise ValueError("invalid_word") from None

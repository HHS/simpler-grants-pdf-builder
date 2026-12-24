"""Locate Word review candidates for design-nofo. Never edit or print source text."""

import argparse
import json
import re
from pathlib import Path
from urllib.parse import urlsplit
from xml.etree import ElementTree as ET
from zipfile import BadZipFile, ZipFile

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
RID = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id"
WP = "{http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing}"
EMAIL = re.compile(r"[\w.+-]{1,64}@[\w.-]{1,253}\.[a-zA-Z]{2,}")
REVISION = {
    W + name
    for name in (
        "ins",
        "del",
        "moveFrom",
        "moveTo",
        "rPrChange",
        "pPrChange",
        "tblPrChange",
        "trPrChange",
        "tcPrChange",
    )
}


class WordTree(ET.TreeBuilder):
    def doctype(self, *args):
        raise ValueError("Unexpected document type")


def read_part(package, name):
    if package.getinfo(name).file_size > 24 * 1024 * 1024:
        raise ValueError("Oversized part")
    return ET.fromstring(package.read(name), parser=ET.XMLParser(target=WordTree()))


def visible(node):
    return "".join(t.text or "" for t in node.iter(W + "t"))


def bad_destination(target):
    if not target or re.search(r"[\s\x00-\x1f]|%(?![\da-fA-F]{2})", target):
        return True
    try:
        url = urlsplit(target)
        if url.scheme in ("http", "https"):
            return not url.hostname or url.port == 0
        if url.scheme == "mailto":
            return not EMAIL.fullmatch(url.path)
        return url.scheme != "tel" and not target.startswith("#")
    except ValueError:
        return True


def edge_text(run, edge):
    # A line break, tab or field at the boundary separates the two labels.
    content = [item for item in run if item.tag != W + "rPr"]
    if not content or content[edge].tag != W + "t":
        return ""
    return content[edge].text or ""


def link_checks(paragraph, targets):
    # Only consider adjacent text runs. Don't bridge fields or bookmarks.
    children = list(paragraph)
    for i, node in enumerate(children):
        if node.tag in (W + "ins", W + "sdt", W + "sdtContent", W + "smartTag"):
            yield from link_checks(node, targets)
        if node.tag == W + "r" and EMAIL.search(visible(node)):
            yield "plain-email"
        if node.tag != W + "hyperlink":
            continue
        label = visible(node)
        if (
            re.fullmatch(
                r"click here|here|more|read more|learn more|link|(?:https?://|www\.).*",
                label.strip().rstrip("."),
                re.I,
            )
            or not label.strip()
        ):
            yield "link-label"
        if RID in node.attrib or not node.get(W + "anchor"):
            if bad_destination(targets.get(node.get(RID))):
                yield "link-destination"
        for j, edge, boundary in ((i - 1, -1, 0), (i + 1, 0, -1)):
            if 0 <= j < len(children) and children[j].tag == W + "r":
                adjacent = edge_text(children[j], edge)
                if (
                    adjacent
                    and label
                    and adjacent[edge].isalnum()
                    and label[boundary].isalnum()
                ):
                    yield "partial-link"


def direct_bold(properties):
    bold = properties.find(W + "b")
    return bold is not None and bold.get(W + "val") not in ("0", "false", "off")


def inspect_paragraph(p, targets):
    value = visible(p)
    style = p.find(f"{W}pPr/{W}pStyle")
    heading = style is not None and style.get(W + "val", "").lower().startswith(
        "heading"
    )
    if re.search(r"\S {2,}\S", value):
        yield "spacing"
    if heading:
        if value != value.strip():
            yield "heading-space"
        if re.fullmatch(r"[_=—–-]{3,}", value.strip()):
            yield "divider"
        if value.strip().casefold() == "footnotes":
            yield "footnotes-heading"
    if re.match(r"\s*tagline\b", value, re.I):
        yield "tagline"
    if re.search(
        r"\{\s*insert\b|\[\s*(?:insert|enter|add)\b|\b(?:TBD|TKTK)\b", value, re.I
    ):
        yield "placeholder"
    if re.match(r"\s*[☐◻¨\x7f]", value):
        yield "checkbox"
    if re.fullmatch(
        r"\s*(?:metadata\s+)?(?:author|subject|keywords)\s*:\s*", value, re.I
    ):
        yield "blank-metadata"
    mark = p.find(f"{W}pPr/{W}rPr")
    if mark is not None and direct_bold(mark):
        yield "paragraph-mark-bold"
    for run in p.iter(W + "r"):
        props = run.find(W + "rPr")
        if (
            props is not None
            and direct_bold(props)
            and visible(run).strip() in (".", ":")
        ):
            yield "bold-punctuation"
    for image in p.iter(WP + "docPr"):
        if not image.get("descr", "").strip():
            yield "check-image-purpose"
    yield from link_checks(p, targets)


def review(source):
    with ZipFile(source) as package:
        body = read_part(package, "word/document.xml")
        rels = "word/_rels/document.xml.rels"
        targets = {}
        if rels in package.namelist():
            targets = {r.get("Id"): r.get("Target") for r in read_part(package, rels)}
        if "word/comments.xml" in package.namelist():
            if len(read_part(package, "word/comments.xml")):
                yield "document", ["comments"]
        if any(node.tag in REVISION for node in body.iter()):
            yield "document", ["tracked-changes"]
        for index, p in enumerate(body.iter(W + "p"), 1):
            codes = sorted(set(inspect_paragraph(p, targets)))
            if codes:
                yield index, codes


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    try:
        for finding in review(parser.parse_args().source):
            print(json.dumps(finding))
    except (
        BadZipFile,
        ET.ParseError,
        KeyError,
        ValueError,
        OSError,
        RuntimeError,
        LookupError,
    ):
        parser.error("Word scan unavailable. Inspect the supplied file manually.")

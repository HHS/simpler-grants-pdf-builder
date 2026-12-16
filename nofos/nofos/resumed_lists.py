"""IMPORT-084: recover decimal items separated by repeated supporting blocks."""

import re
from dataclasses import dataclass, field

from bs4 import NavigableString, Tag


@dataclass
class _Fragment:
    listing: Tag
    item: Tag
    support: list[Tag] = field(default_factory=list)


def _blocks(nodes):
    for node in nodes:
        if type(node) is NavigableString and not node.strip():
            continue
        yield node


def _single_item(listing):
    if (
        listing.get("type", "1") != "1"
        or listing.has_attr("reversed")
        or listing.has_attr("id")
    ):
        return None
    children = list(_blocks(listing.children))
    if len(children) != 1:
        return None
    item = children[0]
    if (
        item.name != "li"
        or item.has_attr("value")
        or item.get("id", "").startswith(("footnote", "endnote"))
        or not item.get_text(strip=True)
        or item.find(["ol", "ul", "table"])
        or len(item.find_all("p")) > 1
    ):
        return None
    return item


def _text(block):
    return " ".join(block.get_text().split()).casefold()


def _field(block):
    label, colon, value = _text(block).partition(":")
    if not colon or not label or not value.strip() or value.startswith("//"):
        return None
    # Only check the first colon. A later clock time can be a field value.
    if re.search(r"(?<!\w)(?:[01]?\d|2[0-3])$", label) and re.match(
        r"[0-5]\d(?!\d)", value
    ):
        return None
    return label.strip()


def _support_length(blocks, lead, fields):
    """Match only through the last expected field, even on the unbounded item."""
    if not blocks:
        return 0
    if lead:
        if (
            len(blocks) >= 2
            and blocks[0].name == "p"
            and _text(blocks[0]) == lead
            and blocks[1].name == "ul"
            and blocks[1].find("li", recursive=False)
            and not blocks[1].find(["ol", "table"])
        ):
            return 2
        return 0

    matched = 0
    for index, block in enumerate(blocks):
        if block.name != "p":
            return 0
        field = _field(block)
        if field is None:
            if index == 0:
                return 0
            continue
        if field != fields[matched]:
            return 0
        matched += 1
        if matched == len(fields):
            return index + 1
    return 0


def _repair_run(run):
    if len(run) < 3:
        return
    sample = run[0].support
    lead = None
    fields = []
    if not sample or sample[0].name != "p":
        return
    if len(sample) == 2 and sample[1].name == "ul":
        lead = _text(sample[0])
        if not lead.endswith(":") or not any(c.isalnum() for c in lead):
            return
    else:
        fields = [label for block in sample if (label := _field(block))]
        if len(fields) < 2 or len(set(fields)) != len(fields):
            return

    # All earlier groups have a known endpoint. Validate the entire run
    # before moving any nodes so a mismatch cannot leave a partial repair.
    for fragment in run:
        length = _support_length(fragment.support, lead, fields)
        if not length:
            return
        if fragment is run[-1]:
            fragment.support = fragment.support[:length]
        elif length != len(fragment.support):
            return

    for fragment in run:
        fragment.item.extend(fragment.support)
        if fragment is not run[0]:
            run[0].listing.append(fragment.item.extract())
            fragment.listing.decompose()


def repair_resumed_lists(soup):
    """Only consider sibling lists in the document body, never nested content."""
    run = []
    for block in _blocks(list(soup.body.children)):
        if block.name == "ol":
            item = _single_item(block)
            if item is None:
                # A separate multi-item list ends a run. A single item with
                # an override or a different marker makes continuity uncertain.
                if len(block.find_all("li", recursive=False, limit=2)) == 2:
                    _repair_run(run)
                run = []
                continue
            if block.get("start", "1") != str(len(run) + 1):
                run = []
                continue
            run.append(_Fragment(block, item))
        elif run and block.name in ("p", "ul"):
            run[-1].support.append(block)
        else:
            _repair_run(run)
            run = []
    _repair_run(run)

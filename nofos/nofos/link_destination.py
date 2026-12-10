"""Update one stored link destination while preserving the rest of the body."""

import re
from hashlib import sha256
from html import escape, unescape
from uuid import uuid4

import markdown
from bs4 import BeautifulSoup

# These are candidate source spans. The rendered-body comparison below decides
# whether a candidate actually belongs to the selected anchor.
MARKDOWN_DESTINATION = re.compile(
    r"\]\(\s*(?P<destination><[^\n<>]*>|[^\s<>()]*(?:\([^\s<>()]*\)[^\s<>()]*)*(?=\s|\)))"
)
HTML_ANCHOR = re.compile(r"""<a(?=\s|>)(?:[^>'"]|"[^"]*"|'[^']*')*>""", re.I)
HTML_HREF = re.compile(
    r"""\s+(?P<name>[^\s=/>]+)(?:\s*=\s*(?P<value>"[^"]*"|'[^']*'|[^\s>]+))?"""
)


def body_revision(body):
    return sha256(body.encode()).hexdigest()


def render_link_body(body):
    return BeautifulSoup(markdown.markdown(body, extensions=["extra"]), "html.parser")


def destination_candidates(body, url):
    for match in MARKDOWN_DESTINATION.finditer(body):
        start, end = match.span("destination")
        if unescape(match["destination"].strip("<>")) == url:
            yield start, end, "<{}>"

    for anchor in HTML_ANCHOR.finditer(body):
        # Tokenize the whole attribute list so text inside another attribute
        # cannot be mistaken for an href.
        for attribute in HTML_HREF.finditer(anchor.group(), 2):
            if attribute["name"].lower() != "href":
                continue
            start, end = attribute.span("value")
            if start == -1 and url == "":
                position = anchor.start() + attribute.end()
                yield position, position, '="{}"'
            elif start != -1 and unescape(attribute["value"].strip("\"'")) == url:
                yield anchor.start() + start, anchor.start() + end, '"{}"'
            break
        else:
            if url is None:
                position = anchor.start() + 2
                yield position, position, ' href="{}"'


def replace_link_destination(body, anchor_index, url, is_editable_link):
    rendered = render_link_body(body)
    anchors = rendered.find_all("a")
    if not 0 <= anchor_index < len(anchors):
        return None

    anchor = anchors[anchor_index]
    if not is_editable_link(anchor):
        return None

    previous = anchor.get("href")
    if previous == url:
        return body

    # A unique marker proves that a source span changes this occurrence alone,
    # even if several links already have the same destination.
    marker = f"https://example.com/{uuid4().hex}"
    anchor["href"] = marker
    expected_marker = str(rendered)
    anchor["href"] = url
    expected_url = str(rendered)

    for start, end, syntax in destination_candidates(body, previous):
        probe = body[:start] + syntax.format(marker) + body[end:]
        if str(render_link_body(probe)) != expected_marker:
            continue
        updated = body[:start] + syntax.format(escape(url, quote=True)) + body[end:]
        if str(render_link_body(updated)) == expected_url:
            return updated

    return None

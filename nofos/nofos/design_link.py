"""Review one proposed destination. Never accept replacement body text."""

import json
import re

from .design_candidate import DesignRequestError
from .endnotes import CITATION_TARGET_ID, is_endnotes_heading
from .link_destination import body_revision, render_link_body, replace_link_destination
from .models import Subsection
from .nofo import find_broken_links


def review(nofo, suggestion, *, problems=None):
    """Resolve portable anchors against this draft, not local database IDs."""
    error = DesignRequestError(
        "Could not verify one internal link. Review it manually in Check links."
    )
    if (
        not isinstance(suggestion, list)
        or len(suggestion) != 3
        or not all(
            isinstance(value, str) and 0 < len(value) <= 512 for value in suggestion
        )
    ):
        raise error
    source_id, old, new = suggestion
    for fragment in (old, new):
        if not re.fullmatch(r"#[\w.-]+", fragment) or fragment.lower().startswith(
            ("#endnote", "#footnote", "#fn", "#cite", "#citation")
        ):
            raise error

    headings = list(
        Subsection.objects.filter(section__nofo=nofo).select_related("section")
    )
    sources = [s for s in headings if s.html_id == source_id]
    targets = [s for s in headings if "#" + (s.html_id or "") == new]
    if len(sources) != 1 or len(targets) != 1:
        raise error
    source, target = sources[0], targets[0]
    if (
        source == target
        or not target.name
        or not target.tag
        or not source.name
        or not source.tag
        or source.policy_language_status != "none"
        or source.policy_language_slot_id
        or any(
            is_endnotes_heading(name or "")
            for name in (
                source.name,
                source.section.name,
                target.name,
                target.section.name,
            )
        )
    ):
        raise error

    if problems is None:
        problems = find_broken_links(nofo)
    issues = [
        issue
        for issue in problems
        if issue["subsection"] == source and issue["link_href"] == old
    ]
    if len(issues) != 1:
        raise error
    label = issues[0]["link_text"]

    # A heading mentioned in a longer sentence may not be the destination.
    if not re.fullmatch(
        rf"(?:see (?:the (?:sample )?)?)?{re.escape(target.name.strip())}\.?",
        label.strip(),
        re.I,
    ):
        raise error

    # Reject competing heading names even within the allowed lead-in.
    def named(heading):
        name = (heading.name or "").strip()
        return any(c.isalpha() for c in name) and re.search(
            rf"(?<!\w){re.escape(name)}(?!\w)", label, re.I
        )

    if (
        [s for s in headings if named(s)] != [target]
        or any(s.html_id == new[1:] or named(s) for s in nofo.sections.all())
        or any(render_link_body(s.body).find(id=new[1:]) for s in headings if s.body)
    ):
        raise error

    anchors = render_link_body(source.body).find_all("a")
    index = next((i for i, a in enumerate(anchors) if a.get("href") == old), None)
    if index is None:
        raise error
    anchor = anchors[index]
    if (
        anchor.find_parent(["sup", "cite", "footnote"])
        or anchor.find_parent(class_="footnote")
        or anchor.find_parent(id=CITATION_TARGET_ID)
        or anchor.find(["sup", "cite"])
        or anchor.has_attr("id")
        or f"[{label}]({old})" not in source.body
    ):
        raise error
    return {
        "suggestion": suggestion,
        "source": str(source.pk),
        "target": str(target.pk),
        "revision": body_revision(source.body),
        "index": index,
        "location": source.name or source.section.name,
        "label": label,
        "heading": target.name,
        "old": old,
        "new": new,
    }


def binding(repair):
    """Keep the review binding in the session without storing NOFO prose."""
    return body_revision(json.dumps(repair, sort_keys=True))


def apply_confirmed(nofo, pending):
    """Caller holds the draft lock and transaction. Failure rolls back the edit."""
    source = (
        Subsection.objects.select_for_update()
        .filter(section__nofo=nofo, pk=pending["source"])
        .first()
    )
    error = DesignRequestError(
        "The link could not be verified. No change was saved. Review Check links."
    )
    repair = review(nofo, pending["suggestion"])
    if not source or binding(repair) != pending["binding"]:
        raise error
    updated = replace_link_destination(
        source.body,
        repair["index"],
        repair["new"],
        lambda a: a.get("href") == repair["old"] and a.get_text() == repair["label"],
    )
    if not updated:
        raise error
    source.body = updated
    source.save(update_fields=["body"])
    if any(
        issue["subsection"] == source
        and issue["link_href"] in (repair["old"], repair["new"])
        for issue in find_broken_links(nofo)
    ):
        raise error

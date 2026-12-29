"""
Department Governance policy-language detection.

Tagged as import rule IMPORT-046 in documentation/IMPORT_RULES.md - update
that entry if you change this file's behavior.

Import records the initial status. Clearance export checks again in memory
against current headings, bodies and references before replacing any text.
"""

import re
from dataclasses import dataclass

from bs4 import BeautifulSoup
from martor.utils import markdownify

from .models import PolicyLanguageSlot

PLACEHOLDER_PATTERN = re.compile(r"\{[^{}]*\}")

# Smart-quote/dash/non-breaking-space normalization: the representation noise
# that would otherwise false-flag unchanged text as altered. Deliberately
# does not touch case or punctuation that could carry real meaning.
_NORMALIZE_TRANSLATION = str.maketrans(
    {
        "‘": "'",
        "’": "'",
        "“": '"',
        "”": '"',
        "–": "-",
        "—": "-",
        " ": " ",
    }
)


def normalize_for_comparison(text):
    """Collapse whitespace and normalize smart quotes/dashes/nbsp so cosmetic
    rendering differences don't register as content differences."""
    text = (text or "").translate(_NORMALIZE_TRANSLATION)
    return re.sub(r"\s+", " ", text).strip()


@dataclass(frozen=True)
class _Body:
    text: str
    links: tuple
    prose: bool

    def links_match(self, slot):
        if slot.link_policy == "optional":
            return True
        if slot.link_policy == "plain":
            return not self.links
        label = normalize_for_comparison(slot.required_link_label)
        return bool(
            label
            and slot.approved_destination
            and self.text.count(label) == 1
            and self.links == ((label, slot.approved_destination),)
        )


def _comparison_body(markdown):
    soup = BeautifulSoup(markdownify(markdown or ""), "html.parser")
    # Preserve actual text boundaries, including adjacent punctuation. Only
    # block and line breaks introduce whitespace, never an inline style.
    for br in soup.find_all("br"):
        br.replace_with(" ")
    for paragraph in soup.find_all("p"):
        paragraph.insert_before(" ")
        paragraph.insert_after(" ")
    links = tuple(
        (normalize_for_comparison(a.get_text()), a.get("href"))
        for a in soup.find_all("a")
    )
    # Plain references cannot establish equivalence of lists, tables,
    # superscripts, images, etc. Never omit them based on flattened text.
    allowed = {"p", "strong", "b", "em", "i", "u", "span", "a"}
    prose = all(tag.name in allowed for tag in soup.find_all(True))
    return _Body(normalize_for_comparison(soup.get_text()), links, prose)


def _subsection_plain_text(raw_markdown_body):
    return _comparison_body(raw_markdown_body).text


def _fixed_span_to_regex(span):
    """Turn one fixed (non-placeholder) span of canonical text into a regex
    that tolerates whitespace-amount differences but nothing else."""
    words = [w for w in re.split(r"\s+", span.strip()) if w]
    return r"\s+".join(re.escape(word) for word in words)


def _variant_matches(canonical_text, candidate_text, match_scope):
    """
    True if candidate_text matches canonical_text's shape: every fixed span
    (the parts of canonical_text NOT inside {...}) must appear in
    candidate_text, in order, with placeholder spans allowed to contain
    anything (or nothing) in between. A canonical_text with zero {...}
    spans degrades to a plain exact-text check - this is deliberately one
    matching function for 'fixed' and 'fixed_with_placeholders' alike,
    rather than two, since 'fixed' is just the zero-placeholder case.

    match_scope="whole_subsection" requires the match to cover the entire
    candidate_text (fullmatch) - a subsection that contains the canonical
    text plus substantial extra content is not "intact", it's altered.
    match_scope="span_within_subsection" allows the canonical text to be a
    fragment anywhere inside a larger, partly-variable body.
    """
    canonical_text = normalize_for_comparison(canonical_text)
    raw_spans = PLACEHOLDER_PATTERN.split(canonical_text)
    span_patterns = [_fixed_span_to_regex(s) for s in raw_spans if s.strip()]
    if not span_patterns:
        return False

    gap = r"(?:.|\n)*?"
    pattern = gap.join(span_patterns)

    if match_scope == "span_within_subsection":
        return re.search(pattern, candidate_text, re.DOTALL) is not None

    # A leading/trailing gap is only warranted when canonical_text itself
    # starts/ends with a {placeholder} - i.e. raw_spans[0]/[-1] is blank,
    # since PLACEHOLDER_PATTERN.split() leaves an empty string at a boundary
    # the pattern matched right up against. Unconditionally padding both
    # sides here would let arbitrary extra content sneak in around every
    # fixed span and silently defeat the fullmatch check below - degrading
    # "the whole subsection must be the canonical text" into "the canonical
    # text appears somewhere in the subsection", exactly what
    # span_within_subsection is for, not this branch.
    leading_gap = gap if not raw_spans[0].strip() else ""
    trailing_gap = gap if not raw_spans[-1].strip() else ""
    return (
        re.fullmatch(leading_gap + pattern + trailing_gap, candidate_text, re.DOTALL)
        is not None
    )


def _matches_any_variant(slot, candidate_text):
    """
    Checks candidate_text against every stored variant for this slot.
    Brute-force across variants rather than a slot-specific parameter
    extraction: correct and slot-type-agnostic for every slot_type
    (fixed / fixed_with_placeholders / one_of_n_options /
    parameterized_family all reduce to "does any known variant match").
    With only a handful of variants per slot in the current data, this is
    plenty fast; a parameterized_family slot with a much larger variant
    count would be a reasonable place to add a parameter-extraction
    shortcut later purely as a performance optimization - it wouldn't
    change the result, just how it's found.
    """
    return any(
        _variant_matches(variant.canonical_text, candidate_text, slot.match_scope)
        for variant in slot.variants.all()
    )


def get_candidate_slots():
    """
    All PolicyLanguageSlot rows - current AND superseded - grouped by
    slot_key. Superseded rows must stay in the candidate set: that's what
    lets detection distinguish "matches_prior_version" (matches an older,
    still-legitimate HHS revision) from "may_be_altered" (doesn't match
    anything we know about).
    """
    slots = list(PolicyLanguageSlot.objects.all().prefetch_related("variants"))
    grouped = {}
    for slot in slots:
        grouped.setdefault(slot.slot_key, []).append(slot)
    return grouped


def _heading(name):
    return " ".join((name or "").lower().split())


def _approved(slot, name):
    return name == _heading(slot.name) or any(
        name == _heading(alias) for alias in slot.approved_headings.splitlines()
    )


def detect_policy_language_status(
    subsection_name, subsection_body, candidate_slots=None, *, parent_heading=""
):
    """Align whole provisions before fragments. Never approve by body alone."""
    if candidate_slots is None:
        candidate_slots = get_candidate_slots()
    body = _comparison_body(subsection_body)
    name = _heading(subsection_name)
    parent = _heading(parent_heading)
    aligned = []
    verified = []
    renames = []
    spans = []
    for versions in candidate_slots.values():
        current = next((s for s in versions if s.is_current), versions[0])
        expected = _heading(current.parent_heading)
        current_context = expected in ("", parent)
        whole = []
        for version in versions:
            if _heading(version.parent_heading) not in ("", parent):
                continue
            if version.match_scope == "span_within_subsection":
                spans.append((version, current if current_context else version))
            else:
                whole.append(version)
        if not name or not whole:
            continue
        approved = current in whole and _approved(current, name)
        historical = next(
            (s for s in whole if not s.is_current and _approved(s, name)), None
        )
        if not approved and not historical:
            # Require a configured parent and an exact fixed body. A common
            # fragment, wildcard or new child heading isn't evidence of a rename.
            if (
                expected
                and current in whole
                and current.is_current
                and body.prose
                and any(
                    not PLACEHOLDER_PATTERN.search(v.canonical_text)
                    and body.text
                    and body.text == normalize_for_comparison(v.canonical_text)
                    for v in current.variants.all()
                )
            ):
                renames.append(current)
            continue

        # Keep the review flag at an old location without counting it as
        # evidence that the provision exists under its new parent.
        target = current if current_context else historical
        aligned.append(target)
        match = _check_slot_versions(whole, body.text)
        if match:
            status, slot = match
            if status == "intact":
                if not approved:
                    status = "possible_rename"
                elif not body.prose or not body.links_match(slot):
                    status = "may_be_altered"
            verified.append((status, target))

    if len(verified) == 1:
        return verified[0]
    if verified or len(aligned) > 1:
        return "may_be_altered", None
    if not aligned and renames:
        if len(renames) == 1:
            return "possible_rename", renames[0]
        return "may_be_altered", None
    for version, target in sorted(spans, key=lambda pair: not pair[0].is_current):
        if aligned and target != aligned[0]:
            continue
        if _matches_any_variant(version, body.text):
            if not version.is_current:
                return "matches_prior_version", target
            if not body.prose or not body.links_match(target):
                return "may_be_altered", target
            return "intact", target
    if aligned:
        return "may_be_altered", aligned[0]
    return "none", None


def _check_slot_versions(slot_versions, candidate_text):
    """Checks candidate_text against a slot's current version first, then its
    superseded versions. Returns (status, slot) or None if nothing matches."""
    current = next((s for s in slot_versions if s.is_current), None)
    superseded = [s for s in slot_versions if not s.is_current]

    if current and _matches_any_variant(current, candidate_text):
        return "intact", current

    for old_slot in superseded:
        if _matches_any_variant(old_slot, candidate_text):
            # Point at the current slot, not the superseded one that actually
            # matched: export-time behavior (flag_prominently, etc.) should
            # reflect how HHS defines this slot today.
            return "matches_prior_version", (current or old_slot)

    return None


def get_policy_language_export_note(subsection):
    """
    The reviewer-facing note for a subsection whose policy_language_status
    warrants staying visible in a stripped export. Returns None for "none" (ordinary content,
    rendered unmarked) and "intact" (stripped entirely, no note needed).

    Wording is procedural and factual - names the slot, never characterizes
    or takes a position on it, and never asserts a conclusion detection
    can't actually verify ("does not match," "please confirm," not "has
    been altered"). A slot's flag_prominently elevates this to a
    "Priority review" framing (HHS-locked language); otherwise it's routine
    "Review" wording. Both are generated generically from the slot's own
    name - never hardcoded per slot_key - so nothing about a specific
    slot's real-world content lives in this module.
    """
    status = subsection.policy_language_status
    slot = subsection.policy_language_slot
    if not slot and status in ("possible_rename", "may_be_altered"):
        return "Review: No single provision could be verified. Please confirm the heading and wording."
    if status == "possible_rename":
        label = "Priority review" if slot.flag_prominently else "Review"
        return f"{label}: Possible heading change. Please confirm the heading and wording for {slot.name}."
    if status not in ("may_be_altered", "matches_prior_version"):
        return None

    name = slot.name if slot else "HHS Department Governance"

    if slot is not None and slot.flag_prominently:
        if status == "matches_prior_version":
            return (
                f"Priority review: This section matches an earlier version "
                f"of HHS-locked Department Governance language ({name}), "
                "not the current canonical text. Please confirm this "
                "reflects current policy before this NOFO proceeds."
            )
        return (
            f"Priority review: This section corresponds to HHS-locked "
            f"Department Governance language ({name}). Please confirm the "
            "wording, structure and links before this NOFO proceeds."
        )

    if status == "matches_prior_version":
        return (
            f"Review: This section matches a prior version of {name} "
            "language, not the current canonical text on file. Please "
            "confirm this reflects current policy before this NOFO "
            "proceeds."
        )
    return (
        f"Review: This section corresponds to {name} language. Please confirm "
        "the wording, structure and links before this NOFO proceeds."
    )


def tag_section(section_name, subsections, candidate_slots, *, require_parent=False):
    """Walk the headings in document order, resetting context at each section."""
    ancestors = []
    for subsection in sorted(subsections, key=lambda s: s.order or 0):
        heading = subsection.tag and subsection.name and not subsection.callout_box
        if heading:
            while ancestors and ancestors[-1].tag >= subsection.tag:
                ancestors.pop()
        status, slot = detect_policy_language_status(
            subsection.name,
            subsection.body,
            candidate_slots,
            parent_heading=ancestors[-1].name if ancestors else section_name,
        )
        if (
            require_parent
            and status == "intact"
            and slot.match_scope == "whole_subsection"
            and not _heading(slot.parent_heading)
        ):
            status = "may_be_altered"
        subsection.policy_language_status = status
        subsection.policy_language_slot = slot
        if heading:
            ancestors.append(subsection)


def refresh_policy_language_tags(nofo):
    """
    Recompute policy_language_status/policy_language_slot fresh, in memory
    only - never persisted back to the database - for every subsection in
    this NOFO, against its current name/body and the current canonical slot
    set.

    Import-time tagging (in _build_document) writes these fields exactly
    once, at import, and nothing else in Builder ever touches them again:
    not a regular subsection edit, not duplicate_nofo() (which copies the
    stored value verbatim via model_to_dict rather than recomputing it),
    and not a later revision to the canonical slot data itself (re-running
    ingest_canonical_policy_language). Any of those leaves the stored
    column stale relative to what's actually true right now.

    The clearance export is the one place that can't tolerate that: a
    stale "intact" on since-altered content means silently stripping
    exactly the kind of drift this feature exists to catch. So the export
    view calls this first and renders from the refreshed in-memory values -
    the stored column is left untouched, still meaning "status as of last
    import," which may be useful elsewhere (e.g. admin visibility) but is
    no longer what export relies on.

    Callers must prefetch_related_objects(nofo, "sections__subsections")
    (a plain, unfiltered prefetch) before calling this, so the mutations
    land on the same Section/Subsection instances everything else in that
    request - the export template, get_policy_language_export_summary -
    will go on to read via nofo.sections.all() / section.subsections.all().
    """
    candidate_slots = get_candidate_slots()
    for section in nofo.sections.all():
        tag_section(
            section.name,
            section.subsections.all(),
            candidate_slots,
            require_parent=nofo.introductory_page_family == "legacy",
        )


def get_missing_required_slots(nofo):
    """
    Required slots with no matching subsection anywhere in this NOFO. This is
    a Nofo-level fact, not a per-Subsection one - deliberately not stored on
    Subsection.policy_language_status (see that field's help_text).

    Reads policy_language_slot_id off nofo.sections.all()/
    section.subsections.all() (bare .all(), no extra filtering) rather than
    a fresh values_list() query, so that when refresh_policy_language_tags()
    has already mutated those same prefetched instances in memory, this
    picks up the refreshed values instead of silently re-querying stale
    ones from the database. Called without a prior refresh (e.g. some
    future non-export use), it degrades gracefully to whatever's currently
    stored - still correct, just only as fresh as the last import.
    """
    matched_slot_ids = {
        subsection.policy_language_slot_id
        for section in nofo.sections.all()
        for subsection in section.subsections.all()
    }
    matched_slot_ids.discard(None)

    missing = []
    for slot in PolicyLanguageSlot.objects.filter(is_current=True, required=True):
        if slot.id not in matched_slot_ids:
            missing.append(slot)
    return missing


def can_omit_policy_language(subsection):
    """Recognition of a fragment never authorizes removing surrounding text."""
    if subsection.policy_language_status != "intact":
        return False
    slot = subsection.policy_language_slot
    if not slot or slot.match_scope != "whole_subsection":
        return False
    text = _subsection_plain_text(subsection.body)
    return any(
        not PLACEHOLDER_PATTERN.search(v.canonical_text)
        and _variant_matches(v.canonical_text, text, slot.match_scope)
        for v in slot.variants.all()
    )


def get_policy_language_export_summary(nofo):
    """
    Nofo-level rollup for the clearance export's page-1 summary: how many
    subsections were stripped as intact, which ones are flagged for review
    (so the summary can point straight at them), and which required slots
    have no matching subsection anywhere in this NOFO.

    Reads status/slot straight off each subsection instance rather than
    re-querying - see get_missing_required_slots for why that matters once
    refresh_policy_language_tags() has been called first. Sorted in Python
    (not via .order_by()) for the same reason: an .order_by() call builds a
    different queryset than the plain .all() a prior prefetch was primed
    with, so it would silently bypass that cache and re-fetch stale rows
    from the database instead of reading the refreshed ones.
    """
    stripped_count = 0
    flagged = []
    sections = sorted(nofo.sections.all(), key=lambda s: s.order or 0)
    for section in sections:
        subsections = sorted(section.subsections.all(), key=lambda s: s.order or 0)
        for subsection in subsections:
            status = subsection.policy_language_status
            if can_omit_policy_language(subsection):
                stripped_count += 1
            elif status in (
                "may_be_altered",
                "matches_prior_version",
                "possible_rename",
            ):
                flagged.append(subsection)

    return {
        "stripped_count": stripped_count,
        "flagged": flagged,
        "missing_slots": get_missing_required_slots(nofo),
    }

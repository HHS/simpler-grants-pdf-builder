"""Validate and materialize explicitly supported design handoffs."""

import hashlib
import json
import re
from html.parser import HTMLParser
from urllib.parse import urlsplit

from bs4 import BeautifulSoup
from django.core.exceptions import ValidationError
from django.core.serializers.json import DjangoJSONEncoder
from django.db import transaction
from martor.utils import markdownify

from . import design_cover_asset as pilot_cover
from . import design_layout_stylesheet as stylesheet
from .design_candidate import DesignRequestError
from .design_table_border import CSS_RULE
from .forms import NofoThemeOptionsForm
from .introductory_page import INTRO_ANCHOR
from .models import DesignHandoffReceipt, Nofo, Section, Subsection
from .nofo import _build_document
from .templatetags.utils import POINTS_COLUMN_CLASS

MAX_BYTES = 256 * 1024
HEX_DIGEST = re.compile(r"[0-9a-f]{64}")
HTML_ID = re.compile(r"[a-zA-Z0-9_-]+")
NOFO_FIELDS = {
    "title",
    "short_name",
    "number",
    "opdiv",
    "agency",
    "tagline",
    "application_deadline",
    "assistance_listing_number",
    "theme",
    "cover",
    "icon_style",
    "subagency",
    "subagency2",
    "author",
    "subject",
    "keywords",
    "inline_css",
    "before_you_begin",
    "pdf_contents_layout",
}
SECTION_FIELDS = {
    "name",
    "order",
    "html_id",
    "has_section_page",
    "html_class",
    "subsections",
}
SUBSECTION_FIELDS = {
    "name",
    "order",
    "html_id",
    "tag",
    "body",
    "callout_box",
    "callout_style",
    "html_class",
}
INTRO_FIELDS = {"introductory_content_mode", "introductory_page_family"}
V2 = 2
ASSET_VERSION = 3
STYLESHEET_VERSION = 4
# Only the header annotations emitted by the existing Word table converter.
TABLE_WIDTH_MARKER = re.compile(
    rf"\{{: \.(?:w-(?:15|20|25|33|40|45)|{re.escape(POINTS_COLUMN_CLASS)}) \}}(?=\s*\|)"
)
TABLE_DIVIDER_CELL = re.compile(r":?-{3,}:?")
TABLE_WIDTH_CLASS = re.compile(r"w-(?:15|20|25|33|40|45)")
LIST_NUMBER = re.compile(r"-?[0-9]{1,9}")
CELL_SPAN = re.compile(r"[1-9][0-9]{0,2}")
RICH_ROOTS = {"ol", "ul", "table"}
INLINE = {"a", "b", "br", "del", "em", "i", "strong", "sub", "sup", "u"}
RICH_CHILDREN = {
    "ol": {"li"},
    "ul": {"li"},
    "li": INLINE | {"p", "ol", "ul"},
    "table": {"caption", "thead", "tbody", "tfoot", "tr"},
    "thead": {"tr"},
    "tbody": {"tr"},
    "tfoot": {"tr"},
    "tr": {"th", "td"},
    "th": INLINE | {"p", "ol", "ul"},
    "td": INLINE | {"p", "ol", "ul"},
    "caption": INLINE,
    "p": INLINE,
    **{tag: INLINE - ({"a"} if tag == "a" else set()) for tag in INLINE},
}


class HandoffValidationError(ValidationError):
    """A fixed handoff diagnostic safe to report without source content."""


def _error(message):
    # Use only fixed messages here. Keep exceptions that can include user
    # input as plain ValidationError, not launcher-visible diagnostics.
    raise HandoffValidationError(message)


def digest(value):
    encoded = json.dumps(
        value, sort_keys=True, separators=(",", ":"), cls=DjangoJSONEncoder
    )
    return hashlib.sha256(encoded.encode()).hexdigest()


def _unique_pairs(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        _error("The JSON file contains repeated fields.")
    return obj


def read_upload(upload):
    if (
        not upload
        or upload.size > MAX_BYTES
        or not upload.name.lower().endswith(".json")
    ):
        _error("Choose one JSON handoff file no larger than 256 KB.")
    try:
        return json.loads(
            upload.read(MAX_BYTES + 1).decode("utf-8"), object_pairs_hook=_unique_pairs
        )
    except (ValueError, RecursionError):
        _error("The handoff file must contain valid UTF-8 JSON.")


def _shape(data, allowed, required):
    if not isinstance(data, dict) or data.keys() - allowed or required - data.keys():
        _error("The handoff contains missing or unsupported fields.")


def _text(data):
    if any(type(value) is not str or "\x00" in value for value in data.values()):
        _error("Document and design fields must be text.")
    try:
        for value in data.values():
            value.encode("utf-8")
    except UnicodeEncodeError:
        _error("The handoff contains invalid Unicode text.")


def _table_header_width_markers_removed(value):
    lines = value.splitlines()
    for index, divider in enumerate(lines[1:]):
        header = lines[index].strip()
        divider = divider.strip()
        if not (
            header.startswith("|")
            and header.endswith("|")
            and divider.startswith("|")
            and divider.endswith("|")
        ):
            continue
        cells = divider[1:-1].split("|")
        if all(TABLE_DIVIDER_CELL.fullmatch(cell.strip()) for cell in cells):
            lines[index] = TABLE_WIDTH_MARKER.sub("", lines[index])
    return "\n".join(lines)


def _check_link(href, targets):
    if href.startswith("#") and href[1:] in targets:
        return
    try:
        url = urlsplit(href)
    except ValueError:
        _error("The handoff contains an invalid link.")
    if (url.scheme in {"https", "http"} and url.netloc) or (
        url.scheme == "mailto" and url.path
    ):
        return
    _error("The handoff contains an unsupported or unresolved link.")


class _HandoffHTML(HTMLParser):
    """Check the limited raw list/table markup before Markdown renders it."""

    def __init__(self, targets, *, allow_rich_content):
        super().__init__()
        self.targets = targets
        self.roots = RICH_ROOTS if allow_rich_content else set()
        self.stack = []

    @staticmethod
    def _unsupported(*_):
        _error(
            "The handoff contains unsupported HTML outside its list and table format."
        )

    handle_comment = handle_decl = handle_pi = unknown_decl = _unsupported

    def handle_starttag(self, tag, attrs):
        allowed = RICH_CHILDREN[self.stack[-1]] if self.stack else self.roots
        if tag not in allowed or (tag == "a" and "a" in self.stack):
            self._unsupported()
        seen = set()
        for name, value in attrs:
            if name in seen:
                self._unsupported()
            seen.add(name)
            if tag == "ol" and name == "reversed" and value in (None, "", "reversed"):
                continue
            if value is None:
                self._unsupported()
            if tag == "ol" and name == "type" and value in {"1", "a", "A", "i", "I"}:
                continue
            if tag == "ol" and name == "start" and LIST_NUMBER.fullmatch(value):
                continue
            if (
                tag in {"td", "th"}
                and name in {"colspan", "rowspan"}
                and CELL_SPAN.fullmatch(value)
            ):
                continue
            if (
                tag == "th"
                and name == "scope"
                and value in {"row", "col", "rowgroup", "colgroup"}
            ):
                continue
            if tag == "th" and name == "class" and TABLE_WIDTH_CLASS.fullmatch(value):
                continue
            if tag == "a" and name == "href":
                _check_link(value, self.targets)
                continue
            self._unsupported()
        if tag == "a" and "href" not in seen:
            self._unsupported()
        if tag != "br":
            self.stack.append(tag)

    def handle_startendtag(self, tag, attrs):
        if tag != "br":
            self._unsupported()
        self.handle_starttag(tag, attrs)

    def handle_endtag(self, tag):
        if not self.stack or self.stack.pop() != tag:
            self._unsupported()

    def handle_data(self, data):
        if (
            self.stack
            and self.stack[-1] in {"ol", "ul", "table", "thead", "tbody", "tfoot", "tr"}
            and data.strip()
        ):
            self._unsupported()

    def close(self):
        super().close()
        if self.stack:
            self._unsupported()


def _check_markdown(value, targets, *, allow_rich_content=False):
    inspected = (
        _table_header_width_markers_removed(value) if allow_rich_content else value
    )
    if "{" in inspected or "}" in inspected:
        _error(
            "Handoff content cannot contain template or unsupported Markdown attributes."
        )
    parser = _HandoffHTML(targets, allow_rich_content=allow_rich_content)
    parser.feed(inspected)
    parser.close()
    soup = BeautifulSoup(markdownify(value), "html.parser")
    if soup.find("img"):
        _error("The first handoff format does not support images.")
    for link in soup.find_all("a"):
        _check_link(link.get("href", ""), targets)


def validate(package, user, *, allow_cover_asset=False, allow_stylesheet=False):
    _shape(
        package,
        {"version", "source_revision", "nofo", "cover_asset", "layout_stylesheet"},
        {"version", "source_revision", "nofo"},
    )
    revision = package["source_revision"]
    version = package["version"]
    if type(version) is not int or version not in {
        1,
        V2,
        ASSET_VERSION,
        STYLESHEET_VERSION,
    }:
        _error("This handoff version is not supported.")
    with_asset = version == ASSET_VERSION
    with_stylesheet = version == STYLESHEET_VERSION
    if with_stylesheet:
        if not allow_stylesheet or "layout_stylesheet" not in package:
            _error("A layout stylesheet requires a signed handoff.")
    elif "layout_stylesheet" in package:
        _error("This handoff version does not support a layout stylesheet.")
    if with_asset:
        if not allow_cover_asset or not pilot_cover.profile_allows(
            "issuer", "receiver"
        ):
            _error("Cover assets require a sealed handoff in the isolated local pilot.")
        pilot_cover.verify_selection(package.get("cover_asset"))
    elif "cover_asset" in package:
        _error("This handoff version does not support a cover image.")
    # These versions extend the V2 document with separately verified presentation.
    if with_asset or with_stylesheet:
        version = V2
    if not isinstance(revision, str) or not HEX_DIGEST.fullmatch(revision):
        _error("The handoff needs a valid source revision.")
    document = package["nofo"]
    intro_fields = INTRO_FIELDS if version == V2 else set()
    _shape(
        document,
        NOFO_FIELDS | {"sections"} | intro_fields,
        {
            "title",
            "number",
            "opdiv",
            "assistance_listing_number",
            "theme",
            "cover",
            "sections",
        }
        | intro_fields,
    )
    fields = {key: value for key, value in document.items() if key != "sections"}
    _text(fields)
    mode = fields.get("introductory_content_mode", "generated")
    family = fields.get("introductory_page_family", "")
    if mode == "imported" and family != "get_started":
        _error("An editable introduction requires the Before you get started format.")
    css = fields.get("inline_css", "")
    if with_stylesheet:
        # Keep uploaded CSS away from model and form validation until checked.
        fields.pop("inline_css", None)
    if with_asset and css:
        _error("The local cover-asset handoff does not support custom CSS.")
    if (
        not with_stylesheet
        and css
        and (len(css) > 2000 or not CSS_RULE.fullmatch(css.strip()))
    ):
        _error(
            "Only a scoped table top-border rule is supported for custom CSS in this pilot."
        )
    if with_asset and fields["cover"] != pilot_cover.IMAGE:
        _error("The bundled cover asset requires the standard image cover.")
    if not with_asset and fields["cover"] != pilot_cover.TEXT:
        _error("This pilot supports text-only covers.")
    if with_asset:
        fields.update(
            cover_image=pilot_cover.MARKER,
            cover_image_alt_text=package["cover_asset"]["alt_text"],
        )
    listing = fields["assistance_listing_number"]
    if listing and not re.fullmatch(r"[0-9]{2}\.[0-9]{3}", listing):
        _error("Enter the Assistance Listing number in the form 93.123.")
    nofo = Nofo(group=user.group, **fields)
    choices = NofoThemeOptionsForm(
        data={
            "theme": nofo.theme,
            "cover": nofo.cover,
            "icon_style": nofo.icon_style,
            "pdf_contents_layout": nofo.pdf_contents_layout,
        },
        instance=nofo,
        user=user,
        # An omitted choice already uses the model default. Don't read its
        # runtime flag unless the file actually asks for a layout.
        include_contents_layout="pdf_contents_layout" in fields,
    )
    if not choices.is_valid():
        _error(
            "The theme, cover, icons, or contents layout is not available to your group."
        )
    if "pdf_contents_layout" in fields and "pdf_contents_layout" not in choices.fields:
        _error("This draft does not support choosing its contents layout.")
    if not with_stylesheet:
        nofo.full_clean()
    sections = document["sections"]
    if not isinstance(sections, list) or not 1 <= len(sections) <= 32:
        _error("Include between one and 32 sections.")
    names, ids, section_orders, bodies = set(), set(), set(), []
    intro_count = 0

    def check_row(row, excluded, order_set):
        _text({key: value for key, value in row.items() if key not in excluded})
        if (
            type(row["order"]) is not int
            or not 0 <= row["order"] <= 10000
            or row["order"] in order_set
        ):
            _error("Each item needs a unique order within its parent.")
        order_set.add(row["order"])
        if not HTML_ID.fullmatch(row["html_id"]) or row["html_id"] in ids:
            _error("Each section and subsection needs a unique, simple anchor.")
        ids.add(row["html_id"])

    for section in sections:
        _shape(
            section,
            SECTION_FIELDS | ({"role"} if version == V2 else set()),
            SECTION_FIELDS - {"html_class"},
        )
        check_row(section, {"order", "has_section_page", "subsections"}, section_orders)
        if type(section["has_section_page"]) is not bool or section["name"] in names:
            _error("Each section needs a unique name and a section page setting.")
        names.add(section["name"])
        if section.get("html_class", "") not in {"", "section--tables-full-width"}:
            _error("The handoff contains an unsupported section style.")
        role = section.get("role", "")
        if role == "introduction":
            intro_count += 1
            if (
                section["name"] != "Before you get started"
                or section["order"] != 0
                or section["html_id"] != INTRO_ANCHOR
                or section["has_section_page"]
            ):
                _error(
                    "The editable introduction must precede Step 1 without a section page."
                )
        elif version == V2 and (role or section["html_id"] == INTRO_ANCHOR):
            _error(
                "The handoff contains an unsupported section role or introduction anchor."
            )
        section_model = Section(
            nofo=nofo, **{k: v for k, v in section.items() if k != "subsections"}
        )
        section_model.full_clean(exclude=["nofo"])
        subs = section["subsections"]
        if not isinstance(subs, list) or len(subs) > 64:
            _error("Each section can contain up to 64 subsections.")
        sub_orders = set()
        for sub in subs:
            _shape(
                sub,
                SUBSECTION_FIELDS,
                SUBSECTION_FIELDS - {"html_class", "callout_style"},
            )
            check_row(sub, {"order", "callout_box"}, sub_orders)
            if type(sub["callout_box"]) is not bool or sub.get(
                "html_class", ""
            ) not in {"", "page-break-before"}:
                _error("The handoff contains an unsupported subsection style.")
            if sub["tag"] not in {"", "h2", "h3", "h4", "h5", "h6"}:
                _error("The handoff contains an unsupported heading level.")
            sub_model = Subsection(section=section_model, **sub)
            sub_model.full_clean(exclude=["section"])
            if sub_model.callout_box != sub["callout_box"]:
                _error("The handoff contains conflicting callout settings.")
            bodies.append(sub["body"])
    if intro_count != int(mode == "imported"):
        _error(
            "The handoff must include exactly one editable introduction when that mode is selected."
        )
    if with_stylesheet:
        roots = stylesheet.roots(
            item["html_id"] for item in sections if item.get("role") != "introduction"
        )
        # Do not permit a target that collides with a subsection's rendered ID.
        roots.difference_update(
            sub["html_id"] for s in sections for sub in s["subsections"]
        )
        try:
            compiled = stylesheet.compile_rules(
                package["layout_stylesheet"], allowed_roots=roots
            )
        except DesignRequestError as exc:
            raise ValidationError(str(exc)) from None
        if css != compiled:
            _error("The layout stylesheet does not match its validated rules.")
        nofo.inline_css = compiled
        nofo.full_clean()
    targets = ids | {f"section--{item['html_id']}" for item in sections}
    if mode == "imported":
        targets.add(f"{INTRO_ANCHOR}--heading")
    for body in bodies:
        _check_markdown(body, targets, allow_rich_content=version == V2)
    _check_markdown(fields.get("tagline", ""), targets)
    return nofo, sections


@transaction.atomic
def confirm(package, user, *, seal_id=None, artifact_digest=None):
    nofo, sections = validate(
        package,
        user,
        allow_cover_asset=bool(seal_id) and pilot_cover.profile_allows("receiver"),
        allow_stylesheet=bool(seal_id),
    )
    fingerprint = artifact_digest if seal_id else digest(package)
    lookup = (
        {"seal_id": seal_id}
        if seal_id
        else {
            "destination_group": user.group,
            "digest": fingerprint,
        }
    )
    receipt, created = DesignHandoffReceipt.objects.get_or_create(
        **lookup,
        defaults={
            "destination_group": user.group,
            "digest": fingerprint,
            "source_revision": package["source_revision"],
            "confirmed_by": user,
        },
    )
    if not created:
        if (
            receipt.digest != fingerprint
            or receipt.destination_group != user.group
            or not receipt.nofo
            or receipt.nofo.archived
            or receipt.nofo.group != user.group
        ):
            _error(
                "This handoff was already imported, but its draft is no longer available here."
            )
        return receipt.nofo
    nofo.save()
    _build_document(nofo, sections, Section, Subsection)
    # Read back every supported incoming field; no silent conversion or truncation.
    persisted = Nofo.objects.get(pk=nofo.pk)
    if package["version"] == ASSET_VERSION:
        pilot_cover.verify_selection(package["cover_asset"])
        if (
            persisted.cover_image != pilot_cover.MARKER
            or persisted.cover_image_alt_text != package["cover_asset"]["alt_text"]
        ):
            _error(
                "Builder could not preserve the accepted cover image. No draft was saved."
            )
    expected = package["nofo"]
    for field, value in expected.items():
        if field != "sections" and getattr(persisted, field) != value:
            _error("Builder could not preserve a document field. No draft was saved.")
    stored_sections = list(persisted.sections.order_by("order"))
    if len(stored_sections) != len(sections):
        _error("Builder could not preserve the section structure. No draft was saved.")
    for incoming, stored in zip(
        sorted(sections, key=lambda row: row["order"]), stored_sections
    ):
        if any(
            getattr(stored, key) != value
            for key, value in incoming.items()
            if key != "subsections"
        ):
            _error("Builder could not preserve a section field. No draft was saved.")
        expected_subs = sorted(incoming["subsections"], key=lambda row: row["order"])
        stored_subs = list(stored.subsections.order_by("order"))
        if len(expected_subs) != len(stored_subs) or any(
            getattr(sub, key) != value
            for row, sub in zip(expected_subs, stored_subs)
            for key, value in row.items()
        ):
            _error("Builder could not preserve a subsection field. No draft was saved.")
    receipt.nofo = persisted
    receipt.save(update_fields=["nofo"])
    return persisted

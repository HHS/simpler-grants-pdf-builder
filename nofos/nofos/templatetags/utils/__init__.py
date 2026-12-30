import re
from typing import NamedTuple

from bs4 import BeautifulSoup, NavigableString

# Word document bookmarks (internal links) are truncated to 40 characters
DOCX_MAX_BOOKMARK_LEN = 40
# Pattern: "<digits>--..."
DOCX_SAFE_ID_PATTERN = re.compile(r"^\d+--")  # id form, no leading '#'


# HTML tables


def _add_class_if_not_exists_to_tag(element, classname, tag_name):
    """
    Adds the given class to the element if it does not already exist.
    Checks if the classname exists in the element's "class" attribute
    and adds it if missing. Also checks if tag_name matches the element's name.
    """
    if classname not in element.get("class", []):
        if tag_name and element.name == tag_name:
            element["class"] = element.get("class", []) + [classname]


def _add_class_if_not_exists_to_tags(element, classname, tag_names):
    """
    Adds the given class to the element if it does not already exist.
    Checks if the classname exists in the element's "class" attribute
    and adds it if missing. Also checks if tag_name matches the element's name.
    """
    for tag_name in tag_names.split("|"):
        _add_class_if_not_exists_to_tag(element, classname, tag_name)


def add_caption_to_table(table):
    """
    Adds a caption to a BeautifulSoup table element.

    Searches previous sibling elements for a paragraph starting with "table: ",
    extracts it and inserts it as a <caption> element inside the table.
    If a caption is added, it also adds a class to the table.

    Args:
        table: A BeautifulSoup table element
    """
    caption = None
    # we want to look for paragraphs that start with "table: "
    caption_text = "table: "

    for s in table.previous_siblings:
        if s.name and s.name != "table" and len(s.text):
            if s.text.lower().startswith(caption_text):
                s.string = s.text  # strip spans
                caption = s.extract()  # remove element from the tree
            break

    if caption:
        caption.name = "caption"  # reassign tag to <caption>
        table.insert(0, caption)
        _add_class_if_not_exists_to_tag(table, "table--with-caption", "table")


def add_class_to_list(html_list):
    # Get the last list item
    final_list_item = html_list.find_all("li")[-1] if html_list.find_all("li") else None
    if final_list_item:
        # Check if the text length is less than 85 characters
        if len(final_list_item.get_text(strip=True)) < 85:
            # Add the classname
            _add_class_if_not_exists_to_tag(
                final_list_item, "avoid-page-break-before", "li"
            )


def add_class_to_nofo_title(nofo_title):
    if len(nofo_title) > 225:
        return "nofo--cover-page--title--h1--very-very-smol"

    if len(nofo_title) > 165:
        return "nofo--cover-page--title--h1--very-smol"

    if len(nofo_title) > 110:
        return "nofo--cover-page--title--h1--smaller"

    return "nofo--cover-page--title--h1--normal"


def _get_total_word_count(table_cells):
    word_count = 0

    for cell in table_cells:
        cell_text = cell.get_text()
        # Split the text into words based on whitespace and count them
        words = cell_text.split()
        word_count += len(words)

    return word_count


def add_class_to_table(table):
    """
    Adds a size class to a BeautifulSoup table based on column and row count.

    First, checks for content of table headings:
    - "table--large": th found with "Recommended For"
    - "table--criterion": th found with "Criterion"

    Next, look at columns and word count:
    - "table--small": fewer than 4 columns and no words
    - "table--large": total word count exceeds 120 words
    - "table--small" for 2 columns or less
    - "table--large" for 3 columns or more
    """

    def _get_table_class(num_cols):
        if num_cols >= 3:
            return "table--large"

        return "table--small"

    rows = table.find_all("tr")
    if rows:
        cols = rows[0].find_all("th") + rows[0].find_all("td")

        if table.find("th", string="Recommended For"):
            return "table--large"

        if table.find("th", string="Criterion"):
            return "table--criterion"

        word_count = _get_total_word_count(table.find_all("td"))

        if word_count == 0 and len(cols) < 4:
            return "table--small"
        elif word_count > 120:
            return "table--large"

        return _get_table_class(len(cols))

    return "table--invalid"


def add_class_to_table_rows(table_row):
    """
    Adds a size class to a BeautifulSoup table cell based on if the row is empty.
    """

    word_count = _get_total_word_count(table_row.find_all(["td", "th"]))

    if word_count == 0:
        return "table-row--empty"


# "Point value", "Points", "Points value", "Maximum points", "Points possible", etc.
POINTS_COLUMN_HEADER_PATTERN = re.compile(
    r"^(max(imum)?\s+)?points?(\s+(value|values|possible|available))?$"
)
# "10 points", "5", "0–10 points", "Up to 5 points", "3 pts", etc.
POINTS_COLUMN_CELL_PATTERN = re.compile(
    r"^(up to\s+)?\d+(\s*[-–—]\s*\d+)?(\s*(points?|pts\.?))?$"
)
POINTS_COLUMN_CLASS = "col--points"
# Added by users to a points column header to keep it wrapping normally
POINTS_COLUMN_OPT_OUT_CLASS = "col--wrap"


def _normalize_points_cell_text(cell):
    text = cell.get_text(" ", strip=True).lower()
    text = re.sub(r"[*:]", "", text)
    return re.sub(r"\s+", " ", text).strip()


def _get_points_table_rows(table):
    """
    Returns a table's rows as lists of cells, or None if the columns can't be
    lined up reliably (colspan/rowspan cells, or rows with different lengths).
    Rows of nested tables are ignored.
    """
    rows = [
        row.find_all(["th", "td"], recursive=False)
        for row in table.find_all("tr")
        if row.find_parent("table") is table
    ]
    if len(rows) < 2:
        return None

    for cells in rows:
        for cell in cells:
            if cell.get("colspan", "1") != "1" or cell.get("rowspan", "1") != "1":
                return None

    if any(len(cells) != len(rows[0]) for cells in rows[1:]):
        return None

    return rows


def is_points_cell_text(cell):
    return bool(POINTS_COLUMN_CELL_PATTERN.match(_normalize_points_cell_text(cell)))


def get_points_column_indexes(table):
    """
    Returns the indexes of a table's points columns. Used on import.

    A column is a points column when:
    - its header cell (first row) reads like "Point value", "Points", "Maximum points", etc.
    - every non-empty body cell is short and point-like: "10 points", "5", "0–10 points", "Up to 5 points"

    Tables with colspan or rowspan cells are skipped, since columns can't be lined up reliably.
    """
    rows = _get_points_table_rows(table)
    if not rows:
        return []

    indexes = []
    for index, header_cell in enumerate(rows[0]):
        if not _is_points_header(header_cell):
            continue

        column_cells = [cells[index] for cells in rows[1:]]
        non_empty_cells = [
            cell for cell in column_cells if _normalize_points_cell_text(cell)
        ]
        if non_empty_cells and all(is_points_cell_text(c) for c in non_empty_cells):
            indexes.append(index)

    return indexes


def _is_points_header(cell):
    return bool(POINTS_COLUMN_HEADER_PATTERN.match(_normalize_points_cell_text(cell)))


def add_class_to_points_columns(table):
    """
    Styles points columns when rendering, so cells like "10 points" stay on one line.

    A column is styled when its header either:
    - has the "col--points" class written on import (eg, "| Point value {: .col--points } |"), or
    - reads like "Point value", "Points", "Maximum points", etc. This covers NOFOs
      imported before the marker existed, and tables pasted into the editor.

    We copy "col--points" to the header and the column's non-empty body cells, and
    the CSS shrinks the column to fit and keeps body cells on one line.

    Users control this in the Markdown editor:
    - add "{: .col--wrap }" to the header to keep the column wrapping normally
    - add a width class (eg, "{: .w-25 }") to set a width instead; the width class wins

    The column wraps normally (no class) when a body cell holds longer text, so
    nowrap can't push a table past the page edge, or when the table has
    colspan/rowspan cells. Unmarked columns also need at least one point value.
    """

    def _remove_points_class(cell):
        classes = [c for c in cell.get("class", []) if c != POINTS_COLUMN_CLASS]
        if classes:
            cell["class"] = classes
        elif cell.has_attr("class"):
            del cell["class"]

    rows = [row for row in table.find_all("tr") if row.find_parent("table") is table]
    if not rows:
        return

    header_cells = rows[0].find_all(["th", "td"], recursive=False)
    points_headers = []
    for index, cell in enumerate(header_cells):
        classes = cell.get("class", [])
        is_marked = POINTS_COLUMN_CLASS in classes
        if is_marked or (
            POINTS_COLUMN_OPT_OUT_CLASS not in classes and _is_points_header(cell)
        ):
            points_headers.append((index, cell, is_marked))
    if not points_headers:
        return

    rows = _get_points_table_rows(table)

    for index, header_cell, is_marked in points_headers:
        header_classes = header_cell.get("class", [])
        if (
            not rows
            or POINTS_COLUMN_OPT_OUT_CLASS in header_classes
            or any(c.startswith("w-") for c in header_classes)
        ):
            # the user's choice wins, and we can't line up columns with spans
            _remove_points_class(header_cell)
            continue

        column_cells = [cells[index] for cells in rows[1:]]
        non_empty_cells = [
            cell for cell in column_cells if _normalize_points_cell_text(cell)
        ]
        if not all(is_points_cell_text(cell) for cell in non_empty_cells) or (
            not is_marked and not non_empty_cells
        ):
            _remove_points_class(header_cell)
            continue

        _add_class_if_not_exists_to_tags(header_cell, POINTS_COLUMN_CLASS, "th|td")
        for cell in non_empty_cells:
            _add_class_if_not_exists_to_tags(cell, POINTS_COLUMN_CLASS, "th|td")


def convert_paragraph_to_searchable_hr(p):
    def _create_hr_and_span(hr_class, span_text):
        hr_html = '<hr class="{} page-break--hr">'.format(hr_class)
        span_html = '<span class="page-break--hr--text">{}</span>'.format(span_text)
        return BeautifulSoup(hr_html, "html.parser"), BeautifulSoup(
            span_html, "html.parser"
        )

    if p.name == "p" and p.string in [
        "page-break",
        "page-break-before",
        "page-break-after",
        "column-break-before",
        "column-break-after",
    ]:
        # Change the tag name from 'p' to 'div'
        p.name = "div"

        if p.string == "page-break" or p.string == "page-break-before":
            p["class"] = "page-break--hr--container"
            hr, span = _create_hr_and_span("page-break-before", "[ ↓ page-break ↓ ]")

        if p.string == "page-break-after":
            p["class"] = "page-break--hr--container"
            hr, span = _create_hr_and_span("page-break-after", "[ ↓ page-break ↓ ]")

        if p.string == "column-break-before":
            p["class"] = "page-break--hr--container"
            hr, span = _create_hr_and_span(
                "column-break-before", "[ ← column-break-before ← ]"
            )

        if p.string == "column-break-after":
            p["class"] = "page-break--hr--container"
            hr, span = _create_hr_and_span(
                "column-break-after", "[ → column-break-after → ]"
            )

        p.clear()
        p.append(hr)
        p.append(span)


def find_elements_with_character(element, container, character="~"):
    # Recursively searches the element and its children for any strings containing the given character.
    # Any elements containing the character are added to the given container.
    # Parameters:
    #   element: The element to search through
    #   container: The list to add any found elements to
    #   character: The character to search for in strings
    if isinstance(element, NavigableString):
        if character in element:
            container.append(element.parent)
    else:
        for child in element.children:
            find_elements_with_character(child, container, character)


def filter_breadcrumb_sections(sections):
    """
    Filters a list of section objects to include only those whose names
    start with specific keywords: "step", "contacts", or "learn" (case-insensitive).
    """
    return [
        section
        for section in sections
        if section.name.lower().startswith(("step", "contacts", "learn"))
    ]


def get_breadcrumb_text(section_name):
    """
    Maps a section name to its corresponding breadcrumb link text.

    This function uses a predefined mapping to convert longer section names
    into concise breadcrumb link text. If no match is found, it returns a default
    placeholder ("⚠️ TODO ⚠️").

    Notes:
        - The mapping is case-insensitive.
        - Partial matches are used, so "Get Ready to Apply" will match "ready".
    """
    breadcrumb_text_map = {
        "review the opportunity": "Review",
        "review the funding opportunity": "Review",
        "ready": "Get Ready",
        "write your application": "Write",
        "understand review": "Understand",
        "prepare your application": "Prepare",
        "build your application": "Build",
        "learn about review": "Learn",
        "submit": "Submit",
        "learn what happens": "Award",
        "contacts": "Contacts",
    }

    # Find a match in name_map
    for key, value in breadcrumb_text_map.items():
        if key in section_name.lower():
            return value

    # Default case
    return "⚠️ TODO ⚠️"


def get_parent_td(element):
    """
    Gets the parent <td> element for a given element, which may include itself.

    Traverses up the element's parents looking for a <td> tag.
    Returns the first parent <td> found, or False if none exists.
    """
    if element.name == "td":
        return element

    for parent in element.parents:
        if parent.name == "td":
            return parent

    return False


# Footnotes


def is_footnote_ref(a_tag):
    """
    Checks if the given a_tag is a footnote reference link
    by verifying it matches the expected footnote link format: eg, "[1]" or "[10]", or "↑"
    """
    text = a_tag.get_text().strip()
    if text == "↑":
        return True

    return (
        len(text) >= 3  # at least 3 characters
        and text.startswith("[")
        and text.endswith("]")
        and text[1:-1].isdigit()
    )


def get_footnote_type(a_tag):
    href = a_tag.get("href", "").strip()

    # HTML
    # Inline footnote links look like "<a href="#ref10">[10]</a>"
    # Endnote footnote links look like "<a href="#ftnt_ref10">[10]</a>"
    if href.startswith("#ref") or href.startswith("#ftnt"):
        return "html"

    # DOCX
    # Inline FOOTNOTE links look like "<a href="#footnote-1">[2]</a>"
    # Bottom-of-doc FOOTNOTE links look like "<a href="#footnote-ref-1">↑</a>"

    # Inline ENDNOTE links look like "<a href="#endnote-2" id="endnote-ref-2">[1]</a>"
    # Bottom-of-doc ENDNOTE links look like "<a href="#endnote-ref-2">↑</a>"
    if href.startswith(("#footnote", "#endnote")):
        return "docx"

    return None


def format_footnote_ref_html(a_tag):
    """
    Formats a footnote reference link tag to have the expected ID and href attributes
    based on whether it is an endnote or inline footnote reference.

    Inline footnote links look like "<a href="#ref10">[10]</a>"
    Endnote footnote links look like "<a href="#ftnt_ref10">[10]</a>"
    """
    footnote_text = a_tag.get_text().strip()
    footnote_number = footnote_text[1:-1]
    footnote_href = a_tag.get("href").strip()

    a_tag.string = footnote_text

    # these are the endnotes references
    if footnote_href.startswith("#ftnt_"):
        a_tag["id"] = "ftnt{}".format(footnote_number)

    # these are in the body of the document
    else:
        a_tag["id"] = "ftnt_ref{}".format(footnote_number)
        a_tag["href"] = "#ftnt{}".format(footnote_number)


def is_application_due_date_callout(subsection):
    return (
        subsection.callout_box
        and " ".join((subsection.name or "").split()).casefold()
        == "application due date"
    )


HELP_CONTACTS_CALLOUT = re.compile(
    r"^need (?:any )?help\? (?:please )?(?:see|visit|go to|refer to) "
    r"(?:the )?contacts? and support(?= (?:section|for)\b|[.!?,;:]|$)",
    re.IGNORECASE,
)


# Older NOFOs can have a title, plain text, or incomplete Markdown and no link.
LEGACY_QUESTIONS = (
    "Questions?",
    "Have questions?",
    "**Have questions?",
    "**Have** **questions?**",
)


class ContactCallout(NamedTuple):
    floating: bool
    icon: bool
    heading: str = ""
    body: str = ""


def classify_contact_callout(markdown_body, name="", sidebar=True, rendered_body=None):
    """Share the placement and presentation rules without changing stored content."""
    legacy = not name and markdown_body.strip().startswith(LEGACY_QUESTIONS)
    if rendered_body is None:
        # Placement only. Skip Markdown conversion for unrelated sidebar boxes.
        if name or legacy or "?" not in markdown_body:
            return ContactCallout(legacy, False)
        from martor.templatetags.martortags import safe_markdown

        rendered_body = safe_markdown(markdown_body)

    soup = BeautifulSoup(rendered_body, "html.parser")
    paragraph = soup.find()
    text = ""
    if paragraph and paragraph.name == "p":
        text = " ".join(paragraph.get_text().split())
        lead = next((node for node in paragraph.contents if str(node).strip()), None)
        if (
            sidebar
            and not name
            and getattr(lead, "name", None) in ("strong", "b")
            and lead.get_text().strip().endswith("?")
            and not lead.find("a")
            and paragraph.find(
                "a", href=re.compile(r"^#(?:[0-9]+--)?contacts-and-support$", re.I)
            )
        ):
            heading = lead.get_text().strip()
            following = lead.next_sibling
            lead.extract()
            if getattr(following, "name", None) == "br":
                following.decompose()
            return ContactCallout(True, True, heading, str(soup))

    # Preserve icon-only treatment for legacy questions and inline help.
    icon = bool(
        re.search(r"\bquestions\?", markdown_body, re.I)
        or (not sidebar and HELP_CONTACTS_CALLOUT.match(text))
    )
    # Keep the original line break on bold legacy questions without a link.
    if sidebar and legacy and paragraph and paragraph.name == "p":
        strong = paragraph.find("strong")
        if strong and strong.get_text().strip().endswith("?"):
            strong.insert_after(soup.new_tag("br"))
            rendered_body = str(soup)
    return ContactCallout(legacy, icon, body=rendered_body)


def is_floating_callout_box(subsection):
    if not subsection.callout_box:
        return False
    # Note callouts always stay in the main text column (#1437).
    if getattr(subsection, "callout_style", "") == "note":
        return False
    # Imported deadline titles are canonical; accept ordinary case/spacing
    # edits too, without changing the legacy title/body matching below.
    if is_application_due_date_callout(subsection):
        return True
    titles = ("Key facts", "Key Facts", "Key dates", "Key Dates")
    if subsection.name:
        return subsection.name.strip() in titles + LEGACY_QUESTIONS
    return (
        subsection.body.strip().startswith(titles)
        or classify_contact_callout(subsection.body).floating
    )


def match_numbered_sublist(text):
    # Match patterns like:
    # - "1. "
    # - "8-15."
    # - "16 - 21."
    # - "22 through 25."
    # - "30 to 40. "
    # - "45—50. "
    pattern = r"^\d+(\s?(-|—|to|through)\s?\d+)?\.\s"

    # Check if the text matches any of the sublist numbering patterns
    return re.match(pattern, text)


def truncate_heading_ids(value):
    """
    Truncate a *bookmark/id name* to Word's max bookmark length,
    but only if it matches "<digits>--...".
    """
    if not value:
        return value

    value = str(value)

    # If it doesn't match the "digit--" convention, leave it alone
    if not DOCX_SAFE_ID_PATTERN.match(value):
        return value

    if len(value) <= DOCX_MAX_BOOKMARK_LEN:
        return value

    return value[:DOCX_MAX_BOOKMARK_LEN]


def truncate_anchor_links(html_string):
    """
    Truncate internal anchor href fragments to max_len characters (Word bookmark-safe),
    but ONLY for anchors that match "#<digits>--...".

    Example:
      #7--step-1-review-the-opportunity--eligibility
    becomes:
      #7--step-1-review-the-opportunity--eligib   (40 chars after '#')
    """
    if not html_string:
        return html_string

    soup = BeautifulSoup(html_string, "html.parser")

    for a in soup.find_all("a"):
        href = a.get("href")
        if not href or not isinstance(href, str):
            continue

        # Only internal fragment links
        if not href.startswith("#"):
            continue

        raw = href[1:]  # strip '#'
        a["href"] = "#" + truncate_heading_ids(raw)

    return str(soup)


def wrap_text_before_colon_in_strong(p, soup):
    # return early if we find an existing strong tag
    if p.find("strong"):
        return p

    def _first_colon_in_text_node(p):
        for node in p.contents:
            if isinstance(node, NavigableString) and ":" in node:
                return node
        return None

    # no colon in phrase
    if not ":" in p.get_text():
        return p

    # no colon in a text node
    first_text_with_colon = _first_colon_in_text_node(p)
    if first_text_with_colon is None:
        return p

    # Create a strong tag
    strong_tag = soup.new_tag("strong")
    span_tag = soup.new_tag("span")

    # Move nodes into strong until we reach the text node that contains the colon
    for node in p.contents[:]:
        if node is first_text_with_colon:
            before, after = str(first_text_with_colon).split(":", 1)
            strong_tag.append(before + ": ")
            if after:
                span_tag.append(after)
            node.extract()
            break
        strong_tag.append(node.extract())

    # Everything remaining goes into span
    for node in p.contents[:]:
        span_tag.append(node.extract())

    p.clear()
    p.append(strong_tag)
    p.append(span_tag)

"""Compile one safe table-top-border rule for a synthetic design candidate."""

import re

from .design_candidate import DesignRequestError

SLUG = re.compile(r"[a-z][a-z0-9-]{0,63}")
COLOR = re.compile(r"#[a-fA-F0-9]{6}")
# Existing image-free handoff grammar. Preserve accepted whitespace and selectors.
CSS_RULE = re.compile(
    r"\.section--[a-z0-9-]+ table\s*\{\s*"
    r"border-top\s*:\s*[1-4]px solid #[a-fA-F0-9]{6}\s*;?\s*\}"
)


def compile_rule(section, value):
    slug = section.html_id
    if not slug or not SLUG.fullmatch(slug) or section.is_introduction:
        raise DesignRequestError(
            "This section cannot be safely targeted by a table border."
        )
    if (
        not isinstance(value, dict)
        or set(value) != {"width_px", "color"}
        or type(value["width_px"]) is not int
        or not 1 <= value["width_px"] <= 4
        or not isinstance(value["color"], str)
        or not COLOR.fullmatch(value["color"])
    ):
        raise DesignRequestError(
            "Choose a solid 1–4 px border and a six-digit hex color."
        )
    return f".section--{slug} table {{ border-top: {value['width_px']}px solid {value['color'].lower()}; }}"


def retain_rule(soup, css):
    """Reinsert only the one validated rule after the preview strips styles."""
    if not CSS_RULE.fullmatch(css):
        raise DesignRequestError("This CSS is not supported by the local design pilot.")
    selector = css.partition(" ")[0]
    matches = soup.select(selector)
    if (
        len(matches) != 1
        or matches[0].name != "section"
        or matches[0].get("id") != selector[1:]
        or not matches[0].find("table")
        or soup.head is None
    ):
        raise DesignRequestError(
            "The border must match one rendered section containing a table."
        )
    node = soup.new_tag("style", attrs={"data-design-table-border": "true"})
    node.string = css
    soup.head.append(node)

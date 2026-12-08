"""Compile document-scoped design rules; never accept raw agent CSS."""

import re
from collections import Counter

from .design_candidate import DesignRequestError

MAX_RULES = 12
MAX_DECLARATIONS = 6
MAX_CSS_BYTES = 2000
CONTENTS = "section--toc"
ROOT_ID = re.compile(r"section--[a-z0-9-]{1,87}")
TARGETS = (
    "table",
    "thead",
    "tr",
    "th",
    "td",
    "td:last-child",
    "th:last-child",
    "h2",
    "h3",
    "h4",
    "p",
    "li",
    ".toc--subsection-name",
)
ENUMS = {
    "white-space": ("normal", "nowrap"),
    "break-inside": ("auto", "avoid"),
    "break-before": ("auto", "page"),
    "table-layout": ("auto", "fixed"),
    "vertical-align": ("top", "middle", "bottom"),
    "border-top-style": ("none", "solid"),
}
LENGTHS = {
    name: ("px", 0, 24)
    for name in (
        "margin-block-start",
        "margin-block-end",
        "padding-block-start",
        "padding-block-end",
        "padding-inline-start",
        "padding-inline-end",
    )
}
LENGTHS.update({"width": ("%", 5, 100), "border-top-width": ("px", 0, 4)})


def roots(sections):
    """Derive the same root IDs used by Builder's document template."""
    counts = Counter([CONTENTS])
    counts.update(
        root
        for slug in sections
        if isinstance(slug, str) and ROOT_ID.fullmatch(root := f"section--{slug}")
    )
    return {root for root, count in counts.items() if count == 1}


def catalog(sections):
    return {
        "max_rules": MAX_RULES,
        "max_declarations": MAX_DECLARATIONS,
        "max_css_bytes": MAX_CSS_BYTES,
        "roots": sorted(sections),
        "targets": TARGETS,
        "properties": {
            **{name: {"choices": values} for name, values in ENUMS.items()},
            **{
                name: {"unit": unit, "min": minimum, "max": maximum}
                for name, (unit, minimum, maximum) in LENGTHS.items()
            },
            "border-top-color": {"format": "#rrggbb"},
        },
    }


def compile_rules(rules, *, allowed_roots):
    if not isinstance(rules, list) or not 1 <= len(rules) <= MAX_RULES:
        raise DesignRequestError("Use between one and 12 bounded layout rules.")
    blocks, seen = [], set()
    for rule in rules:
        if not isinstance(rule, dict) or set(rule) != {
            "root",
            "target",
            "declarations",
        }:
            raise DesignRequestError(
                "Each layout rule needs a root, target and declarations."
            )
        root, target, declarations = rule["root"], rule["target"], rule["declarations"]
        if (
            not isinstance(root, str)
            or not ROOT_ID.fullmatch(root)
            or root not in allowed_roots
            or not isinstance(target, str)
            or target not in TARGETS
        ):
            raise DesignRequestError(
                "Choose a supported target within one document section."
            )
        if (root, target) in seen:
            raise DesignRequestError("Combine declarations for the same layout target.")
        seen.add((root, target))
        if (
            not isinstance(declarations, dict)
            or not 1 <= len(declarations) <= MAX_DECLARATIONS
        ):
            raise DesignRequestError("Use between one and six declarations per rule.")
        lines = []
        for name, value in sorted(declarations.items()):
            if (
                name in LENGTHS
                and type(value) is int
                and LENGTHS[name][1] <= value <= LENGTHS[name][2]
            ):
                token = f"{value}{LENGTHS[name][0]}"
            elif name in ENUMS and isinstance(value, str) and value in ENUMS[name]:
                token = value
            elif (
                name == "border-top-color"
                and isinstance(value, str)
                and re.fullmatch(r"#[a-fA-F0-9]{6}", value)
            ):
                token = value.lower()
            else:
                raise DesignRequestError(
                    "Choose a supported layout property and value."
                )
            lines.append(f"{name}: {token};")
        # Use the validated ID itself so scoped overrides win over theme
        # class selectors (including the small Contents variant).
        blocks.append(f'#{root} {target} {{ {" ".join(lines)} }}')
    css = "\n".join(blocks)
    if len(css) > MAX_CSS_BYTES:
        raise DesignRequestError("The compiled layout stylesheet is too large.")
    return css


def verify_rendered_targets(soup, rules):
    for rule in rules:
        matches = soup.find_all(id=rule["root"])
        if (
            len(matches) != 1
            or matches[0].name != "section"
            or not matches[0].select_one(rule["target"])
        ):
            raise DesignRequestError(
                "Every layout rule must match its rendered section and target."
            )


def retain_stylesheet(soup, css, rules):
    verify_rendered_targets(soup, rules)
    if soup.head is None:
        raise DesignRequestError("The document has no stylesheet location.")
    node = soup.new_tag("style", attrs={"data-design-layout-stylesheet": "true"})
    node.string = css
    soup.head.append(node)

# Callout heading spacing

These local screenshots use synthetic content matching the reported callout:
an `h4` rendered from Markdown in the subsection body, not a subsection title.
They were captured from the shared `theme-base.css` stylesheet at a desktop
viewport. They demonstrate the first body heading moving up to the callout's
existing 15px top padding; they do not verify a deployed PDF export.

| Before | After |
| --- | --- |
| ![Before: the heading has its 15px heading margin in addition to the callout padding](before.png) | ![After: the heading starts at the callout padding](after.png) |

The icon-callout pair uses a `#### Questions?` body heading and a paragraph
that wraps. The decorative contact SVG is the first child, so the heading is
its immediate sibling rather than the first child of the contents container.
The after image also top-aligns that heading instead of vertically centering it
against the wrapped paragraph.

| Icon callout before | Icon callout after |
| --- | --- |
| ![Before: an icon callout keeps the heading top margin](icon-before.png) | ![After: the heading after the icon starts at the callout padding](icon-after.png) |

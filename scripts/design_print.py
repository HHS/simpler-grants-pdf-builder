"""Prepare a filtered candidate for offline Prince. No remote or arbitrary file reads."""

import base64
import mimetypes
import os
import re
import sys
from pathlib import Path

from bs4 import BeautifulSoup

STATIC = Path(__file__).resolve().parents[1] / "nofos/bloom_nofos/static"


def asset(url, base):
    if ":" in url or (url.startswith("/static/") and ".." in Path(url).parts):
        return None
    path = STATIC / url[8:] if url.startswith("/static/") else base / url
    path = path.resolve()
    if not path.is_relative_to(STATIC):
        return None
    return path


def embed(url, base):
    if url.startswith(("data:", "#")):
        return url
    path = asset(url, base)
    if (
        not path
        or path.suffix.lower()
        not in {
            ".png",
            ".jpg",
            ".jpeg",
            ".svg",
            ".gif",
            ".woff",
            ".woff2",
            ".ttf",
        }
        or not path.is_file()
    ):
        # Prince cannot fetch unresolved references; unused CSS can refer to
        # optional assets. Its diagnostics flag resources actually needed.
        return url
    mime = mimetypes.guess_type(path.name)[0]
    return f"data:{mime};base64," + base64.b64encode(path.read_bytes()).decode()


def stylesheet(path, parents=()):
    # Resolve Builder theme imports before Prince runs without file access.
    def replace(match):
        url = match[2]
        if match[1]:
            child = asset(url, path.parent)
            if not child or child.suffix != ".css" or child in (*parents, path):
                raise ValueError("Invalid Builder stylesheet import")
            return stylesheet(child, (*parents, path))
        return 'url("' + embed(url, path.parent) + '")'

    return re.sub(
        r"""(@import\s+)?url\(\s*['"]?([^'")]+?)['"]?\s*\)(?(1)\s*;)""",
        replace,
        path.read_text(encoding="utf-8"),
    )


def prepare(html):
    soup = BeautifulSoup(html, "html.parser")
    # The local host omits the Google Fonts request in base_barebones.html.
    # Only read operator-provided weights, never paths supplied by a document.
    fonts = os.environ.get("NOFO_DESIGN_FONTS")
    if fonts:
        if not Path(fonts).is_absolute():
            raise ValueError("Expected an absolute font directory")
        rules = []
        for family, weights in (
            ("Open Sans", range(400, 801, 100)),
            ("Lexend", range(400, 701, 100)),
        ):
            for weight in weights:
                font = Path(fonts) / f"{family.replace(' ', '')}-{weight}.ttf"
                data = base64.b64encode(font.read_bytes()).decode()
                rules.append(
                    f"@font-face{{font-family:'{family}';font-weight:{weight};src:url(data:font/ttf;base64,{data})}}"
                )
        style = soup.new_tag("style")
        style.string = "\n".join(rules)
        soup.head.insert(0, style)
    for link in soup.find_all("link"):
        if "stylesheet" not in link.get("rel", ()):
            link.decompose()
            continue
        path = asset(link["href"], STATIC)
        if not path or path.suffix != ".css" or not link["href"].startswith("/static/"):
            raise ValueError("Expected a Builder stylesheet")
        style = soup.new_tag("style", media=link.get("media", "all"))
        style.string = stylesheet(path)
        link.replace_with(style)
    for image in soup.select('img[src^="/static/"]'):
        image["src"] = embed(image["src"], STATIC)
    return str(soup).encode()


if __name__ == "__main__":
    sys.stdout.buffer.write(prepare(sys.stdin.buffer.read().decode()))

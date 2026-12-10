#!/usr/bin/env python3
"""Check that a pull-request body has the required template headings."""

import argparse
import json
import re
import sys
from pathlib import Path

REQUIRED_HEADINGS = ["Summary", "Test plan", "UI evidence", "Checklist"]


def template_headings(body: str) -> list[str]:
    return [
        match.group(1)
        for line in body.splitlines()
        if (match := re.fullmatch(r"##[ \t]+(.+?)\s*", line))
        and match.group(1) in REQUIRED_HEADINGS
    ]


def check_body(body: str) -> int:
    headings = template_headings(body)
    missing = [heading for heading in REQUIRED_HEADINGS if heading not in headings]
    if missing:
        print("Missing PR template headings: " + ", ".join(missing), file=sys.stderr)
        return 1
    if headings != REQUIRED_HEADINGS:
        print(
            "Use each PR template heading once, in order: "
            + ", ".join(REQUIRED_HEADINGS),
            file=sys.stderr,
        )
        return 1
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("body_file", type=Path, nargs="?", help="Markdown PR body file")
    source.add_argument(
        "--github-event",
        type=Path,
        help="GitHub pull_request event JSON file",
    )
    args = parser.parse_args()

    if args.github_event:
        body = json.loads(args.github_event.read_text())["pull_request"]["body"] or ""
    else:
        body = args.body_file.read_text()
    return check_body(body)


if __name__ == "__main__":
    raise SystemExit(main())

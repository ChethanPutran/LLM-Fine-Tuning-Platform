#!/usr/bin/env python3
"""Validate a pull request description against the project's PR structure.

    scripts/check_pr_body.py --file body.md     # CI (the body is written to a file first)
    scripts/check_pr_body.py --file -           # read from stdin

Every required section (a `## ` heading, in this order) must be present and contain text other than template
comments; "None" is a valid answer. AI attribution lines are rejected. Standard library only.
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

REQUIRED_SECTIONS = (
    "Summary",
    "Why",
    "Changes",
    "Testing",
    "Issues and follow-ups",
    "Breaking changes and migration",
    "Security impact",
    "Checklist",
)
HEADING_RE = re.compile(r"^##\s+(?P<title>.+?)\s*$", re.MULTILINE)
COMMENT_RE = re.compile(r"<!--.*?-->", re.DOTALL)
# Bullet labels from the template with nothing after them ("- **Backend:**") do not count as content.
EMPTY_LABEL_RE = re.compile(r"^\s*-\s*\*\*[^*]+:\*\*\s*$", re.MULTILINE)

sys.path.insert(0, str(Path(__file__).resolve().parent))
from check_commit_msg import AI_ATTRIBUTION_RE  # noqa: E402  (shared rule, same folder)


def check(body: str) -> list[str]:
    text = COMMENT_RE.sub("", body.replace("\r\n", "\n"))
    headings = [(m.group("title"), m.start(), m.end()) for m in HEADING_RE.finditer(text)]
    titles = [h[0] for h in headings]
    errors: list[str] = []

    missing = [s for s in REQUIRED_SECTIONS if s not in titles]
    if missing:
        errors.append(f"missing sections: {', '.join(missing)}")
    present = [t for t in titles if t in REQUIRED_SECTIONS]
    expected_order = [s for s in REQUIRED_SECTIONS if s in present]
    if present != expected_order:
        errors.append(f"sections must be in this order: {', '.join(REQUIRED_SECTIONS)}")

    for i, (title, _start, end) in enumerate(headings):
        if title not in REQUIRED_SECTIONS:
            continue
        stop = headings[i + 1][1] if i + 1 < len(headings) else len(text)
        content = EMPTY_LABEL_RE.sub("", text[end:stop]).strip()
        if not content:
            errors.append(f"section '{title}' is empty (write 'None' if it does not apply)")

    if any(AI_ATTRIBUTION_RE.match(line) for line in text.splitlines()):
        errors.append("remove AI attribution lines (Co-Authored-By / 'Generated with ...')")
    return errors


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--file", required=True, help="path to the PR body, or - for stdin")
    args = ap.parse_args()
    body = sys.stdin.read() if args.file == "-" else Path(args.file).read_text(encoding="utf-8")
    errors = check(body)
    if errors:
        print("✗ PR description:", file=sys.stderr)
        for e in errors:
            print(f"    - {e}", file=sys.stderr)
        print(
            "\nUse .github/PULL_REQUEST_TEMPLATE.md; see 'Commit messages and pull requests' in AGENTS.md.",
            file=sys.stderr,
        )
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""Fail when the frontend has more ESLint errors than the recorded baseline (a ratchet).

    scripts/eslint_ratchet.py            # check (CI)
    scripts/eslint_ratchet.py --update   # record a lower count after fixing errors

Errors are counted per (file, rule) in `scripts/lint_baseline/eslint.json`. A pair may go down, never up, so new code must
be clean and errors that already existed (ISS-0009) are tolerated until fixed. `--update` refuses to record a rise.
Warnings are not counted. Standard library only; needs `npm ci` in frontend/ first.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from collections import Counter
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
FRONTEND = REPO / "frontend"
BASELINE = REPO / "scripts" / "lint_baseline" / "eslint.json"
ESLINT_ERROR = 2


def current_counts() -> Counter[str]:
    run = subprocess.run(["npx", "eslint", ".", "-f", "json"], cwd=FRONTEND, capture_output=True, text=True)
    if not run.stdout.strip():
        sys.exit(f"eslint produced no output:\n{run.stderr}")
    counts: Counter[str] = Counter()
    for result in json.loads(run.stdout):
        rel = Path(result["filePath"]).resolve().relative_to(FRONTEND).as_posix()
        for msg in result["messages"]:
            if msg.get("severity") == ESLINT_ERROR:
                counts[f"{rel}::{msg.get('ruleId') or 'parse-error'}"] += 1
    return counts


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--update", action="store_true", help="record the current (lower or equal) counts")
    args = ap.parse_args()

    baseline: dict[str, int] = json.loads(BASELINE.read_text()) if BASELINE.exists() else {}
    counts = current_counts()
    grown = {k: (baseline.get(k, 0), n) for k, n in counts.items() if n > baseline.get(k, 0)}

    if args.update:
        if grown:
            print("refusing to record a rise:", *(f"  {k}: {b} -> {n}" for k, (b, n) in grown.items()), sep="\n")
            return 1
        BASELINE.write_text(json.dumps(dict(sorted(counts.items())), indent=2) + "\n")
        print(f"baseline updated: {sum(counts.values())} errors")
        return 0

    if grown:
        print("✗ new ESLint errors (file::rule: baseline -> now):", file=sys.stderr)
        for k, (b, n) in sorted(grown.items()):
            print(f"    {k}: {b} -> {n}", file=sys.stderr)
        print("\nFix them; run `cd frontend && npx eslint .` for details.", file=sys.stderr)
        return 1
    fixed = sum(baseline.values()) - sum(counts.values())
    print(
        f"ESLint ratchet ok ({sum(counts.values())} known errors"
        + (f", {fixed} fewer than baseline: run with --update)" if fixed > 0 else ")")
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""Check that every skill and agent file states the house rules.

Spec 2026-11-30-context-optimisation, R9 and AC8. Each skills/*/SKILL.md and
agents/*.md (not agents/references/) must hold exactly one line that starts
with `House rules:` at column 0 and names attribution, co-author, em dash,
US spelling and model or vendor names.

Each failure prints one line naming the file; a clean run prints one summary
line.

Usage:
    python3 scripts/house_rules_check.py [--root DIR]

Exit 0 when every file passes, 1 on any failure.
Python 3.9+, standard library only.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
KEYWORDS = ["attribution", "co-author", "em dash", "US spelling", "model or vendor names"]


def problems(text: str) -> str | None:
    """Return why a file fails, or None when it passes."""
    lines = [line for line in text.splitlines() if line.startswith("House rules:")]
    if not lines:
        return "no line starting `House rules:`"
    if len(lines) > 1:
        return f"{len(lines)} lines start with `House rules:`, want one"
    missing = [k for k in KEYWORDS if k not in lines[0]]
    if missing:
        return "house rules line misses: " + ", ".join(missing)
    return None


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n", 1)[0])
    ap.add_argument("--root", type=Path, default=REPO)
    root = ap.parse_args().root.resolve()
    files = sorted(root.glob("skills/*/SKILL.md")) + sorted(root.glob("agents/*.md"))
    errors = []
    for f in files:
        why = problems(f.read_text(encoding="utf-8"))
        if why:
            errors.append(f"FAIL {f.relative_to(root)}: {why}")
    for line in errors:
        print(line)
    if errors:
        return 1
    print(f"ok   {len(files)} skill and agent file(s) state the house rules")
    return 0


if __name__ == "__main__":
    sys.exit(main())

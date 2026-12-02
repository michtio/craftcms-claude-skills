#!/usr/bin/env python3
"""Check the `### Highlights` block of every changelog section from 1.35.0 on.

    python3 scripts/highlights_check.py [CHANGELOG ...]
    python3 scripts/highlights_check.py --version X.Y.Z [CHANGELOG]

The block is the first `###` subsection of a `## X.Y.Z -- ...` section (prose before it is allowed) and runs
to the next heading. Blank lines in it are ignored; every other line is a bullet

    - New: <sentence>    - Improved: <sentence>    - Fixed: <sentence>

1 to 4 bullets, each sentence at most 100 characters (final period included), ending with a period, with no
backtick. Sections older than 1.35.0 (compared numerically) are never checked.

Without --version, every section from 1.35.0 on is checked. With --version, only that version's section is,
and a missing section fails (release.sh runs this before it edits any file); a version below 1.35.0 passes.

Exit 0 when valid, 1 naming each failing version, 2 on a usage error or an unreadable file. Standard library only.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

FIRST_CHECKED = (1, 35, 0)
MAX_BULLETS = 4
MAX_SENTENCE = 100
PREFIXES = ("New", "Improved", "Fixed")

VERSION = r"\d+\.\d+\.\d+(?:-[0-9A-Za-z.-]+)?"
SECTION = re.compile(rf"^## ({VERSION})(?:\s|$)")
SUBSECTION = re.compile(r"^###\s")
HIGHLIGHTS = re.compile(r"^###\s+Highlights\s*$")
HEADING = re.compile(r"^#")
BULLET = re.compile(r"^- (" + "|".join(PREFIXES) + r"): (.*)$")


def numeric(version: str) -> tuple[int, ...]:
    """1.35.0-beta.1 -> (1, 35, 0)."""
    return tuple(int(part) for part in version.split("-", 1)[0].split("."))


def is_checked(version: str) -> bool:
    return numeric(version) >= FIRST_CHECKED


def sections(text: str) -> list[tuple[str, list[str]]]:
    """(version, body lines without the ## heading) for every `## X.Y.Z` section, in file order."""
    found: list[tuple[str, list[str]]] = []
    for line in text.splitlines():
        match = SECTION.match(line)
        if match:
            found.append((match.group(1), []))
        elif line.startswith("## "):
            found.append(("", []))
        elif found:
            found[-1][1].append(line)
    return [(version, body) for version, body in found if version]


def block_errors(body: list[str]) -> list[str]:
    """Every rule the section body breaks; empty when its Highlights block is valid."""
    start = next((i for i, line in enumerate(body) if SUBSECTION.match(line)), None)
    if start is None or not HIGHLIGHTS.match(body[start].rstrip()):
        return ["no `### Highlights` block as the first ### subsection"]
    errors: list[str] = []
    bullets = 0
    for line in body[start + 1:]:
        if HEADING.match(line):
            break
        if not line.strip():
            continue
        bullets += 1
        match = BULLET.match(line.rstrip())
        if not match:
            errors.append(f"not a `- New: `, `- Improved: ` or `- Fixed: ` bullet: {line.strip()!r}")
            continue
        sentence = match.group(2)
        if len(sentence) > MAX_SENTENCE:
            errors.append(f"sentence over {MAX_SENTENCE} characters ({len(sentence)}): {sentence!r}")
        if len(sentence) < 2 or not sentence.endswith(".") or sentence[0].isspace():
            errors.append(f"sentence does not end with a period: {sentence!r}")
        if "`" in sentence:
            errors.append(f"sentence holds a backtick (plain words only): {sentence!r}")
    if not 1 <= bullets <= MAX_BULLETS:
        errors.append(f"{bullets} bullets (1 to {MAX_BULLETS} allowed)")
    return errors


def read(path: Path) -> str | None:
    try:
        return path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        print(f"{path}: cannot read ({exc})", file=sys.stderr)
        return None


def check_all(path: Path) -> int:
    text = read(path)
    if text is None:
        return 2
    failed = 0
    for version, body in sections(text):
        if not is_checked(version):
            continue
        for error in block_errors(body):
            print(f"{path}: {version}: {error}")
            failed = 1
    return failed


def check_version(path: Path, version: str) -> int:
    if not is_checked(version):
        return 0
    text = read(path)
    if text is None:
        return 2
    bodies = [body for v, body in sections(text) if v == version]
    if not bodies:
        print(f"{path}: {version}: no '## {version} -- ' section")
        return 1
    errors = block_errors(bodies[0])
    for error in errors:
        print(f"{path}: {version}: {error}")
    return 1 if errors else 0


def main(argv: list[str]) -> int:
    if argv[:1] == ["--version"]:
        if len(argv) not in (2, 3) or not re.fullmatch(VERSION, argv[1]):
            print("usage: highlights_check.py --version X.Y.Z [CHANGELOG]", file=sys.stderr)
            return 2
        return check_version(Path(argv[2] if len(argv) == 3 else "CHANGELOG.md"), argv[1])
    if any(arg.startswith("-") for arg in argv):
        print("usage: highlights_check.py [CHANGELOG ...] | --version X.Y.Z [CHANGELOG]", file=sys.stderr)
        return 2
    return max((check_all(Path(arg)) for arg in argv or ["CHANGELOG.md"]), default=0)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

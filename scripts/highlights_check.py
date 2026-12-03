#!/usr/bin/env python3
"""Check the `### Highlights` block of every changelog section from 1.35.0 on, and print it for the update notice.

    python3 scripts/highlights_check.py [CHANGELOG ...]
    python3 scripts/highlights_check.py --version X.Y.Z [CHANGELOG]
    python3 scripts/highlights_check.py --extract X.Y.Z [CHANGELOG]
    python3 scripts/highlights_check.py --extract-release < release.json

The block is the first `###` subsection of a `## X.Y.Z -- ...` section (prose before it is allowed) and runs
to the next heading. Blank lines in it are ignored; every other line is a bullet

    - New: <sentence>    - Improved: <sentence>    - Fixed: <sentence>

1 to 4 bullets. Each sentence is at most 100 characters (final period included, counted in characters, not
bytes), ends with a period and is plain words: no backtick, no control or invisible character, no file name
(a word ending in .md, .sh, .py, .json or .yml) and no path or URL (a token holding `/`, except `and/or`).
Sections older than 1.35.0 (compared numerically) are never checked.

Without an option, every section from 1.35.0 on is checked. With --version, only that version's section is,
and a missing section fails (release.sh runs this before it edits any file); a version below 1.35.0 passes.
Exit 0 when valid, 1 naming each failing version, 2 on a usage error or an unreadable file.

--extract prints the highlights of one changelog section and --extract-release those of the `body` of a
GitHub release JSON on stdin (scripts/update-check.sh shows them to the user). Every character whose Unicode
category is Cc, Cf, Zl or Zp is dropped first, so nothing that moves the cursor, hides or reorders text gets
through; then each bullet that passes the sentence rules prints as `<Prefix>: <sentence>`, at most four,
UTF-8 in any locale. Nothing prints when there is no block.

Standard library only.
"""
from __future__ import annotations

import json
import re
import sys
import unicodedata
from pathlib import Path

FIRST_CHECKED = (1, 35, 0)
MAX_BULLETS = 4
MAX_SENTENCE = 100
PREFIXES = ("New", "Improved", "Fixed")
UNSAFE_CATEGORIES = frozenset({"Cc", "Cf", "Zl", "Zp"})

VERSION = r"\d+\.\d+\.\d+(?:-[0-9A-Za-z.-]+)?"
SECTION = re.compile(rf"^## ({VERSION})(?:\s|$)")
SUBSECTION = re.compile(r"^###\s")
HIGHLIGHTS = re.compile(r"^###\s+Highlights\s*$")
HEADING = re.compile(r"^#")
BULLET = re.compile(r"^- (" + "|".join(PREFIXES) + r"): (.*)$")
FILE_NAME = re.compile(r"\.(?:md|sh|py|json|yml)$", re.I)
PLAIN_SLASH = "and/or"
WORD_EDGES = ".,;:!?()[]{}\"'"

USAGE = ("usage: highlights_check.py [CHANGELOG ...] | --version X.Y.Z [CHANGELOG]"
         " | --extract X.Y.Z [CHANGELOG] | --extract-release")


def numeric(version: str) -> tuple[int, ...]:
    """1.35.0-beta.1 -> (1, 35, 0)."""
    return tuple(int(part) for part in version.split("-", 1)[0].split("."))


def is_checked(version: str) -> bool:
    return numeric(version) >= FIRST_CHECKED


def split_lines(text: str) -> list[str]:
    """Lines split on newlines only: str.splitlines() would also split on U+2028, U+0085 and the like."""
    return text.replace("\r\n", "\n").split("\n")


def clean(text: str) -> str:
    """text without the characters that can move the cursor, hide or reorder text."""
    return "".join(ch for ch in text if unicodedata.category(ch) not in UNSAFE_CATEGORIES)


def sections(text: str) -> list[tuple[str, list[str]]]:
    """(version, body lines without the ## heading) for every `## X.Y.Z` section, in file order."""
    found: list[tuple[str, list[str]]] = []
    for line in split_lines(text):
        match = SECTION.match(line)
        if match:
            found.append((match.group(1), []))
        elif line.startswith("## "):
            found.append(("", []))
        elif found:
            found[-1][1].append(line)
    return [(version, body) for version, body in found if version]


def block(body: list[str]) -> list[str] | None:
    """The non-blank lines of the Highlights block, or None when it is not the first ### subsection."""
    start = next((i for i, line in enumerate(body) if SUBSECTION.match(line)), None)
    if start is None or not HIGHLIGHTS.match(body[start].rstrip()):
        return None
    lines: list[str] = []
    for line in body[start + 1:]:
        if HEADING.match(line):
            break
        if line.strip():
            lines.append(line.rstrip())
    return lines


def path_name(sentence: str) -> str | None:
    """The first word of sentence naming a file or a path, or None."""
    for token in sentence.split():
        word = token.strip(WORD_EDGES)
        if word.lower() == PLAIN_SLASH:
            continue
        if "/" in word or FILE_NAME.search(word):
            return word
    return None


def sentence_errors(sentence: str) -> list[str]:
    """Every rule the sentence after the prefix breaks."""
    errors: list[str] = []
    if len(sentence) > MAX_SENTENCE:
        errors.append(f"sentence over {MAX_SENTENCE} characters ({len(sentence)}): {sentence!r}")
    if len(sentence) < 2 or not sentence.endswith(".") or sentence[0].isspace():
        errors.append(f"sentence does not end with a period: {sentence!r}")
    if "`" in sentence:
        errors.append(f"sentence holds a backtick (plain words only): {sentence!r}")
    if clean(sentence) != sentence:
        errors.append(f"sentence holds a control or invisible character: {sentence!r}")
    name = path_name(sentence)
    if name is not None:
        errors.append(f"sentence names a file or path ({name!r}; plain words only): {sentence!r}")
    return errors


def block_errors(body: list[str]) -> list[str]:
    """Every rule the section body breaks; empty when its Highlights block is valid."""
    lines = block(body)
    if lines is None:
        return ["no `### Highlights` block as the first ### subsection"]
    errors: list[str] = []
    for line in lines:
        match = BULLET.match(line)
        if not match:
            errors.append(f"not a `- New: `, `- Improved: ` or `- Fixed: ` bullet: {line.strip()!r}")
            continue
        errors.extend(sentence_errors(match.group(2)))
    if not 1 <= len(lines) <= MAX_BULLETS:
        errors.append(f"{len(lines)} bullets (1 to {MAX_BULLETS} allowed)")
    return errors


def shown(body: list[str]) -> list[str]:
    """The highlights to show: `<Prefix>: <sentence>` for each valid bullet after cleaning, at most four."""
    lines = block([clean(line) for line in body])
    out: list[str] = []
    for line in lines or []:
        match = BULLET.match(line)
        if match and not sentence_errors(match.group(2)):
            out.append(f"{match.group(1)}: {match.group(2)}")
        if len(out) == MAX_BULLETS:
            break
    return out


def read(path: Path) -> str | None:
    try:
        return path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        print(f"{path}: cannot read ({exc})", file=sys.stderr)
        return None


def write_lines(lines: list[str]) -> None:
    """lines as UTF-8 whatever the locale (LC_ALL=C included)."""
    if lines:
        sys.stdout.buffer.write(("\n".join(lines) + "\n").encode("utf-8"))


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


def extract_version(path: Path, version: str) -> int:
    try:
        text = path.read_bytes().decode("utf-8", "replace")
    except OSError as exc:
        print(f"{path}: cannot read ({exc})", file=sys.stderr)
        return 2
    bodies = [body for v, body in sections(text) if v == version]
    write_lines(shown(bodies[0]) if bodies else [])
    return 0


def extract_release() -> int:
    try:
        release = json.loads(sys.stdin.buffer.read().decode("utf-8", "replace"))
    except ValueError:
        return 0
    body = release.get("body") if isinstance(release, dict) else None
    if isinstance(body, str):
        write_lines(shown(split_lines(body)))
    return 0


def version_and_path(argv: list[str]) -> tuple[str, Path] | None:
    """(version, changelog) from `--option X.Y.Z [CHANGELOG]`, or None on a usage error."""
    if len(argv) not in (2, 3) or not re.fullmatch(VERSION, argv[1]):
        return None
    return argv[1], Path(argv[2] if len(argv) == 3 else "CHANGELOG.md")


def main(argv: list[str]) -> int:
    option = argv[0] if argv[:1] and argv[0].startswith("-") else None
    if option is None:
        return max((check_all(Path(arg)) for arg in argv or ["CHANGELOG.md"]), default=0)
    if option == "--extract-release" and len(argv) == 1:
        return extract_release()
    parsed = version_and_path(argv) if option in ("--version", "--extract") else None
    if parsed is None:
        print(USAGE, file=sys.stderr)
        return 2
    version, path = parsed
    return check_version(path, version) if option == "--version" else extract_version(path, version)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

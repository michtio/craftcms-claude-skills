#!/usr/bin/env python3
"""Check the `### Highlights` block of every changelog section from 1.35.0 on, and print it for the update notice.

    python3 scripts/highlights_check.py [CHANGELOG ...]
    python3 scripts/highlights_check.py --entries [CHANGELOG ...]
    python3 scripts/highlights_check.py --version X.Y.Z [CHANGELOG]
    python3 scripts/highlights_check.py --extract X.Y.Z [CHANGELOG]
    python3 scripts/highlights_check.py --extract-release < release.json

The block is the first `###` subsection of a `## X.Y.Z -- ...` section (prose before it is allowed) and runs
to the next heading or to the first blank line after its first line, so a patch section can follow it with a
flat list of entries. Blank lines before its first line are ignored; every other line is a bullet

    - New: <sentence>    - Improved: <sentence>    - Fixed: <sentence>

1 to 4 bullets. Each sentence is at most 100 characters (final period included, counted in characters, not
bytes), ends with a period and is plain words: no backtick, no control or invisible character, no file name
(a word ending in .md, .sh, .py, .json or .yml) and no path or URL (a token holding `/`, except `and/or`).
Sections older than 1.35.0 (compared numerically) are never checked.

Without an option, every section from 1.35.0 on is checked. With --version, only that version's section is,
and a missing section fails (release.sh runs this before it edits any file); a version below 1.35.0 passes.
Exit 0 when valid, 1 naming each failing version, 2 on a usage error or an unreadable file.

--entries checks every section from 1.35.0 on like the default mode, then the entries after its Highlights
block (scripts/check.sh runs it on CHANGELOG.md). Each finding prints as `<file>: <version>: <rule>: <detail>`:

    verb-subheader      a `### Added`, `### Changed` or `### Fixed` heading (any case)
    unknown-subheader   another `###` heading that is not a known domain
    bold-lead-in        the entry text starts with `**`
    two-line-entry      a non-blank line directly under an entry that is not an entry or a heading
    no-final-period     the sentence does not end with a period
    dash                an em dash or an en dash on the entry line
    too-long            the sentence is over 200 characters
    link-not-last       a parenthesized PR or issue link that is not the last thing on the line
    imperative-verb     the entry starts with a present-tense imperative (Add, Fix, Update, ...)

An entry is a `- ` line at column 0: one sentence, optionally followed by one space and one link
`([<text>](<url>))` whose url holds `/pull/<n>` or `/issues/<n>`. A non-blank line after a blank line is prose
(an intro, a `> [!WARNING]` callout) and is allowed. The known domains are Skills, Agents, Setup and
Installation and updates, plus each `- ` line between `<!-- changelog-domains -->` and
`<!-- /changelog-domains -->` in docs/contributing.md next to this script's directory.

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
MAX_ENTRY = 200
MAX_SENTENCE = 100
PREFIXES = ("New", "Improved", "Fixed")
UNSAFE_CATEGORIES = frozenset({"Cc", "Cf", "Zl", "Zp"})

CONTRIBUTING = Path(__file__).resolve().parent.parent / "docs" / "contributing.md"
DASHES = ("\u2014", "\u2013")
DOMAINS = ("Skills", "Agents", "Setup", "Installation and updates")
DOMAINS_START = "<!-- changelog-domains -->"
DOMAINS_END = "<!-- /changelog-domains -->"
IMPERATIVES = frozenset({"add", "adds", "fix", "fixes", "update", "updates", "remove", "removes", "improve", "improves",
                         "change", "changes", "rename", "renames", "deprecate", "deprecates"})
VERB_SUBHEADERS = frozenset({"added", "changed", "fixed"})

VERSION = r"\d+\.\d+\.\d+(?:-[0-9A-Za-z.-]+)?"
SECTION = re.compile(rf"^## ({VERSION})(?:\s|$)")
SUBSECTION = re.compile(r"^###\s")
HIGHLIGHTS = re.compile(r"^###\s+Highlights\s*$")
HEADING = re.compile(r"^#")
BULLET = re.compile(r"^- (" + "|".join(PREFIXES) + r"): (.*)$")
ENTRY = re.compile(r"^- ")
LINK = re.compile(r"\(\[[^\]\n]*\]\([^()\s]*/(?:pull|issues)/\d+[^()\s]*\)\)")
FILE_NAME = re.compile(r"\.(?:md|sh|py|json|yml)$", re.I)
PLAIN_SLASH = "and/or"
WORD_EDGES = ".,;:!?()[]{}\"'"

USAGE = ("usage: highlights_check.py [CHANGELOG ...] | --entries [CHANGELOG ...] | --version X.Y.Z [CHANGELOG]"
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


def first_subsection(body: list[str]) -> int | None:
    """The index of the first `###` heading in body, or None."""
    return next((i for i, line in enumerate(body) if SUBSECTION.match(line)), None)


def block_span(body: list[str]) -> tuple[list[str], int] | None:
    """(non-blank lines of the Highlights block, index of the first body line after it), or None when the block
    is not the first ### subsection. The block ends at the next heading or the first blank line after its first
    line."""
    start = first_subsection(body)
    if start is None or not HIGHLIGHTS.match(body[start].rstrip()):
        return None
    lines: list[str] = []
    end = start + 1
    while end < len(body):
        line = body[end]
        if HEADING.match(line) or (lines and not line.strip()):
            break
        if line.strip():
            lines.append(line.rstrip())
        end += 1
    return lines, end


def block(body: list[str]) -> list[str] | None:
    """The non-blank lines of the Highlights block, or None when it is not the first ### subsection."""
    span = block_span(body)
    return None if span is None else span[0]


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


def known_domains() -> frozenset[str]:
    """The four domains plus every `- ` line between the domain markers in docs/contributing.md."""
    domains = set(DOMAINS)
    try:
        text = CONTRIBUTING.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return frozenset(domains)
    start = text.find(DOMAINS_START)
    end = text.find(DOMAINS_END, start + 1) if start >= 0 else -1
    if end < 0:
        return frozenset(domains)
    for line in split_lines(text[start + len(DOMAINS_START):end]):
        if line.startswith("- "):
            domains.add(line[2:].strip().strip("`").strip())
    return frozenset(domains)


def subheader_errors(line: str, domains: frozenset[str]) -> list[tuple[str, str]]:
    """(rule, detail) for a `###` heading after the Highlights block that is not a known domain."""
    name = line[3:].strip()
    if name.lower() in VERB_SUBHEADERS:
        return [("verb-subheader", f"use a domain subheader, not a verb section: {line.rstrip()!r}")]
    if name not in domains:
        return [("unknown-subheader", f"not a domain listed in docs/contributing.md: {line.rstrip()!r}")]
    return []


def entry_errors(line: str) -> list[tuple[str, str]]:
    """(rule, detail) for every entry rule the `- ` line breaks."""
    text = line[2:].rstrip()
    links = list(LINK.finditer(text))
    sentence = text
    if links and links[-1].end() == len(text) and text[:links[-1].start()].endswith(" "):
        sentence = text[:links[-1].start() - 1]
        links = links[:-1]
    errors: list[tuple[str, str]] = []
    if links:
        errors.append(("link-not-last", f"a PR or issue link goes at the end, after one space: {text!r}"))
    if text.startswith("**"):
        errors.append(("bold-lead-in", f"start with the verb, not a bold label: {text!r}"))
    first = sentence.split(maxsplit=1)[0].strip(WORD_EDGES).lower() if sentence.strip() else ""
    if first in IMPERATIVES:
        errors.append(("imperative-verb", f"start with a past-tense verb or a subject with now: {text!r}"))
    if not sentence.endswith("."):
        errors.append(("no-final-period", f"the sentence does not end with a period: {sentence!r}"))
    if any(dash in line for dash in DASHES):
        errors.append(("dash", f"an em or en dash (use a comma, a colon or two entries): {text!r}"))
    if len(sentence) > MAX_ENTRY:
        errors.append(("too-long", f"sentence over {MAX_ENTRY} characters ({len(sentence)}): {sentence!r}"))
    return errors


def entries_errors(body: list[str], domains: frozenset[str]) -> list[tuple[str, str]]:
    """(rule, detail) for the entries and subheaders after the Highlights block, up to the next section."""
    span = block_span(body)
    start = span[1] if span is not None else (first_subsection(body) or 0)
    errors: list[tuple[str, str]] = []
    under_entry = False
    for line in body[start:]:
        if not line.strip():
            under_entry = False
        elif ENTRY.match(line):
            errors.extend(entry_errors(line))
            under_entry = True
        elif HEADING.match(line):
            if SUBSECTION.match(line):
                errors.extend(subheader_errors(line, domains))
            under_entry = False
        elif under_entry:
            errors.append(("two-line-entry", f"an entry is one line: {line.rstrip()!r}"))
            under_entry = False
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


def check_all(path: Path, entries: bool = False) -> int:
    text = read(path)
    if text is None:
        return 2
    domains = known_domains() if entries else frozenset()
    failed = 0
    for version, body in sections(text):
        if not is_checked(version):
            continue
        for error in block_errors(body):
            print(f"{path}: {version}: {error}")
            failed = 1
        for rule, detail in entries_errors(body, domains) if entries else []:
            print(f"{path}: {version}: {rule}: {detail}")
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
    if option == "--entries":
        return max(check_all(Path(arg), entries=True) for arg in argv[1:] or ["CHANGELOG.md"])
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

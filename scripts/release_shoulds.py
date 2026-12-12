#!/usr/bin/env python3
"""Read a release's unbuilt Shoulds and plan their ROADMAP.md rows (learning-loop R12), for scripts/release.sh.

    python3 scripts/release_shoulds.py --root DIR --version X.Y.Z --out FILE [--shoulds FILE] [--origin URL] [--dry-run]

Shoulds come from --shoulds FILE, one per line `R<n> | <title> | <issue url>` (blank
and `#` lines ignored), or else from a scan of <root>/internal-docs/specs/*/prd.md: a
requirement `- **R<n>** <text>` (continuation lines indented) whose text holds
`(SHOULD)` and a back-link `(not built in <x>: #<n>)` or `(not built in <x>: <issue
url>)`. `#<n>` resolves to `https://github.com/<owner>/<repo>/issues/<n>` from --origin,
which must then be a GitHub remote. The title is the requirement's first sentence.

A Should whose issue url already occurs in ROADMAP.md is skipped, so is a repeat. It
prints one `would move:` (with --dry-run) or `moving:` line per Should it adds and,
without --dry-run and with at least one, writes the whole new ROADMAP.md to --out
(ROADMAP.md itself is never touched here: release.sh moves the file into place after
its other edits). With nothing to add, --out stays empty.

Exit 0 done; 64 usage; 65 a malformed Shoulds line (file and line number named) or a
`#<n>` back-link without a GitHub origin; 66 an unreadable or non-UTF-8 Shoulds file, prd.md or ROADMAP.md. Ported from
the team's release script (its Shoulds step), as the Laravel pack ships it. Python 3.9+,
standard library only.
"""
from __future__ import annotations

import argparse
import os
import re
import sys
from pathlib import Path

HEADING = "## Unbuilt Shoulds"
REQ_START = re.compile(r"^\s*[-*] \*\*(R\d+)\*\*\s*(.*)$")
NOT_BUILT = re.compile(r"\(\s*not built\b[^()]*?(#\d+|https?://\S+?/issues/\d+)\s*\)", re.IGNORECASE)


class Refusal(Exception):
    def __init__(self, message: str, code: int = 65):
        super().__init__(message)
        self.code = code


def github_base(url: str):
    """https://github.com/<owner>/<repo> for a GitHub remote url (SSH or HTTPS), else None."""
    m = re.fullmatch(r"(?:git@github\.com:|ssh://git@github\.com/|https://(?:[^@/]+@)?github\.com/)([^/\s]+)/([^/\s]+?)(?:\.git)?/?",
                     url.strip())
    return f"https://github.com/{m.group(1)}/{m.group(2)}" if m else None


def title_of(text: str) -> str:
    plain = NOT_BUILT.sub("", text)
    plain = re.sub(r"\((?:MUST|SHOULD|COULD|WON'T)\)", "", plain)
    plain = " ".join(re.sub(r"[`*]", "", plain).replace("|", "/").split())
    title = re.split(r"(?<=[.!?])\s", plain, maxsplit=1)[0].rstrip(".")
    return title[:87].rstrip() + "..." if len(title) > 90 else title


def scanned_shoulds(root: Path, origin: str) -> list:
    """(R id, title, issue url) for every SHOULD with a not-built back-link in the specs."""
    found = []
    base = github_base(origin)
    for prd in sorted(root.glob("internal-docs/specs/*/prd.md")):
        blocks, cur = [], None
        try:
            prd_text = prd.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError) as error:
            raise Refusal(f"cannot read {prd}: {error}".splitlines()[0], 66)
        for line in prd_text.splitlines():
            m = REQ_START.match(line)
            if m:
                cur = [m.group(1), m.group(2)]
                blocks.append(cur)
            elif cur is not None and line.strip() and line[:1].isspace():
                cur[1] += " " + line.strip()
            else:
                cur = None
        for rid, text in blocks:
            marker = NOT_BUILT.search(text)
            if "(SHOULD)" not in text or not marker:
                continue
            ref = marker.group(1)
            if ref.startswith("#"):
                if not base:
                    raise Refusal(f"{prd}: {rid} links issue {ref}, but origin ({origin or 'none'}) is not a GitHub repository.")
                url = f"{base}/issues/{ref[1:]}"
            else:
                url = ref
            found.append((rid, title_of(text), url))
    return found


def listed_shoulds(path: Path) -> list:
    if not path.is_file() or not os.access(path, os.R_OK):
        raise Refusal(f"cannot read the Shoulds file {path}.", 66)
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except (OSError, UnicodeDecodeError) as error:
        raise Refusal(f"cannot read the Shoulds file {path}: {error}", 66)
    found = []
    for n, line in enumerate(lines, 1):
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        parts = [p.strip() for p in line.split("|")]
        if len(parts) != 3 or not re.fullmatch(r"R\d+", parts[0]) or not parts[1] or not re.fullmatch(r"https?://\S+", parts[2]):
            raise Refusal(f"{path}:{n}: expected 'R<n> | <title> | <issue url>', got: {line}")
        found.append(tuple(parts))
    return found


def listed(url: str, text: str) -> bool:
    """Whether the issue url occurs in the text as a whole url (`issues/1` is not `issues/12`).

    A full stop that ends a sentence (`.../issues/12.`) still counts; one that continues the url does not.
    """
    return re.search(re.escape(url) + r"(?![\w/#-])(?!\.[\w/#-])", text) is not None


def new_roadmap(roadmap: str, moves: list, version: str) -> str:
    eol = "\r\n" if "\r\n" in roadmap else "\n"
    rows = [f"| {rid} | {title} | {url} | {version} |" for rid, title, url in moves]
    ends = roadmap.endswith(eol)
    lines = roadmap.split(eol)
    if ends:
        lines.pop()
    stripped = [line.rstrip() for line in lines]
    if HEADING in stripped:
        start = stripped.index(HEADING)
        end = next((j for j in range(start + 1, len(lines)) if lines[j].startswith("## ")), len(lines))
        table = [j for j in range(start + 1, end) if lines[j].startswith("|")]
        if table:
            # Fit the rows to the existing table's columns, so the issue url stays visible.
            width = len(lines[table[0]].strip().strip("|").split("|"))
            fitted = []
            for rid, title, url in moves:
                cells = [rid, title, url, version][:width] if width >= 3 else [f"{rid} {title}", url]
                fitted.append("| " + " | ".join(cells + [""] * (width - len(cells))) + " |")
            at = table[-1] + 1
            lines[at:at] = fitted
        else:
            while end > start + 1 and not lines[end - 1].strip():
                end -= 1
            lines[end:end] = ["", "| Requirement | Title | Issue | Release |", "|---|---|---|---|", *rows]
    else:
        while lines and not lines[-1].strip():
            lines.pop()
        lines += ["", HEADING, "",
                  "Should requirements not built when a release was cut, each tracked by its `future-feature` issue.",
                  "", "| Requirement | Title | Issue | Release |", "|---|---|---|---|", *rows]
    return eol.join(lines) + (eol if ends or not roadmap else "")


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Plan the ROADMAP.md rows of a release's unbuilt Shoulds.")
    parser.add_argument("--root", required=True)
    parser.add_argument("--version", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--shoulds", default="")
    parser.add_argument("--origin", default="")
    parser.add_argument("--dry-run", action="store_true")
    try:
        args = parser.parse_args(argv)
    except SystemExit as exit_:
        return 64 if exit_.code else 0
    root = Path(args.root)
    try:
        candidates = listed_shoulds(Path(args.shoulds)) if args.shoulds else scanned_shoulds(root, args.origin)
    except Refusal as refusal:
        print(f"error: {refusal}", file=sys.stderr)
        return refusal.code
    if not candidates:
        return 0
    path = root / "ROADMAP.md"
    if path.is_symlink():
        print(f"error: {path} is a symlink; the release never writes through one. Replace it with the file.", file=sys.stderr)
        return 65
    try:
        roadmap = path.read_bytes().decode("utf-8") if path.exists() else "# Roadmap\n"
    except (OSError, UnicodeDecodeError) as error:
        print(f"error: cannot read {path}: {error}".splitlines()[0], file=sys.stderr)
        return 66
    moves = []
    for rid, title, url in candidates:
        if listed(url, roadmap) or any(url == m[2] for m in moves):
            continue
        moves.append((rid, title, url))
    for rid, title, url in moves:
        print(f"{'would move' if args.dry_run else 'moving'}: {rid} | {title} | {url}")
    if moves and not args.dry_run:
        Path(args.out).write_bytes(new_roadmap(roadmap, moves, args.version).encode("utf-8"))
    return 0


if __name__ == "__main__":
    sys.exit(main())

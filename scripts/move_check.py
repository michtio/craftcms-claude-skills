#!/usr/bin/env python3
"""Prove that text moved out of an agent into an on-demand reference is verbatim.

Spec 2026-11-30-context-optimisation, R6 and AC6. Each entry of the manifest
(default <repo>/scripts/data/moves.json) names one moved block:

    {"base": "<commit before the moves>",
     "moves": [{"from": "agents/<agent>.md",     # or skills/<name>/SKILL.md
                "base": "<optional commit for this move; overrides the top-level base>",
                "start": "<first line of the block>",
                "end": "<first line after the block>" | null,   # null: to end of file
                "to": "agents/references/<agent>/<topic>.md"}]}   # or skills/<name>/references/<file>

For every move the block is read from `git show <base>:<from>` (lines start up
to, not including, end) and must:
  - sit contiguously and byte-identical in the working-tree `to` file;
  - be gone from `from`: its start line no longer appears there as a line;
  - be replaced by a pointer line in `from` naming `<pack>/<to>` and the word
    stop (what to do when the reference is missing). For a move out of
    skills/<name>/SKILL.md the pointer may instead name `references/<file>`
    (the skill-relative path of `to`).

An empty, missing or unreadable manifest fails, as does an empty moves list.
Each failure prints one line naming the `from` file; a clean run prints one
summary line.

Usage:
    python3 scripts/move_check.py [--repo DIR] [--manifest PATH]

Exit 0 when every move holds, 1 on any failure.
Python 3.9+, standard library only.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent


def base_block(repo: Path, base: str, move: dict) -> tuple[str | None, str | None]:
    """Return (block, error) for one move, read from the base commit."""
    r = subprocess.run(["git", "show", f"{base}:{move['from']}"], cwd=repo,
                       capture_output=True, text=True)
    if r.returncode != 0:
        return None, f"not readable at {base}"
    lines = r.stdout.splitlines(keepends=True)
    stripped = [line.rstrip("\n") for line in lines]
    if move["start"] not in stripped:
        return None, f"start line {move['start']!r} not found at {base}"
    i = stripped.index(move["start"])
    if move.get("end") is None:
        j = len(lines)
    else:
        if move["end"] not in stripped[i + 1:]:
            return None, f"end line {move['end']!r} not found after the start at {base}"
        j = stripped.index(move["end"], i + 1)
    block = "".join(lines[i:j]).rstrip("\n")
    if not block:
        return None, "empty block"
    return block, None


def check_move(repo: Path, base: str, move: dict) -> list[str]:
    """Return one failure line per broken rule of one move."""
    src, to = move["from"], move["to"]
    tag = f"{src} -> {to}"
    block, err = base_block(repo, base, move)
    if err:
        return [f"FAIL {tag}: {err}"]
    errors = []
    ref = repo / to
    if not ref.is_file():
        errors.append(f"FAIL {tag}: reference missing")
    elif block not in ref.read_text(encoding="utf-8"):
        errors.append(f"FAIL {tag}: block {move['start']!r} is not in the reference verbatim and contiguous")
    now_path = repo / src
    if not now_path.is_file():
        errors.append(f"FAIL {tag}: {src} missing")
        return errors
    now = now_path.read_text(encoding="utf-8").splitlines()
    if move["start"] in now:
        errors.append(f"FAIL {tag}: start line {move['start']!r} is still in {src}")
    names = [f"<pack>/{to}"]
    parts = Path(src).parts
    if len(parts) == 3 and parts[0] == "skills" and parts[2] == "SKILL.md":
        prefix = f"skills/{parts[1]}/"
        if to.startswith(prefix + "references/"):
            names.append(to[len(prefix):])
    if not any(any(n in line for n in names) and "stop" in line.lower() for line in now):
        errors.append(f"FAIL {tag}: {src} has no pointer line naming {' or '.join(names)} that says stop")
    return errors


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n", 1)[0])
    ap.add_argument("--repo", type=Path, default=REPO)
    ap.add_argument("--manifest", type=Path)
    args = ap.parse_args()
    repo = args.repo.resolve()
    manifest = args.manifest or repo / "scripts" / "data" / "moves.json"
    try:
        data = json.loads(manifest.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        print(f"FAIL {manifest}: unreadable manifest ({exc.__class__.__name__})")
        return 1
    moves = data.get("moves") if isinstance(data, dict) else None
    base = data.get("base") if isinstance(data, dict) else None
    if not moves or not base:
        print(f"FAIL {manifest}: no base or no moves")
        return 1
    errors = []
    for move in moves:
        errors += check_move(repo, move.get("base") or base, move)
    for line in errors:
        print(line)
    if errors:
        return 1
    print(f"ok   {len(moves)} moved block(s) verbatim since {base[:7]}, each with a pointer line")
    return 0


if __name__ == "__main__":
    sys.exit(main())

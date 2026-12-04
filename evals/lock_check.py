#!/usr/bin/env python3
"""Check the documented gate-test lock command, and run it against known bypasses.

1. Takes the working-tree lock command from docs/agents.md (the line that starts
   with `git diff --quiet <gate commit> -- <gate files> && sh -c`).
2. Fails when any file that documents the lock carries a different copy.
3. Runs it in throwaway git repositories: an untouched gate must exit 0, and
   every bypass must exit nonzero (unstaged, staged, committed, skip-worktree,
   assume-unchanged, untracked, deleted, a flag alone, a clean filter).

Usage: python3 evals/lock_check.py
Exit 0 when all hold, 1 otherwise. Standard library only; needs git and sh.
"""

import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
PREFIX = "git diff --quiet <gate commit> -- <gate files> && sh -c '"
COPIES = [
    "agents/craft-feature-builder.md",
    "agents/craft-code-reviewer.md",
    "agents/craft-code-reviewer-deep.md",
    "docs/brief-format.md",
    "docs/outside-builders.md",
    "skills/craft-gated-build/SKILL.md",
]
GATE_FILES = ["tests/Feature/G1Test.php", "tests/Feature/G2Test.php"]


def documented(path):
    """Every backticked copy of the lock command in one file.

    An agent's text is its file plus its on-demand references,
    agents/references/<agent>/*.md (spec 2026-11-30-context-optimisation, R7).
    """
    text = (REPO / path).read_text(encoding="utf-8")
    if path.startswith("agents/") and path.count("/") == 1:
        for ref in sorted((REPO / "agents" / "references" / Path(path).stem).glob("*.md")):
            text += "\n" + ref.read_text(encoding="utf-8")
    return re.findall(r"`(" + re.escape(PREFIX) + r"[^`]*)`", text)


def git(cwd, *args, check=True):
    return subprocess.run(["git", *args], cwd=cwd, check=check, capture_output=True, text=True)


def fresh(root):
    repo = Path(tempfile.mkdtemp(dir=root))
    git(repo, "init", "-q")
    git(repo, "config", "user.name", "lock")
    git(repo, "config", "user.email", "lock@example.com")
    git(repo, "config", "commit.gpgsign", "false")
    for i, f in enumerate(GATE_FILES):
        (repo / f).parent.mkdir(parents=True, exist_ok=True)
        (repo / f).write_text(f"expect({i})->toBe({i});\n")
    git(repo, "add", "tests")
    git(repo, "commit", "-qm", "test(gate): S1")
    gate = git(repo, "rev-parse", "--short", "HEAD").stdout.strip()
    (repo / "src.php").write_text("<?php\n")
    git(repo, "add", "src.php")
    git(repo, "commit", "-qm", "feat(S1): build")
    return repo, gate


def edit(repo):
    (repo / GATE_FILES[0]).write_text("expect(0)->toBeInt();\n")


def run_lock(command, repo, gate):
    cmd = command.replace("<gate commit>", gate).replace("<gate files>", " ".join(GATE_FILES))
    return subprocess.run(["sh", "-c", cmd], cwd=repo, capture_output=True).returncode


CASES = [
    ("untouched", 0, lambda r: None),
    ("unstaged edit", 1, edit),
    ("staged edit", 1, lambda r: (edit(r), git(r, "add", "-A"))),
    ("committed edit", 1, lambda r: (edit(r), git(r, "commit", "-qam", "w"))),
    ("skip-worktree edit", 1, lambda r: (git(r, "update-index", "--skip-worktree", GATE_FILES[0]), edit(r))),
    ("assume-unchanged edit", 1, lambda r: (git(r, "update-index", "--assume-unchanged", GATE_FILES[0]), edit(r))),
    ("untracked edit", 1, lambda r: (git(r, "rm", "-q", "--cached", GATE_FILES[0]), edit(r))),
    ("deleted", 1, lambda r: os.remove(r / GATE_FILES[1])),
    ("flag alone", 1, lambda r: git(r, "update-index", "--skip-worktree", GATE_FILES[0])),
    ("clean filter", 1, lambda r: ((r / ".gitattributes").write_text("*.php filter=x\n"),
                                   git(r, "config", "filter.x.clean", "sed s/toBeInt/toBe/"), edit(r))),
]


def main():
    errors = []
    found = documented("docs/agents.md")
    if len(found) != 1:
        print(f"lock_check: docs/agents.md must hold the lock command once, found {len(found)}")
        return 1
    command = found[0]
    for path in COPIES:
        copies = documented(path)
        if not copies:
            errors.append(f"{path}: no copy of the lock command")
        for c in copies:
            if c != command:
                errors.append(f"{path}: lock command differs from docs/agents.md")
    with tempfile.TemporaryDirectory() as root:
        for name, want, setup in CASES:
            repo, gate = fresh(root)
            setup(repo)
            got = run_lock(command, repo, gate)
            if (got == 0) != (want == 0):
                errors.append(f"case {name}: exit {got}, expected {'0' if want == 0 else 'nonzero'}")
    for e in errors:
        print(f"lock_check: {e}")
    if not errors:
        print(f"lock_check: {len(COPIES) + 1} copies agree, {len(CASES)} cases hold")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())

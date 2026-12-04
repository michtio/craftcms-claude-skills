#!/usr/bin/env python3
"""Say whether the installed pack is the latest release (or origin/main for a clone). Prints one line.

    python3 scripts/pack_status.py [--pack DIR]

DIR defaults to the pack root this script lives in. A directory without `.git` is a release install: its
`.claude-plugin/plugin.json` version is compared with the latest release (`skills_inventory.latest_version`, which
honours CRAFTCMS_SKILLS_LATEST_VERSION). A directory with `.git` is a clone (path, --plugin-dir or install.sh link):
`origin/main` is fetched and compared with HEAD. Exit 3 and a line starting `stale` when behind; exit 0 and a line
starting `current` or `unknown` otherwise. Never writes a file in DIR beyond what `git fetch` stores in `.git`,
and never prints a traceback.
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from skills_inventory import is_below, latest_version  # noqa: E402

UPDATE_CMD = "claude plugin update craftcms-claude-skills@craftcms-claude-skills"


# =========================================================================
# Checks
# =========================================================================


def git(pack: Path, *args: str, timeout: int = 5) -> subprocess.CompletedProcess:
    """Run git in the pack, never prompting."""
    return subprocess.run(["git", "-C", str(pack), *args], capture_output=True, text=True, timeout=timeout,
                          env={**os.environ, "GIT_TERMINAL_PROMPT": "0"})


def release_status(pack: Path) -> tuple[str, int]:
    """Compare the installed plugin.json version with the latest release."""
    try:
        installed = str(json.loads((pack / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))["version"])
    except (OSError, ValueError, KeyError):
        return "unknown: installed version unreadable (.claude-plugin/plugin.json)", 0
    latest = latest_version(True)
    if latest is None:
        return f"unknown: latest release lookup failed (installed {installed})", 0
    if is_below(installed, latest):
        return f"stale: installed {installed}, latest {latest}; run `{UPDATE_CMD}`", 3
    return f"current: {installed}", 0


def clone_status(pack: Path) -> tuple[str, int]:
    """Compare HEAD with origin/main."""
    try:
        if git(pack, "remote", "get-url", "origin").returncode != 0:
            return "unknown: clone has no origin remote", 0
        if git(pack, "fetch", "--quiet", "origin", "main").returncode != 0:
            return "unknown: fetch of origin main failed", 0
        head = git(pack, "rev-parse", "HEAD")
        remote = git(pack, "rev-parse", "origin/main")
        if head.returncode != 0 or remote.returncode != 0:
            return "unknown: HEAD or origin/main unresolved", 0
        h, r = head.stdout.strip(), remote.stdout.strip()
        if git(pack, "merge-base", "--is-ancestor", r, h).returncode == 0:
            return f"current: {h[:7]}", 0
        return f"stale: installed {h[:7]}, origin/main {r[:7]}; run `git -C {pack} pull --ff-only`", 3
    except (OSError, subprocess.SubprocessError) as exc:
        return f"unknown: git unavailable ({type(exc).__name__})", 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--pack", default=str(Path(__file__).resolve().parent.parent))
    pack = Path(parser.parse_args().pack)
    try:
        line, code = clone_status(pack) if (pack / ".git").exists() else release_status(pack)
    except Exception as exc:  # noqa: BLE001 - the contract is one line, never a traceback
        line, code = f"unknown: {type(exc).__name__}", 0
    print(line)
    return code


if __name__ == "__main__":
    sys.exit(main())

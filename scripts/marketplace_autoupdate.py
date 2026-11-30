#!/usr/bin/env python3
"""Turn on auto-update for the craftcms-claude-skills marketplace in the user settings file.

Sets `"autoUpdate": true` on the `craftcms-claude-skills` entry of `extraKnownMarketplaces` in
settings.json in $CLAUDE_CONFIG_DIR (default ~/.claude), merging: every other key is kept, and the entry's `source` is kept (or added
as the GitHub repo when missing). The original bytes are saved to `settings.json.bak` first, and the
new file is written to a temp file in the same directory and renamed over the old one. A file that is
not valid JSON, or whose top level is not an object, is refused and left untouched (exit 1). When the
entry already has auto-update on, nothing is written.

`craft-project-setup` runs this only after the user's yes. CRAFTCMS_SKILLS_SETTINGS_FILE overrides the
settings path for tests only.

    python3 scripts/marketplace_autoupdate.py
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

from settings_io import SettingsError, read_settings, write_settings

MARKETPLACE = "craftcms-claude-skills"
SOURCE = {"source": "github", "repo": "michtio/craftcms-claude-skills"}


def run() -> int:
    conf = os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude"
    path = Path(os.environ.get("CRAFTCMS_SKILLS_SETTINGS_FILE") or Path(conf) / "settings.json")
    try:
        loaded = read_settings(path)  # writes through a symlinked settings.json, never replaces the link
    except SettingsError as exc:
        print(str(exc), file=sys.stderr)
        return 1
    path, settings = loaded.path, loaded.data
    markets = settings.get("extraKnownMarketplaces", {})
    entry = markets.get(MARKETPLACE, {}) if isinstance(markets, dict) else None
    if not isinstance(entry, dict):
        print(f"{path}: unexpected structure (expected objects); nothing written.", file=sys.stderr)
        return 1
    if entry.get("autoUpdate") is True and "source" in entry:
        print(f"Auto-update is already on for {MARKETPLACE} in {path}.")
        return 0

    entry.setdefault("source", SOURCE)
    entry["autoUpdate"] = True
    markets[MARKETPLACE] = entry
    settings["extraKnownMarketplaces"] = markets

    write_settings(loaded, settings)  # timestamped backup first, then an atomic write that refuses a concurrent change
    print(f"Auto-update turned on for {MARKETPLACE} in {path}.")
    return 0


def main() -> int:
    try:
        return run()
    except (OSError, RuntimeError) as exc:
        print(f"marketplace_autoupdate: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())

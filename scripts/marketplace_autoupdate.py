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

import json
import os
import sys
import tempfile
import time
from pathlib import Path

MARKETPLACE = "craftcms-claude-skills"
SOURCE = {"source": "github", "repo": "michtio/craftcms-claude-skills"}


def write_atomic(path: Path, data: bytes, expect: os.stat_result | None = None) -> None:
    """Write DATA to a temp file beside PATH, then rename it over PATH.

    With EXPECT (the stat taken at read time), refuses when the file's mtime or size changed since.
    """
    fd, tmp = tempfile.mkstemp(prefix=path.name + ".", suffix=".tmp", dir=path.parent)
    try:
        with os.fdopen(fd, "wb") as fh:
            fh.write(data)
            fh.flush()
            os.fsync(fh.fileno())
        if expect is not None:
            now = path.stat()
            if (now.st_mtime_ns, now.st_size) != (expect.st_mtime_ns, expect.st_size):
                raise RuntimeError(f"{path} changed while it was being updated; nothing written. Run it again.")
        if path.exists():
            os.chmod(tmp, path.stat().st_mode & 0o777)
        os.replace(tmp, path)
    except BaseException:
        Path(tmp).unlink(missing_ok=True)
        raise


def run() -> int:
    conf = os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude"
    path = Path(os.environ.get("CRAFTCMS_SKILLS_SETTINGS_FILE") or Path(conf) / "settings.json")
    path = Path(os.path.realpath(path))  # write through a symlinked settings.json, never replace the link
    raw = path.read_bytes() if path.exists() else None
    before = path.stat() if raw is not None else None
    try:
        settings = json.loads(raw) if raw is not None else {}
    except ValueError as exc:
        print(f"{path} is not valid JSON ({exc}); nothing written.", file=sys.stderr)
        return 1
    markets = settings.get("extraKnownMarketplaces", {}) if isinstance(settings, dict) else None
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

    path.parent.mkdir(parents=True, exist_ok=True)
    if raw is not None:
        # Timestamped, so an earlier backup is never overwritten with already-modified content.
        write_atomic(path.with_name(f"{path.name}.bak-{time.strftime('%Y%m%d%H%M%S')}"), raw)
    write_atomic(path, (json.dumps(settings, indent=2, ensure_ascii=False) + "\n").encode("utf-8"), before)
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

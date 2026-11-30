"""Shared helpers for the scripts that change a Claude Code settings file.

Used by `marketplace_autoupdate.py` and `skills_inventory.py apply`. Standard library only.

- `read_settings(path)` resolves a symlink (the link is written through, never replaced), reads the bytes and the
  stat, and parses a JSON object. A file that is not valid JSON, or whose top level is not an object, raises
  `SettingsError` naming the file; a missing file reads as `{}`.
- `write_settings(loaded, settings)` saves the original bytes to a timestamped backup beside the file first (when the
  file existed), then writes the new JSON through `write_atomic`, which refuses when the file changed since it was read.
"""
from __future__ import annotations

import json
import os
import tempfile
import time
from dataclasses import dataclass
from pathlib import Path


class SettingsError(Exception):
    """A settings file that cannot be changed safely; the message names the file."""


@dataclass
class Loaded:
    """A settings file as read: real path, original bytes (None when missing), stat at read time and parsed object."""

    path: Path
    raw: bytes | None
    stat: os.stat_result | None
    data: dict


def write_atomic(path: Path, data: bytes, expect: os.stat_result | None = None) -> None:
    """Write DATA to a temp file beside PATH, fsync it, then rename it over PATH.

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


def read_settings(path: Path) -> Loaded:
    """Read the settings file at PATH (through a symlink) as a JSON object; raise SettingsError when it is not one."""
    real = Path(os.path.realpath(path))
    raw = real.read_bytes() if real.exists() else None
    stat = real.stat() if raw is not None else None
    if raw is None:
        return Loaded(real, None, None, {})
    try:
        data = json.loads(raw)
    except ValueError as exc:
        raise SettingsError(f"{real} is not valid JSON ({exc}); nothing written.") from exc
    if not isinstance(data, dict):
        raise SettingsError(f"{real}: the top level is not a JSON object; nothing written.")
    return Loaded(real, raw, stat, data)


def backup_path(path: Path) -> Path:
    """A new timestamped backup path beside PATH that does not exist yet (an earlier backup is never overwritten)."""
    base = path.with_name(f"{path.name}.bak-{time.strftime('%Y%m%d%H%M%S')}")
    candidate, n = base, 1
    while candidate.exists():
        candidate = base.with_name(f"{base.name}-{n}")
        n += 1
    return candidate


def write_settings(loaded: Loaded, settings: dict) -> Path | None:
    """Back up the original bytes (when the file existed), then write SETTINGS atomically. Returns the backup path."""
    loaded.path.parent.mkdir(parents=True, exist_ok=True)
    backup = None
    if loaded.raw is not None:
        now = loaded.path.stat()
        if (now.st_mtime_ns, now.st_size) != (loaded.stat.st_mtime_ns, loaded.stat.st_size):
            raise RuntimeError(f"{loaded.path} changed while it was being updated; nothing written. Run it again.")
        backup = backup_path(loaded.path)
        write_atomic(backup, loaded.raw)
    write_atomic(loaded.path, (json.dumps(settings, indent=2, ensure_ascii=False) + "\n").encode("utf-8"), loaded.stat)
    return backup

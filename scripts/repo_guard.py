#!/usr/bin/env python3
"""Snapshot the real repository's control files before an outside builder, compare after.

Usage:
    python3 scripts/repo_guard.py snapshot <repo> <snapshot-dir>
    python3 scripts/repo_guard.py check <repo> <snapshot-dir> --digest <sha256> [--restore]
    python3 scripts/repo_guard.py --self-test

Guarded, all found the way git finds them (a `.git` file's gitdir line; a
`commondir` file in the git directory, whether `.git` is a folder or a file):
  - `.git` itself: its type (folder or file) and, for a file, its bytes;
  - the git directory's HEAD, config, config.worktree, commondir and gitdir files
    (present or absent: a builder that adds one is caught);
  - the common git directory's config, hooks/ and info/;
  - every submodule git directory under modules/: its config, hooks/ and info/;
  - the working-tree folders .ddev/, .claude/ and .vibe/.
The script reads files only and never runs git, so it is safe before any git
command: a changed core.fsmonitor, hook, filter or commondir cannot run through it.
The paths are fixed at snapshot time and stored in the manifest, so a commondir a
builder adds later cannot move what check looks at.

A `.git` that is a symlink at snapshot time is refused: snapshot exits 2 with a
message naming the symlink (resolve it to a real folder first).

snapshot copies every guarded entry into <snapshot-dir> (symlinks stay links,
never followed), writes a manifest of SHA-256 hashes, modes and link targets, and
prints `snapshot folder: <path>` and `snapshot digest: <sha256>`. Keep the digest
in the caller's own record, outside every folder a builder can reach: the builder
runs as the same user and could rewrite the snapshot folder.

check rebuilds the manifest from the stored paths, verifies the snapshot against
the digest, and prints each differing path. When `.git` changed type (a folder
became a file or a symlink, or the reverse), it reports that and refuses to
restore anything: a restore would write through the builder's new `.git`. With
--restore, every other differing entry is removed (a symlink is unlinked, never
followed) and recreated from the snapshot, after the saved copies are verified
against the manifest.

The guard sees writes only at the moment check runs; rerun it before each step
that trusts the real repository.

Exit codes: 0 unchanged, 1 a difference (restored or not, the builder failed),
a refused restore, or a snapshot that fails its digest, 2 usage error or a
refused snapshot. Standard library only.
"""

import contextlib
import hashlib
import io
import json
import os
import shutil
import stat
import subprocess
import sys
import tempfile

USAGE = ("usage: repo_guard.py snapshot <repo> <snapshot-dir>\n"
         "       repo_guard.py check <repo> <snapshot-dir> --digest <sha256> [--restore]")
WORKTREE_ROOTS = [".ddev", ".claude", ".vibe"]
GITDIR_FILES = ["HEAD", "config", "config.worktree", "commondir", "gitdir"]
MANIFEST = "manifest.json"
COPY = "copy"


class Refused(Exception):
    pass


def read_line(path):
    with open(path, encoding="utf-8", errors="surrogateescape") as fh:
        return fh.readline().strip()


def git_dirs(repo):
    """(git dir, common git dir), read from files only, as git resolves them."""
    dot = os.path.join(repo, ".git")
    if os.path.islink(dot):
        raise Refused(f"{dot} is a symlink; refusing to guard through it (resolve it to a real folder first)")
    if os.path.isdir(dot):
        gitdir = dot
    elif os.path.isfile(dot):
        line = read_line(dot)
        if not line.startswith("gitdir:"):
            raise Refused(f"{dot}: no gitdir line")
        gitdir = os.path.normpath(os.path.join(repo, line[len("gitdir:"):].strip()))
    else:
        raise Refused(f"{repo}: no .git")
    common = gitdir
    cfile = os.path.join(gitdir, "commondir")
    if os.path.isfile(cfile) and not os.path.islink(cfile):
        common = os.path.normpath(os.path.join(gitdir, read_line(cfile)))
    return gitdir, common


def roots(repo):
    """{label: [absolute path, kind]}; kind 'full' or 'modules' (config, hooks, info only)."""
    repo = os.path.abspath(repo)
    gitdir, common = git_dirs(repo)
    out = {".git": [os.path.join(repo, ".git"), "self"]}
    for n in GITDIR_FILES:
        out[f"gitdir/{n}"] = [os.path.join(gitdir, n), "full"]
    for n in ("config", "hooks", "info"):
        out[f"common/{n}"] = [os.path.join(common, n), "full"]
    out["common/modules"] = [os.path.join(common, "modules"), "modules"]
    for n in WORKTREE_ROOTS:
        out[n] = [os.path.join(repo, n), "full"]
    # One path may sit under two labels (git dir == common dir): keep the first.
    seen, unique = set(), {}
    for label, (path, kind) in out.items():
        if path not in seen:
            seen.add(path)
            unique[label] = [path, kind]
    return unique


def entry(path, with_hash=True):
    st = os.lstat(path)
    if stat.S_ISLNK(st.st_mode):
        return {"type": "link", "target": os.readlink(path)}
    if stat.S_ISDIR(st.st_mode):
        return {"type": "dir", "mode": stat.S_IMODE(st.st_mode)}
    if stat.S_ISREG(st.st_mode):
        e = {"type": "file", "mode": stat.S_IMODE(st.st_mode)}
        if with_hash:
            h = hashlib.sha256()
            with open(path, "rb") as fh:
                for chunk in iter(lambda: fh.read(1 << 20), b""):
                    h.update(chunk)
            e["sha256"] = h.hexdigest()
        return e
    return {"type": "other", "mode": st.st_mode}


def in_modules(rel):
    """True for a modules/ entry that is guarded: a config file, or hooks/ or info/ and below."""
    parts = rel.split(os.sep)
    if "objects" in parts:
        return False
    return parts[-1] == "config" or any(p in ("hooks", "info") for p in parts[1:])


def scan(root, kind):
    """{relative path: entry} for one guarded root; {} when it is absent."""
    if not os.path.lexists(root):
        return {}
    if kind == "self":
        e = entry(root)
        if e["type"] == "dir":
            e.pop("mode")
        return {".": e}
    found = {".": entry(root)}
    if found["."]["type"] != "dir":
        return found
    for dirpath, dirnames, filenames in os.walk(root, followlinks=False):
        if kind == "modules":
            dirnames[:] = [d for d in dirnames if d != "objects"]
        for name in sorted(dirnames + filenames):
            full = os.path.join(dirpath, name)
            rel = os.path.relpath(full, root)
            if kind == "modules" and not in_modules(rel):
                continue
            found[rel] = entry(full)
    return found


def manifest_from(paths):
    return {label: scan(path, kind) for label, (path, kind) in sorted(paths.items())}


def digest(data):
    return hashlib.sha256(json.dumps(data, sort_keys=True).encode()).hexdigest()


def copy_path(snap, label, rel):
    return os.path.normpath(os.path.join(snap, COPY, label.replace("/", "_"), rel))


def remove(path):
    if os.path.islink(path) or (os.path.lexists(path) and not os.path.isdir(path)):
        os.unlink(path)
    elif os.path.isdir(path):
        shutil.rmtree(path)


NOFOLLOW = getattr(os, "O_NOFOLLOW", 0)


def place(src, dest, e):
    """Recreate one entry at dest from src (or as an empty folder), never writing through a symlink.

    dest must not exist, except as a real folder for a folder entry. Files are
    created with O_CREAT | O_EXCL | O_NOFOLLOW, so a symlink planted at dest makes
    the call fail instead of writing through it; modes are set on the open file
    descriptor. A folder above dest swapped for a symlink between the caller's
    check and this call is the remaining race (see the reference).
    """
    if e["type"] == "dir":
        if not os.path.isdir(dest) or os.path.islink(dest):
            os.mkdir(dest)
        fd = os.open(dest, os.O_RDONLY | NOFOLLOW | getattr(os, "O_DIRECTORY", 0))
        try:
            os.fchmod(fd, e["mode"])
        finally:
            os.close(fd)
    elif e["type"] == "link":
        os.symlink(e["target"], dest)
    elif e["type"] == "file":
        sfd = os.open(src, os.O_RDONLY | NOFOLLOW)
        with os.fdopen(sfd, "rb") as fh:
            data = memoryview(fh.read())
        fd = os.open(dest, os.O_WRONLY | os.O_CREAT | os.O_EXCL | NOFOLLOW, 0o600)
        try:
            while data:
                data = data[os.write(fd, data):]
            os.fchmod(fd, e["mode"])
        finally:
            os.close(fd)


def no_link_between(root, path):
    """True when no folder between root and path (exclusive) is a symlink."""
    rel = os.path.relpath(os.path.dirname(path), root)
    cur = root
    if rel == ".":
        return True
    for part in rel.split(os.sep):
        cur = os.path.join(cur, part)
        if os.path.islink(cur):
            return False
    return True


def snapshot(repo, snap):
    paths = roots(repo)
    os.makedirs(snap, exist_ok=True)
    if os.listdir(snap):
        raise Refused(f"{snap} is not empty")
    data = manifest_from(paths)
    for label, (path, kind) in paths.items():
        if kind == "self":
            if data[label] and data[label]["."]["type"] == "file":
                os.makedirs(os.path.dirname(copy_path(snap, label, ".")), exist_ok=True)
                shutil.copy2(path, copy_path(snap, label, "."))
            continue
        for rel in sorted(data[label]):
            dest = copy_path(snap, label, rel)
            os.makedirs(os.path.dirname(dest), exist_ok=True)
            place(os.path.normpath(os.path.join(path, rel)), dest, data[label][rel])
    record = {"paths": paths, "entries": data}
    if manifest_from(paths) != data:
        raise Refused("the guarded files changed while the snapshot was taken; run it again")
    with open(os.path.join(snap, MANIFEST), "w", encoding="utf-8") as fh:
        json.dump(record, fh, sort_keys=True)
    print(f"snapshot folder: {os.path.abspath(snap)}")
    print(f"snapshot digest: {digest(record)}")
    return 0


def copies_match(snap, record):
    for label, ents in record["entries"].items():
        for rel, e in ents.items():
            if record["paths"][label][1] == "self" and e["type"] != "file":
                continue
            p = copy_path(snap, label, rel)
            if not os.path.lexists(p) or entry(p) != e:
                return False
    return True


def check(repo, snap, want, restore):
    try:
        with open(os.path.join(snap, MANIFEST), encoding="utf-8") as fh:
            record = json.load(fh)
    except (OSError, ValueError) as err:
        print(f"repo_guard: snapshot unreadable ({err}); restore by hand from version control and tell the user")
        return 1
    if digest(record) != want:
        print("repo_guard: snapshot manifest does not match the digest (tampered); restore by hand and tell the user")
        return 1
    paths, saved = record["paths"], record["entries"]
    now = manifest_from(paths)
    old_git, new_git = saved[".git"].get(".", {}), now[".git"].get(".", {})
    if old_git.get("type") != new_git.get("type"):
        print(f"repo_guard: changed: {paths['.git'][0]} changed type "
              f"({old_git.get('type', 'absent')} -> {new_git.get('type', 'absent')})")
        print("repo_guard: FAILED: .git changed type; nothing restored (a restore would write through it). "
              "Restore .git by hand and tell the user")
        return 1
    diffs = []
    for label in sorted(saved):
        a, b = saved[label], now.get(label, {})
        for rel in sorted(set(a) | set(b)):
            if a.get(rel) != b.get(rel):
                diffs.append((label, rel))
                print(f"repo_guard: changed: {os.path.normpath(os.path.join(paths[label][0], rel))}")
    if not diffs:
        print("repo_guard: unchanged")
        return 0
    if restore:
        if not copies_match(snap, record):
            print("repo_guard: snapshot copies do not match the manifest (tampered); restore by hand and tell the user")
            return 1
        # Parents sort before children, so a folder replaced by a link is fixed before its contents.
        for label, rel in sorted(diffs, key=lambda d: (d[0], -1 if d[1] == "." else d[1].count(os.sep), d[1])):
            root, _kind = paths[label]
            target = os.path.normpath(os.path.join(root, rel))
            if not no_link_between(os.path.dirname(root) if rel == "." else root, target):
                print(f"repo_guard: refusing to restore {target}: a folder above it is a symlink")
                return 1
            e = saved[label].get(rel)
            if os.path.lexists(target) and not (e and e["type"] == "dir" and os.path.isdir(target)
                                                and not os.path.islink(target)):
                remove(target)
            if e:
                os.makedirs(os.path.dirname(target), exist_ok=True)
                place(copy_path(snap, label, rel), target, e)
            print(f"repo_guard: restored: {target}")
        if manifest_from(paths) != saved:
            print("repo_guard: restore incomplete; tell the user")
            return 1
    print("repo_guard: FAILED: the builder changed the real repository")
    return 1


def self_test():
    """Snapshot, tamper, detect, restore, re-check, in a throwaway repository."""
    with tempfile.TemporaryDirectory() as tmp:
        repo = os.path.join(tmp, "repo")
        subprocess.run(["git", "init", "-q", repo], check=True)
        os.makedirs(os.path.join(repo, ".ddev"))
        with open(os.path.join(repo, ".ddev", "config.yaml"), "w") as fh:
            fh.write("name: x\n")
        snap = os.path.join(tmp, "snap")
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            snapshot(repo, snap)
        want = buf.getvalue().split()[-1]
        failures = []
        with contextlib.redirect_stdout(io.StringIO()):
            if check(repo, snap, want, False) != 0:
                failures.append("untouched repository reported as changed")
            with open(os.path.join(repo, ".git", "config"), "a") as fh:
                fh.write("[core]\n\tfsmonitor = ./evil\n")
            hook = os.path.join(repo, ".git", "hooks", "post-merge")
            with open(hook, "w") as fh:
                fh.write("#!/bin/sh\n")
            with open(os.path.join(repo, ".git", "commondir"), "w") as fh:
                fh.write(tmp + "\n")
            shutil.rmtree(os.path.join(repo, ".ddev"))
            os.symlink("/", os.path.join(repo, ".ddev"))
            os.makedirs(os.path.join(repo, ".claude"))
            with open(os.path.join(repo, ".claude", "settings.json"), "w") as fh:
                fh.write("{}\n")
            if check(repo, snap, want, False) != 1:
                failures.append("tampering not detected")
            if check(repo, snap, "0" * 64, True) != 1 or not os.path.exists(hook):
                failures.append("a wrong digest must refuse to restore")
            if check(repo, snap, want, True) != 1:
                failures.append("restore run must still report the failure")
            if check(repo, snap, want, False) != 0:
                failures.append("restore did not bring the repository back")
        for f in failures:
            print(f"repo_guard self-test: {f}")
        if not failures:
            print("repo_guard self-test: 5 cases hold")
        return 1 if failures else 0


def main(argv):
    args = argv[1:]
    try:
        if args == ["--self-test"]:
            return self_test()
        if len(args) == 3 and args[0] == "snapshot":
            try:
                return snapshot(args[1], args[2])
            except Refused as err:
                print(f"repo_guard: {err}", file=sys.stderr)
                return 2
        if len(args) in (5, 6) and args[0] == "check" and args[3] == "--digest" and args[5:] in ([], ["--restore"]):
            return check(args[1], args[2], args[4], bool(args[5:]))
    except OSError as err:
        print(f"repo_guard: {err}; tell the user", file=sys.stderr)
        return 1
    print(USAGE, file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))

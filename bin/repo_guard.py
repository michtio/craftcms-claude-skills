#!/usr/bin/env python3
"""Snapshot the real repository's control files before an outside builder, compare after.

Usage:
    python3 bin/repo_guard.py snapshot <repo> <snapshot-dir>
    python3 bin/repo_guard.py check <repo> <snapshot-dir> --digest <sha256> [--restore]
    python3 bin/repo_guard.py --self-test

Guarded: the git directory's config, hooks/ and info/ (for a linked worktree,
the common git directory's, plus the worktree's own config.worktree), and the
working-tree folders .ddev/, .claude/ and .vibe/. The script reads files only and
never runs git, so it is safe before any git command: a changed core.fsmonitor,
hook or filter cannot run through it.

snapshot copies every guarded path into <snapshot-dir> (symlinks stay links,
never followed), writes a manifest of SHA-256 hashes, modes and link targets, and
prints `snapshot folder: <path>` and `snapshot digest: <sha256>`. Keep that digest in the caller's own record,
outside every folder a builder can reach: the builder runs as the same user and
could rewrite the snapshot folder.

check rebuilds the manifest from the repository, verifies the snapshot against
the digest, and prints each differing path. With --restore, every guarded root
that differs is removed (a symlink is unlinked, never followed) and copied back
from the snapshot, after each saved copy is verified against the manifest.

Exit codes: 0 unchanged, 1 a difference (restored or not, the builder failed)
or a snapshot that fails its digest, 2 usage error. Standard library only.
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
MANIFEST = "manifest.json"
COPY = "copy"


def git_dirs(repo):
    """(git dir, common git dir), read from files only."""
    dot = os.path.join(repo, ".git")
    if os.path.islink(dot):
        raise SystemExit(f"repo_guard: {dot} is a symlink; refusing")
    if os.path.isdir(dot):
        return dot, dot
    if not os.path.isfile(dot):
        raise SystemExit(f"repo_guard: {repo}: no .git")
    with open(dot, encoding="utf-8") as fh:
        line = fh.readline().strip()
    if not line.startswith("gitdir:"):
        raise SystemExit(f"repo_guard: {dot}: no gitdir line")
    gitdir = os.path.normpath(os.path.join(repo, line[len("gitdir:"):].strip()))
    common = gitdir
    cfile = os.path.join(gitdir, "commondir")
    if os.path.isfile(cfile):
        with open(cfile, encoding="utf-8") as fh:
            common = os.path.normpath(os.path.join(gitdir, fh.readline().strip()))
    return gitdir, common


def roots(repo):
    """{label: absolute path} of every guarded root."""
    repo = os.path.abspath(repo)
    gitdir, common = git_dirs(repo)
    out = {f"git:{n}": os.path.join(common, n) for n in ("config", "hooks", "info")}
    if gitdir != common:
        out["git:config.worktree"] = os.path.join(gitdir, "config.worktree")
    for n in WORKTREE_ROOTS:
        out[n] = os.path.join(repo, n)
    return out


def entry(path):
    st = os.lstat(path)
    if stat.S_ISLNK(st.st_mode):
        return {"type": "link", "target": os.readlink(path)}
    if stat.S_ISDIR(st.st_mode):
        return {"type": "dir", "mode": stat.S_IMODE(st.st_mode)}
    if stat.S_ISREG(st.st_mode):
        h = hashlib.sha256()
        with open(path, "rb") as fh:
            for chunk in iter(lambda: fh.read(1 << 20), b""):
                h.update(chunk)
        return {"type": "file", "mode": stat.S_IMODE(st.st_mode), "sha256": h.hexdigest()}
    return {"type": "other", "mode": st.st_mode}


def scan(root):
    """{relative path: entry} for one guarded root; {} when it is absent."""
    if not os.path.lexists(root):
        return {}
    found = {".": entry(root)}
    if found["."]["type"] != "dir":
        return found
    for dirpath, dirnames, filenames in os.walk(root, followlinks=False):
        for name in sorted(dirnames + filenames):
            full = os.path.join(dirpath, name)
            found[os.path.relpath(full, root)] = entry(full)
    return found


def manifest(repo):
    return {label: scan(path) for label, path in sorted(roots(repo).items())}


def digest(data):
    return hashlib.sha256(json.dumps(data, sort_keys=True).encode()).hexdigest()


def remove(path):
    if os.path.islink(path) or (os.path.lexists(path) and not os.path.isdir(path)):
        os.unlink(path)
    elif os.path.isdir(path):
        shutil.rmtree(path)


def snapshot(repo, snap):
    os.makedirs(snap, exist_ok=True)
    if os.listdir(snap):
        raise SystemExit(f"repo_guard: {snap} is not empty")
    data = manifest(repo)
    for label, path in roots(repo).items():
        if data[label]:
            dest = os.path.join(snap, COPY, label.replace(":", "_"))
            os.makedirs(os.path.dirname(dest), exist_ok=True)
            if data[label]["."]["type"] == "dir":
                shutil.copytree(path, dest, symlinks=True)
            elif data[label]["."]["type"] == "link":
                os.symlink(os.readlink(path), dest)
            else:
                shutil.copy2(path, dest)
    if manifest_of_copy(snap, data) != data:
        raise SystemExit("repo_guard: the guarded files changed while the snapshot was taken; run it again")
    with open(os.path.join(snap, MANIFEST), "w", encoding="utf-8") as fh:
        json.dump(data, fh, sort_keys=True)
    print(f"snapshot folder: {os.path.abspath(snap)}")
    print(f"snapshot digest: {digest(data)}")
    return 0


def manifest_of_copy(snap, data):
    return {label: scan(os.path.join(snap, COPY, label.replace(":", "_"))) for label in data}


def check(repo, snap, want, restore):
    try:
        with open(os.path.join(snap, MANIFEST), encoding="utf-8") as fh:
            saved = json.load(fh)
    except (OSError, ValueError) as err:
        print(f"repo_guard: snapshot unreadable ({err}); restore by hand from version control and tell the user")
        return 1
    if digest(saved) != want:
        print("repo_guard: snapshot manifest does not match the digest (tampered); restore by hand and tell the user")
        return 1
    now = manifest(repo)
    changed = []
    for label in sorted(set(saved) | set(now)):
        a, b = saved.get(label, {}), now.get(label, {})
        diffs = sorted(p for p in set(a) | set(b) if a.get(p) != b.get(p))
        if diffs:
            changed.append(label)
            base = roots(repo)[label]
            for p in diffs:
                print(f"repo_guard: changed: {os.path.normpath(os.path.join(base, p))}")
    if not changed:
        print("repo_guard: unchanged")
        return 0
    if restore:
        if manifest_of_copy(snap, saved) != saved:
            print("repo_guard: snapshot copies do not match the manifest (tampered); restore by hand and tell the user")
            return 1
        targets = roots(repo)
        for label in changed:
            src = os.path.join(snap, COPY, label.replace(":", "_"))
            remove(targets[label])
            if saved[label]:
                kind = saved[label]["."]["type"]
                if kind == "dir":
                    shutil.copytree(src, targets[label], symlinks=True)
                elif kind == "link":
                    os.symlink(os.readlink(src), targets[label])
                else:
                    shutil.copy2(src, targets[label])
            print(f"repo_guard: restored: {targets[label]}")
        if manifest(repo) != saved:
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
    if args == ["--self-test"]:
        return self_test()
    if len(args) == 3 and args[0] == "snapshot":
        return snapshot(args[1], args[2])
    if len(args) in (5, 6) and args[0] == "check" and args[3] == "--digest" and args[5:] in ([], ["--restore"]):
        return check(args[1], args[2], args[4], bool(args[5:]))
    print(USAGE, file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))

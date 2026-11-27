#!/usr/bin/env python3
"""Make an outside builder's throwaway clone of the real repository at the gate commit.

Usage:
    python3 scripts/make_clone.py <repo> <gate-commit> <dest>

Clones <repo> into <dest> (which must not exist) with `git clone --no-local`,
no template (so no template hooks), hooks and fsmonitor off, and checks out a
`gated-build` branch at <gate-commit>. Both the fetch and the push URL of
`origin` are set to a dead value, /dev/null/no-push. Reflogs are removed, reflog
writes are turned off, and FETCH_HEAD and ORIG_HEAD are deleted, so no string
naming the real repository remains in <dest>/.git outside objects/; the script
verifies that and fails when one does.

Prints the absolute <dest> path and exits 0. Exit 1 when git fails or a trace of
the real path remains (the clone is removed), 2 on a usage error. Standard
library only. See skills/craft-gated-build/references/outside-builder-isolation.md.
"""

import os
import shutil
import subprocess
import sys

USAGE = "usage: make_clone.py <repo> <gate-commit> <dest>"
DEAD = "/dev/null/no-push"
SAFE = ["-c", "core.fsmonitor=false", "-c", "core.hooksPath=/dev/null"]


def git(*args, cwd=None):
    env = {**os.environ, "GIT_NO_LAZY_FETCH": "1", "GIT_TERMINAL_PROMPT": "0"}
    for var in ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE"):
        env.pop(var, None)
    r = subprocess.run(["git", *SAFE, *args], cwd=cwd, capture_output=True, text=True, env=env,
                       stdin=subprocess.DEVNULL)
    if r.returncode != 0:
        raise RuntimeError(f"git {' '.join(args[:2])} exited {r.returncode}: {r.stderr.strip()}")
    return r.stdout.strip()


def traces(dest, needles):
    """Files under dest/.git (outside objects/) that contain a needle."""
    gitdir = os.path.join(dest, ".git")
    hits = []
    for dirpath, dirnames, filenames in os.walk(gitdir):
        if os.path.relpath(dirpath, gitdir) == ".":
            dirnames[:] = [d for d in dirnames if d != "objects"]
        for name in filenames:
            p = os.path.join(dirpath, name)
            if os.path.islink(p):
                continue
            with open(p, "rb") as fh:
                data = fh.read()
            if any(n in data for n in needles):
                hits.append(p)
    return hits


def main(argv):
    args = argv[1:]
    if len(args) != 3 or any(a.startswith("-") for a in args):
        print(USAGE, file=sys.stderr)
        return 2
    repo, gate, dest = args
    dest = os.path.abspath(dest)
    if not os.path.isdir(repo) or os.path.lexists(dest):
        print(f"make_clone: {repo} must be a folder and {dest} must not exist", file=sys.stderr)
        print(USAGE, file=sys.stderr)
        return 2
    try:
        git("clone", "--no-local", "--no-checkout", "--template=", "-q", "--", repo, dest)
        c = ["-C", dest]
        git(*c, "config", "core.logAllRefUpdates", "false")
        git(*c, "remote", "set-url", "origin", DEAD)
        git(*c, "remote", "set-url", "--push", "origin", DEAD)
        sha = git(*c, "rev-parse", "--verify", "--quiet", "--end-of-options", gate + "^{commit}")
        git(*c, "checkout", "-q", "-B", "gated-build", sha)
        gitdir = os.path.join(dest, ".git")
        shutil.rmtree(os.path.join(gitdir, "logs"), ignore_errors=True)
        for name in ("FETCH_HEAD", "ORIG_HEAD"):
            p = os.path.join(gitdir, name)
            if os.path.lexists(p):
                os.unlink(p)
        absrepo = os.path.abspath(repo)
        needles = {absrepo.encode(), os.path.realpath(absrepo).encode()}
        hits = traces(dest, needles)
        if hits:
            raise RuntimeError("the real repository path remains in: " + ", ".join(hits))
    except (RuntimeError, OSError) as err:
        shutil.rmtree(dest, ignore_errors=True)
        print(f"make_clone: {err}", file=sys.stderr)
        return 1
    print(dest)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))

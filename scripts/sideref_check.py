#!/usr/bin/env python3
"""Check an outside builder's side ref before anything else reads or merges it.

Usage:
    python3 scripts/sideref_check.py <repo> <gate-commit> <side-ref> --gate-files [<file>...]

In the builder-written flow (no gate commit) pass the base commit and no gate files.

The builder worked in a throwaway clone; its HEAD was fetched into
refs/gated-build/<slice> in the real repository (see
skills/craft-gated-build/references/outside-builder-isolation.md). This script
reads that ref with git plumbing only (rev-parse, merge-base --is-ancestor,
diff-tree, ls-tree), never checks anything out and never runs a hook, filter,
textconv, external diff or fsmonitor: every call passes
`-c core.fsmonitor=false -c core.hooksPath=/dev/null` with GIT_NO_LAZY_FETCH=1,
GIT_CONFIG_NOSYSTEM=1 and literal pathspecs, except the two config reads that
find the real hooks folder (`config --get core.hooksPath`, `rev-parse --git-path
hooks`), which keep fsmonitor off but drop the hooksPath override and read system
config; reading config runs nothing.

It fails, naming each path and the reason, when:
  - the side ref does not descend from the gate commit;
  - it adds, changes or deletes a protected path: .github/, .husky/, .vscode/,
    .idea/, .mcp.json, .envrc, .lfsconfig, .pre-commit-config.yaml,
    mise.toml, .mise.toml, mise.local.toml, .config/mise.toml, .config/mise/, .tool-versions,
    captainhook.json, grumphp.yml(.dist), (.)lefthook(-local).yml/.yaml and any
    .git* name at the top level; CLAUDE.md, CLAUDE.local.md, AGENTS.md,
    .gitattributes, .gitmodules, a .git, .claude, .vibe or .ddev folder at any
    depth; anything under the real repository's effective hooks folder when
    core.hooksPath is set in any config git reads (`git rev-parse --git-path hooks`,
    the one call made without the hooksPath override) (names compared case-insensitively, as a
    case-insensitive filesystem would open them);
  - it changes the test configuration, at any depth: phpunit.xml(.dist),
    phpunit.dist.xml, tests/Pest.php, tests/TestCase.php, tests/bootstrap.php,
    tests/_bootstrap.php, config/db.php, .env and any .env.* but .env.example, and
    any bootstrap file the gate commit's phpunit files name outside vendor/;
  - it adds or changes an entry with mode 120000 (symlink) or 160000 (gitlink);
  - a gate file's blob or mode differs from the gate commit, or the file is
    missing under its exact name (a case-only rename counts as missing).

The gate-file comparison is the committed lock check
(`git diff --quiet <gate commit> HEAD -- <gate files>`) done on the side ref
before any merge.

Exit codes: 0 clean, 1 a finding (or a ref that does not resolve), 2 usage
error. Standard library only; needs git 2.31 or later.
"""

import os
import posixpath
import re
import subprocess
import sys

USAGE = "usage: sideref_check.py <repo> <gate-commit> <side-ref> --gate-files [<file>...]"

TOP_DIRS = {".github", ".husky", ".vscode", ".idea"}
TOP_FILES = {".mcp.json", ".envrc", "lefthook.yml", "lefthook.yaml", ".lefthook.yml", ".lefthook.yaml",
             "lefthook-local.yml", "lefthook-local.yaml", ".lefthook-local.yml", ".lefthook-local.yaml",
             "grumphp.yml", "grumphp.yml.dist", "captainhook.json", ".pre-commit-config.yaml", ".lfsconfig",
             "mise.toml", ".mise.toml", "mise.local.toml", ".mise.local.toml", ".tool-versions"}
TOP_PATHS = {".config/mise.toml", ".config/mise.local.toml"}
TOP_PATH_DIRS = {".config/mise"}
ANY_DEPTH_FILES = {"claude.md", "claude.local.md", "agents.md", ".gitattributes", ".gitmodules"}
ANY_DEPTH_DIRS = {".git", ".claude", ".vibe", ".ddev"}
# Files that decide which database and which setup the gate runs against.
TEST_CONFIG_FILES = {"phpunit.xml", "phpunit.xml.dist", "phpunit.dist.xml"}
TEST_CONFIG_TAILS = {("tests", "pest.php"), ("tests", "testcase.php"), ("tests", "bootstrap.php"),
                     ("tests", "_bootstrap.php"), ("config", "db.php")}
BOOTSTRAP_RE = re.compile(rb'\bbootstrap\s*=\s*["\']([^"\']+)["\']')


class GitError(Exception):
    pass


def git(repo, *args, ok=(0,), effective=False):
    """Run git with hooks and fsmonitor off and no system config.

    effective=True drops the core.hooksPath override and reads system config too,
    for the calls that ask git where the real hooks folder is (reading config runs
    nothing); fsmonitor stays off and lazy fetch stays disabled.
    """
    env = {**os.environ, "GIT_NO_LAZY_FETCH": "1", "GIT_LITERAL_PATHSPECS": "1", "GIT_TERMINAL_PROMPT": "0"}
    if not effective:
        env["GIT_CONFIG_NOSYSTEM"] = "1"
    env.pop("GIT_DIR", None)
    env.pop("GIT_WORK_TREE", None)
    opts = ["-c", "core.fsmonitor=false"] + ([] if effective else ["-c", "core.hooksPath=/dev/null"])
    r = subprocess.run(["git", "-C", repo, *opts, "--no-pager", *args], capture_output=True, env=env,
                       stdin=subprocess.DEVNULL)
    if r.returncode not in ok:
        raise GitError(f"git {args[0]} exited {r.returncode}: {r.stderr.decode(errors='replace').strip()}")
    return r


def resolve(repo, rev):
    r = git(repo, "rev-parse", "--verify", "--quiet", "--end-of-options", rev + "^{commit}", ok=(0, 1, 128))
    sha = r.stdout.decode().strip()
    return sha if r.returncode == 0 and sha else None


def hooks_prefix(repo):
    """The real repository's effective hooks folder as a path relative to its top, or None.

    Only when core.hooksPath is set somewhere git reads it (repository config,
    config.worktree, an include.path file, global or system config): the folder is
    then `git rev-parse --git-path hooks`, asked without the core.hooksPath=/dev/null
    override. Unset, the hooks live in .git/hooks, which is no tree path (and .git*
    is protected anyway). A hooks folder outside the working tree needs no rule here.
    """
    top = git(repo, "rev-parse", "--show-toplevel", ok=(0, 128)).stdout.decode().strip()
    r = git(repo, "config", "--get", "core.hooksPath", ok=(0, 1), effective=True)
    if r.returncode != 0 or not r.stdout.strip() or not top:
        return None
    hooks = git(repo, "rev-parse", "--path-format=absolute", "--git-path", "hooks",
                effective=True).stdout.decode().strip()
    full = os.path.normpath(hooks if os.path.isabs(hooks) else os.path.join(top, hooks))
    for base in (top, os.path.realpath(top)):
        for cand in (full, os.path.realpath(full)):
            rel = os.path.relpath(cand, base)
            if rel == ".":
                return ""  # the hooks folder is the working-tree top: every path is protected
            if not rel.startswith(".."):
                return rel.replace(os.sep, "/").casefold()
    return None


def protected(path, hooks=None):
    """The reason a path is protected, or None."""
    if hooks is not None and (hooks == "" or path.casefold() == hooks or path.casefold().startswith(hooks + "/")):
        return f"touches the core.hooksPath folder {hooks or '.'}/ of the real repository"
    parts = path.split("/")
    low = [p.casefold() for p in parts]
    whole = path.casefold()
    if whole in TOP_PATHS or any(whole.startswith(d + "/") for d in TOP_PATH_DIRS):
        return "touches a protected tool file"
    if low[0] in TOP_DIRS:
        return f"touches the protected folder {parts[0]}/"
    if len(parts) == 1 and low[0] in TOP_FILES:
        return "touches a protected file"
    if low[0].startswith(".git"):
        return "touches a protected .git* path"
    if low[-1] in ANY_DEPTH_FILES:
        return f"touches a protected file ({parts[-1]} at any depth)"
    for p, l in zip(parts[:-1], low[:-1]):
        if l in ANY_DEPTH_DIRS:
            return f"touches a protected folder ({p}/ at any depth)"
    return None


def test_config(path, bootstraps=()):
    """The reason a path is part of the test configuration, or None."""
    low = path.casefold().split("/")
    name = low[-1]
    if (name in TEST_CONFIG_FILES or name == ".env" or (name.startswith(".env.") and name != ".env.example")
            or tuple(low[-2:]) in TEST_CONFIG_TAILS or path.casefold() in bootstraps):
        return f"changes the test configuration ({path.split('/')[-1]})"
    return None


def bootstrap_files(repo, gate_tree):
    """Casefolded paths of the bootstrap files the gate commit's phpunit files name, outside vendor/."""
    found = set()
    for path, (mode, sha) in gate_tree.items():
        if path.casefold().split("/")[-1] not in TEST_CONFIG_FILES or mode not in ("100644", "100755"):
            continue
        blob = git(repo, "cat-file", "blob", sha).stdout
        for m in BOOTSTRAP_RE.finditer(blob):
            target = posixpath.normpath(posixpath.join(posixpath.dirname(path), m.group(1).decode(errors="replace")))
            parts = target.casefold().split("/")
            if target.startswith("../") or target == ".." or "vendor" in parts:
                continue
            found.add(target.casefold())
    return found


def changes(repo, gate, side):
    """(old mode, new mode, status, path) per changed entry, gate -> side."""
    out = git(repo, "diff-tree", "-r", "-z", "--raw", "--no-renames", "--no-ext-diff", "--no-textconv",
              "--full-index", gate, side).stdout
    fields = out.split(b"\0")
    i = 0
    while i < len(fields) - 1:
        meta = fields[i].decode()
        path = fields[i + 1].decode("utf-8", errors="surrogateescape")
        i += 2
        old_mode, new_mode, _old, _new, status = meta.lstrip(":").split(" ")
        yield old_mode, new_mode, status, path


def tree(repo, commit):
    """{path: (mode, sha)} for every entry in a commit, recursively."""
    out = git(repo, "ls-tree", "-r", "-z", "--full-tree", commit).stdout
    entries = {}
    for rec in out.split(b"\0"):
        if not rec:
            continue
        meta, path = rec.split(b"\t", 1)
        mode, _type, sha = meta.decode().split(" ")
        entries[path.decode("utf-8", errors="surrogateescape")] = (mode, sha)
    return entries


def check(repo, gate_rev, side_rev, gate_files):
    gate = resolve(repo, gate_rev)
    side = resolve(repo, side_rev)
    if not gate or not side:
        missing = gate_rev if not gate else side_rev
        return [f"{missing}: does not resolve to a commit in {repo}"]
    findings = []
    r = git(repo, "merge-base", "--is-ancestor", gate, side, ok=(0, 1))
    if r.returncode == 1:
        findings.append(f"{side_rev}: not a descendant of the gate commit {gate_rev}")
    hooks = hooks_prefix(repo)
    gate_tree = tree(repo, gate)
    bootstraps = bootstrap_files(repo, gate_tree)
    for _old_mode, new_mode, status, path in changes(repo, gate, side):
        reason = protected(path, hooks) or test_config(path, bootstraps)
        if reason:
            findings.append(f"{path}: {reason} (forbidden for a builder)")
        if status != "D" and new_mode == "120000":
            findings.append(f"{path}: adds or changes a symlink (mode 120000)")
        elif status != "D" and new_mode == "160000":
            findings.append(f"{path}: adds or changes a gitlink (submodule, mode 160000)")
    side_tree = tree(repo, side)
    for f in gate_files:
        if f not in gate_tree:
            findings.append(f"{f}: gate file is not in the gate commit {gate_rev}")
        elif f not in side_tree:
            findings.append(f"{f}: gate file missing under its exact name in {side_rev}")
        elif side_tree[f] != gate_tree[f]:
            findings.append(f"{f}: gate file differs from the gate commit (blob or mode changed)")
    return findings


def main(argv):
    args = argv[1:]
    if len(args) < 4 or args[3] != "--gate-files" or any(a.startswith("-") for a in args[:3]):
        print(USAGE, file=sys.stderr)
        return 2
    repo, gate_rev, side_rev = args[:3]
    gate_files = args[4:]
    if not os.path.isdir(repo):
        print(f"sideref_check: {repo}: not a directory", file=sys.stderr)
        print(USAGE, file=sys.stderr)
        return 2
    try:
        findings = check(repo, gate_rev, side_rev, gate_files)
    except GitError as err:
        print(f"sideref_check: {err}")
        return 1
    for f in findings:
        print(f"sideref_check: {f}")
    if findings:
        print(f"sideref_check: FAILED ({len(findings)} finding(s)); do not read, run or merge {side_rev}")
        return 1
    print(f"sideref_check: clean ({side_rev} descends from {gate_rev}; no protected path, symlink or gitlink; "
          f"{len(gate_files)} gate file(s) unchanged)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))

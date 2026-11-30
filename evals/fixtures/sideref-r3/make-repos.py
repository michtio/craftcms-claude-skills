#!/usr/bin/env python3
"""Build a throwaway repo for one round-3 sideref_check case and run the checker on it.

    python3 evals/fixtures/sideref-r3/make-repos.py <case>

Cases: hooks-worktree-config, hooks-include, hooks-global, mise-toml, dot-mise-toml,
config-mise-toml, tool-versions.

Same style as evals/fixtures/sideref/make-repos.py, whose plumbing-only commit helpers
it reuses. Each case adds one file on top of a clean side ref. The hooks-* cases set
core.hooksPath=scripts/hooks where git reads it besides the repository's own config
file (config.worktree with extensions.worktreeConfig, a file pulled in by include.path,
or a global config under a temporary HOME) and add scripts/hooks/post-merge. The
checker's output and exit code pass through. Offline and deterministic. Standard
library only.
"""
import importlib.util
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("sideref_r1", HERE.parent / "sideref" / "make-repos.py")
r1 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(r1)

ADDED = {
    "hooks-worktree-config": "scripts/hooks/post-merge",
    "hooks-include": "scripts/hooks/post-merge",
    "hooks-global": "scripts/hooks/post-merge",
    "mise-toml": "mise.toml",
    "dot-mise-toml": ".mise.toml",
    "config-mise-toml": ".config/mise.toml",
    "tool-versions": ".tool-versions",
}


def build(case, repo, home):
    base = r1.build("clean", repo)
    if case == "hooks-worktree-config":
        r1.git(repo, "config", "extensions.worktreeConfig", "true")
        r1.git(repo, "config", "--worktree", "core.hooksPath", "scripts/hooks")
    elif case == "hooks-include":
        (repo / ".git" / "extra.cfg").write_text("[core]\n\thooksPath = scripts/hooks\n")
        r1.git(repo, "config", "include.path", "extra.cfg")
    elif case == "hooks-global":
        (home / ".gitconfig").write_text("[core]\n\thooksPath = scripts/hooks\n")
    side = r1.git(repo, "rev-parse", "refs/gated-build/S1")
    new = r1.commit(repo, side, {ADDED[case]: r1.reg("x\n")}, "feat: more")
    r1.git(repo, "update-ref", "refs/gated-build/S1", new)
    return base


def main():
    if len(sys.argv) != 2 or sys.argv[1] not in ADDED:
        print("usage: make-repos.py <case>", file=sys.stderr)
        return 2
    tmp = tempfile.mkdtemp(prefix="sideref-r3-")
    try:
        repo = Path(tmp) / "repo"
        repo.mkdir()
        home = Path(tmp) / "home"
        home.mkdir()
        base = build(sys.argv[1], repo, home)
        env = {k: v for k, v in os.environ.items() if k not in ("GIT_CONFIG_GLOBAL", "XDG_CONFIG_HOME")}
        env["HOME"] = str(home)
        cmd = [sys.executable, "-I", str(r1.CHECKER), str(repo), base, "refs/gated-build/S1",
               "--gate-files", *r1.GATE_FILES]
        r = subprocess.run(cmd, capture_output=True, text=True, env=env)
        sys.stdout.write(r.stdout)
        sys.stdout.write(r.stderr)
        return r.returncode
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())

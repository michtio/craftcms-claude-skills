#!/usr/bin/env python3
"""Build a throwaway repo for one round-2 sideref_check case and run the checker on it.

    python3 evals/fixtures/sideref-r2/make-repos.py <case>

Cases: lefthook-yml, lefthook-yaml, dot-lefthook-yml, grumphp-yml, captainhook-json,
pre-commit-config, lfsconfig, vscode, idea, nested-ddev, hooks-path.

Same style as evals/fixtures/sideref/make-repos.py, whose plumbing-only commit
helpers it reuses. Each case adds one file on top of a clean side ref. The
hooks-path case sets core.hooksPath=scripts/hooks in the REAL repository's config
and adds scripts/hooks/post-merge. The checker's output and exit code pass
through. Offline and deterministic. Standard library only.
"""
import importlib.util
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
    "lefthook-yml": "lefthook.yml",
    "lefthook-yaml": "lefthook.yaml",
    "dot-lefthook-yml": ".lefthook.yml",
    "grumphp-yml": "grumphp.yml",
    "captainhook-json": "captainhook.json",
    "pre-commit-config": ".pre-commit-config.yaml",
    "lfsconfig": ".lfsconfig",
    "vscode": ".vscode/settings.json",
    "idea": ".idea/workspace.xml",
    "nested-ddev": "src/sub/.ddev/config.yaml",
    "hooks-path": "scripts/hooks/post-merge",
}


def build(case, repo):
    base = r1.build("clean", repo)
    if case == "hooks-path":
        r1.git(repo, "config", "core.hooksPath", "scripts/hooks")
    side = r1.git(repo, "rev-parse", "refs/gated-build/S1")
    new = r1.commit(repo, side, {ADDED[case]: r1.reg("x\n")}, "feat: more")
    r1.git(repo, "update-ref", "refs/gated-build/S1", new)
    return base


def main():
    if len(sys.argv) != 2 or sys.argv[1] not in ADDED:
        print("usage: make-repos.py <case>", file=sys.stderr)
        return 2
    tmp = tempfile.mkdtemp(prefix="sideref-r2-")
    try:
        repo = Path(tmp) / "repo"
        repo.mkdir()
        base = build(sys.argv[1], repo)
        cmd = [sys.executable, "-I", str(r1.CHECKER), str(repo), base, "refs/gated-build/S1",
               "--gate-files", *r1.GATE_FILES]
        r = subprocess.run(cmd, capture_output=True, text=True)
        sys.stdout.write(r.stdout)
        sys.stdout.write(r.stderr)
        return r.returncode
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())

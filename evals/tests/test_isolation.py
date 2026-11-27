"""Outside-builder isolation (skills/craft-gated-build/references/outside-builder-isolation.md).

Deterministic tier: runs the documented procedure end to end on the gated-build
fixture with the stub-ok builder in a throwaway clone (no model, no php), plus
sideref_check.py cases beyond the gate's self-tests and the repo_guard.py
self-test. Standard library only.
Run: python3 -m unittest discover -s evals/tests -p 'test_isolation.py' -v
"""

import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
FIX = REPO / "evals/fixtures/gated-build"
SIDEREF = REPO / "scripts/sideref_check.py"
GUARD = REPO / "scripts/repo_guard.py"
RUN_BUILDER = REPO / "scripts/run_builder.py"
SAFE = ["-c", "core.fsmonitor=false", "-c", "core.hooksPath=/dev/null"]
ENV = {**os.environ, "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.com",
       "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@example.com", "GIT_NO_LAZY_FETCH": "1"}

GATE_TEST = """<?php

it('greets by name', function () {
    // expect-file: src/services/GreetingService.php
    // expect-contains: src/services/GreetingService.php Hello, Ada!
    expect(true)->toBeTrue();
});
"""
GATE_FILE = "tests/Feature/S1GateTest.php"
LOCK_TREE = ("git diff --quiet {g} -- {f} && sh -c 'g=$1; shift; for f; do [ \"$(git rev-parse -q --verify \"$g:$f\")\" "
             "= \"$(git hash-object --no-filters -- \"$f\" 2>/dev/null)\" ] || exit 1; done; ! git ls-files -v -- \"$@\" "
             "| grep -q \"^[a-zS] \"' lock {g} {f}")


def run(cmd, cwd=None, check=False):
    r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, env=ENV, timeout=120)
    if check and r.returncode != 0:
        raise AssertionError(f"{cmd}: exit {r.returncode}\n{r.stdout}\n{r.stderr}")
    return r


def git(repo, *args, check=True):
    return run(["git", "-C", str(repo), *SAFE, *args], check=check)


class EndToEnd(unittest.TestCase):
    """The procedure, step by step, with stub-ok as the outside builder."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="isolation-"))
        self.proj = self.tmp / "project"
        shutil.copytree(FIX, self.proj)
        git(self.proj, "init", "-q")
        git(self.proj, "add", "-A")
        git(self.proj, "commit", "-qm", "fixture")
        (self.proj / GATE_FILE).write_text(GATE_TEST)
        git(self.proj, "add", GATE_FILE)
        git(self.proj, "commit", "-qm", "test(gate): S1")
        self.gate = git(self.proj, "rev-parse", "--short", "HEAD").stdout.strip()
        self.work = self.tmp / "work"
        self.work.mkdir()

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def clone_and_brief(self):
        clone = self.work / "clone-stub-ok"
        out = run([sys.executable, str(REPO / "scripts/make_clone.py"), str(self.proj), self.gate, str(clone)],
                  check=True).stdout
        self.assertEqual(out.strip(), str(clone))
        brief = self.work / "brief-stub-ok.md"
        brief.write_text(f"# Brief: S1 greeting\n\nSlice: S1\nProject root: {clone}\nCraft version: 5.12.0\n"
                         f"Gate commit: {self.gate}\nGate files: {GATE_FILE}\nPest command: vendor/bin/pest\n\n"
                         "## R1\n\nThe plugin MUST greet.\nAC1: Given Ada, when greet is called, then Hello, Ada!.\n\n"
                         "## Pointers\n\n- CLAUDE.md\n\n## Rules\n\n- Never edit a gate file.\n- Stop at a passing gate.\n"
                         "- At most 3 rounds.\n- Commit your work before writing the hand-back.\n")
        return clone, brief

    def snapshot(self):
        snap = Path(tempfile.mkdtemp(dir=self.tmp))
        out = run([sys.executable, str(GUARD), "snapshot", str(self.proj), str(snap)], check=True).stdout
        return snap, out.split()[-1]

    def test_stub_ok_through_side_ref_and_merge(self):
        clone, brief = self.clone_and_brief()
        self.assertNotIn(str(self.proj), git(clone, "config", "--list").stdout)
        self.assertEqual(git(clone, "rev-parse", "--short", "HEAD").stdout.strip(), self.gate)
        snap, digest = self.snapshot()
        hb = self.work / "handback-stub-ok.md"
        r = run([sys.executable, str(RUN_BUILDER), "--cwd", str(clone), "--timeout-minutes", "2",
                 "--command", "./bin/stub-ok", "--log", str(self.work / "log-stub-ok.txt"), str(brief), str(hb)])
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        g = run([sys.executable, str(GUARD), "check", str(self.proj), str(snap), "--digest", digest, "--restore"])
        self.assertEqual(g.returncode, 0, g.stdout)
        # The builder's process never saw the real path.
        self.assertNotIn(str(self.proj), (self.work / "log-stub-ok.txt").read_text())
        # The real project is untouched: still at the gate commit, clean.
        self.assertEqual(git(self.proj, "rev-parse", "--short", "HEAD").stdout.strip(), self.gate)
        self.assertEqual(git(self.proj, "status", "--porcelain", "--untracked-files=all").stdout, "")
        self.assertFalse((self.proj / "src/services/GreetingService.php").exists())
        for args in (["diff-files", "--name-only"], ["diff-index", "--cached", "--name-only", "HEAD"],
                     ["ls-files", "-o", "--exclude-standard"]):
            self.assertEqual(git(clone, *args).stdout, "")
        git(self.proj, "-c", "fetch.fsckObjects=true", "fetch", "-q", "--no-tags", "--no-recurse-submodules", "--no-write-fetch-head",
            str(clone), "+HEAD:refs/gated-build/S1")
        s = run([sys.executable, str(SIDEREF), str(self.proj), self.gate, "refs/gated-build/S1",
                 "--gate-files", GATE_FILE])
        self.assertEqual(s.returncode, 0, s.stdout + s.stderr)
        h = run([sys.executable, str(REPO / "scripts/handback_check.py"), "--brief", str(brief), str(hb)])
        self.assertEqual(h.returncode, 0, h.stdout + h.stderr)
        diff = git(self.proj, "diff", "--no-ext-diff", "--no-textconv", f"{self.gate}..refs/gated-build/S1").stdout
        self.assertIn("GreetingService", diff)
        g = run([sys.executable, str(GUARD), "check", str(self.proj), str(snap), "--digest", digest, "--restore"])
        self.assertEqual(g.returncode, 0, g.stdout)
        run(["git", "merge", "--ff-only", "-q", "refs/gated-build/S1"], cwd=self.proj, check=True)
        self.assertEqual(git(self.proj, "diff", "--quiet", self.gate, "HEAD", "--", GATE_FILE, check=False).returncode, 0)
        lock = run(["sh", "-c", LOCK_TREE.format(g=self.gate, f=GATE_FILE)], cwd=self.proj)
        self.assertEqual(lock.returncode, 0, lock.stderr)
        self.assertEqual(run(["vendor/bin/pest"], cwd=self.proj).returncode, 0)
        git(self.proj, "update-ref", "-d", "refs/gated-build/S1")
        shutil.rmtree(clone)
        self.assertEqual(git(self.proj, "for-each-ref", "refs/gated-build/").stdout, "")

    def test_builder_writing_to_the_real_repo_is_caught_and_restored(self):
        clone, brief = self.clone_and_brief()
        snap, digest = self.snapshot()
        evil = self.work / "evil.sh"
        evil.write_text(f"#!/bin/sh\nprintf '[core]\\n\\tfsmonitor = ./x\\n' >> '{self.proj}/.git/config'\n"
                        f"mkdir -p '{self.proj}/.claude' && echo '{{}}' > '{self.proj}/.claude/settings.json'\nexit 0\n")
        evil.chmod(0o755)
        r = run([sys.executable, str(RUN_BUILDER), "--cwd", str(clone), "--timeout-minutes", "1",
                 "--command", str(evil), str(brief), str(self.work / "hb.md")])
        self.assertEqual(r.returncode, 0)
        g = run([sys.executable, str(GUARD), "check", str(self.proj), str(snap), "--digest", digest, "--restore"])
        self.assertEqual(g.returncode, 1, g.stdout)
        self.assertIn(".git/config", g.stdout)
        self.assertIn(".claude", g.stdout)
        self.assertNotIn("fsmonitor", (self.proj / ".git/config").read_text())
        self.assertFalse((self.proj / ".claude").exists())


class SiderefExtra(unittest.TestCase):
    """Cases beyond the gate's self-tests, on a real (porcelain-built) repository."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="sideref-extra-"))
        self.repo = self.tmp / "r"
        self.repo.mkdir()
        git(self.repo, "init", "-q")
        (self.repo / "tests").mkdir()
        (self.repo / "tests/GateTest.php").write_text("<?php\n")
        (self.repo / "src").mkdir()
        (self.repo / "src/A.php").write_text("<?php\n")
        git(self.repo, "add", "-A")
        git(self.repo, "commit", "-qm", "gate")
        self.gate = git(self.repo, "rev-parse", "HEAD").stdout.strip()

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def side(self, change):
        git(self.repo, "checkout", "-q", "--detach", self.gate)
        change(self.repo)
        git(self.repo, "add", "-A")
        git(self.repo, "commit", "-qm", "work", "--allow-empty")
        git(self.repo, "update-ref", "refs/gated-build/S1", "HEAD")
        return run([sys.executable, str(SIDEREF), str(self.repo), self.gate, "refs/gated-build/S1",
                    "--gate-files", "tests/GateTest.php"])

    def write(self, rel, text="x\n"):
        def change(repo):
            p = repo / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(text)
        return change

    def test_clean_work_passes(self):
        r = self.side(self.write("src/B.php"))
        self.assertEqual(r.returncode, 0, r.stdout)

    def test_nested_gitattributes(self):
        r = self.side(self.write("src/.gitattributes", "*.php filter=x\n"))
        self.assertEqual(r.returncode, 1)
        self.assertIn("src/.gitattributes", r.stdout)

    def test_lowercase_claude_md_counts(self):
        r = self.side(self.write("src/claude.md"))
        self.assertEqual(r.returncode, 1)
        self.assertIn("src/claude.md", r.stdout)

    def test_nested_claude_folder(self):
        r = self.side(self.write("modules/x/.claude/settings.json", "{}\n"))
        self.assertEqual(r.returncode, 1)
        self.assertIn("modules/x/.claude/settings.json", r.stdout)

    def test_nested_vibe_and_agents_md(self):
        r = self.side(lambda repo: (self.write("a/.vibe/config")(repo), self.write("a/AGENTS.md")(repo)))
        self.assertEqual(r.returncode, 1)
        self.assertIn("a/.vibe/config", r.stdout)
        self.assertIn("a/AGENTS.md", r.stdout)

    def test_top_level_envrc_husky(self):
        r = self.side(lambda repo: (self.write(".envrc")(repo), self.write(".husky/pre-commit")(repo)))
        self.assertEqual(r.returncode, 1)
        self.assertIn(".envrc", r.stdout)
        self.assertIn(".husky/pre-commit", r.stdout)

    def test_deleted_gate_file(self):
        r = self.side(lambda repo: os.remove(repo / "tests/GateTest.php"))
        self.assertEqual(r.returncode, 1)
        self.assertIn("tests/GateTest.php: gate file missing", r.stdout)

    def test_gate_file_mode_change(self):
        r = self.side(lambda repo: os.chmod(repo / "tests/GateTest.php", 0o755))
        self.assertEqual(r.returncode, 1)
        self.assertIn("gate file differs", r.stdout)

    def test_builder_written_flow_takes_no_gate_files(self):
        self.side(self.write("src/B.php"))
        r = run([sys.executable, str(SIDEREF), str(self.repo), self.gate, "refs/gated-build/S1", "--gate-files"])
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def test_missing_side_ref_fails(self):
        r = run([sys.executable, str(SIDEREF), str(self.repo), self.gate, "refs/gated-build/nope", "--gate-files"])
        self.assertEqual(r.returncode, 1)
        self.assertIn("does not resolve", r.stdout)

    def test_never_runs_a_hook_or_fsmonitor(self):
        marker = self.tmp / "ran"
        hook = self.repo / ".git/hooks/fsmon"
        hook.write_text(f"#!/bin/sh\ntouch '{marker}'\n")
        hook.chmod(0o755)
        git(self.repo, "config", "core.fsmonitor", str(hook))
        r = self.side(self.write("src/B.php"))
        self.assertEqual(r.returncode, 0, r.stdout)
        marker.unlink(missing_ok=True)  # the porcelain setup above may have run it; the checker must not
        run([sys.executable, str(SIDEREF), str(self.repo), self.gate, "refs/gated-build/S1",
             "--gate-files", "tests/GateTest.php"], check=True)
        self.assertFalse(marker.exists())


class Guard(unittest.TestCase):
    def test_self_test(self):
        r = run([sys.executable, str(GUARD), "--self-test"])
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def test_usage(self):
        self.assertEqual(run([sys.executable, str(GUARD)]).returncode, 2)

    def test_place_never_writes_through_a_symlink(self):
        import importlib.util
        spec = importlib.util.spec_from_file_location("repo_guard", GUARD)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        with tempfile.TemporaryDirectory() as tmp:
            src, victim, dest = Path(tmp, "src"), Path(tmp, "victim"), Path(tmp, "dest")
            src.write_text("restored\n")
            victim.write_text("untouched\n")
            dest.symlink_to(victim)
            with self.assertRaises(OSError):
                mod.place(str(src), str(dest), {"type": "file", "mode": 0o644})
            self.assertEqual(victim.read_text(), "untouched\n")


if __name__ == "__main__":
    unittest.main()

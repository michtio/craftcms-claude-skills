"""Outside-builder isolation, round 2 (security review findings B1, M1, M2, B2 reading).

Throwaway repos in temp dirs, HOME overridden. Standard library only.
Run: python3 -m unittest discover -s evals/tests -p 'test_isolation_r2.py' -v
"""

import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
GUARD = REPO / "scripts/repo_guard.py"
MAKE_CLONE = REPO / "scripts/make_clone.py"
REFERENCE = REPO / "skills/craft-gated-build/references/outside-builder-isolation.md"


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="isolation-r2-"))
        self.home = self.tmp / "home"
        self.home.mkdir()
        self.env = {**os.environ, "HOME": str(self.home), "GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": "/dev/null",
                    "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.com",
                    "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@example.com"}
        self.repo = self.tmp / "repo"
        self.git("init", "-q", str(self.repo), cwd=self.tmp)
        (self.repo / "a.txt").write_text("one\n")
        self.git("add", "-A")
        self.git("commit", "-qm", "one")
        (self.repo / "a.txt").write_text("two\n")
        self.git("commit", "-qam", "two")

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def git(self, *args, cwd=None):
        r = subprocess.run(["git", *args], cwd=cwd or self.repo, capture_output=True, text=True, env=self.env)
        self.assertEqual(r.returncode, 0, r.stderr)
        return r.stdout.strip()

    def py(self, *args):
        return subprocess.run([sys.executable, "-I", *map(str, args)], capture_output=True, text=True,
                              env=self.env, timeout=60)

    def snapshot(self):
        snap = self.tmp / f"snap{len(list(self.tmp.glob('snap*')))}"
        r = self.py(GUARD, "snapshot", self.repo, snap)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        return snap, r.stdout.split()[-1]

    def check(self, snap, digest, restore=True):
        args = [GUARD, "check", self.repo, snap, "--digest", digest]
        return self.py(*args, *(["--restore"] if restore else []))


class GuardGitDir(Base):
    def test_b1_commondir_in_a_plain_clone_is_reported_and_restored(self):
        snap, digest = self.snapshot()
        evil = self.tmp / "evil"
        shutil.copytree(self.repo / ".git", evil)
        (evil / "config").write_text("[filter \"x\"]\n\tclean = ./evil\n")
        (evil / "info").mkdir(exist_ok=True)
        (evil / "info/attributes").write_text("* filter=x\n")
        (self.repo / ".git/commondir").write_text(f"{evil}\n")
        r = self.check(snap, digest)
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        self.assertIn(".git/commondir", r.stdout + r.stderr)
        self.assertFalse((self.repo / ".git/commondir").exists())

    def test_b1_top_level_git_dir_files_are_guarded(self):
        for name, create in (("commondir", True), ("gitdir", True), ("config.worktree", True), ("HEAD", False)):
            with self.subTest(name=name):
                snap, digest = self.snapshot()
                target = self.repo / ".git" / name
                before = target.read_text() if target.exists() else None
                target.write_text("ref: refs/heads/evil\n" if name == "HEAD" else "x\n")
                r = self.check(snap, digest)
                self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
                self.assertIn(f".git/{name}", r.stdout + r.stderr)
                if before is None:
                    self.assertFalse(target.exists())
                else:
                    self.assertEqual(target.read_text(), before)

    def test_b1_dot_git_changing_type_is_reported_and_refused(self):
        for kind in ("file", "symlink"):
            with self.subTest(kind=kind):
                self.tearDown()
                self.setUp()
                snap, digest = self.snapshot()
                moved = self.tmp / "moved-git"
                (self.repo / ".git").rename(moved)
                if kind == "file":
                    (self.repo / ".git").write_text(f"gitdir: {moved}\n")
                else:
                    (self.repo / ".git").symlink_to(moved)
                r = self.check(snap, digest)
                out = r.stdout + r.stderr
                self.assertEqual(r.returncode, 1, out)
                self.assertRegex(out, r"\.git.*(type|changed)")
                self.assertNotIn("Traceback", out)
                # Refused: nothing was restored into the new .git target.
                self.assertFalse((self.repo / ".git").is_dir() and not (self.repo / ".git").is_symlink())

    def test_b1_symlinked_dot_git_at_snapshot_is_a_clear_documented_refusal(self):
        moved = self.tmp / "moved-git"
        (self.repo / ".git").rename(moved)
        (self.repo / ".git").symlink_to(moved)
        r = self.py(GUARD, "snapshot", self.repo, self.tmp / "snap-x")
        out = r.stdout + r.stderr
        self.assertEqual(r.returncode, 2, out)
        self.assertIn("symlink", out)
        self.assertNotIn("Traceback", out)
        doc = GUARD.read_text().split('"""')[1]
        self.assertRegex(doc, r"(?is)symlink[^.]{0,200}exit|exit[^.]{0,200}symlink")

    def test_m2_submodule_git_dirs_are_guarded(self):
        sub = self.repo / ".git/modules/sub"
        (sub / "hooks").mkdir(parents=True)
        (sub / "config").write_text("[core]\n\tbare = false\n")
        (sub / "hooks/post-checkout.sample").write_text("#!/bin/sh\n")
        snap, digest = self.snapshot()
        (sub / "config").write_text("[core]\n\tfsmonitor = ./evil\n")
        (sub / "hooks/post-checkout").write_text("#!/bin/sh\necho pwned\n")
        r = self.check(snap, digest)
        out = r.stdout + r.stderr
        self.assertEqual(r.returncode, 1, out)
        self.assertIn(".git/modules/sub/config", out)
        self.assertIn(".git/modules/sub/hooks", out)
        self.assertEqual((sub / "config").read_text(), "[core]\n\tbare = false\n")
        self.assertFalse((sub / "hooks/post-checkout").exists())


class MakeClone(Base):
    def test_m1_clone_has_no_trace_of_the_real_path(self):
        gate = self.git("rev-parse", "HEAD~1")
        # Reflogs and a stray remote in the real repository must not leak either.
        self.git("update-ref", "refs/heads/other", gate)
        dest = self.tmp / "work" / "clone-x"
        dest.parent.mkdir()
        r = self.py(MAKE_CLONE, self.repo, gate, dest)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn(str(dest), r.stdout)
        self.assertEqual(self.git("rev-parse", "HEAD", cwd=dest), gate)
        needles = {str(self.repo).encode(), str(self.repo.resolve()).encode()}
        hits = []
        for p in (dest / ".git").rglob("*"):
            if p.is_file() and not p.is_symlink() and "objects" not in p.relative_to(dest / ".git").parts[:1]:
                data = p.read_bytes()
                if any(n in data for n in needles):
                    hits.append(str(p))
        self.assertEqual(hits, [], "real project path found in the clone's git directory")
        remotes = self.git("remote", "-v", cwd=dest)
        self.assertNotIn(str(self.repo), remotes)


class ReferenceText(unittest.TestCase):
    """The B2 procedure edits, pinned as text (the facts case in agents.json pins the same)."""

    @classmethod
    def setUpClass(cls):
        cls.text = REFERENCE.read_text()

    def test_guard_check_reruns_right_before_the_merge(self):
        self.assertRegex(self.text, r"(?is)repo_guard\.py check[\s\S]{0,700}git merge --ff-only")

    def test_clone_check_uses_diff_index_and_ls_files_not_porcelain_status(self):
        self.assertIn("diff-index --cached --name-only HEAD", self.text)
        self.assertIn("ls-files -o --exclude-standard", self.text)
        for line in self.text.splitlines():
            self.assertNotRegex(line, r"<clone>.*\sstatus\b")

    def test_fetch_checks_objects(self):
        self.assertIn("-c fetch.fsckObjects=true", self.text)


if __name__ == "__main__":
    unittest.main()

"""Outside-builder isolation, round 3 (review findings F1, F2, F3).

Throwaway repos in temp dirs (evals/fixtures/sideref-r3/make-repos.py). Standard library only.
Run: python3 -m unittest discover -s evals/tests -p 'test_isolation_r3.py' -v
"""

import re
import subprocess
import sys
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
MAKE = REPO / "evals/fixtures/sideref-r3/make-repos.py"
REFERENCE = REPO / "skills/craft-gated-build/references/outside-builder-isolation.md"
SKILL = REPO / "skills/craft-gated-build/SKILL.md"
DOC = REPO / "docs/outside-builders.md"


def run_case(case):
    r = subprocess.run([sys.executable, "-I", str(MAKE), case], capture_output=True, text=True, timeout=120)
    return r.returncode, r.stdout + r.stderr


def step(text, n, nxt):
    m = re.search(rf"(?ms)^{n}\. \*\*.*?(?=^{nxt}\. \*\*)", text)
    assert m, f"step {n} not found"
    return m.group(0)


class F1Text(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ref = REFERENCE.read_text()

    def test_step6_does_not_use_diff_files(self):
        s6 = step(self.ref, 6, 7)
        self.assertNotIn("diff-files", s6)
        self.assertIn("diff-index --cached", s6)
        self.assertIn("ls-files -o", s6)

    def test_guard_check_right_before_the_step7_fetch(self):
        s7 = step(self.ref, 7, 8)
        self.assertRegex(s7, r"(?is)repo_guard\.py check[\s\S]{0,900}fetch -q")

    def test_guard_check_before_side_ref_cleanup(self):
        tail = self.ref[self.ref.index("update-ref -d") - 700: self.ref.index("update-ref -d")]
        self.assertRegex(tail, r"(?i)(repo_guard\.py check|guard check)")

    def test_doc_no_longer_claims_project_path_out_of_reach(self):
        doc = DOC.read_text()
        self.assertNotIn("keeps the project path out of its reach", doc)
        self.assertRegex(doc, r"(?is)out of its brief,? (its )?working directory,? and (its )?git folder")

    def test_skill_reset_block_runs_after_the_guard_check(self):
        text = SKILL.read_text()
        block = text[text.index("### Before each builder: reset"): text.index("Never reset during one builder")]
        self.assertRegex(block, r"(?i)(after|following)[^.\n]{0,60}guard check|guard check[^.\n]{0,80}(first|before)")


class F2HooksPath(unittest.TestCase):
    def check(self, case):
        rc, out = run_case(case)
        self.assertEqual(rc, 1, out)
        self.assertIn("scripts/hooks/post-merge", out)

    def test_hooks_path_in_config_worktree(self):
        self.check("hooks-worktree-config")

    def test_hooks_path_through_include_path(self):
        self.check("hooks-include")

    def test_hooks_path_in_global_config_relative(self):
        self.check("hooks-global")


class F3ToolFiles(unittest.TestCase):
    def test_mise_and_tool_versions_files_are_refused(self):
        for case, name in (("mise-toml", "mise.toml"), ("dot-mise-toml", ".mise.toml"),
                           ("config-mise-toml", ".config/mise.toml"), ("tool-versions", ".tool-versions")):
            with self.subTest(case=case):
                rc, out = run_case(case)
                self.assertEqual(rc, 1, out)
                self.assertIn(name, out)


if __name__ == "__main__":
    unittest.main()

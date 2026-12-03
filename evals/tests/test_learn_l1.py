"""Gate tests for slice L1 of the learning-loop spec: the Learnings line.

R1: Every pack agent's hand-back MUST end with one line
`Learnings: <text> | none`: gaps in the pack's rules it hit, or Craft stack
facts with evidence (a doc URL, a source path at a version, a probe or a
failing test). `docs/brief-format.md` MUST define the line, and
`scripts/handback_check.py` MUST reject a hand-back without exactly one such
line.

AC1 (R1): Given a hand-back without a `Learnings:` line, or with two, when
`handback_check.py` runs, then it exits 1 naming the line; given
`Learnings: none`, then it passes.

"Ends with" is read as: the Learnings line is the last non-empty line.
"""

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
CHECKER = REPO / "scripts" / "handback_check.py"

BRIEF = "# Brief\n\nGate commit: none\n\n## R1: Something\n\nDo it.\n"
BODY = (
    "Gate flow: builder-written (no gate tests for this slice)\n"
    "R1: PASS\n"
    "Builder: sample-builder\n"
)


def check(handback):
    with tempfile.TemporaryDirectory() as d:
        b = Path(d) / "brief.md"
        h = Path(d) / "handback.md"
        b.write_text(BRIEF)
        h.write_text(handback)
        return subprocess.run(
            [sys.executable, str(CHECKER), "--brief", str(b), str(h)],
            capture_output=True, text=True, cwd=REPO,
        )


class LearningsChecker(unittest.TestCase):
    def test_none_line_passes(self):
        r = check(BODY + "Learnings: none\n")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def test_text_line_passes(self):
        r = check(BODY + "Learnings: the rule on X is silent about Y (https://craftcms.com/docs/5.x/)\n")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def test_missing_line_exits_1_naming_it(self):
        r = check(BODY)
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        self.assertIn("Learnings", r.stdout + r.stderr)

    def test_two_lines_exit_1_naming_it(self):
        r = check(BODY + "Learnings: none\nLearnings: a gap in the rules\n")
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        self.assertIn("Learnings", r.stdout + r.stderr)

    def test_line_must_be_last_non_empty_line(self):
        r = check(BODY.replace("R1: PASS\n", "R1: PASS\nLearnings: none\n") + "\n")
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        self.assertIn("Learnings", r.stdout + r.stderr)

    def test_trailing_blank_lines_still_pass(self):
        r = check(BODY + "Learnings: none\n\n\n")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def test_fenced_learnings_line_does_not_count(self):
        r = check(BODY + "```\nLearnings: none\n```\n")
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        self.assertIn("Learnings", r.stdout + r.stderr)


class LearningsDocs(unittest.TestCase):
    def test_brief_format_defines_the_line(self):
        text = (REPO / "docs" / "brief-format.md").read_text(encoding="utf-8")
        self.assertRegex(text, r"(?m)^Learnings: ")
        self.assertIn("`Learnings:`", text)

    def test_every_agent_references_the_line(self):
        agents = sorted((REPO / "agents").glob("*.md"))
        self.assertTrue(agents)
        for p in agents:
            with self.subTest(agent=p.name):
                self.assertIn("Learnings:", p.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()

"""Regression tests for the L6 review round: ROADMAP.md edits stay minimal, unreadable inputs exit 66, the roadmap is written atomically, profile patterns are ASCII."""
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from test_learn_l6 import Base, SHOULDS, URL_NEW, VERSION, setUpModule, tearDownModule  # noqa: F401

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "scripts"))
import profile_check  # noqa: E402
import release_shoulds  # noqa: E402

MOVE = [("R7", "Harvest", URL_NEW)]


class NewRoadmapKeepsTheFile(unittest.TestCase):
    def test_exotic_line_breaks_inside_a_line_are_untouched(self):
        text = "# Roadmap\n\nA\x0cB and C D\n\n## Unbuilt Shoulds\n\n| a | b | c | d |\n|---|---|---|---|\n| R1 | t | u | 1 |\n"
        out = release_shoulds.new_roadmap(text, MOVE, "1.0.0")
        self.assertTrue(out.startswith("# Roadmap\n\nA\x0cB and C D\n"))
        self.assertEqual(len(out.split("\n")), len(text.split("\n")) + 1)

    def test_a_missing_trailing_newline_stays_missing(self):
        text = "# Roadmap\n\n## Unbuilt Shoulds\n\n| a | b | c | d |\n|---|---|---|---|\n| R1 | t | u | 1 |"
        out = release_shoulds.new_roadmap(text, MOVE, "1.0.0")
        self.assertFalse(out.endswith("\n"))
        self.assertIn(URL_NEW, out)

    def test_a_trailing_newline_stays_one(self):
        out = release_shoulds.new_roadmap("# Roadmap\n", MOVE, "1.0.0")
        self.assertTrue(out.endswith("|\n") and not out.endswith("\n\n"))

    def test_crlf_is_kept(self):
        out = release_shoulds.new_roadmap("# Roadmap\r\n\r\ntext\r\n", MOVE, "1.0.0")
        self.assertNotIn("\n", out.replace("\r\n", ""))


class UnreadableInputs(unittest.TestCase):
    def run_script(self, root, *extra):
        out = Path(root) / "out.md"
        return subprocess.run([sys.executable, str(REPO / "scripts/release_shoulds.py"), "--root", str(root),
                               "--version", "1.0.0", "--out", str(out), *extra],
                              capture_output=True, text=True)

    def check(self, r):
        self.assertEqual(r.returncode, 66, r.stderr)
        self.assertNotIn("Traceback", r.stderr)
        self.assertEqual(len(r.stderr.strip().splitlines()), 1, r.stderr)

    def test_non_utf8_prd(self):
        with tempfile.TemporaryDirectory() as root:
            d = Path(root, "internal-docs/specs/x")
            d.mkdir(parents=True)
            (d / "prd.md").write_bytes(b"- **R1** \xff\xfe (SHOULD)\n")
            self.check(self.run_script(root))

    def test_non_utf8_roadmap(self):
        with tempfile.TemporaryDirectory() as root:
            Path(root, "ROADMAP.md").write_bytes(b"# \xff\xfe\n")
            sf = Path(root, "s.txt")
            sf.write_text(SHOULDS, encoding="utf-8")
            self.check(self.run_script(root, "--shoulds", str(sf)))

    def test_unreadable_roadmap(self):
        if os.geteuid() == 0:
            self.skipTest("root reads everything")
        with tempfile.TemporaryDirectory() as root:
            rm = Path(root, "ROADMAP.md")
            rm.write_text("# R\n", encoding="utf-8")
            rm.chmod(0)
            sf = Path(root, "s.txt")
            sf.write_text(SHOULDS, encoding="utf-8")
            self.check(self.run_script(root, "--shoulds", str(sf)))


class AtomicRoadmapWrite(Base):
    def test_a_hard_link_to_the_old_roadmap_keeps_its_content(self):
        root = self.fixture()
        link = root / "roadmap.link"
        before = (root / "ROADMAP.md").read_bytes()
        os.link(root / "ROADMAP.md", link)
        r = self.release(root, "--shoulds", self.shoulds_file())
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn(URL_NEW, (root / "ROADMAP.md").read_text(encoding="utf-8"))
        self.assertEqual(link.read_bytes(), before)
        self.assertEqual([p.name for p in root.glob(".ROADMAP.md.*")], [])


class PatternIsAscii(unittest.TestCase):
    def test_unicode_digits_do_not_match_backslash_d(self):
        self.assertIsNone(profile_check.pattern_re(r"^\d+$").search("٣"))
        self.assertIsNotNone(profile_check.pattern_re(r"^\d+$").search("123"))

    def test_unicode_letters_do_not_match_backslash_w(self):
        self.assertIsNone(profile_check.pattern_re(r"^\w+$").search("é"))


if __name__ == "__main__":
    unittest.main()

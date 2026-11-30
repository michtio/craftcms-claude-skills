"""The commit commands printed by scripts/release.sh and shown in
docs/contributing.md must name every file the script edits, so following them
never leaves a bumped file uncommitted (v1.34.0 almost shipped without the
craft-project-setup version markers)."""
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
RELEASE = (REPO / "scripts" / "release.sh").read_text(encoding="utf-8")
CONTRIB = (REPO / "docs" / "contributing.md").read_text(encoding="utf-8")
EDITED = [".claude-plugin/", "CHANGELOG.md",
          "skills/craft-project-setup/references/attribution-and-upgrades.md"]


def lines(text: str, prefix: str) -> list:
    return [l for l in text.splitlines() if prefix + " " in l]


class ReleaseHint(unittest.TestCase):
    def test_script_still_edits_the_setup_reference(self):
        self.assertIn("craft-project-setup/references/attribution-and-upgrades.md", RELEASE)

    def test_printed_add_and_diff_name_every_edited_file(self):
        for cmd in ("git add", "git diff --"):
            found = [l for l in lines(RELEASE, cmd) if l.lstrip().startswith("echo")]
            self.assertTrue(found, cmd)
            for line in found:
                for path in EDITED:
                    self.assertIn(path, line, f"{cmd} hint misses {path}")

    def test_contributing_add_names_every_edited_file(self):
        found = lines(CONTRIB, "git add")
        self.assertTrue(found)
        for line in found:
            for path in EDITED:
                self.assertIn(path, line, f"contributing.md git add misses {path}")


if __name__ == "__main__":
    unittest.main()

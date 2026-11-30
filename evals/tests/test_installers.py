"""install.sh and uninstall.sh in a throwaway HOME: stale links, foreign links, the hook snippet."""

import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]


def run(script, home):
    env = {k: v for k, v in os.environ.items() if k != "CLAUDE_CONFIG_DIR"}
    env["HOME"] = str(home)  # never the caller's config directory
    return subprocess.run(["bash", str(REPO / script)], env=env, capture_output=True, text=True)


class InstallerTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.home = Path(self.tmp.name)
        self.agents = self.home / ".claude" / "agents"
        self.skills = self.home / ".claude" / "skills"
        self.agents.mkdir(parents=True)
        self.skills.mkdir(parents=True)

    def tearDown(self):
        self.tmp.cleanup()

    def test_install_links_everything_and_prunes_stale_links(self):
        (self.agents / "craft-simplifier.md").symlink_to(REPO / "agents" / "craft-simplifier.md")
        (self.skills / "craft-gone").symlink_to(str(REPO / "skills" / "craft-gone") + "/")
        (self.agents / "mine.md").symlink_to("/nonexistent/elsewhere.md")
        r = run("install.sh", self.home)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertFalse(os.path.lexists(self.agents / "craft-simplifier.md"))
        self.assertFalse(os.path.lexists(self.skills / "craft-gone"))
        self.assertTrue(os.path.lexists(self.agents / "mine.md"), "a link pointing elsewhere must stay")
        for d in (REPO / "skills").iterdir():
            if (d / "SKILL.md").is_file():
                self.assertTrue((self.skills / d.name / "SKILL.md").is_file(), d.name)
        for f in (REPO / "agents").glob("*.md"):
            self.assertTrue((self.agents / f.name).is_file(), f.name)

    def test_install_prints_a_valid_hook_snippet(self):
        out = run("install.sh", self.home).stdout
        snippet = out.split("merge this into ~/.claude/settings.json:", 1)[1].split("\nDone.", 1)[0]
        hook = json.loads(snippet)["hooks"]["SessionStart"][0]
        self.assertEqual(hook["matcher"], "startup|resume|clear|compact")
        command = hook["hooks"][0]["command"]
        self.assertIn(str(REPO / "scripts" / "craft-version.sh"), command)
        self.assertTrue((REPO / "scripts" / "craft-version.sh").is_file())
        plugin = json.loads((REPO / "hooks" / "hooks.json").read_text())["hooks"]["SessionStart"][0]
        self.assertEqual(plugin["matcher"], hook["matcher"], "snippet drifted from hooks/hooks.json")

    def test_uninstall_removes_links_and_stale_links_only(self):
        run("install.sh", self.home)
        (self.agents / "craft-simplifier.md").symlink_to(REPO / "agents" / "craft-simplifier.md")
        (self.agents / "mine.md").symlink_to("/nonexistent/elsewhere.md")
        r = run("uninstall.sh", self.home)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(sorted(p.name for p in self.agents.iterdir()), ["mine.md"])
        self.assertEqual(list(self.skills.iterdir()), [])


if __name__ == "__main__":
    unittest.main()

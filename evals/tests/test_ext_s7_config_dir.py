"""Gate amendment for extension-points S7 (R13): honor CLAUDE_CONFIG_DIR.

Claude Code keeps settings and plugins under CLAUDE_CONFIG_DIR when it is set (default ~/.claude;
https://code.claude.com/docs/en/env-vars.md). The auto-update write and the plugin-install detection
must follow it, or a user with a custom config directory gets the wrong file written.
Run: python3 -m unittest discover -s evals/tests -p 'test_ext_s7_config_dir.py' -v
"""

import json
import os
import re
import subprocess
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
AUTOUPDATE = REPO / "scripts" / "marketplace_autoupdate.py"
SKILL = REPO / "skills" / "craft-project-setup" / "SKILL.md"


class ConfigDirTest(unittest.TestCase):
    def test_writes_settings_under_claude_config_dir(self):
        with tempfile.TemporaryDirectory() as d:
            home, conf = Path(d) / "home", Path(d) / "conf"
            (home / ".claude").mkdir(parents=True)
            conf.mkdir()
            env = {"PATH": os.environ.get("PATH", "/usr/bin:/bin"), "HOME": str(home),
                   "CLAUDE_CONFIG_DIR": str(conf)}
            r = subprocess.run(["python3", str(AUTOUPDATE)], env=env, capture_output=True, text=True, timeout=30)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertTrue((conf / "settings.json").is_file(), "settings.json not written under CLAUDE_CONFIG_DIR")
            entry = json.loads((conf / "settings.json").read_text())["extraKnownMarketplaces"]["craftcms-claude-skills"]
            self.assertIs(entry["autoUpdate"], True)
            self.assertFalse((home / ".claude" / "settings.json").exists(), "wrote ~/.claude/settings.json instead")

    def test_a_symlinked_settings_file_stays_a_symlink(self):
        # A settings.json kept in a dotfiles repo is often a symlink; the write goes through it.
        with tempfile.TemporaryDirectory() as d:
            home, conf, dots = Path(d) / "home", Path(d) / "conf", Path(d) / "dotfiles"
            for p in (home, conf, dots):
                p.mkdir()
            real = dots / "settings.json"
            real.write_text('{"model": "custom"}\n')
            (conf / "settings.json").symlink_to(real)
            env = {"PATH": os.environ.get("PATH", "/usr/bin:/bin"), "HOME": str(home),
                   "CLAUDE_CONFIG_DIR": str(conf)}
            r = subprocess.run(["python3", str(AUTOUPDATE)], env=env, capture_output=True, text=True, timeout=30)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertTrue((conf / "settings.json").is_symlink(), "the symlink was replaced by a file")
            data = json.loads(real.read_text())
            self.assertEqual(data["model"], "custom")
            self.assertIs(data["extraKnownMarketplaces"]["craftcms-claude-skills"]["autoUpdate"], True)

    def test_setup_names_claude_config_dir_for_detection_and_the_write(self):
        body = SKILL.read_text(encoding="utf-8")
        para = re.search(r"\*\*Auto-update \(plugin install only\):\*\*.*?(?=\n\n\*\*|\n## )", body, re.S)
        self.assertIsNotNone(para, "auto-update paragraph missing")
        self.assertGreaterEqual(para.group(0).count("CLAUDE_CONFIG_DIR"), 2,
                                "detection and the write must both follow CLAUDE_CONFIG_DIR")


if __name__ == "__main__":
    unittest.main()

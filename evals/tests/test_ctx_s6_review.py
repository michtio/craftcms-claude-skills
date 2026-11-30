"""Review-finding tests for context-optimisation slice S6 (R11): re-enabled skills, plugin MCP names, empty apply,
stray backup. Fixtures come from test_ctx_s6.py.

    python3 -m unittest discover -s evals/tests -p 'test_ctx_s6*.py' -v
"""
from __future__ import annotations

import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))

from test_ctx_s6 import Base, MAILCHIMP, TEAM, jdump  # noqa: E402
import settings_io  # noqa: E402


class ReEnabledSkills(Base):
    """I1: a skill that another settings source mentions is never seeded "on" locally."""

    def test_user_and_shared_entries_are_not_overwritten_by_a_local_on(self):
        jdump(self.w.cfg / "settings.json", {"skillOverrides": {"seo-audit": "off"},
                                             "enabledPlugins": {}})
        jdump(self.w.project / ".claude" / "settings.json", {"skillOverrides": {"blog-ideas": "name-only"}})
        local = self.applied(skills="copywriting", plugins=None, mcp=None)
        overrides = local.get("skillOverrides", {})
        self.assertNotIn("seo-audit", overrides, "a user-level off skill got a local entry")
        self.assertNotIn("blog-ideas", overrides, "a shared name-only skill got a local entry")
        self.assertEqual(overrides.get("copywriting"), "off")

    def test_unmentioned_skills_are_still_seeded_on(self):
        jdump(self.w.cfg / "settings.json", {"skillOverrides": {"seo-audit": "off"}})
        local = self.applied(skills="copywriting", plugins=None, mcp=None)
        self.assertEqual(local["skillOverrides"].get("project-deploy"), "on")


class PluginServerNames(Base):
    """I2: plugin MCP servers register as plugin:<plugin-name>:<server-key>."""

    def test_inventory_uses_the_scoped_name(self):
        data = self.inventory()
        names = [s["name"] for s in data["mcp_servers"] if s["source"] == "plugin"]
        self.assertIn("plugin:mailchimp-claude-skills:mc-api", names)
        self.assertIn("plugin:teamtool:team-inline", names)
        self.assertNotIn("mc-api", names)

    def test_apply_denies_the_scoped_name(self):
        scoped = "plugin:mailchimp-claude-skills:mc-api"
        local = self.applied(skills=None, plugins=None, mcp=scoped)
        self.assertIn({"serverName": scoped}, local.get("deniedMcpServers", []))
        self.assertNotIn({"serverName": "mc-api"}, local.get("deniedMcpServers", []))

    def test_denied_scoped_name_reads_back_hidden(self):
        scoped = "plugin:teamtool:team-inline"
        self.applied(skills=None, plugins=None, mcp=scoped)
        found = [s for s in self.inventory()["mcp_servers"] if s["name"] == scoped]
        self.assertEqual(len(found), 1)
        self.assertTrue(found[0]["hidden"])

    def test_reference_documents_the_exact_match_rule(self):
        text = (Path(__file__).resolve().parents[2] / "skills" / "craft-project-setup" / "references"
                / "hide-unrelated.md").read_text()
        self.assertIn("plugin:<plugin-name>:<server-key>", text)
        self.assertRegex(text, r"(?i)exact")


class EmptyApply(Base):
    """M2: an apply that changes nothing writes nothing, even when the file is missing."""

    def test_nothing_requested_and_no_file_creates_no_file(self):
        shutil.rmtree(self.w.cfg / "skills")
        shutil.rmtree(self.w.project / ".claude" / "skills")
        self.w.local.unlink()
        res = self.apply(skills=None, plugins=None, mcp=None)
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertFalse(self.w.local.exists(), "an empty apply created settings.local.json")


class StrayBackup(unittest.TestCase):
    """M3: a refused write leaves no backup behind."""

    def test_changed_file_refused_without_a_backup(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "settings.local.json"
            path.write_text('{"a": 1}\n')
            loaded = settings_io.read_settings(path)
            path.write_text('{"a": 1, "concurrent": true}\n')
            with self.assertRaises(RuntimeError):
                settings_io.write_settings(loaded, {"a": 2})
            self.assertEqual([p.name for p in Path(tmp).iterdir() if ".bak" in p.name], [],
                             "a stray backup was left by the refused write")
            self.assertEqual(json.loads(path.read_text()), {"a": 1, "concurrent": True})


if __name__ == "__main__":
    unittest.main()

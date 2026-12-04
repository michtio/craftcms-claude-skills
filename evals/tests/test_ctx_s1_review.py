"""Review fixes for context optimisation S1.

- CI must fetch history: scripts/move_check.py reads moved text from a base commit.
- The plugin manifest lists its agents, so agents/references/**/*.md is never
  registered as an agent (a manifest `agents` key replaces the folder scan).
- Every feature-builder hand-back, including a stop, ends with the per-R-id table;
  the table's format moved to the hand-back reference.
"""
from __future__ import annotations

import json
import re
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]


class CiFetchesHistory(unittest.TestCase):
    def test_check_job_checks_out_full_history(self):
        wf = (REPO / ".github/workflows/skills-validation.yml").read_text(encoding="utf-8")
        job = wf.split("run: sh scripts/check.sh", 1)[0]
        checkout = job[job.rindex("actions/checkout@"):]
        self.assertRegex(checkout, r"fetch-depth:\s*0", "check.sh job needs fetch-depth: 0 for move_check.py")


class ReferencesAreNotAgents(unittest.TestCase):
    def test_manifest_lists_only_top_level_agents(self):
        manifest = json.loads((REPO / ".claude-plugin/plugin.json").read_text(encoding="utf-8"))
        agents = manifest.get("agents")
        self.assertIsInstance(agents, list, "plugin.json must list agents explicitly")
        expected = sorted(f"./agents/{p.name}" for p in (REPO / "agents").glob("*.md"))
        self.assertEqual(sorted(agents), expected)
        self.assertFalse([a for a in agents if "references" in a])


class PerRidReportOnEveryHandBack(unittest.TestCase):
    def test_spec_gate_requires_the_table_on_stops_too(self):
        text = (REPO / "agents/craft-feature-builder.md").read_text(encoding="utf-8")
        spec_gate = text.split("## Spec gate", 1)[1].split("\n## ", 1)[0]
        self.assertRegex(spec_gate, r"(?i)per-R-id")
        self.assertRegex(spec_gate, r"(?i)stop")
        self.assertIn("<pack>/agents/references/craft-feature-builder/hand-back.md", spec_gate)


if __name__ == "__main__":
    unittest.main()

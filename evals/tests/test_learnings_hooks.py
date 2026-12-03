"""Hooks queue pack agents' Learnings lines and remind about a non-empty queue (R2, R4)."""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
HOOK = REPO / "scripts" / "learnings_hook.py"
HOOKS_JSON = REPO / "hooks" / "hooks.json"
REPORT = "Done.\nVerify: ok\nLearnings: craft-mcp is silent on sortOrder, see https://craftcms.com/docs/5.x/x.html"


class HookTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.proj = Path(self.tmp.name)
        (self.proj / "CLAUDE.md").write_text("# P\n\nPack learnings: report\n")

    def tearDown(self):
        self.tmp.cleanup()

    def run_hook(self, mode, payload):
        env = dict(os.environ, CLAUDE_PROJECT_DIR=str(self.proj))
        return subprocess.run([sys.executable, str(HOOK), mode], input=json.dumps(payload), text=True,
                              capture_output=True, env=env, cwd=self.proj, timeout=30)

    def queue(self):
        q = self.proj / ".ai" / "pack-learnings.jsonl"
        return [json.loads(l) for l in q.read_text().splitlines()] if q.exists() else []

    def test_subagent_stop_queues_the_line(self):
        r = self.run_hook("queue", {"hook_event_name": "SubagentStop", "agent_type": "craftcms-claude-skills:craft-debugger",
                                    "last_assistant_message": REPORT})
        self.assertEqual(r.returncode, 0, r.stderr)
        q = self.queue()
        self.assertEqual(len(q), 1)
        self.assertIn("sortOrder", q[0]["text"])
        self.assertEqual(q[0]["agent"], "craft-debugger")

    def test_handback_tool_input_queues_the_line(self):
        self.run_hook("queue", {"hook_event_name": "PostToolUse", "tool_name": "SubagentHandback",
                                "agent_type": "craftcms-claude-skills:craft-feature-builder",
                                "tool_input": {"message": REPORT}})
        self.assertEqual(len(self.queue()), 1)

    def test_same_line_twice_is_queued_once(self):
        p = {"hook_event_name": "SubagentStop", "agent_type": "craftcms-claude-skills:craft-debugger",
             "last_assistant_message": REPORT}
        self.run_hook("queue", p)
        self.run_hook("queue", p)
        self.assertEqual(len(self.queue()), 1)

    def test_none_other_agents_and_unset_projects_queue_nothing(self):
        self.run_hook("queue", {"agent_type": "craftcms-claude-skills:craft-debugger",
                                "last_assistant_message": "Done.\nLearnings: none"})
        self.run_hook("queue", {"agent_type": "general-purpose", "last_assistant_message": REPORT})
        self.assertEqual(self.queue(), [])
        (self.proj / "CLAUDE.md").write_text("# P\n")
        r = self.run_hook("queue", {"agent_type": "craftcms-claude-skills:craft-debugger", "last_assistant_message": REPORT})
        self.assertEqual(r.returncode, 0)
        self.assertEqual(self.queue(), [])

    def test_bad_input_is_a_silent_no_op(self):
        env = dict(os.environ, CLAUDE_PROJECT_DIR=str(self.proj))
        r = subprocess.run([sys.executable, str(HOOK), "queue"], input="not json", text=True, capture_output=True, env=env)
        self.assertEqual((r.returncode, r.stdout), (0, ""))

    def test_remind_only_with_a_queue_and_report(self):
        self.assertEqual(self.run_hook("remind", {"hook_event_name": "SessionStart"}).stdout, "")
        self.run_hook("queue", {"agent_type": "craftcms-claude-skills:craft-debugger", "last_assistant_message": REPORT})
        out = self.run_hook("remind", {"hook_event_name": "SessionStart"}).stdout
        ctx = json.loads(out)["hookSpecificOutput"]
        self.assertEqual(ctx["hookEventName"], "SessionStart")
        self.assertIn("1 pack learning", ctx["additionalContext"])
        self.assertIn("pack-learnings.md", ctx["additionalContext"])
        (self.proj / "CLAUDE.md").write_text("# P\n\nPack learnings: off\n")
        self.assertEqual(self.run_hook("remind", {"hook_event_name": "SessionStart"}).stdout, "")

    def test_hooks_json_wires_all_three(self):
        h = json.loads(HOOKS_JSON.read_text())["hooks"]
        self.assertIn("learnings_hook.py", json.dumps(h["SubagentStop"]))
        post = [g for g in h["PostToolUse"] if g["matcher"] == "SubagentHandback"]
        self.assertTrue(post and "learnings_hook.py" in json.dumps(post))
        self.assertTrue(any("learnings_hook.py" in json.dumps(g) and "remind" in json.dumps(g) for g in h["SessionStart"]))


if __name__ == "__main__":
    unittest.main()

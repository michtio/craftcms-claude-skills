#!/usr/bin/env python3
"""Hook entry points for pack learnings. Always exits 0 and never blocks a session.

  learnings_hook.py queue   SubagentStop, or PostToolUse on SubagentHandback: queues the final
                            `Learnings:` line of a craftcms-claude-skills agent's report, only when
                            the project's CLAUDE.md says `Pack learnings: report`. Prints nothing.
  learnings_hook.py remind  SessionStart: when the queue has entries and reporting is on, adds one
                            line of context so the session offers to report them at the end of the task.
Reads the hook JSON on stdin. Standard library only.
"""
import contextlib
import io
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import learnings  # noqa: E402

PREFIX = "craftcms-claude-skills:"


def project_dir() -> Path:
    return Path(os.environ.get("CLAUDE_PROJECT_DIR") or os.getcwd())


def learnings_line(report: str) -> str:
    lines = [l.strip() for l in (report or "").splitlines() if l.strip()]
    if lines and lines[-1].lower().startswith("learnings:"):
        return lines[-1]
    return ""


def queue(payload: dict) -> None:
    agent = str(payload.get("agent_type") or "")
    if not agent.startswith(PREFIX):
        return
    report = ""
    tool_input = payload.get("tool_input")
    if isinstance(tool_input, dict) and isinstance(tool_input.get("message"), str):
        report = tool_input["message"]
    elif isinstance(payload.get("last_assistant_message"), str):
        report = payload["last_assistant_message"]
    line = learnings_line(report)
    project = project_dir()
    if not line or learnings.setting(project) != "report":
        return
    with contextlib.redirect_stdout(io.StringIO()):
        learnings.cmd_add(project, line, agent[len(PREFIX):])


def remind(payload: dict) -> None:
    project = project_dir()
    if learnings.setting(project) != "report":
        return
    n = len(learnings.read_queue(project))
    if not n:
        return
    noun = "pack learning" if n == 1 else "pack learnings"
    ctx = (f"{n} {noun} queued in .ai/pack-learnings.jsonl. When the current task ends, offer to report them "
           f"by following skills/craft-project-setup/references/pack-learnings.md in the craftcms-claude-skills pack; "
           f"never post without the user's yes.")
    print(json.dumps({"hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext": ctx}}))


def main() -> int:
    try:
        payload = json.loads(sys.stdin.read() or "{}")
        if not isinstance(payload, dict):
            return 0
        mode = sys.argv[1] if len(sys.argv) > 1 else ""
        if mode == "queue":
            queue(payload)
        elif mode == "remind":
            remind(payload)
    except Exception:
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main())

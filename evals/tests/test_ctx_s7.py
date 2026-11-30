"""Gate tests for context-optimisation slice S7 (R12; AC11): agents see only their own MCP servers.

R12: every pack agent sees only the MCP servers its job needs. Claude Code matches a `tools` entry to one exact
server name (`mcp__<server>` or `mcp__<server>__*`); a prefix such as `mcp__chrome-devtools*` matches nothing, a
plugin server's tools are `mcp__plugin_<plugin>_<server>`, and an entry for an absent server is ignored when
another entry resolves (probe, 2026-11-30). So each agent names the browser server under every known name and
Craft's MCP server under the name setup suggests, `craft`.

Contract fixed by these tests (the builder implements against it):

    Agent `tools` (frontmatter line of agents/*.md), MCP entries exactly:
        browser (all three)  craft-feature-builder, craft-site-builder, craft-debugger, craft-code-reviewer
                             mcp__chrome-devtools, mcp__chrome-devtools-isolated,
                             mcp__plugin_chrome-devtools-mcp_chrome-devtools
        mcp__craft           craft-feature-builder, craft-site-builder, craft-debugger
        none                 craft-planner, craft-code-reviewer-deep, craft-gate-writer, craft-review-checker
      Every agent has a `tools` line; no entry is a bare `mcp__*`, a bare `mcp__`, or a prefix glob.
      docs/agents.md mirrors each agent's MCP entries on its **Tools:** line, and its intro says a `tools`
      entry "matches one exact server name".

    Server name: skills/craft-mcp (SKILL.md, references/client-setup.md) and skills/craft-project-setup
      (SKILL.md or references/*.md) suggest `claude mcp add ... craft ...`; every `claude mcp add` in the
      craft-mcp pair names the server `craft`. Both skills say a server under another name is
      "not visible to the pack's agents".

    Run rule: docs/agents.md and docs/brief-format.md both say work in a Craft repo
      "uses the pack's agents, or a general-purpose agent only with an explicit tool list",
      and "never an unscoped one".

    Inline pattern: docs/agents.md has a `## Inline MCP servers` section that shows `mcpServers:` in a fenced
      frontmatter example, names `.claude/agents/` and `~/.claude/agents/`, says the server
      "never loads in the main session" (stated once in the file), and says
      "plugin agents ignore `mcpServers`".

Run: python3 -m unittest discover -s evals/tests -p 'test_ctx_s7.py' -v
"""

import re
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
AGENTS = REPO / "agents"
DOC_AGENTS = REPO / "docs/agents.md"
DOC_BRIEF = REPO / "docs/brief-format.md"
MCP_SKILL = REPO / "skills/craft-mcp/SKILL.md"
MCP_CLIENT = REPO / "skills/craft-mcp/references/client-setup.md"
SETUP_DIR = REPO / "skills/craft-project-setup"

BROWSER = {
    "mcp__chrome-devtools",
    "mcp__chrome-devtools-isolated",
    "mcp__plugin_chrome-devtools-mcp_chrome-devtools",
}
CRAFT = {"mcp__craft"}
EXPECTED = {
    "craft-feature-builder": BROWSER | CRAFT,
    "craft-site-builder": BROWSER | CRAFT,
    "craft-debugger": BROWSER | CRAFT,
    "craft-code-reviewer": set(BROWSER),
    "craft-planner": set(),
    "craft-code-reviewer-deep": set(),
    "craft-gate-writer": set(),
    "craft-review-checker": set(),
}

RUN_RULE = "uses the pack's agents, or a general-purpose agent only with an explicit tool list"
NEVER_UNSCOPED = "never an unscoped one"
NOT_VISIBLE = "not visible to the pack's agents"
EXACT_MATCH = "matches one exact server name"
INLINE_HEADING = "## Inline MCP servers"
NEVER_MAIN = "never loads in the main session"
PLUGIN_IGNORE = "plugin agents ignore `mcpServers`"

ADD_RE = re.compile(r"claude mcp add\s+(?:--?[\w-]+(?:[ =]\S+)?\s+)*?([A-Za-z0-9][A-Za-z0-9_.-]*)(?=\s)")


def read(p):
    return p.read_text(encoding="utf-8")


def has(case, phrase, text, where):
    case.assertTrue(phrase in text, f"{where}: missing '{phrase}'")


def tools_of(path):
    text = read(path)
    m = re.match(r"(?s)^---\n(.*?)\n---\n", text)
    assert m, f"{path.name}: no frontmatter"
    line = re.search(r"(?m)^tools:\s*(.*)$", m.group(1))
    assert line, f"{path.name}: no tools line"
    return [t.strip() for t in line.group(1).split(",") if t.strip()]


def mcp_entries(tools):
    return {t for t in tools if t.startswith("mcp__")}


def section(text, heading):
    i = text.find(heading + "\n")
    if i < 0:
        return ""
    rest = text[i + len(heading) + 1:]
    m = re.search(r"(?m)^## ", rest)
    return rest[: m.start()] if m else rest


def add_names(text):
    return ADD_RE.findall(text)


def setup_text():
    files = [SETUP_DIR / "SKILL.md"] + sorted((SETUP_DIR / "references").glob("*.md"))
    return "\n".join(read(f) for f in files)


class AgentEntries(unittest.TestCase):
    """Each agent's frontmatter `tools` names exactly its own MCP servers."""

    def test_exact_mcp_entries_per_agent(self):
        names = {p.stem for p in AGENTS.glob("*.md")}
        self.assertEqual(names, set(EXPECTED), "agents/ and the expected map disagree")
        for name in EXPECTED:
            with self.subTest(agent=name):
                self.assertEqual(mcp_entries(tools_of(AGENTS / f"{name}.md")), EXPECTED[name])

    def test_browser_agents_list_every_browser_name(self):
        for name in ("craft-feature-builder", "craft-site-builder", "craft-debugger", "craft-code-reviewer"):
            with self.subTest(agent=name):
                missing = BROWSER - set(tools_of(AGENTS / f"{name}.md"))
                self.assertFalse(missing, f"{name} misses {sorted(missing)}")

    def test_craft_mcp_on_builders_and_debugger_only(self):
        for name, want in EXPECTED.items():
            with self.subTest(agent=name):
                has = "mcp__craft" in tools_of(AGENTS / f"{name}.md")
                self.assertEqual(has, "mcp__craft" in want)

    def test_no_wildcard_and_scoped_agents_keep_tools(self):
        for p in sorted(AGENTS.glob("*.md")):
            tools = tools_of(p)
            with self.subTest(agent=p.stem):
                for t in tools:
                    self.assertNotIn(t, ("mcp__", "mcp__*", "mcp"), f"{p.stem} lists a bare MCP entry")
                    if t.startswith("mcp__") and "*" in t:
                        self.assertRegex(t, r"^mcp__[\w-]+__\*$", f"{p.stem}: prefix glob {t} matches nothing")
                self.assertTrue(mcp_entries(tools) or not EXPECTED[p.stem])
                if EXPECTED[p.stem]:
                    self.assertIn("ToolSearch", tools, f"{p.stem} needs ToolSearch to load deferred MCP tools")
                    self.assertEqual(mcp_entries(tools), EXPECTED[p.stem])


class DocsMirror(unittest.TestCase):
    """docs/agents.md shows the same MCP entries and the exact-name rule."""

    def test_tools_lines_mirror_frontmatter(self):
        text = read(DOC_AGENTS)
        for name, want in EXPECTED.items():
            sec = section(text, f"## {name}")
            line = re.search(r"(?m)^\*\*Tools:\*\*(.*)$", sec)
            with self.subTest(agent=name):
                self.assertIsNotNone(line, f"docs/agents.md: no Tools line for {name}")
                got = set(re.findall(r"mcp__[\w-]+", line.group(1)))
                self.assertEqual(got, want)

    def test_intro_states_exact_name_matching(self):
        intro = read(DOC_AGENTS).split("\n## ", 1)[0]
        has(self, EXACT_MATCH, intro, "docs/agents.md intro")
        for entry in sorted(BROWSER | CRAFT):
            has(self, entry, intro, "docs/agents.md intro")


class ServerName(unittest.TestCase):
    """craft-mcp and craft-project-setup suggest `craft` and say other names stay invisible to agents."""

    def test_craft_mcp_suggests_craft(self):
        names = add_names(read(MCP_SKILL) + "\n" + read(MCP_CLIENT))
        self.assertIn("craft", names, "craft-mcp never suggests `claude mcp add ... craft`")

    def test_craft_mcp_uses_no_other_name(self):
        names = add_names(read(MCP_SKILL) + "\n" + read(MCP_CLIENT))
        self.assertTrue(names)
        self.assertEqual(set(names), {"craft"}, f"craft-mcp suggests other server names: {sorted(set(names))}")

    def test_craft_mcp_says_other_names_invisible(self):
        has(self, NOT_VISIBLE, read(MCP_SKILL) + "\n" + read(MCP_CLIENT), "craft-mcp")

    def test_setup_suggests_craft(self):
        self.assertIn("craft", add_names(setup_text()), "craft-project-setup never suggests the `craft` name")

    def test_setup_says_other_names_invisible(self):
        has(self, NOT_VISIBLE, setup_text(), "craft-project-setup")


class RunRule(unittest.TestCase):
    """Work in a Craft repo uses scoped agents only."""

    def test_agents_doc_states_run_rule(self):
        text = read(DOC_AGENTS)
        has(self, RUN_RULE, text, "docs/agents.md")
        has(self, NEVER_UNSCOPED, text, "docs/agents.md")

    def test_brief_format_states_run_rule(self):
        text = read(DOC_BRIEF)
        has(self, RUN_RULE, text, "docs/brief-format.md")
        has(self, NEVER_UNSCOPED, text, "docs/brief-format.md")


class InlinePattern(unittest.TestCase):
    """docs/agents.md describes defining an MCP server inline in a project or user agent."""

    def sec(self):
        sec = section(read(DOC_AGENTS), INLINE_HEADING)
        self.assertTrue(sec, f"docs/agents.md has no '{INLINE_HEADING}' section")
        return sec

    def test_section_shows_mcpservers_example(self):
        blocks = re.findall(r"(?s)```[^\n]*\n(.*?)```", self.sec())
        self.assertTrue(any(re.search(r"(?m)^mcpServers:", b) for b in blocks), "no fenced mcpServers: example")

    def test_section_names_project_and_user_agents(self):
        sec = self.sec()
        self.assertIn("~/.claude/agents/", sec)
        self.assertIn(".claude/agents/", sec.replace("~/.claude/agents/", ""))

    def test_section_says_never_in_main_session_once(self):
        sec = self.sec()
        self.assertIn(NEVER_MAIN, sec)
        self.assertEqual(read(DOC_AGENTS).count(NEVER_MAIN), 1, "the inline pattern is stated more than once")

    def test_section_states_plugin_limit(self):
        self.assertIn(PLUGIN_IGNORE, self.sec())


if __name__ == "__main__":
    unittest.main()

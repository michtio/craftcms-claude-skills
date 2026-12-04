"""Gate tests: context optimisation S1, startup budget target and verbatim moves.

Spec: internal-docs/specs/2026-11-30-context-optimisation (R5, R6, R7; AC5, AC6).

  R5/AC5  scripts/agent_budget.py fails any agent above 90% of its cap, naming the agent
          and saying `90%`: 44,236 bytes of 48 KB; 14,745 bytes for craft-review-checker
          (16 KB). Preloaded skills resolve from the repo's skills/ under --agents.
  R6/AC6  scripts/move_check.py [--repo DIR] [--manifest PATH] (default manifest
          <repo>/scripts/data/moves.json) proves each moved block, read from
          `git show <base>:<from>`, sits contiguously and byte-identical in `to`, its
          start line is gone from `from`, and `from` has a pointer line naming
          `<pack>/<to>` and the word stop. An empty or missing manifest fails.
  Item 3  agents name pack files as `<pack>/<path>`, define `<pack>` on one line with
          ${CLAUDE_PLUGIN_ROOT} and a readlink fallback, never name docs/brief-format.md
          or agents/references/ bare, and every `<pack>/` path exists.
  Item 4  the manifest holds the feature-builder and debugger moves; the
          `At most N agents per run` line stays in craft-feature-builder.md.
  Item 5  craft-site-builder preloads craft-site and craft-twig-guidelines only and
          loads craft-content-modeling with the Skill tool before content-model work.

Run: python3 -m unittest evals.tests.test_ctx_s1
"""

import json
import os
import re
import subprocess
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
BUDGET = REPO / "scripts" / "agent_budget.py"
MOVE = REPO / "scripts" / "move_check.py"
MANIFEST = REPO / "scripts" / "data" / "moves.json"
AGENTS = REPO / "agents"

TARGET = 44236          # 90% of 49,152 (48 KB), rounded down
CHECKER_TARGET = 14745  # 90% of 16,384 (16 KB), rounded down
CAP = 48 * 1024
CHECKER_CAP = 16 * 1024

REQUIRED_MOVES = [
    ("agents/craft-feature-builder.md", "### Manual testing", "## Implementation rules",
     "agents/references/craft-feature-builder/manual-testing.md"),
    ("agents/craft-feature-builder.md", "## Simplification pass (before handoff)", "## Reuse before writing",
     "agents/references/craft-feature-builder/hand-back.md"),
    ("agents/craft-debugger.md", "## Browser Debugging (Chrome DevTools MCP)", "## Rules",
     "agents/references/craft-debugger/browser-debugging.md"),
]


def py(*args, cwd=REPO):
    return subprocess.run(["python3", *map(str, args)], cwd=cwd, capture_output=True, text=True, timeout=120)


def git(cwd, *args):
    return subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True).stdout


def frontmatter(path):
    return path.read_text(encoding="utf-8").split("\n---", 1)[0]


def preloads(path):
    m = re.search(r"^skills:\s*(.+)$", frontmatter(path), re.M)
    return [s.strip() for s in m.group(1).split(",") if s.strip()] if m else []


def startup_bytes(path):
    return path.stat().st_size + sum((REPO / "skills" / s / "SKILL.md").stat().st_size for s in preloads(path))


# =========================================================================
# R5 / AC5: the 90% budget target
# =========================================================================

class BudgetTarget(unittest.TestCase):
    """agent_budget.py fails above 90% of the cap, naming the agent and `90%`."""

    def write_agent(self, d, name, size, skills=None, tools="Read, Grep"):
        head = f"---\nname: {name}\ndescription: Fixture agent.\ntools: {tools}\nmodel: sonnet\n"
        if skills:
            head += f"skills: {', '.join(skills)}\n"
        head += "---\n\n"
        body_len = size - len(head.encode("utf-8")) - 1
        self.assertGreater(body_len, 0)
        (Path(d) / f"{name}.md").write_text(head + "x" * body_len + "\n", encoding="utf-8")
        self.assertEqual((Path(d) / f"{name}.md").stat().st_size, size)

    def run_budget(self, d):
        return py(BUDGET, "--agents", d)

    def assert_fails_naming(self, r, name):
        out = r.stdout + r.stderr
        self.assertEqual(r.returncode, 1, out)
        self.assertTrue(any(name in line and "90%" in line for line in out.splitlines()),
                        f"no output line names {name} with 90%:\n{out}")

    def test_agent_one_byte_above_90_percent_fails(self):
        with tempfile.TemporaryDirectory() as d:
            self.write_agent(d, "fixture-agent", TARGET + 1)
            self.assert_fails_naming(self.run_budget(d), "fixture-agent")

    def test_agent_at_90_percent_passes(self):
        with tempfile.TemporaryDirectory() as d:
            self.write_agent(d, "fixture-agent", TARGET)
            r = self.run_budget(d)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def test_checker_one_byte_above_its_90_percent_fails(self):
        with tempfile.TemporaryDirectory() as d:
            self.write_agent(d, "craft-review-checker", CHECKER_TARGET + 1)
            self.assert_fails_naming(self.run_budget(d), "craft-review-checker")

    def test_checker_at_its_90_percent_passes(self):
        with tempfile.TemporaryDirectory() as d:
            self.write_agent(d, "craft-review-checker", CHECKER_TARGET)
            r = self.run_budget(d)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def test_preloaded_skill_counts_toward_90_percent(self):
        skill = (REPO / "skills" / "craftcms" / "SKILL.md").stat().st_size
        with tempfile.TemporaryDirectory() as d:
            self.write_agent(d, "fixture-agent", TARGET + 1 - skill, skills=["craftcms"])
            self.assert_fails_naming(self.run_budget(d), "fixture-agent")
        with tempfile.TemporaryDirectory() as d:
            self.write_agent(d, "fixture-agent", TARGET - skill, skills=["craftcms"])
            r = self.run_budget(d)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def test_one_failing_agent_among_passing_ones_fails_naming_only_it(self):
        with tempfile.TemporaryDirectory() as d:
            self.write_agent(d, "small-agent", 4000)
            self.write_agent(d, "big-agent", TARGET + 1)
            r = self.run_budget(d)
            self.assert_fails_naming(r, "big-agent")
            self.assertFalse(any("small-agent" in line and "90%" in line for line in r.stdout.splitlines()))

    def test_above_the_cap_still_fails(self):
        with tempfile.TemporaryDirectory() as d:
            self.write_agent(d, "fixture-agent", CAP + 1)
            r = self.run_budget(d)
            self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
            self.assertIn("fixture-agent", r.stdout + r.stderr)

    def test_repo_agents_pass_the_script(self):
        r = py(BUDGET)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def test_repo_agents_within_90_percent_counted_independently(self):
        for p in sorted(AGENTS.glob("*.md")):
            limit = CHECKER_TARGET if p.stem == "craft-review-checker" else TARGET
            with self.subTest(agent=p.stem):
                self.assertLessEqual(startup_bytes(p), limit)


# =========================================================================
# R6 / AC6: move_check.py on a throwaway repository
# =========================================================================

AGENT_BASE = """---
name: fixture-agent
---

# Fixture agent

## Keep

Keep this line at startup.

## Rare procedure

Step one: run `ddev craft up`.
  Indented step two, with two trailing spaces.\x20\x20
| a | b |
|---|---|

## Rules

- Rule one.
"""

OTHER_BASE = """---
name: other-agent
---

## Core

Core text.

## Tail procedure

Tail line one.
Tail line two.
"""

BLOCK_START = "## Rare procedure"
BLOCK_END = "## Rules"
TO = "agents/references/fixture-agent/rare.md"
OTHER_TO = "agents/references/other-agent/tail.md"
POINTER = f"Rare procedure (setup, migrations): read `<pack>/{TO}` before running it; stop if it is missing.\n"
OTHER_POINTER = f"Tail procedure: read `<pack>/{OTHER_TO}` when you reach it; Stop when it is missing.\n"


def block(text, start, end):
    lines = text.splitlines(keepends=True)
    i = lines.index(start + "\n")
    j = lines.index(end + "\n") if end is not None else len(lines)
    return "".join(lines[i:j])


class MoveCheck(unittest.TestCase):
    def setUp(self):
        # Without the script every failure case would pass for the wrong reason.
        self.assertTrue(MOVE.is_file(), "scripts/move_check.py missing")
        self.tmp = tempfile.TemporaryDirectory()
        self.repo = Path(self.tmp.name) / "pack"
        self.repo.mkdir()
        git(self.repo, "init", "-q")
        git(self.repo, "config", "user.name", "gate")
        git(self.repo, "config", "user.email", "gate@example.com")
        git(self.repo, "config", "commit.gpgsign", "false")
        self.write("agents/fixture-agent.md", AGENT_BASE)
        self.write("agents/other-agent.md", OTHER_BASE)
        git(self.repo, "add", "-A")
        git(self.repo, "commit", "-qm", "base")
        self.base = git(self.repo, "rev-parse", "HEAD").strip()
        self.moved = block(AGENT_BASE, BLOCK_START, BLOCK_END)
        self.other_moved = block(OTHER_BASE, "## Tail procedure", None)
        self.manifest = {"base": self.base, "moves": [
            {"from": "agents/fixture-agent.md", "start": BLOCK_START, "end": BLOCK_END, "to": TO},
            {"from": "agents/other-agent.md", "start": "## Tail procedure", "end": None, "to": OTHER_TO},
        ]}
        self.apply_move()

    def tearDown(self):
        self.tmp.cleanup()

    def write(self, rel, text):
        p = self.repo / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")

    def read(self, rel):
        return (self.repo / rel).read_text(encoding="utf-8")

    def apply_move(self, agent_from=None, ref=None, other_from=None, other_ref=None):
        self.write("agents/fixture-agent.md",
                   agent_from if agent_from is not None else AGENT_BASE.replace(self.moved, POINTER + "\n"))
        self.write(TO, ref if ref is not None else "# Rare procedure\n\nLoaded on demand.\n\n" + self.moved + "\nEnd.\n")
        self.write("agents/other-agent.md",
                   other_from if other_from is not None else OTHER_BASE.replace(self.other_moved, OTHER_POINTER))
        self.write(OTHER_TO, other_ref if other_ref is not None else "# Tail\n\n" + self.other_moved)

    def run_check(self, manifest=None, default_path=False):
        data = self.manifest if manifest is None else manifest
        if default_path:
            self.write("scripts/data/moves.json", json.dumps(data))
            return py(MOVE, "--repo", self.repo)
        path = Path(self.tmp.name) / "moves.json"
        path.write_text(data if isinstance(data, str) else json.dumps(data), encoding="utf-8")
        return py(MOVE, "--repo", self.repo, "--manifest", path)

    def assert_fails_naming(self, r, rel):
        out = r.stdout + r.stderr
        self.assertEqual(r.returncode, 1, out)
        self.assertIn(rel, out)

    # Passing cases

    def test_identical_move_passes_with_one_summary_line(self):
        r = self.run_check()
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        lines = [l for l in (r.stdout + r.stderr).splitlines() if l.strip()]
        self.assertEqual(len(lines), 1, r.stdout + r.stderr)

    def test_default_manifest_path_is_scripts_data_moves_json(self):
        r = self.run_check(default_path=True)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def test_block_is_read_from_base_after_the_move_is_committed(self):
        git(self.repo, "add", "-A")
        git(self.repo, "commit", "-qm", "move")
        r = self.run_check()
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    # Failing cases

    def test_one_changed_byte_in_a_moved_line_fails(self):
        self.apply_move(ref="# Rare procedure\n\n" + self.moved.replace("ddev craft up", "ddev craft uP"))
        self.assert_fails_naming(self.run_check(), "agents/fixture-agent.md")

    def test_stripped_trailing_whitespace_fails(self):
        self.apply_move(ref="# Rare procedure\n\n" + self.moved.replace("trailing spaces.  \n", "trailing spaces.\n"))
        self.assert_fails_naming(self.run_check(), "agents/fixture-agent.md")

    def test_line_inserted_inside_the_block_fails(self):
        self.apply_move(ref=self.moved.replace("| a | b |\n", "Inserted.\n| a | b |\n"))
        self.assert_fails_naming(self.run_check(), "agents/fixture-agent.md")

    def test_lines_out_of_order_fails(self):
        swapped = self.moved.replace("| a | b |\n|---|---|\n", "|---|---|\n| a | b |\n")
        self.assertNotEqual(swapped, self.moved)
        self.apply_move(ref=swapped)
        self.assert_fails_naming(self.run_check(), "agents/fixture-agent.md")

    def test_missing_reference_fails(self):
        (self.repo / TO).unlink()
        self.assert_fails_naming(self.run_check(), "agents/fixture-agent.md")

    def test_changed_byte_in_a_block_running_to_end_of_file_fails(self):
        self.apply_move(other_ref=self.other_moved.replace("Tail line two.", "Tail line 2."))
        self.assert_fails_naming(self.run_check(), "agents/other-agent.md")

    def test_start_line_still_in_from_fails(self):
        kept_heading = AGENT_BASE.replace(self.moved, BLOCK_START + "\n\n" + POINTER + "\n")
        self.apply_move(agent_from=kept_heading)
        self.assert_fails_naming(self.run_check(), "agents/fixture-agent.md")

    def test_missing_pointer_fails(self):
        self.apply_move(agent_from=AGENT_BASE.replace(self.moved, ""))
        self.assert_fails_naming(self.run_check(), "agents/fixture-agent.md")

    def test_pointer_without_stop_fails(self):
        self.apply_move(agent_from=AGENT_BASE.replace(self.moved, f"Rare procedure: read `<pack>/{TO}`.\n\n"))
        self.assert_fails_naming(self.run_check(), "agents/fixture-agent.md")

    def test_pointer_without_pack_prefix_fails(self):
        self.apply_move(agent_from=AGENT_BASE.replace(self.moved, f"Rare procedure: read `{TO}`; stop if it is missing.\n\n"))
        self.assert_fails_naming(self.run_check(), "agents/fixture-agent.md")

    def test_reference_broken_in_working_tree_after_commit_fails(self):
        git(self.repo, "add", "-A")
        git(self.repo, "commit", "-qm", "move")
        self.write(TO, "# Rare procedure\n\nEmptied.\n")
        self.assert_fails_naming(self.run_check(), "agents/fixture-agent.md")

    def test_each_failure_is_one_line_naming_from(self):
        self.apply_move(ref="# Rare procedure\n", agent_from=AGENT_BASE)
        r = self.run_check()
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        # Three failures (block not in the reference, start line still in from, no pointer),
        # each on its own line naming the from file.
        bad = [l for l in (r.stdout + r.stderr).splitlines() if "agents/fixture-agent.md" in l]
        self.assertGreaterEqual(len(bad), 3, r.stdout + r.stderr)

    def test_empty_moves_list_fails(self):
        r = self.run_check(manifest={"base": self.base, "moves": []})
        self.assertNotEqual(r.returncode, 0, r.stdout + r.stderr)

    def test_empty_manifest_file_fails(self):
        r = self.run_check(manifest="")
        self.assertNotEqual(r.returncode, 0, r.stdout + r.stderr)

    def test_missing_manifest_fails(self):
        r = py(MOVE, "--repo", self.repo, "--manifest", Path(self.tmp.name) / "absent.json")
        self.assertNotEqual(r.returncode, 0, r.stdout + r.stderr)
        r = py(MOVE, "--repo", self.repo)  # no scripts/data/moves.json in the fixture repo
        self.assertNotEqual(r.returncode, 0, r.stdout + r.stderr)


# =========================================================================
# R6 / R7 / AC6: the real moves (item 4)
# =========================================================================

def agent_lines(rel):
    return (REPO / rel).read_text(encoding="utf-8").splitlines(keepends=True)


class RealMoves(unittest.TestCase):
    def manifest(self):
        self.assertTrue(MANIFEST.is_file(), "scripts/data/moves.json missing")
        return json.loads(MANIFEST.read_text(encoding="utf-8"))

    def test_move_check_passes_on_the_repo(self):
        self.assertTrue(MOVE.is_file(), "scripts/move_check.py missing")
        r = py(MOVE)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def test_manifest_holds_the_required_moves(self):
        moves = self.manifest()["moves"]
        have = {(m["from"], m["start"], m["end"], m["to"]) for m in moves}
        for move in REQUIRED_MOVES:
            with self.subTest(move=move[1]):
                self.assertIn(move, have)

    def test_manifest_base_is_an_ancestor_holding_each_block(self):
        data = self.manifest()
        for m in data["moves"]:
            # S2: a move may carry its own base, overriding the top-level one.
            base = m.get("base", data["base"])
            with self.subTest(move=m["start"]):
                r = subprocess.run(["git", "merge-base", "--is-ancestor", base, "HEAD"], cwd=REPO)
                self.assertEqual(r.returncode, 0, f"base {base} is not an ancestor of HEAD")
                old = git(REPO, "show", f"{base}:{m['from']}").splitlines()
                self.assertIn(m["start"], old)
                if m["end"] is not None:
                    self.assertIn(m["end"], old)
                    self.assertLess(old.index(m["start"]), old.index(m["end"]))

    def test_each_move_is_verbatim_counted_independently(self):
        data = self.manifest()
        for m in data["moves"]:
            with self.subTest(move=m["start"]):
                old = git(REPO, "show", f"{m.get('base', data['base'])}:{m['from']}").splitlines(keepends=True)
                i = old.index(m["start"] + "\n")
                j = old.index(m["end"] + "\n") if m["end"] is not None else len(old)
                moved = "".join(old[i:j]).rstrip("\n")
                self.assertTrue(moved)
                ref = (REPO / m["to"]).read_text(encoding="utf-8")
                self.assertIn(moved, ref, f"{m['to']} does not hold the block verbatim")
                now = (REPO / m["from"]).read_text(encoding="utf-8")
                self.assertNotIn(m["start"], now.splitlines(), f"{m['from']} still has {m['start']}")
                names = [f"<pack>/{m['to']}"]
                sm = re.fullmatch(r"(skills/[^/]+/)SKILL\.md", m["from"])
                if sm and m["to"].startswith(sm.group(1)):
                    # S2: a skill may point at its reference relative to the skill.
                    names.append(m["to"][len(sm.group(1)):])
                pointer = [l for l in now.splitlines() if any(n in l for n in names) and "stop" in l.lower()]
                self.assertTrue(pointer, f"{m['from']} has no pointer line to {' or '.join(names)} that says stop")

    def test_cap_line_stays_in_feature_builder(self):
        text = (REPO / "agents/craft-feature-builder.md").read_text(encoding="utf-8")
        self.assertRegex(text, r"At most \d+ agents per run\b")


# =========================================================================
# Item 3: the pack root in agents
# =========================================================================

PACK_DEF = re.compile(r"\$\{CLAUDE_CONFIG_DIR:-(~|\$HOME)/\.claude\}/agents/")


class PackRoot(unittest.TestCase):
    def agents(self):
        files = sorted(AGENTS.glob("*.md"))
        self.assertTrue(files)
        return files

    def test_agents_with_moves_define_pack(self):
        for name in ("craft-feature-builder", "craft-debugger"):
            with self.subTest(agent=name):
                self.assertIn("<pack>/", (AGENTS / f"{name}.md").read_text(encoding="utf-8"))

    def test_every_agent_using_pack_defines_it_on_one_line(self):
        for p in self.agents():
            text = p.read_text(encoding="utf-8")
            if "<pack>/" not in text:
                continue
            with self.subTest(agent=p.stem):
                defs = [l for l in text.splitlines()
                        if "<pack>" in l and "${CLAUDE_PLUGIN_ROOT}" in l and "readlink" in l]
                self.assertTrue(defs, f"{p.name}: no line defines <pack> with ${{CLAUDE_PLUGIN_ROOT}} and readlink")
                self.assertTrue(any(PACK_DEF.search(l) for l in defs),
                                f"{p.name}: the readlink fallback does not start from ${{CLAUDE_CONFIG_DIR:-~/.claude}}/agents/")

    def test_no_bare_brief_format_or_references_path(self):
        bare = re.compile(r"(?<!<pack>/)(?<![\w.-])(docs/brief-format\.md|agents/references/)")
        for p in self.agents():
            with self.subTest(agent=p.stem):
                hits = [l.strip()[:120] for l in p.read_text(encoding="utf-8").splitlines() if bare.search(l)]
                self.assertEqual(hits, [], f"{p.name} names a pack file without <pack>/")

    def test_no_brief_format_path_outside_docs(self):
        # `<pack>/brief-format.md` or `references/brief-format.md` would dodge the bare check above.
        for p in self.agents():
            with self.subTest(agent=p.stem):
                for m in re.finditer(r"([\w<>./-]*)brief-format\.md", p.read_text(encoding="utf-8")):
                    self.assertEqual(m.group(0), "<pack>/docs/brief-format.md")

    def test_every_pack_path_exists(self):
        for p in self.agents():
            for path in re.findall(r"<pack>/([\w./-]+)", p.read_text(encoding="utf-8")):
                path = path.rstrip(".,:;")
                with self.subTest(agent=p.stem, path=path):
                    self.assertTrue((REPO / path).exists(), f"{p.name}: <pack>/{path} does not exist")


# =========================================================================
# Item 5: the site builder loads craft-content-modeling on demand
# =========================================================================

class SiteBuilderPreload(unittest.TestCase):
    path = AGENTS / "craft-site-builder.md"

    def test_preloads_site_and_twig_only(self):
        self.assertEqual(preloads(self.path), ["craft-site", "craft-twig-guidelines"])

    def test_loads_content_modeling_with_skill_tool_before_content_model_work(self):
        body = self.path.read_text(encoding="utf-8").split("\n---", 1)[1]
        lines = [l for l in body.splitlines()
                 if "craft-content-modeling" in l and "Skill tool" in l and "before" in l
                 and "content model" in l.lower()]
        self.assertTrue(lines, "no line tells the agent to load craft-content-modeling with the Skill tool "
                               "before planning or changing a content model")

    def test_body_no_longer_says_content_modeling_is_preloaded(self):
        body = self.path.read_text(encoding="utf-8").split("\n---", 1)[1]
        self.assertNotRegex(body, r"craft-content-modeling`?[^.\n]*\bare preloaded")


# =========================================================================
# check.sh runs the move check
# =========================================================================

class CheckSh(unittest.TestCase):
    def test_check_sh_runs_move_check(self):
        lines = (REPO / "scripts" / "check.sh").read_text(encoding="utf-8").splitlines()
        runs = [l for l in lines if "scripts/move_check.py" in l and not l.lstrip().startswith("#")]
        self.assertTrue(runs, "scripts/check.sh has no gate running scripts/move_check.py")


if __name__ == "__main__":
    unittest.main()

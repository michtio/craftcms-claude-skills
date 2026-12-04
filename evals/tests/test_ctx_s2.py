"""Gate tests: context optimisation S2, run rules and house rules.

Spec: internal-docs/specs/2026-11-30-context-optimisation (R3, R4, R9; AC4, AC8).

  R3/R4/AC4  docs/agents.md has one `## Run rules` section: the seven run rules as a
             numbered list in PRD order, plus the playground rule (probes and vendor
             claims in a Craft project, probes only on a pinned test database; scratch
             worktrees in a plugin repo only for revert-to-prove and throwaway
             implementations). Each rule is pinned by a phrase that appears in
             docs/agents.md exactly once and never in docs/brief-format.md, which links
             to agents.md#run-rules once and keeps Working rules item 6.
  R9/AC8     every skills/*/SKILL.md and agents/*.md has exactly one line starting
             `House rules:` naming attribution, co-author, em dash, US spelling and
             model or vendor names. scripts/house_rules_check.py [--root DIR] fails
             naming each file without one (or with two), ignores agents/references/,
             and is wired into scripts/check.sh.
  Item 5     scripts/move_check.py honours a per-move `base`, and a move out of a
             skills/<name>/SKILL.md may point at `references/<file>`.
  Item 4     the startup budget and SKILL.md size checks stay green.

Run: python3 -m unittest evals.tests.test_ctx_s2
"""

import json
import re
import subprocess
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
HOUSE = REPO / "scripts" / "house_rules_check.py"
MOVE = REPO / "scripts" / "move_check.py"
BUDGET = REPO / "scripts" / "agent_budget.py"
VALIDATE = REPO / "scripts" / "validate-skills.sh"
AGENTS_DOC = REPO / "docs" / "agents.md"
BRIEF_DOC = REPO / "docs" / "brief-format.md"

HOUSE_LINE = ("House rules: no AI or tool attribution and no co-author trailers in commits, PRs, "
              "comments, code or docs; no em dashes in prose; US spelling; no model or vendor "
              "names in pack files.")
KEYWORDS = ["attribution", "co-author", "em dash", "US spelling", "model or vendor names"]

# One list per PRD R4 rule (1 to 7), then the R3 playground rule. Each phrase must
# appear in docs/agents.md exactly once (case-insensitive) and never in brief-format.md.
RUN_RULE_PINS = [
    ["fresh agent"],                         # 1 review-fix round to a fresh agent
    ["last 30 lines", "--stat"],             # 2 logs, summary, last 30 lines, --stat
    ["default engine", "merge evidence"],    # 3 gate groups on the default engine
    ["model by risk"],                       # 4 model by risk
    ["plan block"],                          # 5 pack-agent briefs point at the plan block
    ["about 40 gate tests"],                 # 6 split above about 40 gate tests
    ["one agent at a time"],                 # 7 one agent at a time
]
PLAYGROUND_PINS = ["vendor claims", "pinned test database", "revert-to-prove"]  # R3


def py(*args, cwd=REPO):
    return subprocess.run(["python3", *map(str, args)], cwd=cwd, capture_output=True, text=True, timeout=300)


def git(cwd, *args):
    return subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True).stdout


def house_lines(text):
    return [l for l in text.splitlines() if l.startswith("House rules:")]


def qualifies(line):
    return all(k in line for k in KEYWORDS)


# =========================================================================
# R9 / AC8: scripts/house_rules_check.py on fixtures
# =========================================================================

SKILL_TMPL = "---\nname: {name}\ndescription: Fixture skill.\n---\n\n# {name}\n\nIntro.\n\n{rules}\nBody.\n"
AGENT_TMPL = "---\nname: {name}\ndescription: Fixture agent.\ntools: Read\nmodel: sonnet\n---\n\nYou are a fixture.\n\n{rules}\nWork.\n"


class HouseRulesCheck(unittest.TestCase):
    def setUp(self):
        # Without the script every failure case would pass for the wrong reason.
        self.assertTrue(HOUSE.is_file(), "scripts/house_rules_check.py missing")
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.skill("good-skill", HOUSE_LINE + "\n")
        self.agent("good-agent", HOUSE_LINE + "\n")

    def tearDown(self):
        self.tmp.cleanup()

    def write(self, rel, text):
        p = self.root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")

    def skill(self, name, rules):
        self.write(f"skills/{name}/SKILL.md", SKILL_TMPL.format(name=name, rules=rules))

    def agent(self, name, rules):
        self.write(f"agents/{name}.md", AGENT_TMPL.format(name=name, rules=rules))

    def run_check(self):
        return py(HOUSE, "--root", self.root)

    def assert_fails_naming(self, r, rel):
        out = r.stdout + r.stderr
        self.assertEqual(r.returncode, 1, out)
        naming = [l for l in out.splitlines() if rel in l]
        self.assertEqual(len(naming), 1, f"want one line naming {rel}:\n{out}")
        self.assertNotIn("good-skill", out)
        self.assertNotIn("good-agent", out)

    def test_passing_skill_and_agent_exit_0_with_one_summary_line(self):
        r = self.run_check()
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(len([l for l in r.stdout.splitlines() if l.strip()]), 1, r.stdout)

    def test_skill_without_the_line_fails_naming_it(self):
        self.skill("bare-skill", "")
        self.assert_fails_naming(self.run_check(), "skills/bare-skill/SKILL.md")

    def test_agent_missing_one_keyword_fails_naming_it(self):
        self.agent("short-agent", HOUSE_LINE.replace("US spelling; ", "") + "\n")
        self.assert_fails_naming(self.run_check(), "agents/short-agent.md")

    def test_each_missing_keyword_fails(self):
        for kw in KEYWORDS:
            with self.subTest(keyword=kw):
                self.agent("short-agent", HOUSE_LINE.replace(kw, "x") + "\n")
                self.assert_fails_naming(self.run_check(), "agents/short-agent.md")

    def test_two_house_rules_lines_fail(self):
        self.skill("twice-skill", HOUSE_LINE + "\n\n" + HOUSE_LINE + "\n")
        self.assert_fails_naming(self.run_check(), "skills/twice-skill/SKILL.md")

    def test_line_not_at_line_start_does_not_count(self):
        self.agent("quoted-agent", "Read this. " + HOUSE_LINE + "\n")
        self.assert_fails_naming(self.run_check(), "agents/quoted-agent.md")

    def test_agent_references_are_ignored(self):
        self.write("agents/references/good-agent/rare.md", "# Rare\n\nNo house rules here.\n")
        r = self.run_check()
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertNotIn("rare.md", r.stdout + r.stderr)

    def test_default_root_is_the_pack(self):
        r = py(HOUSE, cwd=self.root)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)


class HouseRulesRepo(unittest.TestCase):
    def files(self):
        files = sorted((REPO / "skills").glob("*/SKILL.md")) + sorted((REPO / "agents").glob("*.md"))
        self.assertGreater(len(files), 10)
        return files

    def test_real_repo_passes_the_script(self):
        self.assertTrue(HOUSE.is_file(), "scripts/house_rules_check.py missing")
        r = py(HOUSE)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def test_every_skill_and_agent_has_one_qualifying_line_counted_independently(self):
        for f in self.files():
            with self.subTest(file=str(f.relative_to(REPO))):
                lines = house_lines(f.read_text(encoding="utf-8"))
                self.assertEqual(len(lines), 1, "want exactly one line starting `House rules:`")
                self.assertTrue(qualifies(lines[0]), f"missing a keyword: {lines[0]}")

    def test_check_sh_runs_house_rules_check(self):
        lines = (REPO / "scripts" / "check.sh").read_text(encoding="utf-8").splitlines()
        runs = [l for l in lines if "scripts/house_rules_check.py" in l and not l.lstrip().startswith("#")]
        self.assertTrue(runs, "scripts/check.sh has no gate running scripts/house_rules_check.py")


# =========================================================================
# R3, R4 / AC4: run rules in docs/agents.md, pointer in docs/brief-format.md
# =========================================================================

def run_rules_section(text):
    m = re.search(r"^## Run rules[ \t]*\n(.*?)(?=^## |\Z)", text, re.M | re.S)
    return m.group(1) if m else None


def numbered_items(section):
    """Top-level numbered list items, each with its continuation lines."""
    items, cur = [], None
    for line in section.splitlines():
        m = re.match(r"^(\d+)\.\s+(.*)$", line)
        if m:
            cur = [m.group(2)]
            items.append(cur)
        elif cur is not None and line.startswith((" ", "\t")):
            cur.append(line.strip())
        elif cur is not None and not line.strip():
            cur = None
    return [" ".join(i) for i in items]


class RunRules(unittest.TestCase):
    def agents_text(self):
        return AGENTS_DOC.read_text(encoding="utf-8")

    def brief_text(self):
        return BRIEF_DOC.read_text(encoding="utf-8")

    def test_agents_md_has_one_run_rules_section(self):
        heads = [l for l in self.agents_text().splitlines() if l.strip() == "## Run rules"]
        self.assertEqual(len(heads), 1, "docs/agents.md needs exactly one `## Run rules` heading")

    def test_each_pin_appears_once_in_agents_md(self):
        text = self.agents_text().lower()
        for pin in [p for pins in RUN_RULE_PINS for p in pins] + PLAYGROUND_PINS:
            with self.subTest(pin=pin):
                self.assertEqual(text.count(pin.lower()), 1, f"{pin!r} must appear exactly once in docs/agents.md")

    def test_each_pin_sits_in_the_run_rules_section(self):
        section = run_rules_section(self.agents_text())
        self.assertIsNotNone(section, "no `## Run rules` section")
        for pin in [p for pins in RUN_RULE_PINS for p in pins] + PLAYGROUND_PINS:
            with self.subTest(pin=pin):
                self.assertIn(pin.lower(), section.lower())

    def test_seven_rules_are_numbered_in_prd_order(self):
        section = run_rules_section(self.agents_text())
        self.assertIsNotNone(section, "no `## Run rules` section")
        items = numbered_items(section)
        self.assertGreaterEqual(len(items), 7, f"want at least 7 numbered rules, got {len(items)}")
        for k, pins in enumerate(RUN_RULE_PINS):
            for pin in pins:
                with self.subTest(rule=k + 1, pin=pin):
                    self.assertIn(pin.lower(), items[k].lower(), f"rule {k + 1} should carry {pin!r}")

    def test_playground_rule_names_a_craft_project_and_throwaway_worktrees(self):
        section = run_rules_section(self.agents_text()) or ""
        flat = " ".join(section.split()).lower()
        for phrase in ["craft project", "scratch worktree", "throwaway"]:
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, flat)

    def test_brief_format_does_not_restate_the_rules(self):
        text = self.brief_text().lower()
        for pin in [p for pins in RUN_RULE_PINS for p in pins] + PLAYGROUND_PINS:
            with self.subTest(pin=pin):
                self.assertNotIn(pin.lower(), text)
        self.assertNotIn("## run rules", text)

    def test_brief_format_links_run_rules_once(self):
        n = len(re.findall(r"agents\.md#run-rules", self.brief_text()))
        self.assertEqual(n, 1, "docs/brief-format.md must link (docs/)agents.md#run-rules exactly once")

    def test_brief_format_keeps_working_rules_item_6(self):
        lines = self.brief_text().splitlines()
        self.assertIn("6. Work in a Craft repo uses the pack's agents, or a general-purpose agent only "
                      "with an explicit tool list, never an unscoped one.", lines)


# =========================================================================
# Item 5: per-move base and skill-relative pointer in scripts/move_check.py
# =========================================================================

AGENT_V1 = "# Fixture agent\n\nIntro.\n\n## Rules\n\n- Keep it short.\n"
BLOCK = "## Rare procedure\n\nStep one.\nStep two.\n\n"
AGENT_V2 = "# Fixture agent\n\nIntro.\n\n" + BLOCK + "## Rules\n\n- Keep it short.\n"
AGENT_TO = "agents/references/fixture-agent/rare.md"
AGENT_POINTER = f"Rare procedure: read `<pack>/{AGENT_TO}` before running it; stop if it is missing.\n\n"

SKILL_BASE = "---\nname: demo\ndescription: Demo.\n---\n\n# Demo\n\nIntro.\n\n" + BLOCK + "## Rules\n\n- Keep it short.\n"
SKILL_TO = "skills/demo/references/rare.md"


class MoveCheckS2(unittest.TestCase):
    def setUp(self):
        self.assertTrue(MOVE.is_file(), "scripts/move_check.py missing")
        self.tmp = tempfile.TemporaryDirectory()
        self.repo = Path(self.tmp.name) / "pack"
        self.repo.mkdir()
        git(self.repo, "init", "-q")
        git(self.repo, "config", "user.name", "gate")
        git(self.repo, "config", "user.email", "gate@example.com")
        git(self.repo, "config", "commit.gpgsign", "false")
        # Commit 1: the agent without the block; the skill with its block.
        self.write("agents/fixture-agent.md", AGENT_V1)
        self.write("skills/demo/SKILL.md", SKILL_BASE)
        git(self.repo, "add", "-A")
        git(self.repo, "commit", "-qm", "one")
        self.c1 = git(self.repo, "rev-parse", "HEAD").strip()
        # Commit 2: the agent gains the block.
        self.write("agents/fixture-agent.md", AGENT_V2)
        git(self.repo, "add", "-A")
        git(self.repo, "commit", "-qm", "two")
        self.c2 = git(self.repo, "rev-parse", "HEAD").strip()
        # Working tree: the agent block moved out with a pointer.
        self.write("agents/fixture-agent.md", AGENT_V2.replace(BLOCK, AGENT_POINTER))
        self.write(AGENT_TO, "# Rare\n\n" + BLOCK)

    def tearDown(self):
        self.tmp.cleanup()

    def write(self, rel, text):
        p = self.repo / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")

    def agent_move(self, base=None):
        m = {"from": "agents/fixture-agent.md", "start": "## Rare procedure", "end": "## Rules", "to": AGENT_TO}
        if base is not None:
            m["base"] = base
        return m

    def skill_move(self):
        return {"from": "skills/demo/SKILL.md", "start": "## Rare procedure", "end": "## Rules", "to": SKILL_TO}

    def run_check(self, manifest):
        path = Path(self.tmp.name) / "moves.json"
        path.write_text(json.dumps(manifest), encoding="utf-8")
        return py(MOVE, "--repo", self.repo, "--manifest", path)

    def assert_fails_naming(self, r, rel):
        out = r.stdout + r.stderr
        self.assertEqual(r.returncode, 1, out)
        self.assertIn(rel, out)

    # Per-move base

    def test_per_move_base_overrides_the_top_level_base(self):
        # The block only exists at c2; the top-level base c1 would fail without the override.
        r = self.run_check({"base": self.c1, "moves": [self.agent_move(base=self.c2)]})
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def test_per_move_base_without_the_text_fails_naming_from(self):
        # The top-level base holds the block, the move's own base does not: the override must win.
        r = self.run_check({"base": self.c2, "moves": [self.agent_move(base=self.c1)]})
        self.assert_fails_naming(r, "agents/fixture-agent.md")

    def test_moves_without_their_own_base_still_use_the_top_level_base(self):
        self.write("skills/demo/SKILL.md", SKILL_BASE.replace(
            BLOCK, f"Rare procedure: read `<pack>/{SKILL_TO}` first; stop if it is missing.\n\n"))
        self.write(SKILL_TO, "# Rare\n\n" + BLOCK)
        r = self.run_check({"base": self.c2, "moves": [self.agent_move(), self.skill_move()]})
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        r = self.run_check({"base": self.c1, "moves": [self.agent_move()]})
        self.assert_fails_naming(r, "agents/fixture-agent.md")

    # Skill-relative pointer

    def move_skill(self, pointer):
        self.write("skills/demo/SKILL.md", SKILL_BASE.replace(BLOCK, pointer))
        self.write(SKILL_TO, "# Rare\n\nLoaded on demand.\n\n" + BLOCK)
        return self.run_check({"base": self.c1, "moves": [self.skill_move()]})

    def test_skill_move_with_references_pointer_and_stop_passes(self):
        r = self.move_skill("Rare procedure: read `references/rare.md` before running it; stop if it is missing.\n\n")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def test_skill_move_with_references_pointer_without_stop_fails(self):
        r = self.move_skill("Rare procedure: read `references/rare.md` before running it.\n\n")
        self.assert_fails_naming(r, "skills/demo/SKILL.md")

    def test_skill_move_with_pack_pointer_still_passes(self):
        r = self.move_skill(f"Rare procedure: read `<pack>/{SKILL_TO}` first; stop if it is missing.\n\n")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def test_skill_move_pointer_to_another_reference_fails(self):
        r = self.move_skill("Rare procedure: read `references/other.md` first; stop if it is missing.\n\n")
        self.assert_fails_naming(r, "skills/demo/SKILL.md")


# =========================================================================
# Item 4: budgets stay green
# =========================================================================

class Budgets(unittest.TestCase):
    def test_agent_budget_passes(self):
        r = py(BUDGET)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def test_validate_skills_passes(self):
        r = subprocess.run(["bash", str(VALIDATE)], cwd=REPO, capture_output=True, text=True, timeout=300)
        self.assertEqual(r.returncode, 0, (r.stdout + r.stderr)[-3000:])


if __name__ == "__main__":
    unittest.main()

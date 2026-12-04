"""Gate tests: context optimisation S4, the installed pack is current.

Spec: internal-docs/specs/2026-11-30-context-optimisation (R8; AC7).

  R8/AC7  scripts/pack_status.py [--pack DIR] prints exactly one line and never writes files.
          Release install (DIR has no .git): installed is `version` in .claude-plugin/plugin.json,
          latest comes from skills_inventory.latest_version (CRAFTCMS_SKILLS_LATEST_VERSION honoured).
          Below latest: `stale`, both versions and
          `claude plugin update craftcms-claude-skills@craftcms-claude-skills`, exit 3.
          Equal or above: `current` and the version, exit 0.
          Clone install (DIR has .git): fetches origin main, compares HEAD with origin/main.
          origin/main not an ancestor of HEAD: `stale`, both short shas and
          `git -C <DIR> pull --ff-only`, exit 3. Otherwise `current`, exit 0.
          Unknown (lookup failed, no origin): `unknown` and the reason, exit 0. Never a traceback.
  R8      skills/craftcms/SKILL.md tells the main session to run pack_status.py before
          craft-feature-builder, craft-site-builder or a craft-gated-build build and to refresh on
          `stale`; skills/craft-project-setup/SKILL.md runs it and reports a stale line.
  Guards  agent_budget.py, validate-skills.sh, house_rules_check.py and move_check.py stay green.

Run: python3 -m unittest evals.tests.test_ctx_s4
"""

import json
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
SCRIPT = REPO / "scripts" / "pack_status.py"
BUDGET = REPO / "scripts" / "agent_budget.py"
VALIDATE = REPO / "scripts" / "validate-skills.sh"
HOUSE = REPO / "scripts" / "house_rules_check.py"
MOVE = REPO / "scripts" / "move_check.py"
CRAFTCMS_SKILL = REPO / "skills" / "craftcms" / "SKILL.md"
SETUP_SKILL = REPO / "skills" / "craft-project-setup" / "SKILL.md"

UPDATE_CMD = "claude plugin update craftcms-claude-skills@craftcms-claude-skills"
NO_TRAFFIC = ("CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC", "DISABLE_UPDATES", "DISABLE_AUTOUPDATER")


# =========================================================================
# Helpers
# =========================================================================

def base_env(**extra):
    env = dict(os.environ)
    env.pop("CRAFTCMS_SKILLS_LATEST_VERSION", None)
    env.update({
        "GIT_TERMINAL_PROMPT": "0",
        "GIT_AUTHOR_NAME": "Gate", "GIT_AUTHOR_EMAIL": "gate@example.invalid",
        "GIT_COMMITTER_NAME": "Gate", "GIT_COMMITTER_EMAIL": "gate@example.invalid",
        "GIT_CONFIG_NOSYSTEM": "1",
    })
    env.update(extra)
    return env


def run_status(pack, env):
    return subprocess.run(["python3", str(SCRIPT), "--pack", str(pack)], cwd=REPO, env=env,
                          capture_output=True, text=True, timeout=60)


def git(cwd, *args, env=None):
    return subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True,
                          env=env or base_env()).stdout.strip()


def snapshot(root):
    """Every file under root with its size and mtime, .git excluded."""
    out = {}
    for p in Path(root).rglob("*"):
        if ".git" in p.relative_to(root).parts:
            continue
        st = p.stat()
        out[str(p.relative_to(root))] = (p.is_dir(), st.st_size, st.st_mtime_ns)
    return out


class Shape:
    """Assertions every run shares: one stdout line, no traceback."""

    def assert_one_line(self, r):
        self.assertNotIn("Traceback", r.stderr, r.stderr)
        self.assertNotIn("Traceback", r.stdout, r.stdout)
        lines = [ln for ln in r.stdout.splitlines() if ln.strip()]
        self.assertEqual(len(lines), 1, f"expected exactly one stdout line, got {r.stdout!r} (stderr {r.stderr!r})")
        self.assertTrue(r.stdout.strip() == lines[0].strip())
        return lines[0]


# =========================================================================
# R8/AC7: release install
# =========================================================================

class ReleaseInstall(Shape, unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="ctx-s4-release-"))
        self.pack = self.tmp / "craftcms-claude-skills"
        (self.pack / ".claude-plugin").mkdir(parents=True)
        (self.pack / "skills").mkdir()

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def write_version(self, version):
        (self.pack / ".claude-plugin" / "plugin.json").write_text(
            json.dumps({"name": "craftcms-claude-skills", "version": version}), encoding="utf-8")

    def test_older_install_is_stale(self):
        self.write_version("1.30.0")
        before = snapshot(self.pack)
        r = run_status(self.pack, base_env(CRAFTCMS_SKILLS_LATEST_VERSION="1.37.0"))
        line = self.assert_one_line(r)
        self.assertEqual(r.returncode, 3, line)
        self.assertIn("stale", line)
        self.assertIn("1.30.0", line)
        self.assertIn("1.37.0", line)
        self.assertIn(UPDATE_CMD, line)
        self.assertEqual(snapshot(self.pack), before, "pack_status.py must not write files")

    def test_latest_install_is_current(self):
        self.write_version("1.37.0")
        r = run_status(self.pack, base_env(CRAFTCMS_SKILLS_LATEST_VERSION="1.37.0"))
        line = self.assert_one_line(r)
        self.assertEqual(r.returncode, 0, line)
        self.assertIn("current", line)
        self.assertNotIn("stale", line)
        self.assertIn("1.37.0", line)

    def test_newer_than_latest_is_current(self):
        self.write_version("1.38.0")
        r = run_status(self.pack, base_env(CRAFTCMS_SKILLS_LATEST_VERSION="1.37.0"))
        line = self.assert_one_line(r)
        self.assertEqual(r.returncode, 0, line)
        self.assertIn("current", line)
        self.assertIn("1.38.0", line)

    def test_unparsable_latest_is_unknown(self):
        # skills_inventory.latest_version returns None for an override that is not dotted digits.
        self.write_version("1.30.0")
        r = run_status(self.pack, base_env(CRAFTCMS_SKILLS_LATEST_VERSION="not-a-version"))
        line = self.assert_one_line(r)
        self.assertEqual(r.returncode, 0, line)
        self.assertIn("unknown", line)
        self.assertNotIn("stale", line)

    def test_no_network_is_unknown(self):
        # No override and nonessential traffic disabled: latest_version returns None without a request.
        self.write_version("1.30.0")
        r = run_status(self.pack, base_env(**{v: "1" for v in NO_TRAFFIC}))
        line = self.assert_one_line(r)
        self.assertEqual(r.returncode, 0, line)
        self.assertIn("unknown", line)
        self.assertNotIn("stale", line)


# =========================================================================
# R8/AC7: clone install
# =========================================================================

class CloneInstall(Shape, unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="ctx-s4-clone-"))
        self.env = base_env(CRAFTCMS_SKILLS_LATEST_VERSION="1.37.0")
        seed = self.tmp / "seed"
        seed.mkdir()
        git(seed, "init", "-q", "-b", "main")
        self.write_plugin(seed, "1.37.0")
        git(seed, "add", "-A")
        git(seed, "commit", "-q", "-m", "initial")
        self.origin = self.tmp / "origin.git"
        git(self.tmp, "clone", "-q", "--bare", str(seed), str(self.origin))
        self.seed = seed
        git(seed, "remote", "add", "origin", str(self.origin))
        self.pack = self.tmp / "pack"
        git(self.tmp, "clone", "-q", "-b", "main", str(self.origin), str(self.pack))

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    @staticmethod
    def write_plugin(root, version):
        (root / ".claude-plugin").mkdir(exist_ok=True)
        (root / ".claude-plugin" / "plugin.json").write_text(
            json.dumps({"name": "craftcms-claude-skills", "version": version}), encoding="utf-8")

    def advance(self, repo, name):
        (repo / name).write_text(name + "\n", encoding="utf-8")
        git(repo, "add", "-A")
        git(repo, "commit", "-q", "-m", name)

    def test_origin_ahead_is_stale(self):
        self.advance(self.seed, "upstream.txt")
        git(self.seed, "push", "-q", "origin", "main")
        head = git(self.pack, "rev-parse", "HEAD")
        remote = git(self.seed, "rev-parse", "HEAD")
        before = snapshot(self.pack)
        r = run_status(self.pack, self.env)
        line = self.assert_one_line(r)
        self.assertEqual(r.returncode, 3, line)
        self.assertIn("stale", line)
        self.assertIn(head[:7], line, "installed short sha missing")
        self.assertIn(remote[:7], line, "origin/main short sha missing")
        self.assertIn("pull --ff-only", line)
        self.assertIn(f"git -C {self.pack}", line)
        self.assertEqual(snapshot(self.pack), before, "pack_status.py must not change the working tree")
        self.assertEqual(git(self.pack, "rev-parse", "HEAD"), head, "pack_status.py must not move HEAD")

    def test_clone_at_origin_main_is_current(self):
        r = run_status(self.pack, self.env)
        line = self.assert_one_line(r)
        self.assertEqual(r.returncode, 0, line)
        self.assertIn("current", line)
        self.assertNotIn("stale", line)

    def test_clone_ahead_of_origin_is_current(self):
        self.advance(self.pack, "local.txt")
        r = run_status(self.pack, self.env)
        line = self.assert_one_line(r)
        self.assertEqual(r.returncode, 0, line)
        self.assertIn("current", line)
        self.assertNotIn("stale", line)

    def test_clone_without_origin_is_unknown(self):
        git(self.pack, "remote", "remove", "origin")
        r = run_status(self.pack, self.env)
        line = self.assert_one_line(r)
        self.assertEqual(r.returncode, 0, line)
        self.assertIn("unknown", line)
        self.assertNotIn("stale", line)

    def test_unreachable_origin_is_unknown(self):
        git(self.pack, "remote", "set-url", "origin", str(self.tmp / "gone.git"))
        r = run_status(self.pack, self.env)
        line = self.assert_one_line(r)
        self.assertEqual(r.returncode, 0, line)
        self.assertIn("unknown", line)
        self.assertNotIn("stale", line)


# =========================================================================
# R8: orchestrator and setup instructions
# =========================================================================

class SkillInstructions(unittest.TestCase):
    def test_craftcms_line_names_script_entry_points_and_stale(self):
        text = CRAFTCMS_SKILL.read_text(encoding="utf-8")
        lines = [ln for ln in text.splitlines() if "pack_status.py" in ln]
        self.assertEqual(len(lines), 1, "skills/craftcms/SKILL.md needs exactly one pack_status.py line")
        line = lines[0]
        self.assertIn('python3 "${CLAUDE_SKILL_DIR}/../../scripts/pack_status.py"', line)
        for name in ("craft-feature-builder", "craft-site-builder", "craft-gated-build", "stale"):
            self.assertIn(name, line, f"the pack_status.py line must name {name}")
        self.assertIn("restart", line, "the line must tell the user a restart may be needed")

    def test_setup_runs_script_and_reports_stale(self):
        text = SETUP_SKILL.read_text(encoding="utf-8")
        self.assertTrue("pack_status.py" in text, "skills/craft-project-setup/SKILL.md must run pack_status.py")
        idx = text.index("pack_status.py")
        window = text[max(0, idx - 600): idx + 600]
        self.assertIn("stale", window, "setup must report a stale line near the pack_status.py step")


# =========================================================================
# Guards: budgets stay green
# =========================================================================

class Budgets(unittest.TestCase):
    def run_py(self, *args):
        return subprocess.run(["python3", *map(str, args)], cwd=REPO, capture_output=True, text=True, timeout=300)

    def test_agent_budget_passes(self):
        r = self.run_py(BUDGET)
        self.assertEqual(r.returncode, 0, (r.stdout + r.stderr)[-3000:])

    def test_validate_skills_passes(self):
        r = subprocess.run(["bash", str(VALIDATE)], cwd=REPO, capture_output=True, text=True, timeout=300)
        self.assertEqual(r.returncode, 0, (r.stdout + r.stderr)[-3000:])

    def test_house_rules_passes(self):
        r = self.run_py(HOUSE)
        self.assertEqual(r.returncode, 0, (r.stdout + r.stderr)[-3000:])

    def test_move_check_passes(self):
        r = self.run_py(MOVE)
        self.assertEqual(r.returncode, 0, (r.stdout + r.stderr)[-3000:])


if __name__ == "__main__":
    unittest.main()

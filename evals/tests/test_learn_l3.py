"""Gate tests for learning-loop slice L3 (R5, R6, AC5, AC6): issue forms, PR template and their check.

R5: A report MUST use one fixed shape with these headings: pack version, Craft version, skill or agent,
what happened, what was expected, evidence, scrub note. The shape MUST match a GitHub issue form
(`.github/ISSUE_TEMPLATE/learning.yml`) so reports filed by hand and by Claude parse the same way. (MUST)

R6: Every issue form's skill and agent dropdown MUST list exactly the pack's skills (`skills/*/`) and agents
(`agents/*.md`) plus `other`, and `scripts/check.sh` MUST fail when they differ. The PR template MUST match
how the pack is built: change types including scripts, checks and evals and hosting; the spec, slice and R
ids; gate tests; `sh scripts/check.sh` green; and only claims that are verified for the current Craft
release. The `.github` templates MUST follow the house rules (no em dashes). (MUST)

AC5 (R5): Given a posted report, when the loop parses it, then every heading is found; given the issue form,
then it has the same fields.

AC6 (R6): Given a skill added without updating the forms, when `check.sh` runs, then it fails naming the skill.

Contract fixed by these tests:
    scripts/forms_check.py [REPO_ROOT]   standard library; exit 0 when every form's skill and agent dropdown
                                         lists exactly skills/*/ + agents/*.md stems + `other`; exit 1 naming
                                         each missing or unknown entry. Default root: the repository.
    Dropdown options are exact names (one per `- ` line), no descriptions.
"""

import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
FORMS = os.path.join(REPO, ".github", "ISSUE_TEMPLATE")
HEADINGS = ["Pack version", "Craft version", "Skill or agent", "What happened", "What was expected", "Evidence", "Scrub note"]


def pack_names():
    skills = sorted(d for d in os.listdir(os.path.join(REPO, "skills")) if os.path.isdir(os.path.join(REPO, "skills", d)))
    agents = sorted(f[:-3] for f in os.listdir(os.path.join(REPO, "agents")) if f.endswith(".md"))
    return skills + agents + ["other"]


def read(path):
    with open(path, encoding="utf-8") as fh:
        return fh.read()


def labels(text):
    return [m.group(1).strip().strip("\"'") for m in re.finditer(r"^\s*label:\s*(.+)$", text, re.M)]


def skill_dropdowns(text):
    """Return the option lists of every dropdown that is a skill (or skill and agent) picker."""
    found = []
    blocks = re.split(r"^\s*-\s+type:\s*", text, flags=re.M)
    for block in blocks:
        if not block.startswith("dropdown"):
            continue
        opts = []
        in_opts = False
        for line in block.splitlines():
            if re.match(r"^\s*options:\s*$", line):
                in_opts = True
                continue
            if in_opts:
                m = re.match(r"^\s*-\s+(.+?)\s*$", line)
                if m:
                    opts.append(m.group(1).strip("\"'"))
                else:
                    break
        label = (re.search(r"label:\s*(.+)", block) or [None, ""])[1].lower()
        if "skill" in label or any(o.startswith("craftcms") for o in opts):
            found.append(opts)
    return found


def run_check(root=None):
    cmd = [sys.executable, os.path.join(REPO, "scripts", "forms_check.py")]
    if root:
        cmd.append(root)
    return subprocess.run(cmd, capture_output=True, text=True, cwd=REPO)


class FormsListThePack(unittest.TestCase):
    def test_learning_form_exists_and_lists_exactly_the_pack(self):
        path = os.path.join(FORMS, "learning.yml")
        self.assertTrue(os.path.isfile(path), "learning.yml is missing")
        drops = skill_dropdowns(read(path))
        self.assertEqual(len(drops), 1, "learning.yml needs one skill and agent dropdown")
        self.assertEqual(sorted(drops[0]), sorted(pack_names()))

    def test_every_form_with_a_skill_dropdown_lists_exactly_the_pack(self):
        forms = sorted(f for f in os.listdir(FORMS) if f.endswith(".yml") and f != "config.yml")
        self.assertIn("learning.yml", forms)
        for name in forms:
            for opts in skill_dropdowns(read(os.path.join(FORMS, name))):
                self.assertEqual(sorted(opts), sorted(pack_names()), name)

    def test_forms_check_passes_on_the_repo(self):
        result = run_check()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)


class FormsCheckFixture(unittest.TestCase):
    def make_root(self):
        root = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, root, True)
        os.makedirs(os.path.join(root, "skills"))
        os.makedirs(os.path.join(root, "agents"))
        for d in os.listdir(os.path.join(REPO, "skills")):
            if os.path.isdir(os.path.join(REPO, "skills", d)):
                os.makedirs(os.path.join(root, "skills", d))
        for f in os.listdir(os.path.join(REPO, "agents")):
            if f.endswith(".md"):
                open(os.path.join(root, "agents", f), "w").close()
        shutil.copytree(os.path.join(REPO, ".github"), os.path.join(root, ".github"))
        return root

    def test_temp_copy_of_the_repo_passes(self):
        result = run_check(self.make_root())
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_added_skill_fails_naming_the_skill(self):
        root = self.make_root()
        os.makedirs(os.path.join(root, "skills", "zz-new-skill"))
        result = run_check(root)
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn("zz-new-skill", result.stdout + result.stderr)

    def test_added_agent_fails_naming_the_agent(self):
        root = self.make_root()
        open(os.path.join(root, "agents", "zz-new-agent.md"), "w").close()
        result = run_check(root)
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn("zz-new-agent", result.stdout + result.stderr)

    def test_removed_skill_dir_fails_naming_the_stale_entry(self):
        root = self.make_root()
        shutil.rmtree(os.path.join(root, "skills", "ddev"))
        result = run_check(root)
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn("ddev", result.stdout + result.stderr)


class LearningFormShape(unittest.TestCase):
    def test_field_labels_equal_the_r5_headings(self):
        path = os.path.join(FORMS, "learning.yml")
        self.assertTrue(os.path.isfile(path), "learning.yml is missing")
        self.assertEqual(labels(read(path)), HEADINGS)


class PullRequestTemplate(unittest.TestCase):
    def setUp(self):
        self.text = read(os.path.join(REPO, ".github", "PULL_REQUEST_TEMPLATE.md"))

    def test_names_spec_slice_and_r_ids(self):
        low = self.text.lower()
        self.assertIn("spec", low)
        self.assertIn("slice", low)
        self.assertRegex(self.text, r"\bR ?ids?\b|R\d")

    def test_names_gate_tests_and_check_sh(self):
        self.assertIn("gate test", self.text.lower())
        self.assertIn("sh scripts/check.sh", self.text)

    def test_change_types_include_scripts_checks_evals_and_hosting(self):
        low = self.text.lower()
        for word in ("scripts", "checks", "evals", "hosting"):
            self.assertIn(word, low)

    def test_claims_verified_for_the_current_craft_release(self):
        low = self.text.lower()
        self.assertIn("current craft release", low)


class HouseRules(unittest.TestCase):
    def test_no_em_dash_anywhere_in_github(self):
        bad = []
        for base, _, files in os.walk(os.path.join(REPO, ".github")):
            for f in files:
                p = os.path.join(base, f)
                if "—" in read(p):
                    bad.append(os.path.relpath(p, REPO))
        self.assertEqual(bad, [])

    def test_check_sh_calls_forms_check(self):
        self.assertIn("forms_check.py", read(os.path.join(REPO, "scripts", "check.sh")))


if __name__ == "__main__":
    unittest.main()

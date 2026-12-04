"""release_evals.py reruns a behaviour case when a file named by a fact's
"also" globs changes, not only its "file" (spec 2026-11-30-context-optimisation,
R7: an agent's on-demand references count as the agent's text)."""
import fnmatch
import sys
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "evals"))
import release_evals  # noqa: E402

REF = "agents/references/craft-feature-builder/hand-back.md"


def case_with_also():
    return {"id": "also-case", "facts": [{
        "file": "agents/craft-feature-builder.md",
        "also": ["agents/references/craft-feature-builder/*.md"],
        "contains": ["At most 4 agents per run"]}]}


class AlsoDeps(unittest.TestCase):
    def test_reference_matched_by_also_is_a_dependency(self):
        self.assertTrue((REPO / REF).is_file(), f"{REF} missing")
        deps = release_evals.behaviour_deps(case_with_also())
        self.assertIn(REF, deps)

    def test_changed_reference_selects_the_case(self):
        c = {"kind": "behaviour", "id": "also-case", "set": "agents.json",
             "case": case_with_also(), "deps": release_evals.behaviour_deps(case_with_also())}
        picked = release_evals.select([c], {REF}, set(), False, release_evals.ASSUME)
        self.assertEqual([p["id"] for p in picked], ["also-case"])

    def test_new_file_matching_also_selects_the_case(self):
        new = "agents/references/craft-feature-builder/not-yet-written.md"
        deps = release_evals.behaviour_deps(case_with_also())
        self.assertTrue(release_evals.touched(deps, {new}))

    def test_unrelated_reference_does_not_select_the_case(self):
        deps = release_evals.behaviour_deps(case_with_also())
        self.assertFalse(release_evals.touched(deps, {"agents/references/craft-debugger/browser-debugging.md"}))

    def test_real_cases_with_also_depend_on_their_references(self):
        cases = [c for c in release_evals.load_cases() if c["kind"] == "behaviour"
                 and any(f.get("also") for f in c["case"].get("facts", []))]
        self.assertTrue(cases)
        refs = {str(p.relative_to(release_evals.REPO)) for p in (release_evals.REPO / "agents/references").glob("*/*.md")}
        for c in cases:
            with self.subTest(case=c["id"]):
                globs = [g for f in c["case"].get("facts", []) for g in f.get("also", [])]
                matched = {r for r in refs if any(fnmatch.fnmatchcase(r, g) for g in globs)}
                self.assertTrue(matched, "an also glob must match a real reference")
                for r in matched:
                    self.assertTrue(release_evals.touched(c["deps"], {r}), r)


if __name__ == "__main__":
    unittest.main()

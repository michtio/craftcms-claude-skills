"""Gate tests for extension-points slice S9 (R19, AC19): the pack's changelog entry rules.

R19: every changelog section from 1.35.0 on follows the pack's changelog rules: after the Highlights block,
either a flat list (patch) or `###` domain subheaders (`Skills`, `Agents`, `Setup`, `Installation and updates`,
or another domain named in `docs/contributing.md`), no `### Added`, `### Changed` or `### Fixed` verb sections;
each entry one `- ` line, one sentence starting with a past-tense verb or a subject with "now", ending in a
period, optionally followed by one parenthesized PR or issue link; no bold lead-in, no em or en dash; at most
200 characters before the link. `docs/contributing.md` states the rules, and the Highlights checker enforces
them from 1.35.0 on. Older sections are not rewritten.

Contract fixed by these tests (the builder implements against it):

    scripts/highlights_check.py --entries [CHANGELOG ...]
        - New option. Runs every S8 Highlights rule AND the entry rules below on each section from 1.35.0 on
          (compared numerically, as in S8). Default argument CHANGELOG.md. Exit 0 when valid, 1 on any
          finding. Older sections are never checked.
        - Without --entries the checker keeps the S8 contract exactly (Highlights block only). Why: the S8
          gate tests and fixtures, which may not change, fill their 1.35.0 sections with old-style
          `### Added` entries and bold lead-ins. scripts/check.sh runs the --entries mode on CHANGELOG.md, so
          the pack's own changelog is held to R19 in CI.
        - Output: one line per finding, `<file>: <version>: <rule>: <detail>`, where <rule> is one of these
          stable names (the tests look for the version and the rule name on the same line):
              verb-subheader      a `### Added`, `### Changed` or `### Fixed` heading (any case)
              unknown-subheader   any other `###` heading that is not a known domain
              bold-lead-in        the entry text starts with `**`
              two-line-entry      a continuation line under an entry
              no-final-period     the sentence before the link does not end with `.`
              dash                an em dash (U+2014) or an en dash (U+2013) anywhere on the entry line
              too-long            the sentence before the link is over 200 characters
              link-not-last       a parenthesized PR or issue link that is not the last thing on the line
              imperative-verb     the entry starts with a present-tense imperative from a fixed list

    Highlights block end (amends the S8 contract, every mode, --version included)
        - The block ends at the next heading OR at the first blank line after its first bullet. So a patch
          section is: `### Highlights`, its bullets, a blank line, then the flat list of entries with no
          heading. (S8 said "blank lines in it are ignored"; no S8 test depends on that, and without this
          end a patch flat list would be read as malformed highlights.) A section with no Highlights block
          still fails as in S8.

    Entries (after the Highlights block, up to the next `## ` section)
        - Blank lines are ignored. A `- ` line at column 0 is an entry. A non-blank line directly under an
          entry (no blank line between) that is not a `- ` entry and not a heading is a continuation:
          two-line-entry. A non-blank, non-entry line after a blank line is prose and is allowed (an intro
          paragraph, a `> [!WARNING]` callout). Accepted limitation: a "second line" separated by a blank line
          reads as prose.
        - The link: one parenthesized markdown link at the very end, `([<text>](<url>))`, the url holding
          `/pull/<n>` or `/issues/<n>`, one space before it. The sentence is the entry text after `- ` up to
          that space (the whole text when there is no link); its length is counted in characters, the final
          period included, at most 200. Such a link anywhere else on the line is link-not-last.
        - Tense is only partly decidable. Checked: the first word is not one of Add, Adds, Fix, Fixes,
          Update, Updates, Remove, Removes, Improve, Improves, Change, Changes, Rename, Renames, Deprecate,
          Deprecates (imperative-verb). A subject followed by "now" (`` `craft-code-reviewer` now reports
          ... ``) passes. Nothing else about tense is checked.
        - ` -- ` (two hyphens) is not a dash under R19 and is not tested.

    Subheaders: known domains
        - Always known: Skills, Agents, Setup, Installation and updates (exact text after `### `).
        - Plus every domain listed in `docs/contributing.md` between the lines `<!-- changelog-domains -->`
          and `<!-- /changelog-domains -->`, one per `- ` line (surrounding backticks ignored). The checker
          reads the contributing.md at `<checker dir>/../docs/contributing.md` (the tests copy the checker
          into a temporary tree with its own docs/contributing.md). Missing file or markers: only the four.
          Chosen over "any non-verb heading" because R19 limits subheaders to named domains, and the list
          keeps the rule and the doc in one place.

    docs/contributing.md states the rules (key phrases pinned below) and holds the domain list.

    scripts/check.sh
        - The `gate` line on CHANGELOG.md runs `highlights_check.py --entries ... CHANGELOG.md`.
        - One `must_fail` line runs `highlights_check.py --entries` on evals/fixtures/s9/changelog-invalid.md.
        - The S8 lines stay (the S8 wiring test still matches the --entries gate line).

    CHANGELOG.md 1.35.0 (builder rewrites it)
        - Passes --entries. Every Highlights bullet is at most 70 characters counted as `<Prefix>: <sentence>`
          (without the `- `), so it fits the 74-wide update notice with its 4-character bullet indent.

    python3 -m unittest discover -s evals/tests -p 'test_ext_s9.py' -v
"""
from __future__ import annotations

import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]

HIGHLIGHTS_CHECK = REPO / "scripts/highlights_check.py"
CHECK_SH = REPO / "scripts/check.sh"
CONTRIBUTING = REPO / "docs/contributing.md"
CHANGELOG = REPO / "CHANGELOG.md"
FIXTURES = REPO / "evals/fixtures/s9"

LINK = "([#42](https://github.com/michtio/craftcms-claude-skills/pull/42))"
HIGHLIGHTS = ("### Highlights\n\n- New: Setup can hide skills a project does not use.\n"
              "- Fixed: The update notice showed the wrong version.\n\n")

# fixture -> rule name; the defect sits in 1.36.0, 1.35.0 is valid, 1.34.0 and 1.4.9 break every rule.
INVALID = {
    "entry-verb-subheader.md": "verb-subheader",
    "entry-unknown-subheader.md": "unknown-subheader",
    "entry-bold-lead-in.md": "bold-lead-in",
    "entry-two-line.md": "two-line-entry",
    "entry-no-period.md": "no-final-period",
    "entry-no-period-link.md": "no-final-period",
    "entry-em-dash.md": "dash",
    "entry-en-dash.md": "dash",
    "entry-too-long.md": "too-long",
    "entry-link-not-last.md": "link-not-last",
    "entry-imperative.md": "imperative-verb",
}
RULES = sorted(set(INVALID.values()))
DOMAINS = ("Skills", "Agents", "Setup", "Installation and updates")


def run(*args: str | Path, checker: Path = HIGHLIGHTS_CHECK) -> subprocess.CompletedProcess:
    return subprocess.run(["python3", str(checker), *map(str, args)], capture_output=True, text=True, timeout=30)


def changelog(*sections: str) -> str:
    return "# Changelog\n\n" + "".join(sections)


def section(version: str, body: str) -> str:
    return f"## {version} -- 2026-12-20\n\n{HIGHLIGHTS}{body}\n"


def has_finding(output: str, version: str, rule: str) -> bool:
    """True when one output line names both the version and the rule."""
    return any(re.search(rf"(?<![\d.]){re.escape(version)}(?![\d])", line) and re.search(rf"\b{re.escape(rule)}\b", line)
               for line in output.splitlines())


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def write(self, text: str, name: str = "CHANGELOG.md") -> Path:
        path = self.dir / name
        path.write_text(text, encoding="utf-8")
        return path

    def assertFails(self, r: subprocess.CompletedProcess, version: str, rule: str):
        out = r.stdout + r.stderr
        self.assertEqual(r.returncode, 1, f"expected exit 1 naming {version} and {rule}, got {r.returncode}: {out}")
        self.assertTrue(has_finding(out, version, rule), f"no output line names {version} and the rule {rule}: {out}")

    def assertPasses(self, r: subprocess.CompletedProcess):
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)


# =========================================================================
# AC19: each rule fails naming the section and the rule
# =========================================================================


class EntryRulesTest(Base):
    """AC19: a 1.35.0-or-later section breaking one rule fails, naming that section and the rule."""

    def test_each_invalid_fixture_fails_naming_the_section_and_the_rule(self):
        for name, rule in INVALID.items():
            with self.subTest(fixture=name):
                r = run("--entries", FIXTURES / name)
                self.assertFails(r, "1.36.0", rule)
                self.assertFalse(re.search(r"(?m)\b1\.35\.0\b", r.stdout + r.stderr),
                                 f"the valid 1.35.0 section was reported: {r.stdout}")
                self.assertFalse(re.search(r"(?m)\b1\.34\.0\b|\b1\.4\.9\b", r.stdout + r.stderr),
                                 f"a section before 1.35.0 was reported: {r.stdout}")

    def test_every_verb_subheader_fails(self):
        for heading in ("Added", "Changed", "Fixed", "added"):
            with self.subTest(heading=heading):
                r = run("--entries", self.write(changelog(section("1.35.0", f"### {heading}\n\n- Added the skill.\n"))))
                self.assertFails(r, "1.35.0", "verb-subheader")

    def test_a_continuation_without_indent_is_a_two_line_entry(self):
        body = "### Skills\n\n- Added the `craft-mcp` skill for\nCraft's MCP servers.\n"
        self.assertFails(run("--entries", self.write(changelog(section("1.35.0", body)))), "1.35.0", "two-line-entry")

    def test_a_nested_bullet_is_a_two_line_entry(self):
        body = "### Skills\n\n- Added the `craft-mcp` skill.\n  - It covers OAuth.\n"
        self.assertFails(run("--entries", self.write(changelog(section("1.35.0", body)))), "1.35.0", "two-line-entry")

    def test_the_rules_apply_to_the_flat_list_of_a_patch(self):
        body = "- **Patch**: fixed the notice\n"
        r = run("--entries", self.write(changelog(section("1.35.1", body))))
        self.assertFails(r, "1.35.1", "bold-lead-in")
        self.assertTrue(has_finding(r.stdout + r.stderr, "1.35.1", "no-final-period"), r.stdout)

    def test_200_characters_pass_and_201_fail_with_or_without_a_link(self):
        s200 = "Added " + "a" * 193 + "."
        s201 = "Added " + "a" * 194 + "."
        self.assertEqual((len(s200), len(s201)), (200, 201))
        for tail in ("", " " + LINK):
            with self.subTest(link=bool(tail)):
                ok = self.write(changelog(section("1.35.0", f"### Skills\n\n- {s200}{tail}\n")))
                self.assertPasses(run("--entries", ok))
                bad = self.write(changelog(section("1.35.0", f"### Skills\n\n- {s201}{tail}\n")))
                self.assertFails(run("--entries", bad), "1.35.0", "too-long")

    def test_length_is_counted_in_characters_not_bytes(self):
        s200 = "Added " + "é" * 193 + "."
        self.assertEqual(len(s200), 200)
        self.assertPasses(run("--entries", self.write(changelog(section("1.35.0", f"### Skills\n\n- {s200}\n")))))

    def test_an_issue_link_counts_as_a_link(self):
        body = ("### Skills\n\n- Fixed a bug where setup asked twice. "
                "([#7](https://github.com/michtio/craftcms-claude-skills/issues/7))\n")
        self.assertPasses(run("--entries", self.write(changelog(section("1.35.0", body)))))

    def test_two_links_fail_as_link_not_last(self):
        other = "([#43](https://github.com/michtio/craftcms-claude-skills/pull/43))"
        body = f"### Skills\n\n- Added the `craft-mcp` skill. {LINK} {other}\n"
        self.assertFails(run("--entries", self.write(changelog(section("1.35.0", body)))), "1.35.0", "link-not-last")

    def test_each_imperative_verb_fails_and_past_tense_or_now_passes(self):
        for verb in ("Add", "Adds", "Fix", "Update", "Remove", "Improve", "Change", "Rename", "Deprecate"):
            with self.subTest(verb=verb):
                r = run("--entries", self.write(changelog(section("1.35.0", f"### Skills\n\n- {verb} the skill.\n"))))
                self.assertFails(r, "1.35.0", "imperative-verb")
        body = ("### Skills\n\n- Added the skill.\n- Fixed a bug where the skill did not load.\n"
                "- `craft-code-reviewer` now reports per requirement id.\n- The update notice now honors `NO_COLOR`.\n")
        self.assertPasses(run("--entries", self.write(changelog(section("1.35.0", body)))))

    def test_later_versions_are_checked_numerically(self):
        for version in ("1.36.0", "1.100.0", "2.0.0"):
            with self.subTest(version=version):
                text = changelog(section(version, "### Added\n\n- Added the skill.\n"))
                self.assertFails(run("--entries", self.write(text)), version, "verb-subheader")

    def test_a_section_without_highlights_still_fails_in_entries_mode(self):
        text = changelog("## 1.35.0 -- 2026-12-10\n\n### Skills\n\n- Added the skill.\n\n")
        r = run("--entries", self.write(text))
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        self.assertIn("1.35.0", r.stdout + r.stderr)


# =========================================================================
# AC19: valid sections pass, older sections are ignored
# =========================================================================


class ValidSectionsTest(Base):
    """AC19: a valid patch (flat list) and a valid minor (domain subheaders) pass; older sections are ignored."""

    def test_valid_minor_with_domain_subheaders_passes(self):
        self.assertPasses(run("--entries", FIXTURES / "changelog-valid-minor.md"))

    def test_valid_patch_with_a_flat_list_passes(self):
        self.assertPasses(run("--entries", FIXTURES / "changelog-valid-patch.md"))

    def test_a_patch_flat_list_ends_the_highlights_block_in_every_mode(self):
        path = FIXTURES / "changelog-valid-patch.md"
        self.assertPasses(run(path))
        self.assertPasses(run("--version", "1.35.1", path))
        shown = run("--extract", "1.35.1", path)
        self.assertPasses(shown)
        self.assertEqual(shown.stdout.strip().splitlines(), ["Fixed: The update notice showed the wrong version."])

    def test_older_sections_are_ignored(self):
        self.assertPasses(run("--entries", FIXTURES / "changelog-old-only.md"))

    def test_entry_rules_apply_only_with_the_entries_option(self):
        # S8 compatibility: the default mode checks the Highlights block alone.
        path = FIXTURES / "entry-verb-subheader.md"
        self.assertPasses(run(path))
        self.assertFails(run("--entries", path), "1.36.0", "verb-subheader")

    def test_entries_mode_defaults_to_changelog_md(self):
        self.write(changelog(section("1.35.0", "### Added\n\n- Added the skill.\n")))
        r = subprocess.run(["python3", str(HIGHLIGHTS_CHECK), "--entries"], cwd=self.dir, capture_output=True,
                           text=True, timeout=30)
        self.assertFails(r, "1.35.0", "verb-subheader")


class DomainListTest(Base):
    """R19: `###` subheaders are the four domains or another named in docs/contributing.md."""

    def tree(self, contributing: str | None) -> Path:
        (self.dir / "scripts").mkdir()
        (self.dir / "docs").mkdir()
        checker = self.dir / "scripts/highlights_check.py"
        shutil.copy2(HIGHLIGHTS_CHECK, checker)
        if contributing is not None:
            (self.dir / "docs/contributing.md").write_text(contributing, encoding="utf-8")
        return checker

    def body(self, heading: str) -> str:
        return changelog(section("1.36.0", f"### {heading}\n\n- Added the skill.\n"))

    def test_a_domain_listed_in_contributing_passes(self):
        checker = self.tree("# Contributing\n\n<!-- changelog-domains -->\n- Skills\n- `Miscellany`\n"
                            "<!-- /changelog-domains -->\n")
        self.assertPasses(run("--entries", self.write(self.body("Miscellany")), checker=checker))
        self.assertFails(run("--entries", self.write(self.body("Hosting")), checker=checker),
                         "1.36.0", "unknown-subheader")

    def test_the_four_domains_pass_without_a_list(self):
        checker = self.tree(None)
        for domain in DOMAINS:
            with self.subTest(domain=domain):
                self.assertPasses(run("--entries", self.write(self.body(domain)), checker=checker))
        self.assertFails(run("--entries", self.write(self.body("Miscellany")), checker=checker),
                         "1.36.0", "unknown-subheader")

    def test_the_repo_list_holds_the_four_domains(self):
        text = CONTRIBUTING.read_text(encoding="utf-8")
        m = re.search(r"<!-- changelog-domains -->\n(.*?)<!-- /changelog-domains -->", text, re.S)
        self.assertIsNotNone(m, "docs/contributing.md has no <!-- changelog-domains --> list")
        listed = {line[2:].strip().strip("`") for line in m.group(1).splitlines() if line.startswith("- ")}
        self.assertTrue(set(DOMAINS) <= listed, f"the domain list lacks some of {DOMAINS}: {listed}")
        self.assertFalse(listed & {"Added", "Changed", "Fixed", "Highlights"}, f"a verb section is listed: {listed}")


# =========================================================================
# R19: the pack's own changelog, contributing.md, check.sh
# =========================================================================


class PackTest(unittest.TestCase):
    """R19: the pack's CHANGELOG.md follows the rules, contributing.md states them, check.sh enforces them."""

    def test_the_pack_changelog_passes_the_entry_rules(self):
        r = run("--entries", CHANGELOG)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def test_1_35_0_highlights_fit_the_update_notice(self):
        text = CHANGELOG.read_text(encoding="utf-8")
        m = re.search(r"(?ms)^## 1\.35\.0\b.*?^### Highlights[ \t]*\n\s*\n?((?:- [^\n]*\n)+)", text)
        self.assertIsNotNone(m, "CHANGELOG.md has no 1.35.0 Highlights block")
        bullets = [line[2:] for line in m.group(1).splitlines()]
        self.assertTrue(bullets, "the 1.35.0 Highlights block has no bullets")
        for bullet in bullets:
            with self.subTest(bullet=bullet):
                self.assertRegex(bullet, r"^(New|Improved|Fixed): ")
                self.assertLessEqual(len(bullet), 70, f"{len(bullet)} characters (70 at most): {bullet!r}")

    def test_contributing_states_the_rules(self):
        text = CONTRIBUTING.read_text(encoding="utf-8")
        pins = {
            "Highlights block": r"### Highlights",
            "flat list for a patch": r"(?i)flat list",
            "domain subheaders": r"(?i)domain",
            "no verb sections": r"### Added",
            "one line per entry": r"(?i)one line|single line|one `- ` line",
            "past tense or now": r"(?i)past[- ]tense",
            "now for changed behavior": r'(?i)"now"|`now`|\bnow\b',
            "final period": r"(?i)period",
            "PR or issue link": r"(?i)\bPR\b|pull request",
            "no bold lead-in": r"(?i)bold",
            "no em dash": r"(?i)em dash",
            "no en dash": r"(?i)en dash",
            "200 characters": r"200 characters",
            "from 1.35.0 on": r"1\.35\.0",
            "the checker option": r"--entries",
        }
        for name, pattern in pins.items():
            with self.subTest(rule=name):
                self.assertRegex(text, pattern, f"docs/contributing.md does not state: {name}")

    def test_check_sh_runs_the_entry_rules(self):
        text = CHECK_SH.read_text(encoding="utf-8")
        self.assertRegex(text, r"(?m)^gate\b.*scripts/highlights_check\.py[^\n]*--entries[^\n]*\bCHANGELOG\.md",
                         "no gate line runs highlights_check.py --entries on CHANGELOG.md")
        self.assertRegex(text, r"(?m)^must_fail\b.*scripts/highlights_check\.py[^\n]*--entries[^\n]*"
                               r"evals/fixtures/s9/changelog-invalid\.md",
                         "no must_fail line runs --entries on evals/fixtures/s9/changelog-invalid.md")

    def test_the_must_fail_fixture_fails(self):
        r = run("--entries", FIXTURES / "changelog-invalid.md")
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        out = r.stdout + r.stderr
        self.assertTrue(has_finding(out, "1.36.0", "verb-subheader") and has_finding(out, "1.36.0", "bold-lead-in"),
                        out)


if __name__ == "__main__":
    unittest.main()

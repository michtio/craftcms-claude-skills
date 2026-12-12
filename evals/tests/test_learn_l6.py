"""Gate tests for learning-loop slice L6 (R12, AC11): unbuilt Shoulds move to ROADMAP.md at release.

R12: The pack MUST track what it does not build as `future-feature` issues, and `scripts/release.sh` MUST move
every unbuilt Should to `ROADMAP.md` with its issue, as `bleuchaud-engineering`'s release script does
(`--shoulds FILE` or a scan of `internal-docs/specs`, skipping a Should whose issue is already listed). (MUST)

AC11 (R12): Given a Shoulds file with two unbuilt Shoulds, one already in `ROADMAP.md`, when `release.sh` runs,
then one row is added under `## Unbuilt Shoulds` with its issue url and nothing else changes; given `--dry-run`,
then no file changes.

The Shoulds file format is the one the team script reads: one Should per line as `R<n> | <title> | <issue url>`,
blank and `#` lines ignored.

Every run happens in a temporary copy: the tracked files at HEAD, with the working tree's `scripts/` laid over
them (so the script under test is the one being built, helpers included), a `git init` there, and
`scripts/check.sh` replaced by a stub that exits 0 (the full gate run is not what is under test here, and it
would run this very module again). The real checkout's ROADMAP.md, CHANGELOG.md and manifests are never touched.
"Nothing else changes" is measured against the same release run without Shoulds in a second copy: the version
bump and the changelog stamp the script already does are expected in both.
"""
import difflib
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
VERSION = "1.99.0"
HEADING = "## Unbuilt Shoulds"
URL_LISTED = "https://github.com/michtio/craftcms-claude-skills/issues/101"
URL_NEW = "https://github.com/michtio/craftcms-claude-skills/issues/102"
URL_NEW_B = "https://github.com/michtio/craftcms-claude-skills/issues/103"

ROADMAP = f"""# Roadmap

| Item | Status |
|---|---|
| Something | next |

{HEADING}

Should requirements not built when a release was cut, each tracked by its `future-feature` issue.

| Requirement | Title | Issue | Release |
|---|---|---|---|
| R12 | Copyable chain | {URL_LISTED} | 1.98.0 |

## Notes

A section after the table, which must stay where it is.
"""

SHOULDS = f"""# unbuilt Shoulds at this release
R12 | Copyable chain | {URL_LISTED}

R7 | Harvest across repos | {URL_NEW}
"""

SHOULDS_BOTH_NEW = f"""R7 | Harvest across repos | {URL_NEW}
R9 | Report from a second repo | {URL_NEW_B}
"""

SECTION = """## {version} --

### Highlights

- New: The release moves unbuilt Shoulds to the roadmap.

### Setup

- Added a line for the release gate test.

"""

_base = {}


def sh(*args, cwd=None, env=None):
    return subprocess.run(list(args), cwd=cwd, env=env, capture_output=True, text=True, timeout=120)


def git(root, *args):
    out = sh("git", "-c", "commit.gpgsign=false", "-c", "user.name=t", "-c", "user.email=t@example.com",
             "-C", str(root), *args)
    if out.returncode != 0:
        raise RuntimeError(f"git {' '.join(args)} failed: {out.stderr}")
    return out.stdout


def setUpModule():
    base = Path(tempfile.mkdtemp(prefix="l6-base-"))
    _base["dir"] = base
    archive = subprocess.run(["git", "-C", str(REPO), "archive", "HEAD"], capture_output=True, timeout=120)
    if archive.returncode != 0:
        raise RuntimeError(f"git archive failed: {archive.stderr.decode()}")
    untar = subprocess.run(["tar", "-x", "-C", str(base)], input=archive.stdout, capture_output=True, timeout=120)
    if untar.returncode != 0:
        raise RuntimeError(f"tar failed: {untar.stderr.decode()}")
    # The script under test is the working tree's, helpers included.
    shutil.copytree(REPO / "scripts", base / "scripts", dirs_exist_ok=True,
                    ignore=shutil.ignore_patterns("__pycache__"))
    (base / "scripts" / "check.sh").write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
    changelog = (base / "CHANGELOG.md").read_text(encoding="utf-8")
    head, _, rest = changelog.partition("\n\n")
    (base / "CHANGELOG.md").write_text(head + "\n\n" + SECTION.format(version=VERSION) + rest, encoding="utf-8")
    (base / "ROADMAP.md").write_text(ROADMAP, encoding="utf-8")


def tearDownModule():
    shutil.rmtree(_base["dir"], ignore_errors=True)


class Base(unittest.TestCase):
    def fixture(self, roadmap=ROADMAP):
        root = Path(tempfile.mkdtemp(prefix="l6-copy-"))
        self.addCleanup(shutil.rmtree, root, True)
        shutil.copytree(_base["dir"], root, dirs_exist_ok=True)
        if roadmap is None:
            (root / "ROADMAP.md").unlink()
        else:
            (root / "ROADMAP.md").write_text(roadmap, encoding="utf-8")
        git(root, "init", "-q")
        git(root, "add", "-A")
        git(root, "commit", "-q", "-m", "fixture")
        return root

    def shoulds_file(self, text=SHOULDS):
        fd, path = tempfile.mkstemp(prefix="l6-shoulds-", suffix=".txt")
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(text)
        self.addCleanup(os.unlink, path)
        return path

    def release(self, root, *args):
        script = root / "scripts" / "release.sh"
        self.assertTrue(script.is_file(), f"missing {script}")
        return sh("bash", str(script), VERSION, *args, cwd=str(root))

    @staticmethod
    def snapshot(root):
        return {str(p.relative_to(root)): p.read_bytes()
                for p in root.rglob("*") if p.is_file() and ".git" not in p.relative_to(root).parts}


class AddsOneRow(Base):
    """AC11, first half: two Shoulds, one already listed."""

    def runs(self):
        plain_root, with_root = self.fixture(), self.fixture()
        plain = self.release(plain_root)
        self.assertEqual(plain.returncode, 0, plain.stderr)
        self.assertEqual((plain_root / "ROADMAP.md").read_text(encoding="utf-8"), ROADMAP)
        result = self.release(with_root, "--shoulds", self.shoulds_file())
        self.assertEqual(result.returncode, 0, result.stderr)
        return plain_root, with_root

    def test_release_with_a_shoulds_file_succeeds(self):
        with_root = self.fixture()
        result = self.release(with_root, "--shoulds", self.shoulds_file())
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_exactly_one_line_is_added_to_the_roadmap(self):
        plain_root, with_root = self.runs()
        before = (plain_root / "ROADMAP.md").read_text(encoding="utf-8").splitlines()
        after = (with_root / "ROADMAP.md").read_text(encoding="utf-8").splitlines()
        ops = [op for op in difflib.SequenceMatcher(None, before, after, autojunk=False).get_opcodes()
               if op[0] != "equal"]
        self.assertEqual(len(ops), 1, f"expected one insertion, got {ops}")
        tag, i1, i2, j1, j2 = ops[0]
        self.assertEqual((tag, i2 - i1, j2 - j1), ("insert", 0, 1), f"expected one inserted line, got {ops[0]}")

    def test_the_added_row_is_under_the_unbuilt_shoulds_heading_with_its_issue_url(self):
        plain_root, with_root = self.runs()
        before = (plain_root / "ROADMAP.md").read_text(encoding="utf-8").splitlines()
        after = (with_root / "ROADMAP.md").read_text(encoding="utf-8").splitlines()
        added = [line for line in after if line not in before]
        self.assertEqual(len(added), 1, added)
        row = added[0]
        self.assertTrue(row.startswith("|"), row)
        for part in ("R7", "Harvest across repos", URL_NEW):
            self.assertIn(part, row)
        start = after.index(HEADING)
        end = next((n for n in range(start + 1, len(after)) if after[n].startswith("## ")), len(after))
        self.assertIn(after.index(row), range(start + 1, end))
        self.assertEqual(after.count(HEADING), 1)

    def test_the_already_listed_should_is_not_added_again(self):
        _, with_root = self.runs()
        text = (with_root / "ROADMAP.md").read_text(encoding="utf-8")
        self.assertEqual(text.count(URL_LISTED), 1)
        self.assertEqual(text.count(URL_NEW), 1)
        self.assertEqual(text.count("Copyable chain"), 1)

    def test_every_other_file_matches_the_release_run_without_shoulds(self):
        plain_root, with_root = self.runs()
        plain, with_shoulds = self.snapshot(plain_root), self.snapshot(with_root)
        self.assertEqual(sorted(plain), sorted(with_shoulds))
        differing = sorted(name for name in plain if plain[name] != with_shoulds[name])
        self.assertEqual(differing, ["ROADMAP.md"])


class DryRun(Base):
    """AC11, second half: --dry-run changes no file."""

    def test_dry_run_exits_zero(self):
        root = self.fixture()
        result = self.release(root, "--shoulds", self.shoulds_file(), "--dry-run")
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_dry_run_changes_no_file(self):
        root = self.fixture()
        before = self.snapshot(root)
        result = self.release(root, "--shoulds", self.shoulds_file(), "--dry-run")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.snapshot(root), before)
        self.assertEqual(git(root, "status", "--porcelain").strip(), "")


class NoRoadmapYet(Base):
    """The pack has no ROADMAP.md today: the first release that has Shoulds creates it."""

    def test_roadmap_is_created_with_the_section_and_both_rows(self):
        root = self.fixture(roadmap=None)
        self.assertFalse((root / "ROADMAP.md").exists())
        result = self.release(root, "--shoulds", self.shoulds_file(SHOULDS_BOTH_NEW))
        self.assertEqual(result.returncode, 0, result.stderr)
        lines = (root / "ROADMAP.md").read_text(encoding="utf-8").splitlines()
        self.assertEqual(lines.count(HEADING), 1)
        under = lines[lines.index(HEADING) + 1:]
        rows = [line for line in under if line.startswith("|") and "future-feature" not in line]
        for rid, title, url in (("R7", "Harvest across repos", URL_NEW), ("R9", "Report from a second repo", URL_NEW_B)):
            matching = [line for line in rows if rid in line and title in line and url in line]
            self.assertEqual(len(matching), 1, f"{rid}: {rows}")


if __name__ == "__main__":
    unittest.main()

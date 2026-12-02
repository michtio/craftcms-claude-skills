"""Gate tests for extension-points slice S8 (R15, R16, R17, R18; AC15 to AC18): highlights, release link and
sponsorship in the update messages.

R15: when behind, the update notice of R12 also shows the user the release highlights, a link to the release
page and one sponsorship line. Claude's context keeps only the R12 version line.
R16: on the first session start after the installed version changes, the user sees a "just updated" message
once, with the highlights from the installed CHANGELOG.md, the link and the sponsorship line. No request, no
Claude context, silent on failure, not suppressed by the opt-out variables.
R17: every changelog section from 1.35.0 on opens with a valid `### Highlights` block; release.sh refuses a
version without one, check.sh fails on an invalid one.
R18: the release workflow ends the published notes with the sponsorship line; install.sh ends its output with it.

Contract fixed by these tests (the builder implements against it):

    Highlights block (R17)
        - A `### Highlights` heading as the FIRST `###` subsection of a `## X.Y.Z -- ...` changelog section
          (prose between the `##` heading and it is allowed). In a release body (the section without its `##`
          heading, as the workflow publishes it) it is the first `###` subsection of the body.
        - The block runs to the next heading. Blank lines in it are ignored; every other line is a bullet
              - New: <sentence>    - Improved: <sentence>    - Fixed: <sentence>
          1 to 4 bullets. The sentence after the prefix (`New: ` etc.) is at most 100 characters, the final
          period included, ends with a period, and holds no backtick.
        - Applies to sections whose version is 1.35.0 or later, compared numerically (1.4.9 is older,
          1.100.0 and 2.0.0 are later). Older sections are never checked.

    scripts/highlights_check.py [CHANGELOG ...]
        - Standard library only. Default argument CHANGELOG.md. Exit 0 when every section from 1.35.0 on holds
          a valid block; exit 1 otherwise, naming the failing version on stdout or stderr.
        - scripts/check.sh runs it with a `gate` line on CHANGELOG.md and a `must_fail` line on
          evals/fixtures/s8/changelog-invalid.md.

    scripts/release.sh <version>
        - For a version from 1.35.0 on, refuses (non-zero exit, no file changed) when CHANGELOG.md has no
          `## <version>` section or that section has no valid block. The refusal happens before any file is
          edited and does not depend on check.sh: the tests run release.sh in a temporary copy of the repo
          files it touches (with a git repo) where scripts/check.sh is replaced by a stub that exits 0. No test
          runs the real check.sh and release.sh needs no test-only switch.

    sh scripts/update-check.sh  (on top of the S7 contract in test_ext_s7.py)
        - State file: `${CLAUDE_PLUGIN_DATA}/installed-version` holds the last seen installed version (one
          line). No file: a fresh install; nothing about an update is shown and the installed version is
          written. A recorded version different from (here: older than) the installed one: the "just updated"
          message is shown once and the file updated, so the next run shows nothing.
        - The S7 cache `${CLAUDE_PLUGIN_DATA}/update-check` keeps its first two lines (check time, latest
          version). The builder may add lines after them (for example the highlights); a two-line cache stays
          valid. A fresh two-line cache means no request.
        - The installed changelog is `${CLAUDE_PLUGIN_ROOT}/CHANGELOG.md`; its `## <installed version>`
          section gives the "just updated" highlights. Missing or unreadable: the message shows without them.
        - Release JSON: `tag_name`, `html_url`, `body` (the published notes as markdown). The release
          highlights are read from `body` of the same request and cached with it.
        - Output: one JSON object on stdout.
            * systemMessage (shown to the user; compared after stripping ANSI escapes `\\x1b\\[[0-9;]*m`):
              when behind, the R12 version line; when just updated, a line holding
              `craftcms-claude-skills updated to <installed>`; each highlight as `<Prefix>: <sentence>` on a
              line of its own; the release link
              `https://github.com/michtio/craftcms-claude-skills/releases/tag/v<version>` for each version
              shown (latest when behind, installed when just updated); exactly one sponsorship line holding
              `github.com/sponsors/michtio` and `buymeacoffee.com/michtio`, also when both messages show.
            * hookSpecificOutput.additionalContext: exactly the R12 version line
              `craftcms-claude-skills <latest> is available (installed: <installed>). Update with: <command>`
              when behind; absent when only the "just updated" message shows.
        - The data folder not writable: no output at all, exit 0.
        - The opt-out variables stop the request only; the "just updated" message still shows.

    Release workflow and install.sh (R18)
        - .github/workflows/release-validation.yml appends the sponsorship line to the notes file passed to
          `gh release create --notes-file`, after the CHANGELOG extraction.
        - The last non-empty line install.sh prints holds both sponsorship URLs.

    python3 -m unittest discover -s evals/tests -p 'test_ext_s8.py' -v
"""
from __future__ import annotations

import http.server
import json
import os
import re
import shutil
import subprocess
import tempfile
import threading
import time
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]

UPDATE_CHECK = REPO / "scripts/update-check.sh"
HIGHLIGHTS_CHECK = REPO / "scripts/highlights_check.py"
RELEASE = REPO / "scripts/release.sh"
CHECK_SH = REPO / "scripts/check.sh"
WORKFLOW = REPO / ".github/workflows/release-validation.yml"
INSTALL = REPO / "install.sh"
MANIFEST = REPO / ".claude-plugin/plugin.json"
CHANGELOG = REPO / "CHANGELOG.md"
FIXTURES = REPO / "evals/fixtures/s8"

URL_ENV = "CRAFTCMS_SKILLS_UPDATE_URL"
OPT_OUTS = ("CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC", "DISABLE_UPDATES", "DISABLE_AUTOUPDATER")
UPDATE_COMMAND = "claude plugin update craftcms-claude-skills@craftcms-claude-skills"
SPONSORS = ("github.com/sponsors/michtio", "buymeacoffee.com/michtio")
STATE_FILE = "installed-version"
CACHE_FILE = "update-check"
ANSI = re.compile(r"\x1b\[[0-9;]*m")
HIGHLIGHT_LINE = re.compile(r"^\W*(New|Improved|Fixed):", re.M)

INSTALLED = "1.10.2"
RECORDED = "1.10.1"
LATEST = "1.10.10"

RELEASE_HIGHLIGHTS = [
    "New: The update notice shows what changed, with a link to the release.",
    'Improved: The "just updated" message reads the installed changelog.',
    "Fixed: Long highlight lines were cut short in the notice.",
]
INSTALLED_HIGHLIGHTS = [
    "New: Each session start says once that the pack was updated.",
    "Fixed: The update check's cache survived a broken data folder.",
]
OTHER_HIGHLIGHTS = [
    "New: This newer section must not be shown for the installed version.",
    "Fixed: This older section must not be shown for the installed version.",
]


def link(version: str) -> str:
    return f"https://github.com/michtio/craftcms-claude-skills/releases/tag/v{version}"


def version_line(latest: str = LATEST, installed: str = INSTALLED) -> str:
    return f"craftcms-claude-skills {latest} is available (installed: {installed}). Update with: {UPDATE_COMMAND}"


SPONSOR_FOOTER = ("Like the pack? Sponsor it: https://github.com/sponsors/michtio or "
                  "https://buymeacoffee.com/michtio")


def body_with_block(lines: list[str]) -> str:
    return ("### Highlights\n\n" + "".join(f"- {line}\n" for line in lines)
            + "\n### Added\n\n- **Update highlights** -- the notice reads `body` from the release.\n\n"
            + SPONSOR_FOOTER + "\n")


BODY_WITHOUT_BLOCK = ("### Added\n\n- **Something** -- New: wording inside an entry is not a highlight.\n\n"
                      "### Fixed\n\n- **Other** -- Fixed: neither is this.\n\n" + SPONSOR_FOOTER + "\n")


def release_json(version: str, body: str) -> bytes:
    return json.dumps({"tag_name": f"v{version}", "name": f"v{version}", "html_url": link(version),
                       "draft": False, "prerelease": False, "body": body}).encode()


def installed_changelog() -> str:
    def section(version: str, lines: list[str]) -> str:
        return (f"## {version} -- 2026-12-01\n\n### Highlights\n\n" + "".join(f"- {line}\n" for line in lines)
                + "\n### Added\n\n- **Entry** -- `scripts/x.sh` details.\n\n")
    return ("# Changelog\n\n" + section("1.11.0", OTHER_HIGHLIGHTS[:1]) + section(INSTALLED, INSTALLED_HIGHLIGHTS)
            + section(RECORDED, OTHER_HIGHLIGHTS[1:]))


# =========================================================================
# Stub release server
# =========================================================================


class StubRelease:
    """A local HTTP server standing in for the release URL; counts requests."""

    def __init__(self, body: bytes):
        stub = self
        self.body = body
        self.requests: list[str] = []
        self.lock = threading.Lock()

        class Handler(http.server.BaseHTTPRequestHandler):
            def do_GET(self):  # noqa: N802
                with stub.lock:
                    stub.requests.append(self.requestline)
                try:
                    self.send_response(200)
                    self.send_header("Content-Type", "application/json")
                    self.send_header("Content-Length", str(len(stub.body)))
                    self.end_headers()
                    self.wfile.write(stub.body)
                except OSError:
                    pass

            def log_message(self, *args):
                pass

        self.server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.server.daemon_threads = True
        self.server.block_on_close = False
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)

    @property
    def url(self) -> str:
        return f"http://127.0.0.1:{self.server.server_address[1]}/repos/michtio/craftcms-claude-skills/releases/latest"

    @property
    def count(self) -> int:
        with self.lock:
            return len(self.requests)

    def __enter__(self):
        self.thread.start()
        return self

    def __exit__(self, *exc):
        self.server.shutdown()
        self.server.server_close()


# =========================================================================
# R15, R16: update-check.sh
# =========================================================================


class UpdateMessagesTest(unittest.TestCase):
    """AC15, AC16: highlights, link and sponsorship in the notice and in the "just updated" message."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        base = Path(self.tmp.name)
        self.root = base / "plugin-root"
        self.data = base / "plugin-data"
        self.project = base / "project"
        self.home = base / "home"
        for d in (self.data, self.project, self.home):
            d.mkdir()
        (self.root / ".claude-plugin").mkdir(parents=True)
        manifest = json.loads(MANIFEST.read_text())
        manifest["version"] = INSTALLED
        (self.root / ".claude-plugin/plugin.json").write_text(json.dumps(manifest, indent=2) + "\n")
        shutil.copytree(REPO / "scripts", self.root / "scripts", ignore=shutil.ignore_patterns("data"))
        self.changelog = self.root / "CHANGELOG.md"
        self.changelog.write_text(installed_changelog())

    def tearDown(self):
        for path in (self.data, self.changelog):
            if path.exists():
                os.chmod(path, 0o755)
        for path in self.data.rglob("*") if self.data.exists() else []:
            os.chmod(path, 0o644)
        self.tmp.cleanup()

    # --- helpers ---------------------------------------------------------

    def record(self, version: str):
        (self.data / STATE_FILE).write_text(version + "\n")

    def recorded(self) -> str | None:
        path = self.data / STATE_FILE
        return path.read_text().strip() if path.is_file() else None

    def fresh_cache(self, latest: str = INSTALLED):
        (self.data / CACHE_FILE).write_text(f"{int(time.time())}\n{latest}\n")

    def run_check(self, url: str, extra: dict[str, str] | None = None) -> subprocess.CompletedProcess:
        env = {
            "PATH": os.environ.get("PATH", "/usr/bin:/bin"),
            "HOME": str(self.home),
            "CLAUDE_PLUGIN_ROOT": str(self.root),
            "CLAUDE_PLUGIN_DATA": str(self.data),
            "CLAUDE_PROJECT_DIR": str(self.project),
            URL_ENV: url,
        }
        env.update(extra or {})
        return subprocess.run(["sh", str(self.root / "scripts/update-check.sh")], cwd=self.project, env=env,
                              capture_output=True, text=True, timeout=30)

    def payload(self, result: subprocess.CompletedProcess) -> dict:
        self.assertEqual(result.returncode, 0, result.stderr)
        try:
            payload = json.loads(result.stdout)
        except json.JSONDecodeError as exc:
            self.fail(f"stdout is not one JSON object ({exc}): {result.stdout!r}")
        self.assertIsInstance(payload, dict)
        return payload

    def message(self, payload: dict) -> str:
        text = payload.get("systemMessage")
        self.assertIsInstance(text, str, "systemMessage missing")
        return ANSI.sub("", text)

    @staticmethod
    def context(payload: dict):
        specific = payload.get("hookSpecificOutput")
        return specific.get("additionalContext") if isinstance(specific, dict) else None

    def assert_highlights(self, message: str, highlights: list[str]):
        lines = message.splitlines()
        found = []
        for highlight in highlights:
            hits = [i for i, line in enumerate(lines) if highlight in line]
            self.assertTrue(hits, f"highlight missing from the message: {highlight!r}\n{message}")
            found.append(hits[0])
        self.assertEqual(len(set(found)), len(found), f"highlights are not on lines of their own:\n{message}")

    def assert_no_highlights(self, message: str):
        self.assertIsNone(HIGHLIGHT_LINE.search(message), f"the message shows a highlight line:\n{message}")

    def assert_link_and_sponsor(self, message: str, *versions: str):
        for version in versions:
            self.assertIn(link(version), message, f"release link for {version} missing:\n{message}")
        sponsor = [line for line in message.splitlines() if all(s in line for s in SPONSORS)]
        self.assertEqual(len(sponsor), 1, f"expected exactly one line with both sponsorship links:\n{message}")
        for s in SPONSORS:
            self.assertEqual(message.count(s), 1, f"{s} shown more than once:\n{message}")

    def assert_silent(self, result: subprocess.CompletedProcess):
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, "", "expected no output on stdout")
        self.assertEqual(result.stderr, "", "expected no output on stderr")

    # --- R15: behind -------------------------------------------------------

    def test_behind_with_highlights_shows_them_the_link_and_sponsorship_and_context_is_the_version_line(self):
        with StubRelease(release_json(LATEST, body_with_block(RELEASE_HIGHLIGHTS))) as stub:
            result = self.run_check(stub.url)
        self.assertEqual(stub.count, 1, "expected exactly one request")
        payload = self.payload(result)
        message = self.message(payload)
        self.assertIn(version_line(), message)
        self.assert_highlights(message, RELEASE_HIGHLIGHTS)
        self.assert_link_and_sponsor(message, LATEST)
        self.assertEqual(self.context(payload), version_line(), "additionalContext must be the version line only")

    def test_behind_within_a_day_shows_the_cached_highlights_without_a_request(self):
        with StubRelease(release_json(LATEST, body_with_block(RELEASE_HIGHLIGHTS))) as stub:
            first = self.run_check(stub.url)
            self.assertEqual(first.returncode, 0, first.stderr)
            self.assertEqual(stub.count, 1)
            second = self.run_check(stub.url)
        self.assertEqual(stub.count, 1, "the second run made a request")
        payload = self.payload(second)
        message = self.message(payload)
        self.assertIn(version_line(), message)
        self.assert_highlights(message, RELEASE_HIGHLIGHTS)
        self.assert_link_and_sponsor(message, LATEST)
        self.assertEqual(self.context(payload), version_line())

    def test_behind_without_a_block_shows_the_version_line_link_and_sponsorship_only(self):
        with StubRelease(release_json(LATEST, BODY_WITHOUT_BLOCK)) as stub:
            result = self.run_check(stub.url)
        payload = self.payload(result)
        message = self.message(payload)
        self.assertIn(version_line(), message)
        self.assert_no_highlights(message)
        self.assertNotIn("wording inside an entry", message)
        self.assert_link_and_sponsor(message, LATEST)
        self.assertEqual(self.context(payload), version_line())

    # --- R16: just updated -------------------------------------------------

    def test_just_updated_shows_installed_highlights_once_without_a_request(self):
        self.record(RECORDED)
        self.fresh_cache()
        with StubRelease(release_json(LATEST, body_with_block(RELEASE_HIGHLIGHTS))) as stub:
            first = self.run_check(stub.url)
            payload = self.payload(first)
            message = self.message(payload)
            self.assertIn(f"craftcms-claude-skills updated to {INSTALLED}", message)
            self.assert_highlights(message, INSTALLED_HIGHLIGHTS)
            for other in OTHER_HIGHLIGHTS + RELEASE_HIGHLIGHTS:
                self.assertNotIn(other, message, "highlights from another section or the release were shown")
            self.assert_link_and_sponsor(message, INSTALLED)
            self.assertIsNone(self.context(payload), "the just updated message must add nothing to Claude's context")
            self.assertEqual(self.recorded(), INSTALLED, "the installed version was not recorded")
            second = self.run_check(stub.url)
        self.assertEqual(stub.count, 0, "the just updated message made a request with a fresh cache")
        self.assert_silent(second)

    def test_fresh_install_shows_nothing_and_records_the_version(self):
        self.fresh_cache()
        with StubRelease(release_json(LATEST, body_with_block(RELEASE_HIGHLIGHTS))) as stub:
            result = self.run_check(stub.url)
        self.assert_silent(result)
        self.assertEqual(self.recorded(), INSTALLED, f"{STATE_FILE} not written on a fresh install")

    def test_downgrade_shows_nothing_and_records_the_installed_version(self):
        # R16 says "after an update": going back to an older version is not one.
        self.record("99.0.0")
        self.fresh_cache()
        with StubRelease(release_json(LATEST, body_with_block(RELEASE_HIGHLIGHTS))) as stub:
            result = self.run_check(stub.url)
        self.assert_silent(result)
        self.assertEqual(self.recorded(), INSTALLED, f"{STATE_FILE} not updated after a downgrade")

    def test_missing_or_unreadable_changelog_shows_the_message_without_highlights(self):
        for case in ("missing", "unreadable"):
            with self.subTest(changelog=case):
                if case == "unreadable" and os.geteuid() == 0:
                    self.skipTest("root reads any file")
                self.changelog.write_text(installed_changelog())
                if case == "missing":
                    self.changelog.unlink()
                else:
                    os.chmod(self.changelog, 0)
                self.record(RECORDED)
                self.fresh_cache()
                with StubRelease(release_json(LATEST, BODY_WITHOUT_BLOCK)) as stub:
                    result = self.run_check(stub.url)
                payload = self.payload(result)
                message = self.message(payload)
                self.assertIn(f"craftcms-claude-skills updated to {INSTALLED}", message)
                self.assert_no_highlights(message)
                self.assert_link_and_sponsor(message, INSTALLED)
                self.assertIsNone(self.context(payload))
                if case == "unreadable":
                    os.chmod(self.changelog, 0o644)

    def test_unwritable_data_folder_exits_zero_and_prints_nothing(self):
        if os.geteuid() == 0:
            self.skipTest("root writes anywhere")
        self.record(RECORDED)
        os.chmod(self.data / STATE_FILE, 0o444)
        os.chmod(self.data, 0o555)
        with StubRelease(release_json(LATEST, body_with_block(RELEASE_HIGHLIGHTS))) as stub:
            result = self.run_check(stub.url)
        self.assert_silent(result)

    def test_opt_out_variables_stop_the_request_but_not_the_just_updated_message(self):
        for name in OPT_OUTS:
            with self.subTest(variable=name):
                for path in self.data.iterdir():
                    path.unlink()
                self.record(RECORDED)
                with StubRelease(release_json(LATEST, body_with_block(RELEASE_HIGHLIGHTS))) as stub:
                    result = self.run_check(stub.url, {name: "1"})
                self.assertEqual(stub.count, 0, f"{name}=1 still made a request")
                payload = self.payload(result)
                message = self.message(payload)
                self.assertIn(f"craftcms-claude-skills updated to {INSTALLED}", message)
                self.assert_highlights(message, INSTALLED_HIGHLIGHTS)
                self.assert_link_and_sponsor(message, INSTALLED)
                self.assertIsNone(self.context(payload))

    def test_just_updated_and_still_behind_prints_one_object_with_both_messages(self):
        self.record(RECORDED)
        with StubRelease(release_json(LATEST, body_with_block(RELEASE_HIGHLIGHTS))) as stub:
            result = self.run_check(stub.url)
        self.assertEqual(stub.count, 1)
        payload = self.payload(result)
        message = self.message(payload)
        self.assertIn(f"craftcms-claude-skills updated to {INSTALLED}", message)
        self.assertIn(version_line(), message)
        self.assert_highlights(message, INSTALLED_HIGHLIGHTS + RELEASE_HIGHLIGHTS)
        self.assert_link_and_sponsor(message, INSTALLED, LATEST)
        self.assertEqual(self.context(payload), version_line())


# =========================================================================
# R17: changelog sections and the Highlights checker
# =========================================================================


S100 = "The update notice now lists the highlights of each new release and links to its whole release notes."
assert len(S100) == 100

VALID_BLOCK = [
    "New: The update notice shows what changed, with a link to the release.",
    "Improved: " + S100,
    'Fixed: The "just updated" message showed only once after each update.',
]

# name -> block lines for the 1.35.0 section (None: no Highlights block at all).
INVALID_BLOCKS: dict[str, list[str] | None] = {
    "no block": None,
    "line over 100 characters": ["New: " + S100[:-1] + "s."],
    "missing prefix": ["The update notice shows what changed, with a link to the release."],
    "unknown prefix": ["Added: The update notice shows what changed, with a link to the release."],
    "missing period": ["New: The update notice shows what changed, with a link to the release"],
    "five lines": [f"Fixed: Bug number {n} was fixed in this release." for n in range(1, 6)],
    "backtick": ["New: The `update-check.sh` script shows what changed."],
    "empty block": [],
}


def section(version: str, block: list[str] | None, dated: bool = True, block_second: bool = False) -> str:
    heading = f"## {version} -- 2026-12-10" if dated else f"## {version}"
    added = "### Added\n\n- **Thing** -- `scripts/thing.sh` details are fine outside the block.\n\n"
    if block is None:
        return f"{heading}\n\n{added}"
    hl = "### Highlights\n\n" + "".join(f"- {line}\n" for line in block) + "\n"
    return f"{heading}\n\n" + (added + hl if block_second else hl + added)


OLD_SECTIONS = (section("1.34.0", None) + section("1.10.0", None) + section("1.4.9", None))


def changelog(*sections: str) -> str:
    return "# Changelog\n\n" + "".join(sections)


class HighlightsCheckerTest(unittest.TestCase):
    """AC17: scripts/highlights_check.py fails on an invalid block from 1.35.0 on and ignores older sections."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def run_checker(self, text: str | None = None, path: Path | None = None) -> subprocess.CompletedProcess:
        self.assertTrue(HIGHLIGHTS_CHECK.is_file(), "scripts/highlights_check.py is missing")
        if path is None:
            path = self.dir / "CHANGELOG.md"
            path.write_text(text)
        return subprocess.run(["python3", str(HIGHLIGHTS_CHECK), str(path)], capture_output=True, text=True,
                              timeout=30)

    def test_valid_blocks_pass(self):
        r = self.run_checker(changelog(section("1.35.0", VALID_BLOCK), OLD_SECTIONS))
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        r = self.run_checker(path=FIXTURES / "changelog-valid.md")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def test_prose_before_the_block_is_allowed(self):
        text = section("1.35.0", VALID_BLOCK).replace("\n\n### Highlights", "\n\nA short intro.\n\n### Highlights", 1)
        r = self.run_checker(changelog(text, OLD_SECTIONS))
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def test_each_invalid_block_from_1_35_0_on_fails_and_names_the_version(self):
        for name, block in INVALID_BLOCKS.items():
            with self.subTest(rule=name):
                r = self.run_checker(changelog(section("1.35.0", block), OLD_SECTIONS))
                self.assertNotEqual(r.returncode, 0, f"accepted a block with: {name}")
                self.assertIn("1.35.0", r.stdout + r.stderr, "the failure does not name the version")

    def test_block_that_is_not_the_first_subsection_fails(self):
        r = self.run_checker(changelog(section("1.35.0", VALID_BLOCK, block_second=True), OLD_SECTIONS))
        self.assertNotEqual(r.returncode, 0, "accepted a Highlights block after another subsection")

    def test_later_versions_are_checked_numerically(self):
        for version in ("1.36.0", "1.100.0", "2.0.0"):
            with self.subTest(version=version):
                r = self.run_checker(changelog(section(version, None), section("1.35.0", VALID_BLOCK), OLD_SECTIONS))
                self.assertNotEqual(r.returncode, 0, f"{version} without a block was accepted")
                self.assertIn(version, r.stdout + r.stderr)

    def test_older_sections_are_ignored(self):
        # 1.4.9 sorts above 1.35.0 as a string; numerically it is older.
        r = self.run_checker(path=FIXTURES / "changelog-old-only.md")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        r = self.run_checker(changelog(section("1.35.0", VALID_BLOCK),
                                       section("1.34.0", ["Added: no rules apply here"]), OLD_SECTIONS))
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def test_invalid_fixture_fails(self):
        r = self.run_checker(path=FIXTURES / "changelog-invalid.md")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("1.35.0", r.stdout + r.stderr)

    def test_the_pack_changelog_passes(self):
        r = self.run_checker(path=CHANGELOG)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)


class CheckShWiringTest(unittest.TestCase):
    """AC17: check.sh runs the checker on CHANGELOG.md and on the invalid fixture as a must-fail self-test."""

    def test_check_sh_has_gate_and_must_fail_lines(self):
        text = CHECK_SH.read_text()
        self.assertTrue(re.search(r"(?m)^gate\b.*scripts/highlights_check\.py[^\n]*CHANGELOG\.md", text),
                         "scripts/check.sh has no gate line running scripts/highlights_check.py on CHANGELOG.md")
        self.assertTrue(re.search(r"(?m)^must_fail\b.*scripts/highlights_check\.py[^\n]*evals/fixtures/s8/changelog-invalid\.md",
                                  text),
                         "scripts/check.sh has no must_fail line for evals/fixtures/s8/changelog-invalid.md")


# =========================================================================
# R17: release.sh refusal
# =========================================================================


class ReleaseRefusalTest(unittest.TestCase):
    """AC17: release.sh refuses a 1.35.0 section without a valid block and changes nothing."""

    VERSION = "1.35.0"

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.copy = Path(self.tmp.name) / "repo"
        self.copy.mkdir()
        for name in (".claude-plugin", "agents", "skills"):
            shutil.copytree(REPO / name, self.copy / name)
        shutil.copytree(REPO / "scripts", self.copy / "scripts", ignore=shutil.ignore_patterns("data"))
        # Never run the real check.sh (minutes): a stub that passes.
        (self.copy / "scripts/check.sh").write_text("#!/bin/sh\nexit 0\n")
        manifest = json.loads((self.copy / ".claude-plugin/plugin.json").read_text())
        self.old_version = manifest["version"]
        self.assertNotEqual(self.old_version, self.VERSION)
        (self.copy / "CHANGELOG.md").write_text(changelog(OLD_SECTIONS))
        git = ["git", "-C", str(self.copy), "-c", "user.name=gate", "-c", "user.email=gate@example.invalid",
               "-c", "commit.gpgsign=false"]
        subprocess.run(git + ["init", "-q", "-b", "develop"], check=True, capture_output=True)
        subprocess.run(git + ["add", "-A"], check=True, capture_output=True)
        subprocess.run(git + ["commit", "-q", "-m", "base"], check=True, capture_output=True)

    def tearDown(self):
        self.tmp.cleanup()

    def snapshot(self) -> dict[str, bytes]:
        return {str(p.relative_to(self.copy)): p.read_bytes() for p in sorted(self.copy.rglob("*"))
                if p.is_file() and ".git" not in p.relative_to(self.copy).parts}

    def release(self, text: str) -> tuple[subprocess.CompletedProcess, dict[str, bytes], dict[str, bytes]]:
        (self.copy / "CHANGELOG.md").write_text(text)
        before = self.snapshot()
        r = subprocess.run(["bash", str(self.copy / "scripts/release.sh"), self.VERSION], cwd=self.copy,
                           capture_output=True, text=True, timeout=120)
        return r, before, self.snapshot()

    def test_refuses_each_invalid_block_and_changes_nothing(self):
        for name, block in INVALID_BLOCKS.items():
            with self.subTest(rule=name):
                r, before, after = self.release(changelog(section(self.VERSION, block, dated=False), OLD_SECTIONS))
                self.assertNotEqual(r.returncode, 0, f"release.sh accepted a section with: {name}")
                self.assertEqual(after, before, f"release.sh changed files while refusing ({name})")

    def test_refuses_a_version_with_no_section(self):
        r, before, after = self.release(changelog(OLD_SECTIONS))
        self.assertNotEqual(r.returncode, 0, "release.sh accepted a version with no changelog section")
        self.assertEqual(after, before, "release.sh changed files while refusing")

    def test_fixing_the_block_lets_the_release_through(self):
        r, before, after = self.release(changelog(section(self.VERSION, INVALID_BLOCKS["five lines"], dated=False),
                                                  OLD_SECTIONS))
        self.assertNotEqual(r.returncode, 0, "release.sh accepted five highlight lines")
        self.assertEqual(after, before)
        r, _, _ = self.release(changelog(section(self.VERSION, VALID_BLOCK, dated=False), OLD_SECTIONS))
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        manifest = json.loads((self.copy / ".claude-plugin/plugin.json").read_text())
        self.assertEqual(manifest["version"], self.VERSION)
        self.assertRegex((self.copy / "CHANGELOG.md").read_text(), rf"(?m)^## {re.escape(self.VERSION)} -- \d{{4}}-")


# =========================================================================
# R18: release workflow and install.sh
# =========================================================================


class SponsorshipFooterTest(unittest.TestCase):
    """AC18: the published release notes and the install.sh output end with the sponsorship line."""

    def test_workflow_appends_the_sponsorship_line_to_the_published_notes(self):
        text = WORKFLOW.read_text()
        create = text.find("gh release create")
        self.assertGreater(create, 0, "the workflow no longer runs gh release create")
        notes = re.search(r"--notes-file\s+(\S+)", text[create:])
        self.assertTrue(notes, "gh release create has no --notes-file")
        notes_file = notes.group(1)
        extract = text.find("CHANGELOG.md > " + notes_file)
        self.assertGreater(extract, 0, f"the CHANGELOG extraction into {notes_file} is gone")
        between = text[extract + len("CHANGELOG.md > " + notes_file):create]
        appends = [line for line in between.splitlines()
                   if ">> " + notes_file in line or ">>" + notes_file in line]
        self.assertTrue(appends, f"nothing is appended to {notes_file} between the extraction and the release")
        for s in SPONSORS:
            self.assertIn(s, between, f"{s} is not written to the notes before gh release create")

    def test_install_output_ends_with_the_sponsorship_line(self):
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp)
            (home / ".claude/skills").mkdir(parents=True)
            (home / ".claude/agents").mkdir(parents=True)
            env = {k: v for k, v in os.environ.items() if k != "CLAUDE_CONFIG_DIR"}
            env["HOME"] = str(home)
            r = subprocess.run(["bash", str(INSTALL)], env=env, capture_output=True, text=True, timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr)
        lines = [line for line in ANSI.sub("", r.stdout).splitlines() if line.strip()]
        self.assertTrue(lines, "install.sh printed nothing")
        for s in SPONSORS:
            self.assertIn(s, lines[-1], f"the last line of install.sh output does not hold {s}: {lines[-1]!r}")


if __name__ == "__main__":
    unittest.main()

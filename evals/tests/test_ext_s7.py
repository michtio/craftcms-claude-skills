"""Gate tests for extension-points slice S7 (R12, R13, R14; AC12, AC13, AC14): update notice, auto-update setting
and update routes.

R12: `scripts/update-check.sh` (POSIX sh, curl or nothing) runs as a second SessionStart command hook. When the
installed version is below the latest GitHub release it prints one JSON object naming both versions and the
update command; otherwise nothing. At most one request a day, a 3 second limit, silent on any failure, no user
or project data, and no request at all when an opt-out variable is set.

R13: `scripts/marketplace_autoupdate.py` writes `"autoUpdate": true` on the `craftcms-claude-skills` entry of
`extraKnownMarketplaces` in the user settings file, merging, after a backup, refusing a file that is not valid
JSON. `craft-project-setup` runs it only on a yes and otherwise ends its report with the `/plugin` steps.

R14: the README states every update route and its limits; `install.sh` prints how a manual install updates and
that it gets no update notice.

Contract fixed by these tests (the builder implements against it):

    sh scripts/update-check.sh
        - Installed version: the `version` of `${CLAUDE_PLUGIN_ROOT}/.claude-plugin/plugin.json` (the tests
          place the script at `<root>/scripts/update-check.sh`, so a path relative to the script resolves to
          the same manifest). Versions compare numerically (1.10.10 is above 1.10.2, 1.9.0 is below 1.10.2);
          a leading `v` on the release tag is ignored.
        - Release URL: `$CRAFTCMS_SKILLS_UPDATE_URL` when set (tests only), else the GitHub latest-release API
          for michtio/craftcms-claude-skills. The response is JSON with `tag_name`, e.g. {"tag_name": "v1.33.0"}.
        - Cache: under `$CLAUDE_PLUGIN_DATA`; a second run within a day makes no request.
        - Behind: stdout is exactly one JSON object
              {"systemMessage": ..., "hookSpecificOutput": {"hookEventName": "SessionStart",
                                                             "additionalContext": ...}}
          where both strings name the installed version, the latest version and
          `claude plugin update craftcms-claude-skills@craftcms-claude-skills`.
        - Equal or newer, unreachable, slower than 3 s, or a malformed response: no output on stdout or
          stderr, exit 0, done within about 5 s.
        - CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC, DISABLE_UPDATES or DISABLE_AUTOUPDATER set: no output,
          no request, exit 0.
        - The request carries no project path, user name or home path.
        - Writes nothing inside the plugin root.

    python3 scripts/marketplace_autoupdate.py
        - Settings file: `$CRAFTCMS_SKILLS_SETTINGS_FILE` when set (tests only), else ~/.claude/settings.json.
        - Missing file: created as
              {"extraKnownMarketplaces": {"craftcms-claude-skills": {
                  "source": {"source": "github", "repo": "michtio/craftcms-claude-skills"},
                  "autoUpdate": true}}}
        - Existing object: every other key kept; an existing entry's `source` kept (added when missing);
          `autoUpdate` set to true; the original bytes saved first to a backup beside the file whose name
          starts with the settings file name (e.g. settings.json.bak).
        - Invalid JSON or a top level that is not an object: non-zero exit, file byte-identical.
        - A second run is a no-op: exit 0 and the settings directory (names and bytes) unchanged.

The tests run with a minimal environment (PATH plus what each case sets), so an opt-out variable in the
caller's shell never decides a case.

    python3 -m unittest discover -s evals/tests -p 'test_ext_s7.py' -v
"""
from __future__ import annotations

import http.server
import json
import os
import re
import shutil
import socket
import subprocess
import tempfile
import threading
import time
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]

UPDATE_CHECK = REPO / "scripts/update-check.sh"
AUTOUPDATE = REPO / "scripts/marketplace_autoupdate.py"
HOOKS = REPO / "hooks/hooks.json"
MANIFEST = REPO / ".claude-plugin/plugin.json"
README = REPO / "README.md"
SETUP_SKILL = REPO / "skills/craft-project-setup/SKILL.md"
INSTALL = REPO / "install.sh"

URL_ENV = "CRAFTCMS_SKILLS_UPDATE_URL"
SETTINGS_ENV = "CRAFTCMS_SKILLS_SETTINGS_FILE"
OPT_OUTS = ("CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC", "DISABLE_UPDATES", "DISABLE_AUTOUPDATER")
UPDATE_COMMAND = "claude plugin update craftcms-claude-skills@craftcms-claude-skills"
MARKETPLACE = "craftcms-claude-skills"
GITHUB_SOURCE = {"source": "github", "repo": "michtio/craftcms-claude-skills"}

INSTALLED = "1.10.2"
CRAFT_VERSION_HOOK = {
    "type": "command",
    "command": "cd \"${CLAUDE_PROJECT_DIR:-.}\" 2>/dev/null; sh \"${CLAUDE_PLUGIN_ROOT}/scripts/craft-version.sh\"",
    "timeout": 10,
}
CRAFT_VERSION_MATCHER = "startup|resume|clear|compact"

# Unique markers: none of them may appear in the release request.
PROJECT_TOKEN = "proj-s7-private-marker"
USER_TOKEN = "s7user-private-marker"
HOME_TOKEN = "home-s7-private-marker"


# =========================================================================
# Stub release server
# =========================================================================


class StubRelease:
    """A local HTTP server standing in for the release URL; counts and records requests."""

    def __init__(self, body: bytes, delay: float = 0.0):
        stub = self
        self.body = body
        self.delay = delay
        self.requests: list[str] = []
        self.lock = threading.Lock()

        class Handler(http.server.BaseHTTPRequestHandler):
            def do_GET(self):  # noqa: N802
                self._record(b"")
                self._answer()

            def do_POST(self):  # noqa: N802
                length = int(self.headers.get("Content-Length") or 0)
                self._record(self.rfile.read(length) if length else b"")
                self._answer()

            def _record(self, payload: bytes):
                raw = self.requestline + "\n" + str(self.headers) + payload.decode("utf-8", "replace")
                with stub.lock:
                    stub.requests.append(raw)

            def _answer(self):
                if stub.delay:
                    time.sleep(stub.delay)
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


def release(tag: str) -> bytes:
    return json.dumps({"tag_name": tag, "name": tag, "draft": False, "prerelease": False}).encode()


def free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


# =========================================================================
# R12: update-check.sh
# =========================================================================


class UpdateCheckTest(unittest.TestCase):
    """AC12: the notice when behind, silence otherwise, one request a day, opt-outs, no user data."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        base = Path(self.tmp.name)
        self.root = base / "plugin-root"
        self.data = base / "plugin-data"
        self.project = base / PROJECT_TOKEN
        self.home = base / HOME_TOKEN
        for d in (self.data, self.project, self.home):
            d.mkdir()
        (self.root / ".claude-plugin").mkdir(parents=True)
        manifest = json.loads(MANIFEST.read_text())
        manifest["version"] = INSTALLED
        (self.root / ".claude-plugin/plugin.json").write_text(json.dumps(manifest, indent=2) + "\n")
        if UPDATE_CHECK.is_file():
            shutil.copytree(REPO / "scripts", self.root / "scripts", ignore=shutil.ignore_patterns("data"))
        self.root_snapshot = self._snapshot(self.root)

    def tearDown(self):
        self.tmp.cleanup()

    @staticmethod
    def _snapshot(path: Path) -> dict[str, bytes]:
        return {str(p.relative_to(path)): p.read_bytes() for p in sorted(path.rglob("*")) if p.is_file()}

    def run_check(self, url: str, extra: dict[str, str] | None = None) -> tuple[subprocess.CompletedProcess, float]:
        self.assertTrue(UPDATE_CHECK.is_file(), "scripts/update-check.sh is missing")
        env = {
            "PATH": os.environ.get("PATH", "/usr/bin:/bin"),
            "HOME": str(self.home),
            "USER": USER_TOKEN,
            "LOGNAME": USER_TOKEN,
            "CLAUDE_PLUGIN_ROOT": str(self.root),
            "CLAUDE_PLUGIN_DATA": str(self.data),
            "CLAUDE_PROJECT_DIR": str(self.project),
            URL_ENV: url,
        }
        env.update(extra or {})
        start = time.monotonic()
        result = subprocess.run(["sh", str(self.root / "scripts/update-check.sh")], cwd=self.project, env=env,
                                capture_output=True, text=True, timeout=30)
        return result, time.monotonic() - start

    def assert_silent(self, result: subprocess.CompletedProcess):
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, "", "expected no output on stdout")
        self.assertEqual(result.stderr, "", "expected no output on stderr")

    def test_behind_prints_one_json_object_with_both_versions_and_the_command(self):
        # 1.10.10 is above 1.10.2 numerically, below it as a string.
        with StubRelease(release("v1.10.10")) as stub:
            result, _ = self.run_check(stub.url)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(stub.count, 1, "expected exactly one request to the release URL")
        try:
            payload = json.loads(result.stdout)
        except json.JSONDecodeError as exc:
            self.fail(f"stdout is not one JSON object ({exc}): {result.stdout!r}")
        self.assertIsInstance(payload, dict)
        specific = payload.get("hookSpecificOutput")
        self.assertIsInstance(specific, dict, "hookSpecificOutput missing")
        self.assertEqual(specific.get("hookEventName"), "SessionStart")
        for key, text in (("systemMessage", payload.get("systemMessage")),
                          ("additionalContext", specific.get("additionalContext"))):
            self.assertIsInstance(text, str, f"{key} missing")
            self.assertIn(INSTALLED, text, f"{key} does not name the installed version")
            self.assertIn("1.10.10", text, f"{key} does not name the latest version")
            self.assertIn(UPDATE_COMMAND, text, f"{key} does not name the update command")

    def test_equal_version_prints_nothing(self):
        with StubRelease(release(f"v{INSTALLED}")) as stub:
            result, _ = self.run_check(stub.url)
        self.assert_silent(result)
        self.assertEqual(stub.count, 1, "the check should have asked the release URL")

    def test_newer_installed_version_prints_nothing(self):
        # 1.9.0 is below 1.10.2 numerically, above it as a string.
        with StubRelease(release("v1.9.0")) as stub:
            result, _ = self.run_check(stub.url)
        self.assert_silent(result)
        self.assertEqual(stub.count, 1, "the check should have asked the release URL")

    def test_second_run_within_a_day_makes_no_request(self):
        with StubRelease(release("v1.10.10")) as stub:
            first, _ = self.run_check(stub.url)
            self.assertEqual(first.returncode, 0, first.stderr)
            self.assertEqual(stub.count, 1, "the first run should ask the release URL once")
            second, _ = self.run_check(stub.url)
        self.assertEqual(second.returncode, 0, second.stderr)
        self.assertEqual(stub.count, 1, "a second run within a day made a request")
        self.assertTrue(any(self.data.rglob("*")), "nothing cached under CLAUDE_PLUGIN_DATA")

    def test_unreachable_server_exits_zero_silently(self):
        result, elapsed = self.run_check(f"http://127.0.0.1:{free_port()}/releases/latest")
        self.assert_silent(result)
        self.assertLess(elapsed, 5.5)

    def test_slow_server_times_out_silently_within_about_five_seconds(self):
        with StubRelease(release("v1.10.10"), delay=10) as stub:
            result, elapsed = self.run_check(stub.url)
        self.assert_silent(result)
        self.assertLess(elapsed, 5.5, f"the check took {elapsed:.1f} s against a server slower than 3 s")

    def test_malformed_response_exits_zero_silently(self):
        with StubRelease(b"<html>rate limited</html>") as stub:
            result, _ = self.run_check(stub.url)
        self.assert_silent(result)

    def test_each_opt_out_variable_prints_nothing_and_makes_no_request(self):
        for name in OPT_OUTS:
            with self.subTest(variable=name):
                shutil.rmtree(self.data)
                self.data.mkdir()
                with StubRelease(release("v1.10.10")) as stub:
                    result, _ = self.run_check(stub.url, {name: "1"})
                self.assert_silent(result)
                self.assertEqual(stub.count, 0, f"{name}=1 still made a request")

    def test_request_carries_no_project_path_or_user_data(self):
        with StubRelease(release("v1.10.10")) as stub:
            result, _ = self.run_check(stub.url)
            requests = list(stub.requests)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(len(requests), 1)
        raw = requests[0]
        self.assertTrue(raw.startswith("GET "), f"expected a plain GET: {raw.splitlines()[0]}")
        for token in (PROJECT_TOKEN, USER_TOKEN, HOME_TOKEN, str(self.project), str(self.home)):
            self.assertNotIn(token, raw, f"the request carries {token!r}")

    def test_writes_nothing_inside_the_plugin_root(self):
        with StubRelease(release("v1.10.10")) as stub:
            result, _ = self.run_check(stub.url)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self._snapshot(self.root), self.root_snapshot, "the check wrote into the plugin root")


# =========================================================================
# R12: hooks/hooks.json
# =========================================================================


class HooksTest(unittest.TestCase):
    """The update check is a second SessionStart command hook; the Craft version hook is unchanged."""

    def setUp(self):
        self.groups = json.loads(HOOKS.read_text())["hooks"]["SessionStart"]
        self.hooks = [(g, h) for g in self.groups for h in g.get("hooks", [])]

    def test_second_session_start_hook_runs_update_check_and_craft_version_hook_is_unchanged(self):
        # 1.36.0 added a third: the pack-learnings reminder (scripts/learnings_hook.py remind).
        others = [h for _, h in self.hooks if "learnings_hook.py" not in h.get("command", "")]
        self.assertEqual(len(others), 2, "expected two SessionStart hooks besides the learnings reminder: craft-version and update-check")
        found = [h for _, h in self.hooks if "update-check.sh" in h.get("command", "")]
        self.assertEqual(len(found), 1, "no SessionStart hook runs scripts/update-check.sh")
        hook = found[0]
        self.assertEqual(hook.get("type"), "command")
        self.assertIn("${CLAUDE_PLUGIN_ROOT}/scripts/update-check.sh", hook["command"])
        craft = [(g, h) for g, h in self.hooks if "craft-version.sh" in h.get("command", "")]
        self.assertEqual(len(craft), 1, "expected exactly one craft-version hook")
        self.assertEqual(craft[0][0].get("matcher"), CRAFT_VERSION_MATCHER)
        self.assertEqual(craft[0][1], CRAFT_VERSION_HOOK, "the craft-version hook changed")
        self.assertTrue(UPDATE_CHECK.is_file(), "the hook names a script that does not exist")


# =========================================================================
# R13: marketplace_autoupdate.py
# =========================================================================


class MarketplaceAutoUpdateTest(unittest.TestCase):
    """AC13: merge `autoUpdate: true` into the user settings file, with a backup, refusing a broken file."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        base = Path(self.tmp.name)
        self.home = base / "home"
        self.dir = self.home / ".claude"
        self.dir.mkdir(parents=True)
        self.settings = self.dir / "settings.json"

    def tearDown(self):
        self.tmp.cleanup()

    def run_script(self) -> subprocess.CompletedProcess:
        self.assertTrue(AUTOUPDATE.is_file(), "scripts/marketplace_autoupdate.py is missing")
        env = {"PATH": os.environ.get("PATH", "/usr/bin:/bin"), "HOME": str(self.home),
               SETTINGS_ENV: str(self.settings)}
        return subprocess.run(["python3", str(AUTOUPDATE)], env=env, capture_output=True, text=True, timeout=30)

    def snapshot(self) -> dict[str, bytes]:
        return {p.name: p.read_bytes() for p in sorted(self.dir.iterdir()) if p.is_file()}

    def test_missing_file_is_created_with_the_entry(self):
        result = self.run_script()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue(self.settings.is_file(), "settings file not created")
        self.assertEqual(json.loads(self.settings.read_text()), {
            "extraKnownMarketplaces": {MARKETPLACE: {"source": GITHUB_SOURCE, "autoUpdate": True}},
        })

    def test_existing_file_keeps_other_keys_and_the_entry_source_and_leaves_a_backup(self):
        original = {
            "permissions": {"allow": ["Bash(ls:*)"], "deny": []},
            "hooks": {"Stop": [{"hooks": [{"type": "command", "command": "true"}]}]},
            "model": "custom",
            "extraKnownMarketplaces": {
                "other-market": {"source": {"source": "github", "repo": "acme/other"}, "autoUpdate": False},
                MARKETPLACE: {"source": {"source": "directory", "path": "/opt/local-copy"}, "autoUpdate": False},
            },
        }
        raw = (json.dumps(original, indent=4) + "\n").encode()
        self.settings.write_bytes(raw)
        result = self.run_script()
        self.assertEqual(result.returncode, 0, result.stderr)
        expected = json.loads(raw)
        expected["extraKnownMarketplaces"][MARKETPLACE]["autoUpdate"] = True
        self.assertEqual(json.loads(self.settings.read_text()), expected)
        backups = [p for p in self.dir.iterdir()
                   if p.is_file() and p.name != "settings.json" and p.name.startswith("settings.json")]
        self.assertTrue(any(p.read_bytes() == raw for p in backups),
                        "no backup beside the settings file holds the original bytes")

    def test_existing_file_without_the_entry_gets_the_github_source(self):
        original = {"theme": "dark", "extraKnownMarketplaces": {"other-market": {"source": {"source": "github",
                                                                                            "repo": "acme/other"}}}}
        self.settings.write_text(json.dumps(original))
        result = self.run_script()
        self.assertEqual(result.returncode, 0, result.stderr)
        expected = json.loads(json.dumps(original))
        expected["extraKnownMarketplaces"][MARKETPLACE] = {"source": GITHUB_SOURCE, "autoUpdate": True}
        self.assertEqual(json.loads(self.settings.read_text()), expected)

    def test_invalid_json_exits_non_zero_and_leaves_the_file_byte_identical(self):
        raw = b'{"permissions": {"allow": [}, // broken\n'
        self.settings.write_bytes(raw)
        result = self.run_script()
        self.assertNotEqual(result.returncode, 0, "invalid JSON was accepted")
        self.assertEqual(self.settings.read_bytes(), raw)

    def test_non_object_top_level_exits_non_zero_and_leaves_the_file_byte_identical(self):
        raw = b'["not", "an", "object"]\n'
        self.settings.write_bytes(raw)
        result = self.run_script()
        self.assertNotEqual(result.returncode, 0, "a top level that is not an object was accepted")
        self.assertEqual(self.settings.read_bytes(), raw)

    def test_second_run_changes_nothing(self):
        self.settings.write_text(json.dumps({"theme": "dark"}, indent=2) + "\n")
        first = self.run_script()
        self.assertEqual(first.returncode, 0, first.stderr)
        after_first = self.snapshot()
        second = self.run_script()
        self.assertEqual(second.returncode, 0, second.stderr)
        self.assertEqual(self.snapshot(), after_first, "the second run changed the settings directory")


# =========================================================================
# R13: craft-project-setup wording
# =========================================================================


def setup_text() -> str:
    """SKILL.md plus every reference file it links."""
    text = SETUP_SKILL.read_text()
    parts = [text]
    for name in sorted(set(re.findall(r"references/[\w.-]+\.md", text))):
        path = SETUP_SKILL.parent / name
        if path.is_file():
            parts.append(path.read_text())
    return "\n\n".join(parts)


def paragraphs(text: str) -> list[str]:
    return [p for p in re.split(r"\n\s*\n", text) if p.strip()]


class SetupSkillTest(unittest.TestCase):
    """AC13: the setup skill asks, writes only on a yes, and otherwise gives the `/plugin` steps."""

    def setUp(self):
        self.text = setup_text()
        self.paras = paragraphs(self.text)

    def test_asks_the_auto_update_question(self):
        asks = [p for p in self.paras if re.search(r"auto-?update", p, re.I) and re.search(r"\bask", p, re.I)]
        self.assertTrue(asks, "no paragraph asks whether to turn on auto-update")
        self.assertTrue(any(re.search(r"plugin install", p, re.I) for p in asks),
                        "the auto-update question is not tied to a plugin install")

    def test_runs_the_script_only_on_a_yes(self):
        runs = [p for p in self.paras if "marketplace_autoupdate.py" in p]
        self.assertTrue(runs, "the setup skill never names scripts/marketplace_autoupdate.py")
        yes_only = re.compile(r"only (on|after|with) (a|an explicit|the user's) yes|without (a|an explicit|that|the "
                              r"user's) yes|never without", re.I)
        self.assertTrue(any(yes_only.search(p) for p in runs),
                        "the paragraph that runs the script does not say it runs only on a yes")
        self.assertIn("~/.claude/settings.json", self.text)

    def test_falls_back_to_the_plugin_marketplaces_steps(self):
        fallback = [p for p in self.paras if re.search(r"/plugin\b[^\n]{0,40}Marketplaces", p)]
        self.assertTrue(fallback, "no `/plugin` > Marketplaces steps")
        joined = "\n".join(fallback).lower()
        self.assertIn("manual", joined, "the fallback does not cover a manual install")
        self.assertRegex(joined, r"\bno\b", "the fallback does not cover a no")


# =========================================================================
# R14: README and install.sh
# =========================================================================


def readme_section(title: str) -> str:
    lines = README.read_text().splitlines()
    for i, line in enumerate(lines):
        m = re.match(r"(#+)\s+(.*)", line)
        if m and m.group(2).strip().lower() == title.lower():
            level = len(m.group(1))
            body = []
            for nxt in lines[i + 1:]:
                n = re.match(r"(#+)\s", nxt)
                if n and len(n.group(1)) <= level:
                    break
                body.append(nxt)
            return "\n".join(body)
    return ""


def blocks(text: str) -> list[str]:
    """Paragraphs, with each list item or table row as its own block."""
    out = []
    for para in paragraphs(text):
        current: list[str] = []
        for line in para.splitlines():
            if re.match(r"\s*([-*|]|\d+\.)\s", line) and current:
                out.append("\n".join(current))
                current = []
            current.append(line)
        if current:
            out.append("\n".join(current))
    return out


class ReadmeTest(unittest.TestCase):
    """AC14: each install route names how it updates and what it lacks."""

    def setUp(self):
        self.section = readme_section("Staying up to date")
        self.blocks = blocks(self.section)

    def test_section_exists(self):
        self.assertTrue(self.section.strip(), "README has no 'Staying up to date' section")

    def test_plugin_route(self):
        self.assertIn(UPDATE_COMMAND, self.section)
        self.assertRegex(self.section, re.compile(r"auto-?update", re.I))
        self.assertRegex(self.section, re.compile(r"notice", re.I))

    def test_manual_clone_route(self):
        found = [b for b in self.blocks if "git pull" in b]
        self.assertTrue(found, "the manual clone route does not name `git pull`")
        self.assertTrue(any(re.search(r"notice", b, re.I) and re.search(r"hook", b, re.I) for b in found),
                        "the manual clone route does not say it gets no notice unless the hook is added")

    def test_npx_skills_route(self):
        found = [b for b in self.blocks if "npx skills" in b]
        self.assertTrue(found, "the `npx skills` route is missing")
        self.assertTrue(any(re.search(r"\bno\b[^.\n]*hook", b, re.I) and re.search(r"notice", b, re.I)
                            for b in found),
                        "the `npx skills` route does not say it has no hooks and no notice")


class InstallMessageTest(unittest.TestCase):
    """AC14: install.sh says how a manual install updates and that it gets no update notice."""

    def test_install_prints_update_route_and_no_notice(self):
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp)
            (home / ".claude/skills").mkdir(parents=True)
            (home / ".claude/agents").mkdir(parents=True)
            r = subprocess.run(["bash", str(INSTALL)], env={**{k: v for k, v in os.environ.items() if k != "CLAUDE_CONFIG_DIR"}, "HOME": str(home)},
                               capture_output=True, text=True, timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr)
        out = re.sub(r"\x1b\[[0-9;]*m", "", r.stdout)
        self.assertTrue("git pull" in out, "install.sh does not say how a manual install is updated (git pull)")
        self.assertRegex(out, re.compile(r"\bno\b[^\n]*update notice|\bnot\b[^\n]*update notice", re.I),
                         "install.sh does not say a manual install gets no update notice")


if __name__ == "__main__":
    unittest.main()

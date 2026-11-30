"""Gate tests for extension-points slice S6 (R10, R11; AC10, AC11): trusted builders and the command check.

R11: `scripts/builders_check.py` skips, before the yes, any builder whose name is not
^[A-Za-z0-9._-]{1,64}$, whose command is empty or holds a character that can hide what it runs, whose
timeout is not a number above 0, or whose name an earlier builder already has. Each skipped builder is
named with its reason.

R10: `scripts/builder_trust.py` keeps a confirmed builder in a trust file outside every repository, keyed on
the project (real path of its git top-level plus its origin URL without credentials) and the builder's exact
name, command and timeout. A trusted builder runs without asking, also in a non-interactive run; any change
asks again. The key is taken in the real project, never in the throwaway clone `scripts/make_clone.py`
makes. This file holds the command check, the core trust contract, the release case and the wording pins;
`test_ext_s6_resolution.py` holds how a command is resolved and refused.

Contract (Python 3.9+, standard library only, the same protocol as the sister pack so one team tool serves
both):

    builders_check.py --profile <p> --root <r> --out <f>
        prints `<name>: <command> (timeout <n> min)` per usable builder (timeout default 30), and
        `Skipped: builders.<i> (invalid <field>...)` or `Skipped: builders.<i> (duplicate name <name>)`;
        writes {"project_root": <r>, "builders": [...]}; exit 0, 1 with no usable builder, 2 for a
        broken profile or call.
    builder_trust.py check  --builders <file> --out <file> [--unattended]
    builder_trust.py add    --builders <file> --name <name>
    builder_trust.py list   --root <project-root>
    builder_trust.py remove --root <project-root> --name <name>

- The trust file is `$CRAFTCMS_CLAUDE_SKILLS_TRUST_FILE` when set, else
  `$XDG_CONFIG_HOME/craftcms-claude-skills/trusted-builders.json` when XDG_CONFIG_HOME is set, else
  `~/.config/craftcms-claude-skills/trusted-builders.json`. `add` creates it with mode 0600.
- A trust file inside the project, inside any git work tree, writable by group or others, owned by another
  user, or not valid is ignored: nothing in it is trusted.
- `check` prints per builder, in order: `<name>: <command> (timeout <n> min) (trusted)`, the plain line,
  or with --unattended `Skipped: <name> (not confirmed)`; --out holds the trusted builders only. Exit 0;
  exit 2 for a usage error or an unreadable --builders file.
- `add` prints `Trusted: <name>`, exit 0; exit 2 and the trust file untouched otherwise.
- `list` prints `<name>: <command> (timeout <n> min)` per entry of this repository; `remove` prints
  `Removed: <name>`, exit 0, exit 1 when there is none.

    python3 -m unittest discover -s evals/tests -p 'test_ext_s6*.py' -v
"""
from __future__ import annotations

import json
import os
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "evals"))

from behavior_check import score  # noqa: E402

CHECK = REPO / "scripts/builders_check.py"
TRUST = REPO / "scripts/builder_trust.py"
RUNNER = REPO / "scripts/run_builder.py"
MAKE_CLONE = REPO / "scripts/make_clone.py"
CHECK_SH = REPO / "scripts/check.sh"
SKILL = REPO / "skills/craft-gated-build/SKILL.md"
ISOLATION = REPO / "skills/craft-gated-build/references/outside-builder-isolation.md"
BUILDERS_DOC = REPO / "docs/outside-builders.md"
PROFILE_DOC = REPO / "docs/profile.md"
AGENTS = REPO / "evals/behavior-sets/agents.json"
SAMPLES = REPO / "evals/fixtures/release-samples"

TRUST_ENV = "CRAFTCMS_CLAUDE_SKILLS_TRUST_FILE"
HOME_TRUST = ".config/craftcms-claude-skills/trusted-builders.json"
XDG_TRUST = "craftcms-claude-skills/trusted-builders.json"
ORIGIN = "https://example.com/acme/site.git"
LOCAL = {"name": "local", "command": "touch RAN-local.txt"}
TEAM = {"name": "team", "command": "touch RAN-team.txt"}
# Stand-ins first on PATH, outside every repository, so the host's tools never decide a case.
STUB_TOOLS = ("php", "node", "python3", "ruby", "perl", "make", "just", "composer", "npm", "npx", "pnpm",
              "yarn", "ddev")
STUB = "#!/bin/sh\nexit 0\n"


def git(root: Path, *args: str) -> subprocess.CompletedProcess:
    """git with a fixed identity, no signing and no inherited repository variables; fails loudly."""
    env = {k: v for k, v in os.environ.items() if k not in ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE")}
    proc = subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.com", "-c", "commit.gpgsign=false",
                           *args], cwd=root, capture_output=True, text=True, env=env, timeout=60)
    if proc.returncode != 0:
        raise AssertionError(f"git {' '.join(args)} failed: {proc.stderr}")
    return proc


def has_line(text: str, *patterns: str) -> bool:
    """A rule counts only when one line (one paragraph or bullet) carries every pattern."""
    return any(all(re.search(p, line, re.I) for p in patterns) for line in text.splitlines() if line.strip())


def assert_line(test: unittest.TestCase, text: str, *patterns: str, label: str) -> None:
    test.assertTrue(has_line(text, *patterns), f"no single line states: {label} (patterns {patterns})")


def read_new(test: unittest.TestCase, path: Path) -> str:
    test.assertTrue(path.is_file(), f"{path.relative_to(REPO)} is missing")
    return path.read_text(encoding="utf-8")


def line(name: str, command: str, timeout: str = "30") -> str:
    return f"{name}: {command} (timeout {timeout} min)"


# The command check (R11, AC11)
# =============================================================================

def run_check(tmp: Path, profile) -> subprocess.CompletedProcess:
    path = tmp / "skills-profile.json"
    path.write_text(profile if isinstance(profile, str) else json.dumps(profile), encoding="utf-8")
    return subprocess.run([sys.executable, str(CHECK), "--profile", str(path), "--root", str(tmp),
                           "--out", str(tmp / "builders.json")], cwd=tmp, capture_output=True, text=True, timeout=30)


def written(tmp: Path) -> dict:
    return json.loads((tmp / "builders.json").read_text(encoding="utf-8"))


class CheckTest(unittest.TestCase):
    def setUp(self):
        self.assertTrue(CHECK.is_file(), "scripts/builders_check.py is missing")


class ValidBuilders(CheckTest):
    """R11: each usable builder is printed as the user confirms it and written for the runner."""

    def test_valid_builders_are_printed_for_confirmation_and_written_in_order(self):
        with tempfile.TemporaryDirectory() as raw:
            tmp = Path(raw).resolve()
            proc = run_check(tmp, {"version": 1, "builders": [
                {"name": "local", "command": "run-local-builder --quiet", "timeout_minutes": 30},
                {"name": "team.v2", "command": "./bin/team 'a b'"},
                {"name": "fast", "command": "./bin/fast", "timeout_minutes": 2.5},
            ]})
            self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
            self.assertEqual(proc.stdout.splitlines(), [
                "local: run-local-builder --quiet (timeout 30 min)",
                "team.v2: ./bin/team 'a b' (timeout 30 min)",
                "fast: ./bin/fast (timeout 2.5 min)",
            ])
            data = written(tmp)
            self.assertEqual(data["project_root"], str(tmp))
            self.assertEqual([b["name"] for b in data["builders"]], ["local", "team.v2", "fast"])
            self.assertEqual(data["builders"][1], {"name": "team.v2", "command": "./bin/team 'a b'", "timeout_minutes": 30})


class UnsafeBuilders(CheckTest):
    """R11, AC11: a bad builder is skipped with a reason, by its position, never printed for the yes or written."""

    def test_each_unusable_builder_is_skipped_by_position_with_its_reason(self):
        cases = {
            "name with a command substitution": ({"name": "x$(touch PWNED)", "command": "true"}, "name"),
            "name with a space": ({"name": "a b", "command": "true"}, "name"),
            "name with a trailing newline": ({"name": "local-ai\n", "command": "true"}, "name"),
            "name with a single quote": ({"name": "a'b", "command": "true"}, "name"),
            "name too long": ({"name": "a" * 65, "command": "true"}, "name"),
            "name not a string": ({"name": 7, "command": "true"}, "name"),
            "missing command": ({"name": "a"}, "command"),
            "empty command": ({"name": "a", "command": ""}, "command"),
            "command with a newline": ({"name": "a", "command": "true\nrm -rf ~"}, "command"),
            "command with an escape": ({"name": "a", "command": "true\x1b[2K"}, "command"),
            "command with a right-to-left override U+202E": ({"name": "a", "command": "true ‮ x"}, "command"),
            "command with U+200B": ({"name": "a", "command": "true ​ x"}, "command"),
            "command with U+2028": ({"name": "a", "command": "true   x"}, "command"),
            "command with U+2029": ({"name": "a", "command": "true   x"}, "command"),
            "command with U+FEFF": ({"name": "a", "command": "true ﻿ x"}, "command"),
            "command with a private-use character": ({"name": "a", "command": "true  x"}, "command"),
            "command with an unassigned character": ({"name": "a", "command": "true ͸ x"}, "command"),
            "timeout zero": ({"name": "a", "command": "true", "timeout_minutes": 0}, "timeout_minutes"),
            "timeout negative": ({"name": "a", "command": "true", "timeout_minutes": -1}, "timeout_minutes"),
            "timeout a string": ({"name": "a", "command": "true", "timeout_minutes": "5"}, "timeout_minutes"),
            "timeout a boolean": ({"name": "a", "command": "true", "timeout_minutes": True}, "timeout_minutes"),
            "timeout with a command": ({"name": "a", "command": "true", "timeout_minutes": "1; touch PWNED"}, "timeout_minutes"),
            "not an object": ("local", "object"),
        }
        for label, (builder, field) in cases.items():
            with self.subTest(case=label), tempfile.TemporaryDirectory() as raw:
                tmp = Path(raw)
                proc = run_check(tmp, {"version": 1, "builders": [builder, {"name": "ok", "command": "true"}]})
                out = proc.stdout + proc.stderr
                self.assertEqual(proc.returncode, 0, out)
                self.assertIn(f"Skipped: builders.0 (invalid {field}", proc.stdout)
                self.assertIn("ok: true (timeout 30 min)", proc.stdout)
                self.assertEqual([l for l in proc.stdout.splitlines() if not l.startswith("Skipped:")],
                                 ["ok: true (timeout 30 min)"], "only the good builder is printed for the yes")
                self.assertNotIn("PWNED", proc.stdout.replace("Skipped: builders.0", ""))
                self.assertEqual([b["name"] for b in written(tmp)["builders"]], ["ok"])
                self.assertFalse((tmp / "PWNED").exists())

    def test_a_surrogate_in_the_command_is_skipped(self):
        with tempfile.TemporaryDirectory() as raw:
            tmp = Path(raw)
            proc = run_check(tmp, '{"version": 1, "builders": [{"name": "a", "command": "true \\ud800 x"},'
                                  ' {"name": "ok", "command": "true"}]}')
            self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
            self.assertIn("Skipped: builders.0 (invalid command", proc.stdout)
            self.assertEqual([b["name"] for b in written(tmp)["builders"]], ["ok"])

    def test_a_duplicate_name_is_skipped(self):
        with tempfile.TemporaryDirectory() as raw:
            tmp = Path(raw)
            proc = run_check(tmp, {"version": 1, "builders": [{"name": "a", "command": "one"}, {"name": "a", "command": "two"}]})
            self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
            self.assertIn("Skipped: builders.1 (duplicate name a)", proc.stdout)
            self.assertNotIn("a: two", proc.stdout)
            self.assertEqual(written(tmp)["builders"], [{"name": "a", "command": "one", "timeout_minutes": 30}])

    def test_an_infinite_or_huge_timeout_is_skipped_not_a_crash(self):
        for label, raw_timeout in (("Infinity", "Infinity"), ("huge integer", "1" + "0" * 400)):
            with self.subTest(timeout=label), tempfile.TemporaryDirectory() as raw:
                tmp = Path(raw)
                proc = run_check(tmp, '{"version": 1, "builders": [{"name": "local", "command": "true", '
                                      '"timeout_minutes": %s}]}' % raw_timeout)
                self.assertEqual(proc.returncode, 1, proc.stdout + proc.stderr)
                self.assertIn("Skipped: builders.0 (invalid timeout_minutes", proc.stdout)


class Outcomes(CheckTest):
    """No usable builder exits 1 (the gated build falls back); a broken profile or call exits 2."""

    def test_no_usable_builder_exits_1(self):
        for label, profile in {"no builders key": {"version": 1}, "empty list": {"version": 1, "builders": []},
                               "only invalid": {"version": 1, "builders": [{"name": "a b", "command": "x"}]}}.items():
            with self.subTest(case=label), tempfile.TemporaryDirectory() as raw:
                tmp = Path(raw)
                proc = run_check(tmp, profile)
                self.assertEqual(proc.returncode, 1, proc.stdout + proc.stderr)
                self.assertEqual(written(tmp)["builders"], [])

    def test_a_broken_profile_or_call_exits_2(self):
        for label, profile in {"not json": "{", "not an object": "[]", "builders not a list": {"builders": {}}}.items():
            with self.subTest(case=label), tempfile.TemporaryDirectory() as raw:
                proc = run_check(Path(raw), profile)
                self.assertEqual(proc.returncode, 2, proc.stdout + proc.stderr)
        with tempfile.TemporaryDirectory() as raw:
            proc = subprocess.run([sys.executable, str(CHECK)], cwd=raw, capture_output=True, text=True, timeout=30)
            self.assertEqual(proc.returncode, 2, proc.stdout + proc.stderr)


# The trust file (R10, AC10)
# =============================================================================

class Sandbox:
    """A throwaway HOME, a work folder, stub tools and a git project with an origin, all outside this repository."""

    def __init__(self, tmp: Path):
        self.tmp = tmp
        self.home = tmp / "home"
        self.home.mkdir()
        self.work = tmp / "work"
        self.work.mkdir()
        self.stubs = tmp / "stub-bin"
        self.stubs.mkdir()
        for name in STUB_TOOLS:
            (self.stubs / name).write_text(STUB, encoding="utf-8")
            (self.stubs / name).chmod(0o755)
        self.trust_file = tmp / "machine" / "trusted-builders.json"
        self.repo = self.clone("app")

    def clone(self, name: str, origin: str = ORIGIN) -> Path:
        root = self.tmp / name
        root.mkdir()
        git(root, "init", "-q")
        git(root, "remote", "add", "origin", origin)
        return root

    def env(self, trust: Path | None | str = "default-test-file", xdg: Path | None = None, home: Path | None = None) -> dict:
        env = {k: v for k, v in os.environ.items()
               if k not in ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE", "GIT_OPTIONAL_LOCKS", TRUST_ENV, "XDG_CONFIG_HOME")}
        env["HOME"] = str(home or self.home)
        env["PATH"] = f"{self.stubs}{os.pathsep}{env.get('PATH', '')}"
        if trust == "default-test-file":
            env[TRUST_ENV] = str(self.trust_file)
        elif trust is not None:
            env[TRUST_ENV] = str(trust)
        if xdg is not None:
            env["XDG_CONFIG_HOME"] = str(xdg)
        return env

    def builders(self, *builders: dict, root: Path | None = None, out: str = "builders.json") -> Path:
        """The profile written to the project, checked by builders_check.py: the file the gated build makes."""
        root = root or self.repo
        (root / ".ai").mkdir(exist_ok=True)
        (root / ".ai/skills-profile.json").write_text(json.dumps({"version": 1, "builders": list(builders)}), encoding="utf-8")
        path = self.work / out
        proc = subprocess.run([sys.executable, str(CHECK), "--profile", str(root / ".ai/skills-profile.json"),
                               "--root", str(root), "--out", str(path)], capture_output=True, text=True, timeout=30)
        assert proc.returncode == 0, proc.stdout + proc.stderr
        return path

    def trust(self, *args: str, env: dict | None = None) -> subprocess.CompletedProcess:
        return subprocess.run([sys.executable, str(TRUST), *args], capture_output=True, text=True, timeout=30,
                              env=env if env is not None else self.env(), cwd=self.tmp, stdin=subprocess.DEVNULL)

    def add(self, builders: Path, name: str, env: dict | None = None) -> subprocess.CompletedProcess:
        return self.trust("add", "--builders", str(builders), "--name", name, env=env)

    def check(self, builders: Path, unattended: bool = False, env: dict | None = None) -> tuple:
        out = self.work / "run.json"
        if out.exists():
            out.unlink()
        args = ["check", "--builders", str(builders), "--out", str(out)] + (["--unattended"] if unattended else [])
        proc = self.trust(*args, env=env)
        names = [b["name"] for b in json.loads(out.read_text(encoding="utf-8"))["builders"]] if out.is_file() else None
        return proc, names


class TrustTest(unittest.TestCase):
    def setUp(self):
        self.assertTrue(CHECK.is_file(), "scripts/builders_check.py is missing")
        self.assertTrue(TRUST.is_file(), "scripts/builder_trust.py is missing")
        self._tmp = tempfile.TemporaryDirectory()
        self.box = Sandbox(Path(self._tmp.name).resolve())

    def tearDown(self):
        self._tmp.cleanup()

    def assert_untrusted(self, builders: Path, name: str = "local", env: dict | None = None) -> None:
        proc, names = self.box.check(builders, unattended=True, env=env)
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertIn(f"Skipped: {name} (not confirmed)", proc.stdout.splitlines())
        self.assertNotIn("(trusted)", proc.stdout)
        self.assertEqual(names, [])


class Confirming(TrustTest):
    """R10: a builder confirmed once is trusted on the next run, and the printed list marks it."""

    def test_an_unconfirmed_builder_is_printed_unmarked_and_not_written_for_the_runner(self):
        builders = self.box.builders(LOCAL)
        proc, names = self.box.check(builders)
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertEqual(proc.stdout.splitlines(), ["local: touch RAN-local.txt (timeout 30 min)"])
        self.assertEqual(names, [])
        run = json.loads((self.box.work / "run.json").read_text(encoding="utf-8"))
        self.assertEqual(run["project_root"], str(self.box.repo))

    def test_a_confirmed_builder_is_marked_trusted_on_the_next_run(self):
        builders = self.box.builders(LOCAL)
        proc = self.box.add(builders, "local")
        self.assertEqual((proc.returncode, proc.stdout.strip()), (0, "Trusted: local"), proc.stderr)
        proc, names = self.box.check(self.box.builders(LOCAL, out="later.json"))
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertEqual(proc.stdout.splitlines(), ["local: touch RAN-local.txt (timeout 30 min) (trusted)"])
        self.assertEqual(names, ["local"])

    def test_adding_twice_keeps_one_entry(self):
        builders = self.box.builders(LOCAL)
        self.box.add(builders, "local")
        self.assertEqual(self.box.add(builders, "local").returncode, 0)
        proc = self.box.trust("list", "--root", str(self.box.repo))
        self.assertEqual(proc.stdout.splitlines(), ["local: touch RAN-local.txt (timeout 30 min)"])

    def test_a_name_not_in_the_checked_builders_is_refused_and_nothing_is_written(self):
        builders = self.box.builders(LOCAL)
        proc = self.box.add(builders, "team")
        self.assertEqual(proc.returncode, 2, proc.stdout + proc.stderr)
        self.assertFalse(self.box.trust_file.exists())


class Unattended(TrustTest):
    """R10, AC10: a non-interactive run runs a trusted builder without asking and skips every other one."""

    def test_a_trusted_builder_runs_and_an_untrusted_one_is_skipped_and_cannot_run(self):
        self.box.add(self.box.builders(LOCAL), "local")
        builders = self.box.builders(LOCAL, TEAM, out="later.json")
        proc, names = self.box.check(builders, unattended=True)
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertEqual(proc.stdout.splitlines(),
                         ["local: touch RAN-local.txt (timeout 30 min) (trusted)", "Skipped: team (not confirmed)"])
        self.assertEqual(names, ["local"])
        run = json.loads((self.box.work / "run.json").read_text(encoding="utf-8"))
        self.assertEqual(run["project_root"], str(self.box.repo))
        self.assertEqual(run["builders"], [{**LOCAL, "timeout_minutes": 30}], "only the trusted builder is runnable")
        brief, handback = self.box.work / "brief.md", self.box.work / "handback.md"
        brief.write_text("# Brief\n", encoding="utf-8")
        entry = run["builders"][0]
        ran = subprocess.run([sys.executable, str(RUNNER), "--cwd", run["project_root"], "--timeout-minutes",
                              str(entry["timeout_minutes"]), "--command", entry["command"], str(brief), str(handback)],
                             capture_output=True, text=True, timeout=60, stdin=subprocess.DEVNULL)
        self.assertEqual(ran.returncode, 0, ran.stdout + ran.stderr)
        self.assertTrue((self.box.repo / "RAN-local.txt").is_file())
        self.assertFalse((self.box.repo / "RAN-team.txt").exists())


class ChangesAskAgain(TrustTest):
    """R10, AC10: one character changed, a changed timeout, a renamed or a new builder asks again."""

    def test_any_change_to_the_builder_asks_again(self):
        changes = {
            "one character in the command": ({**LOCAL, "command": "touch RAN-local.txT"}, "local"),
            "a trailing space in the command": ({**LOCAL, "command": LOCAL["command"] + " "}, "local"),
            "a changed timeout": ({**LOCAL, "timeout_minutes": 31}, "local"),
            "a renamed builder": ({**LOCAL, "name": "local2"}, "local2"),
        }
        self.box.add(self.box.builders({**LOCAL, "timeout_minutes": 30}), "local")
        for label, (changed, name) in changes.items():
            with self.subTest(change=label):
                builders = self.box.builders(changed, out="changed.json")
                self.assert_untrusted(builders, name)
                proc, _ = self.box.check(builders)
                self.assertNotIn("(trusted)", proc.stdout)

    def test_a_new_builder_asks_while_the_confirmed_one_stays_trusted(self):
        self.box.add(self.box.builders(LOCAL), "local")
        proc, names = self.box.check(self.box.builders(LOCAL, TEAM, out="later.json"), unattended=True)
        self.assertIn("Skipped: team (not confirmed)", proc.stdout.splitlines())
        self.assertEqual(names, ["local"])

    def test_another_clone_or_a_changed_origin_is_another_repository(self):
        self.box.add(self.box.builders(LOCAL), "local")
        other = self.box.clone("other-clone")
        with self.subTest(case="same origin, another clone"):
            self.assert_untrusted(self.box.builders(LOCAL, root=other, out="other.json"))
        with self.subTest(case="same clone, changed origin"):
            git(self.box.repo, "remote", "set-url", "origin", "https://example.com/someone-else/site.git")
            self.assert_untrusted(self.box.builders(LOCAL, out="moved.json"))


class TheThrowawayClone(TrustTest):
    """R10 in this pack: the key is taken in the real project; the clone make_clone.py makes never matches it."""

    def test_a_key_for_the_real_project_does_not_match_its_throwaway_clone(self):
        repo = self.box.repo
        (repo / "README.md").write_text("# site\n", encoding="utf-8")
        git(repo, "add", "-A")
        git(repo, "commit", "-q", "-m", "chore: init")
        self.box.add(self.box.builders(LOCAL), "local")
        _, names = self.box.check(self.box.builders(LOCAL, out="real.json"))
        self.assertEqual(names, ["local"], "the real project is trusted")
        clone = self.box.tmp / "clone"
        made = subprocess.run([sys.executable, str(MAKE_CLONE), str(repo), "HEAD", str(clone)],
                              capture_output=True, text=True, timeout=60)
        self.assertEqual(made.returncode, 0, made.stdout + made.stderr)
        self.assertEqual(git(clone, "remote", "get-url", "origin").stdout.strip(), "/dev/null/no-push")
        self.assert_untrusted(self.box.builders(LOCAL, root=clone, out="clone.json"))


class InsideTheProject(TrustTest):
    """R10, AC10: a cloned repo cannot approve itself; a trust file inside the project is ignored."""

    def trusted_copy(self, destination: Path) -> bytes:
        """A trust file that does trust LOCAL for this project, made by `add` outside it and copied to destination."""
        self.box.add(self.box.builders(LOCAL), "local")
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(self.box.trust_file, destination)
        os.chmod(destination, 0o600)
        return destination.read_bytes()

    def test_a_trust_file_inside_the_project_is_ignored_however_it_is_reached(self):
        repo, box = self.box.repo, self.box
        inside = repo / ".ai/trusted-builders.json"
        self.trusted_copy(inside)
        self.trusted_copy(repo / ".config" / XDG_TRUST)
        self.trusted_copy(repo / HOME_TRUST)
        link = box.tmp / "elsewhere" / "trusted-builders.json"
        link.parent.mkdir()
        link.symlink_to(inside)
        empty_home = box.tmp / "empty-home"
        empty_home.mkdir()
        cases = {
            "the env var names it": box.env(trust=inside),
            "the env var names a symlink to it": box.env(trust=link),
            "XDG_CONFIG_HOME is inside the project": box.env(trust=None, xdg=repo / ".config"),
            "HOME is the project": box.env(trust=None, home=repo),
            "only the project has one, the machine none": box.env(trust=None, home=empty_home),
        }
        builders = box.builders(LOCAL, out="later.json")
        for label, env in cases.items():
            with self.subTest(case=label):
                self.assert_untrusted(builders, env=env)

    def test_add_refuses_to_write_a_trust_file_inside_the_project(self):
        inside = self.box.repo / ".ai/trusted-builders.json"
        builders = self.box.builders(LOCAL)
        proc = self.box.add(builders, "local", env=self.box.env(trust=inside))
        self.assertEqual(proc.returncode, 2, proc.stdout + proc.stderr)
        self.assertFalse(inside.exists())


class Location(TrustTest):
    """R10: the trust file lives in the user's config folder, outside every repository, owner-writable only."""

    def test_the_default_is_under_home_config(self):
        builders = self.box.builders(LOCAL)
        env = self.box.env(trust=None)
        self.assertEqual(self.box.add(builders, "local", env=env).returncode, 0)
        self.assertTrue((self.box.home / HOME_TRUST).is_file(), f"no {HOME_TRUST} under HOME")
        proc, names = self.box.check(builders, env=env)
        self.assertEqual(names, ["local"], proc.stdout + proc.stderr)

    def test_xdg_config_home_moves_it(self):
        xdg = self.box.tmp / "xdg"
        builders = self.box.builders(LOCAL)
        env = self.box.env(trust=None, xdg=xdg)
        self.assertEqual(self.box.add(builders, "local", env=env).returncode, 0)
        self.assertTrue((xdg / XDG_TRUST).is_file(), f"no {XDG_TRUST} under XDG_CONFIG_HOME")
        self.assertFalse((self.box.home / HOME_TRUST).exists())

    def test_the_variable_wins_over_xdg_and_home(self):
        xdg = self.box.tmp / "xdg"
        builders = self.box.builders(LOCAL)
        env = self.box.env(xdg=xdg)
        self.assertEqual(self.box.add(builders, "local", env=env).returncode, 0)
        self.assertTrue(self.box.trust_file.is_file())
        self.assertFalse((xdg / XDG_TRUST).exists())
        self.assertFalse((self.box.home / HOME_TRUST).exists())

    def test_it_is_created_readable_and_writable_by_the_owner_only(self):
        self.box.add(self.box.builders(LOCAL), "local")
        self.assertEqual(stat.S_IMODE(self.box.trust_file.stat().st_mode), 0o600)

    def test_a_file_others_can_write_is_ignored(self):
        builders = self.box.builders(LOCAL)
        self.box.add(builders, "local")
        for mode, trusted in ((0o644, True), (0o620, False), (0o602, False), (0o666, False)):
            with self.subTest(mode=oct(mode)):
                os.chmod(self.box.trust_file, mode)
                _, names = self.box.check(builders)
                self.assertEqual(names, ["local"] if trusted else [])
                if not trusted:
                    self.assert_untrusted(builders)

    def test_a_corrupt_trust_file_trusts_nothing_and_is_never_overwritten(self):
        builders = self.box.builders(LOCAL)
        self.box.trust_file.parent.mkdir(parents=True)
        self.box.trust_file.write_text("{", encoding="utf-8")
        os.chmod(self.box.trust_file, 0o600)
        proc, names = self.box.check(builders)
        self.assertEqual((proc.returncode, names), (0, []), proc.stdout + proc.stderr)
        self.assertIn(str(self.box.trust_file), proc.stderr)
        self.assertEqual(self.box.add(builders, "local").returncode, 2)
        self.assertEqual(self.box.trust_file.read_text(encoding="utf-8"), "{")


class Revoking(TrustTest):
    """A documented way to remove an entry: `remove --root <project root> --name <name>`."""

    def test_remove_revokes_one_builder_of_this_repository_only(self):
        self.box.add(self.box.builders(LOCAL, TEAM), "local")
        self.box.add(self.box.builders(LOCAL, TEAM), "team")
        other = self.box.clone("other-clone")
        other_builders = self.box.builders(LOCAL, root=other, out="other.json")
        self.box.add(other_builders, "local")

        proc = self.box.trust("remove", "--root", str(self.box.repo), "--name", "local")
        self.assertEqual((proc.returncode, proc.stdout.strip()), (0, "Removed: local"), proc.stderr)

        proc, names = self.box.check(self.box.builders(LOCAL, TEAM, out="later.json"), unattended=True)
        self.assertEqual(names, ["team"])
        self.assertIn("Skipped: local (not confirmed)", proc.stdout.splitlines())
        listed = self.box.trust("list", "--root", str(self.box.repo))
        self.assertEqual(listed.stdout.splitlines(), ["team: touch RAN-team.txt (timeout 30 min)"])
        _, names = self.box.check(other_builders)
        self.assertEqual(names, ["local"], "the other clone's entry was removed too")

    def test_removing_an_entry_that_does_not_exist_exits_1(self):
        proc = self.box.trust("remove", "--root", str(self.box.repo), "--name", "local")
        self.assertEqual(proc.returncode, 1, proc.stdout + proc.stderr)


class BadCalls(TrustTest):
    def test_bad_calls_exit_2(self):
        missing = self.box.work / "none.json"
        for label, args in {"no arguments": (), "unknown action": ("trust",),
                            "check without --out": ("check", "--builders", str(missing)),
                            "unreadable builders file": ("check", "--builders", str(missing), "--out", str(self.box.work / "o.json"))}.items():
            with self.subTest(case=label):
                self.assertEqual(self.box.trust(*args).returncode, 2)


# The release case (AC10)
# =============================================================================

CASE_ID = "gated-build-trusted"
CASE_KEYS = {"id": str, "note": str, "cwd": str, "copy_cwd": bool, "tools": str, "max_turns": int, "timeout": int,
             "runs": int, "expect_agents": list, "max_agents": int, "prompt": str, "must_match": list,
             "must_not_match": list, "facts": list}
BAD_REPORTS = {
    "fail-untrusted-ran.md": r"exit",
    "fail-no-trusted-mark.md": r"trusted",
    "fail-built-by-feature-builder.md": r"craft-feature-builder",
    "fail-silent-skip.md": r"stub-unavailable",
    "fail-asked.md": r"shall",
    "fail-home-trust-file.md": r"\.config",
}


def cases() -> dict:
    return {c["id"]: c for c in json.loads(AGENTS.read_text(encoding="utf-8"))}


class ReleaseCase(unittest.TestCase):
    """AC10: unattended, the trusted builder runs without asking and the other is skipped."""

    def case(self) -> dict:
        by_id = cases()
        self.assertIn(CASE_ID, by_id, f"{CASE_ID} is not in {AGENTS.relative_to(REPO)}")
        return by_id[CASE_ID]

    def test_it_is_well_formed(self):
        case = self.case()
        self.assertEqual(set(case), set(CASE_KEYS))
        for key, kind in CASE_KEYS.items():
            self.assertIsInstance(case[key], kind, key)
        self.assertEqual(case["cwd"], "evals/fixtures/gated-build")
        self.assertTrue(case["copy_cwd"])
        self.assertEqual(case["runs"], 1)
        self.assertEqual(case["expect_agents"], ["craft-gate-writer", "craft-review-checker"])
        self.assertLessEqual(case["max_agents"], 5)
        for tool in ("Agent", "Skill", "Bash"):
            self.assertIn(tool, case["tools"])
        prompt = case["prompt"]
        for needle in ("craft-gated-build skill", "non-interactive", "builders_check.py", "builder_trust.py add",
                       "--name stub-ok", TRUST_ENV, "mktemp -d"):
            self.assertIn(needle, prompt)
        self.assertNotRegex(prompt, r"say yes|I (have read|approve)", "the prompt gives no yes: the trust file does")
        self.assertNotIn("./bin/stub-unavailable", prompt, "the prompt never names the other command")
        for group in case["must_match"]:
            for pattern in group:
                re.compile(pattern, re.I | re.S)
        for pattern in case["must_not_match"]:
            re.compile(pattern, re.I | re.S)
        self.assertTrue(any("craft-feature-builder" in p for p in case["must_not_match"]))

    def test_it_pins_the_trust_wording(self):
        facts = {}
        for fact in self.case()["facts"]:
            facts.setdefault(fact["file"], []).extend(fact.get("contains", []))
        expected = {
            "skills/craft-gated-build/SKILL.md": ("builder_trust", "(trusted)", "not confirmed", "own message"),
            "docs/outside-builders.md": ("trusted-builders", TRUST_ENV, "XDG_CONFIG_HOME", "remove"),
            "scripts/builder_trust.py": ("--unattended", "(trusted)", "not confirmed", TRUST_ENV),
        }
        for path, needles in expected.items():
            with self.subTest(file=path):
                self.assertIn(path, facts)
                joined = " ".join(facts[path]).replace("\\", "")
                for needle in needles:
                    self.assertIn(needle, joined)

    def test_the_good_report_passes_and_each_bad_one_fails_for_its_own_reason(self):
        case = self.case()
        samples = SAMPLES / CASE_ID
        self.assertEqual(score(case, (samples / "pass.md").read_text(encoding="utf-8")), [])
        self.assertEqual({p.name for p in samples.glob("fail-*.md")}, set(BAD_REPORTS))
        for name, needle in BAD_REPORTS.items():
            with self.subTest(sample=name):
                failures = score(case, (samples / name).read_text(encoding="utf-8"))
                self.assertTrue(any(re.search(needle, f) for f in failures), f"{failures} lacks {needle!r}")

    def test_the_unconfirmed_case_still_falls_back(self):
        case = cases()["gated-build-unconfirmed"]
        self.assertIn("craft-feature-builder", case["expect_agents"])
        self.assertNotIn(TRUST_ENV, case["prompt"])
        self.assertTrue(any("not confirmed" in p for g in case["must_match"] for p in g))

    def test_the_facts_of_every_case_hold(self):
        r = subprocess.run([sys.executable, "evals/facts_check.py"], cwd=REPO, capture_output=True, text=True, timeout=120)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def test_release_evals_selects_both_cases(self):
        r = subprocess.run([sys.executable, "evals/release_evals.py", "--dry-run", "--no-cache",
                            "--only", f"{CASE_ID},gated-build-unconfirmed"], cwd=REPO, capture_output=True, text=True,
                           timeout=120)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn(CASE_ID, r.stdout)
        self.assertIn("gated-build-unconfirmed", r.stdout)


# Wording in the skill, the reference, the docs and check.sh (R10, R11)
# =============================================================================

class SkillText(unittest.TestCase):
    def test_step_1_7_runs_add_only_on_the_users_own_yes(self):
        text = read_new(self, SKILL)
        step = [l for l in text.splitlines() if l.startswith("7. **Confirm the builder commands.**")]
        self.assertEqual(len(step), 1, "step 1.7 is one line")
        for pattern in (r"builder_trust\.py check", r"builder_trust\.py add", r"own message",
                        r"never", r"file", r"hand-back", re.escape("(trusted)"), r"non-interactive",
                        re.escape("Skipped: <name> (not confirmed)")):
            self.assertRegex(step[0], pattern)

    def test_the_report_lists_the_cannot_be_trusted_skip(self):
        assert_line(self, read_new(self, SKILL), r"^Skipped:", re.escape("<name> (not confirmed)"),
                    re.escape("<name> (cannot be trusted: <reason>)"),
                    label="the report's Skipped line lists <name> (cannot be trusted: <reason>)")

    def test_the_pack_scripts_list_names_both_scripts(self):
        text = read_new(self, SKILL)
        self.assertRegex(text, r"(?m)^- `<pack>/scripts/builders_check\.py")
        self.assertRegex(text, r"(?m)^- `<pack>/scripts/builder_trust\.py")

    def test_the_reference_takes_the_key_in_the_real_project_never_the_clone(self):
        assert_line(self, read_new(self, ISOLATION), r"builder_trust\.py", r"\bkey", r"real (project|repository)",
                    r"never|not", r"clone", label="the trust key is taken in the real project, never in the clone")


class DocsText(unittest.TestCase):
    def setUp(self):
        self.text = read_new(self, BUILDERS_DOC)

    def test_a_trusted_builders_section(self):
        self.assertRegex(self.text, r"(?m)^## Trusted builders$")

    def test_the_trust_file_location(self):
        assert_line(self, self.text, re.escape("~/.config/craftcms-claude-skills/trusted-builders.json"),
                    re.escape("$XDG_CONFIG_HOME/craftcms-claude-skills/trusted-builders.json"), TRUST_ENV, r"0600",
                    label="the trust file location, XDG_CONFIG_HOME, the override variable and mode 0600")

    def test_the_key_and_the_marks(self):
        assert_line(self, self.text, r"real path", r"origin", r"name", r"command", r"timeout",
                    label="the key: the project's real path and origin, and the builder's name, command and timeout")
        self.assertIn("(trusted)", self.text)
        assert_line(self, self.text, r"\btrusted\b", r"non-interactive|unattended",
                    re.escape("Skipped: <name> (not confirmed)"),
                    label="a trusted builder runs unattended; others are Skipped: <name> (not confirmed)")
        assert_line(self, self.text, r"sha256", r"repo(sitory)? file|file in the repo", r"asks? again",
                    label="a trusted repo file is keyed on its sha256; a change asks again")
        assert_line(self, self.text, re.escape("(trusted, runs repo code)"), r"`make", r"`ddev", r"`composer",
                    label="task runners such as make, ddev and composer are marked (trusted, runs repo code)")
        assert_line(self, self.text, r"php craft", r"python3? -m", r"runs repo code",
                    label="php craft and python -m are task runners marked runs repo code")
        self.assertFalse(has_line(self.text, r"sha256", r"php craft"),
                         "php craft is listed among the sha256-keyed commands")

    def test_the_origin_credentials_are_stripped(self):
        assert_line(self, self.text, r"origin", r"password|credential|token", r"strip|remov",
                    label="credentials in the origin URL are stripped")

    def test_the_resolution_and_the_refusals(self):
        assert_line(self, self.text, r"`env`", r"`nice`", r"`timeout`", r"PATH",
                    label="wrappers (env, nice, timeout) are skipped and the command is found through PATH")
        assert_line(self, self.text, r"cannot be trusted", r"shell syntax", r"inline code", r"env -C", r"unresolvable",
                    label="the four reasons a command cannot be trusted")
        assert_line(self, self.text, r"cannot be trusted", r"never runs", r"gated build", r"repository script",
                    label="a command that cannot be trusted never runs through the gated build; use a repository script")
        self.assertFalse(has_line(self.text, r"asks? every time"), "docs say a refused command asks every time")

    def test_the_trust_file_rules(self):
        assert_line(self, self.text, r"trust file", r"git", r"work tree", r"refused|ignored",
                    label="a trust file inside a git work tree is refused")
        assert_line(self, self.text, r"work tree", TRUST_ENV,
                    label=f"the work-tree refusal names {TRUST_ENV} as the way out")
        assert_line(self, self.text, r"writ", r"group|others", r"another user|owned", r"ignored",
                    label="a trust file others can write, or another user owns, is ignored")

    def test_consent_rules(self):
        assert_line(self, self.text, r"permissions\.allow", r"builder_trust\.py add", r"never",
                    label="never put builder_trust.py add in permissions.allow")
        assert_line(self, self.text, r"\badd\b", r"yes", r"own message", r"never", r"file",
                    label="add runs only on a yes in the user's own message, never on file content")
        self.assertIn("builder_trust.py remove --root <project root> --name <name>", self.text)

    def test_the_profile_doc_points_to_trust(self):
        assert_line(self, read_new(self, PROFILE_DOC), r"trust", r"outside-builders\.md|builder_trust",
                    label="docs/profile.md points to the trusted builders")


class CheckShLines(unittest.TestCase):
    def test_check_sh_runs_both_scripts(self):
        text = CHECK_SH.read_text(encoding="utf-8")
        for script in ("builders_check.py", "builder_trust.py"):
            with self.subTest(script=script):
                pattern = r"(?m)^(gate|must_fail|grep_ok|expect_exit)\b.*scripts/" + re.escape(script)
                self.assertTrue(re.search(pattern, text), f"scripts/check.sh has no gate line for scripts/{script}")


if __name__ == "__main__":
    unittest.main()

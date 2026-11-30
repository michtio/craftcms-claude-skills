"""Gate tests for extension-points slice S6 (R10; AC10), part 2: how a builder command is keyed, resolved and refused.

Beside test_ext_s6.py (the command check, the core trust contract, the release case and the wording). R10:
"Any repository file the command runs MUST be part of the key by its sha256", "A trust file inside any git
work tree, writable by others or owned by another user MUST be ignored", and "Commands with shell syntax,
inline code or a program that cannot be resolved MUST never be trusted". Contract for
`scripts/builder_trust.py`:

- **Repo files.** A command is split as a POSIX shell splits words. Leading `VAR=value` words and the
  wrappers `env`, `nice`, `timeout`, `nohup`, `exec` and `command` (with their options and values) are
  skipped. A word with a `/` is taken from the project root, a bare word is looked up through PATH, and an
  interpreter (`sh`, `bash`, `zsh`, `dash`, `python`, `python3`, `php`, `node`, `ruby`, `perl`, matched on
  the case-folded basename of the resolved path) runs its first non-option argument. Every word, option value
  (`--script=bin/build`) and program PATH finds that names a file inside the git top-level is keyed on its
  real path and sha256: a change to its bytes, committed or not, or a retargeted symlink asks again;
  restoring the bytes trusts it again. A change to another repo file changes nothing.
- **Task runners** (`make`, `just`, `composer`, `npm`, `npx`, `pnpm`, `yarn`, `ddev`, `php craft ...`,
  `python3 -m ...`) run repo files no key covers: `(runs repo code)` before the yes, `(trusted, runs repo
  code)` once trusted, and they still run. A change to the `craft` file keeps the trust.
- **Refused** (`add` exits 2 and writes nothing; `check` prints `<name>: <command> (timeout <n> min)
  (cannot be trusted: <reason>)`, or with --unattended `Skipped: <name> (cannot be trusted: <reason>)`;
  never written to --out). Reasons, exactly: `shell syntax` (`;`, `&`, `|`, `<`, `>`, `(`, `)`, `$`, a
  backtick, or a command that does not split), `inline code` (`-c` after a shell, `python -c`, `php -r`,
  `node -e`, `pwsh -Command` and the rest below), `env -C` (`env -C`, `env --chdir`), `unresolvable` (a
  command after a wrapper or an interpreter PATH cannot find, or a repo file it names that does not exist).
- **The trust file** is read through one descriptor (open, then fstat), refused when it is not a regular
  file (a FIFO never blocks), when another user owns it, or when its folder is inside any git work tree
  (tracked, ignored or untracked; the refusal names CRAFTCMS_CLAUDE_SKILLS_TRUST_FILE as the way out).
  `add` and `remove` refuse a file others can write. `add` holds an exclusive lock on `<trust file>.lock`
  from the read to the write; `save` fsyncs the new file before the replace and the folder after it.
- **The origin** loses user, password, query and fragment before it is stored or printed; an scp-like
  `git@host:path` stays as it is; GIT_* variables cannot change it. A project outside git is keyed on its
  real path with an empty origin.

The program words resolve to stub tools in a folder outside the repository that comes first on PATH, so the
host's tools never decide a case. Standard library only.

    python3 -m unittest discover -s evals/tests -p 'test_ext_s6*.py' -v
"""
from __future__ import annotations

import fcntl
import importlib.util
import json
import os
import shutil
import stat as stat_module
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))

from test_ext_s6 import CHECK, LOCAL, ORIGIN, STUB, TRUST, TRUST_ENV, Sandbox, TrustTest, git, line  # noqa: E402

SCRIPTS = {
    "bin/build": "#!/bin/sh\necho build\n",
    "scripts/x.sh": "#!/bin/sh\necho x\n",
    "scripts/x.py": "print('x')\n",
    "scripts/x.php": "<?php echo 'x';\n",
    "scripts/x.js": "console.log('x');\n",
    "craft": "#!/usr/bin/env php\n<?php echo 'craft';\n",
    "README.md": "# site\n",
}
PASSWORD = "hunter-two-password"
USER = "bobthebuilder"


def trust_module():
    """scripts/builder_trust.py imported as a module (it imports builders_check from its own folder)."""
    sys.path.insert(0, str(TRUST.parent))
    spec = importlib.util.spec_from_file_location("builder_trust_under_test", TRUST)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class RepoBox(Sandbox):
    """The sandbox with the repo files above committed."""

    def __init__(self, tmp: Path):
        super().__init__(tmp)
        for rel, text in SCRIPTS.items():
            path = self.repo / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")
            os.chmod(path, 0o755)
        self.commit("chore: scripts")

    def commit(self, message: str) -> None:
        git(self.repo, "add", "-A")
        git(self.repo, "commit", "-q", "-m", message)


class RepoFileTest(TrustTest):
    def setUp(self):
        super().setUp()
        (self.box.tmp / "box").mkdir()
        self.box = RepoBox(self.box.tmp / "box")

    def fresh(self) -> RepoBox:
        """Another sandbox for one subtest, cleaned up with the test."""
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        return RepoBox(Path(tmp.name).resolve())

    def trusted(self, box: RepoBox, command: str, env: dict | None = None) -> Path:
        builders = box.builders({"name": "local", "command": command})
        proc = box.add(builders, "local", env=env)
        self.assertEqual(proc.returncode, 0, f"{command}: " + proc.stdout + proc.stderr)
        return builders

    def lines(self, box: RepoBox, builders: Path, env: dict | None = None, unattended: bool = True) -> tuple:
        proc, names = box.check(builders, unattended=unattended, env=env)
        return proc.stdout.splitlines(), names

    def asks_again(self, box: RepoBox, builders: Path, command: str, env: dict | None = None) -> None:
        self.assertEqual(self.lines(box, builders, env, unattended=False), ([line("local", command)], []))
        self.assertEqual(self.lines(box, builders, env), (["Skipped: local (not confirmed)"], []))

    def still_trusted(self, box: RepoBox, builders: Path, command: str, env: dict | None = None,
                      mark: str = " (trusted)") -> None:
        self.assertEqual(self.lines(box, builders, env), ([line("local", command) + mark], ["local"]))

    def change(self, box: RepoBox, rel: str) -> None:
        path = box.repo / rel
        path.write_text(path.read_text(encoding="utf-8") + "# changed\n", encoding="utf-8")
        box.commit(f"chore: change {rel}")

    def assert_change_asks_again(self, box: RepoBox, command: str, rel: str, env: dict | None = None,
                                 mark: str = " (trusted)") -> None:
        builders = self.trusted(box, command, env)
        self.still_trusted(box, builders, command, env, mark)
        self.change(box, rel)
        self.assertEqual(self.lines(box, builders, env), (["Skipped: local (not confirmed)"], []),
                         f"{command}: a change to {rel} must ask again")

    def assert_cannot_be_trusted(self, box: RepoBox, command: str, reason: str, env: dict | None = None) -> None:
        builders = box.builders({"name": "local", "command": command})
        proc = box.add(builders, "local", env=env)
        self.assertEqual(proc.returncode, 2, f"{command}: " + proc.stdout + proc.stderr)
        self.assertFalse(box.trust_file.exists(), f"{command}: the trust file was written")
        self.assertEqual(self.lines(box, builders, env, unattended=False),
                         ([line("local", command) + f" (cannot be trusted: {reason})"], []))
        self.assertEqual(self.lines(box, builders, env), ([f"Skipped: local (cannot be trusted: {reason})"], []))

    def repo_tool(self, box: RepoBox, name: str) -> Path:
        """An executable `bin/<name>` committed in the repository; returns bin/ to put first on the run PATH."""
        path = box.repo / "bin" / name
        path.write_text(STUB, encoding="utf-8")
        path.chmod(0o755)
        box.commit(f"chore: repo {name}")
        return box.repo / "bin"

    def env_first(self, box: RepoBox, *first: Path) -> dict:
        env = box.env()
        env["PATH"] = os.pathsep.join([*(str(p) for p in first), env["PATH"]])
        return env


# Repo files are keyed on their bytes (R10, AC10: a changed repository file it runs asks again)
# =============================================================================

REPO_FILE_COMMANDS = {
    "./bin/build --fast": "bin/build",
    "bin/build": "bin/build",
    "scripts/x.sh": "scripts/x.sh",
    "sh scripts/x.sh": "scripts/x.sh",
    "bash -e scripts/x.sh --fast": "scripts/x.sh",
    "python3 scripts/x.py": "scripts/x.py",
    "php scripts/x.php": "scripts/x.php",
    "node scripts/x.js": "scripts/x.js",
}
WRAPPED = {
    "/bin/sh scripts/x.sh": "scripts/x.sh",
    "/usr/bin/env bash scripts/x.sh": "scripts/x.sh",
    "env bin/build": "bin/build",
    "env FOO=1 bash scripts/x.sh": "scripts/x.sh",
    "env -u HOME bin/build": "bin/build",
    "FOO=1 bin/build": "bin/build",
    "nice bin/build": "bin/build",
    "nice -n 5 bin/build": "bin/build",
    "nice -5 bin/build": "bin/build",
    "timeout 60 bin/build": "bin/build",
    "timeout -s KILL 60 bin/build": "bin/build",
    "timeout --kill-after 5 60 bin/build": "bin/build",
    "nohup bin/build": "bin/build",
    "exec bin/build": "bin/build",
    "command bin/build": "bin/build",
}
EVERY_WORD = ("sudo bin/build", "xargs bin/build", "time bin/build", "arch -arm64 bin/build", "stdbuf -o0 bin/build",
              "doas bin/build", "setsid bin/build", "flock /tmp/l bin/build", "direnv exec . bin/build")
OPTION_VALUES = {"tool --script=bin/build": "bin/build", "tool -o=scripts/x.sh": "scripts/x.sh"}
MORE_STUBS = ("timeout", "sudo", "xargs", "time", "arch", "stdbuf", "doas", "setsid", "flock", "direnv", "tool",
              "osascript", "fish", "pwsh", "lua", "Rscript", "expect")


class StubbedTest(RepoFileTest):
    """The repo sandbox with every wrapper and odd program stubbed outside the repository, first on PATH."""

    def setUp(self):
        super().setUp()
        self.stub_more(self.box)

    def fresh(self) -> RepoBox:
        box = super().fresh()
        self.stub_more(box)
        return box

    @staticmethod
    def stub_more(box: RepoBox) -> None:
        for name in MORE_STUBS:
            (box.stubs / name).write_text(STUB, encoding="utf-8")
            (box.stubs / name).chmod(0o755)


class RepoFileKey(StubbedTest):
    def test_a_commit_to_the_repo_file_asks_again(self):
        for command, rel in REPO_FILE_COMMANDS.items():
            with self.subTest(command=command):
                self.assert_change_asks_again(self.fresh(), command, rel)

    def test_wrappers_and_absolute_interpreters_resolve_to_the_repo_file(self):
        for command, rel in WRAPPED.items():
            with self.subTest(command=command):
                self.assert_change_asks_again(self.fresh(), command, rel)

    def test_a_repo_file_named_anywhere_in_the_command_is_keyed(self):
        for command in EVERY_WORD:
            with self.subTest(command=command):
                self.assert_change_asks_again(self.fresh(), command, "bin/build")

    def test_an_option_value_naming_a_repo_file_is_keyed(self):
        for command, rel in OPTION_VALUES.items():
            with self.subTest(command=command):
                self.assert_change_asks_again(self.fresh(), command, rel)

    def test_a_bare_word_found_through_a_path_entry_inside_the_repo_is_keyed(self):
        for command in ("build --fast", "sudo build", "time build"):
            with self.subTest(command=command):
                box = self.fresh()
                self.assert_change_asks_again(box, command, "bin/build", self.env_first(box, box.repo / "bin"))

    def test_an_interpreter_found_in_the_repo_keys_itself_and_the_script(self):
        for rel in ("bin/python3", "scripts/x.py"):
            with self.subTest(changed=rel):
                box = self.fresh()
                env = self.env_first(box, self.repo_tool(box, "python3"))
                self.assert_change_asks_again(box, "python3 scripts/x.py", rel, env)

    def test_a_runner_or_wrapper_found_in_the_repo_is_keyed(self):
        cases = {"make build": ("make", " (trusted, runs repo code)"), "nice /usr/bin/true": ("nice", " (trusted)")}
        for command, (tool, mark) in cases.items():
            with self.subTest(command=command):
                box = self.fresh()
                env = self.env_first(box, self.repo_tool(box, tool))
                self.assert_change_asks_again(box, command, f"bin/{tool}", env, mark)

    def test_an_uncommitted_change_asks_again_and_restoring_the_bytes_trusts_again(self):
        command = "./bin/build --fast"
        builders = self.trusted(self.box, command)
        (self.box.repo / "bin/build").write_text(SCRIPTS["bin/build"] + "# edited\n", encoding="utf-8")
        self.asks_again(self.box, builders, command)
        (self.box.repo / "bin/build").write_text(SCRIPTS["bin/build"], encoding="utf-8")
        self.still_trusted(self.box, builders, command)

    def test_a_change_to_another_repo_file_keeps_the_trust(self):
        command = "./bin/build --fast"
        builders = self.trusted(self.box, command)
        (self.box.repo / "README.md").write_text("# site, changed\n", encoding="utf-8")
        (self.box.repo / "scripts/x.sh").write_text("#!/bin/sh\necho changed\n", encoding="utf-8")
        self.box.commit("docs: readme")
        self.still_trusted(self.box, builders, command)

    def test_retargeting_an_in_repo_symlink_asks_again_even_to_identical_bytes(self):
        repo = self.box.repo
        for name in ("real-a", "real-b"):
            (repo / "bin" / name).write_text("#!/bin/sh\necho same\n", encoding="utf-8")
            os.chmod(repo / "bin" / name, 0o755)
        (repo / "bin/linked").symlink_to("real-a")
        self.box.commit("chore: linked builder")
        command = "./bin/linked"
        builders = self.trusted(self.box, command)
        self.still_trusted(self.box, builders, command)
        (repo / "bin/linked").unlink()
        (repo / "bin/linked").symlink_to("real-b")
        self.asks_again(self.box, builders, command)

    def test_a_path_outside_the_repository_names_no_repo_file(self):
        for command in ("/nonexistent-tool-dir/builder --fast", "../nonexistent-sibling/builder",
                        "sh ../nonexistent-sibling/x.sh", "run-local-builder --quiet", "/usr/bin/true"):
            with self.subTest(command=command):
                box = self.fresh()
                builders = self.trusted(box, command)
                self.still_trusted(box, builders, command)


class TaskRunners(StubbedTest):
    """Task runners run repo code no key covers: marked before the yes and once trusted; they still run."""

    RUNNERS = ("make build", "make -C . build", "just build", "composer run build", "npm run build", "npx builder",
               "pnpm build", "yarn build", "ddev exec bin/build", "ddev craft up", "php craft build",
               "python3 -m builder")

    def test_an_untrusted_task_runner_is_marked_before_the_yes(self):
        for command in self.RUNNERS:
            with self.subTest(command=command):
                box = self.fresh()
                builders = box.builders({"name": "local", "command": command})
                self.assertEqual(self.lines(box, builders, unattended=False),
                                 ([line("local", command) + " (runs repo code)"], []))
                self.assertEqual(self.lines(box, builders), (["Skipped: local (not confirmed)"], []))

    def test_a_trusted_task_runner_is_marked_runs_repo_code_and_still_runs(self):
        for command in self.RUNNERS:
            with self.subTest(command=command):
                box = self.fresh()
                builders = self.trusted(box, command)
                self.still_trusted(box, builders, command, mark=" (trusted, runs repo code)")

    def test_php_craft_is_not_keyed_on_the_craft_file(self):
        command = "php craft build"
        builders = self.trusted(self.box, command)
        self.change(self.box, "craft")
        self.still_trusted(self.box, builders, command, mark=" (trusted, runs repo code)")

    def test_an_interpreter_or_runner_is_recognised_by_its_resolved_file_name(self):
        tools = self.box.tmp / "named-tools"
        tools.mkdir()
        for name in ("python3.13", "npm"):
            (tools / name).write_text(STUB, encoding="utf-8")
            (tools / name).chmod(0o755)
        (tools / "mynpm").symlink_to(tools / "npm")
        env = self.env_first(self.box, tools)
        with self.subTest(command="a link to npm"):
            builders = self.trusted(self.box, "mynpm run build", env)
            self.still_trusted(self.box, builders, "mynpm run build", env, " (trusted, runs repo code)")
        with self.subTest(command="a versioned interpreter path"):
            command = f"{tools}/python3.13 scripts/x.py"
            self.assert_change_asks_again(self.box, command, "scripts/x.py", env)


# Commands that can never be trusted (R10: shell syntax, inline code, unresolvable)
# =============================================================================

SHELL_SYNTAX = ("true; bin/build", "true && bin/build", "true || bin/build", "true | bin/build", "true & bin/build",
                "echo $(bin/build)", "echo `bin/build`", "bin/build > out", "bin/build < in", "(true)",
                "bin/build $HOME", "bin/build 'open quote")
INLINE_CODE = ("sh -c 'bin/build'", "bash -c 'bin/build'", "bash -lc 'bin/build'", "bash -cx 'bin/build'",
               "bash -c 'touch RAN.txt'", "/bin/sh -c true", "python3 -c pass", "php -r /dev/null", "node -e /dev/null",
               "osascript -e /dev/null", "fish -c /dev/null", "pwsh -c /dev/null", "pwsh -Command /dev/null",
               "lua -e /dev/null", "Rscript -e /dev/null", "expect -c /dev/null",
               "php -R /dev/null", "php -B /dev/null", "php -E /dev/null",
               "pwsh -EncodedCommand ZQBjAGgAbwA=", "pwsh -commandwithargs x", "pwsh -C x", "php --run x",
               "php --process-code x", "ruby -e x", "perl -E x", "node --eval=x", "env -S 'tool x'",
               "env --split-string=x")
CHANGED_DIR = ("env -C scripts true", "env --chdir scripts true", "env --chdir=scripts true")
UNRESOLVABLE = ("env nosuch-tool-xyz bin/build", "timeout 60 nosuch-tool-xyz", "nice nosuch-tool-xyz scripts/x.sh",
                "/usr/bin/env nosuch-interpreter-xyz scripts/x.sh", "./bin/missing --fast")


class Refused(StubbedTest):
    def test_a_command_with_shell_syntax_cannot_be_trusted(self):
        for command in SHELL_SYNTAX:
            with self.subTest(command=command):
                self.assert_cannot_be_trusted(self.fresh(), command, "shell syntax")

    def test_inline_code_cannot_be_trusted(self):
        for command in INLINE_CODE:
            with self.subTest(command=command):
                self.assert_cannot_be_trusted(self.fresh(), command, "inline code")

    def test_env_changing_the_directory_cannot_be_trusted(self):
        for command in CHANGED_DIR:
            with self.subTest(command=command):
                self.assert_cannot_be_trusted(self.fresh(), command, "env -C")

    def test_an_unresolvable_program_or_missing_repo_file_cannot_be_trusted(self):
        for command in UNRESOLVABLE:
            with self.subTest(command=command):
                self.assert_cannot_be_trusted(self.fresh(), command, "unresolvable")

    def test_a_builders_file_with_a_builder_builders_check_skips_is_refused(self):
        builders = self.box.builders(LOCAL)
        data = json.loads(builders.read_text(encoding="utf-8"))
        data["builders"][0]["command"] = "printf ran‮ > x"
        builders.write_text(json.dumps(data), encoding="utf-8")
        proc, names = self.box.check(builders)
        self.assertEqual((proc.returncode, names), (2, None), proc.stdout + proc.stderr)
        self.assertEqual(self.box.add(builders, "local").returncode, 2)
        self.assertFalse(self.box.trust_file.exists())


# The trust file (R10: inside any git work tree, writable by others or owned by another user is ignored)
# =============================================================================

class TrustFileInAGitTree(RepoFileTest):
    def other_tree(self) -> Path:
        tree = self.box.tmp / "dotfiles"
        tree.mkdir()
        git(tree, "init", "-q")
        return tree

    def test_add_refuses_a_trust_file_in_another_git_work_tree_and_names_the_way_out(self):
        target = self.other_tree() / ".config/craftcms-claude-skills/trusted-builders.json"
        builders = self.box.builders({"name": "local", "command": "touch RAN.txt"})
        proc = self.box.add(builders, "local", env=self.box.env(trust=target))
        self.assertEqual(proc.returncode, 2, proc.stdout + proc.stderr)
        self.assertFalse(target.exists())
        self.assertIn(TRUST_ENV, proc.stderr)

    def test_check_trusts_nothing_from_a_trust_file_in_another_git_work_tree(self):
        tree = self.other_tree()
        target = tree / "config/trusted-builders.json"
        builders = self.trusted(self.box, "touch RAN.txt")
        target.parent.mkdir(parents=True)
        shutil.copyfile(self.box.trust_file, target)
        os.chmod(target, 0o600)
        states = {
            "untracked": lambda: None,
            "ignored by .gitignore": lambda: (tree / ".gitignore").write_text("config/\n", encoding="utf-8"),
            "tracked": lambda: (git(tree, "add", "-f", "config/trusted-builders.json"), git(tree, "commit", "-q", "-m", "x")),
        }
        for label, make in states.items():
            with self.subTest(state=label):
                make()
                proc, names = self.box.check(builders, unattended=True, env=self.box.env(trust=target))
                self.assertEqual(names, [])
                self.assertIn("Skipped: local (not confirmed)", proc.stdout.splitlines())

    def test_a_differently_cased_trust_path_inside_the_project_is_ignored(self):
        repo = self.box.repo
        swapped = repo.parent / repo.name.swapcase()
        if not swapped.exists():
            self.skipTest("the temp volume is case-sensitive")
        builders = self.trusted(self.box, "touch RAN.txt")
        inside = repo / ".ai/trusted-builders.json"
        inside.write_bytes(self.box.trust_file.read_bytes())
        os.chmod(inside, 0o600)
        self.assert_untrusted(builders, env=self.box.env(trust=swapped / ".ai/trusted-builders.json"))


class TrustFileHandling(RepoFileTest):
    def test_a_trust_file_another_user_owns_is_ignored(self):
        self.box.add(self.box.builders(LOCAL), "local")
        module = trust_module()
        folder = str(self.box.tmp / "unrelated")
        self.assertEqual(len(module.load(str(self.box.trust_file), (folder,))), 1)
        with mock.patch.object(module.os, "getuid", return_value=os.getuid() + 1):
            with self.assertRaises(module.Refused) as caught:
                module.load(str(self.box.trust_file), (folder,))
        self.assertIn("another user owns it", str(caught.exception))

    def test_add_and_remove_refuse_a_file_others_can_write_and_leave_it_as_it_is(self):
        builders = self.box.builders(LOCAL)
        self.box.add(builders, "local")
        os.chmod(self.box.trust_file, 0o664)
        before = self.box.trust_file.read_bytes()
        self.assertEqual(self.box.add(builders, "local").returncode, 2)
        proc = self.box.trust("remove", "--root", str(self.box.repo), "--name", "local")
        self.assertEqual(proc.returncode, 2, proc.stdout + proc.stderr)
        self.assertEqual(self.box.trust_file.read_bytes(), before)

    def test_remove_refuses_a_trust_file_inside_the_project(self):
        self.box.add(self.box.builders(LOCAL), "local")
        inside = self.box.repo / ".ai/trusted-builders.json"
        inside.write_bytes(self.box.trust_file.read_bytes())
        os.chmod(inside, 0o600)
        proc = self.box.trust("remove", "--root", str(self.box.repo), "--name", "local", env=self.box.env(trust=inside))
        self.assertEqual(proc.returncode, 2, proc.stdout + proc.stderr)
        self.assertEqual(inside.read_bytes(), self.box.trust_file.read_bytes())

    def test_adding_a_changed_command_replaces_the_old_entry_of_that_name(self):
        self.box.add(self.box.builders(LOCAL), "local")
        changed = {**LOCAL, "command": "touch RAN-other.txt"}
        self.assertEqual(self.box.add(self.box.builders(changed, out="changed.json"), "local").returncode, 0)
        listed = self.box.trust("list", "--root", str(self.box.repo))
        self.assertEqual(listed.stdout.splitlines(), ["local: touch RAN-other.txt (timeout 30 min)"])
        _, names = self.box.check(self.box.builders(LOCAL, out="old.json"))
        self.assertEqual(names, [], "the old command is no longer trusted")

    def test_valid_json_of_another_shape_trusts_nothing_and_is_never_overwritten(self):
        builders = self.box.builders(LOCAL)
        self.box.trust_file.parent.mkdir(parents=True)
        for text in ('{"version": 2, "entries": []}', '[]', '{"version": 1}', '{"version": 1, "entries": [{"name": "local"}]}'):
            with self.subTest(text=text):
                self.box.trust_file.write_text(text, encoding="utf-8")
                os.chmod(self.box.trust_file, 0o600)
                proc, names = self.box.check(builders)
                self.assertEqual((proc.returncode, names), (0, []), proc.stdout + proc.stderr)
                self.assertIn(str(self.box.trust_file), proc.stderr)
                self.assertEqual(self.box.add(builders, "local").returncode, 2)
                self.assertEqual(self.box.trust_file.read_text(encoding="utf-8"), text)

    def test_a_fifo_trust_file_is_refused_without_blocking(self):
        builders = self.box.builders({"name": "local", "command": "touch RAN.txt"})
        self.box.trust_file.parent.mkdir(parents=True)
        os.mkfifo(self.box.trust_file, 0o600)
        out = self.box.work / "run.json"
        for args, code in ((["check", "--builders", str(builders), "--out", str(out)], 0),
                           (["add", "--builders", str(builders), "--name", "local"], 2)):
            with self.subTest(action=args[0]):
                try:
                    proc = subprocess.run([sys.executable, str(TRUST), *args], capture_output=True, text=True,
                                          timeout=10, env=self.box.env(), stdin=subprocess.DEVNULL)
                except subprocess.TimeoutExpired:
                    self.fail(f"{args[0]} blocked on a FIFO trust file")
                self.assertEqual(proc.returncode, code, proc.stdout + proc.stderr)
                if args[0] == "check":
                    self.assertEqual(json.loads(out.read_text(encoding="utf-8"))["builders"], [])

    def test_a_trust_file_fstat_reports_as_not_regular_is_refused(self):
        self.box.add(self.box.builders(LOCAL), "local")
        module = trust_module()
        real_fstat = os.fstat

        def as_fifo(fd):
            info = list(real_fstat(fd))
            info[0] = stat_module.S_IFIFO | 0o600
            return os.stat_result(info)

        with mock.patch.object(module.os, "fstat", side_effect=as_fifo):
            with self.assertRaises(module.Refused) as caught:
                module.load(str(self.box.trust_file), (str(self.box.tmp / "unrelated"),))
        self.assertIn("not a regular file", str(caught.exception))

    def test_the_trust_file_is_never_stat_then_opened(self):
        self.box.add(self.box.builders(LOCAL), "local")
        module = trust_module()
        target = str(self.box.trust_file)
        real_stat = os.stat

        def guarded(path, *args, **kwargs):
            if str(path) == target:
                raise AssertionError("os.stat on the trust file path: stat-then-open")
            return real_stat(path, *args, **kwargs)

        with mock.patch.object(module.os, "stat", side_effect=guarded):
            entries = module.load(target, (str(self.box.tmp / "unrelated"),))
        self.assertEqual(len(entries), 1)

    def test_add_waits_for_the_lock_and_then_writes(self):
        builders = self.box.builders(LOCAL)
        self.box.trust_file.parent.mkdir(parents=True)
        lock = os.open(str(self.box.trust_file) + ".lock", os.O_RDWR | os.O_CREAT, 0o600)
        fcntl.flock(lock, fcntl.LOCK_EX)
        try:
            proc = subprocess.Popen([sys.executable, str(TRUST), "add", "--builders", str(builders), "--name", "local"],
                                    stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, env=self.box.env())
            time.sleep(1.5)
            self.assertIsNone(proc.poll(), "add did not wait for the lock")
            self.assertFalse(self.box.trust_file.exists())
        finally:
            fcntl.flock(lock, fcntl.LOCK_UN)
            os.close(lock)
        out, err = proc.communicate(timeout=30)
        self.assertEqual((proc.returncode, out.strip()), (0, "Trusted: local"), err)
        self.assertTrue(self.box.trust_file.is_file())

    def test_save_fsyncs_the_new_file_before_the_replace_and_the_folder_after(self):
        module = trust_module()
        order = []
        real_fsync, real_replace = os.fsync, os.replace
        with mock.patch.object(module.os, "fsync", side_effect=lambda fd: (order.append("fsync"), real_fsync(fd))[1]), \
                mock.patch.object(module.os, "replace", side_effect=lambda a, b: (order.append("replace"), real_replace(a, b))[1]):
            module.save(str(self.box.trust_file), [])
        self.assertIn("replace", order)
        self.assertIn("fsync", order[:order.index("replace")], f"calls: {order}")
        self.assertIn("fsync", order[order.index("replace") + 1:], f"calls: {order}")


# The project identity (R10: real path of the git top-level plus origin, without credentials)
# =============================================================================

class Identity(RepoFileTest):
    def outputs(self, builders: Path) -> str:
        box = self.box
        texts = []
        for proc in (box.add(builders, "local"), box.check(builders)[0], box.check(builders, unattended=True)[0],
                     box.trust("list", "--root", str(box.repo)), box.trust("remove", "--root", str(box.repo), "--name", "nobody")):
            texts.append(proc.stdout + proc.stderr)
        return "\n".join(texts)

    def test_user_and_password_are_never_stored_or_printed(self):
        for label, url in {"user and password": f"https://{USER}:{PASSWORD}@example.com/acme/site.git",
                           "token as the user": f"https://{PASSWORD}@example.com/acme/site.git"}.items():
            with self.subTest(origin=label):
                git(self.box.repo, "remote", "set-url", "origin", url)
                builders = self.box.builders({"name": "local", "command": "touch RAN.txt"})
                out = self.outputs(builders)
                stored = self.box.trust_file.read_text(encoding="utf-8")
                self.assertIn("example.com/acme/site.git", stored)
                for secret in (PASSWORD, f"{USER}:"):
                    self.assertNotIn(secret, stored)
                    self.assertNotIn(secret, out)
                self.box.trust_file.unlink()

    def test_a_rotated_password_keeps_the_trust(self):
        git(self.box.repo, "remote", "set-url", "origin", f"https://{USER}:{PASSWORD}@example.com/acme/site.git")
        command = "touch RAN.txt"
        builders = self.trusted(self.box, command)
        git(self.box.repo, "remote", "set-url", "origin", f"https://{USER}:another-password@example.com/acme/site.git")
        self.still_trusted(self.box, builders, command)

    def test_the_query_and_fragment_are_never_stored_and_a_changed_query_keeps_the_trust(self):
        git(self.box.repo, "remote", "set-url", "origin", f"https://example.com/acme/site.git?private_token={PASSWORD}#frag")
        command = "touch RAN.txt"
        builders = self.trusted(self.box, command)
        stored = self.box.trust_file.read_text(encoding="utf-8")
        self.assertIn('"https://example.com/acme/site.git"', stored)
        self.assertNotIn(PASSWORD, stored)
        self.assertNotIn("#frag", stored)
        git(self.box.repo, "remote", "set-url", "origin", "https://example.com/acme/site.git?private_token=rotated")
        self.still_trusted(self.box, builders, command)

    def test_scheme_urls_lose_their_credentials_and_scp_urls_stay(self):
        module = trust_module()
        cases = {
            "https://u:p@example.com:8443/acme/site.git": "https://example.com:8443/acme/site.git",
            "ssh://git@example.com/acme/site.git": "ssh://example.com/acme/site.git",
            "git@example.com:acme/site.git": "git@example.com:acme/site.git",
            "https://example.com/a@b/site.git": "https://example.com/a@b/site.git",
            "": "",
        }
        for url, expected in cases.items():
            with self.subTest(url=url):
                self.assertEqual(module.without_credentials(url), expected)

    def test_git_variables_cannot_change_the_origin_in_the_key(self):
        builders = self.box.builders(LOCAL)
        env = self.box.env()
        env.update({"GIT_CONFIG_COUNT": "1", "GIT_CONFIG_KEY_0": "remote.origin.url",
                    "GIT_CONFIG_VALUE_0": "https://example.com/spoofed/site.git"})
        self.assertEqual(self.box.add(builders, "local", env=env).returncode, 0)
        entry = json.loads(self.box.trust_file.read_text(encoding="utf-8"))["entries"][0]
        self.assertEqual(entry["origin"], ORIGIN)

    def test_a_project_outside_git_is_keyed_on_its_real_path(self):
        with tempfile.TemporaryDirectory() as raw:
            plain = Path(raw).resolve() / "plain"
            plain.mkdir()
            builders = self.box.builders(LOCAL, root=plain, out="plain.json")
            self.assertEqual(self.box.add(builders, "local").returncode, 0)
            entry = json.loads(self.box.trust_file.read_text(encoding="utf-8"))["entries"][0]
            self.assertEqual((entry["repository"], entry["origin"]), (str(plain), ""))
            _, names = self.box.check(builders)
            self.assertEqual(names, ["local"])

    def test_the_identity_is_the_top_level_not_the_profile_root(self):
        sub = self.box.repo / "plugins" / "hello"
        sub.mkdir(parents=True)
        self.assertEqual(self.box.add(self.box.builders(LOCAL, root=sub, out="sub.json"), "local").returncode, 0)
        entry = json.loads(self.box.trust_file.read_text(encoding="utf-8"))["entries"][0]
        self.assertEqual((entry["repository"], entry["origin"]), (str(self.box.repo), ORIGIN))


if __name__ == "__main__":
    unittest.main()

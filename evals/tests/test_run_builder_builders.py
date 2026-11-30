"""scripts/run_builder.py --builders <file> --name <name> --cwd <clone> (extension-points S6, review round 1).

The gated build runs a builder by its name from <work>/run.json, the file `builder_trust.py check` wrote, so the
command and the timeout are never retyped from the profile into a shell line. --cwd stays required: the builder
runs in its throwaway clone, never in the project_root the file names. A name that is unsafe or not in the file,
or a mix of both call forms, is a usage error (exit 64) and runs nothing.

    python3 -m unittest evals/tests/test_run_builder_builders.py -v
"""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
RUNNER = REPO / "scripts/run_builder.py"


class BuildersFile(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name).resolve()
        self.real = self.tmp / "real"
        self.clone = self.tmp / "clone"
        self.work = self.tmp / "work"
        for folder in (self.real, self.clone, self.work):
            folder.mkdir()
        self.brief = self.work / "brief.md"
        self.brief.write_text("# Brief\n", encoding="utf-8")
        self.handback = self.work / "handback.md"

    def tearDown(self):
        self._tmp.cleanup()

    def run_file(self, builders: list, *args: str, timeout: int = 60) -> subprocess.CompletedProcess:
        path = self.work / "run.json"
        path.write_text(json.dumps({"project_root": str(self.real), "builders": builders}), encoding="utf-8")
        return subprocess.run([sys.executable, str(RUNNER), "--builders", str(path), *args, str(self.brief),
                               str(self.handback)], capture_output=True, text=True, timeout=timeout,
                              stdin=subprocess.DEVNULL)

    def test_command_comes_from_the_file_and_runs_in_cwd(self):
        builders = [{"name": "other", "command": "touch RAN-other.txt", "timeout_minutes": 30},
                    {"name": "local", "command": "sh ./local.sh", "timeout_minutes": 30}]
        (self.clone / "local.sh").write_text("printf '%s|%s' \"$1\" \"$2\" > RAN-local.txt\nexit 7\n", encoding="utf-8")
        proc = self.run_file(builders, "--name", "local", "--cwd", str(self.clone))
        self.assertEqual(proc.returncode, 7, proc.stdout + proc.stderr)
        self.assertEqual(proc.stdout.splitlines()[-1], "builder exit: 7")
        ran = self.clone / "RAN-local.txt"
        self.assertTrue(ran.is_file(), "the builder did not run in --cwd")
        self.assertEqual(ran.read_text(encoding="utf-8"), f"{self.brief}|{self.handback}")
        self.assertFalse((self.real / "RAN-local.txt").exists(), "ran in the file's project_root, not --cwd")
        self.assertFalse((self.clone / "RAN-other.txt").exists(), "another builder of the file ran")

    def test_timeout_comes_from_the_file(self):
        builders = [{"name": "slow", "command": "sh ./slow.sh", "timeout_minutes": 0.02}]
        (self.clone / "slow.sh").write_text("sleep 30\n", encoding="utf-8")
        started = time.monotonic()
        proc = self.run_file(builders, "--name", "slow", "--cwd", str(self.clone))
        self.assertEqual(proc.returncode, 124, proc.stdout + proc.stderr)
        self.assertEqual(proc.stdout.splitlines()[-1], "builder exit: timeout")
        self.assertLess(time.monotonic() - started, 25)

    def test_a_name_not_in_the_file_exits_64_and_runs_nothing(self):
        builders = [{"name": "local", "command": "touch RAN.txt", "timeout_minutes": 30}]
        for name in ("team", "local2", "x$(touch PWNED)", "a b"):
            with self.subTest(name=name):
                proc = self.run_file(builders, "--name", name, "--cwd", str(self.clone))
                self.assertEqual(proc.returncode, 64, proc.stdout + proc.stderr)
                self.assertNotIn("builder exit", proc.stdout)
                self.assertFalse((self.clone / "RAN.txt").exists())
                self.assertFalse((self.work / "PWNED").exists())

    def test_mixing_the_forms_or_omitting_a_part_exits_64_and_runs_nothing(self):
        builders = [{"name": "local", "command": "touch RAN.txt", "timeout_minutes": 30}]
        calls = {
            "--command beside --builders": ("--name", "local", "--cwd", str(self.clone), "--command", "touch X.txt"),
            "--timeout-minutes beside --builders": ("--name", "local", "--cwd", str(self.clone), "--timeout-minutes", "1"),
            "no --name": ("--cwd", str(self.clone)),
            "no --cwd": ("--name", "local"),
        }
        for label, args in calls.items():
            with self.subTest(call=label):
                proc = self.run_file(builders, *args)
                self.assertEqual(proc.returncode, 64, proc.stdout + proc.stderr)
                self.assertFalse((self.clone / "RAN.txt").exists())
                self.assertFalse((self.clone / "X.txt").exists())
                self.assertFalse((self.real / "RAN.txt").exists())

    def test_an_unreadable_file_exits_64(self):
        proc = subprocess.run([sys.executable, str(RUNNER), "--builders", str(self.work / "none.json"), "--name",
                               "local", "--cwd", str(self.clone), str(self.brief), str(self.handback)],
                              capture_output=True, text=True, timeout=30)
        self.assertEqual(proc.returncode, 64, proc.stdout + proc.stderr)


    def test_cwd_inside_or_around_the_real_project_exits_64(self):
        builders = [{"name": "local", "command": "touch RAN.txt", "timeout_minutes": 30}]
        sub = self.real / "sub"
        sub.mkdir()
        for cwd in (self.real, sub, self.tmp):
            with self.subTest(cwd=str(cwd)):
                proc = self.run_file(builders, "--name", "local", "--cwd", str(cwd))
                self.assertEqual(proc.returncode, 64, proc.stdout + proc.stderr)
                self.assertFalse((cwd / "RAN.txt").exists())

    def test_a_bad_entry_in_the_file_exits_64_and_runs_nothing(self):
        cases = {"non-string command": {"name": "local", "command": ["touch", "RAN.txt"], "timeout_minutes": 30},
                 "boolean timeout": {"name": "local", "command": "touch RAN.txt", "timeout_minutes": True},
                 "hidden character": {"name": "local", "command": "touch RAN.txt\u202e", "timeout_minutes": 30}}
        for label, entry in cases.items():
            with self.subTest(case=label):
                proc = self.run_file([entry], "--name", "local", "--cwd", str(self.clone))
                self.assertEqual(proc.returncode, 64, proc.stdout + proc.stderr)
                self.assertNotIn("Traceback", proc.stderr)
                self.assertFalse((self.clone / "RAN.txt").exists())


if __name__ == "__main__":
    unittest.main()

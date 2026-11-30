#!/usr/bin/env python3
"""Run one outside builder per docs/outside-builders.md, with its timeout.

Usage:
    python3 scripts/run_builder.py --builders <file> --name <name> --cwd <clone> \
        [--log <file>] <brief-file> <handback-file>
    python3 scripts/run_builder.py --cwd <project-root> --timeout-minutes <n> \
        --command '<command>' [--log <file>] <brief-file> <handback-file>

With --builders, the command and the timeout come from the file
scripts/builder_trust.py check wrote (<work>/run.json: the trusted builders only),
and --name must match ^[A-Za-z0-9._-]{1,64}$: the gated build uses this form, so
no value from the profile is retyped or quoted into its shell line. --cwd stays
required in this form: the builder runs in its throwaway clone, never in the
project_root the file names. The second form is for a caller that already holds
the values.

Runs `<command> <brief-file> <handback-file>` through sh, from the --cwd folder,
in its own process group. The brief and hand-back paths are made absolute first.
The builder's stdout and stderr go to --log when given (for example
<work>/log-<name>.txt), otherwise to this script's own output.

When the builder has not exited within the timeout, the whole process group is
killed: SIGTERM, up to 10 seconds of polling, then SIGKILL to the group even when
the leader has already exited (a child that ignores SIGTERM dies too). When this
script itself gets SIGTERM, SIGINT or SIGHUP, it kills the group the same way and
exits 128 + the signal number.

Prints one last line, `builder exit: <n>` or `builder exit: timeout`.
Exit codes:
    the builder's own exit code (128 + n when a signal killed it)
    124  timeout (failed, per the protocol)
    64   usage error in this script (bad arguments, both forms or neither, a name
         not in --builders, missing --cwd directory, unwritable --log); never a
         builder result
Proved by evals/tests/test_run_builder_builders.py. The --builders form is
ported from the Laravel pack's run_builder.py. Standard library only.
"""

import argparse
import json
import math
import os
import re
import signal
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import builders_check  # noqa: E402

USAGE_ERROR = 64
NAME = re.compile(r"[A-Za-z0-9._-]{1,64}")


class Usage(argparse.ArgumentParser):
    def error(self, message):
        self.print_usage(sys.stderr)
        print(f"run_builder.py: {message}", file=sys.stderr)
        sys.exit(USAGE_ERROR)


def from_builders(ap, path, name):
    """The timeout, command and project root of one builder of the --builders file. A name that is unsafe or
    not in the file, or an entry builders_check.py would skip, is a usage error, so nothing runs."""
    if not NAME.fullmatch(name):
        ap.error(f"--name must match {NAME.pattern}")
    try:
        with open(path, encoding="utf-8") as fh:
            data = json.load(fh)
        builder = next(b for b in data["builders"] if isinstance(b, dict) and b.get("name") == name)
        root = data["project_root"]
        if not isinstance(root, str):
            raise TypeError("project_root")
    except (OSError, ValueError, KeyError, TypeError, StopIteration) as err:
        ap.error(f"no builder {name} in {path} ({type(err).__name__})")
    reason = builders_check.problem(builder)
    if reason:
        ap.error(f"builder {name} in {path} is not usable ({reason})")
    return float(builder["timeout_minutes"]), builder["command"], root


def overlaps(a, b):
    """True when one real path is the other or lies inside it."""
    a, b = os.path.realpath(a), os.path.realpath(b)
    return a == b or a.startswith(b.rstrip(os.sep) + os.sep) or b.startswith(a.rstrip(os.sep) + os.sep)


def group_alive(pgid):
    try:
        os.killpg(pgid, 0)
        return True
    except ProcessLookupError:
        return False
    except PermissionError:
        return True


def kill_group(pgid, proc):
    """TERM the group, poll up to 10 seconds, then always KILL the group."""
    try:
        os.killpg(pgid, signal.SIGTERM)
    except ProcessLookupError:
        pass
    deadline = time.monotonic() + 10
    while time.monotonic() < deadline:
        proc.poll()
        if not group_alive(pgid):
            break
        time.sleep(0.1)
    try:
        os.killpg(pgid, signal.SIGKILL)
    except (ProcessLookupError, PermissionError):
        pass
    try:
        proc.wait(timeout=5)
    except subprocess.TimeoutExpired:
        pass


def main():
    ap = Usage(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--cwd", required=True, help="where the builder runs: its clone, or the project root")
    ap.add_argument("--timeout-minutes", type=float)
    ap.add_argument("--command", help="the builder's command")
    ap.add_argument("--builders", help="the file scripts/builder_trust.py check wrote (<work>/run.json)")
    ap.add_argument("--name", help="the builder to run from --builders")
    ap.add_argument("--log", help="file for the builder's stdout and stderr")
    ap.add_argument("brief")
    ap.add_argument("handback")
    args = ap.parse_args()
    direct = (args.timeout_minutes, args.command)
    if args.builders is not None or args.name is not None:
        if any(v is not None for v in direct) or args.builders is None or args.name is None:
            ap.error("use --builders with --name, or --timeout-minutes and --command, not both")
        args.timeout_minutes, args.command, root = from_builders(ap, args.builders, args.name)
        if os.path.isdir(args.cwd) and overlaps(args.cwd, root):
            ap.error("--cwd must be the builder's clone, never inside or around the project root of --builders")
    elif any(v is None for v in direct):
        ap.error("--timeout-minutes and --command are required without --builders")
    if not (args.timeout_minutes > 0 and math.isfinite(args.timeout_minutes)) or not os.path.isdir(args.cwd):
        ap.error("--timeout-minutes must be a finite number above 0 and --cwd a directory")
    brief, handback = os.path.abspath(args.brief), os.path.abspath(args.handback)
    out = None
    if args.log:
        try:
            out = open(os.path.abspath(args.log), "ab")
        except OSError as err:
            ap.error(f"cannot open --log: {err}")

    cmd = ["sh", "-c", args.command + ' "$1" "$2"', "sh", brief, handback]
    proc = subprocess.Popen(cmd, cwd=args.cwd, start_new_session=True, stdin=subprocess.DEVNULL,
                            stdout=out, stderr=subprocess.STDOUT if out else None)
    pgid = proc.pid  # start_new_session: the leader's pid is the group id

    def on_signal(signum, _frame):
        kill_group(pgid, proc)
        print(f"builder exit: interrupted (signal {signum})", flush=True)
        sys.exit(128 + signum)

    for sig in (signal.SIGTERM, signal.SIGINT, signal.SIGHUP):
        signal.signal(sig, on_signal)

    try:
        code = proc.wait(timeout=args.timeout_minutes * 60)
    except subprocess.TimeoutExpired:
        kill_group(pgid, proc)
        print("builder exit: timeout", flush=True)
        return 124
    if group_alive(pgid):
        # The leader exited but left children behind in its group: clean them up.
        kill_group(pgid, proc)
    if code < 0:  # killed by a signal
        code = 128 - code
    print(f"builder exit: {code}", flush=True)
    return code


if __name__ == "__main__":
    sys.exit(main())

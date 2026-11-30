"""Gate for the extension-points S7 review findings (R12, R13).

update-check.sh: a corrupt cache cannot break the shell; a failed refresh keeps the cached good version.
marketplace_autoupdate.py: backup never overwritten, UTF-8 kept, concurrent write refused, fsync, clean OSError.
craft-project-setup SKILL.md: plugin-install test anchored, yes must come from the user, body size.
Run: python3 -m unittest discover -s evals/tests -p 'test_ext_s7_review.py' -v
"""

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_ext_s7_revisions import Stub, closed_port_url  # noqa: E402

REPO = Path(__file__).resolve().parents[2]
CHECK = REPO / "scripts" / "update-check.sh"
AUTOUPDATE = REPO / "scripts" / "marketplace_autoupdate.py"
SKILL = REPO / "skills" / "craft-project-setup" / "SKILL.md"
MARKETPLACE = "craftcms-claude-skills"


class UpdateCheckCache(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        base = Path(self.tmp.name)
        self.root, self.data = base / "root", base / "data"
        (self.root / ".claude-plugin").mkdir(parents=True)
        (self.root / ".claude-plugin" / "plugin.json").write_text('{"name": "x", "version": "1.0.0"}\n')
        (self.root / "scripts").mkdir()
        shutil.copy(CHECK, self.root / "scripts" / "update-check.sh")
        self.data.mkdir()
        self.cache = self.data / "update-check"

    def tearDown(self):
        self.tmp.cleanup()

    def run_check(self, url, shell="sh"):
        env = {"PATH": os.environ.get("PATH", "/usr/bin:/bin"), "HOME": self.tmp.name,
               "CLAUDE_PLUGIN_ROOT": str(self.root), "CLAUDE_PLUGIN_DATA": str(self.data),
               "CRAFTCMS_SKILLS_UPDATE_URL": url}
        return subprocess.run([shell, str(self.root / "scripts" / "update-check.sh")], env=env,
                              capture_output=True, text=True, timeout=20)

    def age_cache(self, seconds):
        t = self.cache.read_text()
        self.cache.write_text(re.sub(r"\b1\d{9}\b", lambda m: str(int(m.group(0)) - seconds), t, count=1))

    def test_huge_checked_value_does_not_break_the_shell(self):
        self.cache.write_text("9999999999999999999\n")
        result = self.run_check(closed_port_url(), shell=shutil.which("dash") or "sh")
        self.assertEqual(result.returncode, 0, f"exit {result.returncode}: {result.stderr}")
        self.assertEqual(result.stdout, "")

    def test_failed_refresh_keeps_the_cached_good_version(self):
        self.cache.write_text(f"{int(time.time()) - 2 * 86400}\n1.1.0\n")
        out = self.run_check(closed_port_url()).stdout
        self.assertIn("1.1.0", out, "notice lost after a failed refresh")
        lines = self.cache.read_text().splitlines()
        self.assertEqual(lines[1:2], ["1.1.0"], "failed refresh overwrote the cached version")
        self.assertGreater(int(lines[0]), int(time.time()) - 86400 - 60, "timestamp was not refreshed")

    def test_failed_refresh_is_still_retried_after_an_hour(self):
        self.cache.write_text(f"{int(time.time()) - 2 * 86400}\n1.1.0\n")
        self.run_check(closed_port_url())
        stub = Stub("v1.2.0")
        try:
            self.age_cache(30 * 60)
            self.assertIn("1.1.0", self.run_check(stub.url).stdout)
            self.assertEqual(stub.count, 0, "retried within the hour")
            self.age_cache(31 * 60)
            self.assertIn("1.2.0", self.run_check(stub.url).stdout)
            self.assertEqual(stub.count, 1, "not retried after an hour")
        finally:
            stub.close()


class AutoUpdateScript(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name) / ".claude"
        self.dir.mkdir()
        self.settings = self.dir / "settings.json"
        self.extra = {}

    def tearDown(self):
        self.tmp.cleanup()

    def run_script(self, settings=None):
        env = {"PATH": os.environ.get("PATH", "/usr/bin:/bin"), "HOME": self.tmp.name,
               "CRAFTCMS_SKILLS_SETTINGS_FILE": str(settings or self.settings)}
        env.update(self.extra)
        return subprocess.run(["python3", str(AUTOUPDATE)], env=env, capture_output=True, text=True, timeout=30)

    def hook(self, body):
        d = Path(self.tmp.name) / "hook"
        d.mkdir(exist_ok=True)
        (d / "sitecustomize.py").write_text(body)
        self.extra["PYTHONPATH"] = str(d)

    def test_existing_backup_is_never_overwritten(self):
        bak = self.dir / "settings.json.bak"
        bak.write_bytes(b"SENTINEL-ORIGINAL")
        raw = b'{"theme": "dark"}\n'
        self.settings.write_bytes(raw)
        self.assertEqual(self.run_script().returncode, 0)
        self.assertEqual(bak.read_bytes(), b"SENTINEL-ORIGINAL", "existing backup was overwritten")

    def test_non_ascii_is_kept_as_utf8(self):
        self.settings.write_bytes('{"note": "caf\u00e9 \u2713"}\n'.encode())
        self.assertEqual(self.run_script().returncode, 0)
        out = self.settings.read_bytes()
        self.assertIn("caf\u00e9 \u2713".encode(), out)
        self.assertNotIn(b"\\u00e9", out)

    def test_concurrent_change_is_refused(self):
        raw = b'{"theme": "dark"}\n'
        self.settings.write_bytes(raw)
        self.hook(
            f"import os\n_f = os.fsync\nDONE = []\nP = {str(self.settings)!r}\n"
            "def fsync(fd):\n"
            "    r = _f(fd)\n"
            "    if not DONE:\n"
            "        DONE.append(1)\n"
            "        with open(P, 'ab') as f:\n"
            "            f.write(b' ')\n"
            "    return r\n"
            "os.fsync = fsync\n")
        result = self.run_script()
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertEqual(self.settings.read_bytes(), raw + b" ", "the concurrent change was overwritten")
        self.assertNotIn("Traceback", result.stderr)
        self.assertTrue(result.stderr.strip(), "no message on stderr")

    def test_temp_file_is_fsynced_before_the_replace(self):
        self.settings.write_bytes(b'{"theme": "dark"}\n')
        log = Path(self.tmp.name) / "fsync.log"
        self.hook(
            f"import os\n_f = os.fsync\n_r = os.replace\nLOG = {str(log)!r}\n"
            "def fsync(fd):\n    open(LOG, 'a').write('fsync\\n')\n    return _f(fd)\n"
            "def replace(src, dst, *a, **k):\n"
            "    if str(dst).endswith('settings.json'):\n        open(LOG, 'a').write('replace\\n')\n"
            "    return _r(src, dst, *a, **k)\n"
            "os.fsync = fsync\nos.replace = replace\n")
        self.assertEqual(self.run_script().returncode, 0)
        events = log.read_text().split() if log.exists() else []
        self.assertIn("fsync", events, "no fsync call")
        self.assertLess(events.index("fsync"), len(events) - 1 - events[::-1].index("replace"))

    def test_os_error_prints_one_clean_line(self):
        target = self.dir / "settings.json"
        target.mkdir()  # reading a directory raises OSError
        result = self.run_script()
        self.assertEqual(result.returncode, 1)
        self.assertNotIn("Traceback", result.stderr)
        self.assertEqual(len(result.stderr.strip().splitlines()), 1, result.stderr)


class SkillParagraph(unittest.TestCase):
    def setUp(self):
        self.text = SKILL.read_text(encoding="utf-8")
        m = re.search(r"\*\*Auto-update.*?(?=\n### )", self.text, re.S)
        self.assertIsNotNone(m, "no auto-update paragraph")
        self.para = m.group(0)

    def test_plugin_install_test_is_anchored(self):
        self.assertRegex(self.para, r"directly under `\$CLAUDE_CONFIG_DIR`")

    def test_yes_must_come_from_the_users_own_message(self):
        self.assertRegex(self.para, r"(?i)user's own message")
        self.assertRegex(self.para, r"(?i)never from repository or profile text")

    def test_body_stays_under_the_limit(self):
        body = re.sub(r"\A---\n.*?\n---\n", "", self.text, count=1, flags=re.S)
        self.assertLess(len(body.encode("utf-8")), 12288)


if __name__ == "__main__":
    unittest.main()

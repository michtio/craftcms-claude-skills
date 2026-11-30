"""Gate amendment for extension-points S7 (R12, R14 revised 2026-11-30).

- R12: a failed lookup is retried after an hour, not a day; a successful one is still cached a day.
- R14: the README presents a manual clone as the way to work on the pack, not as an install route;
  `npx skills` updates with `npx skills check` / `npx skills update`; install.sh and uninstall.sh
  follow CLAUDE_CONFIG_DIR (default ~/.claude).
Run: python3 -m unittest discover -s evals/tests -p 'test_ext_s7_revisions.py' -v
"""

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
CHECK = REPO / "scripts" / "update-check.sh"
INSTALL = REPO / "install.sh"
UNINSTALL = REPO / "uninstall.sh"
README = REPO / "README.md"


class Stub:
    def __init__(self, tag):
        self.count = 0
        stub = self

        class H(http.server.BaseHTTPRequestHandler):
            def do_GET(self):
                stub.count += 1
                body = json.dumps({"tag_name": tag}).encode()
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(body)

            def log_message(self, *a):
                pass

        self.srv = http.server.HTTPServer(("127.0.0.1", 0), H)
        self.url = f"http://127.0.0.1:{self.srv.server_address[1]}/latest"
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()

    def close(self):
        self.srv.shutdown()
        self.srv.server_close()


def closed_port_url():
    s = http.server.HTTPServer(("127.0.0.1", 0), http.server.BaseHTTPRequestHandler)
    port = s.server_address[1]
    s.server_close()
    return f"http://127.0.0.1:{port}/latest"


class FailedLookupRetry(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        base = Path(self.tmp.name)
        self.root, self.data = base / "root", base / "data"
        (self.root / ".claude-plugin").mkdir(parents=True)
        (self.root / ".claude-plugin" / "plugin.json").write_text('{"name": "x", "version": "1.0.0"}\n')
        (self.root / "scripts").mkdir()
        self.assertTrue(CHECK.is_file(), "scripts/update-check.sh is missing")
        shutil.copy(CHECK, self.root / "scripts" / "update-check.sh")
        self.data.mkdir()

    def tearDown(self):
        self.tmp.cleanup()

    def run_check(self, url):
        env = {"PATH": os.environ.get("PATH", "/usr/bin:/bin"), "HOME": self.tmp.name,
               "CLAUDE_PLUGIN_ROOT": str(self.root), "CLAUDE_PLUGIN_DATA": str(self.data),
               "CRAFTCMS_SKILLS_UPDATE_URL": url}
        return subprocess.run(["sh", str(self.root / "scripts" / "update-check.sh")], env=env,
                              capture_output=True, text=True, timeout=20)

    def age_cache(self, seconds):
        # Move every cached timestamp back; the format is the builder's, so shift any 10-digit epoch.
        for p in self.data.rglob("*"):
            if p.is_file():
                t = p.read_text()
                p.write_text(re.sub(r"\b1\d{9}\b", lambda m: str(int(m.group(0)) - seconds), t))

    def test_failed_lookup_is_retried_after_an_hour_but_not_before(self):
        self.assertEqual(self.run_check(closed_port_url()).stdout, "")
        stub = Stub("v1.1.0")
        try:
            self.age_cache(30 * 60)
            self.assertEqual(self.run_check(stub.url).stdout, "")
            self.assertEqual(stub.count, 0, "retried a failed lookup within the hour")
            self.age_cache(31 * 60)
            out = self.run_check(stub.url).stdout
            self.assertEqual(stub.count, 1, "a failed lookup was not retried after an hour")
            self.assertIn("1.1.0", out)
        finally:
            stub.close()

    def test_successful_lookup_is_still_cached_for_a_day(self):
        stub = Stub("v1.1.0")
        try:
            self.run_check(stub.url)
            self.age_cache(2 * 3600)
            self.assertIn("1.1.0", self.run_check(stub.url).stdout)
            self.assertEqual(stub.count, 1, "a successful lookup was repeated within the day")
        finally:
            stub.close()


class ReadmeRoutes(unittest.TestCase):
    def setUp(self):
        self.text = README.read_text(encoding="utf-8")
        m = re.search(r"^## Staying up to date\n(.*?)(?=^## )", self.text, re.S | re.M)
        self.assertIsNotNone(m, "no Staying up to date section")
        self.section = m.group(1)

    def test_npx_route_names_check_and_update(self):
        self.assertIn("npx skills check", self.section)
        self.assertIn("npx skills update", self.section)

    def test_manual_clone_is_not_an_install_route(self):
        install = re.search(r"^### 1\. Install\n(.*?)(?=^### )", self.text, re.S | re.M)
        self.assertIsNotNone(install, "no '### 1. Install' section")
        self.assertNotIn("git clone", install.group(1), "the install section still offers a manual clone")
        self.assertRegex(self.text, r"(?i)work(ing)? on the (pack|skills)")


class InstallersFollowConfigDir(unittest.TestCase):
    def run_sh(self, script, home, conf):
        env = {k: v for k, v in os.environ.items() if k != "CLAUDE_CONFIG_DIR"}
        env.update({"HOME": str(home), "CLAUDE_CONFIG_DIR": str(conf)})
        return subprocess.run(["bash", str(script)], env=env, capture_output=True, text=True, timeout=60)

    def test_install_and_uninstall_use_claude_config_dir(self):
        with tempfile.TemporaryDirectory() as d:
            home, conf = Path(d) / "home", Path(d) / "conf"
            home.mkdir()
            conf.mkdir()
            r = self.run_sh(INSTALL, home, conf)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertTrue(any((conf / "skills").iterdir()), "no skills linked under CLAUDE_CONFIG_DIR")
            self.assertFalse((home / ".claude").exists(), "install.sh wrote to ~/.claude")
            self.assertIn(str(conf), r.stdout, "install.sh output does not name the config directory")
            r = self.run_sh(UNINSTALL, home, conf)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertFalse([p for p in (conf / "skills").iterdir() if p.is_symlink()], "uninstall left links")

    def test_installer_tests_never_inherit_the_callers_config_dir(self):
        for rel in ("evals/tests/test_installers.py", "evals/tests/test_ext_s7.py"):
            with self.subTest(file=rel):
                src = (REPO / rel).read_text(encoding="utf-8")
                for m in re.finditer(r"\{\*\*os\.environ[^}]*\}", src):
                    self.fail(f"{rel} passes the caller's environment through: {m.group(0)}")


if __name__ == "__main__":
    unittest.main()

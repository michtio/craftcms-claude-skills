"""The profile schema refuses a builder name outside ^[A-Za-z0-9._-]{1,64}$ (learning-loop L6, decisions 2026-12-12).

The schema file is the one the Laravel pack ships, byte for byte, so `scripts/profile_check.py`
must enforce its `pattern` keyword; the builder name rule then matches `scripts/builders_check.py`.
"""

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
FIXTURES = REPO / "evals/fixtures/profile"


def run(*args):
    return subprocess.run([sys.executable, str(REPO / "scripts/profile_check.py"), *args],
                          capture_output=True, text=True, cwd=REPO)


class BuilderNamePattern(unittest.TestCase):
    def test_schema_gives_the_builder_name_a_pattern(self):
        import json
        schema = json.loads((REPO / "schema/skills-profile.schema.json").read_text())
        name = schema["properties"]["builders"]["items"]["properties"]["name"]
        self.assertEqual(name.get("pattern"), "^[A-Za-z0-9._-]{1,64}$")

    def test_bad_builder_name_is_refused(self):
        r = run(str(FIXTURES / "invalid-builder-bad-name.json"))
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        self.assertIn("builders[0].name", r.stdout)

    def test_valid_profile_still_passes(self):
        r = run(str(FIXTURES / "valid.json"))
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def test_name_longer_than_64_is_refused_and_64_passes(self):
        with tempfile.TemporaryDirectory() as tmp:
            for length, code in ((64, 0), (65, 1)):
                f = Path(tmp) / f"p{length}.json"
                f.write_text('{"version": 1, "builders": [{"name": "%s", "command": "x"}]}' % ("a" * length))
                self.assertEqual(run(str(f)).returncode, code, length)

    def test_trailing_newline_in_name_is_refused(self):
        # `$` in a Python re.search matches before a final newline; JSON Schema's does not.
        with tempfile.TemporaryDirectory() as tmp:
            f = Path(tmp) / "nl.json"
            f.write_text('{"version": 1, "builders": [{"name": "ok\\n", "command": "x"}]}')
            self.assertEqual(run(str(f)).returncode, 1)


if __name__ == "__main__":
    unittest.main()

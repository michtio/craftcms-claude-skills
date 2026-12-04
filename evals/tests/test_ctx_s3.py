"""Gate tests: context optimisation S3 (pack part), vendor claims and probes.

Spec: internal-docs/specs/2026-11-30-context-optimisation (R1 and AC1, the vendor-claim and probe
parts only; the playground's `engines` and `branch` targets ship separately).

  R1/AC1  scripts/vendor_claim.py [--project DIR] <Class>[::<method>]  (stdlib, host, read-only)
          PSR-4 from DIR/vendor/composer/installed.json (relative to DIR/vendor/<package>/) and the
          root DIR/composer.json (relative to DIR). Single or double backslashes accepted.
          Class only: `<path relative to DIR>:<declaration line>`. With a method: the line of
          `function <method>(` in the class, else follow `extends` (resolved through namespace and
          `use`) and then `use` traits; print the declaring file and line. Exactly one stdout line.
          Not found: one line starting `not found:`, exit 1. Success exit 0. Never a traceback.
  R1/AC1  scripts/probe.sh [--project DIR] <file.php>  (POSIX sh)
          Pin: DIR/phpunit.xml, else DIR/phpunit.xml.dist, `<env name="CRAFT_DB_DATABASE" value="X"`,
          X differs from the dev database (CRAFT_DB_DATABASE in DIR/.env, else DIR/.ddev/.env.web,
          else `db`). Otherwise `refused:`, exit 2, no ddev call. Pinned: runs
          `ddev exec --dir /var/www/html env CRAFT_DB_DATABASE=X php craft exec '<statement>'`
          (statement prints `engine: ` + getDriverName() and requires /var/www/html/<file>), passes
          output through and exits with ddev's code. Missing file or `..` escape: refused, exit 2.
          Never runs php on the host.

Run: python3 -m unittest evals.tests.test_ctx_s3
"""

import hashlib
import json
import os
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
CLAIM = REPO / "scripts" / "vendor_claim.py"
PROBE = REPO / "scripts" / "probe.sh"


# =========================================================================
# Helpers
# =========================================================================

ENTRY_PHP = """<?php
/**
 * @link https://craftcms.com/
 */

namespace craft\\elements;

use craft\\base\\Element;
use craft\\helpers\\Db;

/**
 * The class Entry is a fixture; this docblock mentions it before the declaration.
 */
class Entry extends Element
{
    /**
     * Not afterSave: a decoy with the same prefix.
     */
    public function afterSaveHook(): void
    {
    }

    public function beforeSave(bool $isNew): bool
    {
        return true;
    }
}
"""

ELEMENT_PHP = """<?php

namespace craft\\base;

use craft\\helpers\\ArrayHelper;

/**
 * Element is the base class for elements.
 */
abstract class Element implements ElementInterface
{
    use ElementTrait;

    public function beforeSave(bool $isNew): bool
    {
        return false;
    }

    public function afterSave(bool $isNew): void
    {
    }
}
"""

TRAIT_PHP = """<?php

namespace craft\\base;

/**
 * ElementTrait fixture.
 */
trait ElementTrait
{
    public ?int $id = null;

    public function getTraitOnly(): ?string
    {
        return null;
    }
}
"""

INTERFACE_PHP = """<?php

namespace craft\\base;

interface ElementInterface
{
    public function afterSave(bool $isNew): void;
}
"""

MODULE_PHP = """<?php

namespace modules;

use yii\\base\\Module as BaseModule;

/**
 * Site module.
 */
class Module extends BaseModule
{
    public function init(): void
    {
    }
}
"""


def line_of(text, needle):
    """1-based line number of the only line in text that contains needle."""
    hits = [i + 1 for i, ln in enumerate(text.splitlines()) if needle in ln]
    assert len(hits) == 1, (needle, hits)
    return hits[0]


def build_project(root, vendor=True, root_psr4=True):
    """A fake Craft project: vendor/craftcms/cms (psr-4 craft\\ -> src/) and a root module."""
    root = Path(root)
    root.mkdir(parents=True, exist_ok=True)
    if vendor:
        cms = root / "vendor" / "craftcms" / "cms"
        (cms / "src" / "elements").mkdir(parents=True)
        (cms / "src" / "base").mkdir(parents=True)
        (cms / "src" / "elements" / "Entry.php").write_text(ENTRY_PHP, encoding="utf-8")
        (cms / "src" / "base" / "Element.php").write_text(ELEMENT_PHP, encoding="utf-8")
        (cms / "src" / "base" / "ElementTrait.php").write_text(TRAIT_PHP, encoding="utf-8")
        (cms / "src" / "base" / "ElementInterface.php").write_text(INTERFACE_PHP, encoding="utf-8")
        (root / "vendor" / "composer").mkdir(parents=True)
        installed = {
            "packages": [
                {"name": "yiisoft/yii2", "autoload": {"psr-4": {"yii\\": ""}}},
                {"name": "craftcms/cms", "autoload": {"psr-4": {"craft\\": "src/"}}},
            ],
            "dev": True,
        }
        (root / "vendor" / "composer" / "installed.json").write_text(
            json.dumps(installed, indent=4), encoding="utf-8")
    if root_psr4:
        (root / "modules").mkdir()
        (root / "modules" / "Module.php").write_text(MODULE_PHP, encoding="utf-8")
        (root / "composer.json").write_text(json.dumps(
            {"require": {"craftcms/cms": "^5.0"}, "autoload": {"psr-4": {"modules\\": "modules/"}}},
            indent=4), encoding="utf-8")
    return root


def snapshot(root):
    """Every path under root with type, size, mtime and content hash."""
    out = {}
    for p in sorted(Path(root).rglob("*")):
        st = p.stat()
        digest = hashlib.sha256(p.read_bytes()).hexdigest() if p.is_file() else None
        out[str(p.relative_to(root))] = (p.is_dir(), st.st_size, st.st_mtime_ns, digest)
    return out


def run_claim(args, cwd):
    env = dict(os.environ)
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    return subprocess.run(["python3", str(CLAIM), *args], cwd=cwd, env=env,
                          capture_output=True, text=True, timeout=60)


class Shape:
    """Assertions every run shares: one stdout line, no traceback."""

    def assert_one_line(self, r):
        self.assertNotIn("Traceback", r.stderr, r.stderr)
        self.assertNotIn("Traceback", r.stdout, r.stdout)
        lines = [ln for ln in r.stdout.splitlines() if ln.strip()]
        self.assertEqual(len(lines), 1,
                         f"expected exactly one stdout line, got {r.stdout!r} (stderr {r.stderr!r})")
        self.assertEqual(r.stdout.strip(), lines[0].strip())
        return lines[0].strip()


# =========================================================================
# R1/AC1: vendor_claim.py
# =========================================================================

ENTRY_REL = "vendor/craftcms/cms/src/elements/Entry.php"
ELEMENT_REL = "vendor/craftcms/cms/src/base/Element.php"
TRAIT_REL = "vendor/craftcms/cms/src/base/ElementTrait.php"
MODULE_REL = "modules/Module.php"


class VendorClaim(Shape, unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="ctx-s3-claim-"))
        self.project = build_project(self.tmp / "project")

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def claim(self, target, project=None, cwd=None):
        args = ["--project", str(project or self.project), target]
        return run_claim(args, cwd or self.tmp)

    def assert_found(self, r, rel, line):
        out = self.assert_one_line(r)
        self.assertEqual(r.returncode, 0, out + " / " + r.stderr)
        self.assertEqual(out, f"{rel}:{line}")

    def assert_not_found(self, r):
        out = self.assert_one_line(r)
        self.assertTrue(out.startswith("not found:"), out)
        self.assertEqual(r.returncode, 1, out)

    def test_script_exists(self):
        self.assertTrue(CLAIM.is_file(), f"{CLAIM} missing")

    def test_class_only_gives_declaration_line(self):
        r = self.claim("craft\\elements\\Entry")
        self.assert_found(r, ENTRY_REL, line_of(ENTRY_PHP, "class Entry extends Element"))

    def test_abstract_class_declaration_line(self):
        r = self.claim("craft\\base\\Element")
        self.assert_found(r, ELEMENT_REL, line_of(ELEMENT_PHP, "abstract class Element"))

    def test_trait_declaration_line(self):
        r = self.claim("craft\\base\\ElementTrait")
        self.assert_found(r, TRAIT_REL, line_of(TRAIT_PHP, "trait ElementTrait"))

    def test_method_declared_in_class(self):
        r = self.claim("craft\\elements\\Entry::beforeSave")
        self.assert_found(r, ENTRY_REL, line_of(ENTRY_PHP, "function beforeSave("))

    def test_method_only_in_parent_resolved_through_use(self):
        # AC1's own example: Entry::afterSave is declared in the parent Element.
        r = self.claim("craft\\elements\\Entry::afterSave")
        self.assert_found(r, ELEMENT_REL, line_of(ELEMENT_PHP, "function afterSave("))

    def test_method_only_in_trait(self):
        r = self.claim("craft\\elements\\Entry::getTraitOnly")
        self.assert_found(r, TRAIT_REL, line_of(TRAIT_PHP, "function getTraitOnly("))

    def test_method_in_trait_of_the_class_itself(self):
        r = self.claim("craft\\base\\Element::getTraitOnly")
        self.assert_found(r, TRAIT_REL, line_of(TRAIT_PHP, "function getTraitOnly("))

    def test_double_backslash_form(self):
        r = self.claim("craft\\\\elements\\\\Entry::afterSave")
        self.assert_found(r, ELEMENT_REL, line_of(ELEMENT_PHP, "function afterSave("))

    def test_double_backslash_class_only(self):
        r = self.claim("craft\\\\elements\\\\Entry")
        self.assert_found(r, ENTRY_REL, line_of(ENTRY_PHP, "class Entry extends Element"))

    def test_root_composer_psr4_class(self):
        r = self.claim("modules\\Module")
        self.assert_found(r, MODULE_REL, line_of(MODULE_PHP, "class Module extends"))

    def test_root_composer_psr4_method(self):
        r = self.claim("modules\\Module::init")
        self.assert_found(r, MODULE_REL, line_of(MODULE_PHP, "function init("))

    def test_project_defaults_to_current_directory(self):
        r = run_claim(["craft\\elements\\Entry::afterSave"], self.project)
        self.assert_found(r, ELEMENT_REL, line_of(ELEMENT_PHP, "function afterSave("))

    def test_class_not_in_map(self):
        self.assert_not_found(self.claim("acme\\nowhere\\Thing"))

    def test_class_in_map_but_file_missing(self):
        self.assert_not_found(self.claim("craft\\elements\\Asset"))

    def test_method_missing_everywhere(self):
        self.assert_not_found(self.claim("craft\\elements\\Entry::noSuchMethod"))

    def test_no_vendor_dir(self):
        bare = self.tmp / "bare"
        bare.mkdir()
        (bare / "composer.json").write_text('{"require": {"craftcms/cms": "^5.0"}}', encoding="utf-8")
        self.assert_not_found(self.claim("craft\\elements\\Entry::afterSave", project=bare))

    def test_never_writes(self):
        self.assertTrue(CLAIM.is_file(), f"{CLAIM} missing")
        before = snapshot(self.project)
        for target in ("craft\\elements\\Entry", "craft\\elements\\Entry::afterSave",
                       "craft\\elements\\Entry::getTraitOnly", "acme\\Nope", "modules\\Module::init"):
            self.claim(target)
            run_claim([target], self.project)
        self.assertEqual(snapshot(self.project), before)

    def test_standard_library_only(self):
        self.assertTrue(CLAIM.is_file(), f"{CLAIM} missing")
        src = CLAIM.read_text(encoding="utf-8")
        imported = set()
        for m in re.finditer(r"^\s*(?:from\s+([\w.]+)\s+import|import\s+([\w., ]+))", src, re.M):
            names = m.group(1) or m.group(2)
            for name in names.split(","):
                imported.add(name.strip().split(" ")[0].split(".")[0])
        imported.discard("")
        import sys
        stdlib = getattr(sys, "stdlib_module_names", None)
        if stdlib is None:
            self.skipTest("sys.stdlib_module_names needs Python 3.10+")
        self.assertEqual({n for n in imported if n not in stdlib and n != "__future__"}, set())


# =========================================================================
# R1/AC1: probe.sh
# =========================================================================

FAKE_DDEV = """#!/bin/sh
for a in "$@"; do printf '%s\\0' "$a" >> "$FAKE_DDEV_LOG"; done
printf '%s\\0' '--END--' >> "$FAKE_DDEV_LOG"
echo "engine: mysql"
exit "${FAKE_DDEV_EXIT:-0}"
"""

FAKE_PHP = """#!/bin/sh
echo called >> "$FAKE_PHP_LOG"
exit 0
"""


def phpunit_xml(db):
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<phpunit bootstrap="tests/bootstrap.php">
    <php>
        <env name="CRAFT_ENVIRONMENT" value="test"/>
        <env name="CRAFT_DB_DATABASE" value="{db}"/>
    </php>
</phpunit>
"""


class Probe(Shape, unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="ctx-s3-probe-"))
        self.project = self.tmp / "project"
        (self.project / "tests").mkdir(parents=True)
        (self.project / "tests" / "probe.php").write_text("<?php\necho 'probe';\n", encoding="utf-8")
        (self.tmp / "outside.php").write_text("<?php\necho 'outside';\n", encoding="utf-8")
        self.bin = self.tmp / "bin"
        self.bin.mkdir()
        for name, body in (("ddev", FAKE_DDEV), ("php", FAKE_PHP)):
            p = self.bin / name
            p.write_text(body, encoding="utf-8")
            p.chmod(0o755)
        self.ddev_log = self.tmp / "ddev.log"
        self.php_log = self.tmp / "php.log"

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    # Helpers
    # -------------------------------------------------------------------------

    def write(self, rel, text):
        p = self.project / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")

    def probe(self, file="tests/probe.php", exit_code=0, use_cwd=False):
        env = dict(os.environ)
        env.update({
            "PATH": f"{self.bin}{os.pathsep}{env.get('PATH', '')}",
            "FAKE_DDEV_LOG": str(self.ddev_log),
            "FAKE_DDEV_EXIT": str(exit_code),
            "FAKE_PHP_LOG": str(self.php_log),
        })
        env.pop("CRAFT_DB_DATABASE", None)
        args = ["sh", str(PROBE)] + ([] if use_cwd else ["--project", str(self.project)]) + [file]
        return subprocess.run(args, cwd=self.project if use_cwd else self.tmp, env=env,
                              capture_output=True, text=True, timeout=60)

    def ddev_calls(self):
        if not self.ddev_log.exists():
            return []
        calls, cur = [], []
        for arg in self.ddev_log.read_text(encoding="utf-8").split("\0")[:-1]:
            if arg == "--END--":
                calls.append(cur)
                cur = []
            else:
                cur.append(arg)
        return calls

    def assert_refused(self, r):
        self.assertTrue(PROBE.is_file(), f"{PROBE} missing")
        out = self.assert_one_line(r)
        self.assertTrue(out.startswith("refused:"), out)
        self.assertEqual(r.returncode, 2, out)
        self.assertEqual(self.ddev_calls(), [], "ddev must not be called on refusal")
        self.assertFalse(self.php_log.exists(), "host php must never run")
        return out

    def assert_ran(self, r, db, file="tests/probe.php"):
        self.assertTrue(PROBE.is_file(), f"{PROBE} missing")
        self.assertNotIn("refused:", r.stdout + r.stderr)
        calls = self.ddev_calls()
        self.assertEqual(len(calls), 1, f"expected one ddev call, got {calls!r}")
        argv = calls[0]
        joined = " ".join(argv)
        self.assertEqual(argv[0], "exec", argv)
        self.assertIn("--dir /var/www/html", joined)
        self.assertIn(f"CRAFT_DB_DATABASE={db}", argv)
        self.assertIn("craft exec", joined)
        statements = [a for a in argv if "getDriverName" in a]
        self.assertEqual(len(statements), 1, argv)
        self.assertIn("engine: ", statements[0])
        self.assertIn(f"/var/www/html/{file}", statements[0])
        self.assertIn("engine:", r.stdout)
        self.assertFalse(self.php_log.exists(), "host php must never run")
        return argv

    # Refusals
    # -------------------------------------------------------------------------

    def test_no_phpunit_file_refuses(self):
        self.write(".env", "CRAFT_DB_DATABASE=db\n")
        out = self.assert_refused(self.probe())
        self.assertIn("pin", out.lower())

    def test_phpunit_without_db_pin_refuses(self):
        self.write("phpunit.xml.dist", '<phpunit><php><env name="CRAFT_ENVIRONMENT" value="test"/></php></phpunit>\n')
        self.assert_refused(self.probe())

    def test_pin_equals_dotenv_refuses(self):
        self.write(".env", "CRAFT_ENVIRONMENT=dev\nCRAFT_DB_DATABASE=db_test\n")
        self.write("phpunit.xml.dist", phpunit_xml("db_test"))
        out = self.assert_refused(self.probe())
        self.assertIn("db_test", out)

    def test_pin_equals_env_web_when_dotenv_has_none_refuses(self):
        self.write(".env", "CRAFT_ENVIRONMENT=dev\n")
        self.write(".ddev/.env.web", "CRAFT_DB_DATABASE=db_test\n")
        self.write("phpunit.xml.dist", phpunit_xml("db_test"))
        self.assert_refused(self.probe())

    def test_pin_equals_default_db_refuses(self):
        self.write("phpunit.xml.dist", phpunit_xml("db"))
        self.assert_refused(self.probe())

    def test_phpunit_xml_overrides_dist_to_refuse(self):
        self.write(".env", "CRAFT_DB_DATABASE=db\n")
        self.write("phpunit.xml.dist", phpunit_xml("db_test"))
        self.write("phpunit.xml", phpunit_xml("db"))
        self.assert_refused(self.probe())

    def test_missing_file_refuses(self):
        self.write(".env", "CRAFT_DB_DATABASE=db\n")
        self.write("phpunit.xml.dist", phpunit_xml("db_test"))
        self.assert_refused(self.probe(file="tests/nope.php"))

    def test_dotdot_escape_refuses(self):
        self.write(".env", "CRAFT_DB_DATABASE=db\n")
        self.write("phpunit.xml.dist", phpunit_xml("db_test"))
        self.assert_refused(self.probe(file="../outside.php"))

    def test_nested_dotdot_escape_refuses(self):
        self.write(".env", "CRAFT_DB_DATABASE=db\n")
        self.write("phpunit.xml.dist", phpunit_xml("db_test"))
        self.assert_refused(self.probe(file="tests/../../outside.php"))

    # Runs
    # -------------------------------------------------------------------------

    def test_pinned_runs_through_ddev(self):
        self.write(".env", "CRAFT_DB_DATABASE=db\n")
        self.write("phpunit.xml.dist", phpunit_xml("db_test"))
        r = self.probe()
        self.assert_ran(r, "db_test")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def test_pinned_without_env_files_uses_default_db(self):
        self.write("phpunit.xml.dist", phpunit_xml("db_test"))
        r = self.probe()
        self.assert_ran(r, "db_test")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def test_phpunit_xml_overrides_dist_to_run(self):
        self.write(".env", "CRAFT_DB_DATABASE=db\n")
        self.write("phpunit.xml.dist", phpunit_xml("db"))
        self.write("phpunit.xml", phpunit_xml("db_pin"))
        r = self.probe()
        self.assert_ran(r, "db_pin")

    def test_dotenv_wins_over_env_web(self):
        # .env names the dev database, so a pin equal to .env.web's value is still allowed.
        self.write(".env", "CRAFT_DB_DATABASE=db\n")
        self.write(".ddev/.env.web", "CRAFT_DB_DATABASE=db_test\n")
        self.write("phpunit.xml.dist", phpunit_xml("db_test"))
        self.assert_ran(self.probe(), "db_test")

    def test_exit_code_passes_through(self):
        self.write(".env", "CRAFT_DB_DATABASE=db\n")
        self.write("phpunit.xml.dist", phpunit_xml("db_test"))
        r = self.probe(exit_code=5)
        self.assert_ran(r, "db_test")
        self.assertEqual(r.returncode, 5)

    def test_project_defaults_to_current_directory(self):
        self.write(".env", "CRAFT_DB_DATABASE=db\n")
        self.write("phpunit.xml.dist", phpunit_xml("db_test"))
        r = self.probe(use_cwd=True)
        self.assert_ran(r, "db_test")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    # Static
    # -------------------------------------------------------------------------

    def test_no_bare_host_php(self):
        self.assertTrue(PROBE.is_file(), f"{PROBE} missing")
        src = PROBE.read_text(encoding="utf-8").replace("\\\n", " ")
        offenders = []
        for n, ln in enumerate(src.splitlines(), 1):
            code = ln.strip()
            if code.startswith("#"):
                continue
            if re.search(r"(?<![\w./<?-])php(?![\w.-])", code) and "ddev" not in code:
                offenders.append(f"{n}: {ln}")
        self.assertEqual(offenders, [], "php outside the ddev command")

    def test_posix_sh_syntax(self):
        self.assertTrue(PROBE.is_file(), f"{PROBE} missing")
        r = subprocess.run(["sh", "-n", str(PROBE)], capture_output=True, text=True, timeout=30)
        self.assertEqual(r.returncode, 0, r.stderr)
        first = PROBE.read_text(encoding="utf-8").splitlines()[0]
        self.assertNotIn("bash", first)


if __name__ == "__main__":
    unittest.main()

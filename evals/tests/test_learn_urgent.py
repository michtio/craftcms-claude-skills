"""Gate for the urgent learnings #73, #74 and #77: the pack text states the real
craft-pest boot order, the silent phpunit.xml.dist skip, and the
savePluginSettings() data loss for locked inputs and partial saves.

Sources: markhuot/craft-pest-core 3.2.2 src/pest/InstallsCraft.php
(handleArguments, loadPhpunitXmlEnvironmentVariables), pestphp/pest 3.8.4
src/Kernel.php (plugins run before PHPUnit's Application::run), craftcms/cms
5.12.6 src/services/Config.php (CRAFT_DB_* env overrides merged after the
config file) and src/services/Plugins.php (savePluginSettings()).
Run: python3 -m unittest discover -s evals/tests -p 'test_learn_urgent.py' -v
"""

import re
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
ISOLATION = REPO / "skills/craft-pest/references/isolation.md"
PEST_SKILL = REPO / "skills/craft-pest/SKILL.md"
CI = REPO / "skills/craft-pest/references/ci.md"
CP = REPO / "skills/craftcms/references/cp.md"


def read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


class BootOrder73(unittest.TestCase):
    """#73: tests/bootstrap.php runs after craft-pest has booted and installed Craft."""

    def test_no_claim_that_the_bootstrap_pin_runs_before_craft_boots(self):
        for path in (ISOLATION, CI, PEST_SKILL):
            text = read(path)
            self.assertIsNone(re.search(r"BEFORE Craft boots", text), path)
            self.assertIsNone(re.search(r"must happen \*\*before Craft boots\*\*", text), path)
            self.assertIsNone(re.search(r"bootstrap pins win \(set last, before Craft boots\)", text), path)
            self.assertIsNone(re.search(r"pinned before Craft boots \| `tests/bootstrap\.php`", text), path)

    def test_isolation_states_the_order(self):
        text = read(ISOLATION)
        self.assertRegex(text, r"handleArguments\(\)[\s\S]{0,600}before PHPUnit loads `tests/bootstrap\.php`")

    def test_early_guard_lives_in_config_db_and_checks_dsn_and_url(self):
        text = read(ISOLATION)
        self.assertRegex(text, r"config/db\.php")
        self.assertRegex(text, r"CRAFT_DB_DSN")
        self.assertRegex(text, r"CRAFT_DB_URL")

    def test_checklist_puts_the_first_pins_in_the_xml_and_config_db(self):
        text = read(PEST_SKILL)
        self.assertRegex(text, r"\| [^|\n]*guard[^|\n]*\| `config/db\.php` \|")


class SilentXmlSkip74(unittest.TestCase):
    """#74: an unparsable phpunit.xml.dist is skipped silently."""

    def test_isolation_names_the_silent_skip_and_the_check(self):
        text = read(ISOLATION)
        self.assertRegex(text, r"simplexml_load_file\(\)")
        self.assertRegex(text, r"xmllint --noout phpunit\.xml\.dist")
        self.assertRegex(text, r"`--`[^\n]{0,80}XML comment")

    def test_checklist_and_ci_validate_the_xml(self):
        self.assertRegex(read(PEST_SKILL), r"xmllint --noout")
        self.assertRegex(read(CI), r"xmllint --noout phpunit\.xml\.dist")


class PartialSettingsSave77(unittest.TestCase):
    """#77: savePluginSettings() writes only the keys it is given."""

    def test_locked_inputs_are_captured_and_restored(self):
        text = read(CP)
        self.assertRegex(text, r"beforeSaveSettings\(\)")
        self.assertRegex(text, r"afterSaveSettings\(\)")
        self.assertRegex(text, r"`disabled`[^\n]{0,200}not posted")

    def test_scripts_merge_over_the_stored_settings(self):
        text = read(CP)
        # The working config (default second argument), not the YAML files:
        # ProjectConfig::get($path, true) reads the external config at 5.12.6.
        self.assertRegex(text, r"getProjectConfig\(\)->get\('plugins\.my-plugin\.settings'\)")
        self.assertIsNone(re.search(r"get\(['\"]plugins\.[^'\"]*\.settings['\"], true\)", text))


class ReviewFindings118(unittest.TestCase):
    """Review of #118: what tests/bootstrap.php can and cannot do once Craft is booted."""

    def test_bootstrap_guard_checks_the_live_connection(self):
        text = read(ISOLATION)
        # The old guard read App::env() right after pinning it: always true.
        self.assertIsNone(re.search(r"\$db = App::env\('CRAFT_DB_DATABASE'\);\nif \(\$db !== 'db_test'\)", text))
        self.assertRegex(text, r"// tests/bootstrap\.php[\s\S]{0,500}SELECT DATABASE\(\)")

    def test_plugin_install_example_lives_in_the_bootstrap(self):
        text = read(ISOLATION)
        self.assertNotIn("// tests/Pest.php (or the tail of a custom bootstrap)", text)
        self.assertRegex(text, r"// tests/bootstrap\.php[^\n]*\n[\s\S]{0,700}installPlugin\(\$handle\)")

    def test_dsn_pin_reaches_the_install(self):
        self.assertRegex(read(PEST_SKILL), r"\| `DB_DSN` pinned[^\n]*\| `phpunit\.xml\.dist`")

    def test_locked_input_snippet_uses_a_named_plugin_class(self):
        self.assertNotIn("// src/Plugin.php", read(CP))


if __name__ == "__main__":
    unittest.main()

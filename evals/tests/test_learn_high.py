"""Gate for the high-priority learnings #80, #90, #98, #104, #113 and #115.

Sources: craftcms/cms 5.12.6 src/base/Element.php (setFieldValuesFromRequest()
reads fieldLayoutFields(editableOnly: true)), src/fieldlayoutelements/CustomField.php
(editable()), src/fields/Matrix.php (_createEntriesFromSerializedData()),
src/controllers/PluginsController.php (getReadOnlySettingsResponse() when
allowAdminChanges is off), src/models/Section.php (Chippable, not Grippable),
src/helpers/Cp.php (fieldLayoutDesignerHtml(), chipHtml() showHandle),
src/models/FieldLayout.php (EVENT_DEFINE_CUSTOM_FIELDS),
src/controllers/FieldsController.php (layout component settings actions),
src/helpers/Typecast.php (int cast); pestphp/pest 3.8.4 src/Mixins/Expectation.php
toThrow() (class_exists() only, fixed for interfaces in 5.4.0) and
src/Expectations/OppositeExpectation.php; git (commit with a pathspec).
Run: python3 -m unittest discover -s evals/tests -p 'test_learn_high.py' -v
"""

import re
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
GATE_WRITER = REPO / "agents/craft-gate-writer.md"
PLANNER = REPO / "agents/craft-planner.md"
ELEMENTS = REPO / "skills/craftcms/references/elements.md"
FIELDS = REPO / "skills/craftcms/references/fields.md"
CP = REPO / "skills/craftcms/references/cp.md"
CP_COMPONENTS = REPO / "skills/craftcms/references/cp-components.md"
PATTERNS = REPO / "skills/craft-pest/references/patterns.md"


def read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


class GateCommitPathspec90(unittest.TestCase):
    """#90: the gate commit must not sweep in files another agent staged."""

    def test_commit_names_its_paths(self):
        text = read(GATE_WRITER)
        self.assertRegex(text, r"`git add -- <files>`")
        self.assertRegex(text, r"`git commit -m \"test\(gate\): <slice id>\" -- <files>`")

    def test_no_bare_commit_after_add(self):
        text = read(GATE_WRITER)
        self.assertIsNone(re.search(r"`git commit -m \"test\(gate\): <slice id>\"`", text))


class EditConditionScope80(unittest.TestCase):
    """#80: a field's edit condition only filters request-driven saves."""

    def test_elements_states_what_edit_conditions_cover(self):
        text = read(ELEMENTS)
        self.assertRegex(text, r"editableOnly: true")
        self.assertRegex(text, r"[Ee]dit condition[\s\S]{0,600}`setFieldValue\(\)`[\s\S]{0,300}(not checked|never checks|bypass)")
        self.assertRegex(text, r"[Ee]dit condition[\s\S]{0,1200}EVENT_DEFINE_RULES")


class MatrixValueShapes98(unittest.TestCase):
    """#98: which Matrix value shapes keep, edit or delete existing rows."""

    def test_the_shapes_are_documented(self):
        text = read(ELEMENTS)
        self.assertRegex(text, r"\[\$id1 => \[\], \$id2 => \[\]\]")
        self.assertRegex(text, r"\[\$id1, \$id2\][^\n]*(deletes|removes) every")
        self.assertRegex(text, r"'entries' => \[\$id => \['fields' =>")
        self.assertRegex(text, r"without `sortOrder`[^\n]{0,200}keeps every existing")
        self.assertRegex(text, r"'new1' => \['type' =>")


class ToThrowInterface104(unittest.TestCase):
    """#104: toThrow() with an interface is a message match before Pest 5.4.0."""

    def test_patterns_explains_the_trap_and_the_helper(self):
        text = read(PATTERNS)
        self.assertRegex(text, r"toThrow\(Throwable::class\)")
        self.assertRegex(text, r"->not->toThrow\(Throwable::class\)[^\n]{0,200}passes")
        self.assertRegex(text, r"5\.4\.0")
        self.assertRegex(text, r"function throws\(callable \$callback\): bool")

    def test_gate_writer_is_told(self):
        self.assertRegex(read(GATE_WRITER), r"`toThrow\(\)`[^\n]{0,200}interface")


class SettingsPages115(unittest.TestCase):
    """#115: read-only settings response and handle chips for sections."""

    def test_custom_settings_example_overrides_both_responses(self):
        text = read(CP)
        self.assertRegex(
            text,
            r"public function getSettingsResponse\(\): mixed[\s\S]{0,600}public function getReadOnlySettingsResponse\(\): mixed",
        )

    def test_section_chip_wrapper(self):
        text = read(CP_COMPONENTS)
        self.assertRegex(text, r"`craft\\models\\Section` is `Chippable` but not `Grippable`")
        self.assertRegex(text, r"implements Chippable, Grippable")
        self.assertRegex(text, r"public static function get\(string\|int \$id\): \?static")
        self.assertRegex(text, r"showHandles: true")


class ReuseCpComponents113(unittest.TestCase):
    """#113: reuse Craft's own CP components, including the field layout designer."""

    def test_reuse_first_rule(self):
        self.assertRegex(read(CP_COMPONENTS), r"Reuse Craft's own components first")
        self.assertRegex(read(PLANNER), r"[Rr]euse Craft's own CP components")

    def test_fields_documents_designer_reuse(self):
        text = read(FIELDS)
        for needle in (
            r"Cp::fieldLayoutDesignerHtml\(\)",
            r"'customizableTabs' => false",
            r"'customizableUi' => false",
            r"'pretendTabName' =>",
            r"FieldLayout::EVENT_DEFINE_CUSTOM_FIELDS",
            r"fields/render-layout-component-settings",
            r"fields/apply-layout-element-settings",
            r"assembleLayoutFromPost\(\)",
            r"\?string",
        ):
            self.assertRegex(text, needle)


class ReviewFindings120(unittest.TestCase):
    """Review of #120: field-type rules, designer access and storage, create() version."""

    def test_edit_condition_fix_is_element_rules_only(self):
        text = read(ELEMENTS)
        # afterValidate() runs a field type's rules only for editable fields (Element.php:3061).
        self.assertNotIn("or the field type's `getElementValidationRules()`", text)
        self.assertRegex(text, r"getEditableCustomFieldElements\(\)[^\n]{0,300}skip")
        self.assertRegex(text, r"### Field edit conditions guard requests only \[5\.7\+\]")

    def test_designer_rebuild_keeps_the_type(self):
        text = read(FIELDS)
        self.assertRegex(text, r"createFromConfig\(\['type' => ItemLayoutType::class\] \+ \$config\)")
        self.assertRegex(text, r"getConfig\(\)[^\n]{0,200}`null`")

    def test_designer_needs_admin_changes(self):
        text = read(FIELDS)
        self.assertRegex(text, r"requireAdmin\(\)[^\n]{0,300}allowAdminChanges")
        self.assertRegex(text, r"'disabled' => true")

    def test_twig_create_is_tagged(self):
        text = read(CP_COMPONENTS)
        self.assertRegex(text, r"`create\(\)`[^\n]{0,200}\[5\.9\+\]")
        self.assertNotIn("selectedSectionChips", text)


if __name__ == "__main__":
    unittest.main()

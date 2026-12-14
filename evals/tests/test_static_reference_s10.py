"""Gate tests for extension-points slice S10 (R20, R21, AC20, AC21): building from a static HTML reference.

R20: `skills/craft-site/references/building-from-a-static-reference.md` maps each part of a prototype extraction
(screens and their states, components with their variants, texts, tokens, data shapes, prototype-only notes)
onto a Craft site, and names no team, client or vendor. `skills/craft-site/SKILL.md` routes to it.
R21: the reference gives a copy-in Twig helper that adds `data-component` and `data-variant` to a built
component's root element when `devMode` is on and nothing when it is off.

Contract fixed by these tests (the reference follows it):

    Helper extraction marker
        - The helper sits in exactly one fenced code block in the reference whose opening fence info string is
          `twig static-reference-helper` (first word `twig`, a later word `static-reference-helper`), for example

              ```twig static-reference-helper
              {# the helper #}
              ```

          Only that block's inner lines are taken, verbatim (the fence indent is removed, nothing else is
          changed). No other fenced block may carry the `static-reference-helper` word. The block is saved as
          a Twig template and rendered as is.

    Variable passing
        - The helper is a template that is included with an isolated context:

              <div class="card" {% include 'helper.twig' with vars only %}>x</div>

          where `vars` is a hash holding `component` (string) and, optionally, `variant` (string or null).
          The no-variant cases are: the `variant` key omitted, and `variant` set to null.
        - The helper's output goes inside the root element's opening tag, so it must output attributes only
          (for example through Craft's `attr()` function), never a whole tag. `devMode` is read from
          `craft.app.config.general.devMode`; no other global is provided (there is no bare `devMode`).

    Twig harness
        - Twig 3.x (`twig/twig:^3.0`) is installed with the `composer:2` image and rendered with the
          `php:8.3-cli` image, both in Docker (never host PHP or Composer). Docker missing or not running
          fails the tests, it never skips them. The first run needs network access to pull the images and
          install Twig.
        - Environment: autoescape `html`, `strict_variables` on (so an undefined `variant` read without a
          guard fails the render). Globals and functions: `craft` (an array giving
          `app.config.general.devMode` as a bool) and a stand-in for Craft's `attr()` function that matches
          `craft\\helpers\\Html::renderTagAttributes`: one leading space per attribute, values HTML-encoded
          with `ENT_QUOTES | ENT_SUBSTITUTE` and double encoding, `null` and `false` omitted, `true` rendered
          as the bare name, `data` and `aria` arrays expanded to `data-*` and `aria-*`, other arrays joined
          with a space. The `|attr` filter is not provided.

    python3 -m unittest discover -s evals/tests -p 'test_static_reference_s10.py' -v
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import tempfile
import unittest
from html.parser import HTMLParser
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]

REFERENCE = REPO / "skills/craft-site/references/building-from-a-static-reference.md"
REFERENCE_NAME = "building-from-a-static-reference.md"
CRAFT_SITE_SKILL = REPO / "skills/craft-site/SKILL.md"
NEUTRAL_CHECK = REPO / "scripts/neutral_check.py"

HELPER_MARKER = "static-reference-helper"

COMPOSER_IMAGE = "composer:2"
PHP_IMAGE = "php:8.3-cli"
TWIG_CONSTRAINT = "twig/twig:^3.0"

# A value that needs escaping in an attribute: a quote, angle bracket, ampersand, a literal entity and an
# attempt to inject a second attribute.
HOSTILE = 'a"b<c&d &amp; e" data-injected="1'


# ======================================================================================================
# Reading the reference
# ======================================================================================================

def read_reference() -> str:
    if not REFERENCE.is_file():
        raise AssertionError(f"missing: {REFERENCE.relative_to(REPO)}")
    return REFERENCE.read_text(encoding="utf-8")


FENCE_OPEN = re.compile(r"^(?P<indent>[ ]{0,3})(?P<fence>`{3,}|~{3,})[ \t]*(?P<info>.*)$")


def fenced_blocks(text: str) -> list[tuple[str, list[str]]]:
    """Return (info string, inner lines) for every fenced block, in order. Inner lines are verbatim apart
    from the removal of the fence's own indent."""
    blocks: list[tuple[str, list[str]]] = []
    lines = text.split("\n")
    i = 0
    while i < len(lines):
        m = FENCE_OPEN.match(lines[i])
        if not m:
            i += 1
            continue
        indent, fence, info = len(m.group("indent")), m.group("fence"), m.group("info").strip()
        body: list[str] = []
        i += 1
        while i < len(lines):
            close = re.match(r"^[ ]{0,3}" + re.escape(fence[0]) + "{" + str(len(fence)) + r",}[ \t]*$", lines[i])
            if close:
                break
            line = lines[i]
            body.append(line[indent:] if line[:indent].strip() == "" else line)
            i += 1
        blocks.append((info, body))
        i += 1
    return blocks


def strip_fences(text: str) -> str:
    """The text with every fenced block removed (prose and tables only)."""
    out: list[str] = []
    fence = None
    for line in text.split("\n"):
        m = FENCE_OPEN.match(line)
        if fence is None and m:
            fence = m.group("fence")
            continue
        if fence is not None:
            if re.match(r"^[ ]{0,3}" + re.escape(fence[0]) + "{" + str(len(fence)) + r",}[ \t]*$", line):
                fence = None
            continue
        out.append(line)
    return "\n".join(out)


def extract_helper(text: str) -> str:
    marked = [(info, body) for info, body in fenced_blocks(text) if HELPER_MARKER in info.split()]
    if len(marked) != 1:
        raise AssertionError(f"expected exactly one fenced block marked `{HELPER_MARKER}`, found {len(marked)}")
    info, body = marked[0]
    if info.split()[0] != "twig":
        raise AssertionError(f"the marked block must open with `twig {HELPER_MARKER}`, found `{info}`")
    helper = "\n".join(body).rstrip("\n") + "\n"
    if not helper.strip():
        raise AssertionError("the marked helper block is empty")
    return helper


HEADING = re.compile(r"^#{1,6}\s+(.*)$")
BULLET = re.compile(r"^\s*([-*+]|\d+[.)])\s+")


def units(text: str) -> list[str]:
    """Split prose into mapping units: one per table row, list item or paragraph, each prefixed with its
    nearest heading text. Fenced blocks are removed first."""
    out: list[str] = []
    heading = ""
    para: list[str] = []

    def flush() -> None:
        if para:
            out.append((heading + " " + " ".join(s.strip() for s in para)).strip())
            para.clear()

    for line in strip_fences(text).split("\n"):
        m = HEADING.match(line)
        if m:
            flush()
            heading = m.group(1)
            continue
        if not line.strip():
            flush()
            continue
        if line.lstrip().startswith("|"):
            flush()
            out.append((heading + " " + line.strip()).strip())
            continue
        if BULLET.match(line):
            flush()
        para.append(line)
    flush()
    return out


def mapped(text: str, *patterns: str) -> bool:
    """True when one unit matches every pattern (case-insensitive)."""
    rxs = [re.compile(p, re.I) for p in patterns]
    return any(all(rx.search(u) for rx in rxs) for u in units(text))


# ======================================================================================================
# Twig in Docker
# ======================================================================================================

PHP_HARNESS = r"""<?php
// Reads {"helper": "<twig>", "cases": {name: {"devMode": bool, "vars": {...}}}} from stdin, prints
// {name: {"ok": bool, "html"|"error": string}}.
require '/deps/vendor/autoload.php';

use Twig\Environment;
use Twig\Loader\ArrayLoader;
use Twig\Markup;
use Twig\TwigFunction;

function attr_one(string $name, mixed $value): string
{
    if ($value === null || $value === false) {
        return '';
    }
    if ($value === true) {
        return ' ' . $name;
    }
    if (is_array($value)) {
        $value = implode(' ', array_map('strval', $value));
    }
    return ' ' . $name . '="' . htmlspecialchars((string)$value, ENT_QUOTES | ENT_SUBSTITUTE, 'UTF-8', true) . '"';
}

function attr_all(array $attributes): string
{
    $out = '';
    foreach ($attributes as $name => $value) {
        if (($name === 'data' || $name === 'aria') && is_array($value)) {
            foreach ($value as $k => $v) {
                $out .= attr_one($name . '-' . $k, $v);
            }
            continue;
        }
        $out .= attr_one((string)$name, $value);
    }
    return $out;
}

$input = json_decode(stream_get_contents(STDIN), true);
$results = [];
foreach ($input['cases'] as $name => $case) {
    $loader = new ArrayLoader([
        'helper.twig' => $input['helper'],
        'case.twig' => '<div class="card" {% include \'helper.twig\' with vars only %}>x</div>',
    ]);
    $twig = new Environment($loader, ['autoescape' => 'html', 'strict_variables' => true, 'cache' => false]);
    $twig->addGlobal('craft', ['app' => ['config' => ['general' => ['devMode' => $case['devMode']]]]]);
    $twig->addFunction(new TwigFunction('attr', function ($attributes = []) {
        return new Markup(attr_all((array)$attributes), 'UTF-8');
    }, ['is_safe' => ['html']]));
    try {
        $results[$name] = ['ok' => true, 'html' => $twig->render('case.twig', ['vars' => $case['vars']])];
    } catch (Throwable $e) {
        $results[$name] = ['ok' => false, 'error' => get_class($e) . ': ' . $e->getMessage()];
    }
}
echo json_encode($results);
"""

_tmp_root: Path | None = None
_deps_ready = False


def tmp_root() -> Path:
    global _tmp_root
    if _tmp_root is None:
        _tmp_root = Path(tempfile.mkdtemp(prefix="s10-twig-"))
    return _tmp_root


def tearDownModule() -> None:
    if _tmp_root is not None:
        shutil.rmtree(_tmp_root, ignore_errors=True)


def docker(*args: str, stdin: str | None = None, timeout: int = 600) -> subprocess.CompletedProcess:
    if shutil.which("docker") is None:
        raise AssertionError("docker is not installed: the Twig render gate needs Docker (never host PHP)")
    return subprocess.run(["docker", *args], input=stdin, capture_output=True, text=True, timeout=timeout)


def require_docker() -> None:
    info = docker("info", timeout=60)
    if info.returncode != 0:
        raise AssertionError("docker is not running: the Twig render gate needs Docker\n" + info.stderr[-500:])


def ensure_twig() -> Path:
    """Install twig/twig into a temp dir with the composer image, once per run. Returns the deps dir."""
    global _deps_ready
    deps = tmp_root() / "deps"
    if _deps_ready:
        return deps
    require_docker()
    deps.mkdir(exist_ok=True)
    r = docker("run", "--rm", "--user", f"{os.getuid()}:{os.getgid()}", "-e", "COMPOSER_HOME=/tmp/composer-home",
               "-v", f"{deps}:/app", "-w", "/app", COMPOSER_IMAGE,
               "require", TWIG_CONSTRAINT, "--no-interaction", "--no-progress", "--quiet")
    if r.returncode != 0 or not (deps / "vendor/autoload.php").is_file():
        raise AssertionError(f"installing {TWIG_CONSTRAINT} in {COMPOSER_IMAGE} failed:\n{r.stdout[-800:]}\n{r.stderr[-800:]}")
    _deps_ready = True
    return deps


def render_helper(helper: str, cases: dict[str, dict]) -> dict[str, str]:
    """Render the helper once per case in the php image; returns name -> HTML. A render error fails."""
    deps = ensure_twig()
    harness = tmp_root() / "harness"
    harness.mkdir(exist_ok=True)
    (harness / "render.php").write_text(PHP_HARNESS, encoding="utf-8")
    payload = json.dumps({"helper": helper, "cases": cases})
    r = docker("run", "--rm", "-i", "-v", f"{deps}:/deps:ro", "-v", f"{harness}:/harness:ro", PHP_IMAGE,
               "php", "/harness/render.php", stdin=payload, timeout=300)
    if r.returncode != 0:
        raise AssertionError(f"the php harness failed:\n{r.stdout[-800:]}\n{r.stderr[-800:]}")
    results = json.loads(r.stdout)
    html: dict[str, str] = {}
    for name, res in results.items():
        if not res["ok"]:
            raise AssertionError(f"case {name!r}: the helper did not render: {res['error']}")
        html[name] = res["html"]
    return html


class RootTag(HTMLParser):
    """Collects the attributes of the first start tag and counts start tags."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.tags: list[tuple[str, dict[str, str | None]]] = []

    def handle_starttag(self, tag, attrs):
        self.tags.append((tag, dict(attrs)))


def root_attrs(html: str) -> dict[str, str | None]:
    p = RootTag()
    p.feed(html)
    p.close()
    assert len(p.tags) == 1 and p.tags[0][0] == "div", f"expected exactly one <div> start tag, got {p.tags!r} from {html!r}"
    return p.tags[0][1]


# ======================================================================================================
# AC20: the reference maps every extraction part and is routed from craft-site
# ======================================================================================================

class TestReferenceMapping(unittest.TestCase):
    """AC20 (R20): each extraction part is mapped onto the stack."""

    def test_reference_exists_and_is_about_a_static_html_reference(self):
        text = read_reference()
        self.assertRegex(text, re.compile(r"building from a static html reference", re.I))

    def test_screens_map_to_templates_and_routes(self):
        text = read_reference()
        self.assertTrue(mapped(text, r"\bscreens?\b", r"\btemplates?\b", r"URI formats?|config/routes\.php"),
                        "no unit maps screens to templates and routes (section URI formats or config/routes.php)")

    def test_states_map_to_templates(self):
        text = read_reference()
        self.assertTrue(mapped(text, r"\bstates?\b", r"\btemplates?\b"),
                        "no unit maps the states of a screen onto templates")

    def test_components_map_to_atomic_twig_components_with_props(self):
        text = read_reference()
        self.assertTrue(mapped(text, r"\bcomponents?\b", r"\batomic\b", r"\bTwig\b", r"\bprops?\b"),
                        "no unit maps components to atomic Twig components with props")

    def test_variants_map_to_props_or_variant_files(self):
        text = read_reference()
        self.assertTrue(mapped(text, r"\bvariants?\b", r"\bprops?\b|variant files?"),
                        "no unit maps component variants to props or variant files")

    def test_data_shapes_map_to_sections_entry_types_and_fields(self):
        text = read_reference()
        self.assertTrue(mapped(text, r"\bdata shapes?\b", r"\bsections?\b", r"\bentry types?\b", r"\bfields?\b"),
                        "no unit maps data shapes to sections, entry types and fields")

    def test_sample_data_becomes_synthetic_seed_content(self):
        text = read_reference()
        self.assertTrue(mapped(text, r"\bsample data\b", r"\bsynthetic\b", r"\bseed", r"content migration|console command"),
                        "no unit maps the sample data to synthetic seed content created by a content migration or console command")

    def test_texts_map_to_static_translation_files(self):
        text = read_reference()
        self.assertTrue(mapped(text, r"\btexts?\b", r"\btranslations?\b"),
                        "no unit maps texts to static translation files")

    def test_editor_owned_texts_map_to_fields(self):
        text = read_reference()
        self.assertTrue(mapped(text, r"\btexts?\b|\bcopy\b", r"\beditors?\b", r"\bfields?\b", r"\bown"),
                        "no unit maps texts the editors own to fields")

    def test_tokens_map_to_the_tailwind_theme(self):
        text = read_reference()
        self.assertTrue(mapped(text, r"\btokens?\b", r"\btailwind\b", r"\btheme\b"),
                        "no unit maps tokens to the Tailwind theme")

    def test_prototype_only_content_is_never_built(self):
        text = read_reference()
        self.assertTrue(mapped(text, r"prototype-only", r"\b(never|not|don't|do not)\b[^.\n]{0,40}\bbuil(t|d)\b"),
                        "no unit says prototype-only content is never built")


class TestRouting(unittest.TestCase):
    """AC20 (R20): the craft-site skill routes to the reference by file name."""

    def test_reference_file_exists(self):
        self.assertTrue(REFERENCE.is_file(), f"missing: {REFERENCE.relative_to(REPO)}")

    def test_craft_site_reference_table_has_a_row_for_it(self):
        text = CRAFT_SITE_SKILL.read_text(encoding="utf-8")
        rows = [l for l in text.split("\n")
                if re.match(r"^\|\s*`references/" + re.escape(REFERENCE_NAME) + r"`\s*\|", l)]
        self.assertEqual(len(rows), 1, f"expected exactly one table row for references/{REFERENCE_NAME} in craft-site/SKILL.md")
        scope = rows[0].split("|")[2]
        self.assertRegex(scope, re.compile(r"prototype|static html", re.I),
                         "the routing row's scope must say it is for building from a prototype or static HTML reference")

    def test_craft_site_names_the_reference_in_its_task_examples(self):
        text = CRAFT_SITE_SKILL.read_text(encoding="utf-8")
        examples = [l for l in text.split("\n") if l.startswith("- ") and REFERENCE_NAME in l]
        self.assertGreaterEqual(len(examples), 1,
                                f"no task example line in craft-site/SKILL.md reads `{REFERENCE_NAME}`")


class TestNeutralWording(unittest.TestCase):
    """AC20 (R20): the pack's neutral-wording check passes on the reference."""

    def test_neutral_check_passes_on_the_reference(self):
        self.assertTrue(REFERENCE.is_file(), f"missing: {REFERENCE.relative_to(REPO)}")
        r = subprocess.run(["python3", str(NEUTRAL_CHECK), str(REFERENCE)], capture_output=True, text=True,
                           timeout=60, cwd=REPO)
        self.assertEqual(r.returncode, 0, f"neutral_check.py failed:\n{r.stdout}{r.stderr}")


# ======================================================================================================
# AC21: the helper, extracted verbatim and rendered by Twig in a container
# ======================================================================================================

class TestHelperExtraction(unittest.TestCase):
    """The marker contract: exactly one `twig static-reference-helper` block."""

    def test_reference_has_exactly_one_marked_twig_helper_block(self):
        helper = extract_helper(read_reference())
        self.assertNotEqual(helper.strip(), "")

    def test_helper_reads_dev_mode_from_the_craft_general_config(self):
        helper = extract_helper(read_reference())
        self.assertIn("craft.app.config.general.devMode", helper)


class TestHelperRendering(unittest.TestCase):
    """AC21 (R21): the helper as the reference gives it, rendered by Twig."""

    COMPONENT = "card"
    VARIANT = "featured"

    def render(self, cases: dict[str, dict]) -> dict[str, str]:
        return render_helper(extract_helper(read_reference()), cases)

    def test_dev_mode_on_carries_both_markers(self):
        out = self.render({"on": {"devMode": True, "vars": {"component": self.COMPONENT, "variant": self.VARIANT}}})["on"]
        self.assertEqual(root_attrs(out), {"class": "card", "data-component": "card", "data-variant": "featured"}, out)

    def test_dev_mode_on_escapes_the_values(self):
        out = self.render({"on": {"devMode": True, "vars": {"component": HOSTILE, "variant": HOSTILE}}})["on"]
        # Exactly the three attributes, so the injected attribute never became one, and the values decode to the input.
        self.assertEqual(root_attrs(out), {"class": "card", "data-component": HOSTILE, "data-variant": HOSTILE}, out)
        start_tag = out[: out.index("x</div>")]
        self.assertEqual(start_tag.count('"'), 6, f"unescaped quote in the start tag: {start_tag!r}")
        self.assertNotIn("<c", start_tag, f"unescaped angle bracket in the start tag: {start_tag!r}")

    def test_dev_mode_off_carries_neither_marker(self):
        out = self.render({"off": {"devMode": False, "vars": {"component": self.COMPONENT, "variant": self.VARIANT}}})["off"]
        self.assertEqual(root_attrs(out), {"class": "card"}, out)
        self.assertNotIn("data-component", out)
        self.assertNotIn("data-variant", out)

    def test_dev_mode_on_without_a_variant_has_no_data_variant(self):
        out = self.render({
            "omitted": {"devMode": True, "vars": {"component": self.COMPONENT}},
            "null": {"devMode": True, "vars": {"component": self.COMPONENT, "variant": None}},
        })
        for name, html in out.items():
            with self.subTest(variant=name):
                self.assertEqual(root_attrs(html), {"class": "card", "data-component": "card"}, html)
                self.assertNotIn("data-variant", html)

    def test_dev_mode_off_without_a_variant_has_neither_marker(self):
        out = self.render({"off": {"devMode": False, "vars": {"component": self.COMPONENT}}})["off"]
        self.assertEqual(root_attrs(out), {"class": "card"}, out)


if __name__ == "__main__":
    unittest.main()

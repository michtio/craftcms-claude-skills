"""Review tests for the static-reference helper (S10): claims the gate file does not render.

- A missing or empty component name prints nothing, with devMode on.
- The documented `include(..., with_context = false)` usage form, taken from the reference as written,
  puts the markers on the root element with devMode on and not with it off.

Docker only (Twig in php:8.3-cli, installed through composer:2); Docker missing or not running fails.
The gate file's helpers are reused.

    python3 -m unittest evals/tests/test_static_reference_s10_review.py -v
"""
from __future__ import annotations

import json
import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import test_static_reference_s10 as gate  # noqa: E402

HARNESS = r"""<?php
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

class Classes
{
    public function implode(string $glue): string
    {
        return 'card';
    }
}

$input = json_decode(stream_get_contents(STDIN), true);
$results = [];
foreach ($input['cases'] as $name => $case) {
    $loader = new ArrayLoader([
        '_boilerplate/_partials/prototype-marker.twig' => $input['helper'],
        'case.twig' => $case['template'],
    ]);
    $twig = new Environment($loader, ['autoescape' => 'html', 'strict_variables' => true, 'cache' => false]);
    $twig->addGlobal('craft', ['app' => ['config' => ['general' => ['devMode' => $case['devMode']]]]]);
    $twig->addFunction(new TwigFunction('attr', function ($attributes = []) {
        return new Markup(attr_all((array)$attributes), 'UTF-8');
    }, ['is_safe' => ['html']]));
    try {
        $results[$name] = ['ok' => true, 'html' => $twig->render('case.twig', ['classes' => new Classes()])];
    } catch (Throwable $e) {
        $results[$name] = ['ok' => false, 'error' => get_class($e) . ': ' . $e->getMessage()];
    }
}
echo json_encode($results);
"""

INCLUDE_LINE = re.compile(r"^<article\{\{ include\('_boilerplate/_partials/prototype-marker\.twig'.*$", re.M)


def render(helper: str, cases: dict[str, dict]) -> dict[str, str]:
    # The gate module removes its shared temp dir when it finishes; start fresh if that already happened.
    if gate._tmp_root is not None and not gate._tmp_root.is_dir():
        gate._tmp_root = None
        gate._deps_ready = False
    deps = gate.ensure_twig()
    harness = gate.tmp_root() / "harness-review"
    harness.mkdir(exist_ok=True)
    (harness / "render.php").write_text(HARNESS, encoding="utf-8")
    r = gate.docker("run", "--rm", "-i", "-v", f"{deps}:/deps:ro", "-v", f"{harness}:/harness:ro", gate.PHP_IMAGE,
                    "php", "/harness/render.php", stdin=json.dumps({"helper": helper, "cases": cases}), timeout=300)
    if r.returncode != 0:
        raise AssertionError(f"the php harness failed:\n{r.stdout[-800:]}\n{r.stderr[-800:]}")
    out: dict[str, str] = {}
    for name, res in json.loads(r.stdout).items():
        if not res["ok"]:
            raise AssertionError(f"case {name!r}: did not render: {res['error']}")
        out[name] = res["html"]
    return out


def attrs(html: str) -> dict:
    p = gate.RootTag()
    p.feed(html)
    p.close()
    assert len(p.tags) == 1, f"expected one start tag, got {p.tags!r} from {html!r}"
    return p.tags[0][1]


def tearDownModule() -> None:
    gate.tearDownModule()


class TestMissingOrEmptyComponent(unittest.TestCase):
    """The reference says a missing or empty component name prints nothing."""

    def test_dev_mode_on_with_component_omitted_or_empty_prints_no_markers(self):
        helper = gate.extract_helper(gate.read_reference())
        tpl = '<div class="card" {% include \'_boilerplate/_partials/prototype-marker.twig\' with vars only %}>x</div>'
        cases = {
            "omitted": {"devMode": True, "template": tpl.replace("with vars only", "with { variant: 'featured' } only")},
            "empty": {"devMode": True, "template": tpl.replace("with vars only", "with { component: '', variant: 'featured' } only")},
            "null": {"devMode": True, "template": tpl.replace("with vars only", "with { component: null } only")},
            "bare": {"devMode": True, "template": tpl.replace("with vars only", "only")},
        }
        for name, html in render(helper, cases).items():
            with self.subTest(case=name):
                self.assertEqual(attrs(html), {"class": "card"}, html)
                self.assertNotIn("data-component", html)
                self.assertNotIn("data-variant", html)


class TestDocumentedIncludeForm(unittest.TestCase):
    """The `include(..., with_context = false)` line, exactly as the reference shows it."""

    def documented_line(self) -> str:
        m = INCLUDE_LINE.search(gate.read_reference())
        self.assertIsNotNone(m, "the reference no longer shows the <article{{ include(...) }}> usage line")
        line = m.group(0)
        self.assertIn("with_context = false", line)
        return line

    def test_markers_appear_with_dev_mode_on_and_not_with_it_off(self):
        helper = gate.extract_helper(gate.read_reference())
        tpl = self.documented_line() + "x</article>"
        out = render(helper, {"on": {"devMode": True, "template": tpl}, "off": {"devMode": False, "template": tpl}})
        on, off = attrs(out["on"]), attrs(out["off"])
        self.assertEqual(on, {"data-component": "card", "data-variant": "featured", "class": "card"}, out["on"])
        self.assertEqual(off, {"class": "card"}, out["off"])
        self.assertNotIn("data-component", out["off"])
        self.assertNotIn("data-variant", out["off"])


if __name__ == "__main__":
    unittest.main()

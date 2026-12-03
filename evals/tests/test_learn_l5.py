"""Gate tests for learning-loop slice L5 (R10, R11, AC10) and the license chore.

R10: The pack MUST ship `PRIVACY.md` stating what leaves the user's machine and to whom: the update check
(a request to the GitHub API, no user or project data), reports (only on the user's yes, posted publicly under
their own GitHub account, GitHub's privacy statement applies), the local queue (never sent without a yes), and
that the pack has no telemetry. It MUST name how to ask for a posted report to be removed. The README MUST
link it. (MUST)

R11: `PRIVACY.md` and the reporting flow MUST pass a recorded check against these GDPR articles before
release: Art. 4(1) and (11), Art. 5(1)(b), (c), (e), Art. 6(1)(a), Art. 7 and recital 32, Art. 12 and 13,
Art. 17, Art. 25. (MUST)

AC10 (R10, R11): Given `PRIVACY.md`, then it names each data flow above and the removal route, and the README
links it; given the GDPR check record, then each listed article has a verdict.

License chore (decisions log 2026-12-03): MIT moves to Apache 2.0. `LICENSE` holds the Apache License 2.0
text, `NOTICE` names Michael Thomas, the license field in `composer.json`, `.claude-plugin/marketplace.json`
(and `plugin.json` when it has one) is `Apache-2.0`, the README license section says Apache 2.0 and links
LICENSE, and no MIT license claim remains in those files.

The GDPR record `internal-docs/gdpr-check.md` is git-ignored and absent in CI, so its test is skipped there.
"""

import json
import os
import re
import unittest

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
GDPR = os.path.join(REPO, "internal-docs", "gdpr-check.md")


def read(*parts):
    path = os.path.join(REPO, *parts)
    if not os.path.isfile(path):
        return None
    with open(path, encoding="utf-8") as fh:
        return fh.read()


def need(testcase, *parts):
    text = read(*parts)
    testcase.assertIsNotNone(text, "%s is missing" % "/".join(parts))
    return text


def licenses():
    out = {}
    for parts in (("composer.json",), (".claude-plugin", "marketplace.json"), (".claude-plugin", "plugin.json")):
        text = read(*parts)
        if text is None:
            continue
        data = json.loads(text)
        if parts[-1] == "marketplace.json":
            for i, plugin in enumerate(data.get("plugins", [])):
                if "license" in plugin:
                    out["%s#%d" % ("/".join(parts), i)] = plugin["license"]
            if "license" in data:
                out["/".join(parts)] = data["license"]
        elif "license" in data:
            out["/".join(parts)] = data["license"]
    return out


class PrivacyPageTests(unittest.TestCase):
    def setUp(self):
        self.text = need(self, "PRIVACY.md")
        self.low = self.text.lower()

    def test_update_check_flow(self):
        self.assertIn("update check", self.low)
        self.assertIn("github api", self.low)

    def test_reports_flow(self):
        self.assertIn("report", self.low)
        self.assertIn("your own github account", self.low)
        self.assertIn("public", self.low)
        self.assertIn("privacy statement", self.low)

    def test_queue_flow(self):
        self.assertIn("queue", self.low)
        self.assertIn("never sent", self.low)

    def test_no_telemetry(self):
        self.assertIn("telemetry", self.low)

    def test_removal_route(self):
        self.assertRegex(self.low, r"remov|delet")
        self.assertTrue(
            re.search(r"issue", self.low) or re.search(r"[\w.+-]+@[\w-]+\.[\w.]+", self.text),
            "no issue or email route for removal",
        )
        self.assertIn("removal", self.low)

    def test_readme_links_privacy(self):
        readme = need(self, "README.md")
        self.assertRegex(readme, r"\]\((\./)?PRIVACY\.md\)")


class LicenseTests(unittest.TestCase):
    def test_license_is_apache(self):
        text = need(self, "LICENSE")
        self.assertIn("Apache License", text)
        self.assertIn("Version 2.0", text)
        self.assertNotIn("MIT License", text)

    def test_notice_names_author(self):
        self.assertIn("Michael Thomas", need(self, "NOTICE"))

    def test_json_license_fields(self):
        found = licenses()
        self.assertTrue(found, "no license fields found")
        self.assertIn("composer.json", found)
        self.assertTrue(any(k.startswith(".claude-plugin/marketplace.json") for k in found))
        for key, value in found.items():
            self.assertEqual(value, "Apache-2.0", key)

    def test_readme_license_section(self):
        readme = need(self, "README.md")
        match = re.search(r"^## License\s*\n(.*?)(?=^## |\Z)", readme, re.S | re.M)
        self.assertIsNotNone(match, "README has no License section")
        section = match.group(1)
        self.assertRegex(section, r"Apache(-| )2\.0")
        self.assertIn("(LICENSE)", section)
        self.assertNotRegex(section, r"\bMIT\b")


@unittest.skipUnless(os.path.isfile(GDPR), "internal-docs/gdpr-check.md is git-ignored and absent here")
class GdprRecordTests(unittest.TestCase):
    ARTICLES = ["Art. 4", "Art. 5", "Art. 6", "Art. 7", "Art. 12", "Art. 13", "Art. 17", "Art. 25", "Recital 32"]

    def test_each_article_has_verdict(self):
        with open(GDPR, encoding="utf-8") as fh:
            lines = fh.read().splitlines()
        for article in self.ARTICLES:
            pattern = re.compile(r"(?<![\w.])%s(?!\d)" % re.escape(article))
            hits = [l for l in lines if pattern.search(l) and re.search(r"\b(pass|fail)\b", l, re.I)]
            self.assertEqual(len(hits), 1, "%s needs exactly one verdict line, found %d" % (article, len(hits)))


if __name__ == "__main__":
    unittest.main()

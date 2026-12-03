"""learnings.py scrub: documentation links survive with or without a scheme; other hosts do not."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
from learnings import scrub  # noqa: E402


class SchemelessDocLinkTest(unittest.TestCase):
    def test_schemeless_craft_github_link_survives(self):
        out, _ = scrub("see github.com/craftcms/cms/blob/5.12.5/src/fields/Matrix.php")
        self.assertIn("github.com/craftcms/cms/blob/5.12.5/src/fields/Matrix.php", out)

    def test_schemeless_docs_link_survives(self):
        out, _ = scrub("source craftcms.com/docs/5.x/reference/twig/functions.html.")
        self.assertIn("craftcms.com/docs/5.x/reference/twig/functions.html", out)

    def test_schemeless_other_github_repo_is_removed(self):
        out, _ = scrub("see github.com/acme-agency/client-site/blob/main/x.php")
        self.assertNotIn("acme-agency", out)

    def test_schemeless_client_domain_is_removed(self):
        out, _ = scrub("broke on acme-client.be/en/news")
        self.assertNotIn("acme-client", out)


if __name__ == "__main__":
    unittest.main()

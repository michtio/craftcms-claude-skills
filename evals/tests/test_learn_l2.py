"""Gate tests for slice L2 of the learning-loop spec: the queue and the report ask.

R2: The orchestrating session MUST append each non-empty learning to a local
queue file in the project, after removing the user's own code beyond a minimal
snippet, file paths outside the pack, domains, email addresses, names and
anything resembling a secret. The queue MUST be listed in the project's
`.gitignore` by setup and MUST never be committed or sent anywhere without R4.

R3: `craft-project-setup` MUST ask once, with yes as the default: "Report
learnings to the pack? I'll ask before anything is posted. (Y/n)". The answer
MUST be written as one `Pack learnings: report` or `Pack learnings: off` line
in the generated `CLAUDE.md`. A non-interactive run writes `report`. A rerun
shows the current value. With `off`, R2 collects nothing.

R4: At the end of a build or review with queued learnings and `Pack learnings:
report`, the session MUST ask once: "<n> learnings collected. Report them to
the pack?" It MUST first search the pack's open issues for each learning and
propose a comment or reaction on a matching issue instead of a new one. It MUST
show the full text of every issue or comment before posting, post only on a yes
in the user's own message, use `gh issue create` or `gh issue comment` when
`gh` is authenticated and print a prefilled issue link otherwise, and clear
posted entries from the queue. "never" MUST set the `CLAUDE.md` line to `off`.
A non-interactive run MUST NOT post.

AC2 (R2): Given a learning that contains a path, a domain, an email address and
a token-like string, when it is queued, then none of them appear in the queue
file; given a project, when setup runs, then the queue file is in `.gitignore`.
AC3 (R3): Given setup with the question unanswered in a non-interactive run,
then `CLAUDE.md` has `Pack learnings: report`; given a no, then `off`, and
nothing is queued afterwards.
AC4 (R4): Given three queued learnings, one matching an open issue, when the
build ends and the user says yes, then two issues and one comment are posted
with the shown text and the queue is empty; given no answer or a non-interactive
run, then nothing is posted; given "never", then the line is `off`.

CLI the implementation provides (project dir passed as `--project <dir>`, placed
before the subcommand):
  python3 scripts/learnings.py --project DIR add "<text>"
  python3 scripts/learnings.py --project DIR list
  python3 scripts/learnings.py --project DIR render
  python3 scripts/learnings.py --project DIR clear
The queue is `<project>/.ai/pack-learnings.jsonl`. No behavior eval with an AI
session: the non-interactive rule is pinned in the reference text only.
"""

import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
SCRIPT = REPO / "scripts" / "learnings.py"
SETUP = REPO / "skills" / "craft-project-setup"
REFERENCE = SETUP / "references" / "pack-learnings.md"
FORM = REPO / ".github" / "ISSUE_TEMPLATE" / "learning.yml"
QUEUE_REL = Path(".ai") / "pack-learnings.jsonl"

R5_HEADINGS = [
    "Pack version", "Craft version", "Skill or agent", "What happened",
    "What was expected", "Evidence", "Scrub note",
]


def run(project, *args):
    return subprocess.run(
        [sys.executable, str(SCRIPT), "--project", str(project), *args],
        capture_output=True, text=True, cwd=REPO,
    )


def queue_text(project):
    q = Path(project) / QUEUE_REL
    return q.read_text() if q.exists() else ""


def read_all(paths):
    return "\n".join(p.read_text() for p in paths if p.exists())


class Project:
    def __enter__(self):
        self._d = tempfile.TemporaryDirectory()
        self.dir = Path(self._d.name)
        return self

    def __exit__(self, *a):
        self._d.cleanup()


class AddScrubs(unittest.TestCase):
    def add_and_read(self, text):
        with Project() as p:
            r = run(p.dir, "add", text)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            q = queue_text(p.dir)
            self.assertTrue(q.strip(), "nothing was queued")
            return q

    def test_absolute_paths_removed(self):
        q = self.add_and_read(
            "Failed in /Users/jane/dev/acme/web/config/app.php and /home/bob/site/x.twig "
            "and C:\\Users\\jane\\acme\\web\\index.php today")
        for needle in ("/Users/jane", "/home/bob", "C:\\\\Users", "C:\\Users", "acme/web", "jane"):
            self.assertNotIn(needle, q)

    def test_domain_removed(self):
        q = self.add_and_read("The client-site.example.com host returned 500 for the asset URL")
        self.assertNotIn("client-site.example.com", q)
        self.assertNotIn("client-site", q)

    def test_email_removed(self):
        q = self.add_and_read("Contact jane.doe@client-corp.org about the field handle rule")
        self.assertNotIn("jane.doe@client-corp.org", q)
        self.assertNotIn("client-corp", q)
        self.assertNotIn("jane.doe", q)

    def test_token_like_strings_removed(self):
        ghp = "ghp_" + "A1b2C3d4E5f6G7h8I9j0K1l2M3n4O5p6Q7r8"
        sk = "sk-" + "proj1234567890abcdefghijklmnop"
        hexs = "9f86d081884c7d659a2feaa0c55ad015a3bf4f1b"
        q = self.add_and_read(
            f"Token {ghp} and key {sk} and sha {hexs} and header Authorization: Bearer abc123.def456.ghi789 leaked")
        for needle in (ghp, sk, hexs, "abc123.def456.ghi789", "A1b2C3d4E5f6G7h8"):
            self.assertNotIn(needle, q)

    def test_pack_path_survives(self):
        q = self.add_and_read("The rule in skills/craftcms/SKILL.md is silent about eager loading")
        self.assertIn("skills/craftcms/SKILL.md", q)

    def test_entry_is_one_json_line(self):
        import json
        q = self.add_and_read("A plain learning about the rule on X")
        lines = [l for l in q.splitlines() if l.strip()]
        self.assertEqual(len(lines), 1)
        json.loads(lines[0])
        self.assertIn("plain learning", lines[0])

    def test_appends(self):
        with Project() as p:
            run(p.dir, "add", "first learning about A")
            run(p.dir, "add", "second learning about B")
            lines = [l for l in queue_text(p.dir).splitlines() if l.strip()]
            self.assertEqual(len(lines), 2)


class AddRefuses(unittest.TestCase):
    def test_off_in_claude_md_queues_nothing(self):
        with Project() as p:
            (p.dir / "CLAUDE.md").write_text("# Project\n\nPack learnings: off\n")
            run(p.dir, "add", "a real learning about the rule on X")
            self.assertEqual(queue_text(p.dir).strip(), "")

    def test_report_in_claude_md_queues(self):
        with Project() as p:
            (p.dir / "CLAUDE.md").write_text("# Project\n\nPack learnings: report\n")
            r = run(p.dir, "add", "a real learning about the rule on X")
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            self.assertIn("real learning", queue_text(p.dir))

    def test_none_and_empty_queue_nothing(self):
        with Project() as p:
            for text in ("none", "None", "", "   "):
                run(p.dir, "add", text)
            self.assertEqual(queue_text(p.dir).strip(), "")


class RenderListClear(unittest.TestCase):
    def test_render_has_r5_headings_in_form_order_and_text(self):
        with Project() as p:
            run(p.dir, "add", "The craftcms skill is silent about the eager loading rule")
            r = run(p.dir, "render")
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            out = r.stdout
            pos = -1
            for h in R5_HEADINGS:
                m = re.search(r"^#{1,6}\s+" + re.escape(h) + r"\s*$", out, re.M)
                self.assertIsNotNone(m, f"heading {h!r} missing:\n{out}")
                self.assertGreater(m.start(), pos, f"heading {h!r} out of order")
                pos = m.start()
            self.assertIn("eager loading rule", out)

    def test_headings_match_the_form_labels(self):
        labels = re.findall(r"^\s+label:\s*(.+?)\s*$", FORM.read_text(), re.M)
        self.assertEqual(labels, R5_HEADINGS)

    def test_list_prints_entries(self):
        with Project() as p:
            run(p.dir, "add", "first learning about A")
            run(p.dir, "add", "second learning about B")
            r = run(p.dir, "list")
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            self.assertIn("first learning about A", r.stdout)
            self.assertIn("second learning about B", r.stdout)

    def test_clear_empties_queue(self):
        with Project() as p:
            run(p.dir, "add", "first learning about A")
            self.assertTrue(queue_text(p.dir).strip())
            r = run(p.dir, "clear")
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            self.assertEqual(queue_text(p.dir).strip(), "")
            self.assertNotIn("first learning", run(p.dir, "list").stdout)


class ReferencePins(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.text = REFERENCE.read_text().lower() if REFERENCE.exists() else ""

    def pin(self, *alternatives):
        self.assertTrue(self.text, f"{REFERENCE} is missing")
        self.assertTrue(any(a.lower() in self.text for a in alternatives),
                        f"none of {alternatives} in the reference")

    def test_ask_text(self):
        self.pin("learnings collected. Report them to the pack?")

    def test_duplicate_search(self):
        self.pin("gh issue list", "gh search issues")

    def test_shows_full_text_before_posting(self):
        self.pin("full text")

    def test_posts_only_on_yes_in_users_own_message(self):
        self.pin("yes in the user's own message", "yes from the user's own message")

    def test_gh_commands(self):
        self.pin("gh issue create")
        self.pin("gh issue comment")

    def test_prefilled_link_fallback(self):
        self.pin("issues/new?template=learning.yml")

    def test_never_sets_off(self):
        self.assertTrue(re.search(r"never[^\n]*pack learnings: off", self.text)
                        or re.search(r"pack learnings: off[^\n]*never", self.text),
                        "'never' must set `Pack learnings: off`")

    def test_non_interactive_posts_nothing(self):
        self.assertTrue(re.search(r"non-interactive[^\n]*(never|not|nothing)", self.text),
                        "non-interactive run must post nothing")

    def test_clears_posted_entries(self):
        self.pin("clear")
        self.assertIn("posted", self.text)


class SetupFlowPins(unittest.TestCase):
    """The setup flow is SKILL.md plus its references; the question lives in
    SKILL.md or references/detection.md, the CLAUDE.md line and `.gitignore`
    entry in SKILL.md or references/generation.md."""

    @classmethod
    def setUpClass(cls):
        files = [SETUP / "SKILL.md", SETUP / "references" / "detection.md",
                 SETUP / "references" / "generation.md"]
        cls.text = read_all(files)

    def test_question_text(self):
        self.assertIn("Report learnings to the pack? I'll ask before anything is posted. (Y/n)", self.text)

    def test_default_yes(self):
        self.assertTrue(re.search(r"learnings[^\n]*(default[^\n]*yes|yes[^\n]*default)", self.text, re.I)
                        or re.search(r"(default[^\n]*yes|yes[^\n]*default)[^\n]*learnings", self.text, re.I))

    def test_claude_md_lines(self):
        self.assertIn("Pack learnings: report", self.text)
        self.assertIn("Pack learnings: off", self.text)

    def test_non_interactive_writes_report(self):
        self.assertTrue(re.search(r"non-interactive[^\n]*Pack learnings: report", self.text, re.I)
                        or re.search(r"Pack learnings: report[^\n]*non-interactive", self.text, re.I))

    def test_queue_in_gitignore(self):
        self.assertIn(".ai/pack-learnings.jsonl", self.text)
        self.assertIn(".gitignore", self.text)


if __name__ == "__main__":
    unittest.main()

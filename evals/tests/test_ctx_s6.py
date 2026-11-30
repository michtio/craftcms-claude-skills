"""Gate tests for context-optimisation slice S6 (R11; AC10): hide unrelated skills, plugins and MCP servers per project.

R11: `craft-project-setup` offers to hide what is unrelated to the project, read from what is installed (never a
fixed list). A read-only script lists personal skills, project skills, enabled plugins (with their skills and
agents) and MCP servers by source, each with its description and an estimated listing cost; it flags a skill name
present from two sources and a pack plugin older than the latest release, and notes the claude.ai connectors. Only
on a yes does setup write, into the project's `.claude/settings.local.json` alone, merging with a backup.

Contract fixed by these tests (the builder implements against it). One script, two modes:

    python3 scripts/skills_inventory.py --project <dir>
        Read-only. Prints one JSON object on stdout, exit 0. Writes nothing anywhere.
        - Config dir: $CLAUDE_CONFIG_DIR, default ~/.claude. The global config file is
          $CLAUDE_CONFIG_DIR/.claude.json when the variable is set, else ~/.claude.json.
        - Latest pack version: $CRAFTCMS_SKILLS_LATEST_VERSION (tests only; a leading `v` is ignored and
          versions compare numerically, 1.4.0 < 1.30.0 < 1.100.0). Unset: the script may ask the GitHub
          latest-release API; when that fails, `latest` is null and nothing is flagged stale.
        - Sources read:
            personal skills  $CLAUDE_CONFIG_DIR/skills/<name>/SKILL.md (a <name> may be a symlink)
            project skills   <project>/.claude/skills/<name>/SKILL.md
            plugins          `enabledPlugins` merged user < project `.claude/settings.json` < project
                             `.claude/settings.local.json`; a plugin is listed when its id is true in any of
                             them (a later false makes it `hidden`). Files come from the `installPath` in
                             $CLAUDE_CONFIG_DIR/plugins/installed_plugins.json (version 2), i.e.
                             plugins/cache/<marketplace>/<plugin>/<version>/ with skills/, agents/ and
                             .claude-plugin/plugin.json. Other cached versions are ignored.
            MCP servers      `mcpServers` in the global config file (source "user"), the project's `.mcp.json`
                             (source "project"), and each listed plugin's root `.mcp.json` or inline
                             `mcpServers` in its plugin.json (source "plugin").
        - Output shape:
            {
              "skills": [{"name", "source": "personal"|"project"|"plugin", "plugin": "<id>"|null,
                          "description", "tokens": int > 0, "double": bool, "hidden": bool, "new": bool}],
              "plugins": [{"id": "<name>@<marketplace>", "version", "skills": [names],
                           "agents": [{"name", "description", "tokens"}],
                           "stale": bool, "latest": str|null, "hidden": bool}],
              "mcp_servers": [{"name", "source": "user"|"project"|"plugin", "plugin": "<id>"|null,
                               "hidden": bool}],
              "connectors": {"env": "ENABLE_CLAUDEAI_MCP_SERVERS", "note": str}
            }
          A skill present from two sources appears once per source, each with "double": true. `tokens` is an
          estimate of the listing text (name, description, when_to_use; about 4 characters a token), so a longer
          description costs more. `description` is the frontmatter value with YAML quoting and folding resolved.
          `stale` is true only for the pack plugin (craftcms-claude-skills@craftcms-claude-skills) when its
          version is below `latest`. The connectors cannot be listed from files: the note says they are switched
          off per shell with ENABLE_CLAUDEAI_MCP_SERVERS=false.
        - `hidden`: a skill whose skillOverrides value in the merged project settings is "off", a skill of a
          hidden plugin, a plugin whose merged enabledPlugins value is false, an MCP server named in
          `disabledMcpjsonServers` or in a `deniedMcpServers` {"serverName": ...} entry.
        - `new`: the project's `.claude/settings.local.json` already holds a `skillOverrides` object and this
          personal or project skill has no entry in it (so a first run shows nothing as new).

    python3 scripts/skills_inventory.py apply --project <dir> [--skills a,b] [--plugins x@m] [--mcp s1,s2]
        Writes only <project>/.claude/settings.local.json (resolved through a symlink, never replacing the link),
        merging, every other key kept:
          - `skillOverrides`: each --skills name set to "off"; every other personal or project skill in the
            inventory that has no entry gets "on" (marks it reviewed, so a later skill shows as new); existing
            entries for other skills are kept as they are (for example "name-only").
          - `enabledPlugins`: each --plugins id set to false.
          - --mcp names from the project's `.mcp.json` are added to `disabledMcpjsonServers` (a settings key);
            user and plugin servers are added to `deniedMcpServers` as {"serverName": name}. Claude Code's
            `disabledMcpServers` lives per project in .claude.json, not in a settings file, so it is not written.
          - Never writes `disableClaudeAiConnectors`.
        When the file existed, its original bytes are saved first to a backup beside it whose name starts with
        `settings.local.json.bak`; a missing file is created without a backup. Refused with a non-zero exit, a
        message on stderr naming the file or the unknown item, and nothing written: invalid JSON, a top level that is not an object, a --skills name that exists only as a
        plugin skill (skillOverrides does not affect plugin skills; the message names the plugin), and any name
        that is not in the inventory. A second identical apply writes nothing (no file, no backup).

The tests build the config dir and project in a temp tree and run with a minimal environment (PATH, HOME,
CLAUDE_CONFIG_DIR, CRAFTCMS_SKILLS_LATEST_VERSION), so the caller's own config never decides a case.
The setup SKILL.md body budget (12 KB) is already enforced by scripts/validate-skills.sh.

    python3 -m unittest discover -s evals/tests -p 'test_ctx_s6.py' -v
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import tempfile
import textwrap
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
SCRIPT = REPO / "scripts" / "skills_inventory.py"
SKILL = REPO / "skills" / "craft-project-setup" / "SKILL.md"

PACK = "craftcms-claude-skills@craftcms-claude-skills"
MAILCHIMP = "mailchimp-claude-skills@mailchimp-claude-skills"
OTHER = "other-tool@other-market"
TEAM = "teamtool@team-market"

SEO_DESC = ("Audit a marketing site for search visibility: keyword gaps, meta titles, internal links, "
            "backlink opportunities, competitor rankings, content clusters, schema suggestions and a "
            "prioritized action list for the marketing team. Use for SEO audits, ranking drops and "
            "content strategy reviews across landing pages, blogs and campaign microsites.")
COPY_DESC = "Write marketing copy."


# =========================================================================
# Fixture tree
# =========================================================================


def write(path: Path, text: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)
    return path


def skill_md(name: str, description_yaml: str) -> str:
    return f"---\nname: {name}\ndescription: {description_yaml}\n---\n\n# {name}\n\nBody.\n"


def agent_md(name: str, description: str) -> str:
    return f'---\nname: {name}\ndescription: "{description}"\nmodel: sonnet\n---\n\nAgent body.\n'


def jdump(path: Path, data) -> Path:
    return write(path, json.dumps(data, indent=2) + "\n")


class World:
    """A fake machine: a config dir with personal skills and a plugin cache, plus a Craft project."""

    def __init__(self, base: Path, default_config: bool = False):
        self.base = base
        self.home = base / "home"
        self.cfg = self.home / ".claude" if default_config else self.home / ".claude-cfg"
        self.global_json = (self.home / ".claude.json") if default_config else (self.cfg / ".claude.json")
        self.project = base / "project"
        self.local = self.project / ".claude" / "settings.local.json"
        self.default_config = default_config
        self.build()

    def build(self) -> None:
        cfg, project = self.cfg, self.project
        # A manual pack clone, linked in as personal skills (the double).
        clone = self.base / "packclone" / "skills"
        write(clone / "craftcms" / "SKILL.md", skill_md("craftcms", '"Craft CMS 5 plugin development."'))
        (cfg / "skills").mkdir(parents=True)
        os.symlink(clone / "craftcms", cfg / "skills" / "craftcms")
        # Marketing personal skills.
        folded = "\n".join([">-"] + ["  " + line for line in textwrap.wrap(SEO_DESC, 70)])
        write(cfg / "skills" / "seo-audit" / "SKILL.md", skill_md("seo-audit", folded))
        write(cfg / "skills" / "copywriting" / "SKILL.md", skill_md("copywriting", COPY_DESC))
        write(cfg / "skills" / "blog-ideas" / "SKILL.md",
              skill_md("blog-ideas", '"Brainstorm blog post ideas for a marketing calendar."'))
        jdump(cfg / "settings.json", {
            "theme": "dark",
            "enabledPlugins": {PACK: True, MAILCHIMP: True, OTHER: False},
        })
        jdump(self.global_json, {"mcpServers": {"user-srv": {"command": "user-srv-bin"}}, "projects": {}})

        cache = cfg / "plugins" / "cache"
        installed = {}

        def plugin(pid: str, version: str, skills: dict, agents: dict, manifest_extra=None, mcp=None) -> Path:
            name, market = pid.split("@")
            root = cache / market / name / version
            jdump(root / ".claude-plugin" / "plugin.json", {"name": name, "version": version, **(manifest_extra or {})})
            for sname, desc in skills.items():
                write(root / "skills" / sname / "SKILL.md", skill_md(sname, f'"{desc}"'))
            for aname, desc in agents.items():
                write(root / "agents" / f"{aname}.md", agent_md(aname, desc))
            if mcp:
                jdump(root / ".mcp.json", {"mcpServers": mcp})
            installed[pid] = [{"scope": "user", "installPath": str(root), "version": version,
                               "installedAt": "2026-11-01T00:00:00.000Z", "lastUpdated": "2026-11-01T00:00:00.000Z"}]
            return root

        # A lingering older pack version; only the installed one counts.
        old = cache / "craftcms-claude-skills" / "craftcms-claude-skills" / "1.10.0"
        jdump(old / ".claude-plugin" / "plugin.json", {"name": "craftcms-claude-skills", "version": "1.10.0"})
        write(old / "skills" / "old-only" / "SKILL.md", skill_md("old-only", '"Removed long ago."'))
        plugin(PACK, "1.30.0",
               {"craftcms": "Craft CMS 5 plugin development.", "ddev": "DDEV local development."},
               {"craft-debugger": "Tracks down bugs in Craft CMS plugins."})
        plugin(MAILCHIMP, "1.0.0",
               {"mailchimp-template-language": "Author Mailchimp email templates."},
               {"mailchimp-template-builder": "Builds Mailchimp templates."},
               mcp={"mc-api": {"command": "mc-api-bin"}})
        plugin(OTHER, "2.0.0", {"other-skill": "A disabled plugin's skill."}, {})
        plugin(TEAM, "0.1.0", {"team-skill": "Team tooling."}, {},
               manifest_extra={"mcpServers": {"team-inline": {"command": "team-bin"}}})
        jdump(cfg / "plugins" / "installed_plugins.json", {"version": 2, "plugins": installed})

        # The Craft project.
        jdump(project / "composer.json", {"name": "acme/site", "require": {"craftcms/cms": "^5.12"}})
        write(project / ".claude" / "skills" / "project-deploy" / "SKILL.md",
              skill_md("project-deploy", '"Deploy this Craft site to production."'))
        write(project / ".claude" / "skills" / "copywriting" / "SKILL.md",
              skill_md("copywriting", '"Project copy guidelines."'))
        jdump(project / ".claude" / "settings.json", {"enabledPlugins": {TEAM: True}})
        jdump(project / ".mcp.json", {"mcpServers": {"proj-srv": {"command": "proj-srv-bin"}}})
        jdump(self.local, {"permissions": {"allow": ["Bash(ddev *)"]}})


def snapshot(root: Path) -> dict:
    """Every path under ROOT with its kind and content (bytes or link target)."""
    out = {}
    for dirpath, dirnames, filenames in os.walk(root, followlinks=False):
        for name in dirnames + filenames:
            p = Path(dirpath) / name
            rel = str(p.relative_to(root))
            if p.is_symlink():
                out[rel] = ("link", os.readlink(p))
            elif p.is_file():
                out[rel] = ("file", p.read_bytes())
            else:
                out[rel] = ("dir",)
    return out


# =========================================================================
# Base case
# =========================================================================


class Base(unittest.TestCase):
    default_config = False

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.w = World(Path(self.tmp.name), default_config=self.default_config)

    def tearDown(self):
        self.tmp.cleanup()

    def env(self, latest: str = "1.34.0") -> dict:
        env = {"PATH": os.environ.get("PATH", "/usr/bin:/bin"), "HOME": str(self.w.home),
               "CRAFTCMS_SKILLS_LATEST_VERSION": latest}
        if not self.w.default_config:
            env["CLAUDE_CONFIG_DIR"] = str(self.w.cfg)
        return env

    def run_script(self, *args, latest: str = "1.34.0") -> subprocess.CompletedProcess:
        return subprocess.run([sys.executable, str(SCRIPT), *args], env=self.env(latest), cwd=str(self.w.project),
                              capture_output=True, text=True, timeout=60)

    def inventory(self, latest: str = "1.34.0") -> dict:
        res = self.run_script("--project", str(self.w.project), latest=latest)
        self.assertEqual(res.returncode, 0, f"inventory failed (exit {res.returncode}): {res.stderr.strip()[:400]}")
        try:
            data = json.loads(res.stdout)
        except ValueError as exc:
            self.fail(f"inventory stdout is not JSON ({exc}): {res.stdout[:200]!r}")
        self.assertIsInstance(data, dict)
        return data

    def apply(self, skills="seo-audit,copywriting", plugins=MAILCHIMP, mcp="user-srv,proj-srv"):
        args = ["apply", "--project", str(self.w.project)]
        if skills:
            args += ["--skills", skills]
        if plugins:
            args += ["--plugins", plugins]
        if mcp:
            args += ["--mcp", mcp]
        return self.run_script(*args)

    def applied(self, **kw) -> dict:
        res = self.apply(**kw)
        self.assertEqual(res.returncode, 0, f"apply failed (exit {res.returncode}): {res.stderr.strip()[:400]}")
        return json.loads(self.w.local.read_text())

    @staticmethod
    def skills(data, name, source=None):
        return [s for s in data.get("skills", []) if s.get("name") == name and (source is None or s.get("source") == source)]

    def one_skill(self, data, name, source):
        found = self.skills(data, name, source)
        self.assertEqual(len(found), 1, f"expected one {source} skill {name!r}, got {found}")
        return found[0]

    def plugin(self, data, pid):
        found = [p for p in data.get("plugins", []) if p.get("id") == pid]
        self.assertEqual(len(found), 1, f"expected plugin {pid!r} once, got {[p.get('id') for p in data.get('plugins', [])]}")
        return found[0]

    def server(self, data, name):
        found = [s for s in data.get("mcp_servers", []) if s.get("name") == name]
        self.assertEqual(len(found), 1, f"expected MCP server {name!r} once, got {data.get('mcp_servers')}")
        return found[0]

    def backups(self):
        return sorted(p.name for p in self.w.local.parent.iterdir() if p.name.startswith("settings.local.json.bak"))


# =========================================================================
# Inventory
# =========================================================================


class Inventory(Base):
    def test_prints_json_with_every_section(self):
        data = self.inventory()
        for key in ("skills", "plugins", "mcp_servers", "connectors"):
            self.assertIn(key, data)

    def test_personal_skills_listed_including_a_symlinked_one(self):
        data = self.inventory()
        for name in ("craftcms", "seo-audit", "copywriting", "blog-ideas"):
            self.one_skill(data, name, "personal")

    def test_project_skills_listed(self):
        data = self.inventory()
        self.assertEqual(self.one_skill(data, "project-deploy", "project")["description"],
                         "Deploy this Craft site to production.")

    def test_descriptions_resolve_quoting_and_folding(self):
        data = self.inventory()
        self.assertEqual(self.one_skill(data, "seo-audit", "personal")["description"], SEO_DESC)
        self.assertEqual(self.one_skill(data, "copywriting", "personal")["description"], COPY_DESC)
        self.assertEqual(self.one_skill(data, "craftcms", "personal")["description"], "Craft CMS 5 plugin development.")

    def test_every_skill_has_a_description_and_a_token_estimate(self):
        data = self.inventory()
        self.assertTrue(data["skills"])
        for s in data["skills"]:
            self.assertTrue(s.get("description"), f"no description: {s}")
            self.assertIsInstance(s.get("tokens"), int, f"no token estimate: {s}")
            self.assertGreater(s["tokens"], 0, s)
        self.assertGreater(self.one_skill(data, "seo-audit", "personal")["tokens"],
                           self.one_skill(data, "copywriting", "personal")["tokens"])

    def test_enabled_plugins_listed_with_skills_and_agents(self):
        data = self.inventory()
        pack, mc = self.plugin(data, PACK), self.plugin(data, MAILCHIMP)
        self.assertEqual(sorted(pack["skills"]), ["craftcms", "ddev"])
        self.assertEqual([a["name"] for a in pack["agents"]], ["craft-debugger"])
        self.assertEqual(pack["version"], "1.30.0")
        self.assertEqual(sorted(mc["skills"]), ["mailchimp-template-language"])
        agent = mc["agents"][0]
        self.assertEqual((agent["name"], agent["description"]), ("mailchimp-template-builder", "Builds Mailchimp templates."))
        self.assertGreater(agent["tokens"], 0)

    def test_plugin_skills_listed_with_their_plugin_id(self):
        data = self.inventory()
        self.assertEqual(self.one_skill(data, "mailchimp-template-language", "plugin")["plugin"], MAILCHIMP)
        self.assertEqual(self.one_skill(data, "ddev", "plugin")["plugin"], PACK)

    def test_disabled_plugin_and_stale_cache_versions_not_listed(self):
        data = self.inventory()
        self.assertNotIn(OTHER, [p.get("id") for p in data["plugins"]])
        self.assertEqual(self.skills(data, "other-skill"), [], "a disabled plugin's skill was listed")
        self.assertEqual(self.skills(data, "old-only"), [], "a non-installed cached version was read")

    def test_plugin_enabled_in_project_settings_listed(self):
        data = self.inventory()
        self.assertEqual(self.plugin(data, TEAM)["skills"], ["team-skill"])

    def test_mcp_servers_listed_by_source(self):
        data = self.inventory()
        self.assertEqual(self.server(data, "user-srv")["source"], "user")
        self.assertEqual(self.server(data, "proj-srv")["source"], "project")
        mc = self.server(data, "plugin:mailchimp-claude-skills:mc-api")
        self.assertEqual((mc["source"], mc["plugin"]), ("plugin", MAILCHIMP))
        inline = self.server(data, "plugin:teamtool:team-inline")
        self.assertEqual((inline["source"], inline["plugin"]), ("plugin", TEAM))

    def test_pack_skill_as_personal_and_plugin_flagged_double(self):
        data = self.inventory()
        self.assertTrue(self.one_skill(data, "craftcms", "personal")["double"])
        self.assertTrue(self.one_skill(data, "craftcms", "plugin")["double"])
        self.assertFalse(self.one_skill(data, "ddev", "plugin")["double"])
        self.assertFalse(self.one_skill(data, "seo-audit", "personal")["double"])

    def test_same_name_as_personal_and_project_skill_flagged_double(self):
        data = self.inventory()
        self.assertTrue(self.one_skill(data, "copywriting", "personal")["double"])
        self.assertTrue(self.one_skill(data, "copywriting", "project")["double"])

    def test_pack_plugin_below_latest_flagged_stale(self):
        pack = self.plugin(self.inventory(latest="1.34.0"), PACK)
        self.assertTrue(pack["stale"])
        self.assertEqual((pack["version"], pack["latest"]), ("1.30.0", "1.34.0"))

    def test_pack_plugin_at_latest_not_stale(self):
        self.assertFalse(self.plugin(self.inventory(latest="1.30.0"), PACK)["stale"])

    def test_versions_compare_numerically_and_ignore_a_leading_v(self):
        self.assertFalse(self.plugin(self.inventory(latest="1.4.0"), PACK)["stale"], "1.30.0 is above 1.4.0")
        self.assertTrue(self.plugin(self.inventory(latest="v1.100.0"), PACK)["stale"], "1.30.0 is below 1.100.0")

    def test_non_pack_plugin_never_flagged_stale(self):
        self.assertFalse(self.plugin(self.inventory(latest="9.0.0"), MAILCHIMP)["stale"])

    def test_connectors_noted_through_the_environment_variable(self):
        conn = self.inventory()["connectors"]
        self.assertEqual(conn.get("env"), "ENABLE_CLAUDEAI_MCP_SERVERS")
        self.assertIn("ENABLE_CLAUDEAI_MCP_SERVERS=false", conn.get("note", ""))

    def test_inventory_writes_nothing(self):
        before = snapshot(Path(self.tmp.name))
        self.inventory()
        self.assertEqual(snapshot(Path(self.tmp.name)), before, "the inventory changed the fixture tree")

    def test_nothing_is_new_or_hidden_on_a_first_run(self):
        data = self.inventory()
        self.assertEqual([s["name"] for s in data["skills"] if s.get("new")], [])
        self.assertEqual([s["name"] for s in data["skills"] if s.get("hidden")], [])


class DefaultConfigDir(Base):
    default_config = True

    def test_defaults_to_home_claude_and_home_claude_json(self):
        data = self.inventory()
        self.one_skill(data, "seo-audit", "personal")
        self.assertEqual(self.server(data, "user-srv")["source"], "user")
        self.plugin(data, PACK)


# =========================================================================
# Apply
# =========================================================================


class Apply(Base):
    def test_writes_overrides_plugins_and_mcp_keys(self):
        local = self.applied()
        self.assertEqual(local["skillOverrides"]["seo-audit"], "off")
        self.assertEqual(local["skillOverrides"]["copywriting"], "off")
        self.assertIs(local["enabledPlugins"][MAILCHIMP], False)
        self.assertIn("proj-srv", local.get("disabledMcpjsonServers", []))
        self.assertIn({"serverName": "user-srv"}, local.get("deniedMcpServers", []))
        self.assertNotIn("user-srv", local.get("disabledMcpjsonServers", []))
        self.assertNotIn("disableClaudeAiConnectors", local)
        self.assertNotIn("disabledMcpServers", local, "disabledMcpServers is not a settings-file key")

    def test_other_keys_kept(self):
        local = self.applied()
        self.assertEqual(local["permissions"], {"allow": ["Bash(ddev *)"]})

    def test_unhidden_skills_marked_on_and_existing_values_kept(self):
        data = json.loads(self.w.local.read_text())
        data["skillOverrides"] = {"blog-ideas": "name-only"}
        self.w.local.write_text(json.dumps(data))
        local = self.applied()
        self.assertEqual(local["skillOverrides"]["blog-ideas"], "name-only")
        for name in ("craftcms", "project-deploy"):
            self.assertEqual(local["skillOverrides"].get(name), "on", f"{name} not marked reviewed")

    def test_backup_of_the_original_bytes_when_the_file_existed(self):
        original = self.w.local.read_bytes()
        self.applied()
        found = self.backups()
        self.assertEqual(len(found), 1, f"backups: {found}")
        self.assertEqual((self.w.local.parent / found[0]).read_bytes(), original)

    def test_missing_file_created_without_a_backup(self):
        self.w.local.unlink()
        local = self.applied()
        self.assertEqual(local["skillOverrides"]["seo-audit"], "off")
        self.assertEqual(self.backups(), [])

    def test_only_the_local_settings_file_and_its_backup_change(self):
        cfg_before = snapshot(self.w.home)
        proj_before = snapshot(self.w.project)
        user_settings = (self.w.cfg / "settings.json").read_bytes()
        self.applied()
        self.assertEqual((self.w.cfg / "settings.json").read_bytes(), user_settings, "user settings changed")
        self.assertEqual(snapshot(self.w.home), cfg_before, "the config dir changed")
        proj_after = snapshot(self.w.project)
        changed = {k for k in set(proj_before) | set(proj_after) if proj_before.get(k) != proj_after.get(k)}
        allowed = {".claude/settings.local.json"} | {f".claude/{b}" for b in self.backups()}
        self.assertEqual(changed - allowed, set(), f"unexpected project changes: {changed - allowed}")

    def test_invalid_json_refused_and_nothing_changes(self):
        self.w.local.write_text('{"permissions": {"allow": [}\n')
        before = snapshot(Path(self.tmp.name))
        res = self.apply()
        self.assertNotEqual(res.returncode, 0, "invalid JSON was accepted")
        self.assertIn("settings.local.json", res.stderr, "the refusal does not name the file")
        self.assertEqual(snapshot(Path(self.tmp.name)), before)

    def test_non_object_top_level_refused_and_nothing_changes(self):
        self.w.local.write_text("[1, 2]\n")
        before = snapshot(Path(self.tmp.name))
        res = self.apply()
        self.assertNotEqual(res.returncode, 0, "a top-level array was accepted")
        self.assertIn("settings.local.json", res.stderr, "the refusal does not name the file")
        self.assertEqual(snapshot(Path(self.tmp.name)), before)

    def test_second_identical_apply_changes_nothing(self):
        self.applied()
        before = snapshot(Path(self.tmp.name))
        res = self.apply()
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertEqual(snapshot(Path(self.tmp.name)), before, "a repeat apply wrote again")

    def test_plugin_only_skill_refused_naming_its_plugin(self):
        before = snapshot(Path(self.tmp.name))
        res = self.apply(skills="mailchimp-template-language", plugins=None, mcp=None)
        self.assertNotEqual(res.returncode, 0, "a plugin skill was accepted for skillOverrides")
        self.assertIn(MAILCHIMP, res.stdout + res.stderr)
        self.assertEqual(snapshot(Path(self.tmp.name)), before)

    def test_unknown_names_refused(self):
        for kw in ({"skills": "no-such-skill", "plugins": None, "mcp": None},
                   {"skills": None, "plugins": "nope@nowhere", "mcp": None},
                   {"skills": None, "plugins": None, "mcp": "ghost-srv"}):
            with self.subTest(**kw):
                before = snapshot(Path(self.tmp.name))
                res = self.apply(**kw)
                self.assertNotEqual(res.returncode, 0, f"accepted {kw}")
                name = next(v for v in kw.values() if v)
                self.assertIn(name, res.stderr, "the refusal does not name the unknown item")
                self.assertEqual(snapshot(Path(self.tmp.name)), before)

    def test_writes_through_a_symlinked_local_file(self):
        target = jdump(self.w.base / "elsewhere" / "local.json", {"permissions": {"allow": []}})
        self.w.local.unlink()
        os.symlink(target, self.w.local)
        res = self.apply()
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertTrue(self.w.local.is_symlink(), "the symlink was replaced")
        self.assertEqual(json.loads(target.read_text())["skillOverrides"]["seo-audit"], "off")


# =========================================================================
# Rerun
# =========================================================================


class Rerun(Base):
    def test_rerun_marks_what_was_hidden(self):
        self.applied()
        data = self.inventory()
        self.assertTrue(self.one_skill(data, "seo-audit", "personal")["hidden"])
        self.assertFalse(self.one_skill(data, "blog-ideas", "personal")["hidden"])
        self.assertTrue(self.plugin(data, MAILCHIMP)["hidden"], "a hidden plugin must still be listed as hidden")
        self.assertTrue(self.one_skill(data, "mailchimp-template-language", "plugin")["hidden"])
        self.assertFalse(self.plugin(data, PACK)["hidden"])
        self.assertTrue(self.server(data, "user-srv")["hidden"])
        self.assertTrue(self.server(data, "proj-srv")["hidden"])
        self.assertFalse(self.server(data, "plugin:teamtool:team-inline")["hidden"])

    def test_skill_added_after_apply_shows_as_new(self):
        self.applied()
        write(self.w.cfg / "skills" / "social-posts" / "SKILL.md",
              skill_md("social-posts", '"Draft social media posts."'))
        data = self.inventory()
        added = self.one_skill(data, "social-posts", "personal")
        self.assertTrue(added["new"])
        self.assertFalse(added["hidden"])
        self.assertEqual([s["name"] for s in data["skills"] if s.get("new")], ["social-posts"])


# =========================================================================
# craft-project-setup SKILL.md
# =========================================================================


class SetupSkill(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        text = SKILL.read_text()
        refs = sorted(set(re.findall(r"references/[\w.-]+\.md", text)))
        for ref in refs:
            path = SKILL.parent / ref
            if path.is_file():
                text += "\n\n" + path.read_text()
        cls.paras = [p for p in re.split(r"\n\s*\n", text) if p.strip()]

    def para_with(self, *patterns):
        return [p for p in self.paras if all(re.search(pat, p, re.I | re.S) for pat in patterns)]

    def test_step_runs_the_inventory_and_proposes_unrelated_items_from_descriptions(self):
        self.assertTrue(self.para_with(r"skills_inventory\.py", r"unrelated", r"description"),
                        "no paragraph runs skills_inventory.py and proposes unrelated items from their descriptions")

    def test_unsure_items_stay_on(self):
        self.assertTrue(self.para_with(r"\b(unsure|uncertain|not sure|in doubt)\b",
                                       r"\b(stays?|kept|keep|leave|left)\b[^.]{0,20}\bon\b"),
                        "no paragraph says unsure items stay on")

    def test_write_only_on_an_explicit_yes_from_the_users_own_message(self):
        self.assertTrue(self.para_with(r"skills_inventory\.py apply", r"explicit yes", r"user's own message"),
                        "no paragraph ties `skills_inventory.py apply` to an explicit yes from the user's own message")

    def test_connectors_explained_through_the_environment_variable(self):
        self.assertTrue(self.para_with(r"ENABLE_CLAUDEAI_MCP_SERVERS=false", r"shell"),
                        "connectors are not explained through ENABLE_CLAUDEAI_MCP_SERVERS=false per shell")
        for p in self.para_with(r"disableClaudeAiConnectors"):
            self.assertRegex(p, r"(?i)\b(instead of|never|not)\b",
                             "disableClaudeAiConnectors may only appear as the thing not to use")


if __name__ == "__main__":
    unittest.main()

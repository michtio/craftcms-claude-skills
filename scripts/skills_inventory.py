#!/usr/bin/env python3
"""List the skills, plugins and MCP servers a Claude Code session in a project loads, and hide unrelated ones.

    python3 scripts/skills_inventory.py --project <dir>
    python3 scripts/skills_inventory.py apply --project <dir> [--skills a,b] [--plugins x@m] [--mcp s1,s2]

The first form is read-only: it prints one JSON object (skills, plugins, mcp_servers, connectors) and writes
nothing. Sources: personal skills in $CLAUDE_CONFIG_DIR/skills (default ~/.claude/skills), project skills in
<project>/.claude/skills, plugins enabled in the user, project and project-local settings (read from the
`installPath` in plugins/installed_plugins.json), and MCP servers from the global config file
($CLAUDE_CONFIG_DIR/.claude.json when the variable is set, else ~/.claude.json), the project's `.mcp.json` and each
listed plugin. Each skill and agent carries an estimated listing cost in tokens (about 4 characters a token). A skill
name present from two sources is flagged `double`; the pack plugin below the latest GitHub release is flagged
`stale`. The latest version is asked from the GitHub latest-release API (3 second limit, no project or user data,
skipped when CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC, DISABLE_UPDATES or DISABLE_AUTOUPDATER is set); on any
failure `latest` is null and nothing is flagged stale. CRAFTCMS_SKILLS_LATEST_VERSION replaces the lookup (tests).

`apply` writes only <project>/.claude/settings.local.json (through a symlink), merging with every other key kept:
`skillOverrides` ("off" for each --skills name, "on" for every other personal or project skill without an entry),
`enabledPlugins` (false for each --plugins id), `disabledMcpjsonServers` for the project's `.mcp.json` servers and
`deniedMcpServers` ({"serverName": name}) for user and plugin servers. The original bytes are saved to a
timestamped backup beside the file first. Invalid JSON, a non-object top level, a plugin-only skill and any unknown
name are refused (exit 1, nothing written). An apply that changes nothing writes nothing. `craft-project-setup`
runs `apply` only after an explicit yes in the user's own message.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import re
import sys
import urllib.request
from pathlib import Path

from settings_io import SettingsError, read_settings, write_settings

PACK = "craftcms-claude-skills@craftcms-claude-skills"
RELEASE_URL = "https://api.github.com/repos/michtio/craftcms-claude-skills/releases/latest"
CONNECTORS_ENV = "ENABLE_CLAUDEAI_MCP_SERVERS"
CONNECTORS_NOTE = (
    "The claude.ai connectors are not listed in any local file. To keep them out of a session, start Claude Code "
    "from a shell with ENABLE_CLAUDEAI_MCP_SERVERS=false (per shell, so a session started without it still gets "
    "them); setup never writes disableClaudeAiConnectors, which nothing can turn back on."
)
NO_TRAFFIC = ("CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC", "DISABLE_UPDATES", "DISABLE_AUTOUPDATER")


# =========================================================================
# Small readers
# =========================================================================


def read_json(path: Path) -> dict:
    """PATH as a JSON object, or {} when it is missing, unreadable or not an object (the inventory never fails)."""
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def _unquote_double(text: str) -> str:
    """A YAML double-quoted scalar body (without the quotes): fold line breaks, resolve escapes."""
    text = re.sub(r"[ \t]*\n[ \t]*", " ", text)
    try:
        return json.loads('"' + text.replace("\t", "\\t") + '"')
    except ValueError:
        return text.replace('\\"', '"').replace("\\\\", "\\")


def frontmatter(path: Path) -> dict:
    """Top-level scalar keys of a Markdown file's YAML frontmatter, with quoting and folding resolved."""
    try:
        text = path.read_text(encoding="utf-8")
    except OSError:
        return {}
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return {}
    try:
        end = next(i for i in range(1, len(lines)) if lines[i].strip() == "---")
    except StopIteration:
        return {}
    body, out, i = lines[1:end], {}, 0
    while i < len(body):
        m = re.match(r"^([A-Za-z0-9_-]+):(?:\s+(.*))?$", body[i])
        i += 1
        if not m:
            continue
        key, value = m.group(1), (m.group(2) or "").strip()
        cont = []
        while i < len(body) and (body[i].startswith((" ", "\t")) or not body[i].strip()):
            cont.append(body[i])
            i += 1
        while cont and not cont[-1].strip():
            cont.pop()
        if value.startswith('"'):
            raw = "\n".join([value[1:]] + cont)
            close = re.search(r'(?<!\\)(?:\\\\)*"', raw)
            out[key] = _unquote_double(raw[: close.end() - 1] if close else raw)
        elif value.startswith("'"):
            raw = re.sub(r"[ \t]*\n[ \t]*", " ", "\n".join([value[1:]] + cont))
            close = re.search(r"'(?!')", raw)
            out[key] = (raw[: close.start()] if close else raw).replace("''", "'")
        elif value[:1] in (">", "|"):
            stripped = [line.strip() for line in cont]
            if value[0] == "|":
                out[key] = "\n".join(stripped)
            else:
                paras, cur = [], []
                for line in stripped:
                    if line:
                        cur.append(line)
                    else:
                        paras.append(" ".join(cur))
                        cur = []
                paras.append(" ".join(cur))
                out[key] = "\n".join(paras)
        else:
            out[key] = " ".join([value] + [c.strip() for c in cont if c.strip()]).strip()
    return out


def tokens(*parts: str) -> int:
    """Estimated listing cost: about 4 characters a token, at least 1."""
    return max(1, math.ceil(len(" ".join(p for p in parts if p)) / 4))


def version_key(value: str) -> tuple[int, ...] | None:
    """A version string as a tuple of numbers (a leading `v` ignored), or None when it is not dotted digits."""
    value = (value or "").strip()
    value = value[1:] if value[:1] in ("v", "V") else value
    if not re.fullmatch(r"\d+(\.\d+)*", value):
        return None
    return tuple(int(n) for n in value.split("."))


def is_below(installed: str, latest: str) -> bool:
    a, b = version_key(installed), version_key(latest)
    if a is None or b is None:
        return False
    n = max(len(a), len(b))
    return a + (0,) * (n - len(a)) < b + (0,) * (n - len(b))


def latest_version(network: bool) -> str | None:
    """The latest pack release, from the env override or the GitHub API; None on any failure."""
    override = os.environ.get("CRAFTCMS_SKILLS_LATEST_VERSION")
    if override is not None:
        key = version_key(override)
        return ".".join(map(str, key)) if key else None
    if not network or any(os.environ.get(v) for v in NO_TRAFFIC):
        return None
    try:
        req = urllib.request.Request(RELEASE_URL, headers={"Accept": "application/vnd.github+json",
                                                           "User-Agent": "craftcms-claude-skills"})
        with urllib.request.urlopen(req, timeout=3) as resp:
            tag = json.loads(resp.read().decode("utf-8")).get("tag_name", "")
    except Exception:  # noqa: BLE001 - offline, rate-limited, bad JSON: the version stays unknown
        return None
    key = version_key(str(tag))
    return ".".join(map(str, key)) if key else None


# =========================================================================
# Inventory
# =========================================================================


def config_paths() -> tuple[Path, Path]:
    """The config dir and the global config file."""
    env = os.environ.get("CLAUDE_CONFIG_DIR")
    if env:
        return Path(env), Path(env) / ".claude.json"
    return Path.home() / ".claude", Path.home() / ".claude.json"


def skill_dirs(root: Path) -> list[tuple[str, Path]]:
    """(directory name, SKILL.md) for every skill under ROOT, symlinked directories included."""
    if not root.is_dir():
        return []
    return [(d.name, d / "SKILL.md") for d in sorted(root.iterdir()) if (d / "SKILL.md").is_file()]


def skill_entry(dirname: str, md: Path, source: str, plugin: str | None) -> dict:
    fm = frontmatter(md)
    name = fm.get("name") or dirname
    desc = fm.get("description") or ""
    return {"name": name, "source": source, "plugin": plugin, "description": desc,
            "tokens": tokens(name, desc, fm.get("when_to_use", "")), "double": False, "hidden": False, "new": False}


def install_root(entries, project: Path) -> Path | None:
    """The installPath to read: this project's install first, then a user install, then any."""
    if not isinstance(entries, list):
        return None
    valid = [e for e in entries if isinstance(e, dict) and e.get("installPath")]
    ranked = ([e for e in valid if e.get("projectPath") and Path(e["projectPath"]).resolve() == project]
              + [e for e in valid if e.get("scope") == "user"] + valid)
    for e in ranked:
        root = Path(e["installPath"])
        if root.is_dir():
            return root
    return None


def plugin_servers(root: Path, manifest: dict) -> list[str]:
    names = []
    mcp = read_json(root / ".mcp.json")
    servers = mcp.get("mcpServers", mcp)
    if isinstance(servers, dict):
        names += list(servers)
    inline = manifest.get("mcpServers")
    if isinstance(inline, str):
        inline = read_json(root / inline)
        inline = inline.get("mcpServers", inline)
    if isinstance(inline, dict):
        names += [n for n in inline if n not in names]
    return names


def inventory(project: Path, network: bool = True) -> dict:
    project = project.resolve()
    cfg, global_file = config_paths()
    user = read_json(cfg / "settings.json")
    shared = read_json(project / ".claude" / "settings.json")
    local = read_json(project / ".claude" / "settings.local.json")
    layers = [user, shared, local]

    def merged_dict(key: str) -> dict:
        out: dict = {}
        for layer in layers:
            if isinstance(layer.get(key), dict):
                out.update(layer[key])
        return out

    def merged_list(key: str) -> list:
        out: list = []
        for layer in layers:
            if isinstance(layer.get(key), list):
                out += layer[key]
        return out

    overrides = merged_dict("skillOverrides")
    local_overrides = local.get("skillOverrides")
    disabled_mcpjson = {n for n in merged_list("disabledMcpjsonServers") if isinstance(n, str)}
    denied = {e.get("serverName") for e in merged_list("deniedMcpServers") if isinstance(e, dict)}

    skills: list[dict] = []
    for source, root in (("personal", cfg / "skills"), ("project", project / ".claude" / "skills")):
        for dirname, md in skill_dirs(root):
            s = skill_entry(dirname, md, source, None)
            s["hidden"] = overrides.get(s["name"]) == "off"
            s["new"] = isinstance(local_overrides, dict) and s["name"] not in local_overrides
            skills.append(s)

    # Plugins: listed when true in any settings layer; the last layer that names it decides `hidden`.
    enabled: dict[str, bool] = {}
    listed: list[str] = []
    for layer in layers:
        ep = layer.get("enabledPlugins")
        if isinstance(ep, dict):
            for pid, on in ep.items():
                enabled[pid] = on is not False
                if on is True and pid not in listed:
                    listed.append(pid)
    installed = read_json(cfg / "plugins" / "installed_plugins.json").get("plugins", {})
    latest = latest_version(network) if PACK in listed else None

    plugins, servers = [], []
    for pid in listed:
        root = install_root(installed.get(pid) if isinstance(installed, dict) else None, project)
        if root is None:
            continue
        manifest = read_json(root / ".claude-plugin" / "plugin.json")
        hidden = not enabled.get(pid, True)
        version = str(manifest.get("version") or root.name)
        names = []
        for dirname, md in skill_dirs(root / "skills"):
            s = skill_entry(dirname, md, "plugin", pid)
            s["hidden"] = hidden
            skills.append(s)
            names.append(s["name"])
        agents = []
        if (root / "agents").is_dir():
            for md in sorted((root / "agents").glob("*.md")):
                fm = frontmatter(md)
                name, desc = fm.get("name") or md.stem, fm.get("description") or ""
                agents.append({"name": name, "description": desc, "tokens": tokens(name, desc)})
        plugins.append({"id": pid, "version": version, "skills": names, "agents": agents,
                        "stale": pid == PACK and latest is not None and is_below(version, latest),
                        "latest": latest if pid == PACK else None, "hidden": hidden})
        for name in plugin_servers(root, manifest):
            scoped = f"plugin:{pid.split('@')[0]}:{name}"
            servers.append({"name": scoped, "key": name, "source": "plugin", "plugin": pid,
                            "hidden": hidden or scoped in denied})

    counts: dict[str, int] = {}
    for s in skills:
        counts[s["name"]] = counts.get(s["name"], 0) + 1
    for s in skills:
        s["double"] = counts[s["name"]] > 1

    glob = read_json(global_file)
    user_servers = list(glob.get("mcpServers", {}) or {})
    proj_state = (glob.get("projects") or {}).get(str(project), {})
    if isinstance(proj_state, dict) and isinstance(proj_state.get("mcpServers"), dict):
        user_servers += [n for n in proj_state["mcpServers"] if n not in user_servers]
    head = [{"name": n, "source": "user", "plugin": None, "hidden": n in denied} for n in user_servers]
    mcpjson = read_json(project / ".mcp.json").get("mcpServers", {})
    head += [{"name": n, "source": "project", "plugin": None, "hidden": n in disabled_mcpjson or n in denied}
             for n in (mcpjson if isinstance(mcpjson, dict) else {})]

    return {"skills": skills, "plugins": plugins, "mcp_servers": head + servers,
            "connectors": {"env": CONNECTORS_ENV, "note": CONNECTORS_NOTE}}


# =========================================================================
# Apply
# =========================================================================


def names(value: str | None) -> list[str]:
    return [n.strip() for n in (value or "").split(",") if n.strip()]


def apply(project: Path, skills: list[str], plugins: list[str], mcp: list[str]) -> int:
    project = project.resolve()
    try:
        loaded = read_settings(project / ".claude" / "settings.local.json")
    except SettingsError as exc:
        print(f"skills_inventory: {exc}", file=sys.stderr)
        return 1
    inv = inventory(project, network=False)

    own = {s["name"] for s in inv["skills"] if s["source"] in ("personal", "project")}
    # A skill another settings source already mentions (user or shared project settings) is never seeded locally.
    elsewhere: set[str] = set()
    for src in (read_json(config_paths()[0] / "settings.json"), read_json(project / ".claude" / "settings.json")):
        if isinstance(src.get("skillOverrides"), dict):
            elsewhere |= set(src["skillOverrides"])
    errors = []
    for name in skills:
        if name in own:
            continue
        owners = sorted({s["plugin"] for s in inv["skills"] if s["name"] == name and s["plugin"]})
        if owners:
            errors.append(f"{name} is a plugin skill ({', '.join(owners)}); skillOverrides does not hide plugin "
                          f"skills. Hide the whole plugin with --plugins {owners[0]} instead.")
        else:
            errors.append(f"unknown skill: {name}")
    known_plugins = {p["id"] for p in inv["plugins"]}
    errors += [f"unknown plugin: {p}" for p in plugins if p not in known_plugins]
    by_source: dict[str, set] = {}
    for srv in inv["mcp_servers"]:
        by_source.setdefault(srv["name"], set()).add(srv["source"])
    errors += [f"unknown MCP server: {n}" for n in mcp if n not in by_source]
    if errors:
        for e in errors:
            print(f"skills_inventory: {e}", file=sys.stderr)
        print(f"skills_inventory: nothing written to {loaded.path}.", file=sys.stderr)
        return 1

    settings = json.loads(json.dumps(loaded.data))  # deep copy, to compare before writing
    for key, kind in (("skillOverrides", dict), ("enabledPlugins", dict),
                      ("disabledMcpjsonServers", list), ("deniedMcpServers", list)):
        if key in settings and not isinstance(settings[key], kind):
            print(f"skills_inventory: {loaded.path}: `{key}` is not a JSON {kind.__name__ if kind is list else 'object'}"
                  "; nothing written.", file=sys.stderr)
            return 1

    seed = sorted(n for n in own if n not in elsewhere)
    if skills or seed:
        overrides = settings.setdefault("skillOverrides", {})
        for name in skills:
            overrides[name] = "off"
        for name in seed:
            overrides.setdefault(name, "on")
    if plugins:
        ep = settings.setdefault("enabledPlugins", {})
        for pid in plugins:
            ep[pid] = False
    for name in mcp:
        sources = by_source[name]
        if "project" in sources:
            lst = settings.setdefault("disabledMcpjsonServers", [])
            if name not in lst:
                lst.append(name)
        if sources & {"user", "plugin"}:
            lst = settings.setdefault("deniedMcpServers", [])
            if {"serverName": name} not in lst:
                lst.append({"serverName": name})

    if settings == loaded.data:
        print(f"Nothing to change in {loaded.path}.")
        return 0
    backup = write_settings(loaded, settings)
    print(f"Updated {loaded.path}" + (f" (backup: {backup.name})." if backup else "."))
    print("The change applies to sessions started in this project from now on.")
    return 0


# =========================================================================
# Entry point
# =========================================================================


def main(argv: list[str]) -> int:
    if argv[:1] == ["apply"]:
        ap = argparse.ArgumentParser(prog="skills_inventory.py apply")
        ap.add_argument("--project", required=True)
        ap.add_argument("--skills")
        ap.add_argument("--plugins")
        ap.add_argument("--mcp")
        args = ap.parse_args(argv[1:])
        try:
            return apply(Path(args.project), names(args.skills), names(args.plugins), names(args.mcp))
        except (OSError, RuntimeError) as exc:
            print(f"skills_inventory: {exc}", file=sys.stderr)
            return 1
    ap = argparse.ArgumentParser(prog="skills_inventory.py")
    ap.add_argument("--project", default=".")
    args = ap.parse_args(argv)
    json.dump(inventory(Path(args.project)), sys.stdout, indent=2, ensure_ascii=False)
    sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

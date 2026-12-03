#!/usr/bin/env python3
"""The project's local queue of pack learnings (learning-loop spec, R2 to R4).

The orchestrating session queues each non-empty `Learnings:` line of a verified
hand-back here, and at the end of a build or review follows
skills/craft-project-setup/references/pack-learnings.md to ask before anything
is reported. This script never posts, never touches the network and never
reads anything outside the project and this pack.

    python3 scripts/learnings.py --project DIR add "<text>" [--agent NAME]
    python3 scripts/learnings.py --project DIR list
    python3 scripts/learnings.py --project DIR render [ID ...]
    python3 scripts/learnings.py --project DIR clear [ID ...]

add     Scrubs the text (absolute and home paths, domains, URLs outside a short
        list of public documentation hosts, email addresses and token-like
        strings), splits it on " ; " and appends one JSON line per learning to
        <project>/.ai/pack-learnings.jsonl. Queues nothing for `none`, empty
        text, or when the project's CLAUDE.md says `Pack learnings: off`.
list    Prints one line per queued entry: id, time, agent, text.
render  Prints each entry (or only the given ids) as an issue body with the
        headings of .github/ISSUE_TEMPLATE/learning.yml, in its order.
clear   Removes the given ids, or every entry when none are given. Clear only
        what was posted.

The queue is local only: setup lists it in the project's .gitignore.
Python 3.9+, standard library only.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

PACK = Path(__file__).resolve().parent.parent
QUEUE_REL = Path(".ai") / "pack-learnings.jsonl"
HEADINGS = ["Pack version", "Craft version", "Skill or agent", "What happened",
            "What was expected", "Evidence", "Scrub note"]
MAX_TEXT = 1500

# Public documentation hosts a learning may cite as evidence. Any other host is removed.
DOC_HOSTS = ("craftcms.com", "php.net", "developer.mozilla.org", "packagist.org", "pestphp.com",
             "ddev.readthedocs.io", "ddev.com", "getcomposer.org", "tailwindcss.com", "vitejs.dev",
             "servd.host", "fortrabbit.com", "docs.anthropic.com", "code.claude.com")
# github.com only for public Craft and pack repositories.
GITHUB_OK = re.compile(r"^https?://github\.com/(craftcms|michtio/craftcms-claude-skills)(/|$)", re.I)

TLDS = ("com|net|org|io|co|dev|uk|be|nl|de|fr|eu|us|ca|au|ch|at|es|it|se|no|dk|fi|pl|ie|lu|biz|"
        "xyz|online|agency|studio|digital|cloud|tech|host|test|local|localhost|example|invalid|internal|lan|"
        r"ddev\.site|frbit\.app|frbit\.cloud")

SECRET_PATTERNS = [
    # header and key=value shapes first, so the value goes with its name kept
    (re.compile(r"(?i)\b(authorization\s*:\s*)(?:bearer|basic|token)?\s*\S+"), r"\1<secret>"),
    (re.compile(r"(?i)\b(bearer|basic)\s+[A-Za-z0-9._~+/=-]{6,}"), r"\1 <secret>"),
    (re.compile(r"(?i)\b((?:[a-z_]*_)?(?:password|passwd|secret|token|api[_-]?key|private[_-]?key|access[_-]?key)"
                r"\s*[:=]\s*)['\"]?[^\s'\",;]+"), r"\1<secret>"),
    (re.compile(r"\b(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{20,}\b"), "<secret>"),
    (re.compile(r"\bgithub_pat_[A-Za-z0-9_]{20,}\b"), "<secret>"),
    (re.compile(r"\bsk-[A-Za-z0-9_-]{16,}"), "<secret>"),
    (re.compile(r"\bxox[abprs]-[A-Za-z0-9-]{10,}"), "<secret>"),
    (re.compile(r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b"), "<secret>"),
    (re.compile(r"\beyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}"), "<secret>"),
    (re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----.*?(-----END [A-Z ]*PRIVATE KEY-----|$)", re.S), "<secret>"),
    (re.compile(r"\b[0-9a-fA-F]{32,}\b"), "<secret>"),
    # long mixed strings of letters and digits (base64 keys, signed tokens)
    (re.compile(r"\b(?=[A-Za-z0-9+/_-]*[0-9])(?=[A-Za-z0-9+/_-]*[A-Z])(?=[A-Za-z0-9+/_-]*[a-z])"
                r"[A-Za-z0-9+/_-]{32,}={0,2}"), "<secret>"),
]

EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+")
URL = re.compile(r"\b(?:https?|ftp|ssh|git)://[^\s<>'\"`)\]]+", re.I)
DOMAIN = re.compile(r"(?<![\w@./-])(?:[A-Za-z0-9](?:[A-Za-z0-9-]*[A-Za-z0-9])?\.)+(?:" + TLDS + r")(?!\.?[\w-])", re.I)
WIN_PATH = re.compile(r"(?<![\w])[A-Za-z]:\\[^\s'\"`<>|]*")
HOME_PATH = re.compile(r"(?<![\w/])~/[^\s'\"`<>|,;)]*")
# A host without a scheme, with its path: judged and kept or removed as a whole, like a URL.
BARE_URL = re.compile(r"(?<![\w@./:-])(?:[A-Za-z0-9](?:[A-Za-z0-9-]*[A-Za-z0-9])?\.)+(?:" + TLDS +
                      r")(?![\w-])(?:[:/][^\s<>'\"`)\]]*)?", re.I)
ABS_PATH = re.compile(r"(?<![\w.:/<>-])/[A-Za-z0-9._@~+-]+(?:/[^\s'\"`<>|,;)]*)+")


# ----------------------------------------------------------------------------
# scrubbing
# ----------------------------------------------------------------------------

def _path_tail(path: str) -> str:
    """Keep the part of an absolute path that is not the user's: vendor/ or this pack."""
    norm = path.replace("\\", "/")
    for marker in ("/vendor/", "/craftcms-claude-skills/"):
        i = norm.find(marker)
        if i != -1:
            tail = norm[i + 1:] if marker == "/vendor/" else norm[i + len(marker):]
            if tail and not re.search(r"(?i)(users|home)/", tail):
                return tail
    return "<path>"


def scrub(text: str) -> tuple[str, list[str]]:
    """Return the scrubbed text and the kinds of thing removed."""
    removed: list[str] = []

    def note(kind: str):
        if kind not in removed:
            removed.append(kind)

    kept: list[str] = []

    def keep_url(m: re.Match) -> str:
        url = m.group(0).rstrip(".,;:")
        rest = m.group(0)[len(url):]
        host = re.sub(r"^[a-z]+://", "", url, flags=re.I).split("/")[0].split(":")[0].lower()
        full = url if re.match(r"^[a-z]+://", url, re.I) else "https://" + url
        ok = GITHUB_OK.match(full) or any(host == h or host.endswith("." + h) for h in DOC_HOSTS)
        if ok:
            kept.append(url)
            return f"\x00{len(kept) - 1}\x00" + rest
        note("URLs")
        return "<url>" + rest

    out = text
    for pat, repl in SECRET_PATTERNS[:3]:
        if pat.search(out):
            note("token-like strings")
            out = pat.sub(repl, out)
    out = URL.sub(keep_url, out)
    out = BARE_URL.sub(lambda m: keep_url(m) if "/" in m.group(0) else m.group(0), out)
    if EMAIL.search(out):
        note("email addresses")
        out = EMAIL.sub("<email>", out)
    for pat in (WIN_PATH, HOME_PATH, ABS_PATH):
        if pat.search(out):
            note("absolute paths")
            out = pat.sub(lambda m: _path_tail(m.group(0)), out)
    if DOMAIN.search(out):
        note("domains")
        out = DOMAIN.sub("<domain>", out)
    for pat, repl in SECRET_PATTERNS[3:]:
        if pat.search(out):
            note("token-like strings")
            out = pat.sub(repl, out)
    out = re.sub(r"\x00(\d+)\x00", lambda m: kept[int(m.group(1))], out)
    out = re.sub(r"\s+", " ", out).strip()
    if len(out) > MAX_TEXT:
        out = out[:MAX_TEXT].rstrip() + " [cut]"
        note("text beyond a short excerpt")
    return out, removed


# ----------------------------------------------------------------------------
# queue
# ----------------------------------------------------------------------------

def setting(project: Path) -> str:
    """`report`, `off`, or `` when no CLAUDE.md line says either."""
    for name in ("CLAUDE.md", ".claude/CLAUDE.md"):
        f = project / name
        if f.is_file():
            m = re.search(r"^\W*Pack learnings:\s*`?(report|off)\b", f.read_text(encoding="utf-8", errors="replace"),
                          re.M | re.I)
            if m:
                return m.group(1).lower()
    return ""


def read_queue(project: Path) -> list[dict]:
    q = project / QUEUE_REL
    if not q.is_file():
        return []
    entries = []
    for line in q.read_text(encoding="utf-8").splitlines():
        if line.strip():
            try:
                entries.append(json.loads(line))
            except json.JSONDecodeError:
                continue
    return entries


def write_queue(project: Path, entries: list[dict]) -> None:
    q = project / QUEUE_REL
    if not entries:
        if q.exists():
            q.write_text("", encoding="utf-8")
        return
    q.parent.mkdir(parents=True, exist_ok=True)
    q.write_text("".join(json.dumps(e, ensure_ascii=False) + "\n" for e in entries), encoding="utf-8")


def cmd_add(project: Path, text: str, agent: str | None) -> int:
    if setting(project) == "off":
        print("Pack learnings: off in CLAUDE.md; nothing queued")
        return 0
    text = re.sub(r"^\s*Learnings:\s*", "", text or "", flags=re.I)
    parts = [p.strip() for p in re.split(r"\s+;\s+", text) if p.strip()]
    parts = [p for p in parts if p.lower().rstrip(".") != "none"]
    if not parts:
        print("nothing to queue")
        return 0
    entries = read_queue(project)
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    agent_clean = re.sub(r"[^A-Za-z0-9_.:-]", "", agent or "")[:60] or None
    added = 0
    for part in parts:
        clean, removed = scrub(part)
        if not clean or any(e.get("text") == clean for e in entries):
            continue
        eid = hashlib.sha1(f"{now}|{len(entries)}|{clean}".encode()).hexdigest()[:8]
        entry = {"id": eid, "time": now, "agent": agent_clean, "text": clean, "scrubbed": removed}
        entries.append(entry)
        added += 1
        print(f"queued {eid}: {clean}")
    write_queue(project, entries)
    return 0


def cmd_list(project: Path) -> int:
    entries = read_queue(project)
    for e in entries:
        print(f"{e.get('id', '?')}  {e.get('time', '?')}  {e.get('agent') or '-'}  {e.get('text', '')}")
    print(f"{len(entries)} learning(s) queued")
    return 0


def pack_version() -> str:
    try:
        return json.loads((PACK / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))["version"]
    except (OSError, ValueError, KeyError):
        return "<fill in>"


def craft_version(project: Path) -> str:
    """The craftcms/cms version from the project's composer.lock, when it has one."""
    for lock in (project / "composer.lock", project / "cms" / "composer.lock"):
        try:
            data = json.loads(lock.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        for pkg in data.get("packages", []):
            if pkg.get("name") == "craftcms/cms":
                return str(pkg.get("version", "")).lstrip("v") or "<fill in>"
    return "<fill in: the project's Craft version>"


def render_one(e: dict, pv: str, cv: str) -> str:
    text = e.get("text", "")
    removed = e.get("scrubbed") or []
    note = ("Scrubbed before queuing: " + ", ".join(removed) + " removed." if removed
            else "Scrubbed before queuing: nothing matched the scrub rules.")
    note += " No secrets, absolute paths, hostnames or client names."
    urls = [u for u in re.findall(r"https?://\S+", text)]
    evidence = "\n".join(f"- {u.rstrip('.,;')}" for u in urls) or "<fill in: a documentation URL, a source path at a version, a probe or a failing test>"
    body = {
        "Pack version": pv,
        "Craft version": cv,
        "Skill or agent": e.get("agent") or "other",
        "What happened": text,
        "What was expected": "<fill in: what the skill or agent should have done>",
        "Evidence": evidence,
        "Scrub note": note,
    }
    title = "[Learning] " + (text[:70].rstrip() + ("..." if len(text) > 70 else ""))
    lines = [f"<!-- entry {e.get('id', '?')} -->", f"Title: {title}", ""]
    for h in HEADINGS:
        lines += [f"### {h}", "", body[h], ""]
    return "\n".join(lines)


def cmd_render(project: Path, ids: list[str]) -> int:
    entries = read_queue(project)
    if ids:
        entries = [e for e in entries if e.get("id") in ids]
    if not entries:
        print("no learnings queued")
        return 0
    pv, cv = pack_version(), craft_version(project)
    print("\n---\n\n".join(render_one(e, pv, cv) for e in entries))
    return 0


def cmd_clear(project: Path, ids: list[str]) -> int:
    entries = read_queue(project)
    keep = [e for e in entries if ids and e.get("id") not in ids]
    write_queue(project, keep)
    print(f"cleared {len(entries) - len(keep)} learning(s); {len(keep)} left")
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--project", default=".", help="project root (default: the current directory)")
    sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("add", help="scrub and queue a learning")
    a.add_argument("text", nargs="?", default="")
    a.add_argument("--agent", help="the agent or skill the hand-back came from")
    sub.add_parser("list", help="print the queued learnings")
    r = sub.add_parser("render", help="print issue bodies in the learning.yml shape")
    r.add_argument("ids", nargs="*")
    c = sub.add_parser("clear", help="remove the given ids, or every entry")
    c.add_argument("ids", nargs="*")
    args = ap.parse_args(argv)
    project = Path(args.project).resolve()
    if args.cmd == "add":
        return cmd_add(project, args.text, args.agent)
    if args.cmd == "list":
        return cmd_list(project)
    if args.cmd == "render":
        return cmd_render(project, args.ids)
    return cmd_clear(project, args.ids)


if __name__ == "__main__":
    sys.exit(main())

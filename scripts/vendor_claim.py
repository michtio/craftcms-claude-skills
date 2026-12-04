#!/usr/bin/env python3
"""Print the file and line where a Craft class or method is declared, from a project's vendor code.

    python3 scripts/vendor_claim.py [--project DIR] <Class>[::<method>]

Read-only, standard library only, no PHP. The class is resolved with the PSR-4 map of
DIR/vendor/composer/installed.json and DIR/composer.json. With a method, the class is searched first, then
its parents (`extends`, resolved through `namespace` and `use`), then its traits. Prints exactly one line,
`<path relative to DIR>:<line>`, and exits 0; otherwise one line starting `not found:` and exit 1.
"""

import json
import re
import sys
from pathlib import Path


class NotFound(Exception):
    """Raised with the reason a claim cannot be made."""


def load_map(root):
    """PSR-4 prefixes to directories, longest prefix first."""
    pairs = []

    def add(psr4, base):
        for prefix, dirs in (psr4 or {}).items():
            for d in ([dirs] if isinstance(dirs, str) else dirs):
                pairs.append((prefix.strip("\\"), (base / d).resolve()))

    installed = root / "vendor" / "composer" / "installed.json"
    if installed.is_file():
        try:
            data = json.loads(installed.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            data = {}
        packages = data.get("packages", data) if isinstance(data, dict) else data
        for pkg in packages if isinstance(packages, list) else []:
            if isinstance(pkg, dict) and pkg.get("name"):
                add((pkg.get("autoload") or {}).get("psr-4"), root / "vendor" / pkg["name"])
    composer = root / "composer.json"
    if composer.is_file():
        try:
            add((json.loads(composer.read_text(encoding="utf-8")).get("autoload") or {}).get("psr-4"), root)
        except (OSError, ValueError, AttributeError):
            pass
    return sorted(pairs, key=lambda p: -len(p[0]))


def find_file(pairs, fqcn):
    """The file for a fully qualified class name, or None."""
    for prefix, directory in pairs:
        if prefix == "" or fqcn.startswith(prefix + "\\"):
            rest = fqcn[len(prefix):].strip("\\") if prefix else fqcn
            path = directory / (rest.replace("\\", "/") + ".php")
            if path.is_file():
                return path
    return None


DECL = re.compile(r"^\s*(?:(?:abstract|final|readonly)\s+)*(class|interface|trait|enum)\s+(\w+)", re.M)


def parse(path):
    """Namespace, use map, declaration line, parents and traits of the first declared type."""
    text = path.read_text(encoding="utf-8", errors="replace")
    ns = re.search(r"^\s*namespace\s+([\w\\]+)\s*;", text, re.M)
    ns = ns.group(1) if ns else ""
    uses = {}
    for m in re.finditer(r"^use\s+([\w\\]+)(?:\s+as\s+(\w+))?\s*;", text, re.M):
        uses[m.group(2) or m.group(1).rsplit("\\", 1)[-1]] = m.group(1)
    decl = DECL.search(text)
    info = {"text": text, "ns": ns, "uses": uses, "line": None, "extends": [], "traits": [], "body": 0}
    if not decl:
        return info
    info["line"] = text.count("\n", 0, decl.start(2)) + 1
    head_end = text.find("{", decl.end())
    head = text[decl.end(): head_end if head_end >= 0 else len(text)]
    ext = re.search(r"\bextends\s+([\w\\,\s]+?)(?:\bimplements\b|$)", head)
    if ext:
        info["extends"] = [n.strip() for n in ext.group(1).split(",") if n.strip()]
    info["body"] = head_end if head_end >= 0 else len(text)
    for m in re.finditer(r"^\s*use\s+([\w\\,\s]+?)\s*[;{]", text[info["body"]:], re.M):
        info["traits"] += [n.strip() for n in m.group(1).split(",") if n.strip()]
    return info


def qualify(name, info):
    """A class name as written in a file, to its fully qualified form."""
    if name.startswith("\\"):
        return name.strip("\\")
    first, _, rest = name.partition("\\")
    if first in info["uses"]:
        return info["uses"][first] + ("\\" + rest if rest else "")
    return (info["ns"] + "\\" if info["ns"] else "") + name


def search(pairs, fqcn, method, seen):
    """(path, line) of the declaration of method in fqcn, its traits or its parents; None when absent."""
    if fqcn in seen:
        return None
    seen.add(fqcn)
    path = find_file(pairs, fqcn)
    if path is None:
        return None
    info = parse(path)
    m = re.search(r"\bfunction\s+&?\s*" + re.escape(method) + r"\s*\(", info["text"])
    if m:
        return path, info["text"].count("\n", 0, m.start()) + 1
    for trait in info["traits"]:
        hit = search(pairs, qualify(trait, info), method, seen)
        if hit:
            return hit
    for parent in info["extends"]:
        hit = search(pairs, qualify(parent, info), method, seen)
        if hit:
            return hit
    return None


def claim(root, target):
    """The `path:line` for a target, or raises NotFound."""
    cls, _, method = target.partition("::")
    cls = cls.replace("\\\\", "\\").strip("\\")
    if not cls:
        raise NotFound("no class given")
    if not (root / "vendor").is_dir():
        raise NotFound(f"no vendor directory in {root}")
    pairs = load_map(root)
    path = find_file(pairs, cls)
    if path is None:
        raise NotFound(f"{cls} is not in the project's PSR-4 map or its file is missing")
    if method:
        hit = search(pairs, cls, method, set())
        if hit is None:
            raise NotFound(f"{cls}::{method} is not declared in the class, its parents or its traits")
        path, line = hit
    else:
        line = parse(path)["line"]
        if line is None:
            raise NotFound(f"no declaration found in {path}")
    try:
        rel = path.relative_to(root.resolve())
    except ValueError:
        rel = path
    return f"{rel}:{line}"


def main(argv):
    args = argv[1:]
    project = Path.cwd()
    if args[:1] == ["--project"] and len(args) >= 2:
        project, args = Path(args[1]), args[2:]
    if len(args) != 1:
        print("not found: usage: vendor_claim.py [--project DIR] <Class>[::<method>]")
        return 1
    try:
        print(claim(project.resolve(), args[0]))
        return 0
    except NotFound as e:
        print(f"not found: {e}")
    except Exception as e:  # never a traceback
        print(f"not found: {type(e).__name__}: {e}")
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))

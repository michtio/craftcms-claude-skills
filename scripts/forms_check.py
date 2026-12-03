#!/usr/bin/env python3
"""Fail when an issue form's skill or agent dropdown differs from the pack.

Usage: python3 scripts/forms_check.py [REPO_ROOT]

Every dropdown in .github/ISSUE_TEMPLATE/*.yml whose label mentions "skill" must list
exactly skills/*/ and agents/*.md stems plus "other", one bare name per "- " line.
Standard library only. Exit 0 when all forms agree, 1 naming each missing or unknown
entry, 2 on a usage or layout error.
"""

import os
import re
import sys


def pack_names(root):
    skills = [d for d in os.listdir(os.path.join(root, "skills")) if os.path.isdir(os.path.join(root, "skills", d))]
    agents = [f[:-3] for f in os.listdir(os.path.join(root, "agents")) if f.endswith(".md")]
    return set(skills) | set(agents) | {"other"}


def skill_dropdowns(text):
    """Yield the option list of each dropdown whose label mentions skill."""
    for block in re.split(r"^\s*-\s+type:\s*", text, flags=re.M):
        if not block.startswith("dropdown"):
            continue
        label = re.search(r"label:\s*(.+)", block)
        if not label or "skill" not in label.group(1).lower():
            continue
        opts, in_opts = [], False
        for line in block.splitlines():
            if re.match(r"^\s*options:\s*$", line):
                in_opts = True
            elif in_opts:
                m = re.match(r"^\s*-\s+(.+?)\s*$", line)
                if not m:
                    break
                opts.append(m.group(1).strip("\"'"))
        yield label.group(1).strip(), opts


def main(argv):
    if len(argv) > 2:
        print("usage: forms_check.py [REPO_ROOT]", file=sys.stderr)
        return 2
    root = os.path.abspath(argv[1]) if len(argv) == 2 else os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
    forms_dir = os.path.join(root, ".github", "ISSUE_TEMPLATE")
    try:
        want = pack_names(root)
        forms = sorted(f for f in os.listdir(forms_dir) if f.endswith(".yml") and f != "config.yml")
    except OSError as err:
        print("forms_check: %s" % err, file=sys.stderr)
        return 2
    failed = False
    for name in forms:
        with open(os.path.join(forms_dir, name), encoding="utf-8") as fh:
            text = fh.read()
        for label, opts in skill_dropdowns(text):
            have = set(opts)
            for entry in sorted(want - have):
                print("%s (%s): missing %s" % (name, label, entry))
                failed = True
            for entry in sorted(have - want):
                print("%s (%s): unknown %s" % (name, label, entry))
                failed = True
            if len(opts) != len(have):
                print("%s (%s): duplicate entries" % (name, label))
                failed = True
    if not os.path.isfile(os.path.join(forms_dir, "learning.yml")):
        print("learning.yml: form is missing")
        failed = True
    if failed:
        return 1
    print("forms_check: %d form(s) list exactly the pack" % len(forms))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))

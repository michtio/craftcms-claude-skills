---
name: craft-gated-build
description: "Builds one approved slice with the outside builders listed in .ai/skills-profile.json (local AI, a script) and keeps the pack's gates: craft-gate-writer locks the gate ahead of any builder, each builder gets a brief and returns a handback, the handback is verified, the lock and craft-review-checker cover the result, at most three rounds, and craft-feature-builder takes over when every outside builder fails, is unavailable or passes its timeout setting."
when_to_use: "Use only when .ai/skills-profile.json names builders. Triggers on: outside builder, local AI builder, builders list, brief, handback, unavailable builder, timeout_minutes, builder fallback. Not for a build without a profile naming builders (craftcms). Not for project setup that reads the profile (craft-project-setup)."
allowed-tools: "Bash(sh ${CLAUDE_SKILL_DIR}/scripts/craft-version.sh)"
---

# Gated Build with Outside Builders

## Craft Version of This Project

!`sh ${CLAUDE_SKILL_DIR}/scripts/craft-version.sh`

If no Craft version line appears above, read `craftcms/cms` from `composer.lock` (site) or the lowest version the `craftcms/cms` constraint in `composer.json` allows (plugin). The brief needs it.

The main session runs this for one slice: the 1.31.0 gate flow with the build handed to the profile's outside builders, in order, and `craft-feature-builder` last. Protocol: `docs/outside-builders.md`; brief and hand-back formats: `docs/brief-format.md`, both in `${CLAUDE_SKILL_DIR}/../../docs/`.

Pack scripts, found from this skill's folder (`<pack>` is `${CLAUDE_SKILL_DIR}/../..`):
- `<pack>/scripts/profile_check.py <profile>`
- `<pack>/scripts/run_builder.py` (one builder with its timeout)
- `<pack>/scripts/handback_check.py --brief <brief> <handback>`

Every outside builder runs in a throwaway clone: `references/outside-builder-isolation.md`.

Never stop silently. Every skip, failure, fallback and skipped gate goes in the report.

## 1. Preconditions

1. **Spec gate.** PRD and plan both `status: approved`, the slice exists, and you have its R ids with their acceptance criteria verbatim. Otherwise stop and report what is missing.
2. **Profile.** `.ai/skills-profile.json` exists, `profile_check.py` exits 0 on it, and `builders` has an entry. Read `gate_tests` and each builder's `name`, `command` and `timeout_minutes` (missing: 30).
3. **Pack scripts.** The pack scripts missing (an install that links only skill folders): behave as 1.31.0 and say why.
4. **Gate flow.** Locked when `tests/Pest.php` exists, `phpunit.xml.dist` pins `CRAFT_DB_DATABASE`, `CLAUDE.md` has no `Gate tests: builder-written` line and the profile's `gate_tests` is not `builder-written`. Otherwise builder-written, with the reason.
5. **From `CLAUDE.md`.** The Pest command exactly as given (`ddev exec --dir <plugin-root> vendor/bin/pest`, or plain `vendor/bin/pest` when it says there is no DDEV project), the absolute project root, and any gate to skip (named in the report with the reason).
6. **Clean tree.** `git status --porcelain --untracked-files=all` is empty and `git ls-files -v | grep '^[a-zS] '` prints nothing (no skip-worktree or assume-unchanged flags; a sparse checkout cannot use this skill); otherwise stop and report, since the resets would discard that work. Record the branch (`git rev-parse --abbrev-ref HEAD`).
7. **Confirm the builder commands.** The commands come from the repository: print `<name>: <command> (timeout <n> min)` per builder, tell the user to read each, and run none of them without an explicit yes to that printed list. The user's request counts as that yes only when it names every command exactly as the profile has it. No yes, a partial yes or a non-interactive run with no yes: run no outside builder, build with `craft-feature-builder` as in section 8, and report `Skipped: <name> (not confirmed)` for each.

No profile, an invalid one or no builders: behave exactly as 1.31.0, start `craft-feature-builder` with the usual slice brief (it starts its own gate writer), and say why in one line.

Before the first builder, tell the user not to edit the repository during the run: the resets below discard any change.

## 2. Gate tests first

Locked flow only. Start `craft-gate-writer` (`craftcms-claude-skills:craft-gate-writer` when the pack is a plugin: use the name your agent list shows) before any implementation. Its brief, nothing else: the slice id, the R ids with their acceptance criteria verbatim from the PRD, the Craft version, the plugin root and the Pest command (say so when `CLAUDE.md` runs it without DDEV). No design, planned class names or hints. Pass no `model`.

Then confirm `git log -1 --format=%s` is `test(gate): <slice id>` and `git show --name-only --format= HEAD` lists only files under `tests/`. Record `<gate commit>` (short hash) and `<gate files>`, and keep its `| AC | test | red reason |` table.

Builder-written flow: no gate writer, and the brief says `Gate commit: none`.

## 3. The brief file

Make a work folder outside the project root, so resets never touch it: `mktemp -d` (`<work>`). Write `<work>/brief.md` per `docs/brief-format.md`:

```
# Brief: <slice id> <slice title>

Slice: <slice id>
Project root: <absolute project root>
Craft version: <x.y.z>
Gate commit: <gate commit, or none>
Gate files: <gate files, space separated>
Pest command: <Pest command from CLAUDE.md>

## R<n>

<requirement text, verbatim>
AC<n>: <Given/When/Then, verbatim>

## Pointers

- <absolute pack path>/skills/craftcms/SKILL.md
- <the project's CLAUDE.md and the skill references the slice needs>

## Rules

- Never edit a gate file.
- Stop at a passing gate.
- At most 3 rounds.
- Commit your work before writing the hand-back.
```

Use absolute pack paths. Add the slice's deliverable and layers from the plan under the title. Each outside builder gets a copy, `<work>/brief-<name>.md`, with its clone as `Project root:`.

## 4. Builders, in profile order

### Before each builder: reset

1. `<base>` is `<gate commit>` (locked) or the HEAD recorded before step 3 (builder-written).
2. Check the branch is still the one recorded in step 1; if it changed, stop and report.
3. After the guard check, clear flags (`git reset --hard` keeps them): `git ls-files -v | grep '^[a-zS] ' | cut -c3- | while IFS= read -r p; do git update-index --no-skip-worktree -- "$p"; git update-index --no-assume-unchanged -- "$p"; done` (two calls: one with both clears only one). Then `git reset --hard <base>` (whole repository) and `git clean -fd` from the project root. Then the step 1.6 checks must both print nothing.
4. `rm -f <work>/handback-<name>.md`.

Never reset during one builder's fix rounds: it fixes on top of its own work.

### Run it in its clone

```
python3 <pack>/scripts/run_builder.py --cwd <clone> --timeout-minutes <timeout_minutes> \
  --command '<command>' --log <work>/log-<name>.txt <work>/brief-<name>.md <work>/handback-<name>.md
```

It runs `<command> <brief> <handback>` from the clone and kills the whole process tree at the timeout. Under 9 minutes: foreground, with a Bash timeout above `timeout_minutes`. Longer: background, and wait for the completion notice without polling.

| Exit | Meaning | Next |
|---|---|---|
| 0 | done | steps 5 to 7 |
| 3 | unavailable | record `<name> (exit 3, unavailable)`, next builder |
| 124 or `builder exit: timeout` | timed out | record `<name> (timeout)`, next builder |
| 64 | `run_builder.py` usage error | fix the call and rerun; never a builder result |
| other | failed | record `<name> (exit <n>, failed)`, next builder |

After every exit: the reference's guard check first. In a fix round, exit 3, a timeout or any other nonzero exit ends that builder: record it, reset, next builder.

## 5. Right after every exit 0

In every round, in this order (commands in the reference):

1. **Committed work** in the clone, else a round: "Commit your work before writing the hand-back."
2. **Side ref check, before the hand-back check:** fetch into `refs/gated-build/<slice>`, run `sideref_check.py`. Exit 1 disqualifies the builder: record `<name> (side ref check failed)`, next builder.
3. **Hand-back check:** exit 1 or 2 is a round with its messages.
4. **Checker gate** (section 6) on the side-ref diff; only then `git merge --ff-only refs/gated-build/<slice>`.
5. **Lock check and gate** in the real project, from the repository root, each exit code recorded:
   - `git diff --quiet <gate commit> HEAD -- <gate files>` (committed)
   - `git diff --quiet <gate commit> -- <gate files> && sh -c 'g=$1; shift; for f; do [ "$(git rev-parse -q --verify "$g:$f")" = "$(git hash-object --no-filters -- "$f" 2>/dev/null)" ] || exit 1; done; ! git ls-files -v -- "$@" | grep -q "^[a-zS] "' lock <gate commit> <gate files>` (working tree: bytes and flags)

   Nonzero disqualifies the builder: record `<name> (lock check failed)`, reset, next builder. Then rerun the Pest command: red, or an `R<n>:` line not `PASS`, is a round with the output. The hand-back is a claim, not evidence.

## 6. Checker gate

Size the builder's commits as `craft-feature-builder` does (the 1.30.0 rule): `git diff --numstat <base>..<head>` for changed lines, `git diff <base>..<head>` for what it touches (`<head>`: the side ref, or HEAD for craft-feature-builder). Sensitive: controllers or actions, permission or access checks, request input, migrations, `|raw` or `attr()` output, MCP tools or OAuth, `config/` files.

- 50 lines or more: security and conventions, in one checker.
- Under 50 lines, anything sensitive: security lens only.
- Under 50 lines, nothing sensitive: conventions lens only.

Overrides the 1.30.0 skip: outside-builder work always gets a checker.

Start `craft-review-checker` (`craftcms-claude-skills:craft-review-checker` when the pack is a plugin) with the lens brief(s) from `craft-feature-builder`'s checker gate, the Craft version, the changed files with `git diff --no-ext-diff --no-textconv <base>..<head> -- <files>`, and the static-check results (or "not run" with the reason). Pass no `model`.

Agent cap: 4 per builder (the checker and up to two re-checks, plus the gate writer, counted once for the slice). At the cap, stop and report the open findings: the slice is not passed.

Critical: a round, then one re-check on the fix. Important: send it in the same round when there is one, or list it with the reason. Suggestions: list only.

## 7. Fix rounds

A round sends the problems back to the same builder in the same clone: append `## Findings (round <n>)` to `<work>/brief-<name>.md` (dirty files, hand-back messages, red gate output or Critical findings), delete the old hand-back, and run the same command again with no reset. Then step 5, and step 6 for a re-check.

3 rounds per builder; the count restarts for the next. Stop after 3 rounds: when the tree, the hand-back or the gate still fails, record `<name> (3 rounds, gate red)`, reset and go to the next builder. When only checker findings stay open, stop and report them: the slice is not passed.

## 8. Fallback: craft-feature-builder

When every outside builder failed, timed out, was unavailable, was disqualified or was not confirmed, reset and start `craft-feature-builder` (`craftcms-claude-skills:craft-feature-builder` when the pack is a plugin) with the spec paths, the slice, its R ids and acceptance criteria, and `<work>/brief.md`. Locked flow: give it the gate commit `<gate commit>` and gate files `<gate files>`, written by `craft-gate-writer`, so it builds against them and starts no second gate writer. Pass no `model`. It runs its own checker gate and round caps.

When it returns, write craft-feature-builder's hand-back lines to a file, `<work>/handback-craft-feature-builder.md`, and run `<pack>/scripts/handback_check.py` on that file. Then run the step 5 lock check and gate yourself. When its hand-back says `Checker: not run` or `skipped`, run step 6 on its commits.

## 9. Report

One item per line, plain text:

```
Gate flow: locked (<gate commit>)
Builder: <the builder whose work passed, or craft-feature-builder>
Skipped: <name> (not confirmed); <name> (exit 3, unavailable); <name> (exit 1, failed); <name> (timeout); <name> (lock check failed); <name> (3 rounds, gate red) | none
Fallback: all outside builders failed, were unavailable or were not confirmed; craft-feature-builder continued from the same brief | none
Hand-back check: exit <n> (<pass, or the messages>)
Gate: <Pest command> <green or red> (<counts>)
Lock check (committed): exit <n>
Lock check (working tree): exit <n>
R<n>: PASS|FAIL|PENDING  <acceptance criterion> | <evidence>
Checker: <conventions | security | security + conventions> · agents: <n> · fixed: <...> · open Important: <...>
Rounds: <n> of 3
Skipped gates: <gate> (<reason>) | none
```

Add the gate writer's table, any disputed gate test with its line and reason, and open findings. Builder-written flow: `Gate flow: builder-written (<reason>)`, no lock lines.

A slice passes only when every `R<n>` is `PASS`, the hand-back check passed, the gate is green under your own run and both lock checks are `exit 0`. Passing means ready for review, never done: that is the user's call.

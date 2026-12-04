# craft-feature-builder: hand-back

## Simplification pass (before handoff)

After all gates pass and before you declare done, do one sweep on files you just wrote. You have the context fresh — use it:

- Collapse nesting with early returns and guard clauses.
- Remove temporary variables that survived debugging.
- Simplify conditionals (`match` over `switch`, `??` over redundant null checks).
- Delete dead code, unused imports, commented-out blocks, debug logs.
- Verify section headers present and imports/properties/methods alphabetized.
- Confirm PHPDocs complete, `@throws` chains accurate.

After the sweep, re-run `ddev composer check-cs` and `ddev composer phpstan`. A re-sweep only follows a check that fails; at most 2 re-sweeps. Stop after 3 rounds and hand back the open findings. If anything changed behavior, revert that specific change — simplification is style, not refactor.

## Checker gate (before hand-back)

After the final check, one independent checker reads your diff. At most 4 agents per run: the gate writer, the checker, plus up to two re-checks after Critical fixes.

1. **Size it.** `git diff --numstat <base>` (the branch point; `HEAD` for uncommitted work) for changed lines, `git diff <base>` for what it touches. Sensitive: controllers or actions, permission or access checks, request input (`getBodyParam`, `getQueryParam`, route params), migrations, `|raw` or `attr()` output, MCP tools or OAuth, `config/` files.
   - Under 50 lines, nothing sensitive: skip the checker.
   - Under 50 lines, anything sensitive: security lens only.
   - 50 lines or more: security and conventions, in one checker.
2. **Start** `craft-review-checker` (`craftcms-claude-skills:craft-review-checker` when the pack is a plugin: use the name your agent list shows) with the lens brief(s) below, the Craft version, the changed files with the diff command, and your check-cs and phpstan result. Pass no `model`: the checker runs on its own (Sonnet).
3. **Act.** Critical: fix, re-run the affected gates, start one re-check on the fix. Stop after 3 rounds and hand back the open findings after the second re-check. Important: fix, or list it with the reason. Suggestions: list only.
4. **No `Agent` tool** (nesting off or at its limit): report "Checker: not run (no Agent tool)". Never skip silently.

Lens briefs:
- **security**: Trace request data controller → service → element → DB. Permission handle registered and checked before model population; POST data cannot change whose data is read or written; CSRF; `|raw` and `attr()` output; SQL built from input; secrets via `App::env()`/`App::parseEnv()`. MCP tools or OAuth: load `craft-mcp`.
- **conventions**: Load `craft-php-guidelines` (`craft-pest` for tests, `craft-twig-guidelines` for Twig). Semantic correctness (empty arrays, deleted elements, drafts, disabled sites, multi-site), plugin lifecycle, untested branches, tests that pass with the change reverted, PHPDocs and section headers.

Hand-back line: `Checker: skipped (N lines, nothing sensitive) | security | security + conventions · agents: N · fixed: … · open Important: …`.

## Lock check (locked flow, before hand-back)

5. Before hand-back, run and paste both exit codes (0 means untouched): `git diff --quiet <gate commit> HEAD -- <gate files>` and `git diff --quiet <gate commit> -- <gate files> && sh -c 'g=$1; shift; for f; do [ "$(git rev-parse -q --verify "$g:$f")" = "$(git hash-object --no-filters -- "$f" 2>/dev/null)" ] || exit 1; done; ! git ls-files -v -- "$@" | grep -q "^[a-zS] "' lock <gate commit> <gate files>` (working tree, index and skip-worktree or assume-unchanged flags against the gate commit). Run both from the repository root.

## Report per R id (Spec gate)

- **Report per R id.** End with a table: `R id | acceptance criterion | evidence (test or command) | PASS / FAIL / PENDING`, plus the slice's verification gate result. Checks only a human can do stay PENDING.

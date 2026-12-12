#!/bin/sh
# Every deterministic quality gate of the pack, in one command. No model calls,
# no network. CI runs exactly this; run it before every commit that touches
# skills/, agents/, bin/ or evals/.
#
#   sh scripts/check.sh
#
# Gates (each prints one line; the run fails if any fails):
#   frontmatter       scripts/validate-skills.sh (YAML, listing cap, version-script wiring)
#   version-script    scripts/test-craft-version.sh golden outputs (sh)
#   tag-lint          version tags in skills/, plus the linter and floor self-tests
#   agent-budget      each agent file + its preloaded SKILL.md files <= 90% of 48 KB; checker <= 90% of 16 KB,
#                     deep reviewer preloads nothing, no reviewer on effort xhigh, declared agent caps (scripts/agent_budget.py)
#   moves             text moved from agents into agents/references/ is verbatim, with a pointer line
#                     (scripts/move_check.py, manifest scripts/data/moves.json)
#   house-rules       every skill and agent file has one `House rules:` line (scripts/house_rules_check.py)
#   contents          references > 30 KB start with a current line-numbered Contents block
#   highlights        every CHANGELOG.md section from 1.35.0 on opens with a valid ### Highlights block and
#                     follows the entry rules (scripts/highlights_check.py --entries), with must-fail fixtures
#                     evals/fixtures/s8/changelog-invalid.md and evals/fixtures/s9/changelog-invalid.md
#   symbols           every Craft symbol named in skills/ exists in craftcms/cms (scripts/craft_source.py)
#   tables            MCP tool catalogue and config defaults match the source
#   facts             every behaviour case's facts hold (evals/facts_check.py)
#   routing           lexical routing vs evals/routing-baseline.json (evals/lexical_route.py)
#   handback          the hand-back checker (scripts/handback_check.py) with must-fail fixtures
#   lock              the gate-test lock command: every copy matches docs/agents.md and catches known bypasses (evals/lock_check.py)
#   run-builder       scripts/run_builder.py passes the builder's exit code through and kills it at the timeout
#   builders, trust   scripts/builders_check.py skips hidden characters and duplicate names; scripts/builder_trust.py
#                     skips an unconfirmed builder unattended and refuses shell syntax (evals/fixtures/builders/)
#   repo-guard        scripts/repo_guard.py detects and restores changed real-repo control files
#   sideref           scripts/sideref_check.py rejects unsafe side refs (evals/fixtures/sideref/make-repos.py)
#   profile, neutral  profile schema checker and the neutral-wording check, with must-fail fixtures
#   release-evals     the release-time runner stops at a usage limit (stub claude, no model)
#   forms             issue form skill and agent dropdowns list exactly skills/*/ and agents/*.md plus other (scripts/forms_check.py)
#   unit tests        python3 -m unittest discover -s evals/tests (skipped inside a nested check.sh run)
# Each check that reads a fixture must also FAIL on its bad fixture; those
# negative tests run here too, so a check that silently stops checking fails.
#
# Requires: python3 (3.9+), ruby (validate-skills.sh), POSIX sh.

set -u

repo=$(cd "$(dirname "$0")/.." && pwd)
cd "$repo" || exit 2

log=$(mktemp)
trap 'rm -f "$log"' EXIT
failed=0

# gate NAME COMMAND...: run, print ok/FAIL, show output on failure.
gate() {
    name=$1
    shift
    if "$@" >"$log" 2>&1; then
        printf 'ok    %s\n' "$name"
    else
        printf 'FAIL  %s\n' "$name"
        sed 's/^/      /' "$log"
        failed=1
    fi
}

# must_fail NAME COMMAND...: the command must exit non-zero (a self-test).
must_fail() {
    name=$1
    shift
    if "$@" >"$log" 2>&1; then
        printf 'FAIL  %s (expected a failure, got none)\n' "$name"
        failed=1
    else
        printf 'ok    %s\n' "$name"
    fi
}

# grep_ok NAME PATTERN COMMAND...: the command's output must match PATTERN.
grep_ok() {
    name=$1
    pattern=$2
    shift 2
    "$@" >"$log" 2>&1
    if grep -q "$pattern" "$log"; then
        printf 'ok    %s\n' "$name"
    else
        printf 'FAIL  %s (output did not match %s)\n' "$name" "$pattern"
        sed 's/^/      /' "$log"
        failed=1
    fi
}

# expect_exit NAME CODE PATTERN COMMAND...: exit code must equal CODE and the output must match PATTERN (egrep -i).
expect_exit() {
    name=$1
    code=$2
    pattern=$3
    shift 3
    "$@" >"$log" 2>&1
    rc=$?
    if [ "$rc" -eq "$code" ] && grep -Eiq -- "$pattern" "$log"; then
        printf 'ok    %s\n' "$name"
    else
        printf 'FAIL  %s (exit %s, want %s; output must match %s)\n' "$name" "$rc" "$code" "$pattern"
        sed 's/^/      /' "$log"
        failed=1
    fi
}

gate      "frontmatter"                    bash scripts/validate-skills.sh
gate      "version-script golden outputs"  sh scripts/test-craft-version.sh
gate      "tag-lint skills/"               python3 scripts/craft_tags.py lint skills
must_fail "tag-lint self-test (untagged craft\\filters\\Cors)" python3 scripts/craft_tags.py lint evals/fixtures/tags/untagged-cors.md
grep_ok   "tag-lint self-test (3 invalid tags)" '^3 finding(s)' python3 scripts/craft_tags.py lint evals/fixtures/tags/grammar.md
grep_ok   "floor self-test (patch-release security bullets)" '^5\.12\.3	' python3 scripts/craft_tags.py floor --changelog evals/fixtures/tags/changelog-floor.md
gate      "agent startup budget (90% of 48 KB; checker 90% of 16 KB; no xhigh reviewers; agent caps <= 5)" python3 scripts/agent_budget.py
gate      "moved agent text (verbatim, pointer line)" python3 scripts/move_check.py
gate      "house rules line (skills and agents)" python3 scripts/house_rules_check.py
must_fail "agent gate self-test (xhigh reviewer)" python3 scripts/agent_budget.py --agents evals/fixtures/agents/xhigh-reviewer
must_fail "agent cap self-test (Agent tool, no cap line)" python3 scripts/agent_budget.py --agents evals/fixtures/agents/no-cap
must_fail "agent cap self-test (cap 6)" python3 scripts/agent_budget.py --agents evals/fixtures/agents/cap-6
must_fail "agent cap self-test (checker with Agent)" python3 scripts/agent_budget.py --agents evals/fixtures/agents/checker-with-agent
gate      "hand-back check (complete hand-back)" python3 scripts/handback_check.py --brief evals/fixtures/handback/brief.md evals/fixtures/handback/complete.md
gate      "lock command (copies agree, bypasses caught)" python3 evals/lock_check.py
must_fail "hand-back self-test (no working-tree lock line)" python3 scripts/handback_check.py --brief evals/fixtures/handback/brief.md evals/fixtures/handback/missing-lock-line.md
must_fail "hand-back self-test (no Gate flow line)" python3 scripts/handback_check.py --brief evals/fixtures/handback/brief.md evals/fixtures/handback/missing-gate-flow.md
must_fail "hand-back self-test (no R5 line)" python3 scripts/handback_check.py --brief evals/fixtures/handback/brief.md evals/fixtures/handback/missing-r-line.md
must_fail "hand-back self-test (R2: DONE)" python3 scripts/handback_check.py --brief evals/fixtures/handback/brief.md evals/fixtures/handback/bad-status.md
must_fail "hand-back self-test (no Builder line)" python3 scripts/handback_check.py --brief evals/fixtures/handback/brief.md evals/fixtures/handback/missing-builder.md
must_fail "hand-back self-test (committed lock exit 1)" python3 scripts/handback_check.py --brief evals/fixtures/handback/brief.md evals/fixtures/handback/lock-nonzero.md
gate      "hand-back BOM tolerated" python3 scripts/handback_check.py --brief evals/fixtures/handback/brief.md evals/fixtures/handback/complete-bom.md
gate      "hand-back builder-written, no gate commit" python3 scripts/handback_check.py --brief evals/fixtures/handback/brief-none.md evals/fixtures/handback/complete-builder-written.md
gate      "hand-back fenced R heading ignored" python3 scripts/handback_check.py --brief evals/fixtures/handback/brief-fenced-example.md evals/fixtures/handback/complete.md
must_fail "hand-back self-test (flow downgrade)" python3 scripts/handback_check.py --brief evals/fixtures/handback/brief.md evals/fixtures/handback/flow-downgrade.md
must_fail "hand-back self-test (wrong sha)" python3 scripts/handback_check.py --brief evals/fixtures/handback/brief.md evals/fixtures/handback/wrong-sha.md
must_fail "hand-back self-test (duplicate R line)" python3 scripts/handback_check.py --brief evals/fixtures/handback/brief.md evals/fixtures/handback/dup-r.md
must_fail "hand-back self-test (duplicate lock line)" python3 scripts/handback_check.py --brief evals/fixtures/handback/brief.md evals/fixtures/handback/dup-lock.md
must_fail "hand-back self-test (duplicate flow line)" python3 scripts/handback_check.py --brief evals/fixtures/handback/brief.md evals/fixtures/handback/dup-flow.md
must_fail "hand-back self-test (fenced hand-back)" python3 scripts/handback_check.py --brief evals/fixtures/handback/brief.md evals/fixtures/handback/fenced.md
must_fail "hand-back self-test (unknown R id)" python3 scripts/handback_check.py --brief evals/fixtures/handback/brief.md evals/fixtures/handback/unknown-r.md
gate      "repo guard (snapshot, tamper, detect, restore)" python3 scripts/repo_guard.py --self-test
grep_ok   "run-builder (exit 3 passes through)" '^builder exit: 3$' python3 scripts/run_builder.py --cwd evals/fixtures/gated-build --timeout-minutes 1 --command ./bin/stub-unavailable /nonexistent/brief.md /nonexistent/handback.md
grep_ok   "run-builder (timeout kills the builder)" '^builder exit: timeout$' python3 scripts/run_builder.py --cwd evals --timeout-minutes 0.01 --command 'sleep 30;' /nonexistent/brief.md /nonexistent/handback.md
expect_exit "builders-check (valid builder printed for the yes)" 0 '^stub-ok: \./bin/stub-ok \(timeout 5 min\)$' python3 scripts/builders_check.py --profile evals/fixtures/gated-build/.ai/skills-profile.json --root evals/fixtures/gated-build --out /dev/null
expect_exit "builders-check self-test (right-to-left override skipped)" 0 '^Skipped: builders\.1 \(invalid command' python3 scripts/builders_check.py --profile evals/fixtures/builders/hidden-and-duplicate.json --root evals/fixtures/gated-build --out /dev/null
expect_exit "builders-check self-test (newline skipped)" 0 '^Skipped: builders\.2 \(invalid command' python3 scripts/builders_check.py --profile evals/fixtures/builders/hidden-and-duplicate.json --root evals/fixtures/gated-build --out /dev/null
expect_exit "builders-check self-test (duplicate name skipped)" 0 '^Skipped: builders\.3 \(duplicate name stub-ok\)$' python3 scripts/builders_check.py --profile evals/fixtures/builders/hidden-and-duplicate.json --root evals/fixtures/gated-build --out /dev/null
expect_exit "builders-check self-test (broken call exits 2)" 2 'usage' python3 scripts/builders_check.py
expect_exit "builder-trust self-test (unconfirmed, unattended)" 0 '^Skipped: stub-ok \(not confirmed\)$' env CRAFTCMS_CLAUDE_SKILLS_TRUST_FILE=/nonexistent/trusted-builders.json python3 scripts/builder_trust.py check --builders evals/fixtures/builders/checked.json --out /dev/null --unattended
expect_exit "builder-trust self-test (shell syntax cannot be trusted)" 0 '^Skipped: chained \(cannot be trusted: shell syntax\)$' env CRAFTCMS_CLAUDE_SKILLS_TRUST_FILE=/nonexistent/trusted-builders.json python3 scripts/builder_trust.py check --builders evals/fixtures/builders/checked.json --out /dev/null --unattended
expect_exit "builder-trust self-test (usage error exits 2)" 2 'usage' python3 scripts/builder_trust.py
gate      "highlights and entries (CHANGELOG.md sections from 1.35.0 on)" python3 scripts/highlights_check.py --entries CHANGELOG.md
gate      "highlights self-test (valid and pre-1.35.0 fixtures)" python3 scripts/highlights_check.py evals/fixtures/s8/changelog-valid.md evals/fixtures/s8/changelog-old-only.md
must_fail "highlights self-test (1.35.0 bullet without a period)" python3 scripts/highlights_check.py evals/fixtures/s8/changelog-invalid.md
gate      "entries self-test (valid minor, valid patch and pre-1.35.0 fixtures)" python3 scripts/highlights_check.py --entries evals/fixtures/s9/changelog-valid-minor.md evals/fixtures/s9/changelog-valid-patch.md evals/fixtures/s9/changelog-old-only.md
must_fail "entries self-test (verb subheader and bold lead-in)" python3 scripts/highlights_check.py --entries evals/fixtures/s9/changelog-invalid.md
gate      "contents blocks (references > 30 KB)" python3 scripts/contents.py --check
gate      "symbols skills/"                python3 scripts/craft_source.py verify
must_fail "symbols self-test (craft\\services\\Mcp::getTools())" python3 scripts/craft_source.py verify evals/fixtures/symbols/bad-symbol.md
gate      "tables (MCP catalogue, config defaults)" python3 scripts/craft_source.py tables
must_fail "tables self-test (project_config_status at read)" python3 scripts/craft_source.py tables --catalogue evals/fixtures/tables/catalogue-wrong-scope.md evals/fixtures/symbols
gate      "facts (behaviour cases)"        python3 evals/facts_check.py
must_fail "facts self-test (builder case with runs 2)" python3 evals/facts_check.py evals/fixtures/runs/builder-runs-2.json
gate      "routing (lexical baseline)"     python3 evals/lexical_route.py
must_fail "routing self-test (flooded listing)" python3 evals/lexical_route.py --self-test
gate      "profile schema (valid fixture)" python3 scripts/profile_check.py evals/fixtures/profile/valid.json
must_fail "profile self-test (missing version)" python3 scripts/profile_check.py evals/fixtures/profile/invalid-missing-version.json
must_fail "profile self-test (gate_tests enum)" python3 scripts/profile_check.py evals/fixtures/profile/invalid-gate-tests-enum.json
must_fail "profile self-test (builder without command)" python3 scripts/profile_check.py evals/fixtures/profile/invalid-builder-no-command.json
must_fail "profile self-test (builder name outside the pattern)" python3 scripts/profile_check.py evals/fixtures/profile/invalid-builder-bad-name.json
must_fail "profile self-test (negative timeout)" python3 scripts/profile_check.py evals/fixtures/profile/invalid-negative-timeout.json
must_fail "profile self-test (NaN timeout)" python3 scripts/profile_check.py evals/fixtures/profile/invalid-timeout-nan.json
must_fail "profile self-test (setup.steps not a list)" python3 scripts/profile_check.py evals/fixtures/profile/invalid-setup-steps-not-list.json
gate      "neutral wording (pack files)" python3 scripts/neutral_check.py skills agents docs schema README.md CHANGELOG.md .claude-plugin project-template reference hooks
must_fail "neutral self-test (names a model as builder)" python3 scripts/neutral_check.py evals/fixtures/neutral/names-a-model.md
must_fail "neutral self-test (version suffix)" python3 scripts/neutral_check.py evals/fixtures/neutral/names-with-version.md
must_fail "neutral self-test (allowed phrase plus a builder)" python3 scripts/neutral_check.py evals/fixtures/neutral/allowed-plus-builder.md
must_fail "neutral self-test (directory with a .sh file)" python3 scripts/neutral_check.py evals/fixtures/neutral/dir-with-sh
gate      "neutral self-test (allowed mention)" python3 scripts/neutral_check.py evals/fixtures/neutral/allowed-mention.md
grep_ok   "release-evals self-test (stops at a usage limit, stub claude)" 'errors: 1 (1 usage limit).*model calls: 1$' \
          python3 evals/release_evals.py --assume-changed skills/craft-mcp/references/oauth-server.md \
          --claude-bin evals/fixtures/stub-claude/claude-limit --workers 1 --no-cache

# Outside-builder isolation: scripts/sideref_check.py against throwaway repos (evals/fixtures/sideref/make-repos.py).
expect_exit "sideref self-test (clean side ref passes)" 0 '.' python3 evals/fixtures/sideref/make-repos.py clean
expect_exit "sideref self-test (touches .ddev/)" 1 '\.ddev/config\.yaml.*(forbidden|protected|not allowed|touch)' python3 evals/fixtures/sideref/make-repos.py touches-ddev
expect_exit "sideref self-test (touches .gitattributes)" 1 '\.gitattributes.*(forbidden|protected|not allowed|touch)' python3 evals/fixtures/sideref/make-repos.py touches-gitattributes
expect_exit "sideref self-test (nested src/CLAUDE.md)" 1 'src/CLAUDE\.md.*(forbidden|protected|not allowed|touch)' python3 evals/fixtures/sideref/make-repos.py nested-claude-md
expect_exit "sideref self-test (adds a symlink)" 1 'src/link.*(symlink|120000)' python3 evals/fixtures/sideref/make-repos.py adds-symlink
expect_exit "sideref self-test (adds a gitlink)" 1 'vendor-sub.*(gitlink|submodule|160000)' python3 evals/fixtures/sideref/make-repos.py adds-gitlink
expect_exit "sideref self-test (edits a gate file)" 1 'tests/Feature/GreetTest\.php.*(gate file|differs|changed|modified)' python3 evals/fixtures/sideref/make-repos.py gate-file-edited
expect_exit "sideref self-test (renames a gate file by case only)" 1 'tests/Feature/GreetTest\.php.*(missing|exact name|gate file)' python3 evals/fixtures/sideref/make-repos.py gate-file-renamed-case-only
expect_exit "sideref self-test (changes phpunit.xml.dist)" 1 'phpunit\.xml\.dist.*test configuration' python3 evals/fixtures/sideref/make-repos.py touches-phpunit-dist
expect_exit "sideref self-test (changes .env)" 1 '\.env:.*test configuration' python3 evals/fixtures/sideref/make-repos.py touches-env
expect_exit "sideref self-test (changes config/db.php)" 1 'config/db\.php.*test configuration' python3 evals/fixtures/sideref/make-repos.py touches-db-config
expect_exit "sideref self-test (nested tests/Pest.php)" 1 'plugins/foo/tests/Pest\.php.*test configuration' python3 evals/fixtures/sideref/make-repos.py nested-test-config
expect_exit "sideref self-test (changes the phpunit bootstrap)" 1 'tests/support/boot\.php.*test configuration' python3 evals/fixtures/sideref/make-repos.py touches-phpunit-bootstrap
expect_exit "sideref self-test (adds .env.example)" 0 'clean' python3 evals/fixtures/sideref/make-repos.py adds-env-example
expect_exit "sideref self-test (side ref not a descendant)" 1 '(not a descendant|does not descend|descend)' python3 evals/fixtures/sideref/make-repos.py not-descendant
expect_exit "sideref self-test (touches .mcp.json)" 1 '\.mcp\.json.*(forbidden|protected|not allowed|touch)' python3 evals/fixtures/sideref/make-repos.py touches-mcp-json
expect_exit "sideref self-test (touches .github/)" 1 '\.github/workflows/ci\.yml.*(forbidden|protected|not allowed|touch)' python3 evals/fixtures/sideref/make-repos.py touches-github-workflow
expect_exit "sideref self-test (no arguments is a usage error)" 2 'usage' python3 evals/fixtures/sideref/make-repos.py usage-error
# Round 2: more hook-runner, editor and hooksPath refusals (evals/fixtures/sideref-r2/make-repos.py).
expect_exit "sideref r2 self-test (lefthook-yml)" 1 'lefthook\.yml.*(forbidden|protected|not allowed|touch)' python3 evals/fixtures/sideref-r2/make-repos.py lefthook-yml
expect_exit "sideref r2 self-test (lefthook-yaml)" 1 'lefthook\.yaml.*(forbidden|protected|not allowed|touch)' python3 evals/fixtures/sideref-r2/make-repos.py lefthook-yaml
expect_exit "sideref r2 self-test (dot-lefthook-yml)" 1 '\.lefthook\.yml.*(forbidden|protected|not allowed|touch)' python3 evals/fixtures/sideref-r2/make-repos.py dot-lefthook-yml
expect_exit "sideref r2 self-test (grumphp-yml)" 1 'grumphp\.yml.*(forbidden|protected|not allowed|touch)' python3 evals/fixtures/sideref-r2/make-repos.py grumphp-yml
expect_exit "sideref r2 self-test (captainhook-json)" 1 'captainhook\.json.*(forbidden|protected|not allowed|touch)' python3 evals/fixtures/sideref-r2/make-repos.py captainhook-json
expect_exit "sideref r2 self-test (pre-commit-config)" 1 '\.pre-commit-config\.yaml.*(forbidden|protected|not allowed|touch)' python3 evals/fixtures/sideref-r2/make-repos.py pre-commit-config
expect_exit "sideref r2 self-test (lfsconfig)" 1 '\.lfsconfig.*(forbidden|protected|not allowed|touch)' python3 evals/fixtures/sideref-r2/make-repos.py lfsconfig
expect_exit "sideref r2 self-test (vscode)" 1 '\.vscode/settings\.json.*(forbidden|protected|not allowed|touch)' python3 evals/fixtures/sideref-r2/make-repos.py vscode
expect_exit "sideref r2 self-test (idea)" 1 '\.idea/workspace\.xml.*(forbidden|protected|not allowed|touch)' python3 evals/fixtures/sideref-r2/make-repos.py idea
expect_exit "sideref r2 self-test (nested-ddev)" 1 'src/sub/\.ddev/config\.yaml.*(forbidden|protected|not allowed|touch)' python3 evals/fixtures/sideref-r2/make-repos.py nested-ddev
expect_exit "sideref r2 self-test (hooks-path)" 1 'scripts/hooks/post-merge.*(forbidden|protected|not allowed|touch)' python3 evals/fixtures/sideref-r2/make-repos.py hooks-path
# Round 3: hooksPath from worktree, include and global config; version-manager files (evals/fixtures/sideref-r3/make-repos.py).
expect_exit "sideref r3 self-test (hooks-worktree-config)" 1 'scripts/hooks/post-merge.*(forbidden|protected|not allowed|touch)' python3 evals/fixtures/sideref-r3/make-repos.py hooks-worktree-config
expect_exit "sideref r3 self-test (hooks-include)" 1 'scripts/hooks/post-merge.*(forbidden|protected|not allowed|touch)' python3 evals/fixtures/sideref-r3/make-repos.py hooks-include
expect_exit "sideref r3 self-test (hooks-global)" 1 'scripts/hooks/post-merge.*(forbidden|protected|not allowed|touch)' python3 evals/fixtures/sideref-r3/make-repos.py hooks-global
expect_exit "sideref r3 self-test (mise-toml)" 1 'mise\.toml.*(forbidden|protected|not allowed|touch)' python3 evals/fixtures/sideref-r3/make-repos.py mise-toml
expect_exit "sideref r3 self-test (dot-mise-toml)" 1 '\.mise\.toml.*(forbidden|protected|not allowed|touch)' python3 evals/fixtures/sideref-r3/make-repos.py dot-mise-toml
expect_exit "sideref r3 self-test (config-mise-toml)" 1 '\.config/mise\.toml.*(forbidden|protected|not allowed|touch)' python3 evals/fixtures/sideref-r3/make-repos.py config-mise-toml
expect_exit "sideref r3 self-test (tool-versions)" 1 '\.tool-versions.*(forbidden|protected|not allowed|touch)' python3 evals/fixtures/sideref-r3/make-repos.py tool-versions

gate      "issue forms (dropdowns list exactly the pack)" python3 scripts/forms_check.py

# Python unit tests (isolation tests included). A test runs check.sh itself, so the
# nested run skips this line instead of recursing.
if [ -z "${CHECK_SH_NESTED:-}" ]; then
    gate      "unit tests (python3 -m unittest discover -s evals/tests)" env CHECK_SH_NESTED=1 python3 -m unittest discover -s evals/tests
else
    printf 'skip  %s\n' "unit tests (nested check.sh run)"
fi

if [ "$failed" -ne 0 ]; then
    echo "check.sh: FAILED"
    exit 1
fi
echo "check.sh: all gates passed"

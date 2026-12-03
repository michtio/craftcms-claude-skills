# Changelog

## 1.35.1 -- 2026-12-03

### Highlights

- Fixed: The pack's own checks pass again after the 1.35.0 release.

### Contributing

- Fixed a bug where the release check failed once 1.35.0 was released, because a test treated 1.35.0 as the next version. ([#46](https://github.com/michtio/craftcms-claude-skills/pull/46))

## 1.35.0 -- 2026-12-03

### Highlights

- New: The update notice now shows the highlights and a release link.
- New: The first session after an update now says what changed.
- Improved: Release notes and the installer now end with a sponsor line.
- Improved: Projects below Craft 5.12.5 now get a security warning.

### Skills

- The minimum safe Craft version is now 5.12.5, which fixes a high-severity RCE and a high-severity SQL injection.
- `craft-mcp` now covers the Craft 5.12.5 Matrix write rules: entries are deleted only through the field's `delete` value and `sortOrder` must list every existing entry.
- Added the `nested_entries_move` MCP tool and the nested entries that `elements_create` and `elements_update` now return to the `craft-mcp` tool catalogue (Craft 5.12.5+).
- `craft-mcp` now notes that nested summaries carry titles and entry type handles and that owner-filtered `elements_list` calls return field order (Craft 5.12.5+).
- `craft-mcp` now says the listing and search tools ignore `select`, `where` and `groupBy` criteria and reject an unsafe `orderBy` (Craft 5.12.5+).
- `craft-mcp` now says field layouts written through MCP keep their mandatory fields (Craft 5.12.5+) and lists the 5.12.5 security fixes and the two newly published 5.12.0 advisories.
- `craft-site` now says `{% cache %}` skips site-token requests, which also send `X-Robots-Tag: none` (Craft 5.12.5+).
- `craftcms` now covers renaming assets with `newFilename` instead of `filename` and the save permission a move to another volume needs (Craft 5.12.5+).
- `craftcms` now says `craft\services\Assets::replaceAssetFile()` throws on a disallowed file extension (Craft 5.12.5+).
- `craftcms` now documents `craft\elements\GlobalSet::canSave()` requiring the global set's edit permission (Craft 5.12.5+).
- `craft-site` now warns that public registration over an inactive account removes its old user groups (Craft 5.12.5+).
- The Craft 5.12 upgrade checklist now targets 5.12.5 and covers the 5.12.5 changes, including `illuminate/collections` and `illuminate/support` 11 support.
- Craft 6 projects are now told that the pack covers Craft 5 only, which guidance still applies and that Craft 6 support is planned.

### Installation and updates

- The update notice now shows the new release's highlights, a link to its release page and a sponsorship line, while Claude's context still gets only the version line. ([#42](https://github.com/michtio/craftcms-claude-skills/pull/42))
- Added a message shown once on the first session after an update, with the new version's highlights, its release link and a sponsorship line. ([#42](https://github.com/michtio/craftcms-claude-skills/pull/42))
- `CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC`, `DISABLE_UPDATES` and `DISABLE_AUTOUPDATER` now stop only the release lookup, not the message after an update. ([#42](https://github.com/michtio/craftcms-claude-skills/pull/42))
- The update messages now honor `NO_COLOR`. ([#42](https://github.com/michtio/craftcms-claude-skills/pull/42))
- Published GitHub releases and the installer output now end with a sponsorship line. ([#42](https://github.com/michtio/craftcms-claude-skills/pull/42))

### Contributing

- Changelog sections from 1.35.0 on now open with a `### Highlights` block, which `scripts/release.sh` and `scripts/check.sh` enforce. ([#42](https://github.com/michtio/craftcms-claude-skills/pull/42))
- Changelog entries from 1.35.0 on now follow the rules in `docs/contributing.md`, which `scripts/check.sh` enforces.

## 1.34.0 -- 2026-11-30

### Added

- **Hide unrelated skills, plugins and MCP servers (`craft-project-setup`)** -- setup runs `scripts/skills_inventory.py`, a read-only inventory of what a session in the project loads: personal skills (`$CLAUDE_CONFIG_DIR/skills`, default `~/.claude/skills`), project skills, enabled plugins with their skills and agents, and MCP servers by source (user, project, plugin), each with its description and an estimated listing cost in tokens. It reads what is installed, never a fixed list. It flags a skill name present from two sources (such as the pack installed as a plugin and also linked from a manual clone) and a pack plugin older than the latest release (asked from the GitHub latest-release API with a 3 second limit; unknown when that fails). Setup proposes the items whose description is unrelated to the project (unsure ones stay on), shows them with their cost, asks per MCP server (with its source and cost) whether to deny it in this project, and only after an explicit yes in your own message runs `skills_inventory.py apply`, which writes the project's `.claude/settings.local.json` alone: `skillOverrides` (`"off"`), `enabledPlugins` (`false`), `disabledMcpjsonServers` for the project's `.mcp.json` servers and `deniedMcpServers` for user and plugin servers (a hard block for this project). Every other key is kept, the original is saved to a timestamped backup, user settings are never touched, and a file that is not valid JSON is left alone. A rerun lists skills added since and what was hidden before. For the claude.ai connectors, setup explains `ENABLE_CLAUDEAI_MCP_SERVERS=false` per shell instead of `disableClaudeAiConnectors`, which nothing can turn back on.

### Changed

- **Agents see only their own MCP servers** -- the pack's agents previously saw no browser server unless it was named exactly `chrome-devtools`, because Claude Code matches a `tools` entry to one exact server name (a prefix such as `mcp__chrome-devtools*` matches nothing; probed). The browser agents (`craft-feature-builder`, `craft-site-builder`, `craft-debugger`, `craft-code-reviewer`) now list `mcp__chrome-devtools`, `mcp__chrome-devtools-isolated` and `mcp__plugin_chrome-devtools-mcp_chrome-devtools`; the builders and the debugger also list `mcp__craft`. The planner, deep reviewer, review checker and gate writer list no MCP server. `craft-mcp` and `craft-project-setup` now suggest naming Craft's server `craft` and say a server under another name is not visible to the pack's agents.
- **Scoped-agent run rule** -- `docs/agents.md` and `docs/brief-format.md` say work in a Craft repo uses the pack's agents, or a general-purpose agent only with an explicit tool list, never an unscoped one. `docs/agents.md` gains an "Inline MCP servers" section: define a server in a project or user agent with `mcpServers` so it never loads in the main session (plugin agents ignore it).
- **Shared settings writer** -- `scripts/marketplace_autoupdate.py` and `scripts/skills_inventory.py` now share the merge, backup, atomic write and concurrent-change refusal in `scripts/settings_io.py`. A backup name that already exists gets a numeric suffix instead of being overwritten.

## 1.33.0 -- 2026-11-30

### Added

- **Trusted builders** -- you confirm an outside builder once per machine. After your yes, `scripts/builder_trust.py add` keeps it in a trust file outside every repository (`~/.config/craftcms-claude-skills/trusted-builders.json`, moved by `XDG_CONFIG_HOME` or `CRAFTCMS_CLAUDE_SKILLS_TRUST_FILE`, mode 0600), keyed on the real path of the project's git top-level, its `origin` URL without credentials and the builder's exact name, command and timeout, plus the sha256 of every repository file the command runs. `builder_trust.py check` marks a trusted builder `(trusted)` and writes the list the gated build runs from, so it runs without asking, non-interactive runs included; any change asks again, and the rest are reported as `Skipped: <name> (not confirmed)`. Task runners (`make`, `just`, `composer`, `npm`, `npx`, `pnpm`, `yarn`, `ddev`, `php craft`, `python3 -m`) are marked `(runs repo code)`. Shell syntax, inline code, `env -C` and unresolvable programs are never trusted. A trust file inside the project or any git work tree, writable by others, owned by another user or corrupt is ignored. The key is taken in the real project, never in the throwaway clone. `add` runs only after a yes in your own message; `list` and `remove --root <project root> --name <name>` show and revoke entries. Same protocol and file format as the Laravel pack, each with its own trust file. Docs: `docs/outside-builders.md` (Trusted builders).
- **Builder command check** -- before the yes, `scripts/builders_check.py` skips any builder whose name is not `^[A-Za-z0-9._-]{1,64}$`, whose command is empty or holds a character that can hide what it runs (a right-to-left override, a zero-width or control character, a line or paragraph separator), whose timeout is not a number above 0, or whose name an earlier builder already has. Each skipped builder is named in the report with its reason.
- **`run_builder.py --builders <file> --name <name> --cwd <clone>`** -- the gated build runs a builder by name from the run file `builder_trust.py check` wrote, so its command and timeout are never retyped from the profile into a shell line. An unknown name or a mixed call exits 64 and runs nothing. Before each builder the run file is rebuilt from the checked list.
- **Update notice** -- with the plugin install, a session start shows one line when a newer release exists, naming both versions and `claude plugin update craftcms-claude-skills@craftcms-claude-skills`, and gives Claude the same line. `scripts/update-check.sh` runs as a second SessionStart hook (matcher `startup`): at most one request a day to the GitHub latest-release API (an hour after a failed one), cached in `${CLAUDE_PLUGIN_DATA}`, a 3 second limit, no project or user data, silent on any failure. It makes no request when `CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC`, `DISABLE_UPDATES` or `DISABLE_AUTOUPDATER` is set. The Craft version hook is unchanged.
- **Auto-update question (`craft-project-setup`)** -- on a plugin install, setup asks once whether to turn on auto-update for the marketplace (third-party marketplaces are off by default). Only on a yes, `scripts/marketplace_autoupdate.py` sets `autoUpdate: true` on the `craftcms-claude-skills` entry of `extraKnownMarketplaces` in `settings.json` in `$CLAUDE_CONFIG_DIR` (default `~/.claude`), writing through a symlinked file: every other key and the entry's `source` are kept, the original is saved to a timestamped `settings.json.bak-<time>`, and a file that is not valid JSON, or that changes while it is being updated, is left alone. On a no, a manual install or a refused file, the report ends with the `/plugin` > Marketplaces steps.
- **Staying up to date** -- the README lists each install route with how it updates and what it lacks (plugin: auto-update, the notice, the update command; `npx skills`: `npx skills check` and `npx skills update`, no hooks, no notice).
- **Working on the pack** -- a manual clone is now documented as the way to work on the pack, not as an install route. `install.sh` says so, prints that a clone updates with `git pull` and gets no update notice, and both `install.sh` and `uninstall.sh` now link into `$CLAUDE_CONFIG_DIR` when it is set (default `~/.claude`).

### Fixed

- **Manual install leaves no broken links** -- `install.sh` and `uninstall.sh` now remove links in `~/.claude/skills` and `~/.claude/agents` that point into the pack but whose skill or agent is gone (such as the removed `craft-simplifier` agent). Links pointing elsewhere are never touched.
- **Session-start hook for the manual install** -- the plugin install adds the hook that prints the project's Craft version; `install.sh` now prints the snippet to add it to `~/.claude/settings.json`, and the README says so.

## 1.32.1 -- 2026-11-30

### Fixed

- **Outside builders can no longer change the test configuration** -- `scripts/sideref_check.py` now refuses a side ref that adds, changes or deletes `phpunit.xml`, `phpunit.xml.dist`, `phpunit.dist.xml`, `tests/Pest.php`, `tests/TestCase.php`, `tests/bootstrap.php`, `tests/_bootstrap.php`, `config/db.php`, `.env` or any `.env.*` except `.env.example`, at any depth, as well as any bootstrap file the gate commit's phpunit files name outside `vendor/`. In 1.32.0 a builder could drop the `CRAFT_DB_DATABASE` pin, and the gate rerun in the real project would then run against the development database. Only the gate writer changes these files.

## 1.32.0 -- 2026-11-30

Outside builders (a local AI, a script) can build a slice under the pack's gates, and a team tool can answer the setup questions ahead of time. Both are driven by one optional file, `.ai/skills-profile.json`. Without it, nothing changes. The locked gate tests from 1.31.0 also get a stricter lock check.

### Added

- **Skills profile** -- `.ai/skills-profile.json`, with its schema at `schema/skills-profile.schema.json` and docs at `docs/profile.md`, holds the gate flow, outside builders, setup answers, choices and extra setup steps. The same file serves the Laravel pack. `scripts/profile_check.py` validates it.
- **`craft-gated-build` skill** -- with a profile that names builders, the main session runs one slice like this: `craft-gate-writer` first, then each builder in profile order with a brief file, the hand-back check, the review checker, the lock check, the gate rerun and the 3-round cap. When every builder fails, `craft-feature-builder` takes over from the same brief. Tested with stub builders only; a run with a real outside builder follows after this release.
- **Builder commands need your yes** -- builder commands come from a file in the repository, so the gated build prints each one and runs none without an explicit yes. Without a yes (including a non-interactive run), `craft-feature-builder` builds the slice and the report says the builders were not confirmed.
- **Outside-builder isolation** -- each outside builder works in a throwaway clone (`scripts/make_clone.py`) and never gets the real project path. Its commits come back only as a side ref, `refs/gated-build/<slice>`. A plumbing-only check (`scripts/sideref_check.py`) refuses changes to protected paths (`.ddev/`, `.git*`, `.github/`, `.claude/`, `.vibe/`, `CLAUDE.md`, `AGENTS.md`, hook-runner and editor config, and the like), as well as symlinks, gitlinks and gate-file changes. The review checker reads the side-ref diff, which is fast-forwarded into the project only after both pass. `scripts/repo_guard.py` snapshots and restores the real repository's git control files, `.ddev/`, `.claude/` and `.vibe/` around every builder run.
- **Brief and hand-back formats** -- `docs/brief-format.md` and `docs/outside-builders.md` are standalone, readable by any builder. `scripts/handback_check.py` checks a hand-back's required lines before the checker runs. `scripts/run_builder.py` runs one builder with its timeout and kills the whole process tree.
- **Profile in `craft-project-setup`** -- a valid profile answers the setup questions it covers (gate tests, hosting, passwordless login, dev root), sets the MCP choices and adds extra steps. Each extra step is listed in the review and runs last, only after an explicit yes. Setup never runs a builder command. An invalid profile is reported and ignored as a whole.
- **Neutral-wording check** -- `scripts/neutral_check.py` fails CI when a pack file names a model or vendor as a builder.

### Changed

- **Lock check** -- the working-tree lock check now compares each gate file's bytes with the gate commit (`git hash-object --no-filters`). It also fails when a gate file is marked skip-worktree or assume-unchanged: those flags hid an edit from `git diff` and `git status`, and survived `git reset --hard`. This applies to `craft-feature-builder`, both reviewers and the docs. `evals/lock_check.py` checks that every copy matches and that each known bypass is caught.
- **Rerunning `craft-project-setup`** -- on an already configured repository it shows a per-file difference, applies only what changed in the profile or the pack, and never touches hand-edited sections without a yes.
- **`bin/` is now `scripts/`** -- a plugin's root `bin/` is on the Bash tool's PATH, and claude.ai and Cowork do not install a plugin that has one. Every pack script, the session-start hook, CI and the docs now use `scripts/`. If you run the maintenance scripts by hand, use `sh scripts/check.sh` and `sh scripts/release.sh`.

## 1.31.0 -- 2026-11-27

The builder no longer grades its own homework. When a plugin has an isolated Pest suite, a separate agent writes the gate tests from the acceptance criteria before the build, and the builder may not change them. Reviewers treat PASS lines as claims, every fix loop stops after 3 rounds, and read-only agent cases can be measured over a few repeated runs.

### Added

- **`craft-gate-writer` agent** -- writes a slice's gate tests from its acceptance criteria alone (no implementation notes), runs each red for a reason the missing feature explains, and commits only `tests/` as `test(gate): <slice id>`. Sonnet, preloads `craft-pest` (15.8 KB at startup), no `Agent` tool. Started by `craft-feature-builder`, not for direct use.
- **Locked gate tests (`craft-feature-builder`)** -- with `tests/Pest.php`, `CRAFT_DB_DATABASE` pinned in `phpunit.xml.dist` and no `Gate tests: builder-written` line in `CLAUDE.md`, the builder starts the gate writer first, builds against its commit, never edits a gate file, checks the lock with `git diff --quiet` (committed and uncommitted) before hand-back, and stops on a gate test it believes is wrong. The hand-back opens with `Gate flow: locked (<commit>)` or `Gate flow: builder-written (<reason>)`. Cap 3 to 4 agents per run.
- **Test-weakening checks (both reviewers)** -- Important: a changed or deleted gate-commit file, added `->skip()`, `->todo()`, `->only()` or `markTestSkipped`, a deleted test, fewer assertions, or an exact matcher replaced by a looser one (`toBe(3)` to `toBeInt()`).
- **Gate reruns (both reviewers)** -- a builder's PASS lines are claims: with an isolated suite the reviewer reruns each named gate with its `--filter`; otherwise it reports `claimed, not rerun`.
- **Gate-tests question (`craft-project-setup`)** -- asked only when the project has an isolated Pest suite; writes `Gate tests: locked` or `Gate tests: builder-written` into the generated `CLAUDE.md`.
- **Repeated eval runs** -- `release_evals.py --runs N` (at most 3) repeats read-only cases that opt in with `"runs"`, with no retries, and prints the pass count and tokens per run. New cases `review-weakened-tests` and `debugger-hypotheses` (3 of 3 each). `facts_check.py` fails CI when a builder case sets `runs` above 1, with a self-test.
- **Effort guidance (`docs/agents.md`)** -- every agent stays at `high`; `medium` is documented as the cheaper option for the builders, reviewer, checker, gate writer and debugger, set in a copied agent file or with `CLAUDE_CODE_SUBAGENT_EFFORT`.

### Changed

- **Round caps** -- every fix loop stops after 3 rounds and hands back the open findings: a builder's attempts on one red gate, the simplification pass (one sweep plus at most two re-sweeps), checker re-checks, the site builder's fix loops and the debugger's fix attempts.
- **`craft-debugger`** -- each of its 2 or 3 hypotheses gets the one check that tells it apart, run before any fix; the report ends with a `hypothesis | check | result | kept/rejected` table.

## 1.30.0 -- 2026-11-26

Builders check their own work before handing back, and every agent that can start agents has a cap CI enforces.

### Added

- **Checker gate in `craft-feature-builder` and `craft-site-builder`** -- before handing back, a builder sizes its diff: under 50 changed lines touching nothing sensitive skips the checker; under 50 lines touching controllers, permissions, request input, migrations, `|raw`/`attr()` output, MCP or OAuth, or `config/` gets a security-only `craft-review-checker`; 50 lines or more gets security and conventions. Critical findings are fixed, gates re-run and the fix re-checked; at most 3 agents per run. When agents cannot start agents, the hand-back says the checker did not run.
- **Fail-first tests (`craft-feature-builder`)** -- every new test runs red for the expected reason before its code, then green; the hand-back lists both.
- **Reuse before writing (both builders)** -- before hand-writing a helper, check Craft's helpers, services and response formats (CSV via `Response::FORMAT_CSV`), `Craft::createGuzzleClient()`, `composer.lock` packages and existing components; the hand-back names anything hand-written that already existed.
- **Builder eval case** -- `builder-checker-small-sensitive` runs the feature builder on a small controller change in a throwaway git copy of a fixture and expects one security-only checker. `release_evals.py` adds `copy_cwd`, `overlay`, `expect_agents` and a per-case `timeout`.

### Changed

- **Agent gate** (`bin/agent_budget.py`) -- prints each agent's cap; an agent with the `Agent` tool must declare `At most N agents per <run|review>` with N at most 5, and `craft-review-checker` must never have `Agent`. Three self-tests.
- **`scenario_check.py`** -- stops each scenario at the routing decision (one turn instead of three), adds `--changed` to run only scenarios whose skills' listings changed since the last tag, and prints results as they arrive.

## 1.29.0 -- 2026-11-26

Deep review runs as a team. `craft-code-reviewer-deep` no longer does one long `xhigh` pass: it runs PHPStan and ECS (check mode) as evidence, starts read-only checkers for the lenses the diff reaches, has every Critical and Important finding challenged once by a fresh checker, and merges one report. Small diffs, and sessions where agents cannot start agents, get a single pass.

### Added

- **`craft-review-checker` agent** -- one lens of a deep review (conventions, security, performance, migrations, CP JavaScript, release and hosting), started by the deep reviewer; also answers challenge rounds (uphold, refute with a citation, or unsure). Sonnet, preloads only `craftcms` (13.7 KB at startup). Not for direct use.
- **Agent eval case** -- `deep-review-team-planted` runs the deep reviewer on a fixture plugin change with a planted IDOR, an N+1 query and a decoy; `release_evals.py` supports per-case `tools`, `max_turns`, `expect_agent` and `max_agents`, and counts agents started inside other agents.
- **Redis behaviour case** -- the README Redis prompt, checked for the DDEV hostname, the mutex wrapper, sessions in `app.web.php` and the `FLUSHDB` trap.
- **Routing scenarios: 18 to 28** -- field merges, categories/tags/globals to entries, and the README's example prompts word for word.

### Changed

- **`craft-code-reviewer-deep`** -- orchestrates instead of reviewing alone: effort `high` (was `xhigh`), no preloaded skills (38.8 to 7.2 KB at startup), at most 5 agents per review, a mode / checkers / agents line at the top of the report, and a "Dropped after challenge" section.
- **Agent gate** (`bin/agent_budget.py`) -- the checker must start under 16 KB, the deep reviewer preloads nothing, and no reviewer agent uses `xhigh`, with a self-test.
- **Source index** -- adds yii2-redis 2.1.3, so `yii\redis\*` symbols in the skills are verified.

### Fixed

- **Redis config (`craftcms`, `references/config-app.md`)** -- the mutex shared the cache's Redis database, so clearing caches (`FLUSHDB`) dropped held locks; it now uses its own database in both examples, and a note explains `FLUSHDB` and `shareDatabase`. Removed an invalid `yiisoft/yii2-queue[redis]` requirement (the driver ships in `yii2-queue`) and `ddev craft` as the production queue worker. Added the DDEV step: `REDIS_HOSTNAME=redis` in `.env`, since the add-on does not set it for Craft. Added managed-host notes (Craft Cloud and Servd wire the cache themselves).
- **`craft-project-setup` routing** -- "set the repo up so Claude knows our conventions" in a Craft project loaded the built-in `/init` or no skill in 2 of 3 runs. The listing now says to use it instead of the generic `/init` in a Craft project (creating or updating CLAUDE.md, onboarding a developer, teaching Claude the project's conventions); 1,200 characters, lexical recall@1 132 to 133 of 165, no regressions.
- **`ddev`** -- the Redis add-on section says how Craft reaches it and where the component config lives.
- **`craft-cloud`** -- `deploy-pipeline.md` said the extension wires cache, queue, session and mutex to Redis; per the extension source only the cache uses Redis/Valkey, the queue is SQS and sessions are in the database (as `extension.md` already said).

## 1.28.2 -- 2026-11-26

### Changed

- **Routing scenarios: 8 to 18** (`evals/scenarios.json`) -- every skill now has at least one real-life scenario: flaky tests that leave entries in the dev database (`craft-pest`), a Dutch and French site with shared prices (`craft-content-modeling`), letting a colleague ask Claude about site content (`craft-mcp`), shipping a plugin version (`craft-plugin-release`), drag-sorting rows in a custom field's CP JavaScript (`craft-garnish`), onboarding a developer who uses Claude Code (`craft-project-setup`), field changes missing after a fortrabbit deploy (`craft-fortrabbit`), CDN images and a live basket count on Servd (`servd`), a stale Blitz-cached homepage and a wrong SEOmatic share image (`craft-plugins`). All 18 pass, in 18 model calls; each new one also passed a second run.

## 1.28.1 -- 2026-11-26

### Fixed

- **`craft-site` routing for Sprig** -- the v1.28.0 listing cut dropped "Sprig, htmx" from the triggers, and a Sprig live-search prompt could load `craft-plugins` without `craft-site`. "Sprig/htmx live search" is back (listing 1,277 characters). All 8 routing scenarios pass; the Sprig one passed 4 of 4 runs.

### Changed

- **Release gate for listing changes** -- `evals/scenario_check.py` (8 real-life scenarios, one call each) replaces a full `route.py` A/B; `bin/release.sh` and `evals/README.md` say so.

## 1.28.0 -- 2026-11-26

Sharper skill listings. Every listing (description + when_to_use) now fits 1,300 characters, about 15% under Claude Code's 1,536-character cap, so there is room to fix a routing miss without truncation. The 14 listings over budget dropped repeated and low-signal terms (21,465 to 17,494 characters) and kept every "Always use when" and "Do NOT trigger" clause. Routing measured without a full A/B: the lexical check shows no regression (recall@1 130 to 131 of 165, recall@3 158 of 165), and 8 real-life scenario prompts run inside fixture projects all load the right skills, in 8 model calls.

### Changed

- **Listings at most 1,300 characters** (enforced by `bin/validate-skills.sh`) -- for example `craftcms` 1,536 to 1,285, `craft-site` 1,536 to 1,282, `craft-cloud` 1,534 to 1,215.
- **Hosting skills** -- `craft-cloud`, `craft-fortrabbit` and `servd` gain an "Always use when" clause: load when the project has the host's deploy file or the task deploys to that host.
- **Lexical routing baseline** (`evals/routing-baseline.json`) refreshed to the new listings.

### Added

- **Routing scenarios** (`evals/scenarios.json`, `evals/scenario_check.py`) -- realistic prompts run inside the fixture projects (slow listing, plugin settings, plugin element type, drafts, Craft Cloud move, DDEV port conflict, Formie form, Sprig live search), each passing when an expected skill loads. One model call per scenario: a cheap routing check for listing changes.

## 1.27.0 -- 2026-11-26

Cuts the context the pack costs before it does any work. Every SKILL.md body now fits 12 KB, agents start at 24 to 46 KB (was 41 to 121 KB), and the ten references over 30 KB open with a line-numbered Contents block so a reader loads one section instead of 30 to 70 KB. Nothing a skill teaches was dropped: moved text is verbatim, and every behaviour-eval fact still holds (`bin/check.sh`). Release evals for the changed skills: 14 behaviour cases and the smoke set pass, in 18 model calls.

### Changed

- **SKILL.md bodies at most 12 KB** (enforced by `bin/validate-skills.sh`) -- ten skills moved detail into references and kept the routing, scope and highest-value rules in SKILL.md: `craft-project-setup` 31.4 to 8.1 KB, `craftcms` 28.6 to 10.4 KB, `craft-content-modeling` 28.1 to 11.6 KB, `craft-twig-guidelines` 23.2 to 8.4 KB, `craft-cloud` 18.5 to 10.5 KB, `craft-php-guidelines` 18.4 to 9.2 KB, `craft-site` 16.1 to 11.6 KB, `ddev` 15.4 to 11.5 KB, `craft-pest` 12.7 to 11.5 KB, `craft-plugin-release` 12.4 to 10.5 KB. 17 new reference files (150 in total), among them `craftcms/references/task-routing.md` (the full task-to-reference index), `craft-project-setup/references/detection.md`, `generation.md`, `hybrid-monorepo.md` and `attribution-and-upgrades.md`, and first `references/` directories for `craft-twig-guidelines` and `ddev`.
- **Agents start at most 48 KB** (about 12K tokens, `bin/agent_budget.py`) -- the deep reviewer preloads `craftcms`, `craft-php-guidelines` and `craft-twig-guidelines` and loads `craft-site`, `craft-garnish` and `craft-pest` when the diff reaches them; the feature builder loads `craft-pest` before its first test. The reviewer's Craft Cloud checklist moved to `craft-cloud/references/review-checklist.md`.
- **Contents blocks** (`bin/contents.py`) -- `architecture.md`, `cp.md`, `elements.md`, `graphql.md`, `events.md` and five more open with each section's line range; `craftcms` routes readers to read the block, then only the section with `offset`/`limit`. CI fails on a stale block.
- **Release-time evals** -- trigger queries rerun only when a skill's listing changed, since routing never sees the body.
- **`skills/craftcms/references/version-table.md`** -- regenerated: 618 rows.

## 1.26.0 -- 2026-11-26

Moves most quality checking off the model. Every push now runs `sh bin/check.sh`: deterministic gates that check the pack against the `craftcms/cms` 5.12.4 source, the behaviour cases' facts and a lexical routing baseline, with no model calls and no network. AI evals run only at release time, scoped to what changed. The new source checks found 14 errors in the pack (11 symbols that do not exist, 3 wrong defaults), all fixed below. This release's own evals ran through the new runner: 12 behaviour cases (those touched by the fixes) and 3 smoke trigger queries pass, in 21 model calls instead of a full run's ~300.

### Added

- **`bin/check.sh`** -- one command for every deterministic gate, run by CI and `bin/release.sh`: frontmatter, version-script golden tests, tag lint, symbols, tables, facts and routing. Each check also runs against a bad fixture that must fail, so a check that stops checking fails CI.
- **Symbol verifier** (`bin/craft_source.py verify`) -- every Craft class, method, constant, event, service chain (`Craft::$app->getX()->y()`) and console command named in `skills/` must exist in the source index `bin/data/craft-source-index.tsv` (craftcms/cms 5.12.4 plus yii2 2.0.55 and yii2-queue 2.3.8, so members inherited from Yii resolve). Deliberate exceptions (plugin events, placeholders) live in `bin/data/symbol-allow.tsv` with a reason.
- **Table checks** (`bin/craft_source.py tables`) -- every tool, resource and prompt in the MCP tool catalogue (name, OAuth scope, gate, URI), and the default column of config tables against `GeneralConfig`, `McpConfig` and `OAuthConfig`.
- **Fact assertions** (`evals/facts_check.py`) -- every behaviour case names the reference text its answer depends on, checked without a model.
- **Lexical routing check** (`evals/lexical_route.py`) -- BM25 of every trigger query against every listing, against a recorded baseline (recall@1 130/165, recall@3 158/165).
- **Release-time evals** (`evals/release_evals.py`) -- runs `claude -p` only for cases that depend on files changed since the last tag, plus a smoke set; caches passes, runs each case once with one retry, stops at the first usage-limit message and reports it as an error, and prints the call count. `route.py --changed-only` A/Bs only changed listings. Trigger runs (here and in `trigger_check.py`) now offer only the Skill tool, so a build-style query can't spend its two turns exploring the filesystem before routing.

### Fixed

- **Console commands** -- `craft db/search-indexes` doesn't exist: rebuild with `resave/all --update-search-index` [5.5+] (4 files). `craft users/list` doesn't exist (`users/list-admins` does).
- **Logging** (`config-app.md`) -- Craft 5 has no `App::logConfig()`. The `log` component is configured as an array: `craft\log\Dispatcher` merges its default Monolog targets with `targets`, and `monologTargetConfig` sets `except` on the defaults.
- **Element APIs** -- custom condition rules extend a `Base*ConditionRule` class and implement `ElementConditionRuleInterface` (there is no `ElementConditionRule`); the example now implements `elementType()` and `matchElement()`. There is no `EVENT_REGISTER_FIELD_LAYOUT_TYPES`: custom elements get custom fields through a saved field layout. Field groups (gone since 5.0) removed from a migration example. Sessions are validated by `craft\elements\User::validateAuthKey()`, not a `validateToken()`.
- **Smaller symbols** -- `Craft::getLogger()` (not `Craft::$app->getLogger()`), `UrlHelper::cpUrl()` (not `Cp::cpUrl()`), no `TemplateCaches::invalidateCachesByElementId()`, no `BaseYii::createApplication()`.
- **Config defaults** -- `invalidUserTokenPath`, `extraAppLocales` and `extraAllowedFileExtensions` default to `null`.

### Changed

- **CI** -- `skills-validation` is one job that runs `sh bin/check.sh`, and now also runs on `agents/**` and `evals/**`. Tag lint is 15 times faster with the same output.
- **`bin/refresh-craft-data.sh`** -- also rebuilds the source index from the latest Craft release, then runs `bin/check.sh`.
- **`skills/craftcms/references/version-table.md`** -- regenerated: 591 rows.

## 1.25.0 -- 2026-11-26

Brings the pack up to Craft 5.12.4: a new skill for Craft's MCP servers, OAuth server and personal access tokens, a rewrite of the GraphQL authentication docs, and every 5.12 behaviour change the pack touches, each with a version tag so 5.10 and 5.11 projects keep getting advice that works on their version. Verified on 2026-11-26 against the `craftcms/cms` 5.12.4 source, Craft's CHANGELOG through 5.12.4, and a throwaway 5.12.4 install for the runtime claims. Measured with `evals/behavior_check.py --runs 2 --plugin-dir`: the 14 new 5.12 cases pass 28 of 28 and the 7 version-awareness cases 14 of 14; `trigger_check.py` routes 14 of 14 `craft-mcp` prompts to the skill and none of the 8 negatives.

### Added

- **`skills/craft-mcp/`** -- the 15th skill. Covers the authenticated, public and stdio (`mcp/serve`) servers, access levels and Settings → MCP, every `config/mcp.php` and `config/oauth.php` key, OAuth signing keys (`oauth/generate-keys`, `CRAFT_OAUTH_PRIVATE_KEY` / `CRAFT_OAUTH_PUBLIC_KEY`, which PEM formats work), dynamic client registration, token lifetimes and rate limits, and personal access tokens (which can't carry MCP scopes). It also covers connecting Claude Code over HTTP or stdio on DDEV, production, Craft Cloud, Servd and fortrabbit. Plus the 71-tool snake_case catalogue with the OAuth level each tool needs, and plugin extension (tools named like `my_plugin_orders_list`, annotations, scopes, `InputSchemaFieldInterface`, `McpOutputFieldInterface`, OAuth resources) and security. 7 reference files, a trigger eval set, and pointers from `craftcms`, `ddev`, `craft-cloud`, `servd`, `craft-fortrabbit`, `craft-project-setup` and `craft-content-modeling`.
- **`skills/craftcms/references/upgrade-5.12.md`** -- a 5.11 to 5.12.4 upgrade checklist: silent behaviour changes, plugin-code changes and deploy steps, each line linking the reference that explains it.
- **Evals** -- `evals/behavior-sets/craft-5.12.json` (14 cases run inside 5.11.5, 5.12.4 and plugin fixture projects), `trigger_check.py --plugin-dir` for skills that aren't installed yet, and `route.py` leaving out a skill that doesn't exist at the compared ref.

### Changed

- **GraphQL** (`skills/craftcms/references/graphql.md`, `skills/craft-site/references/headless.md`) -- one authentication table for schema tokens, OAuth access tokens, personal access tokens and the public schema. `X-Craft-Authorization` is read first for schema tokens only; OAuth and personal access tokens must use `Authorization`. Also: per-user authenticated schemas and scopes, the `authenticated` key plugin schema components need, `currentUser`, settings queries, field layout conditions on authenticated requests [changed 5.12.1], OAuth requests while offline [changed 5.12.3], Color and Icon GraphQL modes, and why build servers keep schema tokens. Members can sign in over OAuth for headless front ends.
- **Twig** (`skills/craft-twig-guidelines/SKILL.md`, `skills/craft-site/references/element-partials.md`) -- `{% render %}` with `only` like `{% include %}`, collection `render()` and `loop`, `renderElements()` deprecated for `Template::render()`, case filters following the site language with ICU casing (observed outputs for Turkish, Dutch and Greek), and Twig 3.29 to 3.31 deprecations, including `|spaceless` deprecations that Craft doesn't log.
- **Fields** (`skills/craft-content-modeling/references/field-types.md`) -- Color alpha, 8-digit hex and the `ColorData` API, with what breaks in templates that append alpha. Icon sets, `customIconPath` and `IconData`. Default Tip and Warning, and the Markdown asset kind.
- **Elements, assets and multi-site** (`elements.md`, `element-authorization.md`, `events.md`, `infrastructure.md`, `relations-and-eager-loading.md`) -- volume propagation and the trap when a single-site install adds a site (Assets fields come back empty), `new Asset()` landing in the primary site, delete-for-site soft deletes and `EVENT_AUTHORIZE_DELETE_FOR_SITE` now firing, `.eagerly()` honouring `limit`/`offset`/`orderBy` from 5.12, empty-array nested query params matching nothing, `touchOwnersOnSave`, `mustHaveField`/`mustHaveOwner`, `owner()` arrays.
- **Ops** (`deployment.md`, `craft-project-setup`) -- `project-config/check`, the web installer working only in Dev Mode [changed 5.12.1] with `craft install --interactive=0` for everything else, and what Composer does with the optional `php-http/discovery` plugin.
- **Agents** -- all six work from the project's Craft version and the pack's version tags. For plugin work the plugin's own constraint governs, not the host site's version. They load `craft-mcp` for MCP work. The planner and builders require an approved `prd.md` + `plan.md` spec, and the reviewers report per requirement when given one.
- **`skills/craftcms/references/version-table.md`** -- regenerated: 587 rows.

## 1.24.0 -- 2026-11-26

Makes the pack Craft-version-aware. In a Craft project, the skills now know which Craft version the project runs and compare it with version tags throughout the pack. They also warn when the version is below the minimum safe release. Measured with `evals/behavior_check.py --runs 2`, with the version detected from fixture projects instead of stated in the prompt: the three version cases from the 2026-11-04 baseline went from 2 of 6 to 6 of 6, and all 7 version cases pass, in both the symlink and the plugin install. Version tags are checked against Craft's CHANGELOG through 5.12.4.

### Added

- **Craft version detection** (`bin/craft-version.sh`, copied into every skill as `scripts/craft-version.sh`) -- a read-only POSIX `sh` script that reads `composer.json`, `composer.lock` and `vendor/craftcms/cms/src/config/app.php` in the current folder, its `cms/` subfolder or up to three parents. It never writes, never uses the network, and prints nothing outside Craft projects.
  - Sites: the `craftcms/cms` version in `composer.lock` and the one installed in `vendor/`, with a `ddev composer install` note when they differ.
  - Plugins: the lowest Craft version the `craftcms/cms` constraint allows, so newer APIs come with a constraint bump or a `version_compare` guard.
  - Below the minimum safe version (5.12.3, the latest release with a security fix, whether under `### Security` or as a patch-release bullet): a warning that names the advisories when published and points to `ddev composer audit`. Craft doesn't backport security fixes to older minors.
  - Craft 4: a one-line end-of-life notice.
- **Where it runs** -- a `!` line in every SKILL.md (pre-approved in `allowed-tools`, so the skill still loads outside auto mode), with a prose fallback when shell execution is disabled. Plugin installs also get a `SessionStart` hook (`hooks/hooks.json`) on startup, resume, clear and compaction. Turn them off with `disableSkillShellExecution` and `disableAllHooks`; see the README's new "Craft Versions" section.
- **Version tags across the pack** -- `[5.10+]`, `[5.11.4+]`, `[changed 5.12]`, `[deprecated 5.10]`, `[removed 5.10]`, and plugin tags that name the plugin (`[ckeditor 5.3+]`, `[changed blitz 5.13]`). The six older phrasings are gone. Behaviour changes read as before/after, and features from 5.10 to 5.12 carry a `Before 5.x:` alternative where one exists. The grammar is in `docs/contributing.md`.
- **`skills/craftcms/references/version-table.md`** -- generated from the tags: 241 rows of version, feature, older alternative and the file that covers it.
- **Tag linter** (`bin/craft_tags.py`) -- checks tag grammar, Craft versions written without a tag, and post-5.0 symbols (1,584, mapped from Craft's CHANGELOG) that appear with no tag covering them. CI fails on findings. False matches live in `bin/data/tag-lint-allow.tsv`, each with a reason.
- **`bin/refresh-craft-data.sh`** -- one command, run at each release, that refreshes the symbol map, the minimum safe version and the version table.
- **Evals** -- `evals/behavior-sets/version-awareness.json` (7 cases run inside fixture projects), per-case `cwd` and `--plugin-dir` in `behavior_check.py`, and `must_not_match_code` for patterns forbidden only in the code an answer ships. Golden-output tests for the script (`bin/test-craft-version.sh`, 11 fixtures under sh, dash and bash) run in CI.

### Changed

- **Supported range** -- README and the plugin manifests state Craft 5.0-5.12.x.

### Fixed

- `UsersController::EVENT_DEFINE_EDIT_SCREENS` is 5.1, not 5.0 (`skills/craftcms/references/elements.md`).
- `allowedGraphqlOrigins` and `permissionsPolicyHeader` are tagged `[deprecated 5.3]`, alongside `craft\filters\Cors` and `craft\filters\Headers` `[5.3+]`.
- The pre-5.10 dynamic-heading alternative passes `tag()` an attributes array (`tag('h' ~ level, { text: title })`); `tag()` takes no string second argument.
- `bin/release.sh` now dates a bare `## X.Y.Z` CHANGELOG heading, and reminds you to run the refresh.

## 1.23.0 -- 2026-11-10

Adds a fortrabbit hosting skill, contributed by Frank Lämmer of fortrabbit ([#18](https://github.com/michtio/craftcms-claude-skills/pull/18)), and documents the environment-variable forms Craft accepts in settings. Verified on 2026-11-06 against `craftcms/cms` 5.12.0.1.

### Added

- **`skills/craft-fortrabbit/`** -- the 14th skill, for Craft 5 sites on fortrabbit: git deploys through the GitHub App, the Craft software template (build and post-deploy commands, merge strategy, the `/config/project` replace pattern), the `.fortrabbit/deploy.yml` deploy file and its `replace` default, `CRAFT_*` ENV vars from `FORTRABBIT_DB_*` platform variables, persistent storage and rsync, MySQL over SSH, the queue and image transforms in a worker job, crons and platform limits. 5 reference files, a trigger eval set, and cross-references from `craftcms`, `craft-site`, `craft-plugins`, `craft-cloud`, `servd`, `craft-project-setup` and the agents.
- **Environment variables in settings** (`skills/craft-content-modeling/references/infrastructure.md`, `skills/craft-php-guidelines/SKILL.md`) -- `App::parseEnv()` resolves more than a whole-value `$VAR`: `$VAR/subpath` since 5.5.0 (e.g. `$PRIMARY_SITE_URL/uploads` as a volume base URL), and a `$VAR` in any `/`-delimited segment or `${VAR}` anywhere since 5.9.0 (#17794, #17949). A `$VAR` that doesn't fill a whole segment is left as literal text ([`App::parseEnv()`](https://github.com/craftcms/cms/blob/5.12.0.1/src/helpers/App.php)).

### Changed

- **`craft-fortrabbit` scoped to Craft 5**, like the rest of the pack. Craft 4 has been end-of-life since 2026-04-30.

## 1.22.1 -- 2026-11-04

Corrects statements that were wrong on every Craft 5 version, found while researching Craft 5.12. Verified on 2026-11-04 against `craftcms/cms` 5.11.1 and 5.12.0.1.

### Fixed

- **GraphQL header order** (`skills/craft-site/references/headless.md`, `skills/craftcms/references/graphql.md`) -- `X-Craft-Authorization` is read before `Authorization`, not after it ([`Request::getBearerToken()`](https://github.com/craftcms/cms/blob/5.12.0.1/src/web/Request.php)). The schema resolution order now starts with the admin-only `X-Craft-Gql-Schema` header ([`GraphqlController::_schema()`](https://github.com/craftcms/cms/blob/5.12.0.1/src/controllers/GraphqlController.php)). Added: an unknown bearer token silently falls back to the public schema, and with no public schema the error says `Missing Authorization header`.
- **`?token=` is not GraphQL auth** (`skills/craftcms/references/graphql.md`) -- removed the claim that a GraphQL token works as a query parameter. `token` is Craft's preview-token param.
- **`graphql/create-token`** (`skills/craftcms/references/graphql.md`) -- the schema UID is a positional argument, not `--schema=` ([console `GraphqlController::actionCreateToken()`](https://github.com/craftcms/cms/blob/5.12.0.1/src/console/controllers/GraphqlController.php)). Added `--expiry`.
- **Admin "full" schema** (`skills/craftcms/references/graphql.md`) -- not "CP GraphiQL only": `X-Craft-Gql-Schema` works on the API endpoint for a logged-in admin session, never with a token.
- **`.eagerly()` limitations** (`skills/craft-content-modeling/references/relations-and-eager-loading.md`) -- "`.eagerly()` loads all related elements" and "can't scope by entry type" were wrong. Filters such as `.type()` are passed through. Before Craft 5.12, `limit`, `offset` and `orderBy` are dropped inside loops, because `ElementQuery::getCriteria()` only returns properties declared on element query classes ([`ElementQuery::eagerLoad()`](https://github.com/craftcms/cms/blob/5.12.0.1/src/elements/db/ElementQuery.php)). 5.12 applies them (#19994). Added the shared `eagerly:<handle>` alias trap and named aliases as the fix.
- **Default upload extensions** (`skills/craftcms/references/config-general.md`) -- "87 extensions" was stale: 97 in 5.11, 100 in 5.12.

## 1.22.0 -- 2026-10-29

Closes two gaps behind real bugs on a Craft 5 site: a module's `EVENT_DEFINE_RULES` handler on `Entry` that broke adding nested entries in the CP, and `project-config/write` deleting teammates' YAML from a stale local DB. Verified on 2026-10-29 against `craftcms/cms` 5.11.5.1 and `yiisoft/yii2` 2.0.55, with tag-pinned source links in each section.

### Added

- **`skills/craftcms/references/events.md`** -- new "Validation Rules on Core Elements From a Module" section.
  - A handler on `Entry::class` runs for every entry, including nested entries the CP builds before `fieldId`/`ownerId` are set. Rules are built early (`setAttributes()` → `safeAttributes()` → `scenarios()` → `rules()`) and cached per instance.
  - `getType()`, `getTypeId()` and the `typeId` property throw "Either `sectionId` or `fieldId` + `ownerId` must be set on the entry." there, even when `typeId` is set.
  - The pattern: always add the rule, decide in `'when'` behind an `isset($entry->fieldId) || isset($entry->sectionId)` guard, and validate with a `Validator` subclass. `skipOnEmpty` must be `false`. `isFieldEmpty()` replaces the built-in `required` rule, which passes on empty relation and CKEditor values.
  - Why not a closure: `InlineValidator` rebinds it with `bindTo($model)`, and a `static` closure can't be bound.
  - Also covers `field:<handle>` error placement, nested error paths on the owner (`<matrix>[<uid>].<handle>` in blocks view, one field-level error in cards/index view), and a 7-step test checklist.
  - Cross-linked from `fields.md` → "Element Validation Rules".
- **`skills/craftcms/references/deployment.md`** -- new "project-config/write safely" section. `write` clears `config/project/` and rewrites it from the DB (`writeYamlFiles(true)`). The gate is `craft up`, a clean `project-config/diff`, then `write`, then `git diff -- config/project`. Small settings changes are safest as a direct YAML edit plus `craft up` and a clean diff. `craft up` compares content (`areChangesPending(force: true)`), so it does not need a `dateModified` bump; the CP's pending-changes alert does.
- **`skills/craftcms/references/migrations.md`** -- new "Project config writes outside a request" section. `ProjectConfig::set()` defers the stored config and YAML to `flush()` on `EVENT_AFTER_REQUEST`, so schema saves belong in a migration or console command, not a script that bootstraps Craft without `$app->run()`. `set()` also drops changes that leave the working config unchanged.
- **`skills/craftcms/SKILL.md`** -- two cross-cutting pitfalls, four task examples, reference-table keywords, and triggers for `EVENT_DEFINE_RULES` on Entry, the `fieldId + ownerId` error and `project-config/write`. The listing is at 1,532 of 1,536 characters.
- **Routing for `project-config` questions** -- before this change, a question about running `project-config/write` loaded no skill at all. Forced-choice routing already picked `craftcms`, but in production the model answered without calling a skill. craft-content-modeling's `when_to_use` now names `project-config/write/diff/apply/touch`, YAML vs DB drift and a restored prod DB dump, and its "Always use when" clause adds "running project-config commands". A new task row routes these to `infrastructure.md` and `deployment.md`. craftcms's "Always use when" clause adds `saveField()`/`saveEntryType()` from scripts. The craftcms listing is at exactly 1,536 characters after trims; content-modeling is at 1,520. A/B with `trigger_check.py` on six phrasings: 1/6 loaded craftcms or craft-content-modeling before, 4/6 after the content-modeling change, 5/6 after the craftcms change (twice). `route.py` on the craftcms, craft-content-modeling, ddev and craft-project-setup sets (2 runs each): 105/132 before, 107/134 after, within noise.
- **`evals/behavior_check.py`** and **`evals/behavior-sets/craftcms.json`** -- a check on what the answer contains, run against the real installed skills, with regex assertions. It has one case per gap. Final run on the shipped text: 4/4 (rule on one entry type 2/2, was 1/2; project-config/write gate 2/2, was 1/2). Also new positives in `evals/trigger-sets/craftcms.json` (3) and `craft-content-modeling.json` (2), and `trigger_check.py --target` accepts a comma-separated list.

### Fixed

- **`skills/craft-content-modeling/SKILL.md`** -- the pitfall "Editing project config YAML manually ... use `project-config/rebuild` to regenerate from DB" pointed at the same failure: rebuild and write both treat the DB as the source of truth. It now warns against regenerating YAML from a DB that is behind the branch and allows direct YAML edits for small settings, gated by `craft up` and a clean diff.
- **`skills/craftcms/references/deployment.md`** -- the project-config command table: `apply --force` re-applies every value (it has nothing to do with `dateModified`), `rebuild` reads the DB's component tables, and `write` empties the YAML directory.
- **`skills/craft-content-modeling/references/infrastructure.md`** -- "without `project-config/touch`, `craft up` on other environments won't detect the change" is wrong for Craft 5. `craft up` compares content. The touch still matters for the CP alert, and the rule to do both stays. Added the `project-config/write` warning and the request-lifecycle caveat for schema authored from code.

## 1.21.0 -- 2026-10-27

Closes three gaps found while planning a performance change on a Craft 5 site: what may go inside `{% cache %}` (CSP nonces and per-page state), when Craft generates image transforms, and what ImageOptimize costs at request time. Verified on 2026-10-27 against the Craft 5 docs, `craftcms/cms` 5.11.5.1, `nystudio107/craft-imageoptimize` 5.0.8 and the 5.0.0 imgix, Sharp and Thumbor transform packages. Every source claim is cited with a tag-pinned URL.

### Added

- **`skills/craft-site/references/template-caching.md`** (new, 20th craft-site reference) -- how `{% cache %}` keys and stores output: per path with the query string ignored, `globally` per site (the site ID is always in the key, so a site handle in it is redundant), custom keys survive template edits so version them, element and query invalidation, captured `{% js %}`/`{% script %}`/`{% css %}`, the temporary-transform-URL hold-off, and the Live Preview/token bypass. It also gives the parser's fixed parameter order and a may/must-not-go-inside checklist. The CSP nonce rule is stated as an inference: a nonce inside a cached block is replayed to every visitor and a strict CSP blocks it, the same failure class as SEOmatic's. Includes a nav/footer example in two shapes (a per-URL cache keeping `aria-current`, or a global cache with active state outside), the language switcher kept outside, and a verification recipe. Linked from the craft-site task examples, reference table and pitfalls, from craft-twig-guidelines pitfall 16, and from the craftcms `caching.md`.
- **`skills/craft-site/references/image-presets.md`** -- new "Transform Generation Timing" section from `ImageTransformer::getTransformUrl()`. With `generateTransformsBeforePageLoad` `false` (default), a missing transform renders as `actions/assets/generate-transform?transformId=N`, generated on the image request and then redirected. Craft also queues a fallback `GenerateImageTransform` job and sends no-cache headers on the page. `true` generates inline in the page request. Craft forces it on for GraphQL and email. The section covers how this interacts with `{% cache %}`, with full-page caches, and with ImageOptimize. With `runQueueAutomatically` on, a site request that pushes a job gets an inline queue-runner script with no nonce, which a strict CSP blocks. Four new pitfalls.
- **`skills/craft-plugins/references/image-optimize.md`** -- new sections: "Request-Time Cost", "Transform Methods" (rewritten), "Queue Runner", "Caching Interaction", "Docs vs Source", and a self-hosted performance checklist.
  - Request-Time Cost: on the Craft method, ImageOptimize runs its optimizers and cwebp inside `ImageTransformer::EVENT_TRANSFORM_IMAGE`, in whichever process generates a native transform. A table shows which process that is. Field variants and placeholders run in the `ResaveOptimizedImages` job. ImageOptimize's own `generateTransformsBeforePageLoad` forces Craft's setting on only for the URLs ImageOptimize builds. There is no `optimizeOriginals`/`autoGenerateVariants`, and originals are never modified.
  - Transform Methods: only `transformClass` is instantiated, so a `defaultImageTransformTypes` list naming sharp, thumbor and imgix does nothing. What breaks is an unconfigured remote `transformClass` or missing optimizer binaries.
  - Caching Interaction: every `ResaveOptimizedImages` job invalidates the `element::craft\elements\Asset` tag, clearing every `{% cache %}` block that touched any asset. A `.webp` derived from a temporary URL is broken until generation.
  - Docs vs Source: four places where the plugin docs disagree with 5.0.8.
- **`skills/craftcms/references/config-general.md`**, **`config-general-extended.md`**, **`queue-jobs.md`** -- `generateTransformsBeforePageLoad` described from source: temporary URL, fallback job and no-cache headers when `false`. The old text claimed `false` causes 404s.

### Fixed

- **`skills/craftcms/references/caching.md`**, **`debugging.md`** -- `{% cache %}` examples that do not parse: `tag('…')` (no such parameter), `for "6 hours"` and `for 3600` (`for` takes a number and a bare unit), and "options can be chained in any order" (the order is fixed). `invalidate-tags --tag=…` does not exist; the tags are `template` and `graphql`. `TemplateCaches::invalidateAllCaches()` and `invalidateCachesByElementId()` do not exist in Craft 5; replaced with `TagDependency::invalidate(…, 'template')` and `Elements::invalidateCachesForElement()`. "The default cache key includes the full URL" corrected to the path without the query string.
- **`skills/craft-plugins/references/image-optimize.md`** -- removed Cloudinary as a transform method (only a third-party filesystem plugin) and the nonexistent `image-optimize/optimize/clear` command. Added `create-asset` and `--queue`. The config example now shows 5.0.8 defaults (`createPlaceholderSilhouettes` is `false`), and the transform-method table names the real classes, packages and settings.

## 1.20.1 -- 2026-10-15

Closes three gaps in the eager-loading reference, each verified against the `craftcms/cms` `5.x` source on 2026-10-15.

### Added

- **`skills/craft-content-modeling/references/relations-and-eager-loading.md`** -- since Craft 5.8.0 (craftcms/cms@895662a1) `Entry::getAuthors()` eager-loads `authors` for every entry in the same query result on first access, so a bare `entry.author` in a loop is one query with or without `.with(['author'])`; the batching stops at the authors, so `author.photo` and author fields still need `.with()`. New "Count-Only Eager Loading" section: a `count: true` eager load is stored apart from eager-loaded elements and is only readable through `getEagerLoadedElementCount()`, because `ElementQuery::count()` consults eager-loaded counts only on an `.eagerly()` query and the cached-result shortcut exists only when the elements were loaded, so `entry.field.count()` after a count-only `.with()` is a `COUNT` per entry. New "Link Fields Cannot Be Eager-Loaded" section: `craft\fields\Link` implements `RelationalFieldInterface` but not `EagerLoadingFieldInterface`, so `Element::eagerLoadingMap()` skips it, `.with(['linkField'])` loads nothing silently, the value stays a `LinkData` with no query to `.eagerly()`, and each `link.element` is its own query memoised per link value; batch the targets by hand or use an Entries/Assets field. Limitation 6, a table annotation and three pitfalls carry the same points.
- **`skills/craft-site/references/element-partials.md`**, **`twig-collections.md`** -- the "native attributes need `.with(['author'])`" guidance now says authors self-batch since 5.8.0 and that `.with()` is for what hangs below them.

## 1.20.0 -- 2026-10-14

Folds in Craft CMS 5.11.5 and 5.11.5.1 (released 2026-10-07 and 2026-10-08) and the plugin releases since the pack's last plugin pass: Formie 3.1.22 to 3.1.47, Feed Me 6.15.0 to 6.16.1, Blitz 5.12.10 to 5.13.4, CKEditor 5.9.0, Knock Knock 3.0.10 to 3.0.13, Navigation 4.0.3 to 4.0.7, Warp 5.0.3 and Vite 5.0.2. Every claim was checked against the tagged source or the fix diff on 2026-10-14. Also scopes the code reviewer's plugin file-organization checks to plugins ([#17](https://github.com/michtio/craftcms-claude-skills/issues/17), thanks **[@john-henry](https://github.com/john-henry)**).

Not folded in: the two 5.11.5 advisories (GHSA-cphx-cx67-jcqj, GHSA-4rg3-m2h8-grqw) are not published yet, so the only guidance is "be on 5.11.5.1"; Craft's `## Unreleased` entries; Hyper 2.3.11 to 2.3.16, Element API 4.3.0, Embedded Assets 5.4.9, Password Policy 5.1.3, Sprig 3.7.3, Typogrify 5.0.3, Timeloop 5.0.0, Imager-X 6.1.1 to 6.1.2 and SEOmatic 5.1.22, whose changes touch nothing the references claim.

### Added

- **`skills/craftcms/references/elements.md`** -- pitfall: a custom nested element with no `canSave()` of its own is authorized only through `Element::canSave()` falling through to the field's `canSaveElement()`. Craft 5.11.5 limited that fallback to draft-capable types for one day, which made every third-party nested element without `hasDrafts()` uneditable (craftcms/cms#19898, reverted in 5.11.5.1). Implement `canSave()` on the element; check the canonical owner too when the type has no drafts, as `Addresses::canSaveElement()` does since 5.11.5.1.
- **`skills/craftcms/references/config-app.md`** -- `DbCache` plus `Connection::cache()` recursed until memory ran out on 5.11.4 (craftcms/cms#19877); 5.11.5 wraps the schema lookup in `noCache()`.
- **`skills/craft-plugins/references/formie.md`** -- redirect URLs resolve strict `{token}` placeholders through `Templates::renderObjectTokens()` since 3.1.42 (the "rendered as an object template" wording was no longer true); notification content renders in verbb/base's explicit Twig sandbox since 3.1.36, with `collect()` gone in 3.1.39 and `EVENT_MODIFY_TWIG_ENVIRONMENT` additive since 3.1.42; File Upload subpaths take `{formName}`, `{formHandle}` and `{siteHandle}` from 3.1.45; the cached-form token refresh raced Craft's asynchronous `csrfInput()` until 3.1.46 and doubled the subdomain under `CRAFT_BASE_CP_URL` until 3.1.37; settings screens require `formie-accessSettings` since 3.1.28; signature image URLs carry an access token since 3.1.44 (`allowLegacySignatureImageUrls`); the 3.1.31 to 3.1.44 advisory run makes 3.1.47 the floor.
- **`skills/craft-plugins/references/feed-me.md`** -- 6.16.0 rejects feed and asset URLs that resolve to private IPs unless the hostname is in `allowedPrivateHosts` (config file only, `*.` wildcard), which catches every DDEV import; config example updated. 6.16.0 and 6.16.1 close one missing-authorization and three SSRF advisories. 6.15.0 removed the "Clear pending job queue" utility and added native Link field mapping.
- **`skills/craft-plugins/references/blitz.md`** -- `CacheOptionsModel::addTags()` (5.12.10+) merges into the page's tags where `tags()` replaces them; `batchInsertSize` (5.12.14+, default 50); dependency tracking is site-aware from 5.13.0, so clear the cache after that update and expect translated content to refresh only its own site's pages; 5.12.16 stops POST requests on pages with cached includes from being processed twice.
- **`skills/craft-plugins/references/ckeditor.md`** -- 5.9.0: in `<img>` image mode a dynamic default upload subpath no longer throws `InvalidSubpathException` on new elements; uploads go to the user's temporary folder and `afterElementSave()` moves them, creating the folder on canonical saves only. CKEditor core moved to 48.5.2; the package-loading pattern verified at 5.8.0 is unchanged.
- **`skills/craft-plugins/references/knock-knock.md`** -- 3.0.11 and 3.0.12 closed eleven access-control, CSRF, open-redirect and resource-exhaustion advisories; 3.0.13 is the floor.
- **`skills/craft-plugins/references/navigation.md`** -- 4.0.4 information-disclosure fix, 4.0.5 legacy `{siteUrl}` token rendering, 4.0.7 menu settings hidden when `allowAdminChanges` is off.
- **`skills/craft-plugins/references/warp.md`** -- sign-in on Craft Cloud errored below 5.0.3 because Cloud's session component is not `craft\web\Session`.
- **`skills/craft-plugins/references/vite.md`** -- Vite 6 and later answer the `checkDevServer` ping with `403`; plugin 5.0.2+ accepts it (nystudio107/craft-vite#103).

### Fixed

- **`agents/craft-code-reviewer.md`** -- the "File organization (PHP plugins)" checks also fired on modules, flagging every module with services as **Important** for lacking a `ServicesTrait`, `PluginTrait` or `extra.class`, none of which a module has. The review workflow now classifies PHP as a plugin (`composer.json` declares `extra.class`) or a module (`modules/*`, bootstrapped from `config/app.php`), the plugin section says it applies to plugins only, and a new "File organization (modules)" section carries the module checks from the pack's own module template: services registered with `setComponents()`, `controllerNamespace` set before `parent::init()`, template roots, translations and aliases registered in `init()`, `Craft::$app->onInit()` for work that needs a booted app, and a long `init()` downgraded to a Suggestion.

## 1.19.0 -- 2026-10-07

Makes every skill's frontmatter conform to the [Agent Skills specification](https://agentskills.io/specification), so spec-strict clients such as PhpStorm can import the pack ([#16](https://github.com/michtio/craftcms-claude-skills/issues/16)).

Also folds in Craft CMS 5.11.2 through 5.11.4 (released 2026-09-17 to 2026-10-01), CKEditor 5.8.0 and the Cloud extension 3.12.0, each claim verified against the tagged source on 2026-10-05, and fixes the six agents, which could not load skills on demand. Craft 6.0.0-alpha.19 and Craft's own `## Unreleased` entries are not folded in.

### Changed

- **All 13 `skills/*/SKILL.md`** -- `description` is now at most 1024 characters, the spec limit. Every description had been written to Claude Code's 1,536-character listing cap (1334 to 1551 characters), which spec-strict clients reject as "description format". Each one is split in two: `description` keeps the scope, and the trigger-phrase list plus the "Do NOT trigger" boundaries move to Claude Code's `when_to_use` field. Claude Code appends `when_to_use` to `description` in the skill listing, so the text Claude sees keeps its original order. A forced-choice routing test across all 13 skills (460 calls per condition, repeated) scored the split within run-to-run noise of the original descriptions (408-409 vs 410-420 of 460). `craft-plugins` (which had no separate trigger list) and `craft-plugin-release` were trimmed by hand; `craft-plugin-release` previously exceeded the 1,536 cap and was truncated in the listing.
- **All six `agents/*.md`** -- every agent's `tools` allowlist now includes `Skill`. Without it a subagent cannot invoke skills, so every "load X when Y" routing line in the agents was inert ([sub-agents docs](https://code.claude.com/docs/en/sub-agents)). Agents with browser-debugging steps also allow `ToolSearch` and `mcp__chrome-devtools`, since a `tools` allowlist excludes MCP tools. Descriptions now say when to delegate; per-agent `effort` and `color`; no hard-coded model versions (the deep reviewer said "Opus 4.8"); prompts revised against Anthropic's Opus 5.5, Opus 5 and Sonnet 5 prompting guides (calmer emphasis, explicit scope, parallel reads, a concrete reporting bar for the reviewer).
- **`agents/craft-code-reviewer.md`** -- preloads only `craftcms` and `craft-php-guidelines`, loading Twig, Garnish, Pest and Cloud skills on demand by diff type (startup context 104k to 64k characters).
- **`agents/craft-feature-builder.md`**, **`craft-debugger.md`**, **`craft-code-reviewer-deep.md`** -- preload `craft-pest`.
- **`skills/craft-plugins/references/ckeditor.md`** -- CKEditor 5.8.0 package loading (toolbar-gated imports, `registerCkeditorPackageBundles()`, namespace imports, late registration); 5.7.0 `<img>` alt text synced from the asset.
- **`project-template/`** -- matches the current generated plugin output again (General and Tools sections, current git-workflow, migrations and testing rules wired in, the unused site-only `templates.md` removed).
- **`bin/release.sh`** -- recomputes the skill, reference-file and agent counts in the setup banner on every release, keeping the box aligned.

### Added

- **`skills/craftcms/references/sessions-and-auth.md`** -- `Users::destroyOtherSessions()` (Craft 5.11.4+) replaces hand-rolled `Table::SESSIONS` deletes; two-step verification setup now ends other sessions; deleting a passkey requires an elevated session.
- **`skills/craftcms/references/events.md`** -- auth methods get the activation session wipe through `Auth::verify()`; Twig extension rule to refuse risky functions in string/object templates via `View::getIsRenderingStringTemplate()` (5.11.4+).
- **`skills/craft-content-modeling/references/object-templates.md`** -- pitfall: `create()` throws in title/URI/subpath formats from 5.11.4.
- **`skills/craftcms/references/email.md`**, **`config-general.md`** -- sandboxed `attribute()` enforced from 5.11.4; `config/twig-sandbox.php` merges over core defaults.
- **`skills/craftcms/references/element-index.md`** -- `'restricted-modal'` source context (5.11.2+); narrow it like `'index'` in `defineSources()`.
- **`skills/craft-cloud/references/limitations.md`** -- extension-level `resourceBaseUrl` / `CRAFT_CLOUD_RESOURCE_BASE_URL` (`craftcms/cloud` 3.12.0+).
- **`evals/`** -- `measure_tokens.py` reports the always-loaded listing cost (4,364 tokens across 13 skills) separately from on-demand content, per-agent preload cost, load scenarios for the five skills added since May, and `--compare` against an older snapshot (`snapshot-2026-10-05.json`: 251,863 to 470,781 tokens since May). Trigger sets for all 13 skills now live in `evals/trigger-sets/`, plus `route.py` (forced-choice routing A/B across all skills, isolated from the installed plugin) and `trigger_check.py`, documented in `evals/README.md`.
- **`docs/contributing.md`** -- skill frontmatter limits, the validator, the release flow and the token-budget check.
- **`bin/validate-skills.sh`** -- validates every SKILL.md frontmatter: strict YAML parse, known keys only, name format, `description` at most 1024 characters, `description` + `when_to_use` at most 1,536 characters. `bin/release.sh` runs it before bumping anything, and the new `skills-validation` workflow runs it on every push and pull request that touches a SKILL.md.

### Fixed

- **README.md**, **`docs/getting-started.md`** -- the install command used `craftcms-claude-skills@michtio/craftcms-claude-skills`; the part after `@` is the marketplace name, so it is `craftcms-claude-skills@craftcms-claude-skills`.
- **`agents/craft-feature-builder.md`**, **plugin templates**, **`project-template/`**, **`skills/craftcms/references/architecture.md`** -- plugin Pest suites run with `ddev exec --dir /var/www/html/vendor/{vendor}/{plugin}`. `ddev exec vendor/bin/pest` and `ddev craft pest/test` from a host project root never load the plugin's `phpunit.xml.dist` `<env>` pins, so Craft boots against the development database.
- **`agents/craft-feature-builder.md`**, **`craft-site-builder.md`** -- the mandatory todo list now works in background runs (`TodoWrite` alongside the Task tools, which background subagents drop).
- **`agents/craft-planner.md`** -- no longer told to write a plan file it has no tool for; it returns the plan.
- **`skills/craft-plugins/references/ckeditor.md`** -- custom-plugin registration cited a non-existent `CkeditorConfig::registerPackageAsset()` and called `Plugin::registerCkeditorPackage()` legacy; it is the current API (with `$pluginNames`/`$toolbarItems`).
- **`skills/craftcms/references/sessions-and-auth.md`** -- password-change invalidation spares the current token only when the saved user is the logged-in user.
- **`skills/craftcms/references/config-app.md`**, **`caching.md`** -- default cache is `FileCache`, not `DbCache`; added `craft\cache\DbCache` + `setup/db-cache-table`.
- **`skills/craft-cloud/`** -- source links pointed at `craftcms/cloud-extension-yii2/blob/main/...`, which now return 404: the repo is `craftcms/cloud` and its default branch is `3.x`. Links updated; the dated "last verified against" notes keep the name used at the time.
- **Setup banner**, **`docs/getting-started.md`**, **`docs/skills-overview.md`**, **manifests**, **`reference/CLAUDE.md`** -- stale counts (11 skills / 105 references in the banner, per-skill reference counts, 23 plugin references, five agents).

## 1.18.1 -- 2026-10-05

Fixes the `craft-twig-guidelines` frontmatter, which failed to parse as YAML ([#16](https://github.com/michtio/craftcms-claude-skills/issues/16)).

### Fixed

- **`skills/craft-twig-guidelines/SKILL.md`** -- the description contained `\uXXXX` inside a double-quoted YAML string, which strict parsers read as an invalid unicode escape. Claude Code fell back to the skill's first heading as its description, so the trigger text never reached the skill listing, and stricter clients (PhpStorm) rejected the skill as "invalid frontmatter". Escaped as `\\uXXXX`. Present since 1.8.0.

## 1.18.0 -- 2026-09-14

Folds in Craft CMS 5.10.13 through 5.11.1 (released 2026-08-04 to 2026-09-02). The pack was last verified against 5.10.12; every claim below was checked against the `craftcms/cms` `5.x` source and the linked PRs/issues on 2026-09-14. Security-only entries (the RCE, authorization-bypass, and information-disclosure advisories in 5.10.13, 5.10.14, and 5.11.0) carry no skill impact beyond "be on 5.11.1"; nothing in the `Unreleased` section of Craft's changelog has shipped yet, so it is not folded in.

### Added

- **`skills/craftcms/references/graphql.md`** -- new "Craft 5.11 Additions" section: user-data fields (`author`, `authorId`, `authors`, `authorIds`, `draftCreator`, `revisionCreator`, `uploader`, `uploaderId`) are now absent from any schema without the **Query for users** scope (`usergroups.everyone`), so a 5.10-era front-end query fails validation after the upgrade; `Gql::canQueryAllUsers()` for custom types exposing user data; cached GraphQL responses now register cache tags and expiry (5.11.0 fix). Pitfall bullet and an annotation on the `author { … }` consumer example.
- **`skills/craft-site/references/headless.md`** -- the same "Query for users" gate from the front-end side: pitfall bullet plus a note in Authentication and Schema Resolution that scopes decide which fields *exist*, not just which return data.
- **`skills/craftcms/references/config-app.md`** -- new Database Session subsection: `ddev craft setup/php-session-table` (the `phpsessions` table is not created on install), the `app.web.php` closure using `craft\web\DbSession` (5.11.0+, `yii\web\DbSession` before) with `sessionTable => Table::PHPSESSIONS`, and why the Craft class exists (the "headers already sent" guard `craft\web\Session` has, craftcms/cms#19139). Pitfall bullet added.
- **`skills/craft-twig-guidelines/SKILL.md`** -- `url(absoluteUrl, false)` (Craft 5.11+) strips every query param for canonical/share/clear-filter links; PHP equivalents `UrlHelper::url($url, false)`, `removeParams()`, `removeAllParams()`; pre-5.11 fallback.
- **`skills/craft-php-guidelines/SKILL.md`** -- `App::parseEnv()` resolution rule (whole-string `$VAR` or slash-delimited segment only) and the 5.11.0 behaviour change: a `$` inside free text is now left intact where 5.0–5.10 stripped the unresolved token (craftcms/cms#19522). `Config::doesEnvVarExist()` (5.11.0+) for "declared in `.env`" checks, distinguished from `App::env()`.
- **`skills/craft-content-modeling/references/infrastructure.md`** -- asset alt text now honours `altTranslationMethod` from the first save (5.11.0; previously the first value propagated to every site), the `assets.alt` → `assets_sites.alt` backfill migration, and the rule to read alt through the element because the global column is ignored and removed in Craft 6 (craftcms/cms#19067).
- **`skills/craft-content-modeling/references/field-types.md`** -- `LinkData` serialisation keys since 5.11.0 (`type`, `value`, `url`, `label`, `filename`, `link`, `attributes`, `defaultLabel`, `elementType`, `elementId`, `elementSiteId`, `elementTitle`) versus the sparse 5.3–5.10 array; per-usage entry type handle overrides now drive element partial lookup (5.10.14+).
- **`skills/craft-plugins/references/element-api.md`** -- pitfall: return Link field values through explicit getters so the payload shape doesn't change with the Craft minor.
- **`skills/craftcms/references/elements.md`** -- pitfall: reordering nested elements by saving each sibling; `Elements::reorderNestedElements()` (5.11.0) renumbers `elements_owners.sortOrder` directly and invalidates the owner's caches, with authorization left to the caller (craftcms/cms#19321).
- **`skills/craftcms/references/config-general.md`** -- Craft 5.11.0 answers `.well-known/passkey-endpoints` with `{}`; nothing to configure.
- **`skills/craftcms/SKILL.md`** -- two task-example routes: database-backed PHP sessions, and GraphQL author/uploader fields missing after a 5.11 upgrade.

### Changed

- **`skills/craft-site/references/element-partials.md`** -- Template Lookup Path rewritten as the three-candidate list core actually builds (`partialTemplatePathCandidates()`, lowest priority number wins): overridden entry type handle (priority 1, 5.10.14+, craftcms/cms#18968), original entry type handle (priority 2), generic `_partials/{refHandle}.twig` (priority 10). Notes that `Element::EVENT_RENDER` (5.8.0+) can add or reorder candidates. Pitfall bullet for the pre-5.10.14 behaviour.

### Fixed

- **`skills/craftcms/references/config-app.md`** -- the Session Component section claimed Craft "uses database-backed sessions by default". It doesn't: `craft\web\Session` sits on PHP's native handler (files, per server), and `sessions-and-auth.md` already said so. Heading and paragraph corrected.
- **`skills/craftcms/references/sessions-and-auth.md`** -- Database row of the PHP-session backend table now names the class per Craft version and how the table gets created.
- **`README.md`** -- "latest minor (currently 5.10)" → 5.11.

## 1.17.0 -- 2026-09-02

Folds the 2026-09-02 Craft Cloud docs gap scan into the craft-cloud skill: the official docs now span 35 pages, and this release covers the developer-relevant material the skill was missing — headless apps and request signing chief among it. Every claim verified against `craftcms/docs@main` (fetched 2026-09-02).

### Added

- **`skills/craft-cloud/references/headless.md`** — new reference (the skill's 13th): consuming a Cloud environment from automated clients. Cloud's bot detection deprioritizes SSG builds and ISR revalidation, so unsigned GraphQL traffic gets `429`/`503`; the fix is RFC 9421 HTTP Message Signatures (HMAC-SHA256 with the environment's `$CRAFT_CLOUD_SIGNING_KEY`, five-minute validity, exact-URL match on `@target-uri`, gateway validation that falls back silently to normal bot rules on failure) plus the docs' retry contract (`Retry-After`-aware exponential backoff with jitter, bounded deadline, read-only queries only, throw on exhaustion so stale-while-revalidate keeps the last good result). Includes the Node.js signing helper, signing from Craft via `craft\cloud\Module::getInstance()->getRequestSigner()`, and Next.js/Nuxt/Astro integration notes (narrow cache tags, server-route signing since ofetch's retry is insufficient, fail-the-build semantics on prerender).
- **`skills/craft-cloud/references/deploy-pipeline.md`** — Artifact URLs section: `cloud.artifactUrl()` and the `@artifactBaseUrl` alias (falling back to `@web` off-Cloud), the `builds/current/artifacts` hot-link URL, why filename cache-busting is unnecessary (every build publishes to a unique URL) and how to repoint manifest workflows at the CDN (`Helper::artifactUrl()`; Twigpack caches, Asset Rev only memoizes per request), `svg()` fetching build-generated files from the CDN per call, white-label CDN rewrites, and the trap that a non-webroot `artifact-path` unpublishes the webroot. Also added: private Composer packages via Settings → Composer Auth (write-only, decrypted only in the build pipeline; GitHub/GitLab/Bitbucket token, HTTP Basic/Bearer), and the rule that Console env-var changes require a deployment to take effect.
- **`skills/craft-cloud/references/limitations.md`** — new Environments section (non-production environments get an auto-injected `robots.txt` `Disallow: /`; non-prod functions sleep after ~15 min idle with a 1–2 s first-request delay; one shared asset bucket keyed by environment UUID; environment deletion is total and unrecoverable, with the create-new-then-repoint cutover pattern) and new Inert settings and response quirks section (duplicate response headers flattened comma-separated, `resourceBasePath`/`resourceBaseUrl` inert, `php-version` must be major.minor, Node 16+). Runtime caps table extended: response headers over 16,000 bytes may be dropped; the 6MB response cap applies to front-end asset uploads unless direct-to-bucket; single backups capped at 200GB; the Migrate phase sits outside the build cap but inside the command cap. Plan quotas: one custom domain included, extra root domains $20/month prorated; edge-served responses don't count toward bandwidth.
- **`skills/craft-cloud/references/caching-and-edge.md`** — the default ignored tracking params (utm_\*, gclid/gclsrc/dclid/wbraid/gbraid, fbclid + fb_\*, msclkid, hsa_\*, mc_\*, and more) and the trap that a custom `query-string` rule **replaces** that list rather than extending it; cache-key params are alphabetized; cache duration is bounded by element Expiry Dates but nothing invalidates for future Post Dates; the flash-guard pattern (`?success=` flag via `redirectInput()` so form pages stay cacheable); the Commerce caveat that `craft.commerce.carts.cart` in the site header makes the whole site uncacheable.
- **`skills/craft-cloud/references/assets-and-transforms.md`** — all environments share one asset bucket, separated only by per-environment UUID directories.
- **`skills/craft-cloud/SKILL.md`** — headless row in the orientation table; `mutex` added to the extension-owned components (per compatibility.md); four new cross-cutting pitfalls (unsigned automated traffic, non-prod robots.txt/function sleep, env-var changes need a redeploy); five new task-example routes; description triggers for `request signing (RFC 9421)`, `CRAFT_CLOUD_SIGNING_KEY`, `headless 429/503`, `cloud.artifactUrl()`, `@artifactBaseUrl` (description re-measured at 1,529 chars, inside the ~1,536 routing window).

### Fixed

- **`skills/craft-cloud/references/database.md`** — "Retention period is not stated in the docs" was stale: backups (automated nightly on production, manual on any environment) are retained for **30 days**, restorable anywhere via `php craft db/restore` (Craft 4.10+). Added the backups fine print: 200GB single-backup cap, backups don't count against storage, deleted with their environment, and Console backups are explicitly not part of Cloud's durability architecture.
- **`skills/craft-cloud/references/config-file.md`** — the `artifact-path` row pitched it as "useful for excluding node_modules"; the docs warn the opposite — a non-webroot `artifact-path` stops webroot files from being published at all. Row rewritten with the caution.
- **`skills/craft-cloud/references/caching-and-edge.md`** — the ESI "When to use" list still recommended per-user content (account name, cart badge), contradicting the 1.16.1-corrected constraints row that explains why ESI fragments can't be per-user. Rewritten to the docs' canonical example (a CSRF-bearing newsletter form in a cacheable footer) with the Ajax alternative.
- **`README.md` / `docs/skills-overview.md`** — craft-cloud reference count 12 → 13, totals 117 → 118, section summaries updated.

## 1.16.1 -- 2026-09-02

Corrects three wrong claims in the craft-cloud edge-caching references, each verified against the current official docs and a live production Craft Cloud deployment (2026-08-20).

### Fixed

- **`skills/craft-cloud/references/caching-and-edge.md` / `references/config-file.md`** — the cache-rules structure is a **nested `cache:` → `rules:`** key in `craft-cloud.yaml`, not the flat `cache.rules:` this reference previously showed, and the cookie-vary key is **`cookies:`**, not `session:`. Both mistakes fail silently (malformed rules are ignored; you get default caching with no error), which is exactly why the wrong shapes survived. All YAML examples rewritten to the correct shape.
- **`skills/craft-cloud/references/caching-and-edge.md`** — removed the false claim that Cloud auto-bypasses the static cache for requests carrying an authenticated session cookie. Empirically a logged-in request to a warmed URL returns `cf-cache-status: HIT` and is served the cached guest copy. New "Automatic bypass — and the store-vs-serve trap" section separates what no-cache headers actually do (prevent a response from being *stored*/leaked) from what they cannot do (stop the edge *serving* an already-stored guest copy), and a new "Serving fresh HTML to logged-in users" section documents the fix: vary the cache key on the session cookie via `cookies: [CraftSessionId]`. The ESI cookie-forwarding row now explains why ESI is the wrong tool for `currentUser`-gated fragments (the signed subrequest's cache key has no notion of who is asking, and `EsiController` strips the default no-cache headers).
- **`skills/craft-cloud/SKILL.md`** — new cross-cutting pitfall for the logged-in-users-served-the-guest-copy trap, routing to the corrected reference.

## 1.16.0 -- 2026-09-02

Rewrites the Imager X reference, contributed by the plugin's author André Elvan (#14). Every claim in the file is now checked against plugin source, and every Twig example was rendered against a real Craft 5 + Imager X 6.1 install before submission.

### Changed

- **`skills/craft-plugins/references/imager-x.md`** — rewritten (199 → 374 lines). Corrects twelve factually wrong claims from the previous version: the nonexistent `imager-x/clear` command (real: `clear-caches/all`, `/transforms-cache`, `/runtime-cache`) and `generate --dry-run` flag; the inert `'optimizeType' => 'none'` override (only `'job'` and `'runtime'` are valid); `svgo` listed as an optimizer; the nonexistent `cloudflareConfig`/`awsConfig` settings and wrong `cloudflare`/`aws` transformer handles (real: `cloudflareimages`, `awsserverless`); `quality` silently remapped to `jpegQuality` and dropped for WebP/AVIF/JXL; the wrong multi-site mechanism (`imagerUrl` is the localizable setting, not `imgixConfig`); two 404 documentation URLs; and the price (Lite $49 / Pro $99, not a flat $99). Adds the features the old file omitted: quick syntax (`[400, 1600, 16/9]`) and its auto-filling, the Power Pack (`ppimg`/`pppicture`), automatic generation via `config/imager-x-generate.php`, the full transformer table with Pro/companion-plugin requirements, `|srcset` as a filter, `hasNamedTransform()`, nested named transforms, `generateFlags`, and the colour/contrast helpers. Product name corrected to Imager X (no hyphen) and "driver" to "transformer" throughout.
- **`skills/craft-plugins/SKILL.md`** — refreshed the `imager-x.md` routing-table scope column and extended the description trigger terms with `quick syntax`, `named transforms`, `Power Pack`, `pppicture`, `ppimg` (#14). The description is then trimmed back inside the ~1,536-character routing window (1,597 → 1,496) by dropping a routing-prose sentence with no distinctive trigger keywords — past the window the tail goes inert, and the tail is the "Do NOT trigger" guard.

## 1.15.0 -- 2026-08-12

Adds Warp (`craftpulse/craft-warp` 5.0.2, passwordless front-end member auth) as the pack's 24th plugin reference, with routing so passwordless intent surfaces it even when no plugin is named. All claims distilled from the plugin's own docs and verified against its source; released state confirmed on `repo.packagist.org/p2`.

### Added

- **`skills/craft-plugins/references/warp.md`** — new reference: magic-link and one-time-code sign-in, passkeys/WebAuthn, passwordless registration, and session/device management via the `craft.warp` variable and four fluent render builders. Leads with the pitfalls that cost real time: hand-built verify URLs must use **`mlToken`** (Craft reserves `token` and 400s it before Warp's controller is reached), `warp/auth/verify-code` reads a plain **`returnUrl`** and ignores `redirectInput()` (deliberate asymmetry with `warp/auth/request`), builders must terminate in `.render()` (bare `{{ ... }}` Twig-escapes via `__toString()`), enumeration-safe response copy, `digits` sizes the input while the server issues `otpDigits`-length codes, tri-state `session.isNewLocation` (`is same as(true)`), nullable session `uid`, Tailwind-preflight border resets vs the `@layer warp` baseline, and the 403 `reauthRequired` branch on the recent-auth-gated passkey routes. Also covers the attribute rules (class accumulation + `resetClass`, key-by-key `data` merge), the ten action routes with their conventions and rate limits, single-site `returnUrl` validation, the documented DOM contracts for hand-written markup, env-aware numeric settings read through typed getters, kebab-case permissions, and the fixed retention windows.
- **`skills/craft-project-setup/SKILL.md`** — sites with a front-end member area now get a passwordless question in Step 2: detect `craftpulse/craft-warp` first (never ask about what's installed); otherwise ask "Should members sign in passwordless — magic links, email codes, passkeys — instead of passwords?" On yes, suggest Warp and write `Auth: passwordless via Warp (proposed)` into the generated CLAUDE.md for the planner — suggest only, never `composer require` without approval. On no, record password-based auth and route at `craft-site`'s `auth-flows.md`.

### Changed

- **`skills/craft-plugins/SKILL.md`** — Warp routing row; the description now also triggers on passwordless/magic-link intent with no plugin named. Trimmed description verbosity elsewhere to stay inside the ~1,536-char routing window.
- **`skills/craft-site/references/auth-flows.md`** — header note: this file is password-based auth against core controllers; passwordless member areas route to `warp.md`, which replaces these login/registration forms and carries Warp-specific variants of this file's enumeration and `redirectInput()` pitfalls.
- **`README.md` / `docs/skills-overview.md`** — 24 plugin references; corrected three stale per-skill reference counts (craft-php-guidelines 6, craft-content-modeling 7, craft-site 19) and the total (117).

## 1.14.0 -- 2026-08-08

Folds in the addendum batch from the 2026-08-07 remediation session (sections L to R of the skills-update prompt). Every claim citing Craft core, Yii, or craft-pest-core was re-verified against a current vendor tree before landing (`craftcms/cms` 5.10.12, `markhuot/craft-pest-core` 3.2.2, `yiisoft/yii2` `MysqlMutex`).

### Added

- **`skills/craft-pest/references/isolation.md`** — the invisible half of test isolation: forcing the database name is **not sufficient** on a shared MySQL server. Craft's project-config lock is `App::dbMutexConfig()` → `MysqlMutex` with `keyPrefix = getEnvId()` (`App.php:1141`), and MySQL `GET_LOCK` names are **server-scoped, not database-scoped** — so every unpinned suite shares the env id `CraftCMS--production` (craft-pest's bootstrap `define`s it) and deadlocks on the same lock names even from separate, exclusively-owned databases (`BusyResourceException`, `1213 Deadlock`, `1412 Table definition has changed`). Fix: pin `CRAFT_ENVIRONMENT` uniquely per plugin in `phpunit.xml.dist` — never `CRAFT_APP_ID`, which only exists in the craftcms/craft starter's `config/app.php` and is inert in a plugin repo. Includes the held-lock controlled experiment for verifying which pin takes, and why pinning is safe (`getEnvId()` has exactly three process-local readers).
- **`skills/craft-plugin-release/SKILL.md`** — three new areas. Shared-library releases: dependency-first ordering (release the library, verify p2, then the consumer), the additive-minor hazard (a caret constraint admits new library code before the consumer's migration exists; a best-effort `catch (Throwable)` around bookkeeping writes turns the schema mismatch into invisible data loss on every request), release notes must say when a consumer migration is required, and library-shipped Yii modules having **no CLI migration track** (`--track=module:` throws `Invalid migration track`; consumers must call the module's `getMigrator()->up()` from their own dated migration and bump `schemaVersion`, verified at `MigrateController.php:467`). Release-artifact verification: `gh release create --notes-file <empty>` creates a blank body and exits 0 (verify with `gh release view <tag> --json body -q '.body' | wc -c`), single-regex changelog extraction instead of chained `sed`, and Craft's Store-triggered `create-release.yml` creating the release itself (`422 already_exists` if hand-created first; `allowUpdates: true` makes either order safe; the dispatch only fires post-listing).
- **`skills/craft-plugin-release/references/history-rewrites.md`** — new reference: `git filter-repo` purges on published plugin repos. Blob-level sweeps across all history (path-scoped purges have now missed content twice), the `already_ran` interactive prompt becoming an `EOFError` under a non-tty, the post-rewrite `_compute_metadata` `AssertionError` firing **after** the rewrite succeeded (check refs before concluding no-op), `--refs` + `--partial` scoping (tags are refs too), and tip-tree-hash comparison as the shipped-content-unchanged proof.
- **`skills/craftcms/references/identity-protocols.md`** — new reference: protocol domain knowledge for SSO/provisioning plugin features, all vendor-verified. Back-channel vs front-channel logout (back-channel needs a stored `sid` → local-session mapping or it's a no-op), never deriving the signing-alg allowlist from `id_token_signing_alg_values_supported` (a live Keycloak advertises `HS256` there — deriving reopens the HMAC downgrade), a single global issuer not being a tenancy boundary (Google's issuer serves personal accounts; only `hd` bounds an org, so generic-OIDC + JIT provisioning is open registration), SCIM `active: false` being a routine directory event rather than a termination (map to suspend, never delete), RFC 7644 §3.5.2 requiring in-order atomic PATCH application (type-bucketing breaks the RFC's own remove-then-add example), and documenting vendor-vs-RFC deviations at the accommodation site.
- **`skills/craftcms/references/migrations.md`** — modules and library-shipped modules have no CLI migration track (with the consumer-side dated-migration pattern), and a new rule: never call `ProjectConfig::flush()` inside a migration — `saveModifiedConfigData()` releases the shared project-config mutex the surrounding process still believes it holds (`ProjectConfig.php:873`), desyncing lock state for the rest of the process, and automatic YAML writing rewrites the developer's VCS-tracked `config/project/` files. Coerce bad stored values at read time instead.
- **`skills/craftcms/references/field-types-custom.md`** — what `settingsAttributes()` actually includes: every public non-static property whose **declaring class is not abstract**, so concrete-subclass properties need no override, abstract bases are the only legitimate reason for an explicit list, and redeclaring an inherited property to change its default duplicates the name in the merged array (`array_unique()` is the conservative fix; removing the redeclaration would silently change the default).
- **`skills/craftcms/references/elements.md`** — `getStatus()` is a display priority, not a state model: `User::getStatus()` reports `SUSPENDED` before the `active` flag is consulted, so a suspended-and-deactivated account (reachable by suspending an already-deactivated user) hides `INACTIVE`, and a restore-access flow branching on `getStatus()` unsuspends, stops, and leaves the account locked out. Read the underlying flags when multiple states matter.
- **`skills/craft-pest/references/patterns.md`** — two named practices: **a test can encode the bug** (replacing a test that pinned the defect is the fix being pinned, but must be called out explicitly in review or it reads as a regression signal), and **prove a fix or guard is not vacuous by breaking it** (revert the fix and watch the test fail; swap the calls and watch the ordering test fail; force the guard's bad condition and check the exit status — then report that the step was done).
- **`skills/craft-pest/references/ci.md`** — sweep **all** workflow files for `composer test` / `vendor/bin/pest` before asserting anything about a suite's CI status; a second, forgotten Pest job can hide in `code-analysis.yaml` beside the obvious one in `tests.yaml`.
- **`skills/craft-twig-guidelines/SKILL.md`** — pitfall: Twig has no `instanceof`, so controller-side `match (true)` class scoping silently drifts from the template's approximation; branch on a capability (`hasProperty`/`hasMethod`) or pass an explicit discriminator.
- **`skills/craftcms/references/config-app.md`** — the mail transport *type* is not env-parseable: `App::mailerConfig()` passes `$settings->transportType` (the raw class name from project config) into `createTransportAdapter()` with no `parseEnv()` (`App.php:1116`), while the settings *inside* an adapter are env-parseable (`Smtp.php:151`) — so every neighbouring Settings → Email field accepts `$VAR` and the transport dropdown looks like it should too. Project config syncing the CP choice across environments closes the other escape. The existing `app.php` conditional-override section now states this as the *reason* it is the only per-environment mechanism, plus an opt-in-flag refinement (`devMode && App::env('FORCE_MAILPIT_IN_DEV')`) so a shared `app.php` doesn't force-hijack every developer's outbound mail. New pitfall line cross-references the section.

### Fixed

- **`skills/craft-pest/references/isolation.md`** — the fail-closed database guard added in 1.13.0 used `exit(1)`, which **fails open under Pest**: Pest's shutdown handling decides the process status, so the refusal printed and the shell got `0` — green CI on the exact run the guard exists for. The guard now throws a `RuntimeException` (PHPUnit reports "Error in bootstrap script" and exits non-zero), with the break-it-and-check-`$?` proof step.

### Changed

- **`skills/craft-pest/SKILL.md`** — isolation checklist gained the `CRAFT_ENVIRONMENT` pin and throw-not-exit guard rows; trigger description now carries `CRAFT_ENVIRONMENT`, `BusyResourceException`, `GET_LOCK`, and 'two suites deadlock'.
- **`skills/craft-plugin-release/SKILL.md`** — release verification checklist now includes dependency-first ordering and the non-empty-body check; trigger description covers shared-library ordering, `Invalid migration track`, blank bodies, `422 already_exists`, and filter-repo purges.
- **`skills/craftcms/SKILL.md`** — task-routing lines for the module track, `ProjectConfig::flush()`, `getStatus()` co-existing states, `settingsAttributes()`, and the identity-protocols reference.

Deliberately left out: CraftPulse-specific mechanics (session-fixation specifics of any one plugin's SSO implementation, estate branch names) stay in the private `craftpulse-*` skills per the standing constraint; the identity material was kept to vendor-verifiable protocol facts.

## 1.13.1 -- 2026-08-05

Patch: environment access convention in `craft-php-guidelines`.

### Added

- **`skills/craft-php-guidelines/SKILL.md`** — new **Environment Access** section (between Date Handling and Database Conventions): `craft\helpers\App::env('VAR')`, never `getenv()`, in plugin code and in every published config example (`getenv()` is not thread-safe, returns `string|false`, and misses values only present in `$_SERVER`; `App::env()` reads secrets → `$_SERVER` → `getenv()` and normalizes `'true'`/`'false'` to booleans — verified against `craft\helpers\App::env()` in `craftcms/cms` 5.x). Config examples carry the `use craft\helpers\App;` line. `App::parseEnv()` when a stored value may be a `$VAR` reference or alias (settings-model getters). Trigger description now carries `App::env() never getenv()` and `App::parseEnv() for $VAR settings`.

Found in the wild: a documentation agent wrote `getenv()` into a published config example. This is Craft's own documented convention, not a house rule, which is why it lands in the shared pack.

## 1.13.0 -- 2026-08-04

Folds in a batch of release-engineering and remediation learnings (2026-08-03/04), plus the remaining unpromoted items from two per-project skill-gap registers. Every claim citing Craft core, Blitz, or Formie was re-verified against a current vendor tree before landing (`craftcms/cms` 5.x, `putyourlightson/craft-blitz` 5.12.9, `verbb/formie` 3.1.21, `yiisoft/yii2` console controller source).

### Added

- **`skills/craft-plugin-release/`** — new skill (the 13th): plugin release mechanics. Git tags, Packagist, and GitHub release objects drift independently while every observable signal reports success. Covers the `composer.json` `version` key (bump in the changelog-dating commit, verify via `git show <tag>:composer.json`, and the honest bump-or-omit trade-off — omitting kills the drift risk but a version-less path repo publishes `dev-<branch>`, which fails every `version_compare()` peer check), Packagist verification at `repo.packagist.org/p2/<name>.json` (never the staler `packagist.org/packages/` endpoint), the silent "Skipped tag … does not match version" failure behind a `202 Accepted` webhook, the tag recreation risk model (unserved tags safe to recreate; served tags never), `gh api PATCH` with only `body` wiping `tag_name` to `untagged-<hash>` (use `gh release edit`), `releases/latest` 404ing when everything is a prerelease, drafts minting their tag from `target_commitish`'s tip at publish time, and two-way `origin...origin` comparison before branch promotion. Plus `references/path-repositories.md`: canonical-repository semantics (Packagist versions dropped from the pool — hard failure, never a fallback), no `exclude` on wildcard entries, `extra.branch-alias` on the major line for every checkoutable branch, and duplicate package names across directories masking unsatisfiable constraints.
- **`skills/craftcms/references/cp.md`** — Settings Pages: the config-file override pattern. A field overridden by `config/<handle>.php` must stay **editable and warn** (Blitz's `configWarning`/`configFieldWarning` macro pair + one `warning:` clause per field, verified at `SettingsController.php:113`, `_macros.twig:10/:14`, `_settings.twig:90` in Blitz 5.12.9) — Craft does not surface the override automatically, and a disabled field is the wrong fix. Also: the Read-only notice section now uses core's `readOnlyNotice()` / `contentNotice` helpers instead of a hand-rolled blockquote, and `elementSelectField` documents that a cleared selection posts `''` (the macro's leading `hiddenInput`) while API clients can post an empty array — with the `reset($x) ?: null` normalization guard.
- **`skills/craftcms/references/architecture.md`** — Front-End Output From Plugins grew three pieces: render-builder attribute rules (merge `class` lists, never `array_merge`-replace; `resetClass: true` escape; guard the `data-` hooks your own JS reads; a real option allowlist instead of `method_exists()`, which accepts `render` as an "option" and dies with `ArgumentCountError`); plugin-registered CSS loading after the site's stylesheet (`EventTagAdder` inserts `head()` right before `</head>`, so site rules lose on source order at equal specificity — escape via `@layer` for cosmetic rules only, behaviour rules stay unlayered for non-supporting browsers, plus a `renderCss: false` suppression switch with Formie's three-tier design as the reference); and the JS-to-markup contract as public API (PHP resolves hooks into `data-` attributes, JS keeps literals as `||` fallbacks, docs state "what your template must provide"). Also: site deletion is a soft delete (`SoftDeleteTrait` on the Site record; FK CASCADE fires only when `Gc` hard-deletes, `Gc.php:171-173`) — plugins wanting immediate cleanup listen to `EVENT_AFTER_DELETE_SITE`.
- **`skills/craftcms/references/quality.md`** — Generated Artifacts Must Not Read Runtime Registries: generators emitting committed/published artifacts (docs, schemas, types, fixtures) must not read edition-gated registries (generator-only accessor, runtime validation untouched) or registries that accumulate install state (`getBundled()` captured before `EVENT_REGISTER_*` fires, so user-authored elements and third-party registrations can't leak into published output), and should state the resolved vendor version they were generated against.
- **`skills/craftcms/references/caching.md`** — the Yii cache `get()` `false`-vs-miss collision: string sentinels or `getOrSet()`/`exists()` for bool-domain values, with wrong/right examples.
- **`skills/craftcms/references/migrations.md`** — schema-change discipline now covers both drift directions: fresh installs run `Install.php` and mark every dated migration applied **without running it**, so a dated-only change silently never happens on new installs.
- **`skills/craftcms/references/debugging.md`** — syslog-over-TLS framing: RFC 5425 octet counting (`MSG-LEN SP SYSLOG-MSG`), and why newline framing (RFC 6587) appears to work against rsyslog's `imtcp` but fails strict receivers.
- **`skills/craft-pest/references/isolation.md`** — fail-closed database guard in `tests/bootstrap.php` (assert the *resolved* `App::env('CRAFT_DB_DATABASE')` and `exit(1)` on mismatch — one real suite had been writing to a live install and running `migrate/up` through the tool under test), and the `--filter`-subset `cookieValidationKey` harness artefact with its scoped `enableCookieValidation = false` workaround.
- **`skills/craft-pest/references/patterns.md`** — Pin behaviour before refactoring (76 pin tests on a 1,900-line controller caught a two-column-spanning search haystack, `filters[x] = ''` meaning "no filter", and null branches reachable only via soft-deleted users with `SET NULL` FKs), and the `uses()` first-match-wins registration order with the most-specific-first / no-catch-all pattern for `TestCaseAlreadyInUse`.
- **`skills/craft-pest/references/craft-state.md`** — CP-surface controller tests under a console bootstrap: the three orthogonal pins (User `idParam`, Request CP flag + host info, `assetManager.basePath`).
- **`skills/craft-php-guidelines/SKILL.md`** — console help specifics: `parseDocCommentSummary()` returns docblock line 2 *physically* (wrapped sentences truncate mid-phrase), scaffolded `* Class FooController` prints verbatim as the `craft help` summary, and `getHelpSummary()`/`getHelp()` overrides turn the docblock into dead code that disagrees with what prints. Also extends the no-dash copy rule to console command output.
- **`skills/craft-php-guidelines/references/tooling.md`** — `suggest` is prose, not a dependency (no resolution edge), and a pointer to the new skill's path-repository semantics.

### Changed

- **`skills/craftcms/SKILL.md`**, **`skills/craft-pest/SKILL.md`**, **`skills/craft-site/SKILL.md`** — routing rows and trigger descriptions for all of the above.
- **`skills/craft-site/references/third-party-integration.md`** — the integrator-side view: Plugin CSS Loads After Yours (check for a suppression switch first; unlayered beats layered; otherwise win on specificity) and Hand-Written Templates for Plugin Widgets (reproduce the plugin JS's DOM hooks or the widget renders fine and never enhances).
- **`skills/craft-site/references/example-templates.md`** — progressive-enhancement section notes the markup contract consequence for integrator-rewritten bundle pages.
- **`.claude-plugin/plugin.json`**, **`.claude-plugin/marketplace.json`**, **`README.md`**, **`docs/skills-overview.md`** — register the new skill; counts now 13 skills / 111 reference files.

## 1.12.4 -- 2026-07-29

Patch: trims the last two `description` fields that exceeded Claude Code's ~1,536-character routing window, so **every one of the 12 skills now fits**. Descriptions only — two lines changed, no body content touched.

Same exercise as 1.9.2, which trimmed the six largest descriptions but left these two: `craft-garnish` (1,731) and `ddev` (1,635) had grown past the window in later releases, leaving their tails inert. Both were rewritten denser by collapsing the `Covers:` prose that duplicated the `Triggers on:` list, and a token-coverage check confirmed no distinctive trigger keyword was dropped (the one that initially was — the standalone `ARIA` — was restored, since "add ARIA attributes to a custom modal" is a task example in that skill).

**Verified by measurement, not assumption**, since this edits triggering-critical text. Each borderline query was run three times against the old and new descriptions:

- **`craft-garnish` improved.** "Add drag-to-reorder to a custom field type's input JS…" fired **1/3** on the old over-budget description and **3/3** on the trimmed one — direct evidence that the truncated tail was diluting it.
- **`ddev` regressed and was fixed.** "I edited `PRIMARY_SITE_URL` in `.env` but after `ddev restart` Craft still resolves the old URL" went 3/3 → 2/3 on the first trim. The troubleshooting clause was reinforced with the specific failure class (`ddev-injected env vars silently overriding your .env or config/general.php`) using the available headroom, restoring 3/3.

### Changed

- **`skills/craft-garnish/SKILL.md`** — description 1,731 → 1,528. `Covers:` prose folded into the `ALWAYS load when…` sentence; widget, drag, and form-widget names now appear once in the trigger list instead of twice.
- **`skills/ddev/SKILL.md`** — description 1,635 → 1,504. `Covers:` parentheticals dropped where the same tokens appear in `Triggers on:`, and the troubleshooting clause now names the ddev-injected-env-var failure explicitly.

No skill body, reference file, or convention changed.

## 1.12.3 -- 2026-07-29

Patch: permission handles are now documented as **kebab-case** throughout (`handle:manage-settings`), never camelCase. Convention change only — no new facts, no behavioural claims, no reformatting.

Most examples in the pack were already kebab (`my-plugin:manage-items`, `my-plugin:view-reports`); this converts the remaining camelCase ones and, more importantly, states the rule explicitly with its rationale so it stops drifting.

**Rationale now encoded with the rule:** Craft lowercases permission names into `userpermissions.name`, and `doesUserHavePermission()` `strtolower()`s the handle before checking — so case is discarded before storage. `manageSettings` becomes `managesettings`, an unreadable run of letters in the database, in exports, and in debug output, while `manage-settings` keeps its word boundaries.

**Craft core's own permissions are camelCase** (`accessCp`, `editUsers`, `administrateUsers`, `viewPeerEntries`) and are left untouched. The docs now say plainly that this is a deliberate divergence for plugin-owned handles, so neither side gets "corrected" toward the other. PHP constant *names* stay `SCREAMING_SNAKE_CASE`; only the handle string is kebab.

### Changed

- **`skills/craftcms/references/permissions.md`** — the Convention section is now the canonical statement of the rule, with the lowercased-storage rationale and the explicit core-diverges note. It previously claimed kebab "matches the convention used by Craft core", which is backwards; that sentence is corrected rather than left standing. Also: `<handle>:manage-settings` / `<handle>:view-overview` in the settings-doctrine section, the `PERMISSION_MANAGE_SETTINGS` placement-rule example (now showing both constants' values), the nav-subnav prose, the utility-permission example (`my-plugin:manage-ops`), and a kebab cross-reference from "How doesUserHavePermission() resolves handles".
- **`skills/craft-php-guidelines/SKILL.md`** — new **Permission Handles** section carrying the rule, the rationale, the core-divergence note, and the constant-name clarification; the permission-handle example in the contract-constants pitfall is now kebab. Trigger description updated (`manage-settings`, "kebab-case permission handles never camelCase").
- **`skills/craftcms/SKILL.md`** — trigger description now carries "kebab-case permission handles". Made room inside the ~1,536-character routing window by shortening the `['like']`-tuple phrase rather than dropping a trigger.
- **`skills/craftcms/references/cp.md`** — `{% requirePermission 'my-plugin:view-overview' %}`, and the read-only-mode gate doctrine now names the convention inline.
- **`skills/craft-php-guidelines/references/authorization-parity.md`** — the self-approval bypass permission is `my-plugin:approve-own`.
- **`skills/craft-site/references/auth-account.md`** — the front-end permission examples used `accessSiteSection:memberArea`, which was both camelCase and a malformed shape (the prefix wasn't a handle). Now `my-module:view-member-area`, with a short convention note on the `{% requirePermission %}` tag.

Craft core handle references, `utility:<id>` permissions, and all per-section/volume/group handles (`viewEntries:{uid}`, `assignUserGroup:{uid}`, …) are unchanged.

## 1.12.2 -- 2026-07-29

Patch: two source-verified Craft-core runtime facts from the wave-2 tail, both added to existing sections rather than new ones. Verified against `craftcms/cms` 5.10.11 and `yiisoft/yii2`. No new skills or reference files.

Both are silent-failure bugs that are *correct* on a developer's machine and wrong in production or in a shared install — the reason they survive local testing and CI.

### Added

- **`skills/craftcms/references/architecture.md`** — **Those strings are naive UTC** (under Record-to-Model Hydration Boundary). Datetime columns hold naive UTC strings: `Db::prepareDateForDb()` does `setTimezone(new DateTimeZone('UTC'))` then `format('Y-m-d H:i:s')`, so no offset is stored. Meanwhile Craft's init points the PHP process timezone at a *non*-UTC zone — `ApplicationTrait::_setTimeZone()` resolves `generalConfig->timezone ?? projectConfig->get('system.timeZone')` and passes it to Yii's `setTimeZone()`, which is `date_default_timezone_set()`. So `strtotime()` or bare `new DateTime()` on a raw column value shifts every comparison by the full UTC offset on a non-UTC install, and is exactly correct on a UTC one. Parse with `DateTimeHelper::toDateTime()` — its `$assumeSystemTimeZone = false` default resolves to `'UTC'`, which is what the column holds — or `Carbon::createFromFormat('Y-m-d H:i:s', $value, 'UTC')`. This is the production-side twin of the test-bootstrap UTC pin added in 1.12.0; the pin protects suites, explicit parsing protects production.
- **`skills/craftcms/references/architecture.md`** — **Element-query param setters don't take Yii operator tuples.** Param setters take *values*, not conditions. `QueryParam::extractOperator()` recognises only `and`, `or`, and `not`, so `->title(['like', $prefix . '%'])` parses as two literal values, defaults to `OR`, and `Db::parseParam()` collapses it to `title IN ('like', 'fixture-%')` — zero rows, no exception, valid SQL, permanently. Use the raw condition form against the real column: `->andWhere(['like', 'elements_sites.title', $prefix . '%', false])`. The trailing `false` sets Yii's `escapingReplacements` (`LikeCondition::fromArrayDefinition()` assigns `$operands[2]`), which both preserves your own `%` and stops Yii auto-wrapping the value in its own. Documented as the sibling of the existing trailing-asterisk `parseParam` item — same parser, opposite failure direction — and cross-linked both ways.
- **`skills/craft-pest/references/craft-state.md`** — **Prefix-matching sweeps**, inside the site-fixture cleanup guidance. A fixture-cleanup sweep built on the broken query form is indistinguishable from a clean one: empty result, nothing deleted, nothing thrown, suite green, fixtures accumulating in a shared install until unrelated tests fail weeks later. Includes the assertion that turns a silent no-op into a red build.

### Changed

- **`skills/craft-php-guidelines/SKILL.md`** — the naive-UTC parsing rule added to Date Handling and Common Pitfalls, pointing at the mechanism in `craftcms`. A trigger eval showed that "read a raw ActiveRecord datetime into Carbon" routes to this skill rather than `craftcms` — the right skill for that phrasing, but it previously carried only the `DateTimeHelper` vs `Carbon` split and would have answered without the timezone caveat.
- **`skills/craftcms/references/elements.md`** — Common Pitfalls entry for the operator-tuple trap, where someone writing `->title(...)` would look first.
- **Trigger descriptions** — `craftcms` 1,389 → 1,509 and `craft-pest` 1,500 → 1,523 characters, both inside Claude Code's ~1,536-character routing window. Note `craft-pest` now has 13 characters of headroom; the next addition to it needs a trim rather than an append.

## 1.12.1 -- 2026-07-28

Patch: fixes the `git clone` + `install.sh` install path, which linked exactly one skill and then exited. Reported by [@dusan-stojnic](https://github.com/dusan-stojnic) in [#13](https://github.com/michtio/craftcms-claude-skills/issues/13), who also identified the fix. No skill or agent content changed.

`((var++))` is a post-increment: it evaluates to the **old** value, so the first call with a counter at 0 evaluates to 0 and the arithmetic command returns exit status 1. Under `set -euo pipefail` that terminates the script — so the installer symlinked one skill, no agents, and exited 1.

macOS's stock bash 3.2 does not honour `set -e` for arithmetic commands, which is why this survived local testing; bash 4/5 — every Linux runner and any modern shell — aborts. Reproduced on bash 5.2 (1 skill, exit 1) and verified fixed (12 skills + 6 agents, exit 0), with the all-skipped re-run branch and `uninstall.sh` exercised on both bash 5.2 and bash 3.2 against a sandboxed `HOME`.

### Fixed

- **`install.sh`** — counter increments now use `var=$((var + 1))`. An assignment's exit status is always 0 regardless of the value; the reporter's `((++var))` also works, but only because a counter never lands back on 0, so the assignment form is the one that can't regress.
- **`uninstall.sh`** — same defect in all four of its counter sites, fixed the same way. Unreported, but it would have left a half-removed install.

## 1.12.0 -- 2026-07-28

Second wave of source-verified learnings from the same multi-plugin estate work that produced 1.11.0. Seven items: five on the `craft-pest` harness, two on Craft-core runtime behavior around runtime site creation and deletion. Every named class and method was read in the installed package source — verified against `craftcms/cms` 5.10.11, `markhuot/craft-pest-core` 3.2.2, `pestphp/pest` 2.36.1, and `yiisoft/yii2`.

The through-line is that **a test process is not a sequence of requests.** Craft invalidates a lot of state by ending the request; a long-lived suite that creates sites, swaps components, or re-runs an install migration carries stale memos no production path would ever see. Two of the seven turned out to be Craft-core facts rather than harness quirks, so they landed in `craftcms` with a cross-reference from craft-pest's site-fixture guidance.

Two corrections to the incoming notes, from reading source: the timezone clobber happens in `ApplicationTrait::_setTimeZone()` (→ Yii's `Application::setTimeZone()`, which *is* `date_default_timezone_set()`), not in `Craft::createObject()`; and `Sites::deleteSite()` doesn't prune category-group config itself — an `ApplicationTrait` listener on `EVENT_AFTER_DELETE_SITE` does, and it's skipped entirely while `getIsApplyingExternalChanges()` is true.

### Added

- **`skills/craft-pest/references/isolation.md`** — **Pin the process timezone after the app is created.** Craft's init resolves `generalConfig->timezone ?? projectConfig->get('system.timeZone')` and hands it to `setTimeZone()`, which is `date_default_timezone_set()`; `craft\migrations\Install` seeds `'timeZone' => 'America/Los_Angeles'`, so a from-scratch test database gives the process a UTC-8/-7 clock. Datetimes built afterward round-trip through saved element attributes shifted by the full offset, and it presents as intermittent expiry logic rather than anything timezone-shaped. Pin UTC *after* app creation so the pin wins; Craft core's own example test-suite bootstrap does the same.
- **`skills/craft-pest/references/isolation.md`** — **Force the database name, default everything else.** Force only what local dev gets wrong (`CRAFT_DB_DATABASE`, `CRAFT_DB_TABLE_PREFIX`); declare driver/server/port/user/password with PHPUnit's `default="true"` so a CI job's own service env flows through. A forced local hostname (`value="db"`) is right inside DDEV and unreachable on a GitHub Actions runner — and if you've reached for an `/etc/hosts` alias to make it resolve, that's the signal to un-force the value rather than patch the runner.
- **`skills/craft-pest/references/craft-state.md`** — **Site fixtures are per-test, never bootstrap-created.** A bootstrap-created site is project-config-backed and survives the rollback, permanently mutating the test database and leaving CI as the only place the fresh-DB path ever runs. Create sites in the test, delete them in a global `afterEach()` — which runs *before* the rollback: `Pest\Concerns\Testable::tearDown()` invokes `afterEach` and only then `parent::tearDown()` (craft-pest's `TestCase::tearDown()` → `tearDownRefreshesDatabase()`) inside a `finally`.
- **`skills/craft-pest/references/craft-state.md`** — **Service caches go stale when craft-pest swaps components.** `RequestHandler::registerWithCraft()` passes a config *array* for `urlManager` to `setComponents()`, so the next `get()` builds a new instance. Class-level `Event::on()` handlers survive; instance-level listeners stay bound to the discarded object and never fire again, while the replacement's memos start from state a fixture already changed. Give any service with process-lifetime memoization an explicit `reset()` (mirroring `UserPermissions::reset()`) and call it from the fixture directly. Craft core acknowledges the same hazard — its project-config listeners go through a `_proxy()` indirection specifically so the right component is called "if it happens to get swapped out (e.g. for a test)".
- **`skills/craft-pest/references/shared-state.md`** — **Plugin `Install` migrations must be idempotent.** A standalone harness re-invokes `Install::safeUp()` on every process boot whenever plugin-install detection misses, and MySQL accepts unlimited duplicate indexes over the same columns as long as the names differ — so keys accumulate silently until the 64-per-table ceiling makes installs fail on a line that always worked. Guard with `Migration::createIndexIfMissing()` and a `Db::findForeignKey() === null` check, and regression-test by running `safeUp()` twice and asserting index/FK counts stay flat (with `$schema->refresh()`, or you re-read the cached pre-migration shape and the test passes regardless).
- **`skills/craftcms/references/architecture.md`** — **Creating or deleting sites at runtime**, covering the two caches that don't refresh themselves. `getIsMultiSite()` keeps separate `_isMultiSite` and `_isMultiSiteWithTrashed` memos; `Sites::refreshSites()` calls `getIsMultiSite(true)` with `$withTrashed` defaulting to **false**, while `ElementQuery::beforePrepare()` gates its `siteId` WHERE clause on `getIsMultiSite(false, true)` — the variant nothing refreshed. So on a single-site install, code that creates a site and dutifully calls `refreshSites()` gets element queries that silently stop filtering by site for the rest of the process. Also: `deleteSite()`'s prune (via the `EVENT_AFTER_DELETE_SITE` listener) writes to project config but never nulls `Entries::$_sections` / `Categories::$_groups`, so in-process section and category-group models still carry the deleted site; and ordering matters, because `Categories::saveGroup()` throws when `siteSettings` omits any currently-existing site — delete the site first.
- **`skills/craftcms/references/migrations.md`** — **Re-runnable index creation and MySQL's 64-key ceiling**, plus a `Db::findForeignKey()` guard alongside the existing Foreign Keys guidance. The core-side companion to the craft-pest item: where the double execution comes from, how to diagnose an already-polluted table, and why `craft up` normally protects you.

### Changed

- **`skills/craft-pest/SKILL.md`** — description rewritten **1,832 → 1,500** characters. It had grown past the ~1,536 Claude Code reads for routing (see 1.9.2), so its tail was inert; the new trigger phrases were added by cutting "Covers:" prose that duplicated the trigger list. Isolation Checklist gained four rows (timezone, forced-vs-defaulted DB env, guarded `Install::safeUp()`, per-test sites), plus new task routes and a fourth entry under "What a Green Suite Does Not Prove".
- **`skills/craftcms/SKILL.md`** — description extended with the runtime-site triggers (1,265 → 1,389, inside the window); new pitfalls for both core facts, task routes for runtime site work and the 64-key failure, and a `migrations.md` route.
- **`skills/craftcms/references/migrations.md`** — a stale `testing.md` cross-reference now points at the `craft-pest` skill's `shared-state.md`, where that content moved in 1.11.0.
- **`skills/craft-pest/references/ci.md`** — the database-service block now explains the division of labour with `phpunit.xml.dist`: the workflow `env:` supplies connection coordinates, the suite supplies the database name.

## 1.11.0 -- 2026-07-28

Adds a dedicated **`craft-pest`** skill and folds source-verified runtime gotchas from a multi-plugin estate smoke-test and fix wave into five existing skills. Every claim naming a class or method was read in the installed package source before being written — verified against `markhuot/craft-pest-core` 3.2.2, `craftcms/cms` 5.10.11, `symfony/mailer` 7.4, and `yiisoft/yii2` — not taken from READMEs or type definitions. Minor bump: one new skill, one new reference file, additions across eleven reference files.

The testing content moved rather than duplicated: `craftcms/references/testing.md` previously carried ~540 lines of Pest guidance that overlapped the new material, so it is now a pointer plus Codeception basics, and `craft-pest` is the single source of truth.

### Added

- **`skills/craft-pest`** (new skill, 5 reference files) — testing Craft plugins with Pest, led by isolation rather than assertions, because the dominant failure mode is a suite writing to a database it shouldn't. Two facts drive the design, neither of them stated in craft-pest's own docs: **rollback is opt-in** (`TestCase` mixes in ~15 traits but not `RefreshesDatabase`, so without it every factory write commits permanently), and **the env override is cwd-bound** (`InstallsCraft::loadPhpunitXmlEnvironmentVariables()` reads only `getcwd().'/phpunit.xml(.dist)'` and never parses `--configuration=`, so running a plugin suite from a shared project root discards its DB pins and runs against the live database). Also covers: pinning `CRAFT_DB_DATABASE` before Craft boots via `$_SERVER`/`$_ENV`/`putenv()`; installing the plugin under test (`InstallsCraft` boots Craft but installs nothing of yours); what `RefreshesDatabase` does *not* roll back (DDL, project config, files); ambient-state assumptions (edition pinning via `setEdition()`, scoping count assertions); Craft internals that bite in tests (permission-tree memoization and `UserPermissions::reset()`, why real `loginByUserId()` fails the UA/IP gate under CLI, `UTC_TIMESTAMP()` in raw fixtures, muting *every* audit surface, queue stubs, project-config writes inside rolled-back transactions); factories, HTTP/queue/DB assertions, multi-site, mocking, console and event tests; shared-install hygiene and `Install.php`-vs-migration drift in the test DB; and CI wiring.
- **`skills/craft-php-guidelines/references/authorization-parity.md`** (new) — one shared authorization gate called by every surface (CP controller, console command, GraphQL resolver, queue jobs acting for a user), with a test per surface. Console is not exempt: a documented cron path with no permission check is an unauthenticated capability. GraphQL schema scope is *not* the plugin's permission matrix — resolvers enforce plugin permissions themselves. Self-referential guards (self-approval, self-review) don't exist unless written; they belong in the gate, orthogonal to role checks, with an explicit bypass permission. And parity means the same *plugin* gates, not the same *core* calls — a console path resolving canonical elements must not copy a web path's `canSave()` check that implicitly relies on draft ownership.
- **`skills/craftcms/references/controllers.md`** — reserved request params (`token` collides with `GeneralConfig::$tokenParam`; `Application::init()` throws `BadRequestHttpException('Invalid token')` before routing, so a plugin minting its own `?token=` links gets a blanket 400 that only an HTTP test catches); `renderTemplate()` sets `TemplateResponseFormatter::FORMAT` (`'template'`), not `Response::FORMAT_HTML`, so response-injection listeners gating on the latter fire only on error pages; `WrongEditionException` carries no HTTP status and is a 500 uncaught in `beforeAction()` — catch and rethrow `NotFoundHttpException`, and audit every controller individually; project-config writes throw `BusyResourceException`/`StaleResourceException` under the mutex and should return a 409 rather than a 500; bounding synchronous exports (stream, hard-cap by row count, or queue — never buffer unbounded results into a document renderer).
- **`skills/craftcms/references/cp.md`** — CP template routing bypasses controllers: in CP template mode the private trigger is a hardcoded `'_'` (not the configurable site-mode setting), so any non-underscore-prefixed template in a plugin's `templates/` is directly routable and skips every `beforeAction()` gate. Underscore-prefix everything that isn't an intentional direct route; gate deliberate ones in the template.
- **`skills/craftcms/references/architecture.md`** — `Db::parseParam()` turns a leading or trailing `*` into a SQL `LIKE` wildcard, so a uniqueness check on a stored pattern silently becomes a prefix match (use a raw `andWhere(['col' => $value])`); serialized/hash-chained writers need bounded retry with jittered backoff on MySQL serialization failures (SQLSTATE 40001 / 1213), re-reading the chain head in a fresh transaction per attempt and throwing a distinct exception when retries exhaust so callers requeue instead of dropping.
- **`skills/craftcms/references/events.md`** — cross-plugin event contracts: an open-vocabulary emitter paired with a closed-enum consumer that drops unknown values is invisible data loss (contract-test both directions; silent drops are never acceptable for audit-class data); dual event surfaces (a sink registry *and* an after-record event) are legitimate but both must be documented in the README's events section.
- **`skills/craftcms/references/permissions.md`** — `saveGroupPermissions()` silently drops nested permissions whose parent wasn't submitted (`_findSelectedPermissions()` only recurses into selected parents) and still returns `true`: re-read post-save state rather than trusting the submitted array, and expand full ancestor chains before saving. Plus the per-process memoization of `getAllPermissions()`, which makes dynamically-registered handles look like orphans until `reset()` is called.
- **`skills/craftcms/references/sessions-and-auth.md`** — vetoing impersonation leaks `impersonatorId`: Craft sets it before `loginByUserId()` and clears it only when login returns `false`, but Yii's `login()` returns `!getIsGuest()`, which is `true` for the already-authenticated actor — so the rollback branch is unreachable on a veto and the next request performs a bogus impersonation. Plugins vetoing sign-in-as must clear it themselves.
- **`skills/craftcms/references/drafts-revisions.md`** — `Revisions::createRevision()`'s change-detection guard compares the last revision's `dateCreated` against `elements.dateUpdated`, which a raw `Db::update()` never bumps, so the revision is silently skipped and the existing ID returned. Pass `force: true`.
- **`skills/craftcms/references/email.md`** — `Symfony\Component\Mailer\SentMessage` freezes a clone at construction: `getMessage()` is that snapshot and never reflects later mutations, while `getOriginalMessage()` is the live object. Custom transports must serialize after any mutating event and never reuse an earlier serialization (e.g. one produced for size probing).
- **`skills/craftcms/references/cp-ui-patterns.md`** — fields injected into another form's DOM must be **id-only, no `name`**, or the surrounding element form serializes them and the values are dropped on save; includes the decision table for when a `name` *is* correct (real custom fields on that element, saved by the host form).
- **`skills/craft-garnish/references/integration.md`** — the JS half of the injected-panel pattern: read values by id, `type="button"` never `submit`, an Enter-key guard so the host form doesn't submit, lightswitch state via the widget rather than `:checked`, and `Craft.sendActionRequest` for the CSRF token.
- **`skills/craft-php-guidelines/references/tooling.md`** — Composer hygiene for plugin repos: never ship `../*` path repositories (they resolve only on the author's disk), unpublished sibling deps get a `vcs` entry, Packagist deps need nothing, `composer.lock` stays gitignored for libraries, and standalone resolvability is proven with an empty `composer config --global repositories` followed by a no-lock `composer update --dry-run`. Remove per-repo CI composer-config workarounds once the `vcs` entry exists.
- **`skills/ddev/SKILL.md`** — running a plugin's own suite inside a host project via `ddev exec --dir <plugin-root> vendor/bin/pest`, cross-referencing why the shared `ddev craft pest -- --configuration=…` form defeats per-plugin DB isolation.

### Changed

- **`skills/craftcms/references/testing.md`** — reduced from ~540 lines to a pointer at the `craft-pest` skill plus Codeception basics (base class, fixtures, `mockCraftMethods`, and the `TestSetup`/Codeception autoload trap). Prevents two files describing the same harness and drifting.
- **`skills/craftcms/references/quality.md`** — CI notes now state `check-cs` never `fix-cs` (auto-fixing in CI rewrites files in the runner, exits `0`, and discards the violations) and that the Pest step is not optional, invoked from the plugin's own root; Testing section points at `craft-pest`.
- **Trigger descriptions** — `craft-garnish` (injected-panel/id-only phrases) and `ddev` (`ddev exec --dir`, plugin suite invocation) extended so the new content fires; `craft-pest`'s description validated at 19/20 on a 20-query trigger eval (recall 10/11, all 9 near-misses correctly off).
- **`skills/craft-php-guidelines/SKILL.md`**, **`skills/craftcms/SKILL.md`** — pitfall entries and reference-file routes for the above; `craftcms` now declares `craft-pest` as a companion skill.
- **Manifests and docs** — `craft-pest` registered in `plugin.json`, `marketplace.json`, `README.md`, and `docs/skills-overview.md` (11 → 12 skills).

## 1.10.0 -- 2026-07-16

Folds the source-verified lessons from a Typesense 5.9.0 plugin-review round into the CP references and agent definitions. Every added Craft claim was checked against Craft 5 (`craftcms/cms`) source before writing — VueAdminTable's pane behaviour and footer condition, the CP tab JS, utility permissions and icon resolution, and `FieldLayoutComponent::conditional()`. Where a long-standing reference claim disagreed with source, source won: the Twig-level "URL tabs" example was corrected — Craft's tab JS `preventDefault()`s every click and only switches same-page panes, so URL-based tabs are dead clicks — rather than left standing behind a caution. Minor bump: additions across six reference files plus four agent definitions.

### Added

- **`skills/craftcms/references/cp-components.md`** — `Craft.VueAdminTable` must be the sole content of its pane (intro copy via `contentNotice`, primary button via the `actionButton` block, one table per pane, the transforms-style secondary `.buttons` block as the lone exception); the "X of Y" footer only renders for endpoint-driven tables (`showFooter = (checkboxes && itemActions.length) || tableDataEndpoint`, per the compiled `admintable/dist/js/app.js`). Utility `icon()` path guidance (`__DIR__`-derived paths, not assumed Yii aliases; failures are silent — `Cp::iconSvg()` warns and returns `''`, and the utility falls back to the default icon). PHP-rendered slideouts have no `languageMenuField` equivalent — `Cp::selectFieldHtml()` fallback.
- **`skills/craftcms/references/cp-ui-patterns.md`** — "never improvise CP UI" rule (copy the core/vendor idiom and cite the template matched); index-screen column scheme (bold linked name, `__slot:handle` copy chips, status dots, disclosure-menu row actions, native `deleteAction`).
- **`skills/craftcms/references/cp.md`** — "Tabs switch panes — they never navigate" decision rule (anchor panes vs the inner sidebar-nav idiom for separate-URL sections).
- **`skills/craftcms/references/permissions.md`** — `utility:<id>` is auto-registered per utility and enforced by `Utilities::checkAuthorization()`; a plugin utility's own permission stacks *on top of* the native gate — keep both layers.
- **`skills/craftcms/references/fields.md`** — suppress the Visibility/Editability condition builders by overriding `FieldLayoutComponent::conditional()` to `false`, not with CSS.
- **Agent definitions** — process rules from the review round: never improvise CP UI (builder + reviewer + `docs/agents.md` parity), match structure don't derive, work with native gates, stop at a passing gate with a precise remainder (feature + site builders), restructures re-verify standing behavioural rulings (builder + reviewer), live-docs-first for external APIs (planner).

### Changed

- **`skills/craftcms/references/cp.md`** — the Twig-level tabs example no longer shows separate-URL tabs (dead clicks under Craft's tab JS); it now defers to the anchor-based example and points separate-URL sections at the inner sidebar-nav idiom.
- **`skills/craftcms/SKILL.md`** — task-example routes for the new sections (`description` frontmatter unchanged).

## 1.9.2 -- 2026-07-14

Patch: slimmed the `description` frontmatter on the six largest skills. Over successive releases these had grown to 1.5–4.3 KB of trigger keywords, but Claude Code only reads ~1,536 characters of a skill's description for routing (it truncates the rest in the skill listing) — so the tails were inert for triggering. Each was rewritten to a denser, de-duplicated form that fits inside that window, with **no change to Claude triggering behaviour**; the trimmed long-tail keywords remain documented in each skill's reference files.

- `craftcms` 4,345 → 1,265
- `craft-plugins` 2,006 → 1,520 (all 24 plugin-name triggers preserved)
- `craft-content-modeling` 1,847 → 1,529
- `craft-site` 1,895 → 1,534
- `craft-garnish` 1,682 → 1,534
- `craft-php-guidelines` 1,608 → 1,423

The pack stays Claude Code-targeted: descriptions are intentionally richer than the 1,024-character cap some other agents (e.g. Codex) enforce, and that trade-off is by design. The bottom five skills were already within the window and were left untouched.

### Changed

- **Six `SKILL.md` descriptions** — rewritten for keyword density within Claude Code's routing window; no reference-file content changed.

## 1.9.1 -- 2026-07-14

Patch: one clarity addition on **programmatic schema authoring**. The pack already said "never manually edit YAML — let Craft manage it" (`craft-content-modeling/references/infrastructure.md`) and demonstrates `saveSection()`/`saveField()`/`saveEntryType()` in content migrations (`craftcms/references/migrations.md`), but never tied it together for the case of code — a migration, a script, or an AI/MCP tool — creating schema. Verified against Craft 5's project-config behavior.

### Changed

- **`skills/craft-content-modeling/references/infrastructure.md`** — new "Authoring schema from code (migrations, scripts, MCP tools)" subsection: author schema through the service layer (Craft validates, assigns UIDs, and writes the YAML for you, so "author through Craft" and "YAML is source of truth" are the same thing); `project-config/apply` is for propagating committed YAML across environments, not for authoring; `allowAdminChanges => false` on production refuses runtime project-config writes, so the lifecycle is author-in-dev → commit → deploy → `craft up`; and the schema-vs-content boundary (content uses `saveElement()` and never touches project config).
- **`skills/craftcms/references/migrations.md`** — Content Migrations section now states the service-layer calls apply to *any* programmatic schema authoring (not just migrations) and cross-links the infrastructure.md note.

## 1.9.0 -- 2026-07-14

Control-panel UI reconciliation pass. Audited our CP-UI guidance against an external Craft CP UI & Brand style guide by **[@john-henry](https://github.com/john-henry)** and folded in the source-verified gaps. Every added claim was checked against Craft 5.10 (`craftcms/cms`) source before writing; where the guide disagreed with source, source won and the divergence was noted rather than encoded (several guide claims — a fabricated `Craft.confirm()` / `cp.addressCardHtml()`, the `.shade` / `.tabs` / `.search` class names, Craft 4-era `chipHtml()` / `cardHtml()` overrides, and a `.fld-element` wrapper — were rejected on that basis and reported back upstream). Minor bump: significant additions across five reference files.

### Added

- **`skills/craftcms/references/cp-ui-patterns.md`** — expanded "Craft CSS Custom Properties" into a semantic-token catalog: radius scale, spacing scale (rem-based), control sizing (`--ui-control-height`), hairline/border tokens, focus-ring tokens, the full `--fg-*` / `--bg-*` status/feedback family, text tokens (`--fg-subtle`, `--lh`), the system-UI font stack, and the `--<prefix>-<modifier>` naming convention. Verified in `_tokens.scss` / `_mixins.scss`.
- **`skills/craftcms/references/cp.md`** — lightswitch-vs-checkbox decision rule (with the hidden-input mechanism that makes it matter), plus macro coverage the reference table was missing: `copytextField`, `moneyField`, buttons + modifier classes (`.submit` / `.secondary` / `.caution` / `.dashed`), `selectizeField` / `timeZoneField` / `languageMenuField` / `fileField` / `iconPickerField` / `rangeField`, and an inner-sidebar-nav (`_includes/nav.twig`) section.
- **`skills/craftcms/references/cp-components.md`** — Editable Table Field (`forms.editableTableField`), Spinner, and Modals (markup + shade classes, cross-linked to `craft-garnish` for behavior).
- **`skills/craftcms/references/element-index.md`** — Relation Field Display/Props reference: the five `viewMode`s, the Assets `previewMode` axis, and `maxRelations` / `selectionLabel` / `sources` / `maintainHierarchy` / `branchLimit`.
- **`skills/craftcms/references/fields.md`** — Field-Layout UI Elements reference: built-in `Heading` / `Tip` / `HorizontalRule` / `LineBreak` / `Markdown` / `Template` / `Html`, their selector markup (`.fld-ui-element`, not `.fld-element`), and registration via `EVENT_DEFINE_UI_ELEMENTS` / `EVENT_DEFINE_NATIVE_FIELDS`.

### Changed

- **`skills/craftcms/references/cp-ui-patterns.md`** — corrected two pre-existing inaccuracies found during verification: a bare `.status` renders invisible because it has no `background-color` (not "no border"); and `.status-badge` is a draft-modification indicator (a 2px edge stripe with `.modified` / `.outdated`), not a muted empty-value badge — empty cells should use muted text (`<span class="light">`). Added `on` / `off` status synonyms and clarified that `off` / `suspended` / `expired` are distinct statuses that merely share a red fill.
- **`skills/craftcms/references/cp.md`** — neutralized brand-flavored color adjectives on `tip` / `warning` (they are just the `notice` / `warning` classes, theme-driven) and documented that `instructions` / `tip` / `warning` are Markdown-aware. Expanded the "don't hand-write tabs" note with the real `.pane-tabs` / `role="tablist"` markup.
- **`skills/craftcms/references/element-index.md`** — corrected the chip/card override points to the public `getChipLabelHtml()` / `getCardBodyHtml()` / `getCardTitle()` (were documented as protected `chipLabelHtml()` / `cardBodyHtml()`).
- **`skills/craftcms/SKILL.md`** — new CP-UI task-example routes and trigger keywords for the additions above.

## 1.8.0 -- 2026-07-13

A large doctrine release: two merged community/maintainer PRs plus a batch of incident-derived guidance folded across `craftcms`, `craft-php-guidelines`, `craft-site`, `craft-twig-guidelines`, `craft-content-modeling`, `craft-cloud`, and `ddev`. The headline is a **CP access-gating doctrine** — a plugin's own CP screens (settings, dashboards) are gated by a dedicated permission, not `requireAdmin()`; `allowAdminChanges` governs writability only — which a whole plugin estate had been getting wrong. All API/mechanism claims were verified against Craft 5.10 (`craftcms/cms`) and, for the Cloud item, `craftcms/cloud` source. Minor bump: new reference file plus significant multi-skill additions.

### Added

- **`skills/craft-content-modeling/references/element-index-sources.md`** (PR #7, thanks **@willbocc** — William Bocchinelli) — required follow-up after creating sections: tidy Entries index sources in `project.yaml` so placement (headings / peer order) and `tableAttributes` / `defaultSort` match similar sections. Role tables, `field:` vs `fieldInstance:` column keys (verified against `ElementSources.php`), post-create checklist, pitfalls. Post-merge refinements: documented the precondition that the `elementSources` block only exists once sources are customized; deduped an intra-file bullet.
- **`skills/craft-site/references/example-templates.md`** (new) — plugin front-end delivery: Craft Commerce-style example-template bundles (canonical folder, `_private/layouts/` shell, per-page `{% extends %}`/`{% block main %}`, `index.twig` redirect, install console command with rename/`--overwrite`), and fluent `craft.<handle>.<thing>({...}).render()` BaseTag builders with progressive-enhancement discipline.

### Changed

**CP access-gating doctrine (items 1-4):**

- **`skills/craftcms/references/permissions.md`** — new "Settings and screen access are permission-gated, not admin-gated": a plugin's own CP screens use a dedicated permission (`<handle>:manageSettings`), never `requireAdmin()`; `allowAdminChanges` is a separate write axis; admins implicitly hold every permission; screen-access permission consts live as `public const` on the owning controller; and "no dead nav items" (`getCpNavItem()` returns `null` when the per-permission subnav is empty).
- **`skills/craftcms/references/cp.md`** — reframed the Read-Only Mode "three-node access path" Gate 2 from `requireAdmin()` to permission-in-`beforeAction` + a per-write `allowAdminChanges` re-check that fails closed; kept the admin-only alternative for screens deliberately mirroring Craft core's Settings.
- **`skills/craft-php-guidelines/SKILL.md`** — extended the contract-constant pitfall to permission handles (const on the owning controller; typo passes for admins, denies everyone else).

**Config precedence (item 5):**

- **`skills/craftcms/references/config-bootstrap.md`** — reinforced that `CRAFT_*` env vars beat `config/general.php` (mechanism: `Config` applies `App::envConfig(GeneralConfig::class, 'CRAFT_')` after the file), with the actionable "check the environment first" rule and the `CRAFT_ALLOW_ADMIN_CHANGES` example.
- **`skills/ddev/SKILL.md`** — troubleshooting for a general-config edit that won't take: ddev injects `PRIMARY_SITE_URL` / `CRAFT_DB_*` via `.ddev/.env.web` and regenerates it on restart; a real container env var beats `cms/.env`.

**CP screen composition (item 6):**

- **`skills/craftcms/references/cp-ui-patterns.md`** — new "CP Screen Composition — Native UX Defaults": tabs by default and the namespace/id tab trap (`{% namespace %}` rewrites pane `id`s, so tabbed panes must carry explicit `name: 'settings[...]'` and literal ids); lightswitches vs checkboxes; two-layer field guidance (`instructions` + `<span class="info">`, not `tip:`); core's conditional cross-setting callout markup (with the trailing `<hr>` spacing); env-var numerics; and honest empty values. Reconciled with the 1.7.4 `{% namespace 'settings' %}` note (safe only on non-tabbed fragments).
- **`skills/craftcms/references/cp-components.md`** — new VueAdminTable section: unbounded CP lists ship as a paginated/searchable VueAdminTable backed by a permission-gated JSON action, or an element index — not a plain Twig `<table>`.

**Front-end auth & controllers (candidates):**

- **`skills/craftcms/references/controllers.md`** + **`skills/craft-site/references/auth-flows.md`** / **`auth-account.md`** — anonymous-action failure redirects must land where the flash renders (never bare `siteUrl()`); enumeration-safe flows carry the visitor's typed input in the session (set unconditionally before any branch); one-shot `returnUrl` (strip via `history.replaceState`, always validate same-site server-side); WebAuthn/passkey UX copy (catch `DOMException` by `error.name`).

**Testing & Twig (candidates):**

- **`skills/craftcms/references/testing.md`** — new "Test State Hygiene on Shared Playgrounds": restore what you found (`beforeEach`/`afterEach`); project-config writes in craft-pest desync `configVersion` (`StaleResourceException`) — guard only-when-different; request-IP fixtures (`X-Forwarded-For` wins + `_ipAddress` memo reset via reflection, verified against `craft\web\Request`); `|e('js')` breaks multi-word grep; console-created users may need `passwordResetRequired` cleared.
- **`skills/craft-twig-guidelines/SKILL.md`** — `|e('js')` aggressive escaping note.

**Plugin front-end output & privacy (candidates):**

- **`skills/craftcms/references/architecture.md`** — new "Front-End Output From Plugins" (example-templates install command + fluent BaseTag render builder plugin-side) and "Storing Personal Data" (region-neutral: `docs/privacy.md` data inventory/retention/lawful-basis, `anonymizeIp` at the storage boundary after geo lookup).

**Cloud (PR #5):**

- **`skills/craft-cloud/references/deploy-pipeline.md`** + **`SKILL.md`** — reserved Cloud-injected env vars you must not set (`CRAFT_SECURITY_KEY`, `CRAFT_APP_ID`, `CRAFT_DB_*`, `REDIS_*`, `CRAFT_WEB_ROOT`, …), verified against `craftcms/cloud`.

**Trigger descriptions** updated across `craftcms`, `craft-php-guidelines`, `craft-site`, `craft-twig-guidelines`, and `ddev` for all of the above.

## 1.7.4 -- 2026-07-09

Two convention additions. **(1)** A copy-style rule: no em-dashes (—) or en-dashes (–) in user-facing copy (field labels/instructions, `Craft::t()`/`|t` strings, CP notices, README, docs) — use commas, colons, parentheses, or a plain hyphen, and write ranges as "4 to 10". Placed in both `craft-php-guidelines` (PHP/CP copy) and `craft-twig-guidelines` (front-end copy), each scoped to its surface. The rule governs the copy of the Craft project being built; it is not retroactive to this skill pack's own house prose. **(2)** A CP pattern (verified against Craft 5 source): keep a plugin's settings inside its own CP section rather than only the global `settings/plugins/<handle>` screen, which drops the user out of the section (wrong breadcrumb, collapsed nav).

### Changed

- **`skills/craft-php-guidelines/SKILL.md`** — new "Copy style" section (canonical) plus a Verification Checklist item: no em/en-dashes in user-facing copy; `Craft::t()` strings, labels, CP notices, README, and docs; code comments and PHPDoc exempt; grep for `—`/`–` before finishing. Cross-links the Twig copy.
- **`skills/craft-twig-guidelines/SKILL.md`** — the front-end half of the same rule (template text, `|t` strings; Twig comments exempt) as a "Copy style" section, plus a Common Pitfalls entry. Cross-links the PHP copy.
- **`skills/craftcms/references/cp.md`** — new "Keep settings inside the plugin's own CP section" subsection under Settings Pages: why (the global screen breaks the breadcrumb and collapses the section subnav); the in-section page (`selectedSubnavItem = 'settings'` + plugin-root crumb); the subnav `Settings` item must point at `<handle>/settings`, never `settings/plugins/<handle>`; `getSettingsResponse()` redirect for one canonical location; and a shared bare-named `_settings` fragment reused by both screens (Craft auto-namespaces the global screen via `namespaceInputs(…, 'settings')`, so the in-section page wraps the include in `{% namespace 'settings' %}` to post the same `settings[...]` shape). Verified against `Plugins::savePluginSettings()`, `Plugin::getSettingsResponse()`/`settingsResponse()`, and the `{% namespace %}` tag/`|namespace` filter (both delegate to `View::namespaceInputs()`). Contents descriptor updated.
- **`skills/craftcms/SKILL.md`** — task-routing row for rendering plugin settings inside the plugin's own CP section.

## 1.7.3 -- 2026-07-03

Two source-verified documentation additions. **(1)** A project-config convention correction: plugin settings — including per-instance/per-entity *operational* settings (alert thresholds, notification routing, workflow mappings) — belong in project config, the canonical settings store, not a DB-only column; the risk to manage is YAML↔DB divergence, not project config itself. **(2)** Formie (verbb/formie v3, Craft 5) i18n & validation coverage, verified against `verbb/formie` 3.1.30 and Craft 5 core: overriding a plugin's bundled translation strings, native min/max length validation and its two message keys, the `required`+`min` interaction, and editing an existing form's field in a content migration.

### Changed

- **`skills/craftcms/references/architecture.md`** — new "Settings belong in project config — including operational settings" subsection under Project Config: operational settings are configuration (project config), not runtime data (DB); reject the "DB-only for per-environment tuning" anti-pattern (use env vars / `config/{handle}.php` for genuinely per-env values); prod/UAT project config is read-only by design; the real failure mode is a downstream DB edit silently reverting on the next `craft up`, fixed by keeping project config authoritative. Includes the "thresholds should be DB-only to avoid cross-env churn" code-review misconception to correct. Plus a Common Pitfalls bullet.
- **`skills/craft-content-modeling/references/infrastructure.md`** — cross-referencing bullets in "Project Config Essentials → Rules" (operational settings belong in project config; use `$ENV_VAR` for per-env values, not a DB-only column), pointing to `architecture.md`.
- **`skills/craft-plugins/references/formie.md`** — expanded "Multi-site & translations" with translation-override precedence (a project `translations/<locale>/formie.php` overrides Formie's *bundled* strings via `PhpMessageSource` `allowOverrides`, and reaches the client through `getFrontEndJsTranslations()` → `window.FormieTranslations`); new "Field length limits & their validation messages" subsection (native `limit`/`min`/`minType`/`max`/`maxType` on `SingleLineText`/`MultiLineText`; the two message keys — server `You must enter at least {limit} characters.` and client `{attribute} must be no less than {min} characters.`; the `required`+`min` no-double-message interaction via `skipOnEmpty=false`/`skipOnError=true` under `SCENARIO_LIVE`); new "Editing a field on an existing form (migration)" subsection (`getFormByHandle` → `getFieldByHandle` live-layout mutate → `saveElement($form)`, persisted via `beforeSave`→`saveLayout`; no `Forms::saveForm()`). Verified against `verbb/formie` 3.1.30.
- **`skills/craft-site/references/multi-site-patterns.md`** — a note in Static Translations that a project `translations/<lang>/<category>.php` overrides a plugin's *bundled* category strings (Craft registers plugin categories with `allowOverrides`; project wins), including plugin front-end JS strings piped through `Craft::t`.
- **`skills/craftcms/SKILL.md`**, **`skills/craft-plugins/SKILL.md`** — task-routing rows and trigger keywords for both topics (project-config settings storage / YAML↔DB divergence; Formie translation overrides, min/max validation messages, `required` vs `min`, editing a form field in a migration).

## 1.7.2 -- 2026-07-01

Documents a production-bug class verified against `craftcms/cms` 5.x: **element/field type registration must not be gated by request context.** A plugin registered `Elements::EVENT_REGISTER_ELEMENT_TYPES` inside an `if (getIsCpRequest())` branch in `init()`, so its custom element types existed only for Control Panel requests. `Elements::getAllElementTypes()` is per-request, so in a **console** request (e.g. `php craft gc/run --delete-all-trashed`) the type was missing from that list — and `Gc::hardDeleteElements()` deletes trashed rows with `['type' => $normalElementTypes]` built from it, silently skipping any absent type. Result: trashed rows of the custom element accumulated indefinitely (5,170 in the real incident). The same trap affects `resave/*` and index maintenance from queue jobs (the queue runs in a console context).

### Changed

- **`skills/craftcms/references/events.md`** — new "Registration scope — never gate element/field type registration by request context" subsection under Registration Pattern. States the rule (register `EVENT_REGISTER_ELEMENT_TYPES` / `EVENT_REGISTER_FIELD_TYPES` unconditionally in `init()`, with a WRONG example); the consumers that silently misbehave when a type is missing in a context (`Gc::hardDeleteElements()` — the headline; `resave/*`; queue-run element/search-index maintenance); what legitimately *stays* gated behind `getIsCpRequest()` (CP URL rules, asset bundles, nav/sidebar, CP template hooks, CP-only user field layouts) with the "defines what it *is*" vs "renders/routes the CP" dividing line; a `php craft shell` detection assertion (`in_array(MyElement::class, …getAllElementTypes(), true)`); and the note that a plugin's own `Gc::EVENT_RUN` hook can't compensate (trashed rows are excluded from element queries by default). Verified against `Gc::hardDeleteElements()` and `Elements::getAllElementTypes()`. Added a Common Pitfalls bullet and Contents entry.
- **`skills/craftcms/SKILL.md`** — two task-routing rows (incl. the "trashed custom elements never get deleted / gc not purging" symptom) and trigger keywords (`EVENT_REGISTER_ELEMENT_TYPES` scope, element/field type registration context, trashed elements never deleted, `gc/run` not purging custom elements, `getAllElementTypes` empty in console, `hardDeleteElements` skips type).
- **`skills/craft-php-guidelines/SKILL.md`** — a Common Pitfalls bullet framing the rule as an `init()`/plugin-structure concern, cross-linked to the `craftcms` skill's `events.md` → "Registration scope".

## 1.7.1 -- 2026-06-30

Fills two confirmed CP-extension documentation gaps, both verified against source — Craft 5 `craftcms/cms` for the PHP/Twig surface, and the Garnish library (read from its bundled source map) for the JavaScript. **(1)** How to render custom UI into an element *edit screen* — the skills already noted that `EVENT_DEFINE_SIDEBAR_HTML` / `EVENT_DEFINE_ADDITIONAL_BUTTONS` exist but gave no markup, so it was easy to build a panel that renders wrong. The headline trap is the two opposite `.meta` treatments: a titled `fieldset` + `.meta` field card vs. the muted `.meta read-only` readout from `Cp::metadataHtml()`. **(2)** The lifecycle and accessibility of *custom overlays/slideouts* built on `Garnish.Base` — the `disable()` gotcha that silences a component's own trigger listeners, the real `trapFocusWithin`/`releaseFocusWithin`/`setFocusWithin` mechanics, and the `aria-hidden` "descendant retained focus" ordering trap (move focus out before hiding). No new skills or files; additions land in existing reference files.

### Changed

- **`skills/craftcms/references/cp-ui-patterns.md`** — new "Element Edit Screen — Sidebar Panels & Toolbar Buttons" section. Covers the two `.meta` treatments and when to use each (titled panel → `<fieldset><legend class="h6">` + plain `.meta` + `.field`/`.input` rows, rendered as a filled `--gray-050` card in the sidebar; key→value readout → `Cp::metadataHtml()` → `<dl class="meta read-only">` with `.data`/`.value` rows, muted and transparent); appending a titled panel from a plugin via `EVENT_DEFINE_SIDEBAR_HTML` (Craft only auto-wraps the element's own `metaFieldsHtml()`, so appended HTML must carry its own wrapper); a `metaFieldsHtml()` override using `Cp::*FieldHtml()` helpers; and the top-toolbar split button via `EVENT_DEFINE_ADDITIONAL_BUTTONS` (`.btngroup` + `.btn.menubtn[data-disclosure-trigger]` + `.menu.menu--disclosure[data-align="right"]`, the required `.menu-item-label` span, `<ul>`/`<li>` items, and Garnish auto-init via `Craft.initUiElements`). Verified against `Element::getSidebarHtml`/`getAdditionalButtons`, `Entry::metaFieldsHtml`, `Cp::fieldHtml`/`metadataHtml`/`disclosureMenu`, `ElementsController::_additionalButtons`, and the rendered CP CSS/markup.
- **`skills/craftcms/references/elements.md`** — the `EVENT_DEFINE_SIDEBAR_HTML` / `EVENT_DEFINE_ADDITIONAL_BUTTONS` entries in the Element Events Reference now document the `DefineHtmlEvent` append pattern (`$event->html`, `$event->sender`), the not-auto-wrapped caveat, and where the toolbar HTML lands, cross-linked to `cp-ui-patterns.md`.
- **`skills/craftcms/SKILL.md`** — added trigger keywords (element edit sidebar panel, `EVENT_DEFINE_SIDEBAR_HTML` markup, split button toolbar, `.meta` vs `.meta read-only`, `metaFieldsHtml` override, `Cp::metadataHtml`, …), four task-routing rows, and the new coverage to the `cp-ui-patterns.md` table row.
- **`skills/craft-garnish/references/class-system.md`** — expanded "Enable / Disable" with the mechanism (`addListener` gates every handler on `this._disabled`) and the pitfall: one `Garnish.Base` instance owning both a persistent trigger and a transient overlay must not call `disable()` to "pause" the overlay (it silences the trigger too — works once, then dies); shows the broken pattern and two fixes (state-flag guard, or separate instances), and why Garnish's own `Modal` can safely `disable()` (its trigger is external). New Common Pitfalls entry.
- **`skills/craft-garnish/references/utilities.md`** — documented what `trapFocusWithin` actually does (binds only `keydown.focus-trap`, wraps Tab between first/last `:focusable`, does **not** redirect programmatic focus or `focusin`, and is **not** auto-released) and `setFocusWithin`'s `.prevent-autofocus` handling; new "Closing an overlay: move focus OUT before hiding" subsection on the `aria-hidden` "descendant retained focus" browser block and the `inert` alternative. New Common Pitfalls entry.
- **`skills/craft-garnish/references/ui-widgets.md`** — a "Building a custom overlay/slideout on Garnish.Base" lifecycle note (don't disable to pause; focus on open; focus-out before hide on close; `this.base()` on destroy) cross-linking `class-system.md` and `utilities.md`; plus a DisclosureMenu "Accessibility & focus" note (it toggles `aria-expanded` + `display`, not `aria-hidden`, and returns focus to the trigger on close).
- **`skills/craft-garnish/SKILL.md`** — added trigger keywords (custom slideout/overlay lifecycle, disable kills listeners, aria-hidden retained focus, `releaseFocusWithin`, `setFocusWithin`, `inert`, …) and two task-routing rows.

## 1.7.0 -- 2026-06-25

Fixes a plugin-knowledge **discoverability** gap surfaced by a real incident: an agent building a Formie application form in a content migration on Craft Cloud never found the curated `formie.md`, because every plugin reference lived under the front-end `craft-site` skill and no skill description routed a back-end task to it. Two root causes — wrong altitude (back-end tasks don't trigger a front-end skill) and no name-based routing — plus a content gap (`formie.md` was 100% front-end). This release adds a dedicated, altitude-neutral **`craft-plugins`** index skill, relocates the 23 plugin references under it, threads plugin trigger keywords into the back-end skills, and expands `formie.md` with a verified programmatic/back-end section. A side benefit: the references are now flat under a skill's `references/` directory, so they are reachable through the `Skills` PHP API (`references()` / `referenceContent()`) for the first time — previously the nested `plugins/` subdirectory and the slash in `plugins/formie` made them invisible to that API (and thus to `craft-cortex`). No breaking changes: no skill was renamed, the move is internal, and skill discovery scans the filesystem.

### Added

- **`skills/craft-plugins/SKILL.md`** — new index/router skill (the 11th skill). Its `description` enumerates all 23 covered plugins plus altitude-neutral trigger verbs (build, configure, style, render, query, import, migrate, deploy, translate, cache, debug), so a task that names a plugin routes here regardless of whether the work is Twig, PHP, content modeling, or deployment. Body is a routing table mapping each plugin to its `references/<plugin>.md`, with primary-altitude tags.
- **`skills/craft-plugins/references/formie.md`** — new **Programmatic & Back-End (PHP / Migrations / Deployment)** section, verified against the `verbb/formie` `craft-5` source (Formie 3.x / Craft 5): forms are DB elements (not project config) and move cross-environment via JSON Import/Export or a content migration; idempotent form creation (`getFields()->createField()`, `FieldLayout`/`FieldLayoutPage`/`FieldLayoutRow` config arrays, `setFormLayout()`, `setNotifications()`, save via the elements service — there is no `saveForm()`, and `FormLayout` is an alias of `FieldLayout`); the ProseMirror-JSON-not-HTML notification-`content` gotcha; single non-localized element + static translation under the **`formie`** category (not `site`); File Upload volume config and renaming via `Submission::EVENT_AFTER_SAVE` (the asset doesn't exist at `BEFORE_SAVE`) with `Notification::$attachFiles`; captcha/caching (`Formie.refreshForCache()` on `onFormieInit`); and the Cloud cache-flush caution. Three claims that couldn't be confirmed from source (Turnstile cache-safety, notification render-language, `attachAssets` semantics) are explicitly flagged rather than asserted.

### Changed

- **Relocated all 23 plugin references** from `skills/craft-site/references/plugins/*.md` to `skills/craft-plugins/references/*.md` (flat). `craft-site`'s plugin table is replaced with a pointer to the `craft-plugins` skill; `amazon-ses.md`'s cross-link to `third-party-integration.md` now resolves to the `craft-site` skill.
- **`skills/craftcms/SKILL.md`** — added back-end plugin trigger phrasings to the `description` (building a Formie form in a content migration, programmatic Formie form/field/notification creation, Formie File Upload volume + rename via `Submission EVENT_AFTER_SAVE`, SEOmatic SEO field in PHP, Feed Me import job, Blitz purge from a service, Imager-X transforms in a queue job) and a directive to load `craft-plugins` for plugin-specific PHP/migration/deployment work.
- **`skills/craft-content-modeling/SKILL.md`** — added triggers for Formie forms as elements vs project config, cross-environment Formie deployment, and multi-site Formie form translation.
- **`.claude-plugin/plugin.json`** — registered `./skills/craft-plugins`; bumped to 1.7.0; reconciled the description to 11 skills.
- **`.claude-plugin/marketplace.json`**, **`README.md`**, **`docs/skills-overview.md`**, **`docs/getting-started.md`**, **`docs/contributing.md`** — reconciled counts to 11 skills; added the `craft-plugins` skill row/section; pointed the "add a plugin reference" contributor workflow at the new location and routing table.

## 1.6.5 -- 2026-06-22

Ships a pending expansion of the Formie reference (`craft-site` skill): multi-page forms, the Formie 3 JavaScript event surface, and calculations/scoring/conditional-outcome patterns.

### Changed

- **`skills/craft-site/references/plugins/formie.md`** — new sections: **Multi-Page Forms** (page tabs/progress, `submitMethod: page-reload | ajax`, ajax incomplete-submission behavior for drop-off analysis, page/next-button conditions, no built-in slide transitions); **JavaScript Events (Formie 3)** (the documented event surface — incl. `onAfterFormieSubmit` firing per-page and on final completion via `detail.nextPageId` — plus the source-verified-but-undocumented `onFormiePageToggle` for per-step dataLayer/GA4 tracking, and GTM notes); and **Calculations, Scoring & Conditional Outcomes** (Symfony Expression Language formulas, the Number-formatting requirement, the client-side/tamperable caveat with server-side recompute via `Submission::EVENT_BEFORE_SAVE`, the no-native-conditional-redirect workaround, and the option-value-vs-label notification gotcha). Plus a Common Pitfalls entry: `onFormieSubmitSuccess` does not exist in Formie 3 — use `onAfterFormieSubmit`.

## 1.6.4 -- 2026-06-22

Field- and cache-correctness pass driven by production debugging sessions on Craft 5 / Craft Cloud, verified against `craftcms/cms` 5.10.5, `nystudio107/craft-seomatic` 5.1.21, and `craftcms/cloud` 3.2.1. Headline items: how Craft 5 actually stores custom field values (`elements_sites.content` JSON keyed by layout-element UID) and why relation fields must be set through the element API rather than the `relations` table; Craft Cloud's two independent cache layers (Craft data cache vs Cloudflare edge) and which command busts each; and a set of drafts/revisions accuracy corrections. Plus content-modeling guidance on the limits of field reuse, an SSR-hydration anti-pattern, integration-test DB-portability guidance, and documentation-hygiene fixes.

### Changed

- **`skills/craftcms/references/elements.md`** — new "Field value storage — and setting relation fields the right way": Craft 5 stores field values in `elements_sites.content` (JSON keyed by the field's **layout-element UID**, not the handle/field UID); for relation fields `dbType()` is JSON and the value is read from that content array, while the `relations` table is a *secondary* `relatedTo`/eager-load index. Writing `relations` directly has zero effect on the rendered value — set via `setFieldValue()` + `saveElement()` (a content migration on Cloud), with multi-site `sourceSiteId` semantics. New trigger + pitfall. Verified against 5.10.5 (`BaseRelationField::dbType/serializeValue/normalizeValue/afterElementSave`, `relations` schema).
- **`skills/craftcms/references/migrations.md`** — added a "field values → element API in a content migration" row; scoped the "no element APIs in migrations" pitfall to *schema-phase* migrations (content migrations correctly use the element API).
- **`skills/craftcms/SKILL.md`** — added triggers for the field-storage topic (`set relation via DB`, `relations table`, `field value empty after DB insert`, `elements_sites.content`, `layout element UID`, `multi-instance field value`, …).
- **`skills/craft-content-modeling/references/infrastructure.md`** — pointed the JSON-by-instance-UID discussion at `elements.md`; rewrote the "move field data in migrations" bullet to mandate the element API over hand-edited JSON/`relations`.
- **`skills/craft-cloud/references/caching-and-edge.md`** — new "Two cache layers: data cache vs edge": the Craft data cache (Redis, survives deploys) vs the Cloudflare edge HTML cache; `clear-caches/*` only clears data caches — only `clear-caches/craft-cloud-caches` (`StaticCache::purgeAll()`) reaches the edge; the `?cb=` / `cf-cache-status` origin-MISS diagnostic with the `cache.rules` caveat. Verified against `craftcms/cloud` 3.2.1.
- **`skills/craft-site/references/plugins/seomatic.md`** — new "Rendered Tag-Data Cache (Runtime Mutation Gotcha)": SEOmatic caches each container's rendered tag-data via `getOrSet` (tagged `seomatic_metacontainer`), re-reading a tag's `include`/`content` only on a cache miss — so runtime tag mutation is a no-op against a warm cache (which survives deploys on Redis, ~always-miss locally under devMode/30s). Two-step fix (`clear-caches/seomatic-metabundle-caches` then `clear-caches/craft-cloud-caches`) and the hard-coded `@` in the `twitter:creator` template. Verified against seomatic 5.1.21.
- **`skills/craft-site/references/javascript-boundaries.md`** — new "SSR-Seed Hydration": always paint the SSR seed on the first frame and reconcile in the background (stale-while-revalidate); don't gate rehydration on "no query string"; watch for artificial loading-flag delays; test the clean path in an isolated browser context.
- **`skills/craft-content-modeling/SKILL.md`** + **`skills/craft-site/references/search.md`** — limits of field reuse: the search index can't distinguish field instances ([documented](https://craftcms.com/docs/5.x/system/searching.html#multi-instance-fields); `summary::daisy` may match a `byline` instance), so apply the single-responsibility test instead of reusing always. Noted that element-query filtering by the overridden handle works — only the search index is instance-blind.
- **`skills/craftcms/references/testing.md`** — integration tests must self-seed every row they depend on (incl. FK parents); a green local run isn't authoritative when the dev DB carries seed data — confirm on CI. Documented the `RefreshesDatabase` transaction-rollback and delete-then-insert pattern.

### Fixed

- **`skills/craftcms/references/drafts-revisions.md`** (verified against `craftcms/cms` 5.10.5) — "Applying Drafts" was wrong: the canonical is validated under `SCENARIO_ESSENTIALS`, not LIVE, so applying a draft does **not** enforce required field-layout content (validate under `SCENARIO_LIVE` yourself to gate promotion). Documented the default draft exclusion (`$drafts = false` → `WHERE draftId IS NULL`) and the `drafts(null)->draftOf(false)` pattern for fetching unpublished drafts; clarified `saveElementAsDraft` validation; corrected the Status-Checking table — `getIsCanonical()` is `!isset($_canonicalId)` and is **true for unpublished drafts**, `getIsUnpublishedDraft()` = `getIsDraft() && getIsCanonical()`, and `getIsDerivative()` is false for unpublished drafts.
- **`skills/craftcms/references/caching.md`**, **`skills/craftcms/references/graphql.md`** — fixed two dead TOC anchors (heading-punctuation slug mismatch).
- **`skills/craft-site/references/boilerplate-routing.md`** — removed a dangling reference to a nonexistent `craft-ds-vision.md` (private-project leak).
- **`skills/craft-cloud/references/caching-and-edge.md`** — added the missing TOC sub-entry for the new section.

## 1.6.3 -- 2026-06-18

Documents a Craft Cloud deploy hazard that self-hosted habits hide — flushing the whole cache from a migration — and corrects the internal `craft up` execution order, previously documented as a two-step "migrations then project config" sequence. The real order (verified against `craftcms/cms` `UpController`) runs the **content** migration track *last*, after project config is applied, so content migrations can rely on YAML-defined schema while plugin/Craft migrations cannot. Also makes the Cloud cache wiring explicit: only the cache uses Redis/Valkey, and only when provisioned — otherwise it falls back to a single MySQL `DbCache` table, which is why a global flush during the Migrate phase (where the old release is still serving live traffic) can deadlock. Separately, documents that reconfiguring Cloud-owned app components (`response`/`session`/`cache`/`queue`/`assetManager` + the DB connection) in `config/app.*.php` collides with the `craftcms/cloud` extension and can return HTTP 500 on every request — and can't be caught locally, since the extension only runs on Cloud. Verified against `craftcms/cloud-extension-yii2` `3.x` `AppConfig.php` and `craftcms/cms` `5.x` `UpController` (deploy/migration items), and the installed `craftcms/cloud` `3.2.1` (`Module.php`, `web/ResponseEventHandler.php`, `AppConfig.php`, `Helper.php`) for the app-component item, on 2026-06-18.

### Changed

- **`skills/craft-cloud/references/extension.md`** — new "Cache, queue, and session wiring" section: the `cache` component uses `RedisCache` only when Valkey/Redis is provisioned (`CRAFT_CLOUD_CACHE_SRV`, then the deprecated `CRAFT_CLOUD_REDIS_URL`) and otherwise falls back to `craft\cache\DbCache` (a MySQL table — Lambda's ephemeral FS rules out `FileCache`); `queue` is `SqsQueue` (**not** Redis); `session` is `DbSession`. Corrects the common "everything's on Redis" misconception. The `cloud/up` step-4 now spells out the internal `craft up` order.
- **`skills/craft-cloud/references/deploy-pipeline.md`** — new "Never flush the whole cache from a migration" subsection under the Migrate phase: during Migrate the previous release still serves live traffic against the shared cache, so a global flush on the `DbCache` fallback can deadlock (MySQL 1205, "Lock wait timeout exceeded") and approach the ≈890s CLI cap. Use targeted invalidation; do full clears as a separate post-deploy Console step. Migrate step-4 now documents the internal `craft up` order.
- **`skills/craft-cloud/references/plugin-development.md`** — new "Don't do synchronous external I/O in save hooks" section: a blocking external call in `Element::EVENT_AFTER_SAVE` / `Elements::EVENT_AFTER_SAVE_ELEMENT` stalls every save and, during a resave or `cloud/up`, serializes network latency into the deploy's CLI cap. Queue the call instead, with a draft/revision/propagating guard.
- **`skills/craft-cloud/SKILL.md`** — three cross-cutting pitfalls (cache flush in migrations; synchronous external HTTP in save hooks; reconfiguring Cloud-owned app components in `config/app.*.php` — collides with the extension's `response`/`session`/`cache`/`queue`/`assetManager` + DB wiring, can 500 every request, with the runtime `EVENT_AFTER_PREPARE` attach as the fix and a "not verifiable locally" caveat), plus a "What's Different" row for app/component config. Folds the former standalone `db.php` pitfall into the app-component principle.
- **`skills/craftcms/references/migrations.md`** — rewrote "Execution order in `craft up`" with the verified six-step sequence and its practical consequence (content migrations run after project config; plugin/Craft migrations before); added the `allowAdminChanges`-off rule (on production/Cloud, don't build project-config-managed schema imperatively in migrations — let `project-config/apply` create it from committed YAML with matching UIDs); new cache-flush pitfall.
- **Stale-reference fix** — `craftcms/cloud-extension-yii2`'s default branch is `3.x`, not `main`; updated the "verified against @main" footers in the touched Cloud reference files.

## 1.6.2 -- 2026-06-10

Patch re-release of 1.6.1. The 1.6.1 artifact was published before its SEOMatic documentation correction landed, and published stable versions are immutable — so the corrected docs ship here as 1.6.2 rather than as a re-tag of 1.6.1. **Use 1.6.2.** The content is the host-independent guidance for managing SEOMatic's DB-backed settings via content migrations described in the 1.6.1 entry below; there are no other changes.

## 1.6.1 -- 2026-06-10

Documents how to manage SEOMatic's **DB-backed** settings via content migrations. SEOMatic's Site Settings (Identity `genericUrl`, social), the robots.txt template, and per-section Content SEO live in the `seomatic_metabundles` table, **not** project config, so they don't sync via project config. The reproducible way to change them is a content migration that edits the JSON columns with MySQL `JSON_SET` and then calls `Seomatic::$plugin->clearAllCaches()`. This is **host-independent** — identical on self-hosted, shared hosting, Servd, Craft Cloud, and locally; it's simply the only option when a host gives you no production CP access.

### Changed

- **`skills/craft-site/references/plugins/seomatic.md`** — new "Managing DB-Backed Settings via Content Migrations" section: the `seomatic_metabundles` table shape (`__GLOBAL_BUNDLE__` per `sourceSiteId` vs two-level `section` bundles — section-level `typeId` NULL and entry-type-level, both matched by `sourceHandle`), a worked content migration, and the `MetaBundles` service methods. Plus two gotchas: the empty-field fallback (`fromField` on an empty field → sitewide duplicate descriptions; fix with `fromCustom` + an object-template fallback chain) and `mainEntityOfPage` (per-page schema type) vs `siteType`/`siteSpecificType` (global identity). Recommends a Twig `<script type="application/ld+json">` partial for complex per-entry structured data. Verified against `nystudio107/craft-seomatic ^5.1.16`. New Common Pitfalls entries surface the same traps.
- **`skills/craft-cloud/references/limitations.md`** — the SEOMatic plugin-compatibility row notes that its DB-backed settings (a general SEOMatic trait, not Cloud-specific) are managed via the same content migration on Cloud, where there's no prod CP access.

## 1.6.0 -- 2026-05-30

Tenth skill — **`servd`** — plus the sixth agent (**`craft-code-reviewer-deep`**), a broad accuracy pass verified against Craft 5.10 source, a cross-skill redundancy cleanup, and a fix for the previously-orphaned `craft-cloud` skill (shipped in the docs but never listed in `plugin.json`, so it never actually loaded). Versioning is now decoupled from Craft minor releases — semver tracks the pack itself, not the Craft version, with the 1.4.x line frozen at Craft 5.9. The reference layer also gained the custom-field-input JS lifecycle (the single most common place CP JavaScript silently breaks), the full hand-built CP edit-screen surface (`asCpScreen()` + `_layouts/cp.twig` regions), condition-builder rendering, and `collect()`-first Twig guidance.

### New

- **`skills/servd/`** — tenth skill covering Servd managed hosting end-to-end: SKILL.md + 6 reference files (`deploy-and-environments`, `asset-storage`, `caching`, `database-and-queue`, `limitations`, `local-dev`). Covers git push-to-deploy and `servd.yaml`, the local/staging/production workflow with uni-directional Project Config sync, the `servd/craft-asset-storage` plugin, Servd static caching with Blitz in reverse-proxy mode, MariaDB/MySQL over an SSH tunnel, backups, the Dedicated Queue Runner, and the ephemeral filesystem.
- **`agents/craft-code-reviewer-deep.md`** — sixth agent (Opus, `xhigh` effort) for high-stakes PRs — release branches, security-sensitive code, migrations, multi-service flows — tracing cross-file data flow and verifying claims against Craft source rather than surface pattern-matching.
- **`skills/craftcms/references/cp.md`** — "Layout regions for an edit screen" (the `content`/`sidebar`/`details`/`footer`/`contextMenu`/`toolbar` regions of `_layouts/cp.twig`, settable as a block or a same-named `{% set %}` var) and "Fuller edit screen via `asCpScreen()`" (the `action`/`redirectUrl`/`errorSummary`/`metaSidebar`/`additionalButtons` method surface on `CpScreenResponseBehavior`). Verified against core source.
- **`skills/craftcms/references/field-types-custom.md`** + **`skills/craft-garnish/references/integration.md`** — the custom-field-input JS lifecycle: `namespaceInputId`/`registerJsWithVars` (a bare input id gets namespaced by the field layout, and the same `inputHtml` renders at many namespaces in Matrix/nested entries), the `Cp::` helper table as the PHP-side equivalent of the `forms.*` macros, and the `appendHeadHtml`/`appendBodyHtml`/`initUiElements` re-init order with destroy discipline for document/window-bound listeners.
- **`skills/craftcms/references/cp-ui-patterns.md`** — rendering a condition builder in a CP template via `getBuilderHtml()`/`Conditions::createCondition()`, the zero-arg `BaseConditionRule::inputHtml()` (distinct from a field type's), and a dedicated form-field tip/warning section.
- **`skills/craft-twig-guidelines/SKILL.md`** — `collect()`-first filtering/mapping guidance (bare Twig/Craft array filters don't chain and shouldn't be mixed with Collection methods; there is no `|indexBy` filter) and a safe-output/inline-asset section (`|t`, `|purify` vs `|raw`, `|explodeClass`/`|explodeStyle`, `{% js %}`/`{% css %}` via the View).
- **`skills/craft-site/references/twig-collections.md`** — a greatest-n-per-group recipe (one entry per author) via Collection `.unique('authorId')` rather than a SQL `GROUP BY`, since Craft 5 authors live in the `entries_authors` junction with no `authorId` column to group on.
- **`skills/craft-site/references/plugins/vite.md`** — `nystudio107/craft-vite` plugin reference.

### Changed

- **Accuracy fixes verified against Craft 5.10 source and upstream plugin docs** — `canView`/`canSave`/`canDelete` are public, not protected (protected would fatal); `getContentColumnType()` was removed in Craft 5, use the static `dbType()` (and its no-column return is `null`, not `false`); `inputHtml()` returns `string`, not `?string`; `BaseRelationField::elementType()` is `public static`; `revertToRevision()` requires `$creatorId` and `saveElementAsDraft()` returns `bool`; corrected `reassignEntries()` signature; replaced a fabricated `TestCase::graphql()` with `Gql::executeQuery()`; removed a nonexistent `'craft'` webpack external and fixed the `MixedInput` method list, `Craft.Slideout` superclass, and a phantom `dropTarget` event; categories/tags/globals are deprecated, not CP-disabled; `minAuthors` defaults to 1; corrected the Team edition and `entrify` global-set options; Cloud `artifact-path` defaults to webroot, not the whole project; `resave/all` (not `search/reindex`); `App::mailerConfig()` for SES; fixed an inverted `<picture>` fallback; corrected the Colour-Swatches property API, Embedded Assets `embed.html`, Imager-X vendor (`spacecatninja`), Hyper FQCN link type, and Timeloop limit default. Also fixed the `forms.multiselectField` macro casing and that the CP nav event lives on `craft\web\twig\variables\Cp`, not `craft\helpers\Cp`.
- **`skills/craft-php-guidelines/`** — reframed the `=========` separators, method-level `@author`, and `@param` casing as deliberate house style that diverges from Craft core (dash separators, class-only `@author`); softened the overstated "match over switch — always" to the actual guideline.
- **Cross-skill redundancy cut** — `craft-twig-guidelines` collapses `collect()`/class-collection duplication to pointers into `craft-site`; `tooling.md` is now the canonical ECS/PHPStan config (deferred from `quality.md`); `craftcms/caching.md` converts legacy array config to the fluent `GeneralConfig` API; `craft-site/blitz.md` trimmed to the integration surface; `ddev` documents built-in Mailpit (not an add-on), project bootstrap, `ddev launch`, the `ddev share` ngrok note, and env-var injection.
- **`agents/`** — explicit effort levels on the five existing agents (`high`; `xhigh` for the planner).
- **`skills/craft-site/references/element-partials.md`** — native attributes (`entry.author`, an asset's `uploader`, a user's `photo`) return the element directly, so `.eagerly()` throws; cover them with `.with()` on the outer query instead.
- **`.claude-plugin/plugin.json`** — registered the orphaned `craft-cloud` skill and added `servd` to the skills array (both now actually load).
- **README, `docs/skills-overview.md`, `docs/getting-started.md`, `docs/agents.md`, `.claude-plugin/marketplace.json`, `craft-project-setup` banner** — reconciled counts to 10 skills, 105 reference files, 6 agents, 23 plugin references; documented `craft-code-reviewer-deep`; grouped README example prompts by domain; added the deep-reviewer and Vite rows; fixed the Imager-X vendor; added Servd hosting detection (`servd.yaml` / `servd/craft-asset-storage` / `SERVD_*` env vars), monorepo detection, and a hybrid merge strategy to `craft-project-setup`.
- **`bin/release.sh`** — reconciled the header comment to the decoupled versioning policy (pack-driven semver, not Craft-minor-mirroring).
- **CI** — the GitHub Release `--latest` flag is now derived from commit reachability instead of publish order.

## 1.5.3 -- 2026-05-28

Ninth skill — **`craft-cloud`** — covering Pixel & Tonic's serverless hosting platform end-to-end. Cloud was previously scattered across one-line mentions in five files (a deployment table row, an image-transform note, a migration cache warning, the `craft setup/cloud` command, a couple of image-preset pointers). That fragmentation works as long as you're already self-hosting and Cloud is "another option"; it falls apart the moment a project actually ships on Cloud, where the differences from self-hosted Craft are substantial enough to be its own knowledge surface. The new skill consolidates the platform's full surface — `craft-cloud.yaml`, the Build → Migrate → Release pipeline, the `craftcms/cloud` extension, edge image transforms, edge static caching with `cache.rules` + ESI, MySQL 8 / Postgres 15 constraints, plugin Cloud-compatibility requirements, and the self-hosted → Cloud migration — verified against `craftcms.com/docs/cloud/` and the `craftcms/cloud-extension-yii2@main` source. Authored content covers gaps the docs leave open (mail strategy, log strategy, plugin compatibility matrix, DDEV parity recipe) and is clearly marked as community knowledge rather than Pixel & Tonic-blessed.

### New

- **`skills/craft-cloud/SKILL.md`** — frontmatter with Cloud-specific triggers (`craft-cloud.yaml`, `cloud.esi()`, `App::isEphemeral()`, `CRAFT_EPHEMERAL`, `edge.craft.cloud`, etc.), companion-skill notes for `craftcms` + `craft-site` + `ddev` + `craft-php-guidelines`, a "What's different on Cloud vs self-hosted" decision table (14 rows), 14 cross-cutting pitfalls, and routing into 12 reference files.
- **`skills/craft-cloud/references/config-file.md`** — full `craft-cloud.yaml` key reference verified against `craftcms.com/docs/cloud/config`. Documents every key (`php-version`, `node-version`, `node-path`, `npm-script`, `artifact-path`, `app-path`, `webroot`, `cache.rules`, `redirects`, `rewrites`) with worked examples. `cache.rules` syntax matches the docs' actual `pattern` / `query-string.mode` / `query-string.keys` / `session` shape — duration is set in the response, not in cache.rules.
- **`skills/craft-cloud/references/deploy-pipeline.md`** — Build → Migrate → Release pipeline, On Push vs Manual triggers, 15-minute build cap, build-time system vars (`CRAFT_CLOUD_PROJECT_ID`, `CRAFT_CLOUD_ENVIRONMENT_ID`, `CRAFT_CLOUD_BUILD_ID`, `CRAFT_CLOUD_CDN_BASE_URL`, `CRAFT_CLOUD_ARTIFACT_BASE_URL`, `GIT_SHA`, `NODE_ENV=production`), runtime env vars in Console (including write-only vars), failed-deploy semantics (no rollback, prior version stays live).
- **`skills/craft-cloud/references/extension.md`** — `craftcms/cloud` package internals, source-verified against `craftcms/cloud-extension-yii2@main`. Includes the **actual** `cloud/up` command sequence (read from `UpController.php`): triggers `EVENT_BEFORE_UP`, runs `setup/php-session-table`, runs `setup/db-cache-table`, runs `up` if Craft is installed (migrations + project config), purges the static cache gateway, triggers `EVENT_AFTER_UP`. Documents `App::isEphemeral()` patterns, the Path service for transient writes, `cloud.esi(...)` Twig helper with verified signature (`(template, variables = {})` — template path first, scalar variables only), the filesystem-type table (`AssetsFs`, `BuildArtifactsFs`, `BuildsFs`, `CpResourcesFs`, `StorageFs`, `TmpFs`), and the auto-handled `sendContentAsFile()` upload + 302 redirect to a pre-signed S3 URL.
- **`skills/craft-cloud/references/assets-and-transforms.md`** — Cloud filesystem type (mandatory Subpath, `aws s3 sync` migration pattern with the required `assets/` URL segment), edge image transforms (70MB / 100MP / 12,000px / 1,600px AVIF / 50MP animated limits, `stretch` mode = `object-fit: cover` semantics, automatic WEBP/AVIF content negotiation, no template changes required).
- **`skills/craft-cloud/references/database.md`** — MySQL 8.0 / Postgres 15 (no MariaDB), `tablePrefix` unsupported, auto-wired connection (don't touch `db.php` or `CRAFT_DB_*`), nightly + on-demand backups, restore commands per engine (Postgres custom format requires `pg_restore` with `--no-owner --clean --single-transaction --if-exists --no-acl`).
- **`skills/craft-cloud/references/caching-and-edge.md`** — full `cache.rules` syntax with first-match-wins ordering, opt-outs (`{% expires %}` with no duration, `setNoCacheHeaders()`), `asyncCsrfInputs` force-enabled, the `cloud.esi(...)` constraint set (scalar variables only, no parent Twig context inheritance, `text/html` and `text/plain` responses only, nesting strongly discouraged), tag-based auto-invalidation matching Craft's cache tag system.
- **`skills/craft-cloud/references/domains.md`** — DNS setup (`_cf-custom-hostname` TXT ownership, certificate validation CNAME + 2 TXT records, CNAME to `edge.craft.cloud` for subdomains, two A records for apex when CNAME flattening isn't available), Orange-to-Orange Cloudflare configuration, preview URL format (`project-{handle}-environment-{prefix}.preview.craft.cloud`), auto SSL via Cloudflare, `www` not auto-added.
- **`skills/craft-cloud/references/commands-and-cron.md`** — Console command runner (255-char cap after `craft`, 15-minute timeout, no interactive prompts, no shell interpolation/piping, 6-month history retention), scheduled commands (hourly minimum, max 5 per environment, can't be edited in place), queue jobs auto-processed (don't schedule a runner — explicit anti-pattern), 15-minute per-job cap with batched-job pattern for longer work.
- **`skills/craft-cloud/references/plugin-development.md`** — full Cloud-compatible plugin checklist: Craft 4.6+ minimum, asset bundles with alias-based `sourcePath` (no runtime publishing, instantiate without DB access, composer `type: craft-plugin`), `App::isEphemeral()` gating, Path service for transient writes, `Craft::info/warning/error()` for logs (never files), 15-min queue budget with `BaseBatchedJob`, **mandatory `csrfInput()` function** (raw token output can leak tokens across users behind the edge cache), cookie-free design on cacheable requests, auto-handled `sendContentAsFile()`, asset-select preference over direct uploads, "Tested on Craft Cloud" badge.
- **`skills/craft-cloud/references/migration.md`** — self-hosted → Cloud cutover sequence: pre-migration audit table (Craft version, MariaDB, table prefix, custom `db.php`, local filesystems, third-party S3 plugins, mail adapter, ImageOptimize / Imager-X, `.htaccess`, custom queue runners, scheduled cron, forked repos, file-based logging), Phase 1 code/config, Phase 2 DB export/import per engine, Phase 3 asset sync via `aws s3 sync`, Phase 4 deploy + verify on preview URL, Phase 5 DNS cutover with maintenance mode, rollback path (DNS-only — no in-platform timeline fork), post-migration cleanup.
- **`skills/craft-cloud/references/local-dev.md`** — DDEV recipe matching Cloud's PHP/DB versions, the Cloud extension's local no-op behavior (leave it installed), `CRAFT_DB_*` env-var pattern instead of `db.php`, database restore commands per engine, optional `CRAFT_EPHEMERAL=true` for testing ephemeral code paths locally, what *not* to mirror locally (edge caching, edge transforms, queue auto-processing).
- **`skills/craft-cloud/references/limitations.md`** — documented unsupported features (consolidated from compatibility + quotas + FAQ), force-enabled settings (`asyncCsrfInputs`), runtime caps (60s web timeout, 6MB response, 200MB upload, 15-min build/CLI/queue), plan quotas (Team: 2 envs / 10GB / 250GB; Pro: 3 envs / 20GB / 500GB), **authored-content gaps clearly marked as community knowledge**: mail recommendations (Postmark, SES, SendGrid, Resend, plain SMTP), log strategy (Console output is the de-facto surface; route to external service via Monolog for persistent ops logs), per-PR preview workarounds, rollback pattern, plugin compatibility matrix (ImageOptimize: don't use; Imager-X: don't use for transforms; Blitz: redundant; SEOmatic, Sprig, Formie, CKEditor, Commerce, Typesense/Algolia: work; Freeform, Schematic, file-writing plugins: verify).

### Changed

- **`skills/craftcms/SKILL.md`** — added `craft-cloud` to the Companion Skills list with auto-load condition (`craft-cloud.yaml` at repo root or `craftcms/cloud` in `composer.json`). Added four task examples to the routing list ("Make a plugin Cloud-compatible", "Deploy a Craft project to Cloud", "Migrate a self-hosted Craft site to Cloud", "Why does my plugin's file write silently fail on Cloud?").
- **`skills/craft-site/SKILL.md`** — same companion-skill addition, framed for front-end concerns (edge caching, ESI, transform constraints, `csrfInput()` requirement).
- **`skills/craft-project-setup/SKILL.md`** — Cloud detection added in both signal lists: `craft-cloud.yaml` at repo root under Project Structure Signals, and `craftcms/cloud` in composer.json under Dependency Detection. The "Step 2: Ask clarifying questions → For all types" section now also asks about the hosting target when neither signal is present, so fresh projects planning to deploy to Cloud (before `craft-cloud.yaml` exists) get the Cloud context baked into the generated CLAUDE.md instead of needing a second setup pass. Generated project CLAUDE.md loads `craft-cloud` as a companion whenever Cloud is the detected or chosen hosting target.
- **`agents/craft-code-reviewer.md`** — new "Cloud compatibility" review section, conditional on three detection signals (`craft-cloud.yaml`, `craftcms/cloud` in composer.json, or "Hosted on Craft Cloud" in project CLAUDE.md). Severity-tagged checks mapped from the new skill's `plugin-development.md` checklist: Critical (raw CSRF token output → token leakage via edge cache, runtime asset publishing, `tablePrefix` in config, MariaDB references, unwrapped `db.php`), Important (file writes without `App::isEphemeral()`, asset bundles with hardcoded `sourcePath`, asset bundles with DB access in `init()`, file-based logging, queue jobs without batching for large datasets, redundant scheduled queue runner), Suggestion (cookies/sessions on cacheable requests, `.htaccess` in repo, `devMode`/`allowAdminChanges` in production-equivalent config, hardcoded `sendmail`). The section is skipped silently for self-hosted projects so the checks don't generate noise on Forge/Servd/bare-metal reviews.
- **`skills/craftcms/references/deployment.md`** — expanded the one-line Craft Cloud row in the hosting-platforms table into a pointer to the new skill, noting that none of the patterns in `deployment.md` apply directly because Cloud's pipeline is structurally different.
- **`skills/craftcms/references/migrations.md`** — cross-references to the new skill on the two existing Cloud mentions (the `TRUNCATE cache` pitfall and the "applies to every deployment" framing).
- **`skills/craftcms/references/console-commands.md`** — expanded the `craft setup/cloud` row to point at `craft-cloud` skill's `extension.md` and `migration.md`.
- **`skills/craft-site/references/plugins/image-optimize.md`** — the existing "Don't use ImageOptimize on Cloud" pitfall now cross-references the new skill's transform-limits and plugin-compat sections.
- **`skills/craft-site/references/image-presets.md`** — cross-reference to the new skill in the Cloud-transforms strategy row.
- **`README.md`** — added `craft-cloud` row to the skills table; updated counts from "8 skills, 86 reference files" to "9 skills, 117 reference files"; updated docs-table line.
- **`docs/skills-overview.md`** — added full `craft-cloud` section between `craft-project-setup` and "Skill Boundaries at a Glance"; updated headline count.
- **`.claude-plugin/plugin.json`** and **`.claude-plugin/marketplace.json`** — descriptions updated to mention Craft Cloud and "9 skills"; marketplace keywords now include `craft-cloud` and `serverless-hosting`.

## 1.5.2 -- 2026-05-21

Documents Craft's reserved CP DOM IDs — a footgun surfaced from a real plugin build where a tab pane defined as `<div id="notifications">` collided with Craft's toast container (`<div id="notifications" role="status">`). Craft's CP JavaScript caches chrome refs via `$('#foo')` during `Craft.CP` init and returns the first match in DOM order, so a plugin element reusing one of these IDs silently hijacks notification toasts, ARIA modal masking, or tab/layout wiring. The result is "not quite Craft" symptoms — toasts that stop appearing, modal screen-reader isolation that leaks, panes that render in the wrong layout region — without any error to grep for. Verified against `craftcms/cms@5.10` (`src/web/assets/cp/src/js/CP.js`, `src/templates/_layouts/cp.twig`, `src/web/assets/garnish/src/Garnish.js`).

### New

- **craftcms / cp.md — "Reserved DOM IDs" section.** Categorized list of every `#id` Craft's CP JavaScript looks up directly, grouped outer-to-inner to match the CP layout flow: Layout regions, Notifications & a11y, Global header & nav, Page header, Content pane, Sidebar / details, Footer. Documents the failure mode (`$('#foo')` returns the first DOM match), the symptoms, and the "how to apply" rule for tab keys, pane containers, and slideout/HUD roots. Includes a wrong/right code example for tab-key naming and a cross-reference to Garnish's modal background masking (`hideModalBackgroundLayers()`'s `.not('#notifications')` exception is exactly why `#notifications` is reserved).
- **craftcms / cp.md — Common Pitfalls entry + tab-key callout** on the Anchor-based tabs subsection. Surfaces the rule at the two most likely entry points so a reader picking tab keys or scanning the pitfalls list sees the warning before hitting the section.
- **craft-garnish / integration.md — Common Pitfalls entry.** Brief warning for plugin CP-JS authors that `Craft.CP` caches chrome refs by ID during init; points at the canonical list in `craftcms/cp.md`.
- **craft-garnish / utilities.md — ARIA & Focus Management note.** Explains why `Garnish.hideModalBackgroundLayers()` excludes `#notifications` from its mask, and the consequence for plugin authors: a body-level plugin element with `id="notifications"` also escapes the mask, breaking the modal's screen-reader isolation.

### Changed

- **craftcms / cp.md — `asCpScreen()` tabs example.** Renamed the example tab keys from `content` / `settings` to `itemContent` / `itemSettings`. `#content` is itself a reserved CP DOM ID (the main content pane), so the previous example demonstrated exactly the collision the new Reserved DOM IDs section warns against.

## 1.5.1 -- 2026-05-18

Correctness patch for v1.5.0. The new Deletion Blockers section and the `heading()` Twig helper documentation shipped with API signature errors — verified against `craft/cms@5.10.1` source after the fact. Code examples in those sections would have failed at runtime if a reader copy-pasted them. This patch fixes the signatures, framings, and a small consistency issue around the `Craft.cp` JS singleton.

### Fixed

- **craftcms / elements.md — Deletion Blockers section.** Rewrote the three code examples and surrounding prose to match the actual upstream API:
  - `deletionBlockers()` is a **static** method taking `(ElementCollection $elements, bool $hardDelete)` — was documented as an instance method using `$this->id`. The override pattern now correctly uses `parent::deletionBlockers($elements, $hardDelete)` and operates on the passed collection.
  - `RelationDeletionBlocker` constructor is positional `(string $sourceElementType, ElementCollection $elements, bool $hardDelete, array $config = [])` — was documented as taking a config array with keys `element`/`count`/`message`. The blocker computes `relationCount` internally in `init()`; no manual count is passed. The new example uses named-argument syntax for readability.
  - `EVENT_DEFINE_DELETION_BLOCKERS` listener — was accessing `$event->sender` for the element under deletion, but `$event->sender` is the **class name** for static-context events. Corrected to use `$event->elements` (the `ElementCollection`) and `$event->hardDelete` (the bool flag).
  - New "Method Signature" subsection up front clarifies the static-method shape before the worked examples land.
- **craftcms / elements.md — `ElementHelper::belongsToCanonicalOwner()` signature.** Was documented as `(ElementInterface $element): bool`; actual signature is `(NestedElementInterface $element, ElementInterface $owner): bool` — two args, first is `NestedElementInterface`. Updated the description to match the actual semantics: "true when `$element`'s primary owner is `$owner` (or `$owner`'s canonical version)."
- **craft-twig-guidelines / SKILL.md — `heading()` helper.** Rewrote the section. Was documented as "auto-incrementing" with `heading('Page title', { class: '...' })` examples — neither was correct. Actual signature is `headingFunction(int $level, array|string $attributes = '')`; the first argument is an **explicit int level** (1-6), not a tracked counter. Verified against PR #18524 description and `craft/cms@5.10.1` `src/web/twig/Extension.php`. Corrected examples use `heading(2, 'Section title')` and the bound shortcuts `h1()…h6()` that only take attributes. Removed the false "tracks the current heading level" framing.

### Changed

- **craftcms / cp-components.md — `Craft.CP` → `Craft.cp` consistency.** The Queue Completion Event paragraph mixed `Craft.CP` (prose) and `Craft.cp` (code example). Source consistently uses `Craft.cp` (the singleton instance); `Craft.CP` is the class definition. Both prose and code now use `Craft.cp`.
- **craftcms / elements.md — Contents TOC.** Added the missing entries for `5.10 Element Query and Save Utilities` and `Deletion Blockers (5.10+)` sections that landed in 1.5.0 without making it into the file's own TOC.
- **craftcms / elements.md — Renamed `5.10 Element Additions` section to `5.10 Element Query and Save Utilities`.** Disambiguates from the much larger `Deletion Blockers (5.10+)` section further down the file. The smaller section is plumbing utilities; the larger one is a substantive subsystem.

## 1.5.0 -- 2026-05-15

Opens the 1.5.x line — the Craft 5.10 realm — per the versioning policy that landed alongside this release (see `README.md` → Versioning). This is the Craft 5.10 + CKEditor 5.x ecosystem catch-up: the new deletion-blocker subsystem, Twig 3.24 surface, `SecFetchSiteFilter` CSRF alternative, `DefaultableFieldInterface`, element-query and CP-JS additions, and a full CKEditor plugin 5.x reference rewrite covering plugin 5.0.0 through 5.6.0. The CKEditor 5.0.0–5.5.0 content is also on 1.4.x (cherry-picked into 1.4.9) since it works on Craft 5.9; the plugin 5.6.0 reference-deletion-blocker integration is 1.5.x-only because it requires Craft 5.10. Craft 5.10 also carries security fixes (one high-severity RCE, two moderate) — upgrading production sites is the right call.

### New

- **README.md → Versioning section** + **bin/release.sh policy comment**. Documents the minor-version-mirrors-Craft-minor mapping (1.4.x = Craft 5.9 realm, 1.5.x = Craft 5.10, 1.6.x = 5.11, etc.), the dual-maintenance commitment for both lines, the `1.4.x` branch convention, and the cherry-pick workflow for cross-line content. `bin/release.sh` now prints the current branch in its "git push" hint (was hardcoded `main`) — important now that releases tag from multiple branches.
- **craftcms / elements.md — "Deletion Blockers (5.10+)" section.** Covers the new subsystem end-to-end: implementing `deletionBlockers()` on your own element (with `RelationDeletionBlocker` example), hooking `Element::EVENT_DEFINE_DELETION_BLOCKERS` to register blockers on third-party elements (worked `User` example), extending `BaseDeletionBlocker` for custom blocker classes, the bulk reassignment primitive (`Entries::reassignEntries()`), and the `ReplaceRelations` queue job. Closes with the deprecation list — `UsersController::EVENT_DEFINE_CONTENT_SUMMARY`, `DefineUserContentSummaryEvent`, `User::$inheritorOnDelete`, `DeleteUsers` action, `Craft.DeleteUserModal` JS — and the migration path: move any user-deletion content summaries to the new element-type-agnostic event.
- **craftcms / controllers.md — "Sec-Fetch-Site Filter (5.10+)" section.** New `craft\filters\SecFetchSiteFilter` Yii `ActionFilter` for opt-in `Sec-Fetch-Site` origin verification on non-safe methods. Covers attachment via `behaviors()` with action scoping, the `$originOnly` / `$allowSameSite` / `$safeMethods` defaults, when to use it (internal AJAX endpoints) and when not (webhook endpoints, non-browser API clients). Framed as a supplement to CSRF, not a replacement.
- **craftcms / field-types-custom.md — "Defaultable Fields (5.10+)" section.** Documents `craft\base\DefaultableFieldInterface` and its single `getDefaultValue(): mixed` method, paired with the new `--to-default` flag on `resave/*` console commands. Includes the operator invocation (`ddev craft resave/entries --to-default --with-fields=…`) and a clarification on when to implement it (existing-element backfills only — `normalizeValue()` still handles new-element initialization).
- **craftcms / cp-components.md — slideout reload + queueCompleted event.** New `Craft.CpScreenSlideout::reload()` method that re-fetches a slideout's HTML in place (used internally for cross-tab edit sync; also useful after async work that mutates the element). New `Craft.CP` `queueCompleted` event that fires when the last running queue job finishes — useful for CP screens that want to refresh themselves after long-running batch jobs (resave, propagation, import).
- **craftcms / elements.md — "5.10 Element Additions" section.** Covers `ElementQueryInterface::collectIds(): Collection` (Laravel-style chainable counterpart to `ids()`), `ElementInterface::setDirtyFieldTracking(bool)` (for programmatic saves where dirty-tracking side effects need to be suppressed), `ElementHelper::belongsToCanonicalOwner()`, and `ElementActionInterface::getTriggerId()`.
- **craft-twig-guidelines / SKILL.md — Twig 3.24 surface.** Flipped the nullsafe operator rule (Craft 5.9 carried Twig 3.21 which didn't support `?.`; Craft 5.10 carries Twig 3.24 which does — use it for deep chains, not single-property access). New `heading()` / `h()` / `h1-h6()` subsection for auto-incrementing heading helpers in composable layouts. New "Filter Additions" subsection covering `|number locale`, `|time/datetime withTimeZone`, and `|timestamp` returning "now" for null/empty. `tag()` second-argument string shortcut noted inline.
- **craftcms / graphql.md — Craft 5.10 Additions section.** `delete*` mutations now accept a `hardDelete: Boolean` argument (default `false`) that bypasses soft-delete. Assets' `url` field's `immediately` argument is no longer deprecated — that earlier deprecation was reversed in 5.10.
- **craft-content-modeling / SKILL.md — `Section::$minAuthors`.** New section property (default 0) — enforces a minimum number of authors per entry. Combine with `maxAuthors` to define an exact range. Validated on save; `minAuthors > maxAuthors` is rejected.
- **craft-site / plugins/ckeditor.md — major rewrite for plugin 5.0.0–5.6.0.** Field Settings table enumerating every settable property (`$toolbar`, `$headingLevels`, `$imageMode`, `$imageEntryTypeUid`, `$imageFieldUid`, `$advancedLinkFields`, `$fullGraphqlData`, `$jsFile`, `$cssFile`) + `getJson()`/`setJson()` accessors. New sections for: Config as Files (5.3.0+), Image Mode (5.0.0+, `IMAGE_MODE_IMG` vs `IMAGE_MODE_ENTRIES` + drag-and-drop upload), Link Configuration (5.0.0+ rebuilt modal + `$advancedLinkFields`), GraphQL Mode (`$fullGraphqlData`, `CkeditorData` vs `CkeditorMarkup` — actually 4.8.0 but previously undocumented), Fullscreen Toolbar Item, Value Helpers (`FieldData::getEntries()`, `Markup::getMarkdown()`, `Markup::getPlainText()` — also 4.8.0). The "Extending with Custom Plugins" section is a full rewrite for the **breaking** ES-module registration pattern in 5.0.0 (`BaseCkeditorPackageAsset::$namespace`, `CkeditorConfig::registerPackageAsset()`). The 5.0.0–5.5.0 portion of this rewrite is also on 1.4.x via cherry-pick (v1.4.9).
- **craft-site / plugins/ckeditor.md — "Reference Deletion Blocker (5.6.0+ — requires Craft 5.10)" section.** Plugin 5.6.0 hooks into Craft 5.10's deletion-blocker subsystem via `craft\ckeditor\deletionblockers\ReferenceDeletionBlocker` and a new `ckeditor_references` table. Documents the required upgrade step: `ddev craft resave/all --with-fields=…` to backfill the references table after upgrading. Also covers the `removePlugins` config being respected as of 5.6.0 (silently ignored before). 1.5.x-only section.

### Changed

- **craftcms / elements.md — Common Pitfalls (5.10 breaking shapes).** Three new entries: `PopulateElementEvent::$row` no longer carries `fieldValues` / `generatedFieldValues` (moved to new `$content` property — silent breakage for any handler reading those keys); entry `postDate` no longer auto-set to `dateCreated` (null until saved as enabled — sites filtering on `postDate :notempty:` see different behavior); relation-field queries now respect the parent query's target sites (cross-site relation queries need explicit `->site('*')`).
- **craftcms / controllers.md — Common Pitfalls.** New entry: `AppController::actionResourceJs()` is removed in 5.10. Plugins that loaded JS through the cross-domain proxy must migrate to normal asset bundles.
- **craft-twig-guidelines / SKILL.md — `is empty` / `|default` on Models pitfall.** Craft 5.10 treats any `yii\base\Model` as non-empty regardless of property values. Means `{% if entry is empty %}` is always false and `{{ user|default('Guest') }}` always renders the user object. Check specific properties: `{% if entry.title is empty %}`.
- **craftcms / console-commands.md — `--to-default` resave flag.** Added to the common resave flags list.
- **agents / craft-site-builder.md — nullsafe rule flipped.** Was "Never `?.`" (correct for Craft 5.9 / Twig 3.21); now "`?.` is available on Craft 5.10+ — use it for deep chains, not single-property access."

## 1.4.8 -- 2026-05-15

Tightens the plugin-class conventions added in 1.4.7 after they surfaced gaps in a real plugin review. Three additions: a hard prohibition on shipping `src/Plugin.php` / `class Plugin` (with the multi-plugin-source-tree rationale that makes it not just a style nit), the `assert($component instanceof Type)` narrowing pattern on service getters (required for PHPStan level 8 since Yii's `Component::get()` returns `?object`), and a "trait owns the `@property` map, main-class docblock describes responsibility" rule that prevents the drift mode where a docblock says "wires three services" while the code has nine. Also: a code-reviewer file-organization checklist so these conventions get caught at review time instead of slipping through.

### New

- **craftcms / architecture.md — Plugin Class Structure additions.** "Renaming an Existing Plugin" subsection with the mechanical migration recipe (`git mv`, sweep references with `grep -rln`, update `composer.json` `extra.class`, run PHPStan as safety net) for plugins that shipped with `src/Plugin.php`. The Trait Split worked example now shows the `assert($component instanceof Xxx)` pattern in each getter with an inline explanation of why it's load-bearing — Yii's `Component::get()` is declared `?object`, so PHPStan level 8 can't resolve `getItems(): Items` without the assertion. The main-plugin-class example now carries a class-level docblock that describes the plugin's responsibility ("Forum — discussion threads, posts, and moderation for Craft 5") rather than enumerating services, with the rationale that any service list in the docblock drifts the moment a service is added or removed. Explicit "no `@property-read` tags on the main class — one source of truth, the trait" rule added.
- **agents / craft-code-reviewer.md — "File organization (PHP plugins)" section** between access-control checks and Twig checks. Seven bullets with severity tags: any `src/Plugin.php` in diff → Critical; file/class name disagreeing with `composer.json` `extra.class` → Critical; services accessed via `@property-read` on the main class instead of through a `ServicesTrait` → Important; getters without `assert($component instanceof Type)` → Important (fails PHPStan level 8); duplicate `@property-read` on main class when the trait already declares `@property` → Suggestion; main-class docblock that enumerates services → Suggestion; `init()` longer than ~20 lines wiring events directly → Important.

### Changed

- **craftcms / architecture.md — Entry Class Naming rationale strengthened.** Promoted the "rename `Plugin.php`" guidance from a passive instruction to a hard rule with explicit framing: "Never ship a plugin as `src/Plugin.php` / `class Plugin`" plus the multi-plugin-source-tree explanation (every plugin's main class would otherwise be `Plugin`, distinguished only by namespace alias — ambiguous, grep-unfriendly). Previously the rule was buried in a single sentence; now it leads the subsection with rationale.
- **craftcms / plugin-vite.md — VitePluginService example aligned.** The `### 3. ServicesTrait Registration` worked example now uses the same trait pattern as the new architecture-doc example: `@property VitePluginService $vite` on the trait docblock, a typed `getVite(): VitePluginService` accessor with `assert($component instanceof VitePluginService)` narrowing. Cross-link added back to `architecture.md → Plugin Class Structure` for the full rationale.
- **project-template + plugin-template rules.** Both `scaffolding.md` and `architecture.md` variants updated to surface the three new rules in bullet form: the "never `src/Plugin.php`" framing with rationale, the `assert()` narrowing requirement on getters, the "trait owns `@property` tags" rule, the 2+ services threshold for adopting the trait, and the "main-class docblock describes responsibility, not services" rule.

## 1.4.7 -- 2026-05-13

Closes two scaffolding gaps that surfaced during a real plugin build, and runs a vendor-neutrality audit across the skills. The scaffolding gaps: the plugin entry-class naming convention (`src/Plugin.php` / `class Plugin` from the Craft generator doesn't match what any shipped plugin uses — the file and class should match the handle in PascalCase) and the `ServicesTrait` / `PluginTrait` split that keeps the main plugin class a thin orchestrator instead of accumulating `_register*` wiring inline. Both conventions are visible in every shipped Craft plugin but weren't documented anywhere a scaffolding pass would inherit them. The audit pass distinguishes load-bearing vendor mentions (composer-package detection rules, dedicated plugin reference files, FQN class references) from gratuitous ones, and strips the gratuitous ones.

### New

- **craftcms / architecture.md — "Plugin Class Structure" section** added before "Services" in the TOC. Entry Class Naming subsection documents the handle-in-PascalCase rule (`forum` → `Forum.php` / `class Forum`; `userProfile` → `UserProfile.php` / `class UserProfile`), the `composer.json` `extra.class` requirement, and the explicit rename step away from the generator's default `src/Plugin.php`. Trait Split subsection covers `src/services/ServicesTrait.php` (producer-side: `static config()` + typed `getX(): X` accessors + `@property X $name` docblocks for PHPStan/IDE magic-property typing) and `src/base/PluginTrait.php` (private `_register*` methods plus `getSettingsResponse()`, `getReadOnlySettingsResponse()`, `createSettingsModel()` lifecycle overrides), with both the trait body skeleton and a consumer-side plugin class as worked examples. The standalone `### Registration via ServicesTrait` subsection that used to live under `## Services` was folded in — redundant once the new section covered the producer side.
- **project-template + plugin scaffolding rules — entry-class and file-placement rules** added to both `.claude/rules/scaffolding.md` variants. Three rule clusters: rename the generator's default `Plugin.php` and `composer.json` `extra.class` to match the handle, place new services in `src/services/` with their typed getters in `ServicesTrait::config()`, and route new event listeners / URL rule registration / plugin lifecycle overrides through `src/base/PluginTrait.php` so the main plugin class stays a thin shell.

### Changed

- **project-template + plugin architecture rules — ServicesTrait/PluginTrait bullets.** The two new bullets in `.claude/rules/architecture.md` (both variants) were trimmed: dropped the `craft\services\Plugins::createPlugin()` source-tree reference and the reference-implementations tail. Each bullet is now one sentence at ~25 words, matching the rest of the file's density. The mechanism details live in the craftcms skill — project rules stay terse.
- **project-template / CLAUDE.md plugin structure tree.** Entry-point line was inconsistent with the new rename rule — it still showed `Plugin.php` even after `scaffolding.md` told the reader to rename it. Updated to `Forum.php  # Entry point — class name matches the plugin handle in PascalCase`.
- **Vendor-neutrality audit.** Stripped gratuitous vendor mentions where the rule could be expressed abstractly: `craft-php-guidelines / naming-conventions.md` example import aliases (`craftpulse\myplugin` → `vendor\myplugin`); `craft-php-guidelines / class-organization.md` alphabetical-import-ordering example (`craft\…` < `craftpulse\…` < `Twig\…` → `craft\…` < `vendor\…` < `Twig\…`); `craftcms / cp-ui-patterns.md` warning-parameter rule no longer cites "Blitz uses this pattern extensively" as its credential; `project-template / testing.md` dropped the "Reference implementation: `putyourlightson/craft-blitz` tests" pointer. Load-bearing vendor mentions kept as-is: composer-package detection rules (the `???` operator detection for `nystudio107/craft-empty-coalesce` / `craft-seomatic`, the project-setup dependency-detection table), dedicated plugin reference files (`craft-site/references/plugins/*.md`, `craftcms/references/plugin-vite.md`, `craft-site/references/vite-buildchain.md`), and FQN class references in third-party integration guides. The audit kept what was data and stripped what was shoutout.

## 1.4.6 -- 2026-05-13

Closes a recurring plugin-development gap: `Install.php` edits silently fail to land in `db_test` after the first test run, because custom Pest bootstraps short-circuit on "plugin already installed." Migrations propagate (their state lives in the `migrations` table); Install.php-only edits don't. The symptom — a test passing against a stale schema until someone manually recreates `db_test` — is asymmetric and easy to miss, especially during early plugin development when "there are no users yet, I'll just edit fresh-install shape" feels safe.

### New

- **craftcms / testing.md — "Schema migrations and db_test drift" subsection** under Pest Setup. Explains the mechanism (custom bootstrap's "skip if installed" check is the standard speed trade-off; consequence is `Install.php::safeUp()` only runs once per `db_test` lifetime). Documents the two paths: migration-driven (canonical — every schema change ships in BOTH `Install.php` AND a dated idempotent migration, same pattern downstream users need) and test-DB reset (escape hatch for one-off cases, brittle as a recurring discipline). Verification procedure (drop `db_test`, recreate, run Pest — if a test passes against installed-db but fails against fresh, the migration is the regression). Explicit anti-pattern call-out: don't drop `db_test` on every test run (slow, breaks parallel workers, masks the actual drift problem).
- **craftcms / testing.md — Common Pitfalls bullet.** One-line entry surfacing the symptom ("Install.php edits silently fail to land in `db_test` after the first install") so it's grep-able when scanning the pitfalls list. Points at the new subsection for the durable fix.
- **craftcms / migrations.md — "Schema-change discipline" paragraph** under the Install.php description. Cross-links to the testing.md section so someone editing Install.php for a schema change sees the pointer at the source location. Frames the rule: every schema change lands in BOTH `Install.php` (canonical fresh shape) AND a dated migration (idempotent upgrade), because editing only Install.php strands every existing install (including db_test) on the prior schema.

## 1.4.5 -- 2026-05-13

Closes a costly skill gap surfaced from a real plugin build: the boundary between `settingsHtml()` and a custom settings controller. The two patterns aren't interchangeable — `settingsHtml()` returns HTML inside a wrapper that doesn't set `tabs`, so tabs in plugin settings require leaving `settingsHtml()` for a controller-driven pattern with a template extending `_layouts/cp` directly. Includes the full controller skeleton, URL rules, template shape, and the `$hasReadOnlyCpSettings` gotcha that bites the moment `getSettingsResponse()` is overridden.

### New

- **craftcms / cp.md — "Choosing the pattern" decision rubric** at the top of Settings Pages. Single-pane settings → `settingsHtml()`; tabs / multi-section / custom non-save actions → `getSettingsResponse()` redirect → custom controller → template extending `_layouts/cp`. Explains the structural reason: the wrapper template (`vendor/craftcms/cms/src/templates/settings/plugins/_settings.twig`) extends `_layouts/cp` but never `{% set tabs = ... %}`, and `_layouts/cp.twig` reads `tabs` from its own rendering context — your `settingsHtml()` output lives in `{% block content %}`, too late to inject the variable. Names the failure mode explicitly so the reader doesn't waste hours retrofitting tabs into `settingsHtml()`.
- **craftcms / cp.md — "With tabs or custom actions: redirect to your own controller" subsection.** Full canonical pattern: `Plugin::$hasCpSettings = true`, `Plugin::$hasReadOnlyCpSettings = true` (required when overriding `getSettingsResponse()` — `Plugin::init()` only auto-detects read-only support for the default implementation), `getSettingsResponse()` redirect to `UrlHelper::cpUrl('my-plugin/settings')`, `UrlManager::EVENT_REGISTER_CP_URL_RULES` mapping plugin handle and `/settings` to `/settings/edit`, `SettingsController` extending `craft\web\Controller` with `requireAdmin(false)` view (read-only-accessible) + strict `requireAdmin()` save, `settings[xxx]` body-param shape so `savePluginSettings($plugin, $settings->toArray())` persists the full model (sidesteps the existing Split Settings footgun). Template skeleton extends `_layouts/cp` directly, sets `tabs` + `selectedTab`, uses `fullPageForm = true`, panes are `<div id="X"> [class="hidden"]`.
- **craftcms / cp.md — "Don't include `_includes/tabs.twig` directly" call-out** added to the existing Tabbed Settings Pages → Twig-level tabs subsection. Names the failure mode: the partial is a private helper that `_layouts/cp.twig` calls internally from the `tabs` variable in its own context; including it manually produces markup but no JS wiring, no ARIA controller setup, no per-tab error highlighting. The fix is always to `{% extends "_layouts/cp" %}` and `{% set tabs = ... %}`.
- **craftcms / SKILL.md — routing entry** for "Add tabs to a plugin's settings page" → `cp.md` (Settings Pages → With tabs or custom actions), with a one-line hint that `settingsHtml()` is single-pane only — so the entry triggers on the symptom (someone asking about plugin-settings tabs) even before the cp.md content is loaded.

## 1.4.4 -- 2026-05-12

Plugin shipping completeness for Craft 5 plugins — the two-workflow GitHub Actions pattern (`code-analysis` + `create-release`) the doc was missing, plus expanded PHPStan setup with `craftcms/phpstan` specifics and the Composer advisory-blocking gotcha. Also: a reviewer-heuristic tightening to stop generic framework intuitions from masquerading as Craft runtime bugs.

### New

- **craftcms / architecture.md** — New "Settings Lifecycle (Plugins)" subsection alongside the existing Settings Model section. Documents the actual mechanics of plugin settings resolution: merging happens in `craft\services\Plugins::createPlugin()` (project config + `config/{handle}.php` overrides) *before* the plugin object is constructed; Yii then applies the merged array via `setSettings()` during construction; `Plugin::getSettings()` returns the memoized model for the rest of the request. The user-visible consequence: capturing `$settings` outside an event closure registered from `init()` is equivalent to resolving inside the closure — same merged model, same values. Includes an explicit guardrail against the Laravel/Symfony "always resolve inside the closure" heuristic, which doesn't translate to Craft's Yii2 module model.
- **craftcms / quality.md** — Expanded `craftcms/phpstan Package` section with verified specifics from the upstream extension: the `BaseYii.stub` declaration of `Craft::$app` as the non-nullable union `\craft\web\Application|\craft\console\Application`, the `scanFiles` list (`Craft.php`, `Yii.php`, Twig `CoreExtension.php`), and the `earlyTerminatingMethodCalls` for `Craft::dd` / `Application::end` / `ErrorHandler::convertExceptionToError`. Replaces the previous vague bullet list. Also documents the failure mode of hand-rolled `scanFiles` configs (silently pass locally, fail on fresh CI install).
- **craftcms / quality.md** — New "Why `treatPhpDocTypesAsCertain: false`" subsection explaining when the knob is actually needed: defensive `Craft::$app instanceof WebApplication && !Craft::$app instanceof ConsoleApplication` guards in code that may run in unit tests bypassing the full app boot, or in very early bootstrap. Without the rationale, the setting (which was already in the example) read as cargo-cult.
- **craftcms / quality.md** — New `create-release.yml` workflow documentation under CI/CD Integration. Covers the Craft Console `repository_dispatch` → `ncipollo/release-action@v1` pattern: trigger event `craftcms/new-release`, the `client_payload` fields (`version`, `notes`, `latest`, `prerelease`, `tag`) populated from the Craft Console release form, `contents: write` permission requirement, and why no Composer install or test run belongs in this workflow.
- **agents/craft-code-reviewer.md** — New Rules entry telling the reviewer not to fabricate runtime bugs from generic framework intuitions. Claims about state staleness, DI timing, capture-vs-resolve, or cache lifecycle must trace through Craft's actual source (read `cms/vendor/craftcms/cms/src/` to confirm). Patterns from Laravel/Symfony service containers don't translate to Craft's Yii2 module model where plugin settings are merged once at construction and memoized. When uncertain, downgrade to Suggestion with "Verify:" framing rather than Important/Critical.

### Changed

- **craftcms / quality.md — PHPStan Levels Reference table.** Added level 10 row (PHPStan 2.0+ — stricter mixed handling including implicit mixed from missing types) and noted `--level max` as the alias for the highest level. Refined the recommendation paragraph: level 5 stays as the Craft community baseline, but the noise/value tradeoff above 5 is now framed in terms of magic getters on Yii Components, and the previous "raise to 6-8" range is replaced with a note that 8 buys real null-strictness value while 9-10 push into thin-margin territory on plugin code.
- **craftcms / quality.md — CI/CD Integration section.** Restructured around the two-workflow plugin pattern (`code-analysis.yaml` + `create-release.yml`) instead of a single quality workflow. The `code-analysis.yaml` example now matches the production-shipped craft-tailwind shape: PHP 8.2/8.3/8.4 matrix, `pull_request` + `push` + `workflow_dispatch` trigger, `composer install --no-blocking` (with `--no-security-blocking` documented as the deprecated alias still working on older Composer), `composer phpstan` / `check-cs` / `test` script invocations instead of direct `vendor/bin/*`. Notes section explicitly calls out the Composer 2.5+ advisory-blocking behaviour, the relevant Craft 5.9.x transitive advisories (`yii2 2.0.54` CVE-2026-39850, `webonyx/graphql-php 14.11.10` CVE-2026-40476-class), and why `--no-audit` is not a valid substitute for `--no-blocking` (different scope).

## 1.4.3 -- 2026-05-11

Skill gaps closed from real plugin development sessions — PHP guidelines accuracy (validator shapes, import ordering, PHPStan typing), queue job error handling, controller streaming responses. Plus: marketplace description trims for three skills so they fit under Claude Code's listing cap, and yii2-redis 2.1 breaking-change docs for Craft Redis configs.

### New

- **craft-php-guidelines / templates-and-patterns.md** — New "Inline Validators" subsection. Use string method name form (`[['attr'], 'validateAttr']`), not `[$this, '_validateFoo']` callable arrays or inline closures. Matches `craft\models\Section`, `craft\models\EntryType`. Validator methods are public, no underscore — Yii invokes by name.
- **craft-php-guidelines / naming-conventions.md** — New "Visibility Exception: Yii-Invoked Methods" section. Methods that Yii invokes by name (validators, event handlers, behavior callables, `when` predicates) are public with no underscore prefix, even if they feel internal. Explicit carve-out from the general private-underscore rule.
- **craft-php-guidelines / tooling.md** — New "PHPStan and Craft::$app" subsection. `Craft::$app` inherits Yii's base union type which doesn't expose `ApplicationTrait` methods. Narrow with a typed local (`/** @var \craft\web\Application $app */`). Patterns for web-only, console-only, and both contexts. Don't `@phpstan-ignore-line`.
- **craft-php-guidelines / class-organization.md** — New "Shared Constants — Visibility and Ownership" section. Constants whose value is part of an external contract (hash inputs, sentinels, algorithm names) must be `public const` on the owning service, referenced as `OwnerService::CONSTANT_NAME` everywhere else. PHPStan can't catch cross-file `private const` drift.
- **craftcms / testing.md** — New "Loading \Craft and \Yii without booting the app" subsection. `\Craft` and `\Yii` are global classes outside PSR-4 maps — must be `require_once`'d in test bootstrap for unit tests that don't boot the full application. Without this, Yii validators and `Craft::$app` references fatal.
- **craftcms / queue-jobs.md** — New "Best-Effort Helpers in Queue Jobs" section. When a helper inside `processItem()` is documented as best-effort, its catch block must log and return — not rethrow. Rethrowing causes `BaseBatchedJob` to retry the item, producing duplicate side effects for non-idempotent operations.
- **craftcms / controllers.md** — New "Streaming and Download Responses" section. Three forms in preference order: `asRaw()` for in-memory, stream resource for files, callable closure for lazy generation. The callable must return `[string $data, bool $finished]` — echoing inside the closure corrupts the response.
- **craftcms / config-app.md** — New yii2-redis 2.1+ compatibility callout at the top of the Redis Cache section. Explains the `Can not instantiate yii\redis\ConnectionInterface` bootstrap failure introduced by yii2-redis 2.1.0, which changed `Cache`/`Session`/`Mutex` internal type hints from concrete `Connection` to `ConnectionInterface`. References yii2-redis PR [#276](https://github.com/yiisoft/yii2-redis/pull/276) and the [2.1.0 changelog](https://github.com/yiisoft/yii2-redis/blob/2.1.2/CHANGELOG.md).

### Changed

- **`craftcms`, `craft-site`, `craft-garnish` SKILL.md descriptions** — Trimmed below Claude Code's `skillListingMaxDescChars` cap (1536). Previously 2849 / 1938 / 1753 chars; now 1449 / 1512 / 1466. Cut redundant trigger-keyword pile-ups (e.g. four separate `EVENT_REGISTER_*` / `DEFINE_*` / `BEFORE_*` / `AFTER_*` patterns collapsed to wildcard form, near-duplicate concept/keyword pairs deduplicated). All three negative ("Do NOT trigger for…") clauses now name the sibling skills explicitly (`craft-site`, `craft-content-modeling`, `craftcms`) for clearer cross-skill routing.

### Fixed

- **craft-php-guidelines / class-organization.md** — Import ordering rule corrected from "PHP built-ins first" grouping to flat case-sensitive alphabetical matching ECS's `OrderedImportsFixer`. "PHP globals first" is incompatible with `craft\ecs\SetList::CRAFT_CMS_4` — uppercase PHP globals sort after lowercase `craft\…`. Tooling wins.
- **craftcms / config-app.md** — Added the required `'class' => yii\redis\Connection::class` line to every previously-broken nested `redis` sub-array (Redis Cache snippet, Redis Session snippet, plus the cache and session blocks of the Complete Production Example). Prior snippets relied on yii2-redis defaulting the connection class internally; under 2.1+ the inline arrays must declare it or Yii's DI container can't pick a concrete class to instantiate. The Redis Queue (`proxyQueue`) and Redis Mutex snippets already declared `class` and are unchanged.

## 1.4.2 -- 2026-05-08

Agent PHP surface plus a craft-element-architecture refresh in the `craftcms` skill. The PHP additions unblock [`craftpulse/craft-cortex`](https://github.com/craftpulse/craft-cortex) Phase 1 ship-prep — cortex needed a way to enumerate the bundled agents from PHP so it could surface them as MCP resources alongside the skills.

### Added

- **`Skills::agentNames(): array<int,string>`** — sorted list of agent basenames (without `.md`) under `agents/`. Returns `[]` when the directory is absent.
- **`Skills::hasAgent(string $name): bool`** — existence probe with the same path-traversal validation as the skill probes.
- **`Skills::agentContent(string $name): string`** — full agent markdown (YAML frontmatter + body); throws `\InvalidArgumentException` on missing or unreadable.

### Changed

- **`craftcms` skill — element architecture guidance.** Default to ONE element class with native Structure participation when modelling hierarchies (mirror `craft\elements\Category`), instead of inventing parallel `Foo` + `FooReference` classes. Code-defined field layouts via `defineFieldLayouts()` and `BaseNativeField` subclasses for plugin-owned attributes. Field layout designer vs code-only is now framed as a deliberate design decision with guidance on when each applies, replacing the previous "always suppress designer" advice. Structure sections (post-entrification) get equal billing with Category as canonical structure-aware patterns.

### Fixed

- **Agents** — `bin/install` and the agent definitions use `git -C <path>` instead of `cd <path> && git ...`, avoiding the `untrusted hook` prompt some shells raise on directory transitions.

### Notes

- The `agents/` directory has been on disk and listed in `plugin.json` since v1.0.0 — this release just exposes it through the PHP API. Agent content is unchanged.
- README has a new `Skills::agentNames()` / `agentContent()` example in the PHP-consumers section.
- API addition is additive and forward-compatible. Existing consumers of `Skills::skillNames()` etc. need no changes.

## 1.4.1 -- 2026-05-06

Path-repo development hotfix. Without `branch-alias`, downstream packages declaring `michtio/craftcms-claude-skills: ^1.4` couldn't resolve when installed via a composer path repository — the path repo serves the working tree as `dev-main` (the branch name), and `dev-main` doesn't match `^1.4`. This patch makes path-repo consumers work without sacrificing the symlink-based live dev loop.

### Fixed

- **`composer.json`** — added `extra.branch-alias` mapping `dev-main` to `1.x-dev`. End-users on Packagist are unaffected (they always resolve tagged versions); path-repo developers can now declare `^1.4` constraints against the package and have them satisfied by the working tree.

## 1.4.0 -- 2026-05-06

PHP API for composer consumers. The skills repo now doubles as a composer package (`michtio/craftcms-claude-skills`) exposing the bundled Markdown content through a thin static helper. The primary consumer is [`craftpulse/craft-cortex`](https://github.com/craftpulse/craft-cortex) — a Craft CMS 5 MCP server plugin that surfaces these skills as MCP prompts and resources to AI agents (Claude Code, Cursor, Claude Desktop, anything speaking MCP). The Claude Code skills plugin format is unchanged; this is a parallel consumption path against the same source content. No skills moved or renamed.

### Added

- **`composer.json`** — package manifest. Name `michtio/craftcms-claude-skills`, type `library`, MIT, `php: ^8.2`, PSR-4 autoload `Michtio\CraftCmsClaudeSkills\` → `src/`.
- **`src/Skills.php`** — final, static, read-only helper. Public surface:
  - `skillNames(): array<int,string>` — sorted directory-backed skill names
  - `hasSkill(string $name): bool`
  - `content(string $name): string` — SKILL.md contents; throws `\InvalidArgumentException` on missing
  - `references(string $name): array<int,string>` — sorted reference filenames (no extension); throws on missing skill
  - `hasReference(string $name, string $reference): bool`
  - `referenceContent(string $name, string $reference): string` — reference contents; throws on missing
  - `path(): string` — package root absolute path
  - All name-accepting methods reject path-traversal (`.`, `..`, slashes, null bytes); hidden entries are treated as absent.
- **README** — "For PHP consumers (composer)" section documenting install and a quick `Skills::skillNames()` / `Skills::content('craftcms')` example.

### Notes

- API was validated end-to-end against `craftpulse/craft-cortex` Gate 6 before tagging — every public method is exercised by cortex's prompt and resource registries.
- No caching inside the helper. Consumers layer their own registries.
- No PHPUnit / Pest in this repo; the helper has no logic complex enough to test in isolation, and cortex's integration tests cover every code path end-to-end.

## 1.3.1 -- 2026-05-06

Manifest-sync hotfix. Both `1.2.1` and `1.3.0` shipped with stale `1.2.0` versions in `.claude-plugin/plugin.json` and `.claude-plugin/marketplace.json` — the manifest hadn't been bumped since the v1.2.0 prep work on 2026-04-17. Marketplace surfaces and any plugin metadata scrapers therefore reported `1.2.0` for two releases. This patch corrects all three version sites (`plugin.json` → `version`, `marketplace.json` → `metadata.version` + `plugins[0].version`) and adds release tooling to prevent recurrence.

### Fixed

- **`.claude-plugin/plugin.json`** — `version` now `1.3.1` (was `1.2.0` since 2026-04-17, despite v1.2.1 and v1.3.0 having shipped).
- **`.claude-plugin/marketplace.json`** — `metadata.version` and `plugins[0].version` both now `1.3.1` (same drift).

### Added

- **`bin/release.sh`** — single-command version bump across all three manifest sites + CHANGELOG date stamp. File-only — the developer still reviews the diff and handles the commit / tag / push themselves. Usage: `bin/release.sh <version>`.
- **`.github/workflows/release-validation.yml`** — fires on tag push (`v*`); fails the workflow if `plugin.json` or `marketplace.json` versions don't match the tag. Catches the same kind of drift before a release goes public.

## 1.3.0 -- 2026-05-04

Full CLI command reference (25→80+), CP UI patterns library, feature-first build order (replacing layer-first), full-stack code reviewer (PHP + Twig + JS + CSS), planner research/audit capabilities, permissions generation in project setup, manual testing gates, 6 API gotchas from real plugin development, 3 testing-specific pitfalls, stronger Bash restriction rules, token budget measurement tooling, cp.md split for input token efficiency, output density constraints on all agents.

### New

- **cp-components.md** — New reference file (263 lines). Dashboard widgets, utility pages, slideout editors, ajax endpoints, CP alerts. Split from cp.md to reduce input token cost when loading CP templates for settings/form work.
- **cp-ui-patterns.md** — New reference file (245 lines). Tri-state inheritance, status indicators, field warnings, CSS variables, condition builders, asset bundles, markup patterns. Split from cp.md.
- **evals/measure_tokens.py** — Token budget measurement script. Counts tokens per file using tiktoken cl100k_base, reports per-skill totals, agent costs, and load scenarios. Run: `uv run --with tiktoken python3 evals/measure_tokens.py`. Supports `--json` for tracking over time.
- **element-index.md** — New "Status Pills in Table Attributes" section: `Cp::statusLabelHtml()` with `Color` enum, the `<span class="status">` anti-pattern and its vertical-wrapping symptom.
- **element-index.md** — New "Per-Element Edit-Screen Action Menu" section: `EVENT_DEFINE_ACTION_MENU_ITEMS` vs `EVENT_REGISTER_ACTIONS` (two different surfaces), disclosure menu item shape, security guidance on which surface to register on.
- **elements.md** — New "Extending User Edit Screens" section: `UsersController::EVENT_DEFINE_EDIT_SCREENS`, `DefineEditUserScreensEvent` payload, when to use sidebar vs screens.
- **cp.md** — New "CP UI Patterns" section with 6 battle-tested patterns from Craft core and first-party plugins: (1) Tri-state inheritance controls (webhooks plugin pattern with `<div class="btn">`, `data-icon`, `.status.inactive`). (2) Status indicator classes (all modifiers — bare `.status` is invisible in Craft 5). (3) Field `warning:` parameter for "overrides global" indicators (Blitz pattern). (4) `[hidden]` attribute gotcha with `display: flex` override. (5) Craft CSS custom properties (`--bg-enabled`, `--bg-disabled`, grey/red/blue/yellow scales). (6) Platform PHP version mismatch fix.
- **console-commands.md** — Full CLI rewrite: expanded from ~25 to 80+ commands. New groups: `sections/*` (create, delete), `entry-types/merge`, `fields/*` (auto-merge, delete, merge), `elements/*` (delete, restore, delete-all-of-type), `plugin/*` (install, uninstall, enable, disable, list), `graphql/*` (create-token, dump-schema), `mailer/test`, `utils/*` (prune-revisions, prune-orphaned-entries, repair), `env/*`, `update/*`. Expanded existing groups: `users/*` (3→11 commands), `migrate/*` (1→9), `project-config/*` (4→9 with `pc/` alias), `resave/*` (full flags reference), `clear-caches/*` (4→8), `db/*` (3→6).

### Changed

- **cp.md** — New "Tabbed Settings Pages" section: three patterns for multi-tab CP pages. Twig-level tabs (separate URL per tab with `selectedTab`), anchor-based tabs (single-page with Craft JS auto show/hide), and PHP-level tabs via `asCpScreen()->tabs()` and `addTab()` fluent API.
- **cp.md** — New `buttonGroupField` form macro with tri-state caveat (not for inheritance UI — use the webhook pattern instead).
- **ddev SKILL.md** — New pitfall: host PHP version mismatch causing `platform_check.php` failures.
- **craftcms SKILL.md** — 4 new task routing entries for CP UI patterns (tri-state, tabs, field warnings, CSS variables).
- **cp.md** (1,274 → 782 lines) — Split into 3 focused files for input token efficiency. `cp.md` retains templates, forms, settings, navigation, permissions, read-only mode. Widgets, utilities, slideouts, ajax, alerts moved to `cp-components.md`. UI patterns, condition builders, asset bundles moved to `cp-ui-patterns.md`. Heaviest load scenario ("Build custom element type") dropped from 37K to 33K tokens.
- **craftcms SKILL.md** — Reference routing table now includes approximate token cost per file (~2K–8K range). Nudges cost-aware loading decisions. 3 new task routing entries (status pills, per-element action menu, user edit screens). Updated routing for split CP files. New trigger keywords: `statusLabelHtml`, `EVENT_DEFINE_ACTION_MENU_ITEMS`, `EVENT_DEFINE_EDIT_SCREENS`, `DefineEditUserScreensEvent`.
- **element-index.md** — Event reference table: added `EVENT_DEFINE_ACTION_MENU_ITEMS` row, clarified `EVENT_REGISTER_ACTIONS` as "bulk actions (index multi-select)". Two new Common Pitfalls: `<span class="status">` for labels, missing per-element action registration.
- **All 5 agents** — New "Output density" environment rule. Feature-builder: gate results in one-liners, no preamble/recap. Code-reviewer: one-block findings, omit empty sections. Debugger: lead with diagnosis, single line per ruled-out hypothesis. Planner: structured steps not essays. Site-builder: code speaks, skip introductions.
- **queue-jobs.md** — Generalized UserQuery pitfall (was too focused on `lastPasswordChangeDate`, now covers all excluded security columns). BaseBatchedJob example uses generic `SyncExternalProducts` instead of plugin-specific class. New "BaseBatchedJob Subclass Contract" section with overridable vs final method table.
- **architecture.md** — New "External API Rate-Limit Backoff" section: site-wide cache key pattern for 429 responses with `Retry-After` TTL. New "Record-to-Model Hydration Boundary" section: ActiveRecord datetime string coercion via `DateTimeHelper::toDateTime()`.
- **events.md** — CraftVariable handle case sensitivity warning (exact string matching, not case-insensitive). `__toString()` double-escape trap on HTML-builder Twig classes (return `\Twig\Markup` from `render()`, document that consumers must call `.render()`).
- **craft-feature-builder, craft-site-builder, craft-debugger agents** — New environment rule: "Dedicated tools over Bash" — use Grep/Glob/Read instead of grep/find/cat/wc via Bash. Explicit mapping of which tool replaces which shell command. Log tailing exception for debugger and feature-builder. Bash-allowed lists aligned with each agent's actual scope.
- **craft-feature-builder agent** — Rewritten from layer-first to feature-first build order. The old fixed 9-step pipeline (migration → model → service → controller → templates → browser → tests → simplify → check) assumed every feature needs every layer in the same order. New approach: identify which layers the feature needs, build them in dependency order with tests at each layer, then run closing gates (browser, full suite, simplification, check-cs/phpstan). Layer gates table covers migration, record/model, service, element query, controller, queue job, event listener, permissions, CP templates, CP JavaScript — use whichever your feature needs.
- **craft-planner agent** — Rewritten from layer-first to feature-first planning. Plans are now organized by feature (vertical slices), not by layer type. Each feature group contains steps for whatever layers it needs — an element type has different steps than a webhook or a settings page. New plan format with feature-grouped example. Rule: "Feature-first, not layer-first. Never plan Step 1: all migrations, Step 2: all models." Manual checks (required and optional) included in plan steps — each feature group ends with manual verification the user needs to confirm.
- **craft-feature-builder agent** — New "Manual testing" section with two tables: required checks (CP UX, visual rendering, email delivery, third-party webhooks, file uploads, print output) and optional sanity checks (permission gating, multi-site, queue completion, read-only mode, error states, edge cases). Builder tells the user which manual checks apply after automated tests pass. New token efficiency rule: read reference files only when building the relevant layer.
- **craft-planner agent** — Added Bash and WebFetch tools for research. New "Research and audit" section: `gh repo view`, `gh api`, `git clone --depth 1` into dev root research folder, `WebFetch` for docs. Can now audit public plugins and research patterns before planning. Token efficiency rule: use SKILL.md summaries for architectural planning, read reference files only when the plan requires specific API knowledge.
- **craft-code-reviewer agent** — Added Bash (read-only: `git diff`, `git log`, `git show`, `git blame`). Added `craft-garnish`, `craft-twig-guidelines`, and `craft-site` to default skills — the reviewer checks everything in the diff, not just PHP. New "Twig template checks" section (12 items: include isolation, variable naming, null handling, eagerly(), collect(), no queries in views). New "CSS and asset checks" section (4 items: Tailwind conventions, Craft CSS properties, Vite config, conditional bundles). Diff classification step determines which checklist sections and reference files apply. Token efficiency via selective reference loading, not skill removal.
- **craft-site-builder agent** — Token efficiency rule: read plugin references only when integrating that specific plugin.
- **All builder/debugger agents** — Rewritten Bash rules: bans anti-patterns (`grep`/`rg`/`find` for searching, `cat`/`head` for reading, `cd path && command`, `ls | grep`, `rm`), not tools. `ls` for directory inspection, `readlink` for symlinks, `tail -n` on logs are explicitly allowed. Focus on what to use instead, not a blanket tool ban.
- **git-workflow.md templates (all 3 project types)** — Commit message discipline: subject line only for most commits (under 72 chars). Body only when the why isn't obvious, capped at 3-5 lines. Explicitly bans "Verification", "How to undo", "Follow-up" sections, file-by-file change lists, and test count reports in commit messages. Bans `cd path && git commit` pattern (untrusted hooks risk).
- **architecture.md** — New pitfalls: Yii cache `get()` returns `false` for missing keys (collides with cached `false` — use string sentinels or `exists()`). Controller directory case must match namespace exactly (macOS vs Linux filesystem case sensitivity).
- **sessions-and-auth.md** — New pitfall: `User::EVENT_BEFORE_AUTHENTICATE` is the only Craft 5 hook with synchronous plaintext password access. For HIBP/breach detection, listen here, hash inside, never log plaintext.
- **testing.md** — Three new pitfalls: `craft\test\TestSetup` transitively loads Codeception (Pest-only setups must inline bootstrap). PHPUnit 12 `<env force="true"/>` doesn't overwrite `$_SERVER` (DDEV exports win — set all three: `$_SERVER`, `$_ENV`, `putenv()`). Solo edition silently caps user creation at 1 (set `CmsEdition::Pro` directly in test, not via project config).
- **craft-project-setup SKILL.md** — New "Dev root folder" detection question. Generated CLAUDE.md includes `devRootPath` and research folder paths. Research folder permissions added to `settings.local.json` template (`git clone`, `gh repo view`, `gh api`, `Read` on research folder, cleanup).
- **craft-project-setup SKILL.md** — Fixed: Step 3 now verifies which templates actually exist before generating. Files without templates (testing.md, migrations.md, settings.local.json) are generated from project context instead of silently skipped. Agent flags which files came from templates vs generated from scratch. New Step 3b: generates `.claude/settings.local.json` with pre-approved permissions for DDEV commands, git operations, and `gh`. Connected projects question asks if related folders need permissions (plugin dev site, headless frontend, shared modules). Generated CLAUDE.md now includes a Permissions section explaining the local settings file. New "Existing Configuration — Upgrade & Compare" section: when CLAUDE.md or .claude/rules/ already exist, runs a gap analysis instead of stopping. Compares current config vs fresh scaffold, presents diff table (missing sections, outdated patterns, missing files, version drift), lets user choose per-area (keep/update/skip). Works for first-time setup, upgrades after version bump, and config audits. New trigger keywords: 'upgrade Claude config', 'update CLAUDE.md', 'is my config up to date', 'audit my Claude setup'.
- **queue-jobs.md** — New "BaseBatchedJob Subclass Contract" section: method override table (overridable vs final), `defaultDescription()` pattern, full example. New pitfalls: `getDescription()` is final on `BaseBatchedJob`, `$user->lastPasswordChangeDate` returns null from element queries.
- **architecture.md** — New "Record-to-Model Hydration Boundary" section: ActiveRecord returns datetime columns as raw SQL strings, not DateTime objects. `DateTimeHelper::toDateTime()` wrapping pattern with `fromRecord()` example. New pitfall in Common Pitfalls.

## 1.2.1 -- 2026-04-29

Object template syntax, element display modes, element partials, generated fields, read-only settings pattern, Chrome DevTools MCP integration, security patterns from Craft Core, quality audit with reference file splits and description optimization across all 8 skills, expanded CP form macros and editable tables, Element Index JS loading pattern for Garnish, PHPStan pitfalls for magic property access and queue-injected properties, Address element propagation documentation.

### New

- **object-templates.md** (334 lines, craft-content-modeling) — Complete reference for Craft's mini-template system used in URI formats, asset subpaths, title formats, preview target URLs. Covers both syntaxes (`{attribute}` shortcut vs `{{ twig }}` expressions), context variables by nesting level, `owner` and `rootOwner` (since 5.4.0) for Matrix/CKEditor nested entries, structure URI patterns with automatic slash handling, asset subpath patterns with the Matrix gotcha (moving fields into Matrix changes context variables), preview target tokens, date formatting, and error handling.
- **element-partials.md** (197 lines, craft-site) — The `entry.render()` pattern for reusable front-end element rendering. Template lookup path (`_partials/{refHandle}/{providerHandle}.twig` → `_partials/{refHandle}.twig`), available variables, passing custom variables, common patterns (blog card grids, type-specific partials, Matrix block rendering), `.eagerly()` for N+1 prevention inside partials, `partialTemplatesPath` configuration.

### Changed

- **elements.md** — New "Generated Fields (5.8.0)" section documenting computed field values stored on elements. Covers the field layout API (`getGeneratedFields()`), storage and querying, use cases (computed summaries, denormalized data, sequential numbering), and limitations.
- **element-index.md** — New "Element Display Modes" section documenting all three CP display modes: chips (`chipLabelHtml()`, `showStatusIndicator()`, sizing), cards (`cardBodyHtml()`, `getCardTitle()`, field layout card view), and table rows (`attributeHtml()`). Expanded card attributes with default attributes list. Expanded thumbnails section with full resolution chain (`getThumbHtml()` → `thumbUrl()` → `thumbSvg()`), checkered/rounded options, and lazy-loading. Expanded "Index View Modes" from 10-line stub to full reference with mode table, `defaultIndexViewMode()`, and registration pattern.
- **cp.md** — New "Read-Only Mode (allowAdminChanges)" section with full controller + template pattern: `requireAdmin(false)` for view actions, `readOnly` variable threading, disabled/readonly form fields, static HTML table fallback for editable tables, `fullPageForm` toggle, and read-only notice banner.

### Chrome DevTools MCP integration

- **ddev SKILL.md** — New "Browser Debugging with Chrome DevTools MCP" section: installation command, capabilities table (page inspection, console logs, network requests, DOM queries, screenshots, navigation/login), use cases (front-end debugging, CP template verification, Garnish/JS debugging, Sprig/htmx, auth flows, read-only mode, visual regression), CP authentication pattern.
- **craft-project-setup SKILL.md** — Detection step now checks `.claude.json` for existing MCP config and offers installation during scaffolding (user choice, not forced).
- **craft-debugger agent** — New "Browser Debugging" section: front-end template inspection, CP template debugging (login, navigate to plugin pages, verify form macros and Garnish widgets), Sprig/htmx debugging, visual verification with screenshots. Code-level debugging first, browser when you need to see what the user sees.
- **craft-feature-builder agent** — New gate #6 "Browser verification": after building CP templates, log in and visually confirm forms render, editable tables work, element selects open modals, read-only mode disables fields. Console check for JS errors.
- **craft-site-builder agent** — New gate #7 "Browser verification": navigate to built pages, confirm layout, test responsive at multiple widths, walk through auth flows end-to-end. Final verification includes screenshot for user review.
- **craft-code-reviewer agent** — New "Browser Verification" section: optionally verify XSS concerns in the running site, inspect CP templates, check permission gating. Supplementary to code review, not a replacement.

### Security patterns from Craft Core fixes

- **controllers.md** — Two new pitfalls from Craft Core security fixes: (1) TOCTOU — re-check permissions after model population when POST data can change the authorization context (e.g., sectionId swap). (2) Element/block ID manipulation in POST — always verify `canSave()`/`canView()` on the resolved element after loading from a user-supplied ID.
- **craft-feature-builder agent** — Two new prevention rules: TOCTOU in save actions, element ID manipulation.
- **craft-code-reviewer agent** — Two new checklist items matching the builder's prevention rules.

### UserQuery column exclusion pitfall

- **elements.md** — New pitfall: `UserQuery::beforePrepare()` intentionally excludes security-sensitive columns (`lastPasswordChangeDate`, `password`, `invalidLoginCount`, `lastInvalidLoginDate`, `verificationCode`, `verificationCodeIssuedDate`, `lastLoginAttemptIp`). These properties are `null` on User elements from element queries. Query `Table::USERS` directly to access them.
- **sessions-and-auth.md** — Cross-referenced the same pitfall for developers working with password/session features.

### Session-reported fixes

- **ddev SKILL.md** — New "Craft CLI First, Raw SQL Last" section: prefer `ddev craft` commands over `ddev mysql`, with examples.
- **ddev SKILL.md** — New "Composer Path Repos and Volume Mounts" section: setup for local plugin development, docker-compose volume mapping, path matching requirement. Common mistakes: wrong path context, missing mount, `platform` in composer.json.
- **config-bootstrap.md** — Strengthened db.php language from "usually unnecessary" to "Deprecated in Craft 5. Remove from new projects."
- **deployment.md** — New "rebuild vs apply --force — know the direction" table: YAML→DB vs DB→YAML, which is destructive to what.
- **architecture.md** — Added `dateModified` requirement to Project Config section. Expanded edition switching to 4 steps (including dateModified update). New "Edition Helper Methods" section with constants pattern. New "Edition in Migrations" section.
- **config-bootstrap.md** — Expanded `@web` Problem section to warn about filesystem URLs being unreliable.
- **infrastructure.md** — New `@web` filesystem URL warning with wrong vs correct YAML examples and env var pattern.
- **craft-content-modeling SKILL.md** — New pitfall: using `@web` in filesystem URLs.
- **craft-site SKILL.md** — New pitfall: forgetting `project-config/touch` after manual YAML edits.
- **craft-site-builder agent** — Added `project-config/touch` note on content model gate.

### Quality fixes (from skill-creator review)

- **cp.md** — Fixed typo: `adminChanges` → `allowAdminChanges` in read-only notice. Added split settings and markup patterns to Contents TOC.
- **craft-code-reviewer agent** — Rewrote Browser Verification section: the reviewer has read-only file tools but CAN use Chrome DevTools MCP for observation (inspecting pages, checking console, screenshots). Qualitative review needs to see the rendered output. Removed duplicate empty `## Rules` heading.
- **craft-site-builder agent** — Fixed inconsistent "Chrome DevTools" → "Chrome DevTools MCP" in gate 8.
- **craft-debugger agent** — Added `ddev` skill cross-reference for Chrome DevTools MCP setup docs.
- **ddev SKILL.md** — Clarified restart instruction ("Quit and reopen Claude Code"). Fixed `.claude.json` instruction to use `claude mcp add` command instead of manual file editing. Clarified that MCP server handles DevTools Protocol connection automatically.
- **email.md** — Standardized version format: `(5.6+)` → `(since 5.6.0)`.

### Improved project detection

- **craft-project-setup SKILL.md** — Detection step completely rewritten. New dependency detection table (12 packages mapped to capabilities: SEOmatic = `???` available, Blitz = static caching, etc.). Explicit "Detect, don't assume" instruction. Front-end detection (Tailwind v3 vs v4, Alpine, Vue, Vite). Git detection (branch name, commit style). "Do not ask about things you already detected" — present results for confirmation, not as open questions.

### Community-reported fixes

- **craft-twig-guidelines SKILL.md** — New pitfall #11: blocks cannot nest inside conditionals (`{% if %}{% block %}{% endblock %}{% endif %}` is invalid Twig). New pitfall #12: hardcoded `/admin` CP URL — cpTrigger is configurable.
- **cp.md** — New "Split Settings Pages" section documenting the `savePluginSettings()` footgun: only submitted keys persist, split-settings pages must merge with existing settings. Full code pattern included.
- **cp.md** — New "CP Markup Patterns" section: sidebar badge markup (`<span class="badge">`), notice/warning semantic markup with `has-icon` pattern, `tip`/`warning` parameters on form field macros.
- **email.md** — New "Per-site email overrides" section documenting `Mailer::$siteOverrides` (since 5.6.0) with `$message->siteId` usage for multi-site plugins.
- **craftcms SKILL.md** — Added cross-cutting pitfalls: hardcoded `/admin` CP URLs, `savePluginSettings()` on split-settings pages.

### Skill routing

- **craft-content-modeling SKILL.md** — Added object-templates.md to reference table. New task routing: "Configure URI format for a structure section", "Set up dynamic asset upload subpath", "Asset subpath broken after moving field into Matrix".
- **craft-site SKILL.md** — Added element-partials.md to reference table. New task routing: "Use entry.render()", "Set up _partials/ templates", "Render Matrix blocks with partials".
- **craftcms SKILL.md** — New task routing: "Add generated fields to a custom element", "Customize chip/card appearance", "Make plugin settings read-only".

### Quality audit & reference splits

- **auth-flows.md** (878 lines) — Split into `auth-flows.md` (442 lines: login, registration, password reset, set new password) and `auth-account.md` (452 lines: edit profile, email verification, navigation partial, access control tags, user session helpers, GeneralConfig auth settings). Updated craft-site SKILL.md reference table and task routing.
- **config-general.md** (861 lines) — Split into `config-general.md` (431 lines: system, routing, security, users, sessions, search, assets, images) and `config-general-extended.md` (433 lines: content, templates, performance, GC, localization, aliases, headless/GraphQL, accessibility, preview, development, dangerous interactions). Updated craftcms SKILL.md reference table.
- **ckeditor.md** — Added warning that direct output (`{{ entry.richContent }}`) renders `Array` when nested entries exist. Chunk loop pattern is now documented as the safe default.
- **fields.md** — Added 12-entry Table of Contents for navigation (423-line file had no TOC).
- **ui-widgets.md** — Added `Craft.Slideout` cross-reference in See Also section (extends `Garnish.Modal` but was undocumented in Garnish skill).
- **integration.md** — Expanded MixedInput documentation: usage example, 4 additional methods (`focus()`, `blur()`, `onPaste()`, `reset()`), context about where it's used in Craft.
- **sprig.md** — Rewrote Blitz compatibility section: added `{% dynamicInclude %}` as preferred approach, explicit warning against wrapping Sprig in `{% cache %}` tags, 4 strategies instead of 3.
- **integration.md** — New "Element Index JS Loading" section documenting why Vite `type="module"` breaks `Craft.registerElementIndexClass()` timing. Full 3-file pattern (AssetBundle reading Vite manifest, controller registration, clean template), data injection via `POS_HEAD`, execution order diagram, and "when Vite IS fine" exemptions. Modeled after Commerce's `ProductIndexAsset`. Added `afterInit()` lifecycle hook documentation (a `Craft.BaseElementIndex` method, not `Garnish.Base`).
- **plugin-vite.md** — New top pitfall warning against using Vite for element index JS, with cross-reference to craft-garnish's integration.md pattern.
- **craft-php-guidelines SKILL.md** — New pitfall: prefer explicit getters (`getSettings()`, `getView()`) over magic property access (`->settings`, `->view`). PHPStan can't resolve `__get()` calls.
- **queue-jobs.md** — New pitfall: queue-injected `$this->queue` requires `@property Queue $queue` docblock annotation. Applies to `BaseJob`, `BaseBatchedJob`, and custom base classes.
- **quality.md** — Two new PHPStan error table rows: `$queue` undefined property fix and `__get()` magic access fix.
- **cp.md** (622 → 819 lines) — Major expansion of CP form macros. Editable table: full column type reference (12 types), raw vs field-wrapped variants, server-side handling pattern, row population from models, Garnish JS interaction (`Craft.EditableTable`), `defaultValues`/`minRows`/`maxRows`/`staticRows`. Form macros reference: expanded from 10 to 17 macros with key params table, common parameters reference, detailed examples for `autosuggestField` (env vars, aliases), `elementSelectField` (relation selector with modal), `lightswitchField` toggle pattern.
- **elements.md** — New pitfall: `NestedElementTrait` does not handle site propagation. Address elements fall through to primary site only. Matrix entries get multi-site because Entry overrides `getSupportedSites()`, not the trait. New explanation in Propagation section documenting the base Element default and the Entry-specific delegation chain.
- **infrastructure.md** — New warning: Address elements don't propagate with their owner despite being nested elements.

### Description optimization

All 8 skill descriptions rewritten for better triggering accuracy. Added explicit `NOT for` / `Do NOT trigger` clauses to reduce cross-skill false positives, with redirects to the correct skill.

- **craftcms** — Added `batch processing, data sync, permissions, registerUserPermissions, requirePermission`, config references (`config/app.php`, `config/general.php`, Redis, SMTP).
- **craft-site** — Added `front-end auth, login form, registration form, tabs, accordions, interactive components, meta tags, OpenGraph, JSON-LD, dynamic caching with Sprig, hreflang, form styling`.
- **craft-content-modeling** — Added `field layout design, field type selection`. Disambiguated `permissions` to `content permissions`.
- **craft-garnish** — Added `CP memory leak, event listener cleanup, jQuery .on() in CP, selection interface, multi-select grid`.
- **craft-php-guidelines** — Added `documenting exceptions, strict_types, declare(strict_types=1), typed properties, void return types, early returns, match over switch, writing service classes, models, controllers`.
- **craft-twig-guidelines** — Added `comment headers with ========= separators, blank lines in output, minify alternatives, Twig file headers, svg() with styling and aria, polymorphic elements, class string building`.
- **ddev** — Added `ddev share, temporary public URLs, ddev logs, ddev delete, port conflicts, ran npm/composer on host instead of ddev, wrong node_modules architecture`.
- **craft-project-setup** — Added `monorepo, create CLAUDE.md, missing CLAUDE.md`. Strong negative boundary for non-Craft projects.

## 1.2.0 -- 2026-04-20

Complete rewrite of configuration reference and expansion of 4 thin reference files. Full coverage of all Craft CMS 5 config settings, mail transport, search performance, app component configuration, migrations, queue jobs, code quality tooling, and CP templates. Agent architecture overhaul with explicit build-verify gates, mandatory todo lists, and removal of the redundant simplifier agent. Content modeling improvement: reuse-first field workflow. New Garnish JS skill for CP JavaScript development. Gap analysis: 9 new reference files (element authorization, sessions, custom field types, conditions, email, deployment, drafts/revisions, search, feeds) filling 12 identified coverage gaps. Headless/GraphQL consumer patterns moved from craftcms to craft-site. New /docs directory with getting-started guide, skills overview, 43-prompt guide, agent documentation, and contributing guide. GitHub issue templates upgraded to YAML forms with structured data collection.

### New skill: craft-garnish

- **craft-garnish** — Full reference for Garnish, Craft CMS's undocumented CP JavaScript UI toolkit. 5 reference files (2,050 lines) covering the class system (`Garnish.Base.extend`, inheritance, events, listeners, destroy lifecycle), UI widgets (Modal, HUD, DisclosureMenu, MenuBtn, Select, CustomSelect, ContextMenu), drag system (BaseDrag, Drag, DragSort, DragDrop, DragMove with full settings/events/hierarchy), utilities (key constants, custom jQuery events `activate`/`textchange`/`resize`, ARIA/focus management, UiLayerManager, geometry, animation), and Craft integration (GarnishAsset, webpack externals, `Craft.*` class pattern, Twig JS blocks, form widgets). Source-validated against `~/dev/craftcms/src/web/assets/garnish/src/`. Tested with 3 evals (DragSort, Modal, DisclosureMenu) showing +78% quality improvement over baseline.
- **Ecosystem integration** — craftcms SKILL.md now cross-references craft-garnish in companion skills, 3 task examples, and the reference table. craft-feature-builder and craft-code-reviewer agents load craft-garnish and include CP JavaScript guidance (8 review checks). craft-project-setup mentions craft-garnish for plugin projects with CP assets.

### Content modeling

- **craft-content-modeling SKILL.md** — Added "Reuse-First Workflow" section that enforces field pool audit before proposing new fields. Agents must enumerate existing fields via `config/project/fields/`, classify each proposed field as reuse / reuse-with-review / create-new, and present a decision table. Also documents multi-instance vs single-instance field types (Matrix, Content Block, Addresses are single-instance) with reuse caveats. Addresses [#3](https://github.com/michtio/craftcms-claude-skills/issues/3).

### Trigger & token efficiency

- **craftcms SKILL.md** — Added trigger keywords: GraphQL, headless, Rector, CI/CD, GitHub Actions, validator, defineRules.
- **craft-site SKILL.md** — Added trigger keywords: Blitz, ImageOptimize, Imager-X, responsive images, srcset, SEOmatic, Sprig, Formie, localization.
- **craft-content-modeling SKILL.md** — Added trigger keywords: site propagation, multi-language, localization, translation method, field instances, reserved handles. Extracted 150 lines (propagation, project config, storage model, asset volumes) into new `references/infrastructure.md` — body dropped from 447 to 297 lines.
- **craft-garnish SKILL.md** — Conditional companion loading: craftcms and craft-php-guidelines only load when the task involves PHP (asset bundles, plugin architecture). Pure JS tasks skip them, saving ~9,000 lines of context.
- **craftcms/references/elements.md** — Upgraded TOC from plain text to descriptive format with section summaries.
- **craftcms/references/events.md** — Upgraded TOC from plain text to descriptive format with section summaries.
- **.gitignore** — Added `*-workspace/` pattern to exclude eval artifacts.

### Skill consistency

- **ddev SKILL.md** — Added companion skills section (craftcms, craft-php-guidelines). Added higher-level trigger phrases (Docker, local environment, .env, Vite dev server, PHP/Node version). Stronger pushiness in description.
- **craft-twig-guidelines SKILL.md** — Changed companion language from "Load as Needed" to "Always Load Together" to match craft-site's reciprocal declaration.
- **craft-project-setup SKILL.md** — Added companion skills section documenting which skills the generated config references. Added trigger phrases (new project, onboard, bootstrap). Stronger pushiness in description.
- **craftcms SKILL.md** — Added higher-level trigger phrases (plugin development, module development, custom element type, custom field type, webhook, API endpoint, queue job, dashboard widget, utility page) for better discoverability beyond low-level API names.

### Agent architecture

- **Removed `craft-simplifier` agent.** Its checklist (reducing nesting, removing dead code, simplifying conditionals, ensuring PHPDocs and section headers) is now covered in two places: `craft-feature-builder` runs an explicit simplification pass on files it just wrote (while it still holds the full context), and `craft-code-reviewer`'s existing checklist catches anything that slips through. Running a dedicated simplifier after the builder meant re-reading files the builder just wrote without the builder's context about why they looked that way — a ~30-40% coordination tax per feature cycle, with a real risk of subtle behavior changes. Agent count drops from 6 to 5.
- **craft-feature-builder** — Added explicit build-verify gates (migration → migrate/up passes → record/model → boot check → service → tinker/test → controller → curl/browser check → CP templates → render → tests green → simplification pass → check-cs + phpstan). A gate is a runnable command with an expected outcome, not "looks right." Never write the next layer until the current layer's gate passes. Absorbed the simplifier checklist as a final pass before handoff, run while build context is still fresh.
- **craft-feature-builder** — Mandatory todo list when a plan contains more than 3 steps. One todo per plan step. `completed` only after the gate passes.
- **craft-site-builder** — Added explicit build-verify gates adapted for site work (content model → CP confirmation → sample content → atoms → molecules → organisms → routes → eager-loading audit → responsive/a11y). Same mandatory-todo rule for tasks with more than 3 pieces of work.
- **craft-planner** — Each step's verification criterion must now be a runnable command with expected outcome, not a vibe check. Explicit ordering rule: no step may require a later step to verify itself.
- **craft-feature-builder** — Added "Patterns to prevent" section with 10 rules the reviewer will flag: `where()` vs `andWhere()`, hardcoded site IDs, blanket `$allowAnonymous`, error message leakage, permission handle constants, badge count performance, `Gc::EVENT_RUN` for cleanup, conditional asset bundles, `|raw` XSS, Twig extension patterns. Prevention complements the reviewer's detection.
- **craft-code-reviewer** — Expanded checklist from 7 to 18 items. Added: `$allowAnonymous` blanket check, error message leakage, `|raw` XSS review, permission handle matching, `andWhere()` enforcement, hardcoded site ID detection, query property wiring, `getCpNavItem()` performance, synchronous cleanup detection, `defineSources()` performance, conditional asset bundle registration.

### New

- **config-general.md** — all 130+ GeneralConfig settings across 17 categories with implications, dangerous interactions, and production hardening guidance
- **config-app.md** — all app.php components: cache (DB/Redis/APCu/Memcached), session, queue, mutex, mailer (SMTP/Gmail/Sendmail + AWS SES/Mailgun/Postmark/Sendgrid plugins), search component, logging, CORS, database replicas, module registration, multi-site maxSites
- **config-bootstrap.md** — environment variables, CRAFT_* auto-mapping, aliases (@web/@webroot/custom), config priority order, fluent API, custom.php, db.php, routes.php, htmlpurifier configs
- Web vs console split explanation — why app.web.php and app.console.php exist, decision table for which components go in which file

### Changed

- **elements.md** (636 → 803 lines) — Added "Attributes, Field Values, and Mass Assignment" section (value flow, safe attribute gate, silent drop trap, `setFieldValue`/`setFieldValues`/`setFieldValueFromRequest`, normalization lifecycle, native field layout registration). New pitfalls: `where()` vs `andWhere()`, hardcoded site IDs, `defineSources()` performance, unwired query properties. Expanded soft delete section with `Gc::EVENT_RUN` for plugin cleanup. Corrected save lifecycle from 16 to 15 steps (custom table write is the developer's `afterSave()`, not a distinct Craft step). Cross-reference from architecture.md validator table.
- **controllers.md** — Fixed webhook example leaking `$e->getMessage()` to anonymous users (now logs real exception, returns generic message). New pitfalls: blanket `$allowAnonymous = true`, error message leakage, `$enableCsrfValidation` is per-controller not per-action. Authorization table clarified that blanket anonymous access requires a dedicated API controller.
- **permissions.md** — New pitfalls: `requirePermission()` on non-existent handles silently passes for admins, string literal permission handles across files cause phantom mismatches. Recommends class constants.
- **cp.md** — New pitfall: expensive `badgeCount` in `getCpNavItem()` runs on every CP page load. Updated example to show cached count pattern. Fixed XSS in `json_encode|raw` template example (added `JSON_HEX_TAG`). Replaced manual `registerJs` JSON injection with safe `registerJsVar`. Fixed utility event constant (`EVENT_REGISTER_UTILITY_TYPES` → `EVENT_REGISTER_UTILITIES`).
- **events.md** — Expanded Twig extension section (return not echo, delegate to services, `is_safe` usage). New "Conditional asset bundle registration" subsection with `isCpRequest()` scoping example.
- **templates-and-patterns.md** — New "Output Safety" subsection warning against `|raw` on admin-entered content in `<style>`/`<script>` tags.
- **migrations.md** (101 → 401 lines) — content migrations (creating sections/fields/entry types programmatically), common schema patterns, multi-site migrations, project config interaction, safeDown patterns, `craft migrate` vs `craft up` comparison
- **queue-jobs.md** (125 → 402 lines) — queue infrastructure (daemon vs web runner), retry strategies, failed job handling, long-running patterns, priority, built-in jobs table, queue health monitoring
- **craft-project-setup SKILL.md** — Added skill attribution markers for adoption tracking: composer.json `extra` key, CLAUDE.md HTML comment, `.claude/rules/` file headers. Non-functional, invisible in rendered markdown, scrapable via GitHub API.
- **Cross-reference audit** — Standardized all intra-reference cross-references to bare filenames (was inconsistent mix of `references/foo.md` and `foo.md`). Removed verbatim duplication of `defineSources()` pitfall across elements.md and element-index.md.
- **quality.md** (177 → 405 lines) — ECS deep dive with violation table, PHPStan levels 0-9, craftcms/phpstan package, Rector for automated refactoring, CI/CD GitHub Actions workflow, pre-commit hooks. Removed duplicated Pest content (cross-references testing.md)
- **cp.md** (252 → 576 lines) — CP navigation, plugin settings pages, utility pages (full pattern), dashboard widgets (full pattern), slideout editors, Ajax endpoints, CP alerts, additional form macros, condition builders
- **craftcms SKILL.md** — configuration reference split from 1 file to 3, with expanded task routing examples (search, mail, env vars, GraphQL tokens). Added 10 missing routing entries (plugin editions, Rector/upgrade, CI/CD, content migrations, DB replicas, module registration, custom validators, filesystem types, condition builders, pre-commit hooks). Fixed dashboard widget routing to include cp.md.
- **craft-feature-builder** — Added 4 more prevention rules (`addSelect()`/`select()`, `Db::parseParam()`, migration idempotency + `muteEvents`, `defineSources()` aggregate queries). Total prevention rules: 14.
- **craft-code-reviewer** — Added Twig extension check (return not echo, delegate to services, `is_safe` usage). Total checklist items: 19.
- **element-index.md** — Fixed preview targets code to match elements.md. Added `defineSources()` performance pitfall.
- **events.md** — Fixed GraphQL event count (10 → 9).
- **README** — added 4 configuration prompt examples (search performance, mail transport, production hardening, environment variables)
- **console-commands.md** (224 → 400 lines) — built-in command reference (40+ commands in 7 categories), full `craft make` generator list (12 generators), environment notes, deployment recipes
- **fields.md** (240 → 423 lines) — validation rules, search keywords, GraphQL integration (3 GQL methods), full lifecycle method table, multi-site translation, static/preview HTML, Craft 5 static config methods
- **graphql.md** (278 → 541 lines) — arguments class, query resolvers, full mutation pattern (input types, resolver, error handling), consumer query patterns (entries, assets, relations, Matrix, globals), token management, testing
- **debugging.md** (278 → 549 lines) — template debugging (dump/dd), full `{% cache %}` tag reference, N+1 detection and fixes, query logging, error handling patterns, deprecation tracking, 9-row anti-pattern table
- **auth-flows.md** (new, 878 lines) — complete front-end authentication templates: login, registration, password reset request, set new password, edit profile, email verification, navigation partial, access control tags, user session helpers, 17 GeneralConfig auth settings (craft-site skill)
- **caching.md** (new, 517 lines) — caching decision guide, full `{% cache %}` tag reference with all options, data caching with TagDependency, static caching strategy (Blitz), CDN/edge patterns, five-layer caching architecture, invalidation patterns, development debugging
- **permissions.md** (new, 424 lines) — complete built-in permission handles, user groups, admin bypass behavior, Twig/PHP permission checking, custom permission registration, element authorization events, member area/editor workflow/multi-site permission strategies

### Removed

- **configuration.md** — replaced by the three new config reference files

### Gap analysis & new reference files

A systematic gap analysis identified 12 areas where skills lacked coverage. 9 new reference files (3,166 lines) and 2 expanded files were added. Security patterns from real plugin development (password-policy, user-scoping plans) informed gaps 1-5.

**New reference files (craftcms skill):**
- **element-authorization.md** (490 lines) — Four-layer defense model (UI → Route → Query → Authorization), all 8 authorization events on `Elements::class`, element `can*()` method overrides with built-in logic for Entry/User/Asset, query scoping via `EVENT_BEFORE_PREPARE` with context guards and memoization, controller-level enforcement, defense-in-depth patterns for plugins
- **sessions-and-auth.md** (314 lines) — Dual-layer session model (PHP sessions + DB auth tokens in `Table::SESSIONS`), session invalidation on password change, the `passwordResetRequired` gap (only checked at auth, not per-request), elevated sessions, force-logout patterns for plugins
- **field-types-custom.md** (475 lines) — Complete custom field type build pattern: class hierarchy, static config methods, value lifecycle (`normalizeValue` → `serializeValue`), settings, input HTML, validation, search keywords, GraphQL integration (3 methods), preview/static HTML, element lifecycle hooks, relation fields via `BaseRelationField`
- **conditions.md** (290 lines) — Conditions framework: `BaseCondition`, `ElementCondition`, 7 built-in condition rule base types, building custom condition rules with `modifyQuery()` and `matchElement()`, registering via `EVENT_REGISTER_CONDITION_RULES`, condition builder UI
- **email.md** (255 lines) — Email system: 4 built-in system messages, custom message registration via `EVENT_REGISTER_MESSAGES`, programmatic sending with `composeFromKey()`, email template rendering pipeline (Twig → Markdown → HTML wrapper), events (`EVENT_BEFORE_PREP`, before/after send), testing with Mailpit
- **deployment.md** (262 lines) — Deployment patterns: standard pipeline (build → release → migrate → cache), production config baseline, project config commands (`craft up` vs `project-config/apply` vs `project-config/rebuild`), zero-downtime atomic/symlink deploys, CI/CD with GitHub Actions, post-deploy steps, rollback strategies, environment management, hosting platforms
- **drafts-revisions.md** (296 lines) — Drafts and revisions: provisional/saved/unpublished draft types, autosave mechanics, creating and applying drafts, field-level change tracking and merge behavior, revisions with `hasRevisions()` and `maxRevisions`, all status-checking methods (`getIsDraft`, `getIsRevision`, `getIsCanonical`, etc.), draft ownership and peer permissions, query parameters, plugin considerations for `afterSave()` side effects

**New reference files (craft-site skill):**
- **search.md** (270 lines) — Search system: full search syntax (boolean, field-targeted, wildcards, exact phrases), Twig search queries with pagination, search configuration (`defaultSearchTermOptions`, fulltext settings), search indexing internals (`searchindex` table, default indexed attributes), rebuilding commands, score and ranking
- **feeds.md** (265 lines) — Feeds and XML output: complete RSS 2.0, Atom, and JSON Feed templates, XML sitemap and sitemap index, custom routes in `config/routes.php`, date filters (`|rss`, `|atom`), multi-site feed routes

**Expanded reference files:**
- **element-index.md** (368 → 631 lines) — New "Extending Element Indexes via Events" section: 11 event reference table, adding custom columns to Users index (register + render + query prep), adding sidebar sources, custom bulk actions (full `ElementAction` class pattern), condition rules, metadata, sort options, built-in User sources
- **permissions.md** (473 → 503 lines) — Rewritten dynamic permissions section: parameterized UID convention (following Craft's `assignUserGroup:{uid}` pattern), `Permissions` class constants with namespace, `doesUserHavePermission()` resolution logic (admin bypass, lowercase storage), permission property table (`label`, `nested`, `info`, `warning`)

### Skill boundary refinement

- **headless.md** moved from craftcms to craft-site — consuming GraphQL APIs, preview tokens, and front-end framework integration (Next.js, Nuxt, Astro) are site-building concerns, not backend PHP development. Building custom GraphQL types/mutations remains in craftcms via `graphql.md`.
- **craftcms SKILL.md** — Added explicit "Do NOT trigger for consuming GraphQL/headless APIs from front-end frameworks" clause. Removed "headless, headless CMS" from triggers. Narrowed GraphQL triggers to "GraphQL custom types, GraphQL custom mutations, GraphQL schema building".
- **craft-site SKILL.md** — Added headless consumer triggers: "headless, headless CMS, GraphQL queries, preview tokens, Next.js, Nuxt, Astro, consuming GraphQL API, front-end framework integration".

### Trigger keyword expansion

- **craftcms SKILL.md** — Added trigger keywords for all 7 new reference topics: `EVENT_AUTHORIZE_VIEW`, `EVENT_AUTHORIZE_SAVE`, `canView`, `canSave`, `canDelete`, element authorization, defense-in-depth, query scoping, `EVENT_BEFORE_PREPARE`, session invalidation, `passwordResetRequired`, elevated session, `Table::SESSIONS`, custom field type build, field type development, `normalizeValue`, `serializeValue`, `inputHtml`, `BaseCondition`, `ElementCondition`, condition rule, condition builder, system messages, `composeFromKey`, email sending, Mailer, deployment, zero-downtime deploy, atomic deploy, `craft up`, `project-config/apply`, `allowAdminChanges`, drafts, revisions, provisional draft, `canCreateDrafts`, `applyDraft`, `getIsDraft`, `getIsRevision`.
- **craft-site SKILL.md** — Added trigger keywords: RSS feed, Atom feed, JSON Feed, XML sitemap, `feed.xml`, `sitemap.xml`, `|rss`, `|atom`, search page, search results, `.search()`, search index, search form, search configuration.

### Trigger evaluation

- Ran trigger evaluation against 20 queries per skill (10 should-trigger, 10 should-not-trigger). Results: craftcms 100%, craft-site 100% after headless.md move.

### Quality audit (gap files)

- All 9 new files reviewed for grammar, cross-references, code accuracy, and style consistency
- Fixed: `can*()` method visibility description (public, not protected), `ddev craft db/search-indexes` → `ddev craft search/reindex`, null-unsafe sitemap template, null-unsafe category field access in RSS, wrong docs URL in email.md, GraphQL methods description, queue job naming convention, sessions table schema, deployment pipeline commands, `hasDrafts()` code example
- Cross-reference audit: 90+ references verified, zero broken links in new files

## 1.1.1 -- 2026-04-14

### Fixed

- **craft-twig-guidelines**: Variable naming convention was incorrectly enforcing snake_case for multi-word Twig variables and flagging camelCase as an error. Now correctly requires camelCase (`buttonText`, `containerClass`) and flags snake_case (`button_text`, `container_class`) as wrong.
- **craft-project-setup**: Project template `templates.md` said "No camelCase" — now says multi-word uses camelCase with examples.
- **README**: Updated install instructions to include marketplace registration step.

## 1.1.0 -- 2026-04-12

Major expansion across all skills. Content modeling overhaul, 10 new reference files, new project setup skill, validation coverage, and storage architecture documentation.

### New

- **craft-project-setup** skill -- scaffolds CLAUDE.md and .claude/rules/ tailored to project type (plugin, site, module, hybrid)
- **multi-site-patterns.md** -- language switchers, hreflang, 4 site architectures, cross-site queries, translations, site detection
- **plugin-vite.md** -- VitePluginService for CP asset bundles, HMR, TypeScript/Vue, DDEV dev server
- **testing.md** -- Pest + Codeception, element factories, HTTP/queue/DB assertions, mocking, console/event testing
- **headless.md** -- headlessMode, GraphQL API, CORS, preview tokens, hybrid patterns, Next.js/Nuxt/Astro
- **configuration.md** -- general.php fluent API, .env variables, app.php overrides, Redis, config priority order
- **users-and-permissions.md** -- CMS editions, user groups, addresses, permissions architecture, field layout UI elements
- **composition-patterns.md** -- split from atomic-patterns.md; molecules, organisms, structural embed, component creation
- **feed-me.md** plugin reference -- data import, field mapping, duplicate handling, CLI
- **imager-x.md** plugin reference -- batch transforms, named presets, effects, optimizers, external storage

### Changed

- **craft-content-modeling**: major rewrite
  - Accurate entrification timeline (4.4 CLI, 5.0 CP disabled, 6.0 removal) replacing incorrect "deprecated" language
  - Entry type visual identity (icon, color, description, group, uiLabelFormat)
  - Field instances: reuse fields via per-context overrides instead of creating duplicates
  - Reserved field handles: 83+ handles documented with synonym table and active check instruction
  - CKEditor vs Matrix vs Content Block decision guide
  - Asset volumes/filesystems/transforms: three-layer model, architecture decisions, subpath rules
  - Storage architecture: five-table model, JSON keyed by instance UID, nested set structures, draft reuse
  - Project config: `project-config/touch` + `craft up` workflow as hard rule
  - CMS editions, section properties (maxAuthors, previewTargets), propagation methods
- **craft-php-guidelines**: restructured from 80-line stub to full skill with 5 reference files (PHPDoc standards, class organization, naming conventions, templates/patterns, tooling)
- **craftcms/architecture.md**: added plugin editions (declaring, checking, feature gating, CMS edition requirements) and Yii2 core validators (17 validators, conditional validation, custom messages)
- **craftcms/elements.md**: added CP edit pages (getCpEditUrl, asCpScreen, propagation UI, field layout designer, preview targets)
- **craft-twig-guidelines**: `???` operator guidance softened (OK with empty-coalesce or SEOmatic installed)
- **atomic-patterns.md**: split into atoms (367 lines) and composition (382 lines)
- All 6 agents: added environment rules (DDEV-only, symlinked paths, ECS scope), skill declarations, element template planning
- All skills: companion skills system (each skill declares co-dependencies for cross-loading)

### Fixed

- `web_fetch` to `WebFetch` across 22 files (matching actual tool name)
- `#ddev-generated` pitfall and example in ddev skill (was inverted/contradictory)
- Reserved handles used in content-patterns.md examples (`icon` to `topicIcon`/`serviceIcon`, `language` to `codeLanguage`)
- Bare `php craft` command in content-modeling (now `ddev craft`)
- Stale path reference in quality.md
- Portfolio field handle mismatch (`.myFeatured()` to `.featured()`)
- Content Block return type (was "Entry", now correctly "ContentBlock")
- Matrix Twig include missing `only` keyword
- Sprig plugin reference missing from craft-site SKILL.md table
- dateModified guidance: was self-contradictory ("never edit YAML" + "edit dateModified"), now uses `project-config/touch`

## 1.0.0 -- 2026-04-09

Initial release. 6 skills, 6 agents, project template, 20 plugin references.

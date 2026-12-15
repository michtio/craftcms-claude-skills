# Skills Overview

16 skills covering plugin development (extending Craft), site development (content modeling, Twig templates, front-end architecture), plugin references (a name-routed index of third-party plugin guidance), plugin release mechanics, gated builds with outside builders, Craft's MCP and OAuth servers, and managed hosting (Craft Cloud, Servd and fortrabbit). Reference files spread across each skill's `references/` directory.

## How Skills Load

Skills trigger automatically based on keywords in your prompt. Each skill also declares **companion skills** that load alongside it, so related knowledge is always available. You rarely need to load a skill manually.

Every skill has explicit "NOT for" boundaries to prevent cross-skill misfires. For example, asking about Twig templates triggers `craft-site`, not `craftcms` -- even though both involve Craft CMS.

---

## craftcms

**Track:** Plugin Development
**Reference files:** 31 (approximately 14,900 lines)
**SKILL.md:** 219 lines

The largest skill in the pack. Covers the entire surface for extending Craft CMS 5 through plugins and modules: elements, element queries, services, models, records, controllers, migrations, queue jobs, console commands, field types (built-in and custom), events, behaviors, Twig extensions, utilities, widgets, filesystems, permissions, debugging, testing, GraphQL, and all configuration (general.php, app.php, bootstrap, caching, deployment, drafts/revisions, email, sessions, conditions).

**When it triggers:** Any prompt involving PHP plugin or module development. Keywords include custom element types, custom field types, webhooks, API endpoints, queue jobs, migrations, CP settings pages, Craft configuration, permissions, GraphQL schema building, controllers, events, ECS/PHPStan, deployment, and CI/CD.

**Companion skills:** `craft-php-guidelines` (always), `ddev` (always), `craft-garnish` (when CP JavaScript is involved).

**Boundary:** Does NOT trigger for front-end Twig templates, content modeling decisions, or consuming GraphQL from front-end frameworks. Those belong in `craft-site` and `craft-content-modeling`.

---

## craft-php-guidelines

**Track:** Plugin Development
**Reference files:** 6 (approximately 630 lines)
**SKILL.md:** 141 lines

PHP coding standards and conventions for Craft CMS 5. PHPDoc requirements (every class, method, property), section headers with `=========` separators, class organization, naming conventions (services, queue jobs, records, events, enums), control flow patterns (early returns, match over switch), ECS and PHPStan configuration, and the verification checklist.

**When it triggers:** Any prompt involving writing, editing, or reviewing PHP in a Craft plugin or module. Also triggers when running ECS, PHPStan, or scaffolding with `ddev craft make`.

**Companion skills:** `craftcms` (always), `ddev` (always).

**Boundary:** Does NOT trigger for front-end Twig templates (use `craft-twig-guidelines`) or CP JavaScript (use `craft-garnish`).

---

## craft-content-modeling

**Track:** Site Development
**Reference files:** 7 (approximately 1,525 lines)
**SKILL.md:** 303 lines

Content architecture for Craft CMS 5. Covers section types (Single, Channel, Structure), entry types (global, visual identity, reserved handles), field types and field instances, Matrix configuration (CKEditor vs Matrix vs Content Block decision guide), relations and eager loading, multi-site propagation, entrification (migrating categories/tags/globals to entries), CMS editions, and the reuse-first field workflow that audits existing fields before proposing new ones.

**When it triggers:** Any prompt involving content architecture decisions: creating sections, choosing field types, configuring Matrix, setting up relations, planning multi-site content, designing field layouts, or planning taxonomies.

**Companion skills:** `craft-site` (always), `craft-twig-guidelines` (always), `ddev` (always).

**Boundary:** Does NOT trigger for PHP plugin development, custom field type code, front-end Twig templates, or build chain configuration.

---

## craft-site

**Track:** Site Development
**Reference files:** 21 core references (plugin references moved to the `craft-plugins` skill)
**SKILL.md:** 122 lines

Front-end Twig development with atomic design patterns. Covers the full site template surface: atoms, molecules, organisms, the props/extends/block pattern, layout chains, view routing, content builders, image presets, Tailwind CSS conventions (named-key collections, brand tokens, utilities prop), JavaScript boundaries (Alpine/DataStar/Vue decision tree), Vite build chain, multi-site patterns (language switchers, hreflang), front-end authentication (login, registration, password reset, profile editing), search, feeds (RSS, Atom, JSON Feed, XML sitemap), headless/hybrid patterns (GraphQL API, preview tokens, Next.js/Nuxt/Astro), and third-party integration (GTM, analytics, CMP).

The plugin reference library now lives in the dedicated `craft-plugins` skill (see below). When a front-end task involves a specific plugin, that skill loads and routes to the right reference.

**When it triggers:** Any prompt involving Craft CMS front-end templates, components, layouts, Vite setup, responsive images, search pages, feeds, authentication flows, or plugin integration (Blitz caching, SEOmatic, Sprig, Formie).

**Companion skills:** `craft-twig-guidelines` (always), `craft-content-modeling` (always), `ddev` (always).

**Boundary:** Does NOT trigger for PHP plugin/module development or content modeling decisions without a template context.

---

## craft-plugins

**Track:** Plugin References
**Reference files:** 25 plugin references
**SKILL.md:** routing index

A name-routed index of third-party plugin guidance. Covers 25 Craft plugins with detailed configuration, Twig API, PHP/programmatic API, migrations, deployment, and common pitfalls: SEOmatic, Blitz, Formie, ImageOptimize, CKEditor, Sprig, Element API, Retour, Navigation, Hyper, Colour Swatches, Password Policy, Typogrify, Cache Igniter, Knock Knock, Elements Panel, Sherlock, Embedded Assets, Amazon SES, Timeloop, Feed Me, Imager-X, Vite, Warp (passwordless member auth: magic links, one-time codes, passkeys, sessions), and Social Login (OAuth and SSO sign-in).

This skill exists so plugin guidance is discoverable from **any** altitude. The references previously lived under `craft-site`, which meant a back-end task (a Formie form built in a content migration, a Feed Me import job, an Amazon SES transport swap) never surfaced them. The `craft-plugins` description triggers on plugin names in any context — front-end, PHP, migration, or deployment — and routes to the matching reference.

**When it triggers:** Any prompt that names a covered plugin, regardless of whether the work is Twig, PHP, content modeling, or deployment.

**Companion skills:** `craftcms` (for plugin PHP/migration work), `craft-site` (for plugin rendering/styling), `craft-content-modeling` (for fields/volumes/multi-site), `craft-cloud` / `servd` / `craft-fortrabbit` (for deployment and edge caching).

**Boundary:** Does NOT trigger for Craft core APIs with no plugin named (`craftcms`), front-end template architecture in general (`craft-site`), or content modeling in general (`craft-content-modeling`).

---

## craft-twig-guidelines

**Track:** Site Development
**Reference files:** 0 (self-contained at 341 lines)
**SKILL.md:** 341 lines

Twig coding standards for Craft CMS 5 templates. Variable naming (camelCase, no abbreviations), null handling (`??` operator, `???` with empty-coalesce plugin), whitespace control (`{%-` trimming, never `{%- minify -%}`), include isolation (`only` keyword always required), Craft Twig helpers (`{% tag %}`, `tag()`, `attr()`, `|attr`, `|parseAttr`, `|append`, `svg()`), `collect()` conventions for props and class collections, and comment headers with `=========` separators.

**When it triggers:** Any prompt involving writing, editing, or reviewing `.twig` files in a Craft CMS project -- even small edits.

**Companion skills:** `craft-site` (always), `craft-content-modeling` (always).

**Boundary:** Does NOT trigger for Twig architecture patterns or template routing (use `craft-site`), PHP code (use `craft-php-guidelines`), or content modeling (use `craft-content-modeling`).

---

## craft-garnish

**Track:** Plugin Development
**Reference files:** 5 (approximately 2,120 lines)
**SKILL.md:** 63 lines

Garnish -- Craft CMS's undocumented built-in JavaScript UI toolkit for the control panel. Covers the class system (`Garnish.Base.extend`, inheritance, events, listeners, destroy lifecycle), UI widgets (Modal, HUD, DisclosureMenu, MenuBtn, Select, CustomSelect, ContextMenu), drag system (BaseDrag, DragSort, DragDrop, DragMove), form widgets (NiceText, CheckboxSelect, MixedInput, MultiFunctionBtn), utilities (key constants, custom jQuery events, ARIA/focus management), and Craft integration (GarnishAsset, webpack externals, `Craft.*` class pattern, Twig JS blocks).

This is the only documentation that exists for Garnish -- the official Craft docs do not cover it. Source-validated against the Craft CMS repository.

**When it triggers:** Any prompt involving JavaScript in the Craft CP: modals, drag-and-drop, disclosure menus, menu buttons, selection interfaces, CP asset bundles, Garnish classes, or CP memory leak debugging.

**Companion skills:** `craftcms` (when PHP asset bundles or CP templates are involved), `craft-php-guidelines` (when editing PHP files). Skips both for pure JS tasks to save context.

**Boundary:** Does NOT trigger for front-end JavaScript (Alpine, Vue, htmx) or Twig templates.

---

## craft-pest

**Track:** Plugin Development
**Reference files:** 5
**SKILL.md:** ~130 lines

Testing Craft plugins and modules with Pest, primarily via `markhuot/craft-pest-core`. Leads with **isolation** rather than assertions, because the dominant failure mode in Craft plugin testing isn't a wrong assertion — it's a suite writing to a database it shouldn't, or passing only because of ambient state on the developer's install. Both are silent, and both look like a green suite.

The two facts that cause data loss, verified in package source rather than taken from the README (neither is stated there):

- **Rollback is opt-in.** `TestCase` boots Craft and mixes in ~15 traits, but `RefreshesDatabase` is not one of them. Bind both in `tests/Pest.php`, or every factory write commits permanently.
- **The env override is cwd-bound.** `InstallsCraft::loadPhpunitXmlEnvironmentVariables()` reads only `getcwd().'/phpunit.xml(.dist)'` and does not parse `--configuration=`, so running a plugin suite from a shared project root discards the plugin's own DB pins and runs against the live database.

Also covers: pinning `CRAFT_DB_DATABASE` in `phpunit.xml.dist` with an early `config/db.php` guard, installing the plugin under test (`InstallsCraft` never does), Craft internals that bite in tests (permission-tree memoization and `UserPermissions::reset()`, why real `loginByUserId()` fails under CLI, `UTC_TIMESTAMP()` in raw fixtures, muting every audit/event surface, queue stubs, project-config writes inside rolled-back transactions), factories and HTTP/queue/DB assertions, shared-playground hygiene, `Install.php` vs migration drift in the test DB, and CI test jobs (`check-cs` not `fix-cs`, invoked from the plugin root).

**Verified against** `markhuot/craft-pest-core` 3.2.2 and `craftcms/cms` 5.10.11.

**When it triggers:** Any prompt about tests for a Craft plugin or module — Pest setup, `RefreshesDatabase`, `phpunit.xml.dist`, factories, test databases, orphaned test data, order-dependent flakes, CI test jobs — and symptom reports like "tests pass locally but pollute the database."

**Companion skills:** `craftcms` (when the code under test is also being changed), `craft-php-guidelines` (standards for the test files), `ddev` (the `ddev exec --dir` invocation).

**Boundary:** Does NOT trigger for front-end/JS testing (Playwright, Vitest) or for PHP style/static analysis. Codeception basics stay in `craftcms` (`testing.md`), which now points here for everything Pest.

---

## craft-plugin-release

**Track:** Plugin Development
**Reference files:** 2
**SKILL.md:** ~140 lines

Release mechanics for Craft plugins. A release involves three independent systems — git tags, Packagist, and GitHub release objects — that drift from each other silently while every observable signal reports success. The skill is the checklist and risk model for keeping them in agreement.

The centerpiece failure: a tag whose `composer.json` still carries the previous `version` is **silently skipped by Packagist** ("Skipped tag X, tag does not match version Y in composer.json") while the GitHub webhook returns `202 Accepted`. Rules: bump `version` in the same commit that dates the changelog, verify against the tag's own blob (`git show <tag>:composer.json`), and confirm what Packagist actually serves at `repo.packagist.org/p2/<name>.json` (never the staler `packagist.org/packages/<name>.json`).

Also covers: the bump-or-omit trade-off on the `version` key, the tag recreation risk model (unserved tags are safe to recreate; served tags never), GitHub release objects drifting from tags, `gh release edit` vs the `gh api PATCH` footgun that unbinds a release from its tag, `releases/latest` 404ing when everything is a prerelease, draft releases minting their tag at publish time, two-way `origin...origin` branch comparison before promotion, and Composer path repositories for multi-plugin local development (canonical semantics, no `exclude`, `extra.branch-alias`, duplicate package names).

**When it triggers:** Cutting, preparing, verifying, or debugging a plugin release; version bumps; tagging; Packagist not serving a version; `gh release` operations; promoting a dev branch to a release branch; path-repository resolution issues.

**Companion skills:** `craft-php-guidelines` (composer hygiene, commit conventions), `craftcms` (CI workflows in `quality.md`), `craft-pest` (suite green before tagging).

**Boundary:** Does NOT cover writing changelog entries, CI workflow YAML (that's `craftcms` `quality.md`), or plugin store listings.

---

## ddev

**Track:** Shared (both plugin and site development)
**Reference files:** 0 (self-contained at 250 lines)
**SKILL.md:** 250 lines

DDEV local development environment for Craft CMS. Covers config.yaml settings, shorthand commands (`ddev composer`, `ddev craft`, `ddev npm`), add-ons (Redis, Mailpit), custom commands, Vite dev server exposure, database import/export, Xdebug toggling, site sharing, and troubleshooting.

**When it triggers:** Any prompt involving `ddev` commands, `.ddev/config.yaml` configuration, local development environment setup, PHP/Node version management, or container troubleshooting.

**Companion skills:** `craftcms` (always), `craft-php-guidelines` (always).

**Boundary:** Does NOT trigger for production deployment, CI/CD, or Docker outside of DDEV.

---

## craft-project-setup

**Track:** Shared (both plugin and site development)
**Reference files:** 0 (self-contained at 414 lines, plus template files)
**SKILL.md:** 414 lines

Interactive project scaffolding. Detects project type from `composer.json`, `.ddev/config.yaml`, and directory structure. Generates a tailored `CLAUDE.md` and `.claude/rules/` directory for plugin, site, module, hybrid, or monorepo projects.

**When it triggers:** Prompts like "set up Claude for this Craft project", "initialize CLAUDE.md", "scaffold project config", or starting work in a new Craft project that lacks configuration.

**Companion skills:** None at activation (it generates config that references other skills).

**Boundary:** Does NOT trigger for non-Craft projects, installing Craft itself, or writing code.

---

## craft-cloud

**Track:** Shared (both plugin and site development, when hosted on Cloud)
**Reference files:** 13 (approximately 2,330 lines)
**SKILL.md:** 131 lines

Craft Cloud, Pixel & Tonic's serverless hosting platform. Covers the `craft-cloud.yaml` config file, the Build → Migrate → Release deploy pipeline, the `craftcms/cloud` extension package (with `App::isEphemeral()` patterns and the `cloud.esi(...)` Twig helper), edge image transforms via Cloudflare Images, edge static caching with nested `cache:` → `rules:`, MySQL 8 / Postgres 15 constraints (no MariaDB, no `tablePrefix`), Console-based command runner and scheduled cron (hourly minimum), auto-processed queue jobs (15-minute cap), headless apps and RFC 9421 request signing (bot-detection 429/503 mitigation), build-artifact URLs (`cloud.artifactUrl()`), plugin Cloud-compatibility requirements, and self-hosted → Cloud migration.

**When it triggers:** Prompts like "deploy to Craft Cloud", "configure `craft-cloud.yaml`", "make this plugin Cloud-compatible", "migrate to Craft Cloud", or any mention of `App::isEphemeral()`, `cloud.esi()`, the `craftcms/cloud` package, or `CRAFT_CLOUD_*` env vars. Also auto-loaded as a companion to `craftcms` and `craft-site` when the project is detected as a Cloud project (`craft-cloud.yaml` at repo root, or `craftcms/cloud` in `composer.json`).

**Companion skills:** `craftcms` (for plugin Cloud-compat work), `craft-site` (for edge caching / ESI in templates), `ddev` (for local-dev parity), `craft-php-guidelines` (for plugin PHP edits).

**Boundary:** Does NOT cover Servd (see the `servd` skill), fortrabbit (see the `craft-fortrabbit` skill), or generic Craft deployment (Forge, bare metal — see `craftcms/deployment.md`). Does NOT cover general DDEV usage unrelated to Cloud parity.

---

## servd

**Track:** Shared (both plugin and site development, when hosted on Servd)
**Reference files:** 6 (approximately 550 lines)
**SKILL.md:** 117 lines

Servd (servd.host), a Craft-specialised managed hosting platform. Covers git push-to-deploy and the `servd.yaml` build config, the local → staging → production workflow with uni-directional Project Config sync, the `servd/craft-asset-storage` plugin (S3-backed Flysystem volumes on the `svdcdn.com` CDN, off-server image transforms, Imager-X/ImageOptimize integrations), Servd's static caching (full vs tag-based purge, `{% dynamicInclude %}`, CSRF injection, cache-busting) and running Blitz alongside it in reverse-proxy mode, MariaDB/MySQL over an SSH tunnel, automatic + manual backups, the Dedicated Queue Runner, the ephemeral load-balanced filesystem (Redis + remote volumes for runtime files), and Servd-vs-Craft-Cloud differences.

**When it triggers:** Prompts like "deploy to Servd", "host Craft on Servd", "set up Servd asset storage", "run Blitz on Servd", or any mention of `servd.yaml`, `servd/craft-asset-storage`, `SERVD_PROJECT_SLUG`, the `*.files.svdcdn.com` CDN, or the Dedicated Queue Runner. Also auto-loaded as a companion to `craftcms` and `craft-site` when the project is detected as a Servd project (`servd.yaml`, the `servd/craft-asset-storage` package, or `SERVD_*` env vars).

**Companion skills:** `craftcms` (for plugin/ephemeral-filesystem work), `craft-site` (for static caching / `{% dynamicInclude %}` in templates), `ddev` (for local dev), `craft-php-guidelines` (for plugin PHP edits).

**Boundary:** Does NOT cover Craft Cloud (use the `craft-cloud` skill), fortrabbit (use the `craft-fortrabbit` skill), or generic Craft deployment (Forge, bare metal — see `craftcms/deployment.md`).

---

## craft-fortrabbit

**Track:** Shared (both plugin and site development, when hosted on fortrabbit)
**Reference files:** 5 (approximately 515 lines)
**SKILL.md:** 110 lines

fortrabbit (fortrabbit.com), managed PHP hosting with a Craft CMS software template. Covers git push-to-deploy through the fortrabbit GitHub App, the template's build and post-deploy commands (`migrate/all`, `project-config/apply`, `clear-caches/all`), the merge deployment strategy with the `/config/project` replace pattern, the `.fortrabbit/deploy.yml` deploy file and its replace-by-default behaviour, the `CRAFT_*` ENV vars mapped from `FORTRABBIT_DB_*` platform variables, production settings, the persistent storage for local asset volumes and rsync sync, MySQL over SSH and an SSH tunnel, the Craft queue and image transforms in a worker job, crons, platform limits (no root, no sendmail, heavy binaries in jobs only), and DDEV local development.

**When it triggers:** Prompts like "deploy Craft to fortrabbit", "host Craft on fortrabbit", "pull the fortrabbit database into DDEV", "run the Craft queue in a fortrabbit worker", or any mention of `.fortrabbit/deploy.yml`, `FORTRABBIT_DB_*` variables, `*.frbit.app` / `*.frbit.cloud` hostnames, `ssh.<region>.frbit.app`, or an `en-xxxxxx` environment ID. Also auto-loaded as a companion to `craftcms` and `craft-site` when the project is detected as a fortrabbit project (a `.fortrabbit/` deploy file or `FORTRABBIT_*` references).

**Companion skills:** `craftcms` (for queue jobs and filesystem code), `craft-site` (for transforms and `{% cache %}` in templates), `ddev` (for local dev), `craft-plugins` (for Blitz, Imager-X and other plugin config).

**Boundary:** Does NOT cover Craft Cloud (`craft-cloud`), Servd (`servd`), or generic Craft deployment (Forge, bare metal — see `craftcms/deployment.md`). Platform operations that are not Craft-specific (creating apps, the fortrabbit MCP server) live in fortrabbit's own agent plugin, `fortrabbit/agent-skills`.

---

## craft-mcp

**Track:** Shared (site setup and plugin/module extension)
**Reference files:** 7 (approximately 950 lines)
**SKILL.md:** 95 lines

Craft 5.12's MCP servers, OAuth authorization server and personal access tokens. Covers the authenticated, public and stdio (`mcp/serve`) servers and their access levels (`mcp:read`, `mcp:write`, `mcp:admin`), Settings → MCP and every `config/mcp.php` / `config/oauth.php` key, OAuth signing keys (`oauth/generate-keys`, `CRAFT_OAUTH_PRIVATE_KEY` / `CRAFT_OAUTH_PUBLIC_KEY`), dynamic client registration, token lifetimes and rate limits, personal access tokens (which can't carry MCP scopes), connecting Claude Code over HTTP or stdio on DDEV, production, Craft Cloud, Servd and fortrabbit, the snake_case tool catalogue, plugin MCP tools (naming, annotations, scopes), `InputSchemaFieldInterface` / `McpOutputFieldInterface`, OAuth resources, and what exposing MCP means for security.

**When it triggers:** Prompts like "connect Claude Code to my Craft site", "set up Craft's MCP server", "register an MCP tool from my plugin", "use a personal access token", or any mention of `mcp/serve`, `oauth/generate-keys`, `CRAFT_OAUTH_*`, `config/mcp.php`, `/admin/mcp/auth` or a Craft MCP tool name such as `elements_list`. Version-aware: on a project below 5.12 it says MCP needs 5.12 and how to upgrade.

**Companion skills:** `craftcms` (plugin PHP, GraphQL authentication in `graphql.md`), `ddev` (local HTTPS and `ddev craft`), `craft-cloud` / `servd` / `craft-fortrabbit` (where the OAuth keys live on each host).

**Boundary:** Does NOT cover Chrome DevTools MCP or other non-Craft MCP servers, GraphQL schema tokens (`craftcms/graphql.md`), or hosting deploys unrelated to MCP.

---

## craft-gated-build

**Track:** Plugin Development (build flow)
**Reference files:** none (the protocol lives in `docs/outside-builders.md` and `docs/brief-format.md`)
**SKILL.md:** 173 lines

Runs one approved slice through the outside builders a project's `.ai/skills-profile.json` names (a local AI, a script), in profile order, while keeping the 1.31.0 gates. `craft-gate-writer` commits the locked gate tests first; each builder gets a brief file and writes a hand-back that `scripts/handback_check.py` checks; the main session reruns the gate and both lock checks and starts `craft-review-checker`; fix rounds stop after 3. The tree is reset before each builder. A builder that exits 3 (unavailable), fails or times out is skipped and named in the report, and `craft-feature-builder` builds from the same brief when every outside builder fails.

**When it triggers:** Only when `.ai/skills-profile.json` names builders: "build this slice with the outside builders in our profile", "the local AI builder's hand-back failed the check", "the first builder exited 3".

**Companion skills:** `craftcms` and `craft-pest` (through the agents it starts).

**Boundary:** Does NOT trigger for a plain build request without a profile naming builders: `craft-feature-builder` handles those exactly as in 1.31.0. Project setup and the profile's setup answers belong to `craft-project-setup`.

---

## Skill Boundaries at a Glance

Understanding which skill handles what prevents misfires and gets you better results.

| Question | Skill |
|----------|-------|
| "How do I build a custom element type?" | `craftcms` |
| "What section type should I use for a blog?" | `craft-content-modeling` |
| "Build a card component with props" | `craft-site` |
| "What's the naming convention for services?" | `craft-php-guidelines` |
| "How do I add a modal in my plugin's CP?" | `craft-garnish` |
| "How do I expose the Vite dev server in DDEV?" | `ddev` |
| "Set up this project for Claude Code" | `craft-project-setup` |
| "Should I use camelCase in Twig variables?" | `craft-twig-guidelines` |
| "Configure Redis for caching" | `craftcms` (config-app.md) |
| "Build a language switcher" | `craft-site` (multi-site-patterns.md) |
| "Plan a multi-site content model" | `craft-content-modeling` |
| "Add drag-to-reorder to my settings page" | `craft-garnish` |
| "Connect Claude Code to my Craft site over MCP" | `craft-mcp` |
| "Build this slice with the outside builders in our profile" | `craft-gated-build` |
| "Set up Pest tests for my plugin" | `craft-pest` |
| "My tests are writing to the dev database" | `craft-pest` (isolation.md) |
| "Deploy Craft to production" | `craftcms` (deployment.md) |
| "Set up login and registration forms" | `craft-site` (auth-flows.md) |

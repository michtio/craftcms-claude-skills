# evals/

Token-budget and trigger-quality tooling for this plugin's 16 skills and 8
agents. Nothing in here ships to users — it's measurement and regression
tooling for whoever edits `skills/*/SKILL.md` or `agents/*.md`.

## Two tiers

**Every push: deterministic, no model.** `sh scripts/check.sh` (also what CI runs) checks
frontmatter, version tags, every Craft symbol and the MCP/config tables against the
`craftcms/cms` source index, the `facts` of every behaviour case (`facts_check.py`)
and lexical routing against `routing-baseline.json` (`lexical_route.py`). These catch
the errors that matter most, text that contradicts the source, without spending
any of the seat's usage.

**Release time only: AI evals, scoped.** `release_evals.py` runs `claude -p` only for
cases that depend on files changed since the last tag, plus `smoke.json`. Passes are
cached by content hash (`.cache/`, never committed), each case runs once with one
retry, a usage-limit message stops the run and counts as an error rather than a
failure, and the call count is printed. Always `--dry-run` first. For listing
changes, run `scenario_check.py`: the realistic prompts in `scenarios.json`, each inside
a fixture project, passing when an expected skill loads (one call each, stopped at the routing decision
after one turn). A scenario may also list `expect_none`, and may leave `expect_any` out (any routing is fine): it fails when any `expect_none` skill loads,
which guards a skill against stealing prompts that belong elsewhere (`plain-build-no-profile`
keeps `craft-gated-build` off a plain build request). `--changed` runs only the scenarios whose
`expect_any` or `expect_none` skills' listings (SKILL.md frontmatter) changed since the last tag. It replaces a
full `route.py` A/B (about 800 calls) as the release gate; `route.py --changed-only`
stays for a deliberate A/B.
Agent cases (`behavior-sets/agents.json`) set their own `tools` and `max_turns`, and can
require agents (`expect_agent`, `expect_agents`) and cap the agents started (`max_agents`,
counting nested ones). A case whose agent writes files sets `copy_cwd` (runs in a throwaway
git copy of the fixture) and optionally an `overlay` copied on top, such as an approved spec;
`timeout` overrides the per-call limit. One such case is one `claude -p` call that runs several agents, so it costs more
than a skill case: `deep-review-team-planted` runs the deep reviewer and its checkers on
a planted diff (`fixtures/review/orders-plugin`); `builder-checker-small-sensitive` runs the
feature builder on a small controller change and expects one security-only checker. `--out` keeps each answer for reading
a failure.
Repeated runs: a read-only agent case on a fixture may set `"runs": 2` or `3`; `--runs N`
(at most 3) then repeats it, only when the case is selected (its files changed, or `--only`),
with no retries, and prints `passed n/N` and the tokens per run. A plain release run runs
every case once. `review-weakened-tests` (a reviewer on weakened gate tests) and
`debugger-hypotheses` (a bug with two plausible causes) opt in. A builder case never repeats:
`facts_check.py` fails CI when a case that expects `craft-feature-builder` or
`craft-site-builder` sets `runs` above 1.
Never run AI evals in CI, nightly or on API credit.

| Tool | Tier | Makes model calls? |
|---|---|---|
| `facts_check.py` | every push | No |
| `lexical_route.py` | every push | No |
| `release_evals.py` | release | **Yes** (`--dry-run`: no) |
| `scenario_check.py` | release, listing changes | **Yes**, one per scenario (`--dry-run`: no) |
| `route.py --changed-only` | deliberate A/B only | **Yes** (`--dry-run`: no) |
| `behavior_check.py`, `trigger_check.py` | ad hoc, one set at a time | **Yes** |

## What each tool measures

| Tool | Question it answers | Makes model calls? |
|---|---|---|
| `measure_tokens.py` | How many tokens does each skill cost — split into the always-loaded listing (paid every session) vs the on-demand SKILL.md/references (paid only when triggered)? What does each agent preload? | No |
| `trigger-sets/*.json` | Fixtures: realistic queries per skill, each labeled `should_trigger: true/false`. Not a tool by itself — input to the two below. | No |
| `route.py` | Forced-choice routing: given ONLY a skill's listing text (description + when_to_use), isolated from the real installed skill set, which skill does the model pick for each query? A/B-able across two git refs. | **Yes** |
| `behavior_check.py` | Answer content: with the real installed skill set, does the answer to a prompt contain what the skill teaches (regex assertions from `behavior-sets/*.json`)? Run before and after an edit, since the skills are symlinked from the working tree. | **Yes** |
| `trigger_check.py` | Real-world recall/precision: with the actual installed production skill set (all plugins, no isolation), does a given skill's `Skill` tool call actually fire for each query? | **Yes** |

`route.py` and `trigger_check.py` answer related but different questions.
`route.py` is a controlled instrument — good for "did rewriting this
description help or hurt, holding everything else constant." `trigger_check.py`
is the uncontrolled ground truth — good for "does this actually fire for a
real user, competing against everything else installed," at the cost of only
checking one skill at a time and needing the real plugin installed locally.

## How to run them

### Token budget

```bash
# Human-readable report
uv run --with tiktoken python3 evals/measure_tokens.py

# Machine-readable snapshot
uv run --with tiktoken python3 evals/measure_tokens.py --json > evals/snapshot-$(date +%F).json

# Diff against a prior snapshot
uv run --with tiktoken python3 evals/measure_tokens.py --compare evals/snapshot-2026-05-04-post.json
```

Frontmatter (`description`, `when_to_use`, an agent's `skills:` field) is
parsed via the system `ruby` interpreter — the same parser
`scripts/validate-skills.sh` uses — not a Python YAML library, since this host
has no `pyyaml` and ruby is already a hard requirement for this repo's
tooling (ships with macOS and every GitHub ubuntu runner). This keeps the
documented `uv run --with tiktoken python3 ...` invocation unchanged; no
extra `--with` flags needed.

### Trigger fixtures

Each `trigger-sets/<skill>.json` is a flat array: `[{"query": "...", "should_trigger": true|false}, ...]`.
Positives should exercise *real* coverage from the skill's SKILL.md body, not
just restate its trigger-word list verbatim. Negatives should be near-misses
that genuinely belong to a sibling skill (e.g. a Servd query for the
craft-cloud set, a craftcms-core query for the craft-plugins set) — a
negative that isn't tempting proves nothing.

`craft-pest.json` is a merge of the three original rounds documented in
`craft-pest-workspace/EVAL-NOTES.md` (trigger-eval, addendum, tail), plus one
item moved over from the ddev set (see below) — 37 items total, not the
~16-per-skill size of the others, since it absorbed three historical rounds.

### Routing harness (route.py)

```bash
# ALWAYS dry-run a new invocation first — zero model calls, verifies setup
python3 evals/route.py --dry-run
python3 evals/route.py --dry-run --compare-ref main

# A/B: does a description rewrite on the working tree route better than main?
python3 evals/route.py --compare-ref main --runs 2 --workers 10

# Single condition, narrowed to one trigger set via a temp sets dir, full
# per-query output written to a file
python3 evals/route.py --sets evals/trigger-sets --out evals/route-results.json
```

Cost note: 16 skills x ~16-18 queries/skill x `--runs` x (1 or 2 conditions)
`claude -p` calls. At the default `--runs 1`, single-condition that's ~230
calls; `--compare-ref` doubles it. Budget accordingly, and prefer `--runs 1`
for a quick check, `--runs 2`+ only when you need to smooth model noise (see
Known Pitfalls below).

### Single-skill production recall check (trigger_check.py)

```bash
python3 evals/trigger_check.py evals/trigger-sets/craft-pest.json --target craft-pest
```

Run in the **foreground** — backgrounding it has produced empty output
before. Expect several minutes for ~20-30 queries at the default 5 workers.

### Answer-content check (behavior_check.py)

```bash
python3 evals/behavior_check.py evals/behavior-sets/craftcms.json --runs 2 > before.json
# ...edit the skill...
python3 evals/behavior_check.py evals/behavior-sets/craftcms.json --runs 2 > after.json
```

Each case is a full read-only agentic answer (`Skill,Read,Grep,Glob`), so a case costs a minute or two. The stderr summary lists the skills each run loaded. A case that fails with no skill loaded is a routing problem, not a content problem. Ordering assertions (`must_appear_before`) look only inside fenced code blocks, and they pass when the later step never appears in code.

## How to read results

- **route.py** prints `pass/total` overall and per-skill. A query "passes" if:
  a positive's chosen skill matches the set's skill, or a negative's chosen
  skill does *not* match. `--compare-ref` adds an A/B delta table — read the
  per-skill rows, not just the overall number, since a wash in total score
  can hide a regression in one skill offset by a gain in another.
- **trigger_check.py** prints `recall` (how many of the positives actually
  fired the target skill) and `precision_negatives_correct` (how many
  negatives correctly stayed quiet) separately, since they fail for
  different reasons: low recall means the description's trigger words don't
  cover real phrasing; a negative miss means the description is too eager
  and is stealing queries that belong to a sibling skill.
- **measure_tokens.py --compare** sorts by absolute token delta, descending,
  so the biggest movers are at the top regardless of whether they're a new
  skill or growth in an existing one. A skill with no `old_tokens` is new
  since that snapshot, not a regression.

## Known pitfalls

- **skill-creator's own `scripts/run_eval.py` cannot be used in this repo.**
  It synthesizes a throwaway slash command and scores a trigger only if the
  model's *first* tool call is `Skill`/`Read` naming that command's uuid.
  Because the real skills here are installed globally (symlinked into
  `~/.claude/skills` **and** registered via the plugin), the model calls the
  *real* skill instead, whose name lacks the uuid, and the harness scores a
  false negative on every query — confirmed with a control run against a
  mature skill (craft-garnish) and a near-verbatim copy of its own README
  example prompt, which also scored 0. `route.py` and `trigger_check.py`
  exist specifically to work around this.
- **Installed-skill isolation matters.** `route.py`'s whole design is built
  around disabling the real installed plugin (`enabledPlugins` + 13x
  `skillOverrides: "off"`) so only the synthesized `-x` commands' listing
  text competes. Forgetting this (e.g. hand-rolling a similar script without
  the settings.json) means the model routes to the real skill every time,
  regardless of what listing text you're trying to test.
- **The user's own CLAUDE.md can bias answers toward one skill.** A global
  `CLAUDE.md` with strong Craft-PHP conventions has been observed nudging
  ambiguous queries toward `craft-php-guidelines` in forced-choice routing
  tests, independent of description quality. If a skill's route.py score
  looks suspiciously strong, check whether the query is genuinely
  PHP-shaped or whether it's picking up this bias.
- **The 1,536-character listing window is a real cliff, not a soft guideline.**
  Claude Code concatenates `description + " - " + when_to_use` and truncates
  the combined text in the always-loaded skill listing beyond 1,536
  characters (`scripts/validate-skills.sh` enforces this at CI time). A
  description that reads fine in the file can have its tail silently
  dropped from routing consideration. `measure_tokens.py`'s "ALWAYS-LOADED
  SKILL LISTING" table reports `listing_chars` per skill — watch it stay
  under 1,536 on every edit, not just under the 1,024-char `description`-only
  cap.
- **Sonnet is noisy at low `--runs`.** The same query against the same
  listing text can flip between two adjacent skills (or a skill and NONE)
  across repeated calls, especially for genuinely ambiguous queries near a
  skill boundary. `--runs 1` is fine for a quick sanity check; treat a
  single-run regression in an A/B comparison as a hypothesis, not a verdict
  — rerun with `--runs 2` or more before concluding a description rewrite
  actually hurt. Measured on 2026-10-05: two identical runs of `main` at
  `--runs 2` (460 calls each) scored 420 and 410, so a gap of about 10/460
  overall, or 3 to 5 within one skill, is noise. Repeat both conditions at
  least twice before acting on a difference that size, and treat queries
  that flip "consistently" across only two runs as noise too.
- **Usage limits mid-run.** A long run can hit a usage limit partway, and
  every later call then fails. `route.py` counts those as errors (excluded
  from scores, with a warning above 5%) rather than wrong picks, but a
  condition that ran into the limit is still a smaller sample: rerun it.
- **The ddev → craft-pest crossover item.** "I need to write a GitHub Actions
  workflow that runs PHPStan and Pest tests on every pull request" is a
  correct negative for `ddev` (it's not a local-dev question) and was added
  as a positive to `craft-pest.json` since it falls under that skill's "CI
  jobs" / "no CI Pest job" coverage. `craft-pest-workspace/EVAL-NOTES.md`
  documents that near-identical CI-workflow phrasing has historically *not*
  triggered any skill in practice (the model answers GitHub Actions YAML
  confidently unaided) — kept as a should_trigger:true fixture anyway,
  since it tests intended coverage, not a currently-passing assertion.

## Files

- `measure_tokens.py` — token budget measurement (see above)
- `route.py` — forced-choice routing harness, A/B-able across git refs
- `trigger_check.py` — single-skill recall/precision check against the real installed skill set
- `behavior_check.py` + `behavior-sets/*.json` — answer-content check against the real installed skill set
- `trigger-sets/*.json` — fixtures, one file per skill, `[{query, should_trigger}, ...]`
- `snapshot-2026-05-04.json`, `snapshot-2026-05-04-post.json` — historical token snapshots (8 skills, pre-expansion)
- `snapshot-2026-10-05.json` — current token snapshot (13 skills); May→Oct total grew 251,863 → 466,944 tokens (+85%), roughly half from 5 new skills (craft-cloud, craft-pest, craft-plugin-release, craft-plugins, servd) and half from growth in the original 8

Run artifacts (`results*.json`, `route-results*.json`, `baseline.txt`, `*.log`)
are gitignored — only the fixtures and tooling above are tracked.

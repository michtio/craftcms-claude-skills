# Brief and hand-back format

This page defines two plain-text documents: the brief a builder receives and the hand-back it writes. Any builder can use them, human or AI, local or hosted. The builder reads one brief file, builds one slice, and writes one hand-back file.

## The brief

A brief is a markdown file. The header fields come first, one per line, as `Name: value`.

| Field | Meaning |
|---|---|
| `Slice:` | The slice id, for example `S1`. |
| `Gate commit:` | The commit that holds the locked gate tests, or `none` when the builder writes its own tests. |
| `Gate files:` | The test files in that commit, separated by single spaces. |
| `Pest command:` | The command that runs the gate. Run it exactly as written. Stack-specific: omit or replace for other stacks. |
| `Project root:` | The absolute path to work in: the project, or for an outside builder a throwaway clone of it (`docs/outside-builders.md`). Work only inside it. |
| `Craft version:` | The Craft CMS version the code must target. Stack-specific: omit or replace for other stacks. |

After the fields, each requirement is a level-2 heading followed by its text and its acceptance criteria, copied verbatim:

```
## R<n>

The requirement text (MUST or SHOULD).
AC<n>: Given ..., when ..., then ...
```

Then two more sections:

- `## Pointers`: file paths the builder must read before it writes code (conventions and known pitfalls).
- `## Rules`: always these four.
  - Never edit a gate file.
  - Stop at a passing gate.
  - At most 3 rounds.
  - Commit your work before writing the hand-back.

## Working rules

1. Read every pointer first.
2. Run the Pest command. It must fail before you build and pass when you stop.
3. Edit only files that are not gate files. A gate test that looks wrong is reported in the hand-back, never changed.
4. Stop as soon as the gate passes. Do not add scope.
5. Commit your work before writing the hand-back. The caller reviews the commits after the gate commit, and a dirty tree (any modified or untracked file) sends the slice back to you.

6. Work in a Craft repo uses the pack's agents, or a general-purpose agent only with an explicit tool list, never an unscoped one.

Briefs to the pack's own agents also follow the [run rules](agents.md#run-rules).

## The hand-back

After the work, write the hand-back file. It has exactly these six kinds of line. Each starts at the beginning of its line, in plain text, with no list marker, no bold and no code fence in the real file:

```
Gate flow: locked (<sha>)
Lock check (committed): exit <n>
Lock check (working tree): exit <n>
R<n>: PASS|FAIL|PENDING
Builder: <name>
Learnings: <text> | none
```

- `Gate flow:` is `locked (<sha>)` when the brief has a gate commit (`<sha>` is 7 to 40 hex characters and must match the brief's `Gate commit:`; one may be a prefix of the other). It is `builder-written (<reason>)` when the brief says `Gate commit: none`, for example `Gate flow: builder-written (no gate tests for this slice)`.
- `Lock check (committed):` is the exit code of `git diff --quiet <gate commit> HEAD -- <gate files>`.
- `Lock check (working tree):` is the exit code of `git diff --quiet <gate commit> -- <gate files> && sh -c 'g=$1; shift; for f; do [ "$(git rev-parse -q --verify "$g:$f")" = "$(git hash-object --no-filters -- "$f" 2>/dev/null)" ] || exit 1; done; ! git ls-files -v -- "$@" | grep -q "^[a-zS] "' lock <gate commit> <gate files>`. This compares your working tree and index with the gate commit, byte for byte, and fails when a gate file is marked skip-worktree or assume-unchanged. Run both lock checks from the repository root.
- Both lock lines are required when the flow is `locked`. Each must be `exit 0`. A nonzero code means a gate file changed, and the slice does not pass. With `builder-written` they are not required.
- One `R<n>:` line per `## R<n>` heading in the brief, with exactly one status. An `R<n>:` line for an id that is not in the brief is rejected.
- `Builder:` is your name, on one line.
- `Learnings:` is the last non-empty line of the hand-back, exactly once. Write `Learnings: none` when you found nothing. Otherwise put one line of text after the colon (separate items with ` ; `): a gap in the pack's rules that you hit (a rule that was silent, wrong or contradicted another), or a Craft stack fact together with its evidence (a documentation URL, a source path at a version, a probe you ran, or a failing test). A stack fact without evidence is left out. Never put secrets, absolute paths or client names in it.
- The caller, after verifying the hand-back, queues a `Learnings:` line that is not `none` with `python3 <pack>/scripts/learnings.py --project <root> add "<text>" --agent <builder>` (`<pack>` is the pack root; the script scrubs the text and queues nothing when the project says `Pack learnings: off`), and at the end of the build or review follows `<pack>/skills/craft-project-setup/references/pack-learnings.md`.

Status meanings:

- `PASS`: the requirement is met and its acceptance criteria hold under the gate.
- `FAIL`: you tried and the requirement is not met.
- `PENDING`: you did not get to it, or you are blocked.

A slice passes only when every `R<n>` line is `PASS`. `FAIL` and `PENDING` are valid lines, so report them honestly.

Format rules:

- Each required line appears exactly once. A duplicate is rejected.
- A line must start at column 0, with nothing before it.
- Lines inside a fenced code block (three backticks or three tildes) are ignored, so the real file must not put them in one.
- Any other text is allowed (notes, disputed tests) if it does not start with one of the line shapes above and comes before the `Learnings:` line.

A complete sample hand-back for a brief with R2 and R5 and a gate commit `3f2a9c1`:

```
Gate flow: locked (3f2a9c1)
Lock check (committed): exit 0
Lock check (working tree): exit 0
R2: PASS
R5: PASS
Builder: sample-builder
Learnings: none
```

## Check

`python3 scripts/handback_check.py --brief <brief-file> <handback-file>` checks the form. It exits 0 when every required line is present and well formed, and 1 with one message per problem otherwise. A hand-back that is missing a line does not count as a pass.

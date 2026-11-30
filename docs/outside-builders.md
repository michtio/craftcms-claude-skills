# Outside builders

An outside builder is a program other than the main assistant that builds one slice from a brief: a local AI running on your machine, a script, or a person. The protocol below is the same for all of them and needs no particular tool.

## Call form

```
<command> <brief-file> <handback-file>
```

The command is configured per builder. Because it comes from a file in the repository, the caller prints every builder command and runs none of them without the user's explicit yes to that list; without a yes, the slice is built by `craft-feature-builder` instead. The command receives two paths. It reads the brief (format in `docs/brief-format.md`), does the work in the project root named there, and writes the hand-back to the second path.

## Exit codes

| Exit | Meaning |
|---|---|
| 0 | done, hand-back written |
| 3 | unavailable (not installed, not running, no capacity): try the next builder at once |
| other | failed: try the next builder |

## Timeout

Each builder has a `timeout_minutes` value (see `docs/profile.md`). A builder that has not exited within `timeout_minutes` counts as failed. The pack's `scripts/run_builder.py` runs one builder with its timeout and kills the whole process tree when it expires (exit 124).

## Isolation

An outside builder's code never runs in the real project before the review checker has passed it. The caller (the `craft-gated-build` skill; full procedure in `skills/craft-gated-build/references/outside-builder-isolation.md`):

1. Makes a throwaway clone per builder, outside the project, at the base commit (`scripts/make_clone.py`: `git clone --no-local`, dead fetch and push URLs, no reflogs, no trace of the real path in its git folder). The builder runs there and never gets the real project path: the brief's `Project root:` is the clone, and so is its working directory.
2. Before each run, hashes the real repository's git folder control files (`.git/config`, `.git/hooks/`, `.git/info/`, `HEAD`, `commondir`, submodule configs and hooks, `.git` itself) and the working-tree folders of the local environment and the AI tools, such as `.ddev/` (full list in `scripts/repo_guard.py`). After the builder exits, it compares them by reading files, before any git command. Any difference fails the builder; the changed paths are named, restored from the saved copies, and the user is told. The guard sees writes only when it runs, so it runs again before every check or reset in the real project and right before the merge.
3. After exit 0, fetches the clone's HEAD into `refs/gated-build/<slice>` in the real repository, with `fetch.fsckObjects`. It never pulls and never checks the side ref out.
4. Runs `scripts/sideref_check.py <repo> <gate commit> refs/gated-build/<slice> --gate-files <gate files>`, git plumbing only. It fails when the side ref does not descend from the gate commit, touches a protected path (environment, CI, editor, hook-runner and git control files such as `.ddev/`, `.github/`, `.vscode/`, `lefthook.yml`, `.gitattributes`, anything under the real repository's `core.hooksPath`, and the instruction and settings files AI tools load, such as `AGENTS.md`; full list in `scripts/sideref_check.py`), changes the test configuration (`phpunit.xml.dist`, `tests/Pest.php`, `tests/bootstrap.php`, `config/db.php`, `.env` and the like, which decide the database the gate runs against), adds or changes a symlink or gitlink, or changes a gate file or drops it under its exact name. A failure disqualifies the builder.
5. Gives the review checker the side-ref diff. Only after it passes: `git merge --ff-only refs/gated-build/<slice>`, then both lock checks and the gate rerun in the real project.
6. Sends fix rounds to the same builder in the same clone and fetches again into the side ref. The clone is deleted after each builder, the side ref after the merge or the move to the next builder.

This is not a sandbox: a builder runs as the user who started it. The clone keeps the project path out of its brief, working directory and git folder, and the guard catches writes to the real repository's control files.

## Running tests in the clone

The clone is a fresh checkout of the base commit, so it has no installed dependencies (`vendor/`, `node_modules/`) and no running local environment. A builder that runs the gate itself sets that up inside the clone and removes it when it is done.

With DDEV, the clone carries the project's own `.ddev/config.yaml`, and DDEV project names must be unique (https://docs.ddev.com/en/stable/users/configuration/config/). Give the clone's project its own name before starting it, with `ddev config --project-name=<unique name>`, which rewrites `.ddev/config.yaml` in the clone. Never commit that change: the side ref check refuses any committed change under `.ddev/`. Remove the clone's DDEV project when done (`ddev delete --omit-snapshot --yes <name>`), since deleting the clone folder does not remove it.

## Before each builder

Each builder starts from a clean slice, so a failed builder leaves nothing behind for the next one.

1. Record the base commit.
2. Clear any skip-worktree or assume-unchanged flag (`git reset --hard` keeps them), then reset the real project to it: `git reset --hard <base>` and `git clean -fd`, inside the project root only. This removes work merged from a builder that failed in a later round.
3. Delete any old hand-back file.

Within one builder's fix rounds the clone is kept, so the builder fixes on top of its own work.

## After the builder exits

After every exit 0, in every round, the caller checks in this order:

1. The clone has no uncommitted work, the side ref passes `scripts/sideref_check.py`, and the hand-back checker passes (below). Then the review checker reads the side-ref diff, and the side ref is merged with `git merge --ff-only`.
2. Both lock checks, in the real project, from the repository root: `git diff --quiet <gate commit> HEAD -- <gate files>` and `git diff --quiet <gate commit> -- <gate files> && sh -c 'g=$1; shift; for f; do [ "$(git rev-parse -q --verify "$g:$f")" = "$(git hash-object --no-filters -- "$f" 2>/dev/null)" ] || exit 1; done; ! git ls-files -v -- "$@" | grep -q "^[a-zS] "' lock <gate commit> <gate files>`. A nonzero code disqualifies the builder: reset, next builder.
3. The gate, rerun by the caller in the real project.

Uncommitted work in the clone (`git diff-index --cached --name-only HEAD` or `git ls-files -o --exclude-standard` prints something; never porcelain status, which can run the clone's filters) sends the slice back to the same builder. The hand-back checker: `python3 scripts/handback_check.py --brief <brief-file> <handback-file>`. A hand-back with a missing or bad line is not a pass, whatever else it says.

| Result | Action |
|---|---|
| exit 0, hand-back checker passes | review checker on the side ref, `git merge --ff-only`, then rerun the gate yourself; the slice passes only when every `R<n>` is `PASS`, both lock checks are `exit 0` and the gate is green |
| exit 0, hand-back checker fails | another round for the same builder with the hand-back checker's messages, up to 3 rounds; then the next builder |
| exit 0, a lock check nonzero | the builder is disqualified: reset, next builder |
| exit 0, `scripts/sideref_check.py` exit 1 | the builder is disqualified: delete the side ref, next builder |
| any exit, a guarded file changed | the builder failed: restore, tell the user, next builder |
| exit 3 | next builder |
| other exit | next builder |
| timeout | kill the whole process tree, then next builder |

The hand-back is a claim, not evidence: the caller reruns the gate and the lock checks itself.

## Order

Builders run in the order listed in the project profile. When all of them are unavailable or failed, the pack's own builder, `craft-feature-builder`, builds the slice from the same brief.

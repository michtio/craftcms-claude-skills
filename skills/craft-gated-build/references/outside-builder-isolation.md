# Outside-builder isolation

An outside builder's code never runs in the real project before `craft-review-checker` has passed it. Each outside builder works in a throwaway clone and never gets the real project path; its commits come into the real repository only as a side ref, which a plumbing-only script checks before anything reads or merges it. This page is the procedure for sections 4 to 7 of `SKILL.md`. `craft-feature-builder` (section 8) builds in the real project as before and does none of this.

This is not a sandbox: the builder runs as you, on your machine. The clone keeps the project path out of its brief, its working directory and its git folder, and the guard below catches a builder that writes to the real repository's git folder or tool folders anyway. The guard sees such writes only at the moment each check runs, which is why it runs again before every step that trusts the real repository.

Placeholders: `<project root>` is the real project, `<base>` the gate commit (locked flow) or the recorded HEAD (builder-written flow), `<slice>` the slice id, `<name>` the builder's name, `<pack>` the pack folder, `<work>` the work folder from step 1.2, `<guard check>` the command in step 5.

Every git command you run in the real repository during this procedure adds `-c core.fsmonitor=false -c core.hooksPath=/dev/null` after `git -C <project root>`, except the fast-forward merge in step 9, which runs only after the guard and the checker have passed. Commands in the clone add the same two options.

## Once per builder, before its first round

1. **Throwaway clone.** Make it outside the project, under the work folder, at `<base>`:

   ```
   python3 <pack>/scripts/make_clone.py <project root> <base> <work>/clone-<name>
   ```

   It runs `git clone --no-local` with no template hooks, checks out a `gated-build` branch at `<base>`, sets both the fetch and the push URL of `origin` to a dead URL (`/dev/null/no-push`: a path under `/dev/null` can never exist, so a push from the clone fails), removes the reflogs and turns reflog writes off, and verifies that no string naming the real project remains in the clone's git folder outside `objects/`. It prints the clone's path; `<clone>` below is that path. Exit 1: no clone, report it and go to the next builder.
2. **Brief copy.** Copy `<work>/brief.md` to `<work>/brief-<name>.md` and replace its `Project root:` line with `Project root: <clone>`. The builder never gets the real project path: not in the brief, not as its working directory, not in the clone's git folder. Fix rounds append to this copy.

   `builder_trust.py` takes the trust key in the real project (SKILL.md step 1.7, with `builders_check.py --root <project root>`), never in the clone: the clone's dead origin never matches an entry, and the clone holds the same bytes at `<base>`.

## Every round

3. **Snapshot, before each builder run.** Before calling each builder (first run and every fix round), hash the real repository's `.git/config`, `.git/hooks/` and `.git/info/`, the git folder's `HEAD`, `commondir`, `gitdir` and `config.worktree` files, `.git` itself (its type), each submodule git folder's config, hooks and info under `.git/modules/`, and the working-tree folders `.ddev/`, `.claude/` and `.vibe/`, keeping saved copies:

   ```
   python3 <pack>/scripts/repo_guard.py snapshot <project root> "$(mktemp -d)"
   ```

   Note the `snapshot folder:` and `snapshot digest:` lines it prints in your own notes, never in a file: the builder runs as you and could rewrite the snapshot folder, and the digest is what proves the saved copies are yours. The script finds the git folders the way git does (a `.git` file's gitdir line, a `commondir` file) and fixes those paths in the manifest. Exit 2 when `.git` is a symlink: the project cannot use this procedure until `.git` is a real folder; build with `craft-feature-builder` (section 8) and say why.
4. **Run the builder in the clone:** `run_builder.py --builders <work>/run.json --name <name> --cwd <clone>` with `<work>/brief-<name>.md` (SKILL.md section 4): the command and the timeout come from the run file, never from the profile or a retyped line.
5. **Guard check, after every exit and before any git command.** Whatever the exit code, including 3 and a timeout, compare by reading files before you run git in the real repository:

   ```
   python3 <pack>/scripts/repo_guard.py check <project root> <snapshot folder> --digest <digest> --restore
   ```

   Exit 0: unchanged, go on. Exit 1: the builder failed, whatever its own exit code. The script names every changed path and restores it from the saved copies (it never follows a symlink a builder planted, and creates each restored file with `O_EXCL | O_NOFOLLOW`, so a symlink planted at the target makes the restore fail instead of writing through it). When `.git` itself changed type (a folder became a file or a symlink) it restores nothing, since a restore would write through the builder's `.git`. Record `<name> (changed the real repository)`, tell the user which paths changed and whether they were restored; when the script restored nothing, or says the snapshot does not match the digest or the restore is incomplete, tell the user to restore those paths by hand and stop the slice until they have. Otherwise delete the clone and go to the next builder.

   Rerun the guard check before every step 1.6 check or reset, in every round, right before the step 7 fetch and the side-ref clean-up, and immediately before `git merge --ff-only` (step 9): each run covers only the moment it runs. One race remains: a process the builder left running could swap a folder above a restored path for a symlink between the script's check of that folder and its write. Then the step 1.6 checks in the real project: `git status --porcelain --untracked-files=all` empty, no `^[a-zS] ` line from `git ls-files -v`, the branch the one recorded, and HEAD still `<base>` (or the tip merged in an earlier round). Anything else: the builder wrote to the real project; record `<name> (changed the real repository)`, tell the user, reset (SKILL.md section 4, after a guard check), delete the clone, next builder.

   Exit 3, a timeout or another nonzero exit ends here: record it as in SKILL.md section 4, delete the clone, next builder.
6. **Committed work (exit 0).** In the clone, never porcelain status or a worktree diff: either can refresh the index and run clean filters or fsmonitor from the clone's config. Both of these, which compare only the index and the file list, must print nothing:

   ```
   git -C <clone> -c core.fsmonitor=false -c core.hooksPath=/dev/null diff-index --cached --name-only HEAD
   git -C <clone> -c core.fsmonitor=false -c core.hooksPath=/dev/null ls-files -o --exclude-standard
   ```

   Otherwise a round: "Commit your work before writing the hand-back."
7. **Fetch into the side ref.** Bring the clone's HEAD into the real repository as `refs/gated-build/<slice>`, with every object checked. Never pull, never check out the side ref. A fetch updates a ref, and hooks defined in config fire on ref updates, so run the guard check right before it and fetch only on its exit 0:

   ```
   python3 <pack>/scripts/repo_guard.py check <project root> <snapshot folder> --digest <digest> --restore
   GIT_NO_LAZY_FETCH=1 git -C <project root> -c core.fsmonitor=false -c core.hooksPath=/dev/null -c fetch.fsckObjects=true \
     fetch -q --no-tags --no-recurse-submodules --no-write-fetch-head <clone> +HEAD:refs/gated-build/<slice>
   ```

8. **Side ref check, then hand-back check.**

   ```
   python3 <pack>/scripts/sideref_check.py <project root> <base> refs/gated-build/<slice> --gate-files <gate files>
   ```

   In the builder-written flow pass `--gate-files` with no files. What it rejects is listed under [The side ref check](#the-side-ref-check).

   Exit 1 disqualifies the builder: record `<name> (side ref check failed: <its lines>)`, do not read the diff, delete the side ref and the clone, next builder. Exit 2 is a wrong call: fix it and rerun. Exit 0: run the hand-back check, `python3 <pack>/scripts/handback_check.py --brief <work>/brief-<name>.md <work>/handback-<name>.md`; exit 1 or 2 is a round with its messages.
9. **Checker on the side ref, then merge.** Size and review the side-ref diff, not HEAD (SKILL.md section 6): `git -C <project root> diff --numstat <base>..refs/gated-build/<slice>` for changed lines and `git -C <project root> diff --no-ext-diff --no-textconv <base>..refs/gated-build/<slice>` for what `craft-review-checker` reads, both with the two `-c` options. Add to the checker's brief, as sensitive paths that are always reported: hook-runner and tool configuration (`lefthook.yml`, `grumphp.yml`, `captainhook.json`, `.pre-commit-config.yaml`, `.lfsconfig`, `composer.json` scripts, `package.json` scripts), editor folders (`.vscode/`, `.idea/`) and anything under the project's `core.hooksPath` folder. Critical findings are a round. Only after the checker passes, run the guard check again, right before the merge, and merge only on its exit 0:

   ```
   python3 <pack>/scripts/repo_guard.py check <project root> <snapshot folder> --digest <digest> --restore
   git merge --ff-only refs/gated-build/<slice>
   ```

   Run the merge from the project root. When it is not a fast-forward (HEAD moved), stop and report. Then, in the real project, the lock check and the Pest gate rerun: both lock commands from SKILL.md section 5 (each exit code recorded for the report's two lock lines), then the Pest command exactly as `CLAUDE.md` gives it. A nonzero lock check disqualifies the builder: reset, next builder. A red gate, or an `R<n>:` line that is not `PASS`, is a round with the failing output.

## Fix rounds

A round goes to the same builder in the same clone: append `## Findings (round <n>)` to `<work>/brief-<name>.md`, delete the old hand-back, rerun the step 1.7 `check` with `--unattended` (a name it drops ends the builder: `Skipped: <name> (not confirmed)`), and repeat from step 3 (a fresh snapshot each round). Step 7 fetches its new HEAD into the same side ref (`+` replaces it). The builder fixes on top of its own commits, so after a round that already merged, the next `merge --ff-only` is again a fast-forward. Three rounds per builder, as in SKILL.md section 7.

## Clean-up

- Delete the clone after each builder, pass or fail: `rm -rf <work>/clone-<name>`, and remove its snapshot folders.
- Delete the side ref after the slice passes (it is merged) or when you move to the next builder or to the fallback. That is a ref update too, so run the guard check first and delete only on its exit 0: `git -C <project root> update-ref -d refs/gated-build/<slice>`.
- When a builder whose work was merged in an earlier round finally fails, the section 4 reset to `<base>` removes it from the real project before the next builder.

## The side ref check

The script uses git plumbing only (no checkout, hook, filter, textconv, external diff or fsmonitor) and fails, naming each path and the reason, when:

- the side ref does not descend from `<base>`;
- it touches a protected path. At the top level: any `.git*` name, `.github/`, `.husky/`, `.vscode/`, `.idea/`, `.mcp.json`, `.envrc`, `.lfsconfig`, `.pre-commit-config.yaml`, `captainhook.json`, `grumphp.yml` (and `.dist`), `lefthook.yml` or `lefthook.yaml` (also with a leading dot and as `lefthook-local`), the mise files (`mise.toml`, `.mise.toml`, `mise.local.toml`, `.mise.local.toml`, `.config/mise.toml`, `.config/mise.local.toml`, `.config/mise/`) and `.tool-versions`. At any depth: `CLAUDE.md`, `CLAUDE.local.md`, `AGENTS.md`, `.gitattributes`, `.gitmodules`, and the folders `.git/`, `.claude/`, `.vibe/` and `.ddev/`. And anything under the real repository's `core.hooksPath` folder, read with `git config --file` and no includes. Names compare case-insensitively;
- it changes the test configuration, at any depth: `phpunit.xml`, `phpunit.xml.dist`, `phpunit.dist.xml`, `tests/Pest.php`, `tests/TestCase.php`, `tests/bootstrap.php`, `tests/_bootstrap.php`, `config/db.php`, `.env` and any `.env.*` except `.env.example`, and any bootstrap file the gate commit's phpunit files name outside `vendor/`. These decide which database the gate runs against; only the gate writer changes them;
- it adds or changes a symlink (mode 120000) or gitlink (mode 160000);
- a gate file's blob differs from the gate commit or is missing under its exact name.

Its gate-file comparison is the committed lock check, done on the side ref before anything is merged.

## Residual risks

- `<work>/builders.json` and `<work>/run.json` live in the work folder, outside the project, so the guard (step 5) does not cover them, and a builder runs as you and could edit them. Rerunning `builder_trust.py check --builders <work>/builders.json --out <work>/run.json --unattended` before each builder (SKILL.md section 4, reset step 4) rebuilds the run file from the checked list, and `check` still matches every builder against the trust file and the repository file hashes, so an edited command runs only when it is already trusted. An edit to `<work>/builders.json` itself (a builder or its `project_root`) is not detected, so keep the work folder private to the run; `run_builder.py` refuses a name the run file does not hold and always runs in `--cwd <clone>`.

## Report additions

Add to the section 9 report: `Isolation: throwaway clone, side ref refs/gated-build/<slice>` and, per builder, the guard result and the `sideref_check.py` exit code. A builder that changed the real repository is listed under `Skipped:` with the restored paths.

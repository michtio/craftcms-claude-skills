# Outside-builder isolation

An outside builder's code never runs in the real project before `craft-review-checker` has passed it. Each outside builder works in a throwaway clone and never gets the real project path; its commits come into the real repository only as a side ref, which a plumbing-only script checks before anything reads or merges it. This page is the procedure for sections 4 to 7 of `SKILL.md`. `craft-feature-builder` (section 8) builds in the real project as before and does none of this.

This is not a sandbox: the builder runs as you, on your machine. The clone keeps the project path out of its brief, its working directory and its remotes, and the guard below catches a builder that writes to the real repository's git configuration, hooks or tool folders anyway.

Placeholders: `<project root>` is the real project, `<base>` the gate commit (locked flow) or the recorded HEAD (builder-written flow), `<slice>` the slice id, `<name>` the builder's name, `<pack>` the pack folder, `<work>` the work folder from section 3.

Every git command you run in the real repository during this procedure adds `-c core.fsmonitor=false -c core.hooksPath=/dev/null` after `git -C <project root>`, except the fast-forward merge in step 9, which runs only after the guard and the checker have passed. Commands in the clone add the same two options.

## Once per builder, before its first round

1. **Throwaway clone.** Make it outside the project, under the work folder, at `<base>`:

   ```
   git clone --no-local --no-checkout -q <project root> <work>/clone-<name>
   git -C <work>/clone-<name> remote set-url origin /dev/null/no-push
   git -C <work>/clone-<name> remote set-url --push origin /dev/null/no-push
   git -C <work>/clone-<name> checkout -q -b gated-build/<slice> <base>
   ```

   The push URL (and the fetch URL with it) is a dead URL: a path under `/dev/null` can never exist, so a push from the clone fails and the clone's config holds no path back to the project. `<clone>` below is `<work>/clone-<name>`.
2. **Brief copy.** Copy `<work>/brief.md` to `<work>/brief-<name>.md` and replace its `Project root:` line with `Project root: <clone>`. The builder never gets the real project path: not in the brief, not as its working directory, not in the clone's remotes. Fix rounds append to this copy.

## Every round

3. **Snapshot, before each builder run.** Before calling each builder (first run and every fix round), hash the real repository's `.git/config`, `.git/hooks/` and `.git/info/` and the working-tree folders `.ddev/`, `.claude/` and `.vibe/`, keeping saved copies:

   ```
   python3 <pack>/bin/repo_guard.py snapshot <project root> "$(mktemp -d)"
   ```

   Note the `snapshot folder:` and `snapshot digest:` lines it prints in your own notes, never in a file: the builder runs as you and could rewrite the snapshot folder, and the digest is what proves the saved copies are yours. A linked worktree is handled: the script reads the common git folder from the `.git` file.
4. **Run the builder in the clone:** `run_builder.py --cwd <clone>` with `<work>/brief-<name>.md` (SKILL.md section 4).
5. **Guard check, after every exit and before any git command.** Whatever the exit code, including 3 and a timeout, compare by reading files before you run git in the real repository:

   ```
   python3 <pack>/bin/repo_guard.py check <project root> <snapshot folder> --digest <digest> --restore
   ```

   Exit 0: unchanged, go on. Exit 1: the builder failed, whatever its own exit code. The script names every changed path and restores each guarded folder or file from the saved copies (it never follows a symlink a builder planted). Record `<name> (changed the real repository)`, tell the user which paths changed and that they were restored, or, when the script says the snapshot does not match the digest or the restore is incomplete, that they must restore those paths by hand before anything else runs. Then delete the clone and go to the next builder.

   Then the step 1.6 checks in the real project (now safe, its config is verified): `git status --porcelain --untracked-files=all` empty, no `^[a-zS] ` line from `git ls-files -v`, the branch the one recorded, and HEAD still `<base>` (or the tip merged in an earlier round). Anything else: the builder wrote to the real project; record `<name> (changed the real repository)`, tell the user, reset (SKILL.md section 4), delete the clone, next builder.

   Exit 3, a timeout or another nonzero exit ends here: record it as in SKILL.md section 4, delete the clone, next builder.
6. **Committed work (exit 0).** `git -C <clone> -c core.fsmonitor=false -c core.hooksPath=/dev/null status --porcelain --untracked-files=all` must print nothing. Otherwise a round: "Commit your work before writing the hand-back."
7. **Fetch into the side ref.** Bring the clone's HEAD into the real repository as `refs/gated-build/<slice>`. Never pull, never check out the side ref:

   ```
   GIT_NO_LAZY_FETCH=1 git -C <project root> -c core.fsmonitor=false -c core.hooksPath=/dev/null \
     fetch -q --no-tags --no-recurse-submodules --no-write-fetch-head <clone> +HEAD:refs/gated-build/<slice>
   ```

8. **Side ref check, then hand-back check.**

   ```
   python3 <pack>/bin/sideref_check.py <project root> <base> refs/gated-build/<slice> --gate-files <gate files>
   ```

   In the builder-written flow pass `--gate-files` with no files. What it rejects is listed under [The side ref check](#the-side-ref-check).

   Exit 1 disqualifies the builder: record `<name> (side ref check failed: <its lines>)`, do not read the diff, delete the side ref and the clone, next builder. Exit 2 is a wrong call: fix it and rerun. Exit 0: run the hand-back check, `python3 <pack>/bin/handback_check.py --brief <work>/brief-<name>.md <work>/handback-<name>.md`; exit 1 or 2 is a round with its messages.
9. **Checker on the side ref, then merge.** Size and review the side-ref diff, not HEAD (SKILL.md section 6): `git -C <project root> diff --numstat <base>..refs/gated-build/<slice>` for changed lines and `git -C <project root> diff --no-ext-diff --no-textconv <base>..refs/gated-build/<slice>` for what `craft-review-checker` reads, both with the two `-c` options. Critical findings are a round. Only after the checker passes:

   ```
   git merge --ff-only refs/gated-build/<slice>
   ```

   Run it from the project root. When it is not a fast-forward (HEAD moved), stop and report. Then, in the real project, the lock check and the Pest gate rerun: both lock commands from SKILL.md section 5 (each exit code recorded for the report's two lock lines), then the Pest command exactly as `CLAUDE.md` gives it. A nonzero lock check disqualifies the builder: reset, next builder. A red gate, or an `R<n>:` line that is not `PASS`, is a round with the failing output.

## Fix rounds

A round goes to the same builder in the same clone: append `## Findings (round <n>)` to `<work>/brief-<name>.md`, delete the old hand-back, and repeat from step 3 (a fresh snapshot each round). Step 7 fetches its new HEAD into the same side ref (`+` replaces it). The builder fixes on top of its own commits, so after a round that already merged, the next `merge --ff-only` is again a fast-forward. Three rounds per builder, as in SKILL.md section 7.

## Clean-up

- Delete the clone after each builder, pass or fail: `rm -rf <work>/clone-<name>`, and remove its snapshot folders.
- Delete the side ref after the slice passes (it is merged) or when you move to the next builder or to the fallback: `git -C <project root> update-ref -d refs/gated-build/<slice>`.
- When a builder whose work was merged in an earlier round finally fails, the section 4 reset to `<base>` removes it from the real project before the next builder.

## The side ref check

The script uses git plumbing only (no checkout, hook, filter, textconv, external diff or fsmonitor) and fails, naming each path and the reason, when the side ref does not descend from `<base>`; when it touches `.ddev/`, a top-level `.git*` path, `.mcp.json`, `.github/`, `.husky/` or `.envrc`, or `CLAUDE.md`, `CLAUDE.local.md`, `AGENTS.md`, `.gitattributes`, `.gitmodules`, `.claude/` or `.vibe/` at any depth; when it adds or changes a symlink (mode 120000) or gitlink (mode 160000); or when a gate file's blob differs from the gate commit or is missing under its exact name. Its gate-file comparison is the committed lock check, done on the side ref before anything is merged.

## Report additions

Add to the section 9 report: `Isolation: throwaway clone, side ref refs/gated-build/<slice>` and, per builder, the guard result and the `sideref_check.py` exit code. A builder that changed the real repository is listed under `Skipped:` with the restored paths.

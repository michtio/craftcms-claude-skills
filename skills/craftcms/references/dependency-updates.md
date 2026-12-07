# Dependency Updates: Reviewing a Composer Lock Diff

How to review a `composer update` (or any PR that changes `composer.lock`) in a Craft site or plugin. A patch release can change behavior your code depends on without saying so in its changelog, so the review covers every package in the range, not only the majors.

## Contents

- List every changed package
- Read every changelog entry in the range
- Packages the project extends: read the code diff
- Vague security entries
- Project config after the update
- Case: a silent activation change in Social Login

## List every changed package

List each changed package with its from and to version, added and removed packages included:

```bash
git show <base>:composer.lock > /tmp/old.lock
python3 -c 'import json,sys
v=lambda f:{p["name"]:p["version"] for k in ("packages","packages-dev") for p in json.load(open(f)).get(k,[])}
o,n=v(sys.argv[1]),v(sys.argv[2])
for k in sorted(o.keys()|n.keys()):
    if o.get(k)!=n.get(k): print(k,o.get(k,"-"),"->",n.get(k,"-"))' /tmp/old.lock composer.lock
```

Put that list in the PR or review. A review that names only the packages someone asked to update has skipped the transitive ones, which is where surprises come from.

## Read every changelog entry in the range

For each changed package, read every entry between the from and the to version, patches included. A patch-level entry is where a changed default or a new gate usually hides.

- Most packages ship `CHANGELOG.md` in their dist: `vendor/<vendor>/<package>/CHANGELOG.md`.
- Some do not, because `.gitattributes` export-ignores it. `craftcms/cms` and `craftcms/ckeditor` are two: read them on GitHub at the new tag, for example `gh api 'repos/craftcms/cms/contents/CHANGELOG.md?ref=5.12.5' -H 'Accept: application/vnd.github.raw'`.
- Note every entry that touches something the project uses: a setting it sets, a class it extends, an event it listens to, a template tag it calls.

## Packages the project extends: read the code diff

A changelog says what the maintainer thought worth saying. When the project's own code extends a package, the code diff of the extension points is the real contract.

1. Find the extension points. Take each changed package's PSR-4 prefix (from `vendor/composer/installed.json`) and grep the project's own code for it: `modules/` in a site, `src/` in a plugin. Look for extended classes, implemented interfaces, overridden methods and `Event::on()` listeners on the package's classes.

   ```bash
   grep -rnE 'verbb\\(sociallogin|auth)\\' modules/ --include='*.php'
   ```

2. Read the diff between the two tags for the files those points touch: `gh api repos/<owner>/<repo>/compare/<from>...<to> --jq '.files[].filename'` for the list, then the patch of each relevant file (`--jq '.files[] | select(.filename=="src/services/Users.php") | .patch'`). Check how the package now calls the methods you override and what it does with their return values.

## Vague security entries

An entry such as "Fixed an authorization vulnerability" or "Fixed a high-severity account-linking vulnerability" names no behavior. In a package the project extends, treat it as a mandatory code-diff review of the auth, user-creation and permission paths in that range: how users are matched, created, activated and assigned to groups, and what each of your overrides now gates. Security fixes are the commits most likely to add a new condition on a value your code supplies.

## Project config after the update

On a branch whose `config/project/` differs from the local database, the update changes each plugin's `$schemaVersion` while the YAML still records the old one. `craft up` and `project-config/apply` then refuse to apply project config, printing "Your project config files were created for different versions of Craft and/or plugins than what's currently installed." (`craft\services\ProjectConfig::getAreConfigSchemaVersionsCompatible()` requires an exact match). With `allowAdminChanges` on, a local `craft up` rewrites the YAML for you; on an environment with `ALLOW_ADMIN_CHANGES=0` nothing does.

So in the same commit as the lock change, set `plugins.<handle>.schemaVersion` in `config/project/project.yaml` to each updated plugin's new `$schemaVersion` (read it from the plugin's main class in `vendor/`), and `system.schemaVersion` to Craft's when `craftcms/cms` changed schema. Then run `ddev craft up` locally and check `ddev craft project-config/diff` is clean.

## Case: a silent activation change in Social Login

`verbb/social-login` 2.0.21 listed "Fixed a high-severity account-linking vulnerability" and "Fixed a high-severity authorization vulnerability". The code diff also changed Force Activation from unconditional to `forceActivate && getEmailVerified() === true`; the changelog did not mention it. A site's custom `ResourceOwner` returned `false` from `getEmailVerified()` when the identity provider sent no verification claim, so every new SSO user was created inactive, unnoticed for seven weeks. 2.0.29 relaxed the gate to `!== false`, which still leaves those users inactive: the fix belongs in the `ResourceOwner`, which must return `null` for a claim the provider does not send. Reading the code diff of `src/services/Users.php` at update time would have shown the new condition on a value the site's own class supplied. The plugin specifics are in the `craft-plugins` skill, `references/social-login.md`.

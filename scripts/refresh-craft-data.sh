#!/bin/sh
# Refreshes everything the pack derives from Craft's 5.x CHANGELOG, in one go.
# Run at every pack release (scripts/release.sh reminds you), then review the diff.
#
#   1. fetches craftcms/cms CHANGELOG.md (5.x branch) with gh
#   2. rebuilds the symbol map the tag linter uses (scripts/data/craft-symbols.tsv,
#      scripts/data/craft-releases.txt)
#   3. sets the minimum safe version in scripts/craft-version.sh to the latest
#      release with a ### Security section; the "set" date changes only when the
#      floor does, so a second run makes no changes
#   4. regenerates skills/craftcms/references/version-table.md from the tags
#   5. syncs scripts/craft-version.sh into every skill and, when the floor
#      moved, rewrites the golden outputs of scripts/test-craft-version.sh
#   6. rebuilds the source index scripts/craft_source.py checks against
#      (scripts/data/craft-source-index.tsv) from the latest 5.x release's source,
#      plus the yii2 and yii2-queue versions in that release's composer.lock.
#      A moved pin can make scripts/check.sh fail: that is the point, fix the pack.
#
#   sh scripts/refresh-craft-data.sh [path/to/CHANGELOG.md]   # optional local copy
#
# Requires: gh (authenticated) unless a CHANGELOG path is given, python3.

set -eu

repo=$(cd "$(dirname "$0")/.." && pwd)
cd "$repo"

tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT

if [ $# -ge 1 ]; then
    cp "$1" "$tmp/CHANGELOG.md"
else
    gh api -H 'Accept: application/vnd.github.raw' 'repos/craftcms/cms/contents/CHANGELOG.md?ref=5.x' > "$tmp/CHANGELOG.md"
fi
grep -q '^## 5\.' "$tmp/CHANGELOG.md" || { echo "CHANGELOG fetch looks wrong" >&2; exit 1; }

python3 scripts/craft_tags.py map --changelog "$tmp/CHANGELOG.md"

floor_line=$(python3 scripts/craft_tags.py floor --changelog "$tmp/CHANGELOG.md")
new_floor=$(printf '%s' "$floor_line" | cut -f1)
new_advisories=$(printf '%s' "$floor_line" | cut -f2)
old_floor=$(sed -n 's/^CRAFT_SAFE_FLOOR="\(.*\)"$/\1/p' scripts/craft-version.sh)

floor_moved=0
if [ "$new_floor" != "$old_floor" ]; then
    today=$(date +%Y-%m-%d)
    sed -i.bak \
        -e "s/^CRAFT_SAFE_FLOOR=\".*\"$/CRAFT_SAFE_FLOOR=\"$new_floor\"/" \
        -e "s/^CRAFT_SAFE_FLOOR_SET=\".*\"$/CRAFT_SAFE_FLOOR_SET=\"$today\"/" \
        -e "s/^CRAFT_SAFE_FLOOR_ADVISORIES=\".*\"$/CRAFT_SAFE_FLOOR_ADVISORIES=\"$new_advisories\"/" \
        scripts/craft-version.sh
    rm -f scripts/craft-version.sh.bak
    floor_moved=1
    echo "minimum safe version: $old_floor -> $new_floor ($new_advisories)"
else
    echo "minimum safe version unchanged: $old_floor"
fi

python3 scripts/craft_tags.py table
sh scripts/sync-version-script.sh

if [ "$floor_moved" -eq 1 ]; then
    sh scripts/test-craft-version.sh --update >/dev/null
    echo "golden outputs rewritten for the new floor: review evals/fixtures/version/*/expected.txt in the diff"
fi
sh scripts/test-craft-version.sh

if [ $# -lt 1 ]; then
    tag=$(tail -n 1 scripts/data/craft-releases.txt)
    mkdir -p "$tmp/cms" "$tmp/yii2" "$tmp/yii2-queue" "$tmp/yii2-redis"
    gh api "repos/craftcms/cms/tarball/$tag" | tar -xzf - -C "$tmp/cms" --strip-components=1
    # composer.lock is not in the release tarball; read it from the tag.
    gh api -H 'Accept: application/vnd.github.raw' "repos/craftcms/cms/contents/composer.lock?ref=$tag" > "$tmp/cms/composer.lock"
    versions=$(python3 -c '
import json, sys
lock = json.load(open(sys.argv[1]))
v = {p["name"]: p["version"] for p in lock["packages"]}
print(v["yiisoft/yii2"], v["yiisoft/yii2-queue"])' "$tmp/cms/composer.lock")
    yii=${versions% *}
    queue=${versions#* }
    gh api "repos/yiisoft/yii2/tarball/$yii" | tar -xzf - -C "$tmp/yii2" --strip-components=1
    gh api "repos/yiisoft/yii2-queue/tarball/$queue" | tar -xzf - -C "$tmp/yii2-queue" --strip-components=1
    # yii2-redis is not a Craft dependency (projects add it for Redis cache, session and
    # mutex), so it is pinned to its latest release rather than read from composer.lock.
    redis=$(gh api repos/yiisoft/yii2-redis/releases/latest --jq .tag_name)
    gh api "repos/yiisoft/yii2-redis/tarball/$redis" | tar -xzf - -C "$tmp/yii2-redis" --strip-components=1
    python3 scripts/craft_source.py index "$tmp/cms" --tag "$tag" \
        --lib "$tmp/yii2/framework" --lib "$tmp/yii2-queue/src" --lib "$tmp/yii2-redis/src" \
        --lib-versions "yii2 $yii, yii2-queue $queue, yii2-redis $redis"
    sh scripts/check.sh || echo "check.sh fails against craftcms/cms $tag: fix the pack before releasing"
else
    echo "source index not rebuilt (local CHANGELOG given); run without arguments to rebuild it"
fi

echo "done; review: git diff -- bin/ skills/craftcms/references/version-table.md evals/fixtures/version"

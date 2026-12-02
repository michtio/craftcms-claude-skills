#!/bin/sh
# Update messages for craftcms-claude-skills.
#
# Runs from the plugin's SessionStart hook (hooks/hooks.json, matcher
# "startup"). Prints at most one JSON object for Claude Code, otherwise nothing:
#
# - Update notice: when the installed version is below the latest GitHub
#   release, a systemMessage for the user with the version line, the release's
#   highlights, its link and one sponsorship line; Claude gets the version line
#   alone as additionalContext.
# - "Just updated": on the first session start after the installed version
#   went up, a systemMessage with the highlights of the installed CHANGELOG.md,
#   the release link and the sponsorship line, once per version. No request and
#   nothing for Claude. The last seen version is kept in
#   ${CLAUDE_PLUGIN_DATA}/installed-version; a fresh install or a downgrade
#   only records it.
#
# Both together make one object with one sponsorship line.
#
# - At most one request a day after a successful lookup, and one an hour after
#   a failed one: the check time, the latest version and its highlights are
#   cached in ${CLAUDE_PLUGIN_DATA}/update-check (line 1 the time, line 2 the
#   version, then one highlight a line); until then the cache is used.
# - curl with a 3 second limit, or nothing when curl is absent. The highlights
#   are read from the release's `body` with python3; without it the notice
#   shows without them.
# - Sends a plain GET with no project path, user name or home path.
# - No request, and no update notice, when CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC,
#   DISABLE_UPDATES or DISABLE_AUTOUPDATER is set. The "just updated" message
#   still shows: it makes no request.
# - Color only on the new version and the heart, none when NO_COLOR is set.
# - Silent and exit 0 on every failure, including a data folder it cannot
#   write. Writes nothing inside the plugin root.
#
# CRAFTCMS_SKILLS_UPDATE_URL overrides the release URL for tests only.

DEFAULT_URL="https://api.github.com/repos/michtio/craftcms-claude-skills/releases/latest"
RELEASE_URL="https://github.com/michtio/craftcms-claude-skills/releases/tag/v"
UPDATE_COMMAND="claude plugin update craftcms-claude-skills@craftcms-claude-skills"
SPONSOR="Like the pack? Sponsor it: https://github.com/sponsors/michtio or https://buymeacoffee.com/michtio"
MAX_HIGHLIGHT=120
ONE_DAY=86400
ONE_HOUR=3600

# is_version VALUE: digits separated by dots.
is_version() {
    printf '%s\n' "$1" | grep -Eq '^[0-9]+(\.[0-9]+)*$'
}

# is_behind INSTALLED LATEST: true when INSTALLED is numerically below LATEST.
is_behind() {
    awk -v a="$1" -v b="$2" 'BEGIN {
        na = split(a, x, "."); nb = split(b, y, ".")
        n = (na > nb) ? na : nb
        for (i = 1; i <= n; i++) {
            p = (i <= na) ? x[i] + 0 : 0
            q = (i <= nb) ? y[i] + 0 : 0
            if (p < q) exit 0
            if (p > q) exit 1
        }
        exit 1
    }'
}

# highlights: reads markdown on stdin and prints the bullets of a `### Highlights`
# block that is its first ### subsection, one `<Prefix>: <sentence>` a line, at
# most four, without control characters. Prints nothing when there is no block.
highlights() {
    awk -v max="$MAX_HIGHLIGHT" '
        { sub(/\r$/, "") }
        /^###[ \t]/ && !open {
            if ($0 ~ /^###[ \t]+Highlights[ \t]*$/) { open = 1; next }
            exit
        }
        !open { next }
        /^#/ { exit }
        /^- (New|Improved|Fixed): ./ {
            line = substr($0, 3)
            gsub(/[[:cntrl:]]/, "", line)
            if (length(line) > max) next
            print line
            if (++shown == 4) exit
        }
    '
}

# changelog_highlights FILE VERSION: the highlights of the `## VERSION` section.
changelog_highlights() {
    awk -v ver="$2" '
        /^## / { if (open) exit; if ($2 == ver) { open = 1; next } }
        open { print }
    ' "$1" | highlights
}

# body_highlights: reads the release JSON on stdin and prints the highlights of its `body`.
body_highlights() {
    command -v python3 >/dev/null 2>&1 || return 0
    python3 -I -c '
import json, sys
try:
    body = json.load(sys.stdin).get("body")
except Exception:
    body = None
sys.stdout.write(body if isinstance(body, str) else "")
' | highlights
}

# fetch URL: prints the release JSON, or nothing.
fetch() {
    command -v curl >/dev/null 2>&1 || return 1
    curl -fsS --max-time 3 -A "craftcms-claude-skills-update-check" \
        -H "Accept: application/vnd.github+json" "$1" 2>/dev/null
}

# tag_version: reads the release JSON on stdin and prints its tag without a leading v.
tag_version() {
    sed -n 's/.*"tag_name"[[:space:]]*:[[:space:]]*"[vV]\{0,1\}\([0-9][0-9.]*\)".*/\1/p' | head -n 1
}

# json TEXT: TEXT as the inside of a JSON string, control characters dropped.
json() {
    printf '%s' "$1" | tr -d '\000-\037\177' | sed 's/[\\"]/\\&/g'
}

# write FILE TEXT: replace FILE with TEXT atomically; false when it cannot.
write() {
    printf '%s' "$2" >"$1.$$" && mv -f "$1.$$" "$1" && return 0
    rm -f "$1.$$"
    return 1
}

# section HEADLINE VERSION HIGHLIGHTS: one message block as JSON string text,
# each line ending in an escaped newline.
section() {
    out="$1\\n"
    while IFS= read -r h; do
        [ -n "$h" ] && out="$out  - $(json "$h")\\n"
    done <<EOF
$3
EOF
    printf '%s  Release notes: %s%s\\n' "$out" "$RELEASE_URL" "$2"
}

main() {
    data=${CLAUDE_PLUGIN_DATA:-}
    [ -n "$data" ] || return 0
    mkdir -p "$data" || return 0
    [ -w "$data" ] || return 0

    root=${CLAUDE_PLUGIN_ROOT:-$(cd "$(dirname "$0")/.." && pwd)}
    installed=$(sed -n 's/.*"version"[[:space:]]*:[[:space:]]*"\([^"]*\)".*/\1/p' \
        "$root/.claude-plugin/plugin.json" | head -n 1)
    is_version "$installed" || return 0

    if [ -n "${NO_COLOR:-}" ]; then
        on="" off="" heart='\u2665 '
    else
        on='\u001b[32m' off='\u001b[0m' heart='\u001b[31m♥\u001b[0m '
    fi

    # "Just updated": once per version, and only when the record can be kept.
    state="$data/installed-version"
    recorded=$(sed -n 1p "$state" 2>/dev/null)
    updated=""
    if [ "$recorded" != "$installed" ]; then
        write "$state" "$installed
" || return 0
        if is_version "$recorded" && is_behind "$recorded" "$installed"; then
            updated=$(section "craftcms-claude-skills updated to $on$installed$off." "$installed" \
                "$(changelog_highlights "$root/CHANGELOG.md" "$installed")")
        fi
    fi

    behind=""
    line=""
    if [ -z "${CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC:-}${DISABLE_UPDATES:-}${DISABLE_AUTOUPDATER:-}" ]; then
        cache="$data/update-check"
        now=$(date +%s)
        checked=""
        latest=""
        notes=""
        if [ -f "$cache" ]; then
            checked=$(sed -n 1p "$cache")
            latest=$(sed -n 2p "$cache")
            notes=$(sed -n '3,$p' "$cache")
        fi

        case $checked in
            '' | *[!0-9]*) checked=0 ;;
        esac
        # A value this long is corrupt and would overflow the shell arithmetic.
        [ ${#checked} -gt 12 ] && checked=0
        age=$((now - checked))
        ttl=$ONE_DAY
        is_version "$latest" || ttl=$ONE_HOUR
        if [ "$age" -lt 0 ] || [ "$age" -ge "$ttl" ]; then
            # Record the attempt even when it fails, so a failure costs one request an hour.
            response=$(fetch "${CRAFTCMS_SKILLS_UPDATE_URL:-$DEFAULT_URL}")
            fresh=$(printf '%s\n' "$response" | tag_version)
            stamp=$now
            if is_version "$fresh"; then
                latest=$fresh
                notes=$(printf '%s' "$response" | body_highlights)
            elif is_version "$latest"; then
                # Failed: keep the cached good version and its highlights, and back-date
                # the stamp so it is retried in an hour.
                stamp=$((now - ONE_DAY + ONE_HOUR))
            else
                latest=""
                notes=""
            fi
            [ -n "$notes" ] && notes="$notes
"
            write "$cache" "$stamp
$latest
$notes" || true
        fi

        if is_version "$latest" && is_behind "$installed" "$latest"; then
            line="craftcms-claude-skills $latest is available (installed: $installed). Update with: $UPDATE_COMMAND"
            behind=$(section "craftcms-claude-skills $on$latest$off is available (installed: $installed). Update with: $UPDATE_COMMAND" \
                "$latest" "$notes")
        fi
    fi

    [ -n "$updated$behind" ] || return 0
    message="$updated$behind$heart$SPONSOR"
    if [ -n "$line" ]; then
        printf '{"systemMessage": "%s", "hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext": "%s"}}\n' \
            "$message" "$(json "$line")"
    else
        printf '{"systemMessage": "%s"}\n' "$message"
    fi
}

main 2>/dev/null
exit 0

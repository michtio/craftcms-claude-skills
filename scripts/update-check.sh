#!/bin/sh
# Update notice for craftcms-claude-skills.
#
# Runs from the plugin's SessionStart hook (hooks/hooks.json, matcher
# "startup"). When the installed version is below the latest GitHub release,
# prints one JSON object for Claude Code: a systemMessage for the user and the
# same line as additionalContext for Claude. Otherwise prints nothing.
#
# - At most one request a day after a successful lookup, and one an hour after
#   a failed one: the check time and the latest version are cached in
#   ${CLAUDE_PLUGIN_DATA}; until then the cached version is used.
# - curl with a 3 second limit, or nothing when curl is absent.
# - Sends a plain GET with no project path, user name or home path.
# - No request at all when CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC,
#   DISABLE_UPDATES or DISABLE_AUTOUPDATER is set.
# - Silent and exit 0 on every failure. Writes nothing inside the plugin root.
#
# CRAFTCMS_SKILLS_UPDATE_URL overrides the release URL for tests only.

DEFAULT_URL="https://api.github.com/repos/michtio/craftcms-claude-skills/releases/latest"
UPDATE_COMMAND="claude plugin update craftcms-claude-skills@craftcms-claude-skills"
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

# fetch_latest URL: prints the release version without a leading v, or nothing.
fetch_latest() {
    command -v curl >/dev/null 2>&1 || return 1
    curl -fsS --max-time 3 -A "craftcms-claude-skills-update-check" \
        -H "Accept: application/vnd.github+json" "$1" 2>/dev/null |
        sed -n 's/.*"tag_name"[[:space:]]*:[[:space:]]*"[vV]\{0,1\}\([0-9][0-9.]*\)".*/\1/p' |
        head -n 1
}

main() {
    [ -n "${CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC:-}" ] && return 0
    [ -n "${DISABLE_UPDATES:-}" ] && return 0
    [ -n "${DISABLE_AUTOUPDATER:-}" ] && return 0

    data=${CLAUDE_PLUGIN_DATA:-}
    [ -n "$data" ] || return 0
    mkdir -p "$data" || return 0

    root=${CLAUDE_PLUGIN_ROOT:-$(cd "$(dirname "$0")/.." && pwd)}
    installed=$(sed -n 's/.*"version"[[:space:]]*:[[:space:]]*"\([^"]*\)".*/\1/p' \
        "$root/.claude-plugin/plugin.json" | head -n 1)
    is_version "$installed" || return 0

    cache="$data/update-check"
    now=$(date +%s)
    checked=""
    latest=""
    if [ -f "$cache" ]; then
        checked=$(sed -n 1p "$cache")
        latest=$(sed -n 2p "$cache")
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
        fresh=$(fetch_latest "${CRAFTCMS_SKILLS_UPDATE_URL:-$DEFAULT_URL}")
        stamp=$now
        if is_version "$fresh"; then
            latest=$fresh
        else
            # Failed: keep the cached good version, and back-date the stamp so it is retried in an hour.
            if is_version "$latest"; then
                stamp=$((now - ONE_DAY + ONE_HOUR))
            else
                latest=""
            fi
        fi
        tmp="$cache.$$"
        printf '%s\n%s\n' "$stamp" "$latest" >"$tmp" && mv -f "$tmp" "$cache"
        rm -f "$tmp"
    fi

    is_version "$latest" || return 0
    is_behind "$installed" "$latest" || return 0

    line="craftcms-claude-skills $latest is available (installed: $installed). Update with: $UPDATE_COMMAND"
    printf '{"systemMessage": "%s", "hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext": "%s"}}\n' \
        "$line" "$line"
}

main 2>/dev/null
exit 0

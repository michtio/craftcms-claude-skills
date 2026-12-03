#!/bin/sh
# Update messages for craftcms-claude-skills.
#
# Runs from the plugin's SessionStart hook (hooks/hooks.json, matcher
# "startup"). Prints at most one JSON object for Claude Code, otherwise nothing:
#
# - Update notice: when the installed version is below the latest GitHub
#   release, a systemMessage for the user with both versions in its title, the
#   update command, the release's highlights, its link and the sponsorship
#   lines; Claude gets the version line alone as additionalContext, and the
#   user does not see that line.
# - "Just updated": on the first session start after the installed version
#   went up, a systemMessage with the highlights of the installed CHANGELOG.md,
#   the release link and the sponsorship lines, once per version. No request
#   and nothing for Claude. The last seen version is kept in
#   ${CLAUDE_PLUGIN_DATA}/installed-version. Without that file, an
#   update-check cache whose first line is a check time means the pack was
#   installed before 1.35.0 (the first release to keep the record), so the
#   message shows; without either it is a fresh install. A fresh install or a
#   downgrade only records the version.
#   Two sessions starting at the same moment can both show the message: no
#   lock is taken, which is accepted.
#
# Both together share one frame and one sponsorship section.
#
# Layout: the message starts on a new line, inside rules of ═ as wide as its
# widest line other than a highlight (at least MIN_WIDTH), so only highlights
# can stick out and wrap; each title sits on a colored bar between two rules (Craft red for "just updated",
# yellow for "update available"); upper-case section labels with a blank line
# above; highlights as ▸ bullets; URLs and the update command on lines of their
# own, so a narrow terminal does not wrap them mid-line. NO_COLOR keeps the
# layout and drops every escape.
#
# - At most one request a day after a successful lookup, and one an hour after
#   a failed one: the check time, the latest version and its highlights are
#   cached in ${CLAUDE_PLUGIN_DATA}/update-check (line 1 the time, line 2 the
#   version, then one highlight a line); until then the cache is used.
# - curl with a 3 second limit, or nothing when curl is absent.
# - Highlights are read by scripts/highlights_check.py with python3, which
#   drops every control, format and line or paragraph separator character
#   (Unicode Cc, Cf, Zl, Zp) and counts the 100-character limit in characters.
#   python3 is used only when it works: on macOS, /usr/bin/python3 without
#   the Command Line Tools opens an install dialog when run, so it counts as
#   absent while `xcode-select -p` fails. Without python3 both messages show
#   without highlights.
# - Sends a plain GET with no project path, user name or home path.
# - No request, and no update notice, when CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC,
#   DISABLE_UPDATES or DISABLE_AUTOUPDATER is set. The "just updated" message
#   still shows: it makes no request.
# - Silent and exit 0 on every failure, including a data folder it cannot
#   write. Writes nothing inside the plugin root.
#
# CRAFTCMS_SKILLS_UPDATE_URL overrides the release URL for tests only.

DEFAULT_URL="https://api.github.com/repos/michtio/craftcms-claude-skills/releases/latest"
RELEASE_URL="https://github.com/michtio/craftcms-claude-skills/releases/tag/v"
UPDATE_COMMAND="claude plugin update craftcms-claude-skills@craftcms-claude-skills"
SPONSOR_TEXT="If these skills save you time, consider supporting their development:"
SPONSOR_LINKS="https://github.com/sponsors/michtio  ·  https://buymeacoffee.com/michtio"
MIN_WIDTH=60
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

# is_stamp VALUE: a check time this script could have written (digits, short
# enough for the shell arithmetic).
is_stamp() {
    case $1 in
        '' | *[!0-9]*) return 1 ;;
    esac
    [ ${#1} -le 12 ]
}

# python_ok: true when python3 can run without side effects. Checked once.
python_ok() {
    if [ -z "${python:-}" ]; then
        python=no
        py=$(command -v python3) || return 1
        # Do not run the macOS stub: without the Command Line Tools it opens an install dialog.
        if [ "$py" = /usr/bin/python3 ] && [ "$(uname -s)" = Darwin ]; then
            xcode-select -p >/dev/null 2>&1 || return 1
        fi
        python3 -I -c 'import json, re, unicodedata' >/dev/null 2>&1 && python=yes
    fi
    [ "$python" = yes ]
}

# highlights ARG...: the safe highlights printed by highlights_check.py --extract*,
# or nothing without a working python3.
highlights() {
    python_ok || return 0
    python3 -I "$root/scripts/highlights_check.py" "$@"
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

# json: reads text on stdin and prints it as the inside of a JSON string: ESC
# as \u001b, newlines as \n, every other control character dropped.
json() {
    tr -d '\000-\011\013-\032\034-\037\177' | sed -e 's/[\\"]/\\&/g' -e "s/$ESC/\\\\u001b/g" |
        awk '{ printf "%s%s", (NR > 1 ? "\\n" : ""), $0 }'
}

# write FILE TEXT: replace FILE with TEXT atomically; false when it cannot.
write() {
    printf '%s' "$2" >"$1.$$" && mv -f "$1.$$" "$1" && return 0
    rm -f "$1.$$"
    return 1
}

# say TEXT: append one line to the message.
say() {
    message="$message$1
"
}

# columns TEXT: the terminal columns TEXT takes. ✦ → ♥ · are one column but
# two or three bytes: count each as one, in any locale.
columns() {
    plain=$(printf '%s' "$1" | sed -e 's/✦/*/g' -e 's/→/*/g' -e 's/♥/*/g' -e 's/·/*/g')
    printf '%s' "${#plain}"
}

# fit TEXT: widen the frame to TEXT, a line shown without color.
fit() {
    n=$(columns "$1")
    [ "$n" -le "$width" ] || width=$n
}

# rule: append a rule of ═ as wide as the frame.
rule() {
    say "$frame$RULE$reset"
}

# title BAR TEXT: TEXT on a colored bar as wide as the rules.
title() {
    pad=$((width - $(columns "$2") - 1))
    [ "$pad" -gt 0 ] || pad=0
    say "$1 $2$(printf "%${pad}s" '')$reset"
}

# label TEXT: a section label with a blank line above it.
label() {
    say ""
    say "  $bold$1$reset"
}

# whats_new BULLET HIGHLIGHTS: the WHAT'S NEW section, or nothing without highlights.
whats_new() {
    [ -n "$2" ] || return 0
    label "WHAT'S NEW"
    while IFS= read -r h; do
        [ -n "$h" ] && say "  $1▸$reset $h"
    done <<EOF
$2
EOF
}

# release_notes VERSION: the RELEASE NOTES section.
release_notes() {
    label "RELEASE NOTES"
    say "  $RELEASE_URL$1"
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

    ESC=$(printf '\033')
    if [ -n "${NO_COLOR:-}" ]; then
        reset="" bold="" frame="" red_bar="" yellow_bar="" red="" yellow="" heart="♥"
    else
        reset="$ESC[0m"
        bold="$ESC[1m"
        frame="$ESC[38;2;229;66;43m"
        red_bar="$ESC[1;97;48;2;229;66;43m"
        yellow_bar="$ESC[1;30;48;2;250;204;21m"
        red="$ESC[38;2;229;66;43m"
        yellow="$ESC[38;2;250;204;21m"
        heart="$ESC[31m♥$reset"
    fi

    # "Just updated": once per version, and only when the record can be kept.
    state="$data/installed-version"
    cache="$data/update-check"
    if [ -f "$state" ]; then
        recorded=$(sed -n 1p "$state")
    elif is_stamp "$(sed -n 1p "$cache" 2>/dev/null)"; then
        # Installed before 1.35.0: that release keeps the cache but no record.
        recorded=0
    else
        recorded=""
    fi
    updated=""
    if [ "$recorded" != "$installed" ]; then
        write "$state" "$installed
" || return 0
        if is_version "$recorded" && is_behind "$recorded" "$installed"; then
            updated=yes
            installed_notes=$(highlights --extract "$installed" "$root/CHANGELOG.md")
        fi
    fi

    behind=""
    if [ -z "${CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC:-}${DISABLE_UPDATES:-}${DISABLE_AUTOUPDATER:-}" ]; then
        now=$(date +%s)
        checked=""
        latest=""
        notes=""
        if [ -f "$cache" ]; then
            checked=$(sed -n 1p "$cache")
            latest=$(sed -n 2p "$cache")
            # Filtered when written; drop ASCII controls again in case the file was edited.
            notes=$(sed -n '3,$p' "$cache" | tr -d '\000-\011\013-\037\177')
        fi

        # A corrupt value would break or overflow the shell arithmetic.
        is_stamp "$checked" || checked=0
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
                notes=$(printf '%s' "$response" | highlights --extract-release)
            elif is_version "$latest"; then
                # Failed: keep the cached good version and its highlights, and back-date
                # the stamp so it is retried in an hour.
                stamp=$((now - ONE_DAY + ONE_HOUR))
            else
                latest=""
                notes=""
            fi
            cached=$notes
            [ -n "$cached" ] && cached="$cached
"
            write "$cache" "$stamp
$latest
$cached" || true
        fi

        is_version "$latest" && is_behind "$installed" "$latest" && behind=yes
    fi

    [ -n "$updated$behind" ] || return 0

    updated_title="✦  CRAFT CMS SKILLS  ✦  updated to $installed"
    if [ -n "$updated" ]; then
        behind_title="✦  UPDATE AVAILABLE  ✦  $installed → $latest"
    else
        behind_title="✦  CRAFT CMS SKILLS  ✦  UPDATE AVAILABLE  $installed → $latest"
    fi

    # The frame is as wide as every line but the highlights.
    width=$MIN_WIDTH
    fit "  ♥  $SPONSOR_TEXT"
    fit "  $SPONSOR_LINKS"
    if [ -n "$updated" ]; then
        fit " $updated_title"
        fit "  $RELEASE_URL$installed"
    fi
    if [ -n "$behind" ]; then
        fit " $behind_title"
        fit "  $RELEASE_URL$latest"
        fit "  $UPDATE_COMMAND"
    fi
    RULE=$(printf "%${width}s" '' | sed 's/ /═/g')

    message=""
    say ""
    rule
    if [ -n "$updated" ]; then
        title "$red_bar" "$updated_title"
        rule
        whats_new "$red" "$installed_notes"
        release_notes "$installed"
    fi
    if [ -n "$behind" ]; then
        line="craftcms-claude-skills $latest is available (installed: $installed). Update with: $UPDATE_COMMAND"
        if [ -n "$updated" ]; then
            say ""
            rule
        fi
        title "$yellow_bar" "$behind_title"
        rule
        label "UPDATE COMMAND"
        say "  $UPDATE_COMMAND"
        whats_new "$yellow" "$notes"
        release_notes "$latest"
    fi
    say ""
    say "  $heart  $bold$SPONSOR_TEXT$reset"
    say "  $SPONSOR_LINKS"
    rule

    text=$(printf '%s' "$message" | json)
    if [ -n "$behind" ]; then
        printf '{"systemMessage": "%s", "hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext": "%s"}}\n' \
            "$text" "$(printf '%s' "$line" | json)"
    else
        printf '{"systemMessage": "%s"}\n' "$text"
    fi
}

main 2>/dev/null
exit 0

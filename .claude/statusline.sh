#!/bin/bash
# ===========================================================================
#  Project statusline: Ghostbusters: Craft skills pack
#
#  SHOWS          title · model · context bar and phase · effort · agent ·
#                 5h and 7d limits with reset times · PR · project (session)
#  SIDE EFFECT    Writes the limits to $CLAUDE_CONFIG_DIR/limits.json (else
#                 ~/.claude/limits.json) on every render, atomically, skipped
#                 when that folder is missing.
#  FIELDS         https://code.claude.com/docs/en/statusline.md
# ===========================================================================

input=$(cat)

j() { echo "$input" | jq -r "$1" 2>/dev/null; }

# ===== DATA =====
model_name=$(j '.model.display_name // .model.id // "Unknown"')
ctx_pct=$(j '.context_window.used_percentage // 0' | cut -d. -f1)
cwd=$(j '.workspace.current_dir // .cwd // "."')
project_dir=$(j '.workspace.project_dir // .workspace.current_dir // .cwd // "."')
lines_add=$(j '.cost.total_lines_added // 0')
lines_rm=$(j '.cost.total_lines_removed // 0')
cost_usd=$(j '.cost.total_cost_usd // empty')
dur_ms=$(j '.cost.total_duration_ms // empty')
agent_name=$(j '.agent.name // empty')
session_name=$(j '.session_name // empty')
pr_number=$(j '.pr.number // empty')
five_h=$(j '.rate_limits.five_hour.used_percentage // empty')
five_h_reset=$(j '.rate_limits.five_hour.resets_at // empty')
week=$(j '.rate_limits.seven_day.used_percentage // empty')
week_reset=$(j '.rate_limits.seven_day.resets_at // empty')
effort=$(j '.effort.level // empty')
[ -z "$effort" ] && effort=$(jq -r '.effortLevel // "high"' ~/.claude/settings.json 2>/dev/null || echo "high")

# ===== LIMITS FILE (for the progress screen and the keeper) =====
if [ -n "$five_h" ] || [ -n "$week" ]; then
  lf="${CLAUDE_CONFIG_DIR:-$HOME/.claude}/limits.json"
  [ -d "${lf%/*}" ] && echo "$input" | jq -c --arg now "$(date +%s)" \
    '{written_at: ($now|tonumber), five_hour: .rate_limits.five_hour, seven_day: .rate_limits.seven_day}' \
    > "$lf.tmp.$$" 2>/dev/null && mv -f "$lf.tmp.$$" "$lf"
fi

# ===== PALETTE =====
RST='\033[0m'; B='\033[1m'; D='\033[2m'
GOLD='\033[38;5;220m'; RED='\033[38;5;196m'; BLUE='\033[38;5;33m'
GREEN='\033[38;5;46m'; CYAN='\033[38;5;51m'; PURPLE='\033[38;5;129m'
DGREEN='\033[38;5;28m'; ORANGE='\033[38;5;208m'; VIOLET='\033[38;5;93m'
WHITE='\033[97m'; PINK='\033[38;5;205m'; TEAL='\033[38;5;37m'
C_LGREEN='\033[92m'; C_DGREEN='\033[32m'; C_YEL='\033[33m'
C_ORA='\033[38;5;208m'; C_RED='\033[91m'; C_CRIT='\033[1;91m'

# ===== CONTEXT BAND (0..5) =====
ctx_pct=${ctx_pct:-0}
if   [ "$ctx_pct" -ge 80 ]; then band=5; CC="$C_CRIT"
elif [ "$ctx_pct" -ge 60 ]; then band=4; CC="$C_RED"
elif [ "$ctx_pct" -ge 50 ]; then band=3; CC="$C_ORA"
elif [ "$ctx_pct" -ge 40 ]; then band=2; CC="$C_YEL"
elif [ "$ctx_pct" -ge 30 ]; then band=1; CC="$C_DGREEN"
else                              band=0; CC="$C_LGREEN"
fi

# ===== THEME =====
# Ghostbusters: Craft skills pack
TITLE="👻BUSTERS"; TC="$GREEN"; S="${D} · ${RST}"; REPO_C="$RED"
case "$model_name" in
  *Opus*)   HERO="PETER"    ; HC="$GOLD"   ;;
  *Fable*)  HERO="SPENGLER" ; HC="$CYAN"   ;;
  *Sonnet*) HERO="STANTZ"   ; HC="$ORANGE" ;;
  *Haiku*)  HERO="ZEDDEMORE"; HC="$WHITE"  ;;
  *)        HERO="SLIMER"   ; HC="$GREEN"  ;;
esac
case "$effort" in
  max|xhigh) EFF="CROSS STREAMS"    ; EC="$RED" ;;
  high)      EFF="PROTON PACK"      ; EC="$ORANGE" ;;
  medium)    EFF="ECTO-1"           ; EC="$WHITE" ;;
  low|min)   EFF="GHOST TRAP"       ; EC="$DGREEN" ;;
  *)         EFF="${effort^^}"      ; EC="$D" ;;
esac
PHASES=("Firehouse" "PKE meter" "Slimed" "Contained" "Gatekeeper" "Stay Puft")
MARK="👻"
PHASE="${PHASES[$band]}"

# ===== HELPERS =====
W=10; F=$((ctx_pct * W / 100)); [ "$F" -gt "$W" ] && F=$W
BAR=""; for ((i=0;i<F;i++)); do BAR+="█"; done; for ((i=F;i<W;i++)); do BAR+="░"; done

# Limit color by percent
lc() { local p=${1%%.*}; p=${p:-0}
  if [ "$p" -ge 80 ]; then printf '%s' "$C_CRIT"; elif [ "$p" -ge 50 ]; then printf '%s' "$C_ORA"; else printf '%s' "$D"; fi; }
# Reset time: today as HH:MM, otherwise weekday and HH:MM
rt() { [ -z "$1" ] && return; local e=${1%%.*}
  if [ "$(date -r "$e" +%F 2>/dev/null)" = "$(date +%F)" ]; then date -r "$e" +%H:%M; else date -r "$e" '+%a %H:%M'; fi; }
# Duration from ms
dur() { local s=$(( ${1%%.*} / 1000 )); local h=$((s/3600)); local m=$(((s%3600)/60))
  if [ "$h" -gt 0 ]; then printf '%dh%02dm' "$h" "$m"; else printf '%dm' "$m"; fi; }

# ===== ASSEMBLE =====
printf "${B}${TC}%s${RST}" "$TITLE"

printf "$S${HC}${B}%s${RST}${D}(%s)${RST}" "$HERO" "$model_name"

printf "$S${CC}[%s] ${B}%s%%${RST} ${CC}${D}%s${RST}" "$BAR" "$ctx_pct" "$PHASE"

printf "$S${EC}${B}%s${RST} ${D}(%s)${RST}" "$EFF" "$effort"

[ -n "$agent_name" ] && printf "$S${VIOLET}${B}→%s${RST}" "$agent_name"

# Limits, each its own segment: ⧗ 5h 52% (resets 22:40) · ⧗ 7d 81% (resets Wed 05:00)
if [ -n "$five_h" ]; then
  printf "$S$(lc "$five_h")⧗ 5h %s%%${RST}" "${five_h%%.*}"
  r=$(rt "$five_h_reset"); [ -n "$r" ] && printf " ${D}(resets %s)${RST}" "$r"
fi
if [ -n "$week" ]; then
  printf "$S$(lc "$week")⧗ 7d %s%%${RST}" "${week%%.*}"
  r=$(rt "$week_reset"); [ -n "$r" ] && printf " ${D}(resets %s)${RST}" "$r"
fi

[ -n "$pr_number" ] && printf "$S${PURPLE}PR #%s${RST}" "$pr_number"

printf "$S${REPO_C}${B}%s${RST}" "$(basename "$project_dir")"
[ -n "$session_name" ] && printf "$S${D}%s${RST}" "$session_name"

echo ""

# One extra row per running vibe-worker, only while one runs
if [ -x "$HOME/.local/bin/vibe-status" ]; then
  "$HOME/.local/bin/vibe-status" --lines 2>/dev/null | while IFS= read -r worker; do
    printf "${ORANGE}${B}⚙ vibe${RST} ${ORANGE}%s${RST}\n" "$worker"
  done
fi

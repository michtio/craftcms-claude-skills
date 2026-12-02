#!/usr/bin/env bash
#
# Craft CMS Claude Skills installer
#
# For working on the pack: symlinks this clone's skills and agents into
# $CLAUDE_CONFIG_DIR (default ~/.claude/) without overwriting existing files,
# so edits in the clone apply at once. Users install the plugin instead.
# Run from the repository root: bash install.sh
#

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
CLAUDE_DIR="${CLAUDE_CONFIG_DIR:-${HOME}/.claude}"
SKILLS_DIR="${CLAUDE_DIR}/skills"
AGENTS_DIR="${CLAUDE_DIR}/agents"

GREEN='\033[0;32m'
YELLOW='\033[0;33m'
RED='\033[0;31m'
NC='\033[0m'

echo ""
echo "🔧 Craft CMS Claude Skills installer"
echo "========================================="
echo ""

# Ensure target directories exist
mkdir -p "${SKILLS_DIR}"
mkdir -p "${AGENTS_DIR}"

# Track counts
linked=0
skipped=0

# =========================================================================
# Stale links
# =========================================================================

# Links into this repository whose target is gone: a skill or agent the pack
# removed or renamed since the last install. Links pointing elsewhere stay.
prune_stale() {
    local dir="$1" link dest
    for link in "${dir}"/* "${dir}"/.[!.]*; do
        [ -L "${link}" ] || continue
        dest="$(readlink "${link}")"
        case "${dest}" in
            "${SCRIPT_DIR}/skills/"*|"${SCRIPT_DIR}/agents/"*) ;;
            *) continue ;;
        esac
        [ -e "${link}" ] && continue
        rm "${link}"
        echo -e "  ${GREEN}✓ Removed stale link $(basename "${link}")${NC}"
        pruned=$((pruned + 1))
    done
}

pruned=0

echo "Stale links:"
[ -d "${SKILLS_DIR}" ] && prune_stale "${SKILLS_DIR}"
[ -d "${AGENTS_DIR}" ] && prune_stale "${AGENTS_DIR}"
[ ${pruned} -eq 0 ] && echo "  none"
echo ""

# =========================================================================
# Skills
# =========================================================================

echo "Skills:"
for skill_dir in "${SCRIPT_DIR}/skills/"*/; do
    [ -d "${skill_dir}" ] || continue
    skill_name="$(basename "${skill_dir}")"
    target="${SKILLS_DIR}/${skill_name}"

    if [ -e "${target}" ] || [ -L "${target}" ]; then
        echo -e "  ${YELLOW}⚠ ${skill_name}${NC}: already exists, skipping"
        skipped=$((skipped + 1))
    else
        ln -s "${skill_dir}" "${target}"
        echo -e "  ${GREEN}✓ ${skill_name}${NC}"
        linked=$((linked + 1))
    fi
done

echo ""

# =========================================================================
# Agents
# =========================================================================

echo "Agents:"
for agent_file in "${SCRIPT_DIR}/agents/"*.md; do
    [ -f "${agent_file}" ] || continue
    agent_name="$(basename "${agent_file}")"
    target="${AGENTS_DIR}/${agent_name}"

    if [ -e "${target}" ] || [ -L "${target}" ]; then
        echo -e "  ${YELLOW}⚠ ${agent_name}${NC}: already exists, skipping"
        skipped=$((skipped + 1))
    else
        ln -s "${agent_file}" "${target}"
        echo -e "  ${GREEN}✓ ${agent_name}${NC}"
        linked=$((linked + 1))
    fi
done

echo ""
echo "========================================="
echo -e "  ${GREEN}Linked:${NC}  ${linked}"
echo -e "  ${YELLOW}Skipped:${NC} ${skipped}"
echo ""

if [ ${skipped} -gt 0 ]; then
    echo "Skipped items already exist in ${CLAUDE_DIR}/. To force reinstall,"
    echo "run uninstall.sh first, then install.sh again."
    echo ""
fi

echo "Project template available at:"
echo "  ${SCRIPT_DIR}/project-template/"
echo ""
echo "Reference CLAUDE.md available at:"
echo "  ${SCRIPT_DIR}/reference/CLAUDE.md"
echo ""
echo "Linked into ${CLAUDE_DIR}. Updating a manual install: run 'git pull' in ${SCRIPT_DIR}, then rerun install.sh."
echo "A manual install gets no update notice (the plugin install shows one at session start);"
echo "watch https://github.com/michtio/craftcms-claude-skills/releases for new versions."
echo ""
echo "Session-start hook (the plugin install adds it; a manual install does not):"
echo "it prints the project's Craft version at session start and after compaction."
echo "To add it, merge this into ${CLAUDE_DIR}/settings.json:"
echo ""
cat <<HOOK
{
  "hooks": {
    "SessionStart": [
      {
        "matcher": "startup|resume|clear|compact",
        "hooks": [
          {
            "type": "command",
            "command": "cd \"\${CLAUDE_PROJECT_DIR:-.}\" 2>/dev/null; sh \"${SCRIPT_DIR}/scripts/craft-version.sh\"",
            "timeout": 10
          }
        ]
      }
    ]
  }
}
HOOK
echo ""
echo "Done."
echo ""
echo "If these skills save you time, consider supporting their development:"
echo "  https://github.com/sponsors/michtio  ·  https://buymeacoffee.com/michtio"

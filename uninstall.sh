#!/usr/bin/env bash
#
# Craft CMS Claude Skills uninstaller
#
# Removes symlinks created by install.sh. Only removes symlinks that point
# back to this repository; manually created files are never touched.
#

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
CLAUDE_DIR="${CLAUDE_CONFIG_DIR:-${HOME}/.claude}"
SKILLS_DIR="${CLAUDE_DIR}/skills"
AGENTS_DIR="${CLAUDE_DIR}/agents"

GREEN='\033[0;32m'
YELLOW='\033[0;33m'
NC='\033[0m'

echo ""
echo "🔧 Craft CMS Claude Skills uninstaller"
echo "========================================="
echo ""

removed=0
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

    if [ -L "${target}" ] && [ "$(readlink "${target}")" = "${skill_dir}" ]; then
        rm "${target}"
        echo -e "  ${GREEN}✓ Removed ${skill_name}${NC}"
        removed=$((removed + 1))
    elif [ -e "${target}" ]; then
        echo -e "  ${YELLOW}⚠ ${skill_name}${NC}: not a symlink to this repo, skipping"
        skipped=$((skipped + 1))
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

    if [ -L "${target}" ] && [ "$(readlink "${target}")" = "${agent_file}" ]; then
        rm "${target}"
        echo -e "  ${GREEN}✓ Removed ${agent_name}${NC}"
        removed=$((removed + 1))
    elif [ -e "${target}" ]; then
        echo -e "  ${YELLOW}⚠ ${agent_name}${NC}: not a symlink to this repo, skipping"
        skipped=$((skipped + 1))
    fi
done

echo ""
echo "========================================="
echo -e "  ${GREEN}Removed:${NC} ${removed}"
echo -e "  ${YELLOW}Skipped:${NC} ${skipped}"
echo ""
echo "Done. Skills and agents have been unlinked."
echo "The repository at ${SCRIPT_DIR} has not been deleted."

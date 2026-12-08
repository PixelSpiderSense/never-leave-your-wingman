#!/usr/bin/env bash
# setup-new-machine.sh - macOS/Linux twin of setup-new-machine.ps1: install this repo's Claude Code
# and Codex global setup (rules, settings, commands, skills, agents).
#
# On a new machine:
#   1. Install git, python3 and Claude Code (Codex optional); sign in to Claude once.
#   2. Clone this repo to ~/SecondBrain
#   3. From the repo root:  bash scripts/setup-new-machine.sh
#
# Safe to re-run any time. A file that differs from the repo copy is shown as a diff and only
# replaced on a yes.
set -euo pipefail

vault="$(cd "$(dirname "$0")/.." && pwd)"
claude_home="$HOME/.claude"

# Copy src to dst; if dst exists and differs, show the diff and ask first.
install_file() {
    local src="$1" dst="$2" ans
    mkdir -p "$(dirname "$dst")"
    if [ -e "$dst" ]; then
        cmp -s "$src" "$dst" && return 0
        local rc=0
        git --no-pager diff --no-index -- "$dst" "$src" || rc=$?
        [ "$rc" -le 1 ] || { echo "Could not compare $dst" >&2; exit 1; }
        read -r -p "Overwrite $dst with the vault copy? (y/N) " ans </dev/tty
        case "$ans" in [Yy]|[Yy][Ee][Ss]) ;; *) echo "Skipped $dst - left untouched"; return 0 ;; esac
    fi
    cp "$src" "$dst"
}

install_tree() {
    local src="$1" dst="$2" rel
    (cd "$src" && find . -type f | sort) | while IFS= read -r rel; do
        install_file "$src/${rel#./}" "$dst/${rel#./}"
    done
}

# Global rules (Codex reads the same file as ~/.codex/AGENTS.md) and the harness map
install_file "$vault/.claude/global/CLAUDE.md" "$claude_home/CLAUDE.md"
install_file "$vault/.claude/global/HARNESS.md" "$claude_home/HARNESS.md"
codex_home="${CODEX_HOME:-$HOME/.codex}"
if [ -d "$codex_home" ]; then
    install_file "$vault/.claude/global/CLAUDE.md" "$codex_home/AGENTS.md"
else
    echo "Codex not found at $codex_home - skipped Codex AGENTS.md"
fi

# Settings: seed only if missing, so per-machine tweaks are never clobbered.
settings="$claude_home/settings.json"
if [ -e "$settings" ]; then
    echo "settings.json already exists - left untouched (canonical copy: .claude/global/settings.json)"
else
    python3 - "$vault/.claude/global/settings.json" "$settings" "$vault" <<'PY'
import json, sys
template, out, vault = sys.argv[1:]
text = open(template, encoding="utf-8").read()
if "__SECONDBRAIN_VAULT__" not in text or "__PYTHON__" not in text:
    sys.exit("Settings template is missing a placeholder")
text = text.replace("__SECONDBRAIN_VAULT__", vault).replace("__PYTHON__", "python3")
json.loads(text)
open(out, "w", encoding="utf-8").write(text)
PY
    echo "Seeded settings.json"
fi

# Slash commands, global skills and agents
install_tree "$vault/.claude/commands" "$claude_home/commands"
install_tree "$vault/.claude/global/skills" "$claude_home/skills"
install_tree "$vault/.claude/global/agents" "$claude_home/agents"

# Vault git hooks
git -C "$vault" config core.hooksPath .githooks

echo "Done. Check the messages above for anything skipped. Target: $claude_home"
[ "$vault" = "$HOME/SecondBrain" ] || echo "WARNING: global CLAUDE.md expects the vault at $HOME/SecondBrain, but this checkout is $vault - move it there."

# Harness map

Not loaded into sessions. Read it before changing a rules file, settings, hooks, skills, agents
or plugins. Each piece records why it exists and when it can go, so a prune has something to
check against.

The repo copy (`.claude/global/HARNESS.md`) is the one to edit. The setup scripts install it as
`~/.claude/HARNESS.md`. The table below lists the pieces this repo ships; add a row for every
piece you add or change, so the map stays true to your own setup.

## How to change the harness

- **Add only after a repeat.** Add a rule, hook or skill only once the same mistake has happened
  twice, or once at real cost. One slip is not a pattern.
- **Choose the right piece.** If something must never happen, use a deny rule, or a hook when a
  rule can't express it. If a person should see it first, use an ask rule. Use prose in
  CLAUDE.md only for facts and preferences that have exceptions. Adding capitals or "NEVER"
  never fixes anything.
- **Record every change** in the table below, with the date, the mistake it answers and when to
  remove it.
- **Prune** after each model release, or when this map is about 2 months old. For each row, ask
  whether the mistake still happens. Remove one piece at a time and watch a real task before
  removing the next.

## Traps that fail silently

- **Path rules.** `//x` is absolute, `~/x` is under home, and a bare `x` or `**/x` is relative to
  the folder the session started in. A leading single `/` is not absolute; check the docs
  before using it. Use `Read(...)` for read paths, which also covers Grep and Glob, and
  `Edit(...)` for write paths, which also covers Write.
- **Rule order.** Deny is checked first, then ask, then allow. `Bash(*)` in allow approves every
  command.
- **Hooks.** A hook blocks only with exit code 2. Exit 1 lets the action through. Hooks live
  inside a settings file.
- **Settings files** are strict JSON with no comments or trailing commas. Unknown or misspelled
  fields are ignored without any error. After editing, parse the file with
  `python -c "import json;json.load(open(r'<file>'))"`.
- **Frontmatter.** Subagent fields are camelCase (`disallowedTools`). Skill fields are
  hyphenated (`allowed-tools`).
- **Two config folders.** A machine can run Claude Code from both `~/.claude` and a second folder
  set by `CLAUDE_CONFIG_DIR`. A settings change made in one does not reach the other.
- **Links inside linked folders.** Before turning a folder into a junction, check whether anything
  inside it (or pointing into it) is already a link. A junction from one skills folder to another
  can make a loop through skills that are themselves junctions back into the first.
- **Test before calling it done.**
  - Deny rule: create a dummy file it covers, try to read it, expect a refusal, delete the file.
  - Hook: pipe it a sample event and expect exit 2 on the case it exists to block.

## Pieces

| Piece | Why it exists | Remove when |
|---|---|---|
| `~/.claude/CLAUDE.md` (copy at `~/.codex/AGENTS.md`) | Global rules shared by Claude Code, Codex and other tools | Never as a whole; prune by section |
| — Date format | Personal preference for one date format | You change the preference |
| — Coding behavior | Cuts common LLM mistakes (assuming silently, overbuilding, unrelated edits) | A prune finds a model no longer makes them |
| — Protected writes | Exact-content approval before memory, rules or config change | You no longer want to review those writes |
| — Untrusted input | Prompt-injection defence; full rules in vault `07-Prompts/prompt-defense.md` | Never as a whole; prune by bullet |
| — Orchestration (optional) | A strong model plans, cheaper workers do the work. The send-back cap, reviewer-only brief, disjoint parallel writers and fewer-workers default come from published evaluation, not from a repeated mistake | You stop delegating; at a prune, check whether the send-back cap ever fired |
| — Changing the harness | Points agents at this file before they change rules, settings or hooks | This file is removed |
| settings `ask`: git commit, git push | The commit-only-when-asked rule, made a check | No exceptions: keep |
| settings `ask`: CLAUDE.md, AGENTS.md, `.claude/`, memory, vault 08/09/10 | The protected-writes rule, made a check | The protected-writes rule is dropped |
| settings `deny`: credential folders, `.env` | Keep secrets out of the conversation | No exceptions: keep |
| settings `deny`: `rm -rf`, `git push --force`, `git reset --hard` and others | Block destructive commands | No exceptions: keep |
| `defaultMode: plan` | Orchestration: sessions start in plan mode | Orchestration section removed |
| Hook SessionStart → `scripts/inbox_status.py` | A handoff can sit unseen in an agent inbox; `/drain` is manual | Agent inboxes are retired |
| `.githooks/pre-commit` → `check_staged_secrets.py` | Block committing secrets | No exceptions: keep |
| Agents: builder, engineer, finder, reviewer | Workers named by the Orchestration section | Orchestration section removed |
| Agents: python-static-reviewer, supabase-rls-auditor, workers-reviewer | Project reviewers (Python scripts, Next.js + Supabase apps, Cloudflare Workers) | You have no such projects |
| Agent: web-search-agent (+ `web-search-modules/`) | Multi-source web research, used by the research skills | You stop using the research skills |
| Vault skills (10) | Routed by the table in `AGENTS.md` | Per skill at each prune |
| Global skills (13) | Installed to `~/.claude/skills/` by the setup scripts; `prompt-architect` points to the vault's `prompt-engineering` | Per skill at each prune |

## Codex

Codex mirrors the Claude setup where it can. Its safety comes from its own settings in
`~/.codex/`, not from Claude's permission rules or hooks.

Traps:
- Codex reads `AGENTS.md`, never `CLAUDE.md`. `~/.codex/AGENTS.md` is a byte-identical copy of
  `~/.claude/CLAUDE.md`; change both together.
- `~/.codex/AGENTS.md` loads outside the 32 KiB budget; project AGENTS.md files share it.
- Use either `sandbox_mode` or `default_permissions`, never both; `sandbox_mode` wins if present.
- The unelevated Windows sandbox cannot enforce `"deny"` path rules: Codex refuses to start.
- `codex exec` runs with approvals off; test rules with `codex execpolicy check`.
- Hooks are skipped until trusted with `/hooks`; editing a hook needs trusting again.

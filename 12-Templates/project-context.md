---
type: template
status: active
created: "2026-11-13"
tags: [template, projects, agents, context]
---

# Project context files — format

Three files per project. Only the first is read at session start.

| File | Read when | Holds |
|---|---|---|
| `AGENTS.md` | Every session | Rules, traps, how to verify, open decisions. Target: 60 lines or fewer. |
| `AI_CONTEXT.md` | On demand | Detail: data formats, architecture, decision history. |
| `AI_SESSION_LOG.md` | On resume | "Resume From Here" at the top, overwritten each session. Older entries below it. |

## Writing rules (all three files)

1. One fact per line. The line must make sense alone: name the thing in full, no "it" or "this".
2. A line belongs only if an agent reading the code alone would get it wrong.
3. End each fact with the date it was last checked: `[DD-MM-YYYY]`.
4. No status in `AGENTS.md` ("current phase", "latest update", "next action"). Status lives only
   in "Resume From Here".
5. A rule carries its reason. A rule without a reason gets dropped the first time it is inconvenient.
6. When two lines disagree, delete the older one. Never leave both.

## `AGENTS.md` skeleton

```markdown
# <Project> — agent rules

Vault note: `01-Projects/<project>.md`.

## What this is
<Two or three lines: purpose, who uses the output, what "correct" means here.>

## Rules
- <Rule>. Why: <reason>. [DD-MM-YYYY]

## Traps
- <What looks right but is wrong, and what to do instead>. [DD-MM-YYYY]

## How to verify
- `<command>` → <expected result>

## Open decisions (owner: user)
- <Question>. Blocks: <what cannot proceed>. [asked DD-MM-YYYY]

## Load on demand
- `AI_CONTEXT.md` — <what detail it holds>
- `AI_SESSION_LOG.md` — read "Resume From Here" only

## Sources
- `<relative/path/to/file>` | <first 12 characters of its SHA-256>
```

## `Sources` block

Lists the files the facts above were checked against, ten at most. The freshness checker
(`scripts/context_freshness.py`) recomputes each hash. A changed hash marks the context file stale until someone re-checks the
facts and re-stamps.

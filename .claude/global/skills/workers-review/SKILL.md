---
name: workers-review
description: Review or change Cloudflare Workers apps (TypeScript Worker with D1, R2 and static assets, tested with vitest). Use when writing, reviewing or configuring Worker code, wrangler.jsonc, D1 migrations or bindings. Never deploys or touches remote resources.
---

# Workers review

For your Cloudflare Workers projects, whether or not a Worker is already deployed. Covers
both changing and reviewing Worker code.

## Hard rules (these override everything below)

1. **The agent runs no `wrangler` or `npm` command.** That includes `deploy`, `secret put`
   (a secret change is itself a deployment), `d1 execute`, `d1 migrations apply`, `tail`, `dev`
   and `types`. When a command would help, give the user the exact command, say whether it is
   local or remote, and let them run it. Never suggest `--remote` for a write.
2. **No Cloudflare MCP tools that change anything** (database queries that write, deletes,
   KV/R2/Hyperdrive edits). Use read-only listing tools only when the user asks.
3. **Back up before editing.** If the project is not a git repository, copy a file to
   `<name>_backup_YYYYMMDD.<ext>` before changing it, and keep to the requested change.
4. **Secrets.** Never open `.dev.vars`, `.env*` or token files. Report a hardcoded secret as
   `file:line` plus type only. Never ask the user to paste a token into chat.
5. **Installed versions first.** Judge code against the project's `compatibility_date`,
   flags, pinned `wrangler` and generated types, not against what the latest docs describe.

## Configuration checks (`wrangler.jsonc`)

- `compatibility_date` is set and flags are deliberate; advancing the date is a behavior
  change that needs the user's tests.
- If code uses Node built-ins, `nodejs_compat` is in `compatibility_flags`. The vitest Workers
  pool adds this flag on its own, so green tests do not prove the deployed config has it.
- Observability: logs need `observability.enabled`; traces also need
  `observability.traces.enabled`. Flag a config that sets only the first.
- Every binding used in code (`DB`, `BUCKET`, `ASSETS`, scheduler bindings) exists in the
  config, and every configured binding is used. Types come from the generated file; do not
  hand-edit it or keep a second hand-written `Env`.
- Secrets never appear in `vars`, source or committed files.

## Runtime checks

- Work that must finish after the response is attached to `ctx.waitUntil(...)`; every other
  promise is awaited or returned. Call it as `ctx.waitUntil`, never destructured.
- No request data kept in module-level variables between requests.
- Large or unbounded bodies (file uploads and downloads) are streamed, not read whole
  with `.text()`, `.json()` or `.arrayBuffer()`.
- Cloudflare services are reached through bindings, not the REST API.
- Errors produce explicit responses; `passThroughOnException` is not a catch-all.

## Security checks

- Tokens, IDs and session values come from `crypto.randomUUID()` or `crypto.getRandomValues()`,
  never `Math.random()`.
- Secrets and tokens are compared in constant time, not with `===`.
- Every route checks authentication, and read-only users are refused on every write route
  on the server, not only hidden in the UI. Rate limiting covers login.
- R2 object keys are built by the app, never taken raw from the request.

## D1 checks

- Queries use prepared statements with bound values, never string-built SQL.
- Schema changes are new files in the migrations folder, never edits to applied migrations
  and never ad-hoc SQL against the remote database.
- Related writes go through one batch; list queries are bounded or paginated.
- Code handles `null` results (missing rows) explicitly.

## Types

- No `any` on `Env` or handler parameters, no `as unknown as` casts to force a platform type.
- Platform classes extend the base class and read bindings through `this.env`.

## Before the user deploys (tell them, do not do it)

- A dry run checks build and packaging only, not bindings or runtime behavior.
- A rollback restores code only; D1 rows and R2 objects are not rolled back.
- Local development can still be connected to remote bindings: check before testing writes.

## Review output

Findings with `file:line`, severity (blocking / important / minor), the issue and the proposed
fix; then the commands for the user to run, each marked local or remote.

---
Ideas adapted and re-expressed from cloudflare/skills `workers-best-practices` and `wrangler`
(Apache-2.0) at 6dc7604; no text copied. Project rules are original.

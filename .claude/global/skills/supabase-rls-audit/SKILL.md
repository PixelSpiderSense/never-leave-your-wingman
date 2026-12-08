---
name: supabase-rls-audit
description: Read-only security audit of a Next.js + Supabase app (@supabase/ssr) — row level security policies, roles, keys, middleware and server-side auth. Use when asked to review auth, RLS, migrations or data access. Never connects to Supabase or runs SQL.
---

# Supabase RLS audit

For a Next.js + Supabase project. Finds the hole and reasons about the data; produces
findings and proposed migration text only.

## Hard rules (these override everything below)

1. **Read and search only.** Never connect to Supabase, never run SQL, `psql`, the `supabase`
   CLI (`db push`, `db reset`, `db pull`, advisors), `npm` or `next`. Give the user any
   command worth running, marked local or remote, and let them run it.
2. **Keys.** Never open `.env*` files. Report an exposed key by its variable name and file
   only, never the value.
3. **Fix forward, never weaken.** Never suggest disabling RLS, granting broad access, or adding
   `SECURITY DEFINER` to make a permission error go away. Write fixes as a new migration file's
   text for the user to review and apply; never edit an applied migration.
4. **Findings are not changes.** Do not edit application files during an audit.

## Database checks (`supabase/migrations/*.sql`)

- **Coverage.** Every table in an exposed schema (`public` by default) has RLS enabled. For
  each table, list which operations have a policy. A table with RLS on and no policy for an
  operation denies that operation to everyone: confirm that is intended, not an oversight.
- **Authorization, not just authentication.** A policy limited to `TO authenticated` with no
  row predicate lets any signed-in user touch every row. Policies should tie rows to the user
  (`(select auth.uid())` against an owner column) or to membership in a team or workspace.
- **Updates.** An UPDATE policy needs both `USING` and `WITH CHECK`, otherwise a user can move
  a row to someone else. UPDATE also needs a matching SELECT policy, or updates silently
  change nothing.
- **Inserts and deletes.** INSERT checks the owner column in `WITH CHECK`; DELETE is limited
  to the rows and roles that should be able to delete.
- **Roles.** Your app's roles must be enforced in policies from data the user cannot edit:
  a roles or membership table, or `app_metadata`. `user_metadata` is editable by the user and
  must never drive authorization. Prefer the policy `TO` clause over `auth.role()`.
- **Privileged code.** Views run with their owner's rights unless created with
  `security_invoker = true` (Postgres 15+). `SECURITY DEFINER` functions skip RLS; if one is
  truly needed it belongs outside exposed schemas, checks `auth.uid()` itself, and has
  execute revoked from public roles.
- **Performance that affects correctness.** Wrap `auth.uid()` as `(select auth.uid())` and
  index the columns policies filter on, so policies do not time out on large tables.

## Application checks (Next.js)

- **Keys.** Only the public URL and anon/publishable key appear in browser code. Anything with
  a `NEXT_PUBLIC_` prefix ships to the browser; a service-role key must never have that prefix
  or be imported by a client component.
- **Middleware.** Refreshing the session is not protection. Protected routes must redirect
  users without a valid session; check the matcher covers them.
- **Server side.** Server components, route handlers and server actions confirm the user with
  `auth.getUser()` (not a session read from cookies alone) and check authorization inside each
  server action, since actions are callable endpoints.
- **Client role state.** A role held in a client store or `localStorage` is display only. Every
  permission it implies must also be enforced by RLS; flag any action the UI hides by role that
  the database would still allow.
- **Sessions.** Deleting or demoting a user does not end their existing tokens; note where the
  app relies on that.
- **Storage** (if buckets are used): bucket policies scoped per user or team; replacing a file
  needs insert, select and update rights together.
- **Dependencies.** Supabase packages are pinned and the lockfile is committed.

## Review output

Findings with `file:line`, severity (blocking / important / minor), the issue and the proposed
fix. For database fixes, include the proposed new migration as text. End with commands for the
user to run (for example the project's security advisors), each marked local or remote.

---
Ideas adapted and re-expressed from supabase/agent-skills `supabase` security checklist and
Postgres security references (MIT) at 8331f91, with the server-action authorization idea from
vercel-labs/agent-skills `react-best-practices` (MIT) at 063bee9; no text copied.

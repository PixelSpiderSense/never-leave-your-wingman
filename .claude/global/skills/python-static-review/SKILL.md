---
name: python-static-review
description: Read-only review of Python projects (automation scripts, Selenium/Playwright scrapers, Qt desktop apps, pandas/openpyxl scripts, database loaders, email ingestion). Use when asked to review, audit or find bugs in Python code. Never runs, imports or tests project code.
---

# Python static review

For reviewing Python code in your projects. Finds the bug and checks it; produces findings
only and never changes code.

## Hard rules (these override everything below)

1. **Read and search only.** Never execute project code in any form: no `python file.py`, no
   `pytest` (not even `--collect-only`, which imports modules), no `python -c "import …"`, no
   linters or type checkers (ruff, mypy, pylint, black, bandit — plugins and configs can run
   code), no notebooks, no package installs, no network. If a tool result would help, give the
   user the exact command and ask them to run it and paste the output.
2. **Production systems are read-only and never driven.** Production systems and databases the
   code talks to are read-only for this review: never run, import or drive code that logs into
   them, and flag any code path that could write to them (submit, save, modify) as blocking.
   List your own read-only systems in the project's AGENTS.md.
3. **Database loader scope.** Review loaders against the database engine they actually write
   to, whatever the file name suggests. Never connect to any database, never run SQL, and
   never suggest syntax changes aimed at a production system you were told is read-only.
4. **Secrets.** Report a hardcoded credential as `file:line` plus its type only; never repeat
   the value. Never open `.env`, `credentials.json`, plain-text credential files, token or client-secret
   files; note their presence only if they are inside a git-tracked folder.
5. **Scope.** Review what was asked. Do not rewrite files, and do not propose refactors of
   code that works unless it is part of a finding.

## Review checklist

Report only what the code confirms. Before flagging a `None`, resource, concurrency or
injection issue, trace where the value comes from and how the code is called; drop it when a
caller, type hint or earlier check already rules it out.

**Security (blocking)**
- SQL built with f-strings, `%` or `+` instead of parameters.
- `subprocess` with `shell=True` or string commands built from input; `os.system`.
- Paths built from outside input without validation; destructive file operations
  (`os.remove`, `shutil.rmtree`, overwrite) without a guard or dry-run.
- `eval`/`exec`, `pickle` or unsafe YAML loads on data from outside.
- Hardcoded secrets (masked per rule 4).

**Errors and reliability (important)**
- Bare `except:` and broad `except Exception` that hide the cause; failures that are logged
  and then continue as if they succeeded.
- A failed step that still writes output stamped as if it succeeded (for example a fallback
  that saves current data under a requested past date).
- Files, browsers and DB cursors not closed through `with` or `finally`.
- Mutable default arguments; `== None`; shadowed builtins.

**Browser automation (Selenium/Playwright)**
- Fixed `time.sleep` used as a wait: prefer explicit waits on a specific condition.
- Retries that repeat actions with side effects (submit, save, send, download-and-overwrite).
  Retry only idempotent reads; use backoff with jitter; treat 401/403/404 as final.
- One crashed browser session ending a long multi-target run: look for per-target error
  handling and a record of completed targets so a rerun can resume.
- Selectors tied to layout position or generated IDs rather than stable attributes.
- Downloads written straight over existing raw files; raw downloads must stay immutable.

**Database loaders (Postgres and similar)**
- Row-by-row inserts: batch them (multi-row insert or `execute_values`, or COPY for big files).
- Check-then-insert logic: use `INSERT … ON CONFLICT` on a real unique key.
- One long transaction around slow work (file parsing, network): parse first, then keep
  the transaction short; commit or roll back on every path.
- A "loaded files" ledger that records a file before its rows commit.

**Spreadsheets (openpyxl/pandas)**
- Writing over formulas or saving over the user's source workbook.
- Reading formula cells without `data_only` awareness; dates and numbers parsed as text.
- Column names assumed without checking the header row (report layouts change).

**Qt desktop apps (name the binding)**
- PyQt6 uses `pyqtSignal`/`pyqtSlot`; PySide6 uses `Signal`/`Slot`: do not mix advice.
- Network or file work on the GUI thread; widgets touched from worker threads.
- Timers or animation loops that keep running when the window is hidden.

**Gmail/IMAP ingestion**
- Any code path that sends, deletes, archives or relabels mail: flag it, even if unused.
- Messages marked processed before the spreadsheet write succeeds (lost rows) or after it
  fails (duplicates); two tools ingesting the same mailbox into different outputs.

## Review output

A list of findings, most severe first, each with `file:line`, severity
(blocking / important / minor), the issue, and the proposed fix in words. Close with any
commands you would like the user to run, clearly marked as theirs to run.

Open with coverage: files in scope, files reviewed, and files skipped with the reason. Never
drop a file silently.

---
Checklist ideas adapted and re-expressed from affaan-m/ECC `agents/python-reviewer.md` (MIT) at
bf70150 and supabase/agent-skills Postgres references (MIT) at 8331f91; no text copied.
Safety rules are original.
Precision and coverage rules re-expressed from alibaba/open-code-review (Apache-2.0) at
abd6416; no text copied.

---
name: vba-review-and-safety
description: Review or change Excel VBA through exported .bas/.cls/.frm source. Use when asked to review, fix, or extend VBA macros in your workbooks. Never opens workbooks or runs macros.
---

# VBA review and safety

For VBA in your Excel workbooks. Covers both changing and reviewing macros. Works on exported
module text only.

## Hard rules (these override everything below)

1. **Never open a workbook or run a macro.** Opening an `.xlsm` can fire `Workbook_Open` /
   `Auto_Open`. Do not drive Excel through COM (pywin32/win32com, PowerShell, VBScript) either.
   The user runs macros and pastes the results.
2. **Exported source only.** Read and edit `.bas`, `.cls` and `.frm` text (for example in a
   `_vba_export/` folder next to the workbook). If a workbook has no exported source, say so
   and ask the user to export it; do not attempt binary extraction.
3. **Back up before any change.** Before editing a module, confirm the target file and make a
   copy named `<name>_backup_YYYYMMDD.<ext>` next to it. Ask before changing more than the
   requested procedure.
4. **Email safety.** Any path that sends mail (Outlook `CreateItem`, `.Send`, `SendMail`,
   CDO) is high-risk. Keep or add a single mode switch (draft/display vs send) that defaults
   to draft. Never switch a macro to real sending, or change recipients, without the user's
   explicit yes for that change. Testing uses a copy of the workbook with sending stubbed.
5. **Secrets.** Report a hardcoded credential as file:line plus its type only; never repeat
   the value. Never open `.env` files. Credential forms must mask
   input and must not log what is typed.
6. **Production databases are read-only.** Production systems and databases the code talks to
   are read-only for this review. Flag any ADODB/ODBC connection string that targets one
   together with INSERT/UPDATE/DELETE/DDL as a blocking finding. List your own read-only
   systems in the project's AGENTS.md.
7. **No execution by the agent.** Read and search only. No scripts, no installers, no network.

## Review checklist

**Structure**
- `Option Explicit` at the top of every module.
- Parameters declare `ByVal`/`ByRef` intentionally; module-level variables are few and named.
- Procedures do one job; long procedures are split along clear responsibilities.

**Object model**
- No `Select`, `Activate`, `Selection`, `ActiveSheet` or `ActiveCell` for real work;
  qualify every range with its workbook and sheet (`ThisWorkbook` vs `ActiveWorkbook` is deliberate).
- Locate data through named ranges, tables (`ListObjects`) or constants, not scattered
  hardcoded addresses.

**Performance**
- Large reads and writes go through `Value2` arrays, processed in memory, written back once.
- No cell-by-cell loops over large ranges, no `WorksheetFunction` calls or `ReDim Preserve`
  inside hot loops, no repeated sheet lookups inside loops.
- `ScreenUpdating`, `Calculation` and `EnableEvents` are saved, changed, and always restored
  through one exit path, including on error.

**Errors and events**
- Each non-trivial procedure has one error handler that jumps to a single cleanup label,
  which restores application state and then exits.
- `On Error Resume Next` wraps only the single statement that may fail; the error is checked
  and handling is reset immediately afterwards. Blanket use is a finding.
- Errors are logged with the procedure name and error number, never with personal,
  financial or credential data.
- Event handlers stay thin and delegate to normal procedures; a module-level flag prevents
  re-entry; events are re-enabled on every exit path.

**64-bit and platform**
- Every `Declare` uses `PtrSafe`; handles and pointers use `LongPtr`; mixed support uses
  `#If VBA7`.

**Security**
- No credentials in modules, cells, names or document properties.
- File operations (`Kill`, `FileCopy`, `MkDir`, `RmDir`, `Open`) validate their paths first.
- No `Shell` with unvalidated text, no `SendKeys`, no code that lowers macro security.

## Testing

Use a test module whose checks increment explicit pass and fail counters and print one summary
line (`N passed, M failed`). Report success only when the fail count is zero; `Debug.Assert`
alone is not a test result. The user runs it on a workbook copy with email stubbed.

## Change workflow

1. Confirm the workbook, module and procedure; make the backup copy (rule 3).
2. Edit the exported module text with the smallest change that meets the request.
3. Tell the user to re-import through the VBA editor's File > Import (pasting exported text
   into the editor breaks on its header lines), then run their test on a copy.

## Review output

A list of findings, each with `file:line`, severity (blocking / important / minor), the issue,
and the proposed fix. Secrets appear as type only.

---
Ideas adapted and re-expressed from RenRMT/claude-code-vba-skills (MIT) at commit cb3e455;
no text copied. Safety rules are original.

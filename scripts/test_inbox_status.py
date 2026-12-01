"""Regression cases for the read-only inbox reminder."""
import contextlib
import importlib.util
import io
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import PropertyMock, patch

SPEC = importlib.util.spec_from_file_location('inbox_status', Path(__file__).with_name('inbox_status.py'))
reminder = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(reminder)


class InboxTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        for role in reminder.AGENTS:
            (self.root / '05-Agents' / role / 'inbox').mkdir(parents=True)

    def note(self, name, status):
        path = self.root / '05-Agents/coder/inbox' / name
        path.write_text(f'---\nstatus: {status}\ndate: "2026-09-01"\n---\n# Test\n', encoding='utf-8')
        return path

    def run_main(self):
        out, err = io.StringIO(), io.StringIO()
        with patch.dict(os.environ, {'SECONDBRAIN_VAULT': str(self.root)}), contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            result = reminder.main()
        return result, out.getvalue(), err.getvalue()

    def test_default_is_script_checkout(self):
        self.assertEqual(reminder.DEFAULT_VAULT, Path(reminder.__file__).resolve().parents[1])

    def test_empty_is_silent(self):
        self.assertEqual(self.run_main(), (0, '', ''))

    def test_only_pending_is_drainable(self):
        for name, status in [('a.md', 'pending'), ('b.md', 'blocked'), ('c.md', 'done'), ('d.md', 'in-progress')]:
            self.note(name, status)
        result, out, err = self.run_main()
        self.assertEqual(result, 0)
        self.assertIn('1 pending', out)
        self.assertIn('1 blocked', out)
        self.assertIn('1 in-progress', out)
        self.assertNotIn('4 pending', out)
        self.assertIn('/drain coder', out)
        self.assertEqual(err, '')

    def test_blocked_only_does_not_offer_drain(self):
        self.note('blocked.md', 'blocked')
        _, out, _ = self.run_main()
        self.assertIn('1 blocked', out)
        self.assertNotIn('/drain', out)

    def test_done_only_is_silent(self):
        self.note('done.md', 'done')
        self.assertEqual(self.run_main(), (0, '', ''))

    def test_missing_and_duplicate_status_are_invalid(self):
        self.note('missing.md', 'unknown')
        path = self.note('duplicate.md', 'pending')
        path.write_text('---\nstatus: pending\nstatus: done\n---\n', encoding='utf-8')
        _, out, _ = self.run_main()
        self.assertIn('2 invalid', out)
        self.assertNotIn('/drain', out)

    def test_body_status_cannot_activate_note(self):
        self.note('body.md', 'done').write_text('---\ntype: handoff\n---\nstatus: pending\n', encoding='utf-8')
        _, out, _ = self.run_main()
        self.assertIn('1 invalid', out)
        self.assertNotIn('/drain', out)

    def test_runs_without_path_is_junction(self):
        # Python before 3.12 has no Path.is_junction; the reminder must still report.
        self.note('a.md', 'pending')
        with patch.object(Path, 'is_junction', new_callable=PropertyMock, side_effect=AttributeError):
            _, out, err = self.run_main()
        self.assertIn('1 pending', out)
        self.assertEqual(err, '')

    def drift_fixture(self):
        (self.root / '00-Inbox').mkdir()
        (self.root / '00-Inbox/rotate.md').write_text('---\nstatus: open\npriority: P0\ndate: "2026-09-01"\n---\n', encoding='utf-8')
        self.note('stuck.md', 'in-progress')
        (self.root / '11-Daily-Notes').mkdir()
        (self.root / '11-Daily-Notes/2026-09-01.md').write_text('# day\n', encoding='utf-8')
        (self.root / '11-Daily-Notes/README.md').write_text('# readme\n', encoding='utf-8')
        (self.root / '.claude/commands').mkdir(parents=True)
        (self.root / '.claude/commands/drain.md').write_bytes(b'run\r\n')
        return self.root / '05-Agents/harness-evals.md'

    def test_health_reports_each_drift_signal(self):
        self.drift_fixture().write_text('# evals, no hash recorded\n', encoding='utf-8')
        _, out, err = self.run_main()
        health = [line for line in out.splitlines() if line.startswith('[vault] Health: ')]
        self.assertEqual(len(health), 1, out)
        for expected in ("P0 open", "('rotate')", "coder in-progress", "('stuck')", "last daily note", "evals stale: drain.md"):
            self.assertIn(expected, health[0])
        health[0].encode('ascii')
        self.assertEqual(err, '')

    def test_recorded_hash_silences_eval_signal(self):
        # sha1 of b'run\n': the CRLF in the fixture file must not change the digest.
        self.drift_fixture().write_text('tested drain.md at `1151e71905f3`\n', encoding='utf-8')
        out = self.run_main()[1]
        self.assertIn('P0 open', out)
        self.assertNotIn('evals stale', out)

    def test_healthy_vault_has_no_health_line(self):
        self.drift_fixture().unlink(missing_ok=True)
        for stale in ('00-Inbox/rotate.md', '05-Agents/coder/inbox/stuck.md', '11-Daily-Notes/2026-09-01.md'):
            (self.root / stale).unlink()
        self.assertEqual(self.run_main(), (0, '', ''))

    def test_quoted_status_with_comment(self):
        self.note('quoted.md', '"pending" # reviewed header')
        self.assertIn('1 pending', self.run_main()[1])

    def test_bad_encoding_is_invalid_without_content_dump(self):
        self.note('bad.md', 'pending').write_bytes(b'---\nstatus: pending\nprivate: \xff\n---\n')
        _, out, err = self.run_main()
        self.assertIn('1 invalid', out)
        self.assertNotIn('private:', out + err)

    def test_missing_root_is_diagnostic_not_empty(self):
        self.root = self.root / 'absent'
        result, out, err = self.run_main()
        self.assertEqual(result, 0)
        self.assertEqual(out, '')
        self.assertIn('unavailable', err)

    def test_missing_inbox_is_reported(self):
        (self.root / '05-Agents/memory/inbox').rmdir()
        self.assertIn('unavailable', self.run_main()[2])

    def test_scan_does_not_modify_notes(self):
        path = self.note('keep.md', 'pending')
        before = path.read_bytes()
        self.run_main()
        self.assertEqual(path.read_bytes(), before)

    def test_display_escapes_non_ascii_name(self):
        self.note('task-\u202e.md', 'pending')
        out = self.run_main()[1]
        out.encode('ascii')
        self.assertNotIn('\u202e', out)


if __name__ == '__main__':
    unittest.main()

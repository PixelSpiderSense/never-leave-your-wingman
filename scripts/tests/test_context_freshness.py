"""Regression cases for context_freshness.py. Run: python -m unittest discover -s scripts/tests"""
import contextlib
import importlib.util
import io
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

SPEC = importlib.util.spec_from_file_location(
    "context_freshness", Path(__file__).resolve().parents[1] / "context_freshness.py")
cf = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(cf)


class ContextFreshnessTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.workspace = Path(self.temp.name)
        self.project = self.workspace / "proj"
        self.project.mkdir()
        self.code = self.project / "code.py"
        self.code.write_text("x = 1\n", encoding="utf-8")
        self.agents = self.project / "AGENTS.md"
        self.agents.write_text("# P\n\n## Sources\n- `code.py` | 000000000000\n", encoding="utf-8")

    def run_main(self, *argv):
        out = io.StringIO()
        with patch("sys.argv", ["context_freshness.py", *argv]), contextlib.redirect_stdout(out), \
                contextlib.redirect_stderr(io.StringIO()):
            try:
                code = cf.main()
            except SystemExit as exit_:
                code = exit_.code
        return code, out.getvalue()

    def test_wrong_hash_is_stale_and_stamp_makes_it_fresh(self):
        self.assertEqual(cf.check(self.agents), ("STALE", ["changed: code.py"]))
        self.assertEqual(cf.stamp(self.agents), [])
        self.assertEqual(cf.check(self.agents), ("FRESH", []))

    def test_changed_source_is_stale(self):
        cf.stamp(self.agents)
        self.code.write_text("x = 2\n", encoding="utf-8")
        self.assertEqual(cf.check(self.agents), ("STALE", ["changed: code.py"]))

    def test_missing_source_is_stale_and_stamp_writes_nothing(self):
        self.code.unlink()
        before = self.agents.read_bytes()
        self.assertEqual(cf.check(self.agents), ("STALE", ["missing: code.py"]))
        self.assertEqual(cf.stamp(self.agents), ["cannot stamp: code.py"])
        self.assertEqual(self.agents.read_bytes(), before)

    def test_one_bad_source_blocks_the_whole_stamp(self):
        self.agents.write_text(
            "# P\n\n## Sources\n- `code.py` | 000000000000\n- `gone.py` | 000000000000\n", encoding="utf-8")
        before = self.agents.read_bytes()
        self.assertEqual(cf.stamp(self.agents), ["cannot stamp: gone.py"])
        self.assertEqual(self.agents.read_bytes(), before)

    def test_path_outside_project_is_reported_and_never_stamped(self):
        (self.workspace / "outside.py").write_text("y = 1\n", encoding="utf-8")
        self.agents.write_text("# P\n\n## Sources\n- `../outside.py` | abc\n", encoding="utf-8")
        before = self.agents.read_bytes()
        self.assertEqual(cf.check(self.agents), ("STALE", ["outside project: ../outside.py"]))
        self.assertEqual(cf.stamp(self.agents), ["cannot stamp: ../outside.py"])
        self.assertEqual(self.agents.read_bytes(), before)

    def test_stamp_changes_only_the_hash_and_keeps_crlf(self):
        self.agents.write_bytes(
            b"# P\r\n\r\nintro `code.py` | zzz\r\n\r\n## Sources\r\n- `code.py` | 000000000000\r\n"
            b"\r\n## After\r\n- `code.py` | keep\r\nlast line, no newline")
        expected = self.agents.read_bytes().replace(b"000000000000", cf.short_hash(self.code).encode())
        self.assertEqual(cf.stamp(self.agents), [])
        self.assertEqual(self.agents.read_bytes(), expected)

    def test_stamp_of_a_fresh_file_does_not_write(self):
        cf.stamp(self.agents)
        before = self.agents.stat().st_mtime_ns
        self.assertEqual(cf.stamp(self.agents), [])
        self.assertEqual(self.agents.stat().st_mtime_ns, before)

    def test_stamp_never_writes_to_a_source(self):
        before = self.code.read_bytes()
        cf.stamp(self.agents)
        self.assertEqual(self.code.read_bytes(), before)

    def test_matching_line_outside_sources_block_is_ignored(self):
        self.agents.write_text("# P\n\n## Rules\n- `code.py` | abc\n", encoding="utf-8")
        self.assertEqual(cf.check(self.agents)[0], "NO SOURCES")

    def test_stamp_target_takes_one_project_or_one_file(self):
        self.assertEqual(cf.stamp_target([str(self.project)]), self.agents)
        self.assertEqual(cf.stamp_target([str(self.agents)]), self.agents)
        self.assertIsNone(cf.stamp_target([str(self.workspace)]))
        self.assertIsNone(cf.stamp_target([str(self.project), str(self.project)]))
        self.assertIsNone(cf.stamp_target([]))

    def test_workspace_resolves_to_child_projects(self):
        self.assertEqual(cf.resolve_targets([str(self.workspace)]), [self.agents])

    def test_cli_exit_codes(self):
        self.assertEqual(self.run_main(str(self.project))[0], 1)
        code, out = self.run_main("--stamp", str(self.project))
        self.assertEqual((code, out.split()[0]), (0, "FRESH"))
        self.assertEqual(self.run_main(str(self.workspace))[0], 0)
        self.agents.write_text("# P\n", encoding="utf-8")
        self.assertEqual(self.run_main(str(self.project))[0], 2)

    def test_cli_refuses_to_stamp_a_workspace(self):
        other = self.workspace / "other"
        other.mkdir()
        (other / "AGENTS.md").write_bytes(self.agents.read_bytes())
        (other / "code.py").write_text("x = 1\n", encoding="utf-8")
        before = [self.agents.read_bytes(), (other / "AGENTS.md").read_bytes()]
        self.assertEqual(self.run_main("--stamp", str(self.workspace))[0], 2)
        self.assertEqual([self.agents.read_bytes(), (other / "AGENTS.md").read_bytes()], before)

    def test_cli_reports_a_failed_stamp(self):
        self.code.unlink()
        code, out = self.run_main("--stamp", str(self.project))
        self.assertEqual(code, 1)
        self.assertIn("cannot stamp: code.py (nothing written)", out)


if __name__ == "__main__":
    unittest.main()

"""Contract tests for the offline readiness reporter; no packaging or devices."""
import importlib.util
import sys
import unittest
from unittest import mock
from types import SimpleNamespace
import tempfile
import subprocess
from pathlib import Path

path = Path(__file__).with_name('dialogue_readiness_reporter.py')
spec = importlib.util.spec_from_file_location('dialogue_readiness_reporter', path)
reporter = importlib.util.module_from_spec(spec)
spec.loader.exec_module(reporter)


class ReporterContract(unittest.TestCase):
    def run_child(self, text, code):
        diagnostic = 'pending-old-reply=1, recognized-reply=2, serial=2, cancels=%d, current-live=1' % (2 if code else 1)
        stream = 'stderr' if text == reporter.RED_MARKER else 'stdout'
        return reporter.run_regression([sys.executable, '-c',
            'import sys; print(%r, file=sys.stderr); print(%r, file=sys.%s); sys.exit(%d)' % (diagnostic, text, stream, code)])

    def test_observed_counterexample_requires_exit_and_marker(self):
        result = self.run_child(reporter.RED_MARKER, 1)
        self.assertEqual(result['status'], 'BLOCKED')
        self.assertEqual(result['regression'], 'COUNTEREXAMPLE')
        self.assertEqual(result['exit_code'], 1)
        self.assertEqual(result['artifact_inclusion'], 'UNKNOWN')
        self.assertFalse(result['comprehensive_coverage'])

    def test_real_regression_rollover_diagnostic_is_counterexample(self):
        rollover = '{"type":"question_rollover_numeric","event":"final","at_ms":1120,"code":18,"tail_bytes":640,"pending_bytes":640,"tail_reply":1,"current_reply":1,"tail_age_ms":120,"cooldown_remaining_ms":0,"gap_resets":0}'
        diagnostic = 'pending-old-reply=1, recognized-reply=2, serial=2, cancels=2, current-live=0'
        result = reporter.run_regression([sys.executable, '-c',
            'import sys; print(%r, file=sys.stderr); print(%r, file=sys.stderr); print(%r, file=sys.stderr); sys.exit(1)' % (rollover, diagnostic, reporter.RED_MARKER)])
        self.assertEqual(result['regression'], 'COUNTEREXAMPLE')

    def test_marker_with_wrong_exit_is_not_counterexample(self):
        result = self.run_child(reporter.RED_MARKER, 0)
        self.assertEqual(result['status'], 'BLOCKED')
        self.assertEqual(result['regression'], 'INDETERMINATE')

    def test_unrelated_failure_is_not_counterexample(self):
        result = self.run_child('compile or runtime error', 1)
        self.assertEqual(result['regression'], 'INDETERMINATE')
        self.assertEqual(result['status'], 'BLOCKED')

    def test_regression_pass_does_not_clear_release(self):
        result = self.run_child(reporter.PASS_MARKER, 0)
        self.assertEqual(result['regression'], 'PASS')
        self.assertEqual(result['status'], 'BLOCKED')
        self.assertFalse(result['comprehensive_coverage'])

    def test_marker_embedded_in_crafted_stderr_is_not_evidence(self):
        result = reporter.run_regression([sys.executable, '-c',
            'import sys; print("compiler error", file=sys.stderr); '
            'print(%r, file=sys.stderr); sys.exit(1)' % reporter.RED_MARKER])
        self.assertEqual(result['regression'], 'INDETERMINATE')

    def test_source_changed_during_compile_is_indeterminate(self):
        def fake_compile(cmd, **kwargs):
            Path(cmd[-1]).write_bytes(b'synthetic binary')
            return subprocess.CompletedProcess(cmd, 0, '', '')
        fake_os = SimpleNamespace(name='posix', environ={'TMPDIR': tempfile.gettempdir()})
        with mock.patch.object(reporter, 'os', fake_os), \
             mock.patch.object(reporter, 'snapshot_sources', side_effect=[{'a': 'old'}, {'a': 'new'}], create=True), \
             mock.patch.object(reporter.subprocess, 'run', side_effect=fake_compile), \
             mock.patch.object(reporter, 'run_regression', return_value=reporter.report('COUNTEREXAMPLE')) as run:
            result = reporter.main()
        self.assertEqual(result['regression'], 'INDETERMINATE')
        run.assert_not_called()

    def test_stable_compile_runs_only_fresh_binary_and_rechecks_sources(self):
        fake_os = SimpleNamespace(name='posix', environ={'TMPDIR': tempfile.gettempdir()})
        binaries = []
        def fake_compile(cmd, **kwargs):
            binaries.append(cmd[-1])
            Path(cmd[-1]).write_bytes(b'synthetic binary')
            return subprocess.CompletedProcess(cmd, 0, '', '')
        with mock.patch.object(reporter, 'os', fake_os), \
             mock.patch.object(reporter, 'snapshot_sources', return_value={'a': 'x'}) as snapshots, \
             mock.patch.object(reporter.subprocess, 'run', side_effect=fake_compile), \
             mock.patch.object(reporter, 'run_regression', return_value=reporter.report('COUNTEREXAMPLE')) as run:
            result = reporter.main()
        self.assertEqual(result['regression'], 'COUNTEREXAMPLE')
        self.assertEqual(snapshots.call_count, 3)
        run.assert_called_once_with(binaries)

    def test_source_changed_during_regression_is_indeterminate(self):
        fake_os = SimpleNamespace(name='posix', environ={'TMPDIR': tempfile.gettempdir()})
        def fake_compile(cmd, **kwargs):
            Path(cmd[-1]).write_bytes(b'synthetic binary')
            return subprocess.CompletedProcess(cmd, 0, '', '')
        with mock.patch.object(reporter, 'os', fake_os), \
             mock.patch.object(reporter, 'snapshot_sources', side_effect=[{'a': 'x'}, {'a': 'x'}, {'a': 'y'}]), \
             mock.patch.object(reporter.subprocess, 'run', side_effect=fake_compile), \
             mock.patch.object(reporter, 'run_regression', return_value=reporter.report('COUNTEREXAMPLE')):
            self.assertEqual(reporter.main()['regression'], 'INDETERMINATE')

    def test_missing_vendor_sources_are_indeterminate_without_compiler(self):
        fake_os = SimpleNamespace(name='posix', environ={'TMPDIR': tempfile.gettempdir()})
        with mock.patch.object(reporter, 'os', fake_os), \
             mock.patch.object(reporter.glob, 'glob', return_value=[]), \
             mock.patch.object(reporter.subprocess, 'run') as run:
            self.assertEqual(reporter.main()['regression'], 'INDETERMINATE')
            run.assert_not_called()

    def test_compile_error_and_timeout_do_not_run_regression(self):
        fake_os = SimpleNamespace(name='posix', environ={'TMPDIR': tempfile.gettempdir()})
        errors = [subprocess.CompletedProcess([], 1, '', 'missing opus\n' + reporter.RED_MARKER),
                  subprocess.TimeoutExpired(['gcc'], 120), FileNotFoundError('gcc missing')]
        for error in errors:
            with self.subTest(error=error), mock.patch.object(reporter, 'os', fake_os), \
                 mock.patch.object(reporter, 'snapshot_sources', return_value={'a': 'x'}), \
                 mock.patch.object(reporter.subprocess, 'run', side_effect=[error] if isinstance(error, Exception) else None, return_value=error), \
                 mock.patch.object(reporter, 'run_regression') as run:
                self.assertEqual(reporter.main()['regression'], 'INDETERMINATE')
                run.assert_not_called()

    def test_compiler_success_without_new_binary_does_not_run_stale_binary(self):
        fake_os = SimpleNamespace(name='posix', environ={'TMPDIR': tempfile.gettempdir()})
        with mock.patch.object(reporter, 'os', fake_os), \
             mock.patch.object(reporter, 'snapshot_sources', return_value={'a': 'x'}), \
             mock.patch.object(reporter.subprocess, 'run', return_value=subprocess.CompletedProcess([], 0, '', '')), \
             mock.patch.object(reporter, 'run_regression') as run:
            result = reporter.main()
        self.assertEqual(result['regression'], 'INDETERMINATE')
        run.assert_not_called()

    def test_runtime_timeout_is_indeterminate(self):
        result = reporter.run_regression([sys.executable, '-c', 'import time; time.sleep(2)'], timeout=0.05)
        self.assertEqual(result['regression'], 'INDETERMINATE')

    def test_missing_executable_is_indeterminate(self):
        result = reporter.run_regression(['nonexistent-dialogue-regression-unique'])
        self.assertEqual(result['regression'], 'INDETERMINATE')
        self.assertEqual(result['status'], 'BLOCKED')


if __name__ == '__main__':
    unittest.main()

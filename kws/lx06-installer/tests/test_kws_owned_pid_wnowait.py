"""Offline Linux proof of fork-owned PID retention; not watcher integration."""
import os
import signal
import subprocess
import tempfile
import unittest
from pathlib import Path

SOURCE = Path(__file__).with_name('kws_owned_pid_wnowait.c')


class OwnedPidProof(unittest.TestCase):
    def test_direct_child_stop_and_death(self):
        self.assertTrue(SOURCE.exists(), 'native direct-child proof not implemented')
        with tempfile.TemporaryDirectory(dir=os.environ['LX06_TEST_SCRATCH']) as d:
            exe = Path(d) / 'proof'
            for ndebug in (False, True):
                flags = ['-DNDEBUG'] if ndebug else []
                subprocess.run(['gcc', '-std=c11', '-O2', '-Wall', '-Wextra', '-Werror',
                                *flags, str(SOURCE), '-o', str(exe)], check=True, timeout=20)
                for inherited_ignore in (False, True):
                    def ignore_sigchld():
                        signal.signal(signal.SIGCHLD, signal.SIG_IGN)
                    result = subprocess.run([str(exe)], text=True, capture_output=True, timeout=5,
                                            preexec_fn=ignore_sigchld if inherited_ignore else None)
                    with self.subTest(ndebug=ndebug, inherited_ignore=inherited_ignore):
                        self.assertEqual(result.returncode, 0, result.stderr)
                        self.assertEqual(result.stdout.splitlines(), ['stop: retained, killed, reaped',
                                                                      'death: retained, signalled, reaped',
                                                                      'sentinel: unaffected'])

if __name__ == '__main__':
    unittest.main(verbosity=2)

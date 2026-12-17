"""Offline seam only: direct-child ownership, not the production watcher."""
import os
import signal
import subprocess
import tempfile
import time
import unittest
from pathlib import Path

OWNER = os.environ['KWS_OWNER_SEAM']
FIXTURE = os.environ['KWS_OWNER_FIXTURE']
PREFIX = os.environ.get('KWS_OWNER_PREFIX', '').split()


def await_(pred, timeout=3):
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        if pred(): return
        time.sleep(.01)
    raise AssertionError('deadline expired')


class OwnerSeam(unittest.TestCase):
    def run_case(self, mode, action):
        with tempfile.TemporaryDirectory() as d:
            env = dict(os.environ, OWNER_TRACE=d)
            proc = subprocess.Popen(PREFIX + [OWNER, '500', FIXTURE, mode, '--', FIXTURE, 'pipeline'], env=env, start_new_session=True)
            try:
                paths = [Path(d) / 'supervisor', Path(d) / 'pipeline']
                await_(lambda: all(p.exists() and p.read_text() for p in paths))
                ids = [int(p.read_text()) for p in paths]
                if action == 'kill': os.kill(ids[0], signal.SIGKILL)
                if action == 'stop': os.kill(ids[0], signal.SIGSTOP)
                if action == 'stop_pipeline': os.kill(ids[1], signal.SIGSTOP)
                if action == 'quiet':
                    time.sleep(.8)
                    self.assertIsNone(proc.poll(), 'ready session expired merely because it was quiet')
                if action in ('term', 'quiet'): os.kill(proc.pid, signal.SIGTERM)
                proc.wait(timeout=3)
                self.assertEqual(proc.returncode, 0 if action in ('term', 'quiet') else 1)
                for pid in ids:
                    self.assertFalse(Path('/proc', str(pid)).exists(), f'child {pid} not reaped')
            finally:
                if proc.poll() is None:
                    os.killpg(proc.pid, signal.SIGKILL)
                    proc.wait()

    def test_supervisor_killed(self): self.run_case('ready', 'kill')
    def test_supervisor_stopped(self): self.run_case('ready', 'stop')
    def test_no_marker_deadline(self): self.run_case('silent', 'deadline')
    def test_no_marker_term(self): self.run_case('silent', 'term')
    def test_stopped_pipeline(self): self.run_case('ready', 'stop_pipeline')
    def test_ready_quiet_session_survives_startup_deadline(self): self.run_case('ready', 'quiet')

if __name__ == '__main__': unittest.main(verbosity=2)

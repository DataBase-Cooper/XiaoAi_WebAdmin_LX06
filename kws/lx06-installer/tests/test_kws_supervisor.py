"""Offline tests for the isolated native KWS supervisor; no device access."""
import os, select, signal, subprocess, sys, time, unittest

BINARY = os.environ.get('KWS_SUPERVISOR', '/nonexistent/kws-supervisor')
FIXTURE = os.environ.get('KWS_FIXTURE', '/nonexistent/kws-fixture')

class SupervisorTests(unittest.TestCase):
    def launch(self, detector='detector'):
        self.assertTrue(os.path.isfile(BINARY), 'production supervisor not built')
        cmd = ([os.environ['KWS_QEMU']] if os.environ.get('KWS_QEMU') else []) + [BINARY, FIXTURE, 'reader', '--', FIXTURE, detector]
        p = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, start_new_session=True)
        self.addCleanup(self.cleanup, p)
        return p

    @staticmethod
    def cleanup(p):
        if p.poll() is None:
            os.killpg(p.pid, signal.SIGKILL)
        p.communicate(timeout=5)

    def children(self, p):
        deadline = time.monotonic() + 4
        path = f'/proc/{p.pid}/task/{p.pid}/children'
        while time.monotonic() < deadline:
            try:
                with open(path) as f: ids = [int(x) for x in f.read().split()]
                if len(ids) == 2: return ids
            except FileNotFoundError: pass
            time.sleep(.01)
        self.fail('supervisor did not retain two direct children')

    def test_stopped_reader_fails_and_reaps_both_children(self):
        p = self.launch()
        self.assertTrue(select.select([p.stdout], [], [], 4)[0])
        self.assertEqual(p.stdout.readline(), b'WAKE synthetic 0.5\n')
        children = self.children(p)
        os.kill(children[0], signal.SIGSTOP)
        self.assertEqual(p.wait(timeout=4), 1)
        for pid in children:
            self.assertFalse(os.path.exists(f'/proc/{pid}'), f'child {pid} still exists')

    def test_stopped_detector_fails_and_reaps_both_children(self):
        p = self.launch()
        self.assertTrue(select.select([p.stdout], [], [], 4)[0])
        self.assertEqual(p.stdout.readline(), b'WAKE synthetic 0.5\n')
        children = self.children(p)
        os.kill(children[1], signal.SIGSTOP)
        self.assertEqual(p.wait(timeout=4), 1)
        for pid in children:
            self.assertFalse(os.path.exists(f'/proc/{pid}'), f'child {pid} still exists')

    def test_control_eof_stops_and_reaps_children(self):
        p = self.launch()
        self.assertTrue(select.select([p.stdout], [], [], 4)[0])
        self.assertEqual(p.stdout.readline(), b'WAKE synthetic 0.5\n')
        children = self.children(p)
        p.stdin.close()
        p.stdin = None
        self.assertEqual(p.wait(timeout=4), 0)
        for pid in children:
            self.assertFalse(os.path.exists(f'/proc/{pid}'))

    def test_killed_reader_fault_reaps_detector(self):
        p = self.launch()
        self.assertTrue(select.select([p.stdout], [], [], 4)[0])
        self.assertEqual(p.stdout.readline(), b'WAKE synthetic 0.5\n')
        children = self.children(p)
        os.kill(children[0], signal.SIGKILL)
        self.assertEqual(p.wait(timeout=4), 1)
        for pid in children:
            self.assertFalse(os.path.exists(f'/proc/{pid}'))

    def test_sigterm_stops_and_reaps_children(self):
        p = self.launch()
        self.assertTrue(select.select([p.stdout], [], [], 4)[0])
        self.assertEqual(p.stdout.readline(), b'WAKE synthetic 0.5\n')
        children = self.children(p)
        os.kill(p.pid, signal.SIGTERM)
        self.assertEqual(p.wait(timeout=4), 0)
        for pid in children:
            self.assertFalse(os.path.exists(f'/proc/{pid}'))

    def test_killed_detector_fault_reaps_reader(self):
        p = self.launch()
        self.assertTrue(select.select([p.stdout], [], [], 4)[0])
        self.assertEqual(p.stdout.readline(), b'WAKE synthetic 0.5\n')
        children = self.children(p)
        os.kill(children[1], signal.SIGKILL)
        self.assertEqual(p.wait(timeout=4), 1)
        for pid in children:
            self.assertFalse(os.path.exists(f'/proc/{pid}'))

    def test_pipeline_passes_bytes_and_quit_stops_children(self):
        p = self.launch()
        ready, _, _ = select.select([p.stdout], [], [], 4)
        self.assertTrue(ready, 'detector did not receive reader bytes')
        self.assertEqual(p.stdout.readline(), b'WAKE synthetic 0.5\n')
        p.stdin.write(b'Q'); p.stdin.flush()
        self.assertEqual(p.wait(timeout=4), 0, p.stderr.read().decode())

    def test_tail_dispatch_then_flush(self):
        p = self.launch('flush')
        self.assertEqual(p.stdout.readline(), b'WAKE synthetic 0.5\n')
        start = time.monotonic()
        p.stdin.write(b'T'); p.stdin.flush()
        self.assertEqual(p.stdout.readline(), b'KWS_TAIL\n')
        self.assertLess(time.monotonic()-start, .2)
        self.assertEqual(p.wait(timeout=2), 0)
        self.assertGreaterEqual(time.monotonic()-start, .47)
        self.assertEqual(p.stdout.read(), b'FORENSIC_COMMITTED\nKWS_DRAINED\n')

    def test_epoch_drain_commits_before_release(self):
        p = self.launch('flush')
        self.assertEqual(p.stdout.readline(), b'WAKE synthetic 0.5\n')
        children = self.children(p)
        p.stdin.write(b'E'); p.stdin.flush()
        self.assertEqual(p.wait(timeout=4), 0)
        self.assertEqual(p.stdout.read(), b'FORENSIC_COMMITTED\nKWS_DRAINED\n')
        for pid in children:
            self.assertFalse(os.path.exists(f'/proc/{pid}'))

    def test_slow_drain_sends_bounded_notice_and_allows_shutdown(self):
        p = self.launch()
        self.assertEqual(p.stdout.readline(), b'WAKE synthetic 0.5\n')
        p.stdin.write(b'E'); p.stdin.flush()
        self.assertTrue(select.select([p.stdout], [], [], 1.5)[0])
        self.assertEqual(p.stdout.readline(), b'KWS_DRAIN_PENDING\n')
        self.assertIsNone(p.poll())
        p.stdin.write(b'Q'); p.stdin.flush()
        self.assertEqual(p.wait(timeout=4), 0)

if __name__ == '__main__': unittest.main()

"""Offline experiment: real framed reader + detector read_block, not production watcher."""
import os, signal, socket, subprocess, time, unittest
from pathlib import Path
from test_kws_framed_contract_red import KwsContract, packet, GEN_A, wait_for

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'tests/kws_direct_parent_experiment.c'

class DirectParent(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        KwsContract.setUpClass.__func__(cls)
        cls.owner = cls.root / 'owner'
        if not SOURCE.exists():
            raise AssertionError('direct-parent experiment not implemented')
        compiler = 'arm-linux-gnueabihf-gcc' if os.environ.get('DIRECT_ARM') else 'gcc'
        subprocess.run([compiler, '-static', '-O2', '-Wall', '-Wextra', '-Werror', str(SOURCE), '-o', str(cls.owner)], check=True)
        cls.monitor = cls.root / 'monitor'
        cls.cc(ROOT / 'tests/kws_lifecycle_owner_fixture.c', '-o', cls.monitor)

    cc = classmethod(KwsContract.cc.__func__)
    @classmethod
    def tearDownClass(cls): cls.tmp.cleanup()

    def run_case(self, mode, action):
        trace = self.root / 'detector-trace'
        trace.unlink(missing_ok=True)
        monitor_trace = self.root / 'supervisor'
        monitor_trace.unlink(missing_ok=True)
        sockpath = self.mic / 'kws.k3'
        sockpath.unlink(missing_ok=True)
        env = dict(os.environ, OWNER_TRACE=str(self.root), TRACE=str(trace))
        cmd = (['qemu-arm'] if os.environ.get('DIRECT_ARM') else []) + [str(self.owner), '700', str(self.monitor), mode, '--', str(self.reader), '--name', 'kws', '--kws-framed', '--', str(self.detector), 'detect']
        p = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=env, start_new_session=True)
        sender = socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM)
        ids = []
        try:
            childpath = Path(f'/proc/{p.pid}/task/{p.pid}/children')
            def kids():
                try: return [int(x) for x in childpath.read_text().split()]
                except FileNotFoundError: return []
            wait_for(lambda: len(kids()) == 3 and monitor_trace.exists() and trace.exists() and sockpath.exists(), 4, 'real pipeline did not start')
            ids = kids()
            monitor = int(monitor_trace.read_text())
            detector = int(trace.read_text().split()[1])
            reader = next(x for x in ids if x not in (monitor, detector))
            self.assertEqual(set(ids), {monitor, reader, detector})
            # Ensure actual reader -> pipe -> detector production read_block path receives PCM.
            for seq in range(2): sender.sendto(packet(GEN_A, seq, 111), str(sockpath))
            wait_for(lambda: 'block' in trace.read_text(), 3, 'detector did not consume frames')
            if action == 'kill_monitor': os.kill(monitor, signal.SIGKILL)
            elif action == 'stop_monitor': os.kill(monitor, signal.SIGSTOP)
            elif action == 'stop_reader': os.kill(reader, signal.SIGSTOP)
            elif action == 'stop_detector': os.kill(detector, signal.SIGSTOP)
            elif action == 'kill_reader': os.kill(reader, signal.SIGKILL)
            elif action == 'kill_detector': os.kill(detector, signal.SIGKILL)
            elif action == 'term': os.kill(p.pid, signal.SIGTERM)
            elif action == 'quiet':
                time.sleep(1.0)
                self.assertIsNone(p.poll(), 'quiet ready pipeline timed out')
                p.stdin.write(b'Q'); p.stdin.flush()
            p.wait(timeout=4)
            self.assertEqual(p.returncode, 0 if action in ('term', 'quiet') else 1, p.stderr.read())
            for pid in ids: self.assertFalse(Path('/proc', str(pid)).exists(), f'child {pid} was not reaped')
        finally:
            sender.close()
            if p.poll() is None:
                os.killpg(p.pid, signal.SIGKILL); p.wait(timeout=4)
            p.communicate(timeout=4)
            sockpath.unlink(missing_ok=True)

    def test_killed_monitor(self): self.run_case('ready', 'kill_monitor')
    def test_stopped_monitor(self): self.run_case('ready', 'stop_monitor')
    def test_stopped_reader(self): self.run_case('ready', 'stop_reader')
    def test_stopped_detector(self): self.run_case('ready', 'stop_detector')
    def test_missing_marker(self): self.run_case('silent', 'deadline')
    def test_term_before_marker(self): self.run_case('silent', 'term')
    def test_ready_quiet(self): self.run_case('ready', 'quiet')

if __name__ == '__main__': unittest.main(verbosity=2)

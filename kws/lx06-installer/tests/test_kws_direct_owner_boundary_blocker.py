"""Offline blocker reproduction; real relocated watcher and supervisor, no device.

Run ONLY in an isolated PID, mount and network namespace with private tmpfs.
This documents the existing topology, not a completed direct-owner alternative.
"""
import hashlib, os, signal, socket, subprocess, tempfile, time, unittest
from pathlib import Path
import test_kws_framed_contract_red as contract

class BoundaryBlocker(unittest.TestCase):
    cc = classmethod(contract.KwsContract.cc.__func__)
    @classmethod
    def setUpClass(cls):
        contract.KwsContract.setUpClass.__func__(cls)
    @classmethod
    def tearDownClass(cls): cls.tmp.cleanup()

    def test_real_boundary_cleans_up_after_supervisor_stop(self):
        self.run_boundary('stop')
    def test_real_boundary_cleans_up_after_supervisor_death(self):
        self.run_boundary('death')
    def test_real_boundary_times_out_suppressed_marker(self):
        self.run_boundary('marker')

    def run_boundary(self, mode):
        with tempfile.TemporaryDirectory(prefix='boundary-', dir=self.root) as name:
            d = Path(name); data = d / 'data'; (data / 'models').mkdir(parents=True)
            model = b'fixture model'; (data / 'models/小智小智.lwt').write_bytes(model)
            (data / 'wakeword.conf').write_text('word=小智小智|enabled=1|feature=fixture:1|model_sha256=' + hashlib.sha256(model).hexdigest() + '\n')
            trace = d / 'trace'
            text = contract.WATCHER.read_text().replace('/usr/lib/lx06/wakeword/wakeword_template', str(self.detector)).replace('/usr/lib/lx06/wakeword/kws-supervisor', str(self.supervisor)).replace('/usr/lib/lx06/xiaoai/processed-mic-read', str(self.reader)).replace('/data/wakeword', str(data)).replace('/tmp/', str(d) + '/')
            if mode == 'marker':
                old = "printf 'KWS_READY\\n';"
                self.assertEqual(text.count(old), 1)
                text = text.replace(old, ':;')
            script = d / 'watch.sh'; script.write_text(text)
            proc = subprocess.Popen(['/bin/sh', str(script)], env={**os.environ, 'TRACE': str(trace), 'LC_ALL':'C'}, start_new_session=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
            sender = socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM)
            try:
                def lines(): return trace.read_text().splitlines() if trace.exists() else []
                contract.wait_for(lambda: any(x.startswith('start ') for x in lines()), 5, 'detector did not start')
                detector = int(next(x.split()[1] for x in lines() if x.startswith('start ')))
                def parent(pid): return int(Path(f'/proc/{pid}/stat').read_text().split(') ')[1].split()[1])
                supervisor = parent(detector)
                self.assertEqual(parent(supervisor), proc.pid)
                ids = list(map(int, Path(f'/proc/{supervisor}/task/{supervisor}/children').read_text().split()))
                self.assertEqual(len(ids), 2); self.assertIn(detector, ids)
                # This harness is the watcher's direct parent; waitid cannot
                # reserve either grandchild's PID as an owned direct child.
                for pid in [supervisor, *ids]:
                    with self.assertRaises(ChildProcessError):
                        os.waitid(os.P_PID, pid, os.WEXITED | os.WNOHANG | os.WNOWAIT)
                def ready():
                    s = socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM)
                    try: s.connect(str(self.mic / 'kws.k3')); return True
                    except (FileNotFoundError, ConnectionRefusedError): return False
                    finally: s.close()
                contract.wait_for(ready, 4, 'reader not ready')
                for seq in range(2): sender.sendto(contract.packet(contract.GEN_A, seq, 111), str(self.mic / 'kws.k3'))
                contract.wait_for(lambda: any(x.startswith('block ') for x in lines()), 4, 'no real PCM block')
                if mode == 'stop': os.kill(supervisor, signal.SIGSTOP)
                if mode == 'death': os.kill(supervisor, signal.SIGKILL)
                time.sleep(1.2)
                states = {}
                for pid in ids:
                    try:
                        stat = Path(f'/proc/{pid}/stat').read_text().split(') ')[1].split()
                        states[pid] = {'state': stat[0], 'parent': int(stat[1])}
                    except FileNotFoundError:
                        states[pid] = None
                self.assertIsNotNone(proc.poll(), f'{mode}: watcher still running; supervisor={supervisor}; child states={states}')
                for pid in ids: self.assertIsNone(states[pid], f'{mode}: child {pid} survived: {states}')
            finally:
                sender.close()
                try: os.killpg(proc.pid, signal.SIGKILL)
                except ProcessLookupError: pass
                proc.communicate(timeout=4)
                (self.mic / 'kws.k3').unlink(missing_ok=True)

if __name__ == '__main__': unittest.main(verbosity=2)

"""Isolated Linux experiment: whole watcher and real framed pipeline, no device."""
import hashlib, os, signal, socket, subprocess, tempfile, time, unittest
from pathlib import Path
import test_kws_framed_contract_red as contract
KwsContract, WATCHER, ROOT = contract.KwsContract, contract.WATCHER, contract.ROOT
packet, GEN_A, wait_for = contract.packet, contract.GEN_A, contract.wait_for
# unittest's default discovery must not run the imported contract's expected REDs.
del KwsContract

SOURCE = ROOT / 'tests/kws_external_owner_experiment.c'

class ExternalOwner(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        contract.KwsContract.setUpClass.__func__(cls)
        cls.owner = cls.root / 'external-owner'
        if not SOURCE.exists():
            raise AssertionError('external owner experiment not implemented')
        cls.cc('-std=c99', '-Wall', '-Wextra', '-Werror', '-O2', SOURCE, '-o', cls.owner)
    cc = classmethod(contract.KwsContract.cc.__func__)
    @classmethod
    def tearDownClass(cls): cls.tmp.cleanup()

    def test_nonchild_identity_is_never_signalled(self):
        harness = self.root / 'identity.c'
        harness.write_text('#define main experiment_main\n#include "' + str(SOURCE) + '"\n#undef main\nint main(int argc, char **argv) { if (argc != 2) return 2; return signal_child((pid_t)strtol(argv[1], 0, 10)) != 0; }\n')
        binary = self.root / 'identity'
        self.cc('-std=c99', '-Wall', '-Wextra', '-Werror', str(harness), '-o', binary)
        sentinel = subprocess.Popen(['/bin/sleep', '30'])
        try:
            subprocess.run([str(binary), str(sentinel.pid)], check=True, timeout=3)
            self.assertIsNone(sentinel.poll(), 'unrelated process was signalled')
        finally:
            sentinel.terminate(); sentinel.wait(timeout=3)

    def test_supervisor_sigkill_reaps_orphaned_real_pipeline(self):
        with tempfile.TemporaryDirectory(prefix='owner-', dir=self.root) as name:
            d = Path(name); data = d / 'data'; (data / 'models').mkdir(parents=True)
            model = b'fixture model'; (data / 'models/小智小智.lwt').write_bytes(model)
            (data / 'wakeword.conf').write_text('word=小智小智|enabled=1|feature=fixture:1|model_sha256=' + hashlib.sha256(model).hexdigest() + '\n')
            trace = d / 'trace'
            text = WATCHER.read_text().replace('/usr/lib/lx06/wakeword/wakeword_template', str(self.detector)).replace('/usr/lib/lx06/wakeword/kws-supervisor', str(self.supervisor)).replace('/usr/lib/lx06/xiaoai/processed-mic-read', str(self.reader)).replace('/data/wakeword', str(data)).replace('/tmp/', str(d) + '/')
            script = d / 'watch.sh'; script.write_text(text)
            proc = subprocess.Popen([str(self.owner), str(script)], env={**os.environ, 'TRACE': str(trace), 'LC_ALL': 'C'}, start_new_session=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
            sender = socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM)
            try:
                def lines(): return trace.read_text().splitlines() if trace.exists() else []
                wait_for(lambda: any(s.startswith('start ') for s in lines()), message='detector not started')
                detector = int(next(s.split()[1] for s in lines() if s.startswith('start ')))
                def parent(pid): return int(Path(f'/proc/{pid}/stat').read_text().split(') ')[1].split()[1])
                supervisor = parent(detector); watcher = parent(supervisor)
                self.assertEqual(parent(watcher), proc.pid)
                children = [int(s) for s in Path(f'/proc/{supervisor}/task/{supervisor}/children').read_text().split()]
                self.assertEqual(len(children), 2); self.assertIn(detector, children)
                def reader_ready():
                    probe = socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM)
                    try:
                        probe.connect(str(self.mic / 'kws.k3')); return True
                    except (FileNotFoundError, ConnectionRefusedError): return False
                    finally: probe.close()
                wait_for(reader_ready, message='reader datagram endpoint not ready')
                # Open the stable supervisor handle while its observed parent chain
                # still belongs to this test; it cannot later retarget a new PID.
                fd = os.pidfd_open(supervisor)
                try:
                    self.assertEqual(parent(detector), supervisor)
                    self.assertEqual(parent(supervisor), watcher)
                    sender.sendto(packet(GEN_A, 0, 111), str(self.mic / 'kws.k3'))
                    sender.sendto(packet(GEN_A, 1, 112), str(self.mic / 'kws.k3'))
                    wait_for(lambda: any(s.endswith(' 111 112') and s.startswith('block ') for s in lines()), message='real pipeline did not transfer PCM')
                    signal.pidfd_send_signal(fd, signal.SIGKILL)
                finally: os.close(fd)
                self.assertNotEqual(proc.wait(timeout=5), 0, 'pipeline failure must fail closed')
                for pid in [watcher, supervisor, *children]:
                    self.assertFalse(Path(f'/proc/{pid}').exists(), f'owned process {pid} survived or was not reaped')
            finally:
                sender.close()
                if proc.poll() is None:
                    os.killpg(proc.pid, signal.SIGKILL)
                    proc.wait(timeout=4)
                proc.communicate(timeout=4)

if __name__ == '__main__': unittest.main(verbosity=2)

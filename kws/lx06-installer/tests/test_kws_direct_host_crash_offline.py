"""Test-only direct-owner faults against relocated reader and real read_block.

Run only in a private PID/mount/network namespace on a private tmpfs.
"""
import ctypes, os, signal, socket, subprocess, time, unittest
from pathlib import Path
import test_kws_direct_parent_experiment as base
from test_kws_framed_contract_red import packet, GEN_A, wait_for

class DirectHostCrash(base.DirectParent):
    def test_reader_death(self): self.run_case('ready', 'kill_reader')
    def test_detector_death(self): self.run_case('ready', 'kill_detector')

    def test_missing_helper_fails_closed(self):
        p = subprocess.Popen([str(self.owner), '700', str(self.root / 'missing-helper'), '--', str(self.reader), '--name', 'kws', '--kws-framed', '--', str(self.detector), 'detect'], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, env={**os.environ, 'TRACE':str(self.root / 'missing-trace')}, start_new_session=True)
        try:
            self.assertEqual(p.wait(timeout=4), 1)
            # A vanished parent alone does not prove its children were reaped.
            # This test owns a fresh session inside its private PID namespace.
            with self.assertRaises(ProcessLookupError):
                os.killpg(p.pid, 0)
        finally:
            if p.poll() is None: os.killpg(p.pid, signal.SIGKILL)
            p.communicate(timeout=4)

    def test_host_sigkill_closes_control_and_reaps_real_pipeline(self):
        self.assertEqual(ctypes.CDLL(None, use_errno=True).prctl(36, 1, 0, 0, 0), 0)
        trace = self.root / 'host-detector-trace'; trace.unlink(missing_ok=True)
        monitor_trace = self.root / 'supervisor'; monitor_trace.unlink(missing_ok=True)
        sockpath = self.mic / 'kws.k3'; sockpath.unlink(missing_ok=True)
        r, w = os.pipe()
        host = os.fork()
        if host == 0:
            try:
                os.close(r); os.setsid()
                p = subprocess.Popen([str(self.owner), '700', str(self.monitor), 'ready', '--', str(self.reader), '--name', 'kws', '--kws-framed', '--', str(self.detector), 'detect'], stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, env={**os.environ, 'OWNER_TRACE':str(self.root), 'TRACE':str(trace)})
                os.write(w, (str(p.pid)+'\n').encode()); os.close(w)
                while True: signal.pause()
            finally: os._exit(2)
        os.close(w)
        owner = int(os.read(r, 64)); os.close(r)
        sender = socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM)
        kids = []
        try:
            def children():
                try: return [int(x) for x in Path(f'/proc/{owner}/task/{owner}/children').read_text().split()]
                except FileNotFoundError: return []
            wait_for(lambda: len(children()) == 3 and monitor_trace.exists() and trace.exists() and sockpath.exists(), 4, 'pipeline did not start')
            kids = children()
            sender.sendto(packet(GEN_A, 0, 111), str(sockpath)); sender.sendto(packet(GEN_A, 1, 112), str(sockpath))
            wait_for(lambda: 'block ' in trace.read_text(), 4, 'no PCM block')
            os.kill(host, signal.SIGKILL); os.waitpid(host, 0); host = -1
            def owner_exited():
                try: return os.waitpid(owner, os.WNOHANG)
                except ChildProcessError: return (0, 0)
            result = wait_for(lambda: (x if (x := owner_exited())[0] else None), 4, 'owner did not exit after host crash')
            self.assertEqual(os.waitstatus_to_exitcode(result[1]), 0)
            for pid in kids: self.assertFalse(Path(f'/proc/{pid}').exists(), f'child {pid} survived host crash')
        finally:
            sender.close()
            if host > 0:
                try: os.kill(host, signal.SIGKILL); os.waitpid(host, 0)
                except ProcessLookupError: pass
            try: os.killpg(owner, signal.SIGKILL)
            except ProcessLookupError: pass
            sockpath.unlink(missing_ok=True)

if __name__ == '__main__': unittest.main(verbosity=2)

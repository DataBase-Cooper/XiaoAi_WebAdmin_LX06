"""Read existing keeper status through actual seqpacket RPC + original sessions.

Synthetic replies in private TMP; never launch keeper daemon or user programs.
"""
import ctypes as C
import fcntl
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import shutil
import socket
import subprocess
import tempfile
import threading
import time
import unittest

ROOT = Path(__file__).resolve().parents[5]
DRAFT = ROOT / 'docs/plan/parallel-evidence/a/settings-draft'
K = ROOT / 'kws/lx06-installer'


class Job(C.Structure):
    _fields_ = [('pid', C.c_int64), ('start_ticks', C.c_uint64), ('rss_kb', C.c_uint64),
                ('uid', C.c_uint32), ('members', C.c_uint32), ('name', C.c_char * 65)]


class Reply(C.Structure):
    _fields_ = [('magic', C.c_uint32), ('error', C.c_int32), ('pid', C.c_int64),
                ('start_ticks', C.c_uint64), ('rss_kb', C.c_uint64), ('budget_kb', C.c_uint64),
                ('safe_mode', C.c_uint32), ('jobs', C.c_uint32), ('reason', C.c_char * 160),
                ('job', Job * 8)]


class Request(C.Structure):
    _fields_ = [('magic', C.c_uint32), ('action', C.c_uint32), ('flags', C.c_uint32),
                ('argc', C.c_uint32), ('timeout_sec', C.c_uint32), ('reserved', C.c_uint32),
                ('name', C.c_char * 65), ('argv', (C.c_char * 512) * 16)]


def reply(**fields):
    r = Reply(magic=0x4c4b3031, jobs=1, rss_kb=1234, budget_kb=32768,
              reason=b'synthetic_private_diagnostic')
    r.job[0] = Job(pid=0, uid=61000, members=0, name=b'demo')
    for key, value in fields.items(): setattr(r, key, value)
    return bytes(r)


class Peer:
    """Test peer, not another client or daemon implementation."""
    def __init__(self, path, payload=None, count=1, before_reply=None, delay=0,
                 expected=None, allow_empty=False, allow_disconnect=False):
        self.path, self.payload, self.count = path, reply() if payload is None else payload, count
        self.before_reply, self.delay = before_reply, delay
        self.expected = bytes(Request(magic=0x4c4b3031, action=3)) if expected is None else expected
        self.allow_empty = allow_empty
        self.allow_disconnect = allow_disconnect
        self.calls = 0;self.errors = [];self.stop = threading.Event()

    def __enter__(self):
        if self.path.exists(): self.path.unlink()
        self.server = socket.socket(socket.AF_UNIX, socket.SOCK_SEQPACKET)
        self.server.bind(str(self.path));self.server.listen(8);self.server.settimeout(.05)
        def run():
            try:
                while not self.stop.is_set() and self.calls < self.count:
                    try: connection, _ = self.server.accept()
                    except socket.timeout: continue
                    with connection:
                        connection.settimeout(2)
                        raw = connection.recv(16384)
                        if not raw and self.allow_empty: continue
                        if raw != self.expected: raise AssertionError('unexpected or malformed request')
                        self.calls += 1
                        if self.before_reply: self.before_reply()
                        if self.delay: self.stop.wait(self.delay)
                        try: connection.send(self.payload)
                        except (BrokenPipeError, ConnectionResetError):
                            if not self.delay and not self.allow_disconnect: raise
            except BaseException as error: self.errors.append(error)
        self.thread = threading.Thread(target=run);self.thread.start();return self

    def __exit__(self, *args):
        self.stop.set();self.thread.join(3);self.server.close();self.path.unlink(missing_ok=True)
        if self.thread.is_alive(): raise AssertionError('test peer leaked')
        if self.errors: raise self.errors[0]


class KeeperReadback(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory(prefix='lx06-keeper-read-', dir='/tmp')
        cls.addClassCleanup(cls.tmp.cleanup);cls.work = Path(cls.tmp.name)
        cls.socket = cls.work / 'keeper.sock';cls.sessions = cls.work / 'sessions'
        spec = importlib.util.spec_from_file_location('keeper_read_extract', DRAFT / 'extract-keeper-readback.py')
        cls.extractor = importlib.util.module_from_spec(spec);spec.loader.exec_module(cls.extractor)
        cls.header = cls.work / 'original-readers.h'
        cls.pins = cls.extractor.extract(K / 'hooks/webd/webd.c', cls.header)
        cls.wrapper = cls.work / 'readback.c'
        cls.wrapper.write_text('#define _GNU_SOURCE\n#include <stdio.h>\n#include <stdlib.h>\n'
            '#define LK_SOCKET "' + str(cls.socket) + '"\n#define SESSFILE "' + str(cls.sessions) + '"\n'
            '#include "keeper_client.h"\n#include "ctl-request.h"\n#include "original-readers.h"\n'
            '#include "ctl-web-session.inc"\n#include "ctl-keeper-readback.inc"\n#include "test-keeper-readback.c"\n')
        cls.command = ['gcc', '-std=c11', '-O2', '-Wall', '-Wextra', '-Werror', '-Wno-unused-function',
                       '-DLX06_SETTINGS_DRAFT_FIXTURE', '-I' + str(DRAFT), '-I' + str(K / 'hooks/robust'),
                       str(cls.wrapper), str(DRAFT / 'ctl-request.c')]
        cls.library = cls.work / 'read.so';cls.runners = []
        for target, flags in ((cls.library, ['-shared', '-fPIC']),
                (cls.work / 'read-normal', ['-DKEEPER_READBACK_MAIN']),
                (cls.work / 'read-sanitized', ['-DKEEPER_READBACK_MAIN', '-O1', '-g',
                 '-fsanitize=address,undefined', '-fno-omit-frame-pointer', '-fno-pie', '-no-pie'])):
            result = subprocess.run([*cls.command, *flags, '-o', str(target)], capture_output=True, text=True)
            if result.returncode: raise AssertionError(result.stderr)
            if target != cls.library: cls.runners.append(target)
        cls.lib = C.CDLL(str(cls.library))
        cls.lib.kr_read.argtypes = [C.c_int, C.c_char_p, C.c_char_p, C.c_int, C.c_int, C.c_void_p]
        cls.lib.kr_value.argtypes = [C.c_int]

    def setUp(self):
        self.sessions.write_text('offline-session-a\n')
        self.client, self.server = socket.socketpair()
        self.addCleanup(self.client.close);self.addCleanup(self.server.close)

    def read(self, mode=0, stage=0, name=b'demo', cookie=b'webd=offline-session-a', rc=0):
        out = C.create_string_buffer(2049)
        self.assertEqual(self.lib.kr_read(self.server.fileno(), cookie, name, mode, stage, out), rc)
        self.assertEqual(tuple(self.lib.kr_value(i) for i in (2, 3, 6)), (1, 1, 0))
        if rc:
            self.assertEqual(self.lib.kr_value(4), 1);self.assertEqual(out.raw, b'x' * 2049);return None
        self.assertNotIn(b'synthetic_private', out.value)
        return json.loads(out.value)

    def test_original_status_rpc_is_only_action_and_zero_member_job_remains_present(self):
        with Peer(self.socket) as peer: result = self.read()
        self.assertEqual(peer.calls, 1)
        self.assertEqual(result, dict(fixture_only=True, available=True, safe=False, jobs=1,
            target_present=True, members=0, rss_kb=1234, budget_kb=32768))
        self.assertEqual(self.lib.kr_value(0), 2)

    def test_nonmatching_target_is_only_absent_from_snapshot(self):
        for target in (b'dem', b'demo.sh', b'Demo', b'other'):
            with self.subTest(target=target), Peer(self.socket):
                self.assertFalse(self.read(name=target)['target_present'])

    def test_fresh_failure_does_not_publish_last_successful_cache(self):
        with Peer(self.socket, reply(safe_mode=1)): self.assertTrue(self.read()['safe'])
        result = self.read()
        self.assertFalse(result['available'])
        for key in ('safe', 'jobs', 'target_present', 'members', 'rss_kb', 'budget_kb'):
            self.assertEqual(result[key], 0)

    def test_force_read_does_not_reuse_250ms_cache(self):
        with Peer(self.socket, count=2) as peer:
            self.read();self.read()
        self.assertEqual(peer.calls, 2)

    def test_original_rpc_rejects_short_long_magic_jobcount_and_error_replies(self):
        for payload in (b'', reply()[:-1], reply() + b'x', reply(magic=0), reply(jobs=9),
                        reply(error=13), reply(error=-1)):
            with self.subTest(size=len(payload)), Peer(self.socket, payload):
                self.assertFalse(self.read()['available'])

    def test_each_existing_session_cancel_deadline_dependency_boundary_refuses(self):
        for mode in range(1, 5):
            for stage in (1, 2):
                with self.subTest(mode=mode, stage=stage), Peer(self.socket) as peer:
                    self.sessions.write_text('offline-session-a\n');self.read(mode, stage, rc=-4)
                self.assertEqual(peer.calls, stage - 1)
                self.assertEqual(self.lib.kr_value(1), {1:5, 2:1, 3:2, 4:5}[mode])

    def test_revoke_original_session_during_rpc_never_publishes_reply(self):
        def revoke(): self.sessions.write_text('offline-session-b\n')
        with Peer(self.socket, before_reply=revoke): self.read(rc=-4)
        self.assertEqual(self.lib.kr_value(1), 5)

    def test_http_connection_close_during_original_rpc_discards_public_snapshot(self):
        with Peer(self.socket, before_reply=self.client.close): self.read(rc=-4)
        self.assertEqual(self.lib.kr_value(1), 1)

    def test_read_keeps_http_descriptor_flags_and_does_not_consume_request_bytes(self):
        self.client.sendall(b'still-owned-by-original-http')
        before = fcntl.fcntl(self.server.fileno(), fcntl.F_GETFL)
        with Peer(self.socket): self.read()
        self.assertEqual(fcntl.fcntl(self.server.fileno(), fcntl.F_GETFL), before)
        self.assertEqual(self.server.recv(64), b'still-owned-by-original-http')

    def test_recursive_read_refuses_without_second_rpc_and_local_snapshot_is_stable(self):
        for mode in (5, 6, 7):
            for stage in (1, 2):
                with self.subTest(mode=mode, stage=stage), Peer(self.socket) as peer:
                    result = self.read(mode, stage)
                self.assertEqual(peer.calls, 1);self.assertEqual(result['jobs'], 1)
                self.assertTrue(result['target_present'])
                if mode == 5: self.assertEqual(self.lib.kr_value(5), 1)

    def test_missing_session_or_unsafe_target_performs_no_rpc(self):
        for cookie in (None, b'other=x', b'webd=offline-session-b'):
            with Peer(self.socket) as peer: self.read(cookie=cookie, rc=-4)
            self.assertEqual(peer.calls, 0)
        for name in (b'', b'../demo', b'a b', b'.demo'):
            with Peer(self.socket) as peer: self.read(name=name, rc=-1)
            self.assertEqual(peer.calls, 0)

    def test_half_close_allows_read_and_full_close_rejects_without_rpc(self):
        self.client.shutdown(socket.SHUT_WR)
        with Peer(self.socket): self.read()
        self.client.close()
        with Peer(self.socket) as peer: self.read(rc=-4)
        self.assertEqual(peer.calls, 0)

    def test_existing_rpc_timeout_remains_unknown_and_does_not_leak_fd(self):
        before = len(os.listdir('/proc/self/fd'));started = time.monotonic()
        with Peer(self.socket, delay=.7): self.assertFalse(self.read()['available'])
        self.assertGreaterEqual(time.monotonic() - started, .45)
        self.assertEqual(len(os.listdir('/proc/self/fd')), before)

    def test_pinned_extraction_rejects_drift_existing_outputs_and_macro_absence(self):
        with self.assertRaisesRegex(ValueError, 'new private'): self.extractor.extract(K / 'hooks/webd/webd.c', self.header)
        changed = self.work / 'drift.c';changed.write_bytes((K / 'hooks/webd/webd.c').read_bytes() + b'\n')
        with self.assertRaisesRegex(ValueError, 'drift'): self.extractor.extract(changed, self.work / 'no.h')
        original = self.header.read_text()
        for key, expected in self.pins.items():
            if key == 'keeper_status_reader':
                body = original[original.index('static struct lk_reply keeper_cached;'):].rstrip('\n')
            else: body = self.extractor.audit.function(original, key)
            self.assertEqual(hashlib.sha256(body.encode()).hexdigest(), expected)
        p = subprocess.run(['gcc', '-x', 'c', '-fsyntax-only', '-I' + str(DRAFT), '-'],
            input='#include "ctl-keeper-readback.inc"\n', capture_output=True, text=True)
        self.assertNotEqual(p.returncode, 0);self.assertIn('fixture-only', p.stderr)

    def test_normal_and_sanitized_lifecycle_against_actual_status_socket(self):
        for runner in self.runners:
            with Peer(self.socket, count=220) as peer:
                env = dict(os.environ, ASAN_OPTIONS='detect_leaks=1:halt_on_error=1', UBSAN_OPTIONS='halt_on_error=1')
                p = subprocess.run([str(runner)], capture_output=True, text=True, env=env, timeout=30)
            self.assertEqual(p.returncode, 0, p.stderr);self.assertEqual(p.stderr, '')
            self.assertIn('300 guarded reads', p.stdout);self.assertEqual(peer.calls, 220)

    def test_actual_native_snapshot_consumed_by_both_shared_result_views(self):
        snapshots = []
        for payload in (reply(), reply(safe_mode=1), reply(jobs=0), b'bad'):
            with Peer(self.socket, payload): snapshots.append(self.read())
        script = K / 'tests/parallel/a/keeper_readback_native.cjs'
        node = shutil.which('node') or shutil.which('node.exe');self.assertIsNotNone(node)
        if node.endswith('.exe'): script = subprocess.check_output(['wslpath', '-w', str(script)], text=True).strip()
        p = subprocess.run([node, str(script)], input=json.dumps(snapshots), capture_output=True, encoding='utf-8', timeout=30)
        self.assertEqual(p.returncode, 0, p.stderr);self.assertEqual(p.stderr, '')
        self.assertIn('native keeper snapshots consumed by both views', p.stdout)


if __name__ == '__main__': unittest.main()

"""Guarded reads of the existing native owner, ORIGINAL sessions and C -> JS.

Only private TMP synthetic scripts/settings/sockets; never run an uploaded body.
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
import sys
import unittest

import test_ctl_helper_draft as helper

sys.path.insert(0, str(helper.ROOT / 'kws/lx06-installer/scripts/bridge-generator'))
import owner_transaction_draft as owner
from settings_draft import Invalid

DRAFT = helper.DRAFT
Event = C.CFUNCTYPE(None, C.c_int)


class SettingsReadback(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        helper.CtlHelper.setUpClass()
        cls.addClassCleanup(helper.CtlHelper.tearDownClass)
        cls.hcls = helper.CtlHelper
        cls.work = cls.hcls.work
        cls.sessions = cls.work / 'sessions'
        spec = importlib.util.spec_from_file_location('readback_extract', DRAFT / 'extract-web-uninstall-http.py')
        extractor = importlib.util.module_from_spec(spec);spec.loader.exec_module(extractor)
        header = cls.work / 'original-http.h'
        cls.pins = extractor.extract(helper.ROOT / 'kws/lx06-installer/hooks/webd/webd.c', header, cls.sessions)
        original = header.read_text();bodies = []
        for name in ('sess_token_from_cookie', 'sess_ok'):
            start = original.index('static int ' + name + '(')
            body = original[start:original.index('\n}', start) + 2]
            assert hashlib.sha256(body.encode()).hexdigest() == cls.pins[name]
            bodies.append(body)
        cls.wrapper = cls.work / 'readback-wrapper.c'
        cls.wrapper.write_text('#define main ctl_original_fixture_main\n#include "script-settings.c"\n'
            '#undef main\n#include "ctl-owner.inc"\n#include "ctl-request.h"\n'
            '#define SESSFILE "' + str(cls.sessions) + '"\n' + '\n'.join(bodies) +
            '\n#include "ctl-web-session.inc"\n#include "test-settings-readback.c"\n')
        cls.command = [*cls.hcls.flags, str(cls.wrapper), *cls.hcls.sources[1:], str(DRAFT / 'ctl-request.c')]
        cls.library = cls.work / 'readback.so';cls.runners = []
        for target, flags in ((cls.library, ['-shared', '-fPIC']),
                (cls.work / 'readback-runner', ['-DSETTINGS_READBACK_MAIN']),
                (cls.work / 'readback-sanitized', ['-DSETTINGS_READBACK_MAIN', '-O1', '-g',
                 '-fsanitize=address,undefined', '-fno-omit-frame-pointer', '-fno-pie', '-no-pie'])):
            result = subprocess.run([*cls.command, *flags, '-o', str(target)], capture_output=True, text=True)
            if result.returncode: raise AssertionError(result.stderr)
            if target != cls.library: cls.runners.append(target)
        cls.lib = C.CDLL(str(cls.library))
        cls.lib.rb_read.argtypes = [C.c_int, C.c_int, C.c_char_p, C.c_char_p, C.c_int, C.c_char_p,
                                    C.c_int, C.c_int, C.c_int, C.c_void_p]
        cls.lib.rb_value.argtypes = [C.c_int];cls.lib.rb_value.restype = C.c_int
        cls.lib.rb_set_event.argtypes = [Event];cls.lib.rb_set_event.restype = None

    def setUp(self):
        self.lib.rb_set_event(Event())
        self.addCleanup(self.lib.rb_set_event, Event())
        self.h = self.hcls('test_show_missing_store_has_no_write_or_defaults_persisted')
        self.h._testMethodName = self._testMethodName;self.h.setUp()
        self.scripts = self.work / ('scripts-' + hashlib.sha256(self.id().encode()).hexdigest()[:12])
        self.scripts.mkdir(mode=0o700)
        target = self.scripts / self.h.script.name;self.h.script.rename(target);self.h.script = target
        self.parent = os.open(self.work, os.O_RDONLY | os.O_DIRECTORY)
        self.dir = os.open(self.scripts.name, os.O_RDONLY | os.O_DIRECTORY, dir_fd=self.parent)
        self.addCleanup(os.close, self.parent);self.addCleanup(os.close, self.dir)
        self.client, self.server = socket.socketpair()
        self.addCleanup(self.client.close);self.addCleanup(self.server.close)
        self.sessions.write_text('offline-session-a\n')
        self.callback = None

    def event(self, callback):
        self.callback = Event(callback);self.lib.rb_set_event(self.callback)

    def read(self, mode=0, stage=0, rooted=False, cookie=b'webd=offline-session-a', rc=0):
        out = C.create_string_buffer(8193)
        actual = self.lib.rb_read(self.dir, self.parent, self.scripts.name.encode(), self.h.script.name.encode(),
                                  self.server.fileno(), cookie, mode, stage, int(rooted), out)
        self.assertEqual(actual, rc)
        self.assertEqual((self.lib.rb_value(3), self.lib.rb_value(4)), (1, 1))
        if rc:
            self.assertEqual(self.lib.rb_value(5), 1);self.assertEqual(out.raw, b'x' * 8193)
            return None
        self.assertNotIn(b'fixture_opaque', out.value)
        return json.loads(out.value)

    def test_native_read_uses_original_effective_view_without_record_writes(self):
        self.h.invoke('save', dict(action='save', values=dict(model='user', opaque='fixture_opaque_value')))
        self.h.save({'LX06-DEMO-CTL': '用户说法 => stop', 'LX06-DEMO-CTL-TIMEOUT': 'end'})
        before = self.h.path.read_bytes(), self.h.path.stat().st_ino, self.h.script.read_bytes()
        for rooted in (False, True):
            self.assertEqual(self.read(rooted=rooted), self.h.invoke('ctl-show'))
            self.assertEqual(self.lib.rb_value(0), 3)
        self.assertEqual((self.h.path.read_bytes(), self.h.path.stat().st_ino, self.h.script.read_bytes()), before)
        self.assertEqual(list(self.h.store.glob('.*.new')), [])

    def test_original_session_revocation_at_each_read_boundary_never_publishes(self):
        for rooted in (False, True):
            for stage in (1, 2, 3):
                with self.subTest(rooted=rooted, stage=stage):
                    self.sessions.write_text('offline-session-a\n')
                    self.read(1, stage, rooted, rc=-4)
                    self.assertEqual((self.lib.rb_value(0), self.lib.rb_value(2)), (stage, 5))
                    self.assertFalse(self.h.path.exists())

    def test_cancel_deadline_and_original_dependency_refuse_at_each_boundary(self):
        for mode, reason in ((2, 1), (3, 2), (4, 5)):
            for stage in (1, 2, 3):
                with self.subTest(mode=mode, stage=stage):
                    flags = fcntl.fcntl(self.server.fileno(), fcntl.F_GETFL)
                    self.read(mode, stage, rc=-4)
                    self.assertEqual((self.lib.rb_value(0), self.lib.rb_value(2)), (stage, reason))
                    self.assertEqual(fcntl.fcntl(self.server.fileno(), fcntl.F_GETFL), flags)

    def test_half_close_is_allowed_and_full_peer_close_refuses_before_owner_read(self):
        self.client.shutdown(socket.SHUT_WR);self.read()
        self.client.close();self.read(rc=-4)
        self.assertEqual((self.lib.rb_value(0), self.lib.rb_value(2)), (0, 1))

    def test_final_gate_same_bytes_reupload_invalidates_snapshot(self):
        def change(stage):
            if stage == 3:
                replacement = self.scripts / 'replacement'
                replacement.write_bytes(self.h.script.read_bytes());replacement.chmod(0o600)
                replacement.replace(self.h.script)
        self.event(change);self.read(rc=-2)
        self.assertFalse(self.h.path.exists())

    def test_final_gate_record_change_is_preserved_and_never_reported_as_old_view(self):
        for at in (2, 3):
            external = json.dumps({'model': 'external owner ' + str(at)}).encode()
            self.event(lambda stage: self.h.record(external) if stage == at else None)
            self.read(rc=-2);self.assertEqual(self.h.path.read_bytes(), external)

    def test_final_gate_lock_replacement_refuses_and_preserves_foreign_lock(self):
        lock = self.h.store / '.lock';retired = self.h.store / '.lock.readback-retired'
        def change(stage):
            if stage == 3:
                lock.rename(retired);lock.touch(mode=0o600)
        self.event(change)
        try:
            self.read(rc=-1);self.assertNotEqual(lock.stat().st_ino, retired.stat().st_ino)
        finally:
            if retired.exists(): lock.unlink();retired.rename(lock)

    def test_final_gate_directory_replacement_invalidates_rooted_snapshot(self):
        retired = self.scripts.with_name(self.scripts.name + '-retired')
        def change(stage):
            if stage == 3:
                self.scripts.rename(retired);self.scripts.mkdir(mode=0o700)
        self.event(change)
        try: self.read(rooted=True, rc=-2)
        finally:
            if retired.exists(): self.scripts.rmdir();retired.rename(self.scripts)

    def test_existing_lock_is_held_during_capture_and_final_dependency(self):
        stages, errors = [], []
        def check(stage):
            if stage == 1: return
            try:
                with (self.h.store / '.lock').open('rb') as lock:
                    with self.assertRaises(BlockingIOError): fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
                self.h.save({'LX06-DEMO-CTL': '竞争 => stop'}, rc=2)
                stages.append(stage)
            except BaseException as error: errors.append(str(error))
        self.event(check);self.read();self.assertEqual(errors, []);self.assertEqual(stages, [2, 3])
        self.h.save({'LX06-DEMO-CTL': '后来 => stop'})

    def test_explicit_fresh_read_after_revocation_uses_new_values(self):
        self.read(1, 3, rc=-4)
        self.sessions.write_text('offline-session-a\n');self.h.save({'LX06-DEMO-CTL-TIMEOUT': 'end'})
        self.assertEqual(self.h.app(self.read())['timeout'], 'end')

    def test_initial_request_refusal_does_not_create_original_lock(self):
        lock = self.h.store / '.lock'
        if lock.exists(): lock.unlink()
        self.read(4, 1, rc=-4);self.assertFalse(lock.exists());self.assertFalse(self.h.path.exists())
        self.read();self.assertTrue(lock.exists());self.assertFalse(self.h.path.exists())

    def test_missing_original_session_or_missing_script_never_claims_absence(self):
        for cookie in (None, b'other=x', b'webd=offline-session-b'):
            self.read(cookie=cookie, rc=-4);self.assertEqual(self.lib.rb_value(0), 0)
        self.h.script.unlink();self.read(rc=-1)

    def test_python_guarded_load_keeps_prior_revision_on_refusal_and_checks_reentry(self):
        session = owner.NativeTransaction(self.library, self.scripts, self.h.script.name)
        self.addCleanup(session.close)
        old = session.load();revision = session.revision.value
        for value in (False, 1, None):
            with self.assertRaisesRegex(Invalid, 'owner_gate_refused'): session.load(gate=lambda: value)
            self.assertEqual(session.revision.value, revision)
        def reenter():
            with self.assertRaisesRegex(Invalid, 'unavailable'): session.load()
            with self.assertRaisesRegex(Invalid, 'unavailable'): session.close()
            return True
        self.assertEqual(session.load(gate=reenter), old)
        def failing(): raise ValueError('synthetic_private_exception')
        with self.assertRaisesRegex(Invalid, '^owner_gate_refused$'): session.load(gate=failing)
        with self.assertRaisesRegex(Invalid, 'owner_read_gate'): session.load(gate=1)

    def test_python_rooted_guarded_read_uses_same_public_projection(self):
        session = owner.NativeTransaction(self.library, self.scripts, self.h.script.name)
        self.addCleanup(session.close)
        session.lib.ctl_path_root_open.argtypes = [C.c_char_p, C.c_int]
        session.lib.ctl_path_root_open.restype = C.c_void_p
        session.lib.ctl_path_root_release.argtypes = [C.c_void_p]
        session.lib.ctl_path_root_release.restype = None
        root = session.lib.ctl_path_root_open(os.fsencode(self.scripts), session.dir)
        self.assertTrue(root);self.addCleanup(session.lib.ctl_path_root_release, root)
        session._script_root = root
        calls = []
        def gate(): calls.append(True);return True
        self.assertEqual(session.load(gate=gate), self.h.invoke('ctl-show'))
        self.assertEqual(len(calls), 3)
        previous = session.revision.value
        def changing():
            if len(calls) == 5: self.h.script.write_bytes(self.h.script.read_bytes() + b'# changed\n')
            calls.append(True);return True
        with self.assertRaisesRegex(Invalid, 'script_or_dependency_changed'): session.load(gate=changing)
        self.assertEqual(session.revision.value, previous)

    def test_native_normal_and_sanitized_lifecycle_and_fixture_macro(self):
        for runner in self.runners:
            env = dict(os.environ, ASAN_OPTIONS='detect_leaks=1:halt_on_error=1', UBSAN_OPTIONS='halt_on_error=1')
            result = subprocess.run([str(runner), str(self.work), self.scripts.name, self.h.script.name],
                                    capture_output=True, text=True, env=env)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn('520 attempts', result.stdout);self.assertEqual(result.stderr, '')
        result = subprocess.run(['gcc', '-x', 'c', '-fsyntax-only', '-I' + str(DRAFT), '-'],
            input='#include "ctl-owner.inc"\n', capture_output=True, text=True)
        self.assertNotEqual(result.returncode, 0);self.assertIn('fixture-only', result.stderr)

    def test_native_public_readback_to_shared_upload_and_uninstall_views(self):
        self.h.save({'LX06-DEMO-CTL': '不回显 => stop', 'LX06-DEMO-CTL-TIMEOUT': 'end'})
        raw = self.read(rooted=True)
        script = helper.ROOT / 'kws/lx06-installer/tests/parallel/a/settings_readback_native.cjs'
        node = shutil.which('node') or shutil.which('node.exe');self.assertIsNotNone(node)
        if node.endswith('.exe'):
            script = subprocess.check_output(['wslpath', '-w', str(script)], text=True).strip()
        result = subprocess.run([node, str(script)], input=json.dumps(raw, ensure_ascii=False),
                                capture_output=True, encoding='utf-8', timeout=30)
        self.assertEqual(result.returncode, 0, result.stderr);self.assertEqual(result.stderr, '')
        self.assertIn('native readback consumed by both views', result.stdout)


if __name__ == '__main__': unittest.main()

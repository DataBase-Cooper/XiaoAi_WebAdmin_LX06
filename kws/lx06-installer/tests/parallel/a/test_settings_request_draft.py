"""Real settings save/restore + ORIGINAL session/request gates, private TMP.

No listener, device, execution, new caps checker or persistent public fields.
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
import form_codec_draft as form

Event = C.CFUNCTYPE(None, C.c_int)


class SettingsRequest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        helper.CtlHelper.setUpClass()
        cls.addClassCleanup(helper.CtlHelper.tearDownClass)
        cls.hcls = helper.CtlHelper;cls.work = cls.hcls.work
        cls.sessions = cls.work / 'sessions'
        spec = importlib.util.spec_from_file_location('sr_extract', helper.DRAFT / 'extract-web-uninstall-http.py')
        extractor = importlib.util.module_from_spec(spec);spec.loader.exec_module(extractor)
        header = cls.work / 'sr-original-http.h'
        cls.pins = extractor.extract(helper.ROOT / 'kws/lx06-installer/hooks/webd/webd.c', header, cls.sessions)
        original = header.read_text();bodies = []
        for name in ('sess_token_from_cookie', 'sess_ok'):
            start = original.index('static int ' + name + '(')
            body = original[start:original.index('\n}', start) + 2]
            assert hashlib.sha256(body.encode()).hexdigest() == cls.pins[name]
            bodies.append(body)
        wrapper = cls.work / 'settings-request.c'
        wrapper.write_text('#define main ctl_original_fixture_main\n#include "script-settings.c"\n'
            '#undef main\n#include "ctl-owner.inc"\n#include "ctl-request.h"\n'
            '#define SESSFILE "' + str(cls.sessions) + '"\n' + '\n'.join(bodies) +
            '\n#include "ctl-web-session.inc"\n#include "ctl-settings-request.inc"\n'
            '#include "test-settings-request.c"\n')
        cls.command = [*cls.hcls.flags, str(wrapper), *cls.hcls.sources[1:],
                       str(helper.DRAFT / 'ctl-request.c'), '-Wl,--wrap=fsync,--wrap=renameat']
        cls.library = cls.work / 'settings-request.so';cls.runners = []
        for target, flags in ((cls.library, ['-shared', '-fPIC']),
                (cls.work / 'sr-runner', ['-DSETTINGS_REQUEST_MAIN']),
                (cls.work / 'sr-sanitized', ['-DSETTINGS_REQUEST_MAIN', '-O1', '-g',
                 '-fsanitize=address,undefined', '-fno-omit-frame-pointer', '-fno-pie', '-no-pie'])):
            result = subprocess.run([*cls.command, *flags, '-o', str(target)], capture_output=True, text=True)
            if result.returncode: raise AssertionError(result.stderr)
            if target != cls.library: cls.runners.append(target)
        cls.lib = C.CDLL(str(cls.library))
        cls.lib.sr_write.argtypes = [C.c_int, C.c_int, C.c_char_p, C.c_char_p, C.c_void_p,
            C.c_int, C.c_char_p, C.c_char_p, C.c_size_t, C.c_int, C.c_int, C.c_int, C.c_int,
            C.POINTER(C.c_int), C.c_void_p]
        cls.lib.sr_value.argtypes = [C.c_int]
        cls.lib.sr_set_event.argtypes = [Event];cls.lib.sr_set_event.restype = None

    def setUp(self):
        self.lib.sr_set_event(Event());self.addCleanup(self.lib.sr_set_event, Event())
        self.h = self.hcls('test_show_missing_store_has_no_write_or_defaults_persisted')
        self.h._testMethodName = self._testMethodName;self.h.setUp()
        self.scripts = self.work / ('scripts-' + hashlib.sha256(self.id().encode()).hexdigest()[:12])
        self.scripts.mkdir(mode=0o700)
        target = self.scripts / self.h.script.name;self.h.script.rename(target);self.h.script = target
        self.session = owner.NativeTransaction(self.library, self.scripts, self.h.script.name)
        self.addCleanup(self.session.close);self.session.load()
        self.client, self.server = socket.socketpair()
        self.addCleanup(self.client.close);self.addCleanup(self.server.close)
        self.sessions.write_text('offline-session-a\n')
        self.callback = None

    @staticmethod
    def request(value='end', restore=False):
        return dict(version=1, **(dict(keys=['LX06-DEMO-CTL-TIMEOUT']) if restore else
                                  dict(values={'LX06-DEMO-CTL-TIMEOUT': value})))

    def event(self, callback):
        self.callback = Event(callback);self.lib.sr_set_event(self.callback)

    def write(self, mode=0, at=0, fault=0, restore=False, value='end',
              cookie=b'webd=offline-session-a', admission=0, native=0, body=None):
        raw = json.dumps(self.request(value, restore) if body is None else body, ensure_ascii=False).encode()
        out = C.create_string_buffer(8193);status = C.c_int()
        rc = self.lib.sr_write(self.session.dir, self.session.parent, self.session.entry, self.session.name,
            self.session.revision, self.server.fileno(), cookie, raw, len(raw), int(restore), mode, at,
            fault, C.byref(status), out)
        self.assertEqual((rc, status.value), (admission, native))
        self.assertEqual((self.lib.sr_value(6), self.lib.sr_value(7)), (1, 1))
        self.assertEqual(list(self.h.store.glob('.' + self.h.script.name + '.*.new')), [])
        if admission or native:
            self.assertEqual(out.raw, b'x' * 8193);return None
        self.assertNotIn(b'fixture_opaque', out.value)
        return json.loads(out.value)

    def reset(self):
        self.h.path.unlink(missing_ok=True);self.sessions.write_text('offline-session-a\n')

    def test_save_restore_and_noop_use_same_owner_and_preserve_unedited_private_values(self):
        self.h.invoke('save', dict(action='save', values=dict(model='user', opaque='fixture_opaque_value')))
        self.h.save({'LX06-OTHER-CTL': '保留 => run'})
        self.assertEqual(self.h.app(self.write())['timeout'], 'end')
        self.assertEqual([self.lib.sr_value(i) for i in range(5)], [3, 1, 1, 2, 1])
        before = self.h.path.read_bytes(), self.h.path.stat().st_ino
        self.write();self.assertEqual((self.h.path.read_bytes(), self.h.path.stat().st_ino), before)
        self.assertEqual((self.lib.sr_value(3), self.lib.sr_value(4)), (0, 0))
        self.write(restore=True)
        self.assertEqual(json.loads(self.h.stored()[helper.RESERVED]), {'LX06-OTHER-CTL': '保留 => run'})
        self.assertEqual(self.h.stored()['opaque'], 'fixture_opaque_value')

    def test_missing_session_and_initial_gate_rejection_do_not_create_settings_lock(self):
        lock = self.h.store / '.lock'
        for cookie in (None, b'other=x', b'webd=offline-session-b'):
            lock.unlink(missing_ok=True);self.write(cookie=cookie, admission=5, native=987)
            self.assertFalse(lock.exists());self.assertFalse(self.h.path.exists())
        for mode, admission in ((1, 5), (2, 1), (3, 2), (4, 5)):
            self.reset();lock.unlink(missing_ok=True)
            self.write(mode, 1, admission=admission, native=987)
            self.assertFalse(lock.exists());self.assertEqual(self.lib.sr_value(1), 0)

    def test_prestart_cancel_expiry_and_fd_reuse_refuse_without_entering_owner(self):
        for mode, admission in ((2, 1), (3, 2)):
            self.reset();self.write(mode, 100, admission=admission, native=987)
            self.assertEqual(self.lib.sr_value(0), 0);self.assertEqual(self.lib.sr_value(1), 0)
        for at in (100, 101):
            with self.subTest(at=at):
                self.client.close();self.server.close()
                self.client, self.server = socket.socketpair()
                self.addCleanup(self.client.close);self.addCleanup(self.server.close)
                # Keep both ends alive: identity, rather than HUP, must refuse.
                a, b = socket.socketpair()
                try:
                    self.event(lambda point: os.dup2(a.fileno(), self.server.fileno()) if point == at else None)
                    self.write(admission=1 if at == 100 else 0, native=987 if at == 100 else -4)
                    self.assertEqual(self.lib.sr_value(5), 1);self.assertFalse(self.h.path.exists())
                finally:
                    a.close();b.close()

    def test_original_session_cancel_deadline_dependency_reject_each_locked_boundary(self):
        for mode, reason in ((1, 5), (2, 1), (3, 2), (4, 5)):
            for stage in (2, 3):
                for restore in (False, True):
                    with self.subTest(mode=mode, stage=stage, restore=restore):
                        self.reset();self.h.save({'LX06-DEMO-CTL-TIMEOUT': 'resume'})
                        before = self.h.path.read_bytes(), self.h.path.stat().st_ino
                        self.write(mode, stage, restore=restore, native=-4)
                        self.assertEqual((self.h.path.read_bytes(), self.h.path.stat().st_ino), before)
                        self.assertEqual(self.lib.sr_value(5), reason)
                        self.assertEqual(self.lib.sr_value(4), 0)

    def test_original_authentication_after_audit_and_declaration_not_ui_review(self):
        for point in (101, 102):
            for mode in (1, 2, 3, 4):
                self.reset()
                self.write(mode, point, native=-3 if mode == 4 else -4)
                self.assertFalse(self.h.path.exists());self.assertEqual(self.lib.sr_value(4), 0)
        self.sessions.unlink();self.write(admission=5, native=987)

    def test_real_file_fsync_revoke_refuses_but_after_rename_preserves_commit(self):
        for restore in (False, True):
            for mode in (1, 2, 3):
                for point in (201, 202, 203):
                    with self.subTest(mode=mode, point=point, restore=restore):
                        self.reset();self.h.save({'LX06-DEMO-CTL-TIMEOUT': 'resume'})
                        before = self.h.path.read_bytes()
                        self.write(mode, point, restore=restore, native=-4 if point == 201 else 0)
                        if point == 201: self.assertEqual(self.h.path.read_bytes(), before)
                        else:
                            stored = json.loads(self.h.stored().get(helper.RESERVED, '{}'))
                            self.assertEqual(stored, {} if restore else {'LX06-DEMO-CTL-TIMEOUT': 'end'})
                        self.assertEqual(self.lib.sr_value(9), 1)

    def test_directory_sync_uncertainty_survives_late_revocation_without_fabricated_view(self):
        for restore in (False, True):
            for mode in (1, 2, 3):
                self.reset();self.h.save({'LX06-DEMO-CTL-TIMEOUT': 'resume'})
                self.write(mode, 203, fault=2, restore=restore, native=1)
                self.assertEqual(self.lib.sr_value(4), 1)
                visible = self.session.load()
                self.assertEqual('LX06-DEMO-CTL-TIMEOUT' in visible['overridden'], not restore)

    def test_original_io_and_audit_refusals_keep_status_and_untouched_output(self):
        for fault in (1, 3):
            self.reset();self.write(fault=fault, native=-1);self.assertFalse(self.h.path.exists())
        for point in (101, 102):
            self.reset();self.write(4, point, native=-3);self.assertFalse(self.h.path.exists())
        self.write(body=dict(version=1, values={'UNKNOWN': 'value'}), native=-1)

    def test_reentry_scope_retirement_and_recursive_gate_cannot_commit_or_finish_outer_write(self):
        for mode, reason in ((5, 3), (6, 0), (7, 5)):
            for stage in (2, 3):
                self.reset();self.write(mode, stage, native=-4)
                self.assertEqual(self.lib.sr_value(5), reason);self.assertFalse(self.h.path.exists())
        for point in (101, 102):
            self.reset();self.write(8, point)
            self.assertEqual(self.lib.sr_value(10), 1)
            self.assertEqual(self.lib.sr_value(4), 1)

    def test_half_close_pending_bytes_and_socket_flags_preserved_full_close_refused(self):
        self.client.sendall(b'unconsumed')
        before = fcntl.fcntl(self.server.fileno(), fcntl.F_GETFL)
        self.client.shutdown(socket.SHUT_WR);self.write()
        self.assertEqual(fcntl.fcntl(self.server.fileno(), fcntl.F_GETFL), before)
        self.assertEqual(self.server.recv(64), b'unconsumed')
        self.client.close();self.write(admission=1, native=987)

    def test_locked_candidate_cannot_follow_same_bytes_reupload_or_record_replacement(self):
        def replace(point):
            if point == 101:
                replacement = self.scripts / 'replacement'
                replacement.write_bytes(self.h.script.read_bytes());replacement.chmod(0o600)
                replacement.replace(self.h.script)
        self.event(replace);self.write(native=-2);self.assertFalse(self.h.path.exists())
        self.session.load()
        raw = json.dumps({'model': 'external'}).encode()
        self.event(lambda point: self.h.record(raw) if point == 102 else None)
        self.write(native=-2);self.assertEqual(self.h.path.read_bytes(), raw)

    def test_same_native_lock_held_until_final_guard_and_released_before_session_end(self):
        points, errors = [], []
        def inspect(point):
            if point not in (2, 101, 102, 201, 3): return
            try:
                with (self.h.store / '.lock').open('rb') as lock:
                    with self.assertRaises(BlockingIOError): fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
                self.h.save({'LX06-DEMO-CTL-TIMEOUT': 'resume'}, rc=2);points.append(point)
            except BaseException as error: errors.append(str(error))
        self.event(inspect);self.write()
        self.assertEqual(errors, []);self.assertEqual(points, [2, 101, 102, 201, 3])
        self.h.save({'LX06-DEMO-CTL-TIMEOUT': 'resume'})

    def test_native_repeated_and_sanitized_requests_release_all_resources(self):
        for runner in self.runners:
            self.h.path.unlink(missing_ok=True)
            result = subprocess.run([str(runner), str(self.work), self.scripts.name, self.h.script.name],
                capture_output=True, text=True, timeout=40, env=dict(os.environ,
                ASAN_OPTIONS='detect_leaks=1:halt_on_error=1', UBSAN_OPTIONS='halt_on_error=1'))
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(result.stdout, 'settings requests: 240 attempts, fd stable, sessions erased\n')

    def test_fixture_guard_and_public_result_contains_no_private_data(self):
        result = subprocess.run(['gcc', '-x', 'c', '-c', '-I' + str(helper.DRAFT),
            '-o', str(self.work / 'refused.o'), '-'], input=b'#include "ctl-settings-request.inc"\n', capture_output=True)
        self.assertNotEqual(result.returncode, 0);self.assertIn(b'fixture-only', result.stderr)
        self.assertNotIn('fixture_opaque', json.dumps(self.write()))

    def test_live_form_submits_once_to_real_session_request_and_native_writer(self):
        node = shutil.which('node') or shutil.which('node.exe');self.assertIsNotNone(node)
        config = self.work / 'live-request.json'
        config.write_text(json.dumps(dict(library=str(self.library), scripts=str(self.scripts),
            name=self.h.script.name, sessions=str(self.sessions))))
        driver = Path(__file__).with_name('settings_request_native.cjs')
        host = [sys.executable, str(Path(__file__).resolve()), '--fixture-host', str(config)]
        if node.endswith('.exe'):
            driver = subprocess.check_output(['wslpath', '-w', str(driver)], text=True).strip()
            host = ['wsl.exe', '-d', 'Debian', '--', 'env', 'PYTHONDONTWRITEBYTECODE=1', *host]
        result = subprocess.run([node, str(driver), *host], capture_output=True, text=True, timeout=45)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout), {'live_guarded_settings': 'passed', 'writes': 6})


def fixture_main(config_file):
    config = json.loads(Path(config_file).read_text());sessions = Path(config['sessions'])
    session = owner.NativeTransaction(config['library'], config['scripts'], config['name'])
    lib = session.lib
    lib.sr_write.argtypes = [C.c_int, C.c_int, C.c_char_p, C.c_char_p, C.c_void_p,
        C.c_int, C.c_char_p, C.c_char_p, C.c_size_t, C.c_int, C.c_int, C.c_int, C.c_int,
        C.POINTER(C.c_int), C.c_void_p]
    client, server = socket.socketpair();writes = 0
    try:
        for line in sys.stdin:
            try:
                request = json.loads(line);kind = request['kind']
                if kind == 'load':
                    # Explicit load is a new observation; never retry old write.
                    sessions.write_text('offline-session-a\n');result = form.prepare(session.load())
                elif kind == 'write':
                    writes += 1;sessions.write_text('offline-session-a\n')
                    body = json.dumps(request['request']['body'], ensure_ascii=False).encode()
                    status = C.c_int();out = C.create_string_buffer(8193)
                    admission = lib.sr_write(session.dir, session.parent, session.entry, session.name,
                        session.revision, server.fileno(), b'webd=offline-session-a', body, len(body),
                        request['request']['action'] == 'ctl-restore', request['mode'], request['at'],
                        request['fault'], C.byref(status), out)
                    # Fixture-local conversion only. Admission refused before
                    # writer entry, so no native status/output was produced.
                    rc = -4 if admission else status.value
                    result = dict(fixture_only=True, rc=rc,
                                  view=form.prepare(json.loads(out.value)) if rc == 0 else None)
                elif kind == 'count': result = writes
                else: raise ValueError('fixture_request')
                response = dict(ok=True, result=result)
            except Exception:
                response = dict(ok=False, error='fixture_request_refused')
            print(json.dumps(response, ensure_ascii=False), flush=True)
    finally:
        session.close();client.close();server.close()


if __name__ == '__main__':
    if len(sys.argv) == 3 and sys.argv[1] == '--fixture-host': fixture_main(sys.argv[2])
    else: unittest.main()

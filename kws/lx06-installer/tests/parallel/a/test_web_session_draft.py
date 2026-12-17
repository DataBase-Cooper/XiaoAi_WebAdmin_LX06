"""Original web session validation consumed at native request boundaries."""
import ctypes as C
import hashlib
import importlib.util
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

import test_ctl_helper_draft as helper
import test_web_upload_report_draft as upload
import test_web_uninstall_report_draft as uninstall

DRAFT = helper.DRAFT


def recompile(cls, command, wrapper, prefix):
    """Enable only the explicit fixture option, keeping all owner extractions."""
    library = cls.work / (prefix + '.so')
    wrapper.write_text(wrapper.read_text() + r'''
/* Simulate an external session change without changing the interrupted
 * syscall's errno through Python callback bookkeeping. */
void session_test_replace(const char *text) {
    int saved=errno;FILE *f=fopen(SESSFILE,"w");if(!f) abort();
    if(fputs(text,f)<0||fclose(f)) abort();
    errno=saved;
}
''')
    result = subprocess.run([*command, '-DLX06_WEB_SESSION_FIXTURE=1', '-shared', '-fPIC',
        '-DWEB_UPLOAD_HTTP_NO_MAIN', '-DWEB_UNINSTALL_REPORT_NO_MAIN', '-o', str(library)],
        text=True, capture_output=True)
    if result.returncode: raise AssertionError(result.stderr)
    previous = cls.lib
    cls.lib = C.CDLL(str(library))
    for name, fn in previous.__dict__.items():
        if isinstance(fn, C._CFuncPtr):
            getattr(cls.lib, name).argtypes, getattr(cls.lib, name).restype = fn.argtypes, fn.restype
    cls.lib.session_test_replace.argtypes=[C.c_char_p]
    cls.lib.session_test_replace.restype=None


class SessionGate(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory(prefix='lane-a-web-session-')
        cls.addClassCleanup(cls.tmp.cleanup)
        cls.work = Path(cls.tmp.name);cls.sessions = cls.work / 'sessions'
        spec = importlib.util.spec_from_file_location('session_extract', DRAFT / 'extract-web-uninstall-http.py')
        module = importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
        header = cls.work / 'original-http.h'
        pins = module.extract(helper.ROOT / 'kws/lx06-installer/hooks/webd/webd.c', header, cls.sessions)
        text = header.read_text()
        bodies = []
        for name in ('sess_token_from_cookie', 'sess_ok'):
            start = text.index('static int ' + name + '(')
            body = text[start:text.index('\n}', start) + 2]
            assert hashlib.sha256(body.encode()).hexdigest() == pins[name]
            bodies.append(body)
        source = cls.work / 'session.c'
        source.write_text('#include <stdio.h>\n#include <string.h>\n#include <stddef.h>\n'
            '#include "ctl-request.h"\n#define SESSFILE "' + str(cls.sessions) + '"\n' +
            '\n'.join(bodies) + '\n#include "ctl-web-session.inc"\n#include "test-web-session.c"\n')
        cls.command = ['gcc', '-std=c11', '-O2', '-Wall', '-Wextra', '-Werror',
            '-D_POSIX_C_SOURCE=200809L', '-DLX06_SETTINGS_DRAFT_FIXTURE=1', '-I' + str(DRAFT), str(source)]
        cls.library = cls.work / 'session.so';cls.runners = []
        for target, flags in ((cls.library, ['-shared', '-fPIC']),
                (cls.work / 'runner', ['-DWEB_SESSION_MAIN']),
                (cls.work / 'sanitized', ['-DWEB_SESSION_MAIN', '-O1', '-g', '-fsanitize=address,undefined',
                 '-fno-omit-frame-pointer', '-fno-pie', '-no-pie'])):
            result = subprocess.run([*cls.command, *flags, '-o', str(target)], text=True, capture_output=True)
            if result.returncode: raise AssertionError(result.stderr)
            if target != cls.library: cls.runners.append(target)
        cls.lib = C.CDLL(str(cls.library))
        cls.lib.session_test_begin.argtypes = [C.c_char_p, C.c_int]
        for name in ('current', 'calls', 'erased', 'preserve_errno'):
            getattr(cls.lib, 'session_test_' + name).restype = C.c_int

    def setUp(self):
        self.lib.session_test_init();self.addCleanup(self.lib.session_test_end)
        self.sessions.write_text('offline-session-a\noffline-session-b\n')

    def begin(self, cookie=b'webd=offline-session-a', mode=0):
        return self.lib.session_test_begin(cookie, mode)

    def test_original_cookie_semantics_and_owned_snapshot(self):
        value = C.create_string_buffer(b'other=x; webd=offline-session-a; another=y')
        self.assertEqual(self.begin(value), 0)
        value.value = b'webd=offline-session-b'
        self.sessions.write_text('offline-session-a\n')
        self.assertEqual(self.lib.session_test_current(), 0)
        self.assertEqual(self.begin(b'webd=offline-session-b'), -1)
        self.assertEqual(self.lib.session_test_current(), 0)

    def test_missing_unknown_and_original_parser_capacity_are_not_new_sessions(self):
        for cookie in (None, b'', b'other=x', b'webd=', b'webd=absent', b'webd=' + b'x' * 300):
            with self.subTest(cookie_length=0 if cookie is None else len(cookie)):
                self.assertEqual(self.begin(cookie), -1)
                self.assertEqual(self.lib.session_test_erased(), 1)
                self.assertEqual(self.lib.session_test_current(), -1)
        # The adapter preserves the original parser's 127-byte effective key.
        self.sessions.write_text('x' * 127 + '\n')
        self.assertEqual(self.begin(b'webd=' + b'x' * 300), 0)

    def test_revoked_or_unreadable_session_latches_refusal_before_dependency(self):
        for missing in (False, True):
            self.setUp();self.assertEqual(self.begin(), 0)
            if missing: self.sessions.unlink()
            else: self.sessions.write_text('offline-session-b\n')
            self.assertEqual(self.lib.session_test_current(), -1)
            self.assertEqual(self.lib.session_test_calls(), 0)
            self.sessions.write_text('offline-session-a\n')
            self.assertEqual(self.lib.session_test_current(), -1)
            self.assertEqual(self.lib.session_test_erased(), 1)

    def test_dependency_revocation_failure_recursion_end_and_reuse_refuse(self):
        for mode in range(1, 6):
            with self.subTest(mode=mode):
                self.setUp();self.assertEqual(self.begin(mode=mode), 0)
                self.assertEqual(self.lib.session_test_current(), -1)
                self.assertEqual(self.lib.session_test_calls(), 1)
                self.assertEqual(self.lib.session_test_erased(), 1)
                self.sessions.write_text('offline-session-a\n')
                self.assertEqual(self.lib.session_test_current(), -1)

    def test_end_scrubs_snapshot_and_explicit_next_scope_can_use_new_session(self):
        self.assertEqual(self.begin(), 0);self.lib.session_test_end()
        self.assertEqual(self.lib.session_test_erased(), 1)
        self.assertEqual(self.lib.session_test_current(), -1)
        self.assertEqual(self.begin(b'webd=offline-session-b'), 0)
        self.assertEqual(self.lib.session_test_current(), 0)

    def test_readonly_authentication_preserves_original_errno(self):
        self.assertEqual(self.begin(),0)
        self.assertEqual(self.lib.session_test_preserve_errno(),0)
        self.sessions.unlink()
        self.assertEqual(self.lib.session_test_preserve_errno(),-1)
        self.assertEqual(self.lib.session_test_erased(),1)

    def test_native_and_sanitized_repeated_scopes(self):
        for runner in self.runners:
            result = subprocess.run([str(runner)], text=True, capture_output=True, timeout=30,
                env={**os.environ, 'ASAN_OPTIONS':'detect_leaks=1:halt_on_error=1', 'UBSAN_OPTIONS':'halt_on_error=1'})
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn('600 scopes, fd stable', result.stdout)

    def test_fixture_macro_is_required(self):
        result = subprocess.run([p for p in self.command if p != '-DLX06_SETTINGS_DRAFT_FIXTURE=1'] +
            ['-c', '-o', str(self.work / 'rejected.o')], text=True, capture_output=True)
        self.assertNotEqual(result.returncode, 0);self.assertIn('fixture-only', result.stderr)


class UploadSession(unittest.TestCase):
    DIRECTORY_STAGE = MARKER_STAGE = ADMISSION_STAGE = BACKUP_STAGE = POSTRUN_STAGE = REPORT_STAGE = True
    BACKUP_NESTED = True

    @classmethod
    def setUpClass(cls):
        upload.WebUploadReport.setUpClass.__func__(cls)
        recompile(cls, cls.command, cls.work/'upload-http-wrapper.c', 'session-upload')
        cls.lib.uh_first_init()

    setUp = upload.WebUploadReport.setUp
    values = upload.WebUploadReport.values
    multipart = upload.WebUploadReport.multipart
    wire = upload.WebUploadReport.wire
    attach = upload.WebUploadReport.attach
    audit = upload.WebUploadReport.audit
    attempt = upload.WebUploadReport.attempt
    decode = upload.WebUploadReport.decode
    receive_all = upload.WebUploadReport.receive_all
    event = upload.WebUploadReport.event
    pv = upload.WebUploadReport.pv
    old_file = upload.WebUploadReport.old_file
    step = upload.WebUploadReport.step

    def revoke(self, stage):
        seen=[]
        def at(current):
            if current == stage and not seen:
                self.lib.session_test_replace(b'offline-session-b\n');seen.append(current)
        self.event(at);return seen

    def test_unchanged_session_allows_original_save_and_optional_run(self):
        reply=self.decode(self.attempt(target=b'/api/apps?run=1', half_close=True), 200)
        self.assertTrue(reply['fixture_saved']);self.assertEqual(self.pv(7,11), (1,1))

    def test_revoke_during_existing_dependency_refuses_before_review(self):
        seen=self.revoke(14);reply=self.decode(self.attempt(), 503)
        self.assertTrue(seen);self.assertFalse(reply.get('fixture_saved', False))
        self.assertEqual(self.values(6, 9), (0, 5))
        self.assertFalse((self.persistent/self.name).exists())

    def test_revoke_during_candidate_review_preserves_old_saved_bytes(self):
        self.old_file();before=self.old.read_bytes();seen=self.revoke(20)
        reply=self.decode(self.attempt(target=b'/api/apps?run=1'), 503)
        self.assertTrue(seen);self.assertFalse(reply.get('fixture_saved', False))
        self.assertEqual(self.old.read_bytes(), before);self.assertEqual(self.pv(7), (0,))

    def test_revoke_at_each_real_sync_keeps_partial_commit_and_never_runs(self):
        self.attempt();maximum=self.values(8)[0]
        for index in range(1, maximum+1):
            with self.subTest(sync=index):
                self.setUp();self.lib.uh_config(100+index,5,0,0)
                expected=self.attempt(target=b'/api/apps?run=1')
                expected_file=(self.persistent/self.name).read_bytes() if (self.persistent/self.name).exists() else None
                expected_values=self.values(3,4,5,9);expected_run=self.pv(0,1,2,7,11)
                self.setUp();seen=self.revoke(100+index)
                wire=self.attempt(target=b'/api/apps?run=1');self.assertTrue(seen)
                self.assertEqual(wire,expected);self.assertEqual(self.values(3,4,5,9),expected_values)
                self.assertEqual(self.pv(0,1,2,7,11),expected_run);self.assertEqual(self.pv(7),(0,))
                actual=(self.persistent/self.name).read_bytes() if (self.persistent/self.name).exists() else None
                self.assertEqual(actual,expected_file)  # exact partial commit, no rollback

    def test_revoke_at_optional_owner_and_executor_boundaries_preserves_save(self):
        for stage in range(401,409):
            with self.subTest(stage=stage):
                self.setUp();self.lib.uh_config(stage,5,0,0)
                expected=self.attempt(target=b'/api/apps?run=1&profile=resident')
                expected_run=self.pv(0,1,2,7,11,12)
                self.setUp();seen=self.revoke(stage)
                actual=self.attempt(target=b'/api/apps?run=1&profile=resident')
                self.assertTrue(seen);self.assertEqual(actual,expected)
                self.assertEqual(self.pv(0,1,2,7,11,12),expected_run)
                self.assertEqual((self.persistent/self.name).read_bytes(),self.content.replace(b'\r',b''))
                if stage<=405:self.assertEqual(self.pv(11,12),(0,0))
                elif stage<=407:self.assertEqual(self.pv(11,12),(1,0))
                else:self.assertEqual(self.pv(11,12),(1,1))  # release cannot undo an observed action


class UninstallSession(unittest.TestCase):
    guard_paths = True

    @classmethod
    def setUpClass(cls):
        uninstall.WebUninstallReport.setUpClass.__func__(cls)
        recompile(cls, cls.report_command, cls.work/'delete-report-wrapper.c', 'session-uninstall')
        cls.lib.uc_first_init()

    setUp = uninstall.WebUninstallReport.setUp
    seed = uninstall.WebUninstallReport.seed
    state = uninstall.WebUninstallReport.state
    value = uninstall.WebUninstallReport.value
    wire = uninstall.WebUninstallReport.wire
    decode = uninstall.WebUninstallReport.decode
    attempt = uninstall.WebUninstallReport.attempt
    attach = uninstall.WebUninstallReport.attach
    event = uninstall.WebUninstallReport.event
    assert_released = uninstall.WebUninstallReport.assert_released
    report = uninstall.WebUninstallReport.report

    def test_valid_session_keeps_original_half_closed_success(self):
        self.assertTrue(self.decode(self.attempt(half_close=True),200)['ok'])
        self.assertEqual(self.state(),(False,)*4)

    def test_revoke_before_first_delete_keeps_user_files(self):
        seen=[]
        def at(stage):
            if stage==7 and not seen:
                self.lib.session_test_replace(b'offline-session-b\n');seen.append(stage)
        self.event(at)
        self.decode(self.attempt(),503);self.assertTrue(seen)
        self.assertEqual(self.state(),(True,)*4)
        self.assertEqual(self.report(field=0),0);self.assertEqual(self.report(field=1),0)

    def test_revoke_at_each_real_sync_preserves_original_partial_result(self):
        self.attempt();maximum=self.lib.uninst_syncs()
        for index in range(1,maximum+1):
            with self.subTest(sync=index):
                self.setUp();self.lib.uc_config(1000+index,6,0)
                expected=self.attempt();expected_state=self.state()
                expected_report=tuple(self.report(field=i) for i in range(10))
                self.setUp();seen=[]
                def at(stage):
                    if stage==1000+index and not seen:
                        self.lib.session_test_replace(b'offline-session-b\n');seen.append(stage)
                self.event(at);wire=self.attempt();self.assertTrue(seen)
                self.assertEqual(wire,expected);self.assert_released()
                self.assertEqual(self.state(),expected_state)
                self.assertEqual(tuple(self.report(field=i) for i in range(10)),expected_report)


if __name__ == '__main__': unittest.main()

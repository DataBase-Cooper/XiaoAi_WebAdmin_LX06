"""Native owner observations and live Node -> Python -> existing C writer.

Private TMP synthetic scripts/settings, link-time syscall faults, no listener.
"""
import ctypes as C
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import unittest

import test_ctl_helper_draft as helper

sys.path.insert(0, str(helper.ROOT / 'kws/lx06-installer/scripts/bridge-generator'))
import owner_transaction_draft as owner
import form_codec_draft as form
from settings_draft import Invalid


class SettingsWriteOutcome(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        helper.CtlHelper.setUpClass()
        cls.addClassCleanup(helper.CtlHelper.tearDownClass)
        cls.hcls = helper.CtlHelper
        cls.wrapper = cls.hcls.work / 'write-outcome.c'
        cls.wrapper.write_text('#define main ctl_original_fixture_main\n#include "script-settings.c"\n'
                               '#undef main\n#include "ctl-owner.inc"\n')
        cls.sources = [str(cls.wrapper), *cls.hcls.sources[1:]]
        cls.library = cls.hcls.work / 'write-outcome.so'
        cls.command = [*cls.hcls.flags, *cls.sources]
        result = subprocess.run([*cls.command, str(helper.DRAFT / 'test-settings-write-outcome.c'),
            '-shared', '-fPIC', '-Wl,--wrap=fsync,--wrap=renameat', '-o', str(cls.library)],
            capture_output=True, text=True)
        if result.returncode:
            raise AssertionError(result.stderr)

    def setUp(self):
        self.h = self.hcls('test_show_missing_store_has_no_write_or_defaults_persisted')
        self.h._testMethodName = self._testMethodName;self.h.setUp()
        self.session = owner.NativeTransaction(self.library, self.h.work, self.h.script.name)
        self.addCleanup(self.session.close)
        self.session.lib.wo_fault.argtypes = [C.c_int]
        self.session.lib.wo_fault(0)
        self.session.load()
        self.audits = 0

    def audit(self, candidate):
        self.audits += 1
        self.assertNotIn('fixture_opaque', json.dumps(candidate))
        return True  # ownership test only; real matcher/caps checked elsewhere

    @staticmethod
    def request(value='end', restore=False):
        key = 'LX06-DEMO-CTL-TIMEOUT'
        return dict(action='ctl-restore' if restore else 'ctl-save',
                    body=dict(version=1, **(dict(keys=[key]) if restore else dict(values={key: value}))))

    def observe(self, mode=0, restore=False, **kwargs):
        self.session.lib.wo_fault(mode)
        result = self.session.write_observed(self.request(restore=restore), kwargs.pop('audit', self.audit), **kwargs)
        self.assertEqual(set(result), {'fixture_only', 'rc', 'public'})
        self.assertTrue(result['fixture_only'])
        self.assertNotIn('fixture_opaque', json.dumps(result))
        self.assertEqual(list(self.h.store.glob('.' + self.h.script.name + '.*.new')), [])
        return result

    def test_success_and_noop_use_original_transaction_and_preserve_private_fields(self):
        self.h.invoke('save', dict(action='save', values=dict(model='user', opaque='fixture_opaque_value')))
        result = self.observe()
        self.assertEqual(result['rc'], 0)
        self.assertEqual(self.h.app(result['public'])['timeout'], 'end')
        self.assertEqual(self.h.stored()['opaque'], 'fixture_opaque_value')
        self.assertEqual((self.session.lib.wo_count(0), self.session.lib.wo_count(1)), (2, 1))
        before = self.h.path.read_bytes(), self.h.path.stat().st_ino
        self.assertEqual(self.observe()['rc'], 0)
        self.assertEqual((self.session.lib.wo_count(0), self.session.lib.wo_count(1)), (0, 0))
        self.assertEqual((self.h.path.read_bytes(), self.h.path.stat().st_ino), before)
        self.assertEqual(self.audits, 2)

    def test_file_sync_and_rename_failure_have_no_success_output_or_record_commit(self):
        for mode in (1, 3):
            with self.subTest(mode=mode):
                result = self.observe(mode)
                self.assertEqual(result, dict(fixture_only=True, rc=-1, public=None))
                self.assertFalse(self.h.path.exists())
                self.assertEqual(self.session.lib.wo_count(0), 1)
                self.assertEqual(self.session.lib.wo_count(1), int(mode == 3))

    def test_directory_sync_failure_reports_commit_without_parsing_untouched_output(self):
        result = self.observe(2)
        self.assertEqual(result, dict(fixture_only=True, rc=1, public=None))
        self.assertEqual(json.loads(self.h.stored()[helper.RESERVED])['LX06-DEMO-CTL-TIMEOUT'], 'end')
        self.assertEqual((self.session.lib.wo_count(0), self.session.lib.wo_count(1)), (2, 1))
        # Explicit read observes visibility, without claiming prior durability.
        before = self.h.path.read_bytes(), self.h.path.stat().st_ino
        self.session.lib.wo_fault(0)
        self.assertEqual(self.h.app(self.session.load())['timeout'], 'end')
        self.assertEqual((self.h.path.read_bytes(), self.h.path.stat().st_ino), before)
        self.assertEqual(self.session.lib.wo_count(0), 0)
        self.assertEqual(result['rc'], 1)

    def test_restore_commit_sync_failure_preserves_other_app_and_opaque_record(self):
        self.h.invoke('save', dict(action='save', values=dict(model='user', opaque='fixture_opaque_value')))
        self.h.save({'LX06-DEMO-CTL-TIMEOUT': 'end', 'LX06-OTHER-CTL': '保留 => run'})
        result = self.observe(2, restore=True)
        self.assertEqual(result['rc'], 1)
        self.assertEqual(json.loads(self.h.stored()[helper.RESERVED]), {'LX06-OTHER-CTL': '保留 => run'})
        self.assertEqual(self.h.stored()['opaque'], 'fixture_opaque_value')

    def test_refusal_codes_reuse_original_audit_gate_and_revision_checks(self):
        for callback in (lambda _: False, lambda _: 'yes', lambda _: (_ for _ in ()).throw(ValueError('fixture_opaque'))):
            self.assertEqual(self.observe(audit=callback)['rc'], -3)
        self.assertEqual(self.observe(gate=lambda: False)['rc'], -4)
        def replaced(_):
            self.h.script.write_text(self.h.script.read_text() + '# replacement\n')
            return True
        self.assertEqual(self.observe(audit=replaced)['rc'], -2)
        self.assertFalse(self.h.path.exists())

    def test_existing_write_exception_contract_is_unchanged(self):
        for mode, message in ((1, 'owner_write_refused'), (2, 'durability_uncertain'), (3, 'owner_write_refused')):
            self.h.path.unlink(missing_ok=True)
            self.session.lib.wo_fault(mode)
            with self.subTest(mode=mode), self.assertRaisesRegex(Invalid, message):
                self.session.write(self.request(), self.audit)
        self.session.lib.wo_fault(0)
        self.assertEqual(self.h.app(self.session.write(self.request('resume'), self.audit))['timeout'], 'resume')

    def test_reentry_and_invalid_requests_cannot_start_another_native_write(self):
        def audit(_):
            for method in (self.session.write_observed, self.session.write):
                with self.assertRaisesRegex(Invalid, 'owner_session_unavailable'):
                    method(self.request(), self.audit)
            with self.assertRaisesRegex(Invalid, 'owner_session_unavailable'):
                self.session.load()
            return True
        self.assertEqual(self.observe(audit=audit)['rc'], 0)
        for request in (None, {}, dict(action='other', body={})):
            with self.assertRaisesRegex(Invalid, 'owner_request'):
                self.session.write_observed(request, self.audit)

    def test_repeated_real_transactions_release_descriptors_without_hidden_rereads(self):
        before = len(os.listdir('/proc/self/fd'))
        for _ in range(20):
            for mode in (0, 1, 2, 3):
                self.h.path.unlink(missing_ok=True)
                result = self.observe(mode)
                self.assertEqual(result['rc'], {0: 0, 1: -1, 2: 1, 3: -1}[mode])
                self.assertEqual(len(os.listdir('/proc/self/fd')), before)

    def test_native_macro_guard_and_original_sanitizer_failure_matrix(self):
        bad = subprocess.run([*[f for f in self.h.flags if not f.startswith('-DLX06_SETTINGS_DRAFT_FIXTURE')],
            '-c', str(helper.DRAFT / 'test-settings-write-outcome.c'), '-o', str(self.h.work / 'bad.o')], capture_output=True)
        self.assertNotEqual(bad.returncode, 0);self.assertIn(b'fixture-only', bad.stderr)
        for sanitized in (False, True):
            runner = self.h.work / ('wo-sanitized' if sanitized else 'wo-normal')
            flags = ['-O1', '-g', '-fsanitize=address,undefined', '-fno-omit-frame-pointer', '-fno-pie', '-no-pie'] if sanitized else []
            result = subprocess.run([*self.command, *flags, str(helper.DRAFT / 'test-ctl-owner.c'),
                '-Wl,--wrap=fsync,--wrap=renameat', '-o', str(runner)], capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            for mode in range(9):
                self.h.write_script();self.h.path.unlink(missing_ok=True)
                result = subprocess.run([str(runner), str(self.h.work), self.h.script.name, str(mode)],
                    capture_output=True, text=True, env=dict(os.environ, ASAN_OPTIONS='detect_leaks=1:abort_on_error=1',
                                                            UBSAN_OPTIONS='halt_on_error=1'))
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(result.stdout + result.stderr, '')

    def test_live_node_form_calls_same_native_owner_once_per_explicit_save_or_restore(self):
        node = shutil.which('node') or shutil.which('node.exe')
        self.assertIsNotNone(node)
        config = self.h.work / 'live-outcome.json'
        config.write_text(json.dumps(dict(library=str(self.library), scripts=str(self.h.work), name=self.h.script.name)))
        driver = Path(__file__).with_name('settings_write_outcome_native.cjs')
        host = [sys.executable, str(Path(__file__).resolve()), '--fixture-host', str(config)]
        if node.endswith('.exe'):
            driver = subprocess.check_output(['wslpath', '-w', str(driver)], text=True).strip()
            host = ['wsl.exe', '-d', 'Debian', '--', 'env', 'PYTHONDONTWRITEBYTECODE=1', *host]
        result = subprocess.run([node, str(driver), *host], capture_output=True, text=True, timeout=40)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout), {'live_native_outcomes': 'passed', 'writes': 5})
        self.assertEqual(json.loads(self.h.stored()[helper.RESERVED]), {'LX06-DEMO-CTL-TIMEOUT': 'end'})


def fixture_main(config_file):
    config = json.loads(Path(config_file).read_text())
    session = owner.NativeTransaction(config['library'], config['scripts'], config['name'])
    session.lib.wo_fault.argtypes = [C.c_int]
    writes = 0
    try:
        for line in sys.stdin:
            try:
                request = json.loads(line)
                kind = request['kind']
                if kind == 'load':
                    result = form.prepare(session.load())
                elif kind == 'write':
                    session.lib.wo_fault(request['mode']);writes += 1
                    result = session.write_observed(request['request'], lambda _: True)
                    result['view'] = form.prepare(result.pop('public')) if result['rc'] == 0 else None
                elif kind == 'count':
                    result = writes
                else:
                    raise Invalid('fixture_request')
                response = dict(ok=True, result=result)
            except Exception:
                response = dict(ok=False, error='fixture_request_refused')
            print(json.dumps(response, ensure_ascii=False), flush=True)
    finally:
        session.close()


if __name__ == '__main__':
    if len(sys.argv) == 3 and sys.argv[1] == '--fixture-host':
        fixture_main(sys.argv[2])
    else:
        unittest.main()

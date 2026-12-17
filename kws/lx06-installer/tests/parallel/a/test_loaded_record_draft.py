"""A-05 strict loaded-record edits through the existing native lock/store.

All settings and competing writers are synthetic and local, never devices.
"""
import ctypes as C
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import unittest

import test_settings_write_outcome_draft as original

owner, helper, form = original.owner, original.helper, original.form
Invalid = original.Invalid


class LoadedRecord(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        original.SettingsWriteOutcome.setUpClass.__func__(cls)
        with cls.wrapper.open('a') as source:
            source.write('#include "loaded-record-hooks.inc"\n')
        cls.command += ['-Wl,--wrap=calloc,--wrap=free']
        result = subprocess.run([*cls.command, str(helper.DRAFT / 'test-settings-write-outcome.c'),
            '-shared', '-fPIC', '-Wl,--wrap=fsync,--wrap=renameat', '-o', str(cls.library)],
            capture_output=True, text=True)
        if result.returncode:
            raise AssertionError(result.stderr)
    setUp = original.SettingsWriteOutcome.setUp
    request = staticmethod(original.SettingsWriteOutcome.request)
    audit = original.SettingsWriteOutcome.audit

    def checked(self, value='end', *, restore=False, audit=None, **kwargs):
        return self.session.write_observed(self.request(value, restore), audit or self.audit,
                                            compare_loaded=True, **kwargs)

    def assert_refused(self, result, expected=-2):
        self.assertEqual(result, dict(fixture_only=True, rc=expected, public=None))
        self.assertEqual(list(self.h.store.glob('.' + self.h.script.name + '.*.new')), [])

    def test_same_field_competing_form_never_overwrites_latest_value(self):
        other = owner.NativeTransaction(self.library, self.h.work, self.h.script.name)
        self.addCleanup(other.close)
        other.load()
        other.write(self.request('end'), lambda _: True, compare_loaded=True)
        before = self.h.path.read_bytes()
        self.assert_refused(self.checked('resume'))
        self.assertEqual(self.audits, 0)
        self.assertEqual(self.h.path.read_bytes(), before)
        self.session.load()
        self.assertEqual(self.checked('resume')['rc'], 0)
        self.assertEqual(self.audits, 1)

    def test_other_app_or_hidden_field_changes_require_explicit_reload(self):
        for change in ('other_app', 'hidden'):
            with self.subTest(change=change):
                self.session.load()
                if change == 'other_app':
                    self.h.save({'LX06-OTHER-CTL': '后来 => run'})
                else:
                    self.h.invoke('save', dict(action='save', values=dict(model='user', opaque='fixture_opaque_changed')))
                before = self.h.path.read_bytes()
                self.assert_refused(self.checked())
                self.assertEqual(self.h.path.read_bytes(), before)
                self.assertEqual(self.audits, 0)

    def test_legacy_merge_entry_still_preserves_current_untouched_values(self):
        self.h.save({'LX06-OTHER-CTL': '后来 => run'})
        result = self.session.write(self.request(), self.audit)
        self.assertEqual(self.h.app(result, 'other')['rows'], ['后来 => run'])

    def test_missing_and_explicit_empty_record_are_distinct_in_both_directions(self):
        self.h.record(b'{}')
        self.assert_refused(self.checked())
        self.assertEqual(self.audits, 0)
        self.session.load()
        self.h.path.unlink()
        self.assert_refused(self.checked())
        self.assertFalse(self.h.path.exists())
        self.assertEqual(self.audits, 0)

    def test_byte_different_but_semantically_equal_record_requires_reload(self):
        self.h.record(b'{"model":"same"}')
        self.session.load()
        self.h.record(b'{ "model" : "same" }')
        self.assert_refused(self.checked())
        self.assertEqual(self.audits, 0)

    def test_success_advances_private_snapshot_without_extra_load(self):
        self.h.invoke('save', dict(action='save', values=dict(model='user', opaque='fixture_opaque_retained')))
        self.session.load()
        for value in ('end', 'resume', 'end', 'resume'):
            result = self.checked(value)
            self.assertEqual(result['rc'], 0)
            self.assertEqual(self.h.app(result['public'])['timeout'], value)
            self.assertNotIn('fixture_opaque', json.dumps(result))
        self.assertEqual(self.h.stored()['opaque'], 'fixture_opaque_retained')
        self.assertEqual(self.audits, 4)

    def test_full_8192_byte_record_noop_overflow_and_restore_keep_capacity(self):
        mapping = json.dumps({'LX06-DEMO-CTL-TIMEOUT': 'end'}, separators=(',', ':'))
        record = {'opaque': 'fixture_opaque_', helper.RESERVED: mapping}
        encode = lambda r: json.dumps(r, separators=(',', ':')).encode()
        record['opaque'] += 'x' * (8192 - len(encode(record)))
        raw = encode(record)
        self.assertEqual(len(raw), 8192)
        self.h.record(raw)
        self.session.load()
        inode = self.h.path.stat().st_ino
        self.assertEqual(self.checked()['rc'], 0)
        self.assertEqual(self.h.path.read_bytes(), raw)
        self.assertEqual(self.h.path.stat().st_ino, inode)
        self.assert_refused(self.checked('resume'), -1)
        self.assertEqual(self.h.path.read_bytes(), raw)
        self.assertEqual(self.checked(restore=True)['rc'], 0)
        self.assertLess(len(self.h.path.read_bytes()), 8192)
        self.assertEqual(self.h.stored()['opaque'], record['opaque'])

    def test_restore_from_old_form_does_not_erase_new_override(self):
        self.h.save({'LX06-DEMO-CTL-TIMEOUT': 'end'})
        self.session.load()
        self.h.save({'LX06-DEMO-CTL-TIMEOUT': 'resume'})
        before = self.h.path.read_bytes()
        self.assert_refused(self.checked(restore=True))
        self.assertEqual(self.h.path.read_bytes(), before)
        self.assertEqual(self.audits, 0)

    def test_failed_load_keeps_old_revision_and_cannot_bypass_record_comparison(self):
        self.h.record(b'{bad')
        with self.assertRaises(Invalid):
            self.session.load()
        self.h.record(b'{"model":"later"}')
        self.assert_refused(self.checked())
        self.assertEqual(self.audits, 0)

    def test_uncertain_directory_sync_invalidates_until_explicit_reload(self):
        self.session.lib.wo_fault(2)
        self.assert_refused(self.checked(), 1)
        before = self.h.path.read_bytes()
        self.session.lib.wo_fault(0)
        self.assert_refused(self.checked('resume'))
        self.assertEqual(self.audits, 1)
        self.assertEqual(self.h.path.read_bytes(), before)
        self.session.load()
        self.assertEqual(self.checked('resume')['rc'], 0)

    def test_file_sync_and_rename_rejections_do_not_advance_snapshot(self):
        for fault in (1, 3):
            with self.subTest(fault=fault):
                self.session.lib.wo_fault(fault)
                self.assert_refused(self.checked(), -1)
                self.assertFalse(self.h.path.exists())
                self.session.lib.wo_fault(0)
                self.assertEqual(self.checked()['rc'], 0)
                self.h.path.unlink()
                self.session.load()

    def test_final_gate_record_change_is_rechecked_for_commit_and_noop(self):
        for noop in (False, True):
            if noop:
                self.session.load()
                self.assertEqual(self.checked()['rc'], 0)
            calls = 0
            def gate():
                nonlocal calls
                calls += 1
                if calls == 2:
                    self.h.record(b'{"opaque":"fixture_opaque_gate"}')
                return True
            self.assert_refused(self.checked(gate=gate))
            self.assertEqual(calls, 2)
            self.assertEqual(self.h.path.read_bytes(), b'{"opaque":"fixture_opaque_gate"}')

    def test_final_gate_script_and_lock_replacements_are_rechecked(self):
        for target in ('script', 'lock'):
            self.session.load()
            calls = 0
            def gate():
                nonlocal calls
                calls += 1
                if calls == 2:
                    path = self.h.script if target == 'script' else self.h.store / '.lock'
                    replacement = path.with_suffix('.replacement')
                    replacement.write_bytes(path.read_bytes())
                    replacement.chmod(0o600)
                    replacement.replace(path)
                return True
            self.assert_refused(self.checked(gate=gate))
            self.assertFalse(self.h.path.exists())

    def test_compare_option_is_strict_boolean_and_missing_capability_never_downgrades(self):
        for value in (1, 'true', None):
            with self.subTest(value=value), self.assertRaisesRegex(Invalid, 'owner_request'):
                self.session.write_observed(self.request(), self.audit, compare_loaded=value)
        library = self.session.lib
        class LegacyLibrary:
            def __getattr__(self, name):
                if name == 'ctl_owner_apply_loaded_anchored':
                    raise AttributeError(name)
                return getattr(library, name)
        self.session.lib = LegacyLibrary()
        with self.assertRaisesRegex(Invalid, 'owner_compare_unavailable'):
            self.checked()
        self.assertEqual(self.audits, 0)
        self.assertFalse(self.h.path.exists())

    def test_busy_reentry_and_repeated_checked_edits_release_all_fds(self):
        before = len(os.listdir('/proc/self/fd'))
        def audit(candidate):
            with self.assertRaisesRegex(Invalid, 'owner_session_unavailable'):
                self.checked()
            return self.audit(candidate)
        for _ in range(20):
            for value in ('end', 'resume'):
                self.assertEqual(self.checked(value, audit=audit)['rc'], 0)
                self.assertEqual(len(os.listdir('/proc/self/fd')), before)

    def test_missing_record_noop_restore_does_not_materialize_or_change_presence(self):
        self.assertEqual(self.checked(restore=True)['rc'], 0)
        self.assertFalse(self.h.path.exists())
        self.assertEqual(self.checked()['rc'], 0)

    def test_private_loaded_record_and_script_are_cleared_before_release(self):
        self.h.record(b'{"opaque":"fixture_opaque_retained"}')
        self.session.load()
        self.session.lib.lr_watch.argtypes = [C.c_void_p]
        self.session.lib.lr_watch(self.session.revision)
        self.session.close()
        self.assertEqual(self.session.lib.lr_clear_count(), 3)

    def test_every_native_load_allocation_failure_preserves_prior_revision_and_fds(self):
        lib = self.session.lib
        lib.lr_fault.argtypes = [C.c_long]
        lib.lr_count.restype = C.c_long
        lib.lr_fault(-1)
        self.session.load()
        count = lib.lr_count()
        self.assertGreaterEqual(count, 4)
        before = len(os.listdir('/proc/self/fd'))
        for index in range(count):
            revision = self.session.revision.value
            lib.lr_fault(index)
            try:
                with self.subTest(index=index), self.assertRaises(Invalid):
                    self.session.load()
            finally:
                lib.lr_fault(-1)
            self.assertEqual(self.session.revision.value, revision)
            self.assertEqual(len(os.listdir('/proc/self/fd')), before)
        self.assertEqual(self.checked()['rc'], 0)

    def test_native_normal_and_sanitized_loaded_revision_lifecycle(self):
        source = helper.DRAFT / 'test-loaded-record.c'
        for sanitized in (False, True):
            binary = self.h.work / ('loaded-asan' if sanitized else 'loaded-normal')
            flags = ['-O1', '-g', '-fsanitize=address,undefined', '-fno-omit-frame-pointer',
                     '-fno-pie', '-no-pie'] if sanitized else []
            result = subprocess.run([*self.command, *flags, str(source),
                '-Wl,--wrap=fsync,--wrap=renameat', '-o', str(binary)], capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.h.path.unlink(missing_ok=True)
            result = subprocess.run([str(binary), str(self.h.work), self.h.script.name],
                capture_output=True, text=True, timeout=45, env=dict(os.environ,
                ASAN_OPTIONS='detect_leaks=1:abort_on_error=1', UBSAN_OPTIONS='halt_on_error=1'))
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(result.stdout + result.stderr, '')

    def test_live_form_rejects_second_page_save_and_restore_without_retry(self):
        node = shutil.which('node') or shutil.which('node.exe')
        self.assertIsNotNone(node)
        config = self.h.work / 'loaded-form-host.json'
        config.write_text(json.dumps(dict(library=str(self.library), scripts=str(self.h.work), name=self.h.script.name)))
        driver = Path(__file__).with_name('loaded_record_native.cjs')
        host = [sys.executable, str(Path(__file__).resolve()), '--fixture-host', str(config)]
        if node.endswith('.exe'):
            driver = subprocess.check_output(['wslpath', '-w', str(driver)], text=True).strip()
            host = ['wsl.exe', '-d', 'Debian', '--', 'env', 'PYTHONDONTWRITEBYTECODE=1', *host]
        result = subprocess.run([node, str(driver), *host], capture_output=True, text=True, timeout=45)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout), dict(loaded_record_form='passed', writes=5))


def fixture_main(config_file):
    config = json.loads(Path(config_file).read_text())
    session = owner.NativeTransaction(config['library'], config['scripts'], config['name'])
    writes = 0
    try:
        for line in sys.stdin:
            try:
                request = json.loads(line)
                kind = request['kind']
                if kind == 'load':
                    result = form.prepare(session.load())
                elif kind == 'write':
                    writes += 1
                    result = session.write_observed(request['request'], lambda _: True, compare_loaded=True)
                    result['view'] = form.prepare(result.pop('public')) if result['rc'] == 0 else None
                elif kind == 'other':
                    other = owner.NativeTransaction(config['library'], config['scripts'], config['name'])
                    try:
                        other.load()
                        other.write(LoadedRecord.request(request['value']), lambda _: True, compare_loaded=True)
                    finally:
                        other.close()
                    result = True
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

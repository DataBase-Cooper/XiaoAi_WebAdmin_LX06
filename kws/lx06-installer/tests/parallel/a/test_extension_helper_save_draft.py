"""Original ordinary save under the same lock and responsibility gate; host only."""
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import unittest

import test_extension_helper_forget_draft as prior


class ExtensionHelperSave(prior.ExtensionHelperForget):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        path = prior.prior.parent.DRAFT/'prepare-extension-helper-save.py'
        spec = importlib.util.spec_from_file_location('helper_save_prepare', path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        cls.save_preparer = module
        cls.save_before = cls.binary
        cls.composition = module.prepare(cls.work/'script-settings.c', cls.work/'save')
        # New generated includes precede previous materializers, not their pins.
        cls.flags = cls.flags[:1]+cls.composition['flags']+cls.flags[1:]
        cls.sources = [str(path.parent/'test-extension-helper-save.c'), *cls.sources[1:]]
        cls.binary = cls.work/'save-helper'
        cls.compile([*cls.flags, *cls.sources, '-o', str(cls.binary)])
        cls.save_unbound = cls.work/'save-unbound'
        cls.compile([*cls.flags, cls.composition['helper'], *cls.sources[1:], '-o', str(cls.save_unbound)])
        cls.sanitized = cls.work/'save-sanitized'
        cls.compile([*cls.flags, '-fsanitize=address,undefined', '-fno-omit-frame-pointer',
                     '-g', '-no-pie', *cls.sources, '-o', str(cls.sanitized)])
        cls.save_iofault = cls.work/'save-iofault'
        cls.compile([*cls.flags, '-DRHS_TEST_IO_FAULTS', '-Wl,--wrap=renameat',
                     '-Wl,--wrap=fsync', *cls.sources, '-o', str(cls.save_iofault)])
        cls.save_native = []

    @classmethod
    def tearDownClass(cls):
        report = os.environ.get('LX06_HELPER_SAVE_REPORT')
        if report:
            paths = [cls.binary, cls.save_before, cls.save_unbound, cls.sanitized, cls.save_iofault]
            Path(report).write_text(json.dumps(dict(methods=cls.results, compile_commands=cls.commands,
                artifacts={p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in paths},
                composition=cls.composition, native=cls.save_native, inherited_native=cls.forget_native,
                fixture_only=True, production_integrated=False,
                scope=['forget', 'ordinary save']), indent=2)+'\n')
        super().tearDownClass()

    def ordinary_save(self, rc=2, binary=None, values=None, **env):
        return self.invoke('save', dict(action='save', values=values or dict(model='edited', opaque='')),
            rc=rc, binary=binary, env=dict(os.environ, **env))

    def assert_no_temporary(self):
        self.assertEqual(list(self.store.glob('.'+self.script.name+'.*.new')), [])

    def test_save_pending_both_versions_and_noop_never_authorize_mutation(self):
        for version in (1, 2):
            raw = self.pending_record(version)
            inode = self.path.stat().st_ino
            for values in (dict(model='edited', opaque=''), dict(model='kept', opaque='')):
                self.ordinary_save(binary=self.save_iofault, values=values, RHS_TEST_NO_WRITE='1')
                self.assertEqual((self.path.read_bytes(), self.path.stat().st_ino), (raw, inode))
                self.assert_no_temporary()

    def test_save_counterfactual_previous_helper_modifies_unresolved_record(self):
        for version in (1, 2):
            self.pending_record(version)
            self.ordinary_save(rc=0, binary=self.save_before)
            self.assertEqual(self.stored()['model'], 'edited')
            self.assertEqual(self.stored()['lx06_extension_intent_v1'], self.encoded[version])
            raw = self.pending_record(version)
            self.ordinary_save()
            self.assertEqual(self.path.read_bytes(), raw)

    def test_save_malformed_envelope_record_and_unknown_version_refuse(self):
        import zlib
        unknown = bytearray.fromhex(self.encoded[1])
        unknown[4:6] = (3).to_bytes(2, 'big')
        unknown[-4:] = zlib.crc32(unknown[:-4]).to_bytes(4, 'big')
        for raw in [b'{bad}', b'[]', b'{"model":"a","model":"b"}',
                    b'{"nested":{}}', b'{"model":"a"}\0junk',
                    b'{"lx06_extension_intent_v1":""}', b'{"lx06_extension_intent_v1":"bad"}',
                    b'{"lx06_extension_intent_v1":"'+unknown.hex().encode()+b'"}',
                    b'{"pad":"'+b'x'*8192+b'"}']:
            self.record(raw)
            inode = self.path.stat().st_ino
            self.ordinary_save(binary=self.save_iofault, RHS_TEST_NO_WRITE='1')
            self.assertEqual((self.path.read_bytes(), self.path.stat().st_ino), (raw, inode))
            self.assert_no_temporary()

    def test_save_missing_owner_and_cancelled_binding_never_write(self):
        for binary, mode in [(self.save_unbound, None), (self.binary, 'missing'),
                             (self.binary, 'deny'), (self.binary, 'cancel_second'),
                             (self.binary, 'revoke_binding')]:
            self.record(b'{"model":"kept"}')
            env = {} if mode is None else dict(RHF_TEST_OWNER=mode)
            self.ordinary_save(binary=binary, **env)
            self.assertEqual(self.path.read_bytes(), b'{"model":"kept"}')
            self.assert_no_temporary()

    def test_save_unbound_missing_directory_does_not_initialize_store(self):
        parked = self.work/'settings-parked-for-save'
        self.store.rename(parked)
        try:
            self.ordinary_save(binary=self.save_unbound)
            self.assertFalse(self.store.exists())
        finally:
            parked.rename(self.store)

    def test_save_owner_source_or_lock_change_is_not_our_commit(self):
        for mode in ('replace_record', 'replace_lock'):
            self.record(b'{"model":"kept"}')
            self.ordinary_save(RHF_TEST_OWNER=mode)
            expected = b'{"model":"external"}' if mode == 'replace_record' else b'{"model":"kept"}'
            self.assertEqual(self.path.read_bytes(), expected)
            self.assert_no_temporary()
            if mode == 'replace_lock':
                (self.store/'.lock').unlink()
                (self.store/'.saved-lock').rename(self.store/'.lock')

    def test_save_last_guard_cancel_or_new_pending_cleans_only_own_temp(self):
        for mode in ('cancel_before_rename', 'pending_before_rename'):
            self.record(b'{"model":"kept"}')
            self.ordinary_save(binary=self.save_iofault, RHS_TEST_OWNER=mode)
            if mode == 'cancel_before_rename':
                self.assertEqual(self.path.read_bytes(), b'{"model":"kept"}')
            else:
                self.assertEqual(self.stored()['lx06_extension_intent_v1'], self.encoded[2])
            self.assert_no_temporary()

    def test_save_original_io_failures_keep_exact_commit_outcome_without_retry(self):
        for fault in ('RHS_TEST_FILE_FSYNC_FAIL', 'RHS_TEST_RENAME_FAIL', 'RHS_TEST_DIR_FSYNC_FAIL'):
            raw = b'{"model":"kept","removed":"\\u0061"}'
            self.record(raw)
            inode = self.path.stat().st_ino
            result = self.ordinary_save(rc=3 if 'DIR_' in fault else 2,
                binary=self.save_iofault, **{fault:'1'})
            if 'DIR_' in fault:
                self.assertEqual(result, {'message':'durability_uncertain'})
                self.assertEqual(self.stored()['model'], 'edited')
                self.assertNotEqual(self.path.stat().st_ino, inode)
            else:
                self.assertEqual((self.path.read_bytes(), self.path.stat().st_ino), (raw, inode))
            self.assert_no_temporary()

    def test_save_clean_preserves_unknown_raw_tokens_ctl_and_blank_secret(self):
        self.record(b'{"model":"kept","opaque":"fixture_opaque_\\u0078","removed":"\\u0061"}')
        self.save({'LX06-DEMO-CTL':'synthetic => go'})
        ctl = self.stored()['lx06_ctl_v1']
        self.ordinary_save(rc=0)
        self.assertEqual(self.stored()['lx06_ctl_v1'], ctl)
        self.assertEqual(self.stored()['opaque'], 'fixture_opaque_x')
        self.assertIn(b'"removed":"\\u0061"', self.path.read_bytes())
        self.assertEqual((self.cache/'dynamic.json').read_bytes(), b'synthetic cache untouched')

    def test_reserved_unclaimed_record_keys_preserved_hidden_and_not_exported(self):
        # Keep EVERY old assertion against its original helper. That fixture
        # deliberately contains an invalid intent envelope, which the new
        # ordinary-save responsibility gate must now refuse rather than edit.
        current = self.binary
        self.binary = self.save_before
        try:
            super().test_reserved_unclaimed_record_keys_preserved_hidden_and_not_exported()
        finally:
            self.binary = current
        raw, inode = self.path.read_bytes(), self.path.stat().st_ino
        self.ordinary_save(binary=self.save_iofault, RHS_TEST_NO_WRITE='1')
        self.assertEqual((self.path.read_bytes(), self.path.stat().st_ino), (raw, inode))
        self.assertEqual(self.invoke('show')['values'], {'model':'changed'})

    def test_save_complete_8192_noop_and_overflow_keep_original_budget(self):
        prefix, suffix = b'{"pad":"', b'","model":"kept"}'
        raw = prefix+b'x'*(8192-len(prefix)-len(suffix))+suffix
        self.record(raw)
        inode = self.path.stat().st_ino
        self.ordinary_save(rc=0, binary=self.save_iofault, values=dict(model='kept', opaque=''), RHS_TEST_NO_WRITE='1')
        self.assertEqual((self.path.read_bytes(), self.path.stat().st_ino), (raw, inode))
        self.ordinary_save(binary=self.save_iofault, RHS_TEST_NO_WRITE='1')
        self.assertEqual((self.path.read_bytes(), self.path.stat().st_ino), (raw, inode))
        self.assert_no_temporary()

    def test_save_competing_lock_then_explicit_clean_request(self):
        import fcntl
        self.record(b'{"model":"kept"}')
        with (self.store/'.lock').open('w') as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            self.ordinary_save(binary=self.save_iofault, RHS_TEST_NO_WRITE='1')
            self.assertEqual(self.path.read_bytes(), b'{"model":"kept"}')
        self.ordinary_save(rc=0)
        self.assertEqual(self.stored()['model'], 'edited')

    def test_save_absent_record_does_not_bypass_owner_check(self):
        self.assertFalse(self.path.exists())
        for mode in ('missing', 'deny'):
            self.ordinary_save(RHF_TEST_OWNER=mode)
            self.assertFalse(self.path.exists())
            self.assert_no_temporary()
        self.ordinary_save(rc=0)
        self.assertEqual(self.stored()['model'], 'edited')

    def test_save_untrusted_record_nodes_are_preserved(self):
        target = self.work/'save-synthetic-target'
        target.write_bytes(b'{}');target.chmod(0o600)
        for kind in ('mode', 'symlink', 'hardlink', 'fifo', 'directory'):
            if kind == 'mode':
                self.record(b'{}');self.path.chmod(0o644)
            elif kind == 'symlink':
                self.path.symlink_to(target)
            elif kind == 'hardlink':
                os.link(target, self.path)
            elif kind == 'fifo':
                os.mkfifo(self.path, 0o600)
            else:
                self.path.mkdir(mode=0o700)
            self.ordinary_save(binary=self.save_iofault, RHS_TEST_NO_WRITE='1')
            self.assertTrue(self.path.exists())
            self.path.rmdir() if kind == 'directory' else self.path.unlink()
            self.assert_no_temporary()
        self.assertEqual(target.read_bytes(), b'{}')

    def test_save_native_original_main_cycles_normal_sanitized(self):
        for binary in (self.binary, self.sanitized):
            run = subprocess.run([str(binary), '--fixture-save-cycles', str(self.script)],
                capture_output=True, text=True, timeout=30, env=dict(os.environ,
                    ASAN_OPTIONS='detect_leaks=1:halt_on_error=1', UBSAN_OPTIONS='halt_on_error=1'))
            self.assertEqual((run.returncode, run.stderr), (0, ''), run.stdout+run.stderr)
            self.assertIn('helper_save_native pending=80 invalid=40 saved=40 fd_stable=1', run.stdout)
            self.save_native.append(dict(binary=binary.name, exit_code=run.returncode,
                stdout=run.stdout, stderr=run.stderr))

    def test_save_materializer_pin_seam_output_and_fixture_guard(self):
        p = self.save_preparer
        helper, dest = self.work/'script-settings.c', self.work/'save-invalid'
        old = p.PINS['ctl-store.c']
        try:
            p.PINS['ctl-store.c'] = '0'*64
            with self.assertRaisesRegex(ValueError, 'dependency drift'):
                p.prepare(helper, dest)
            self.assertFalse(dest.exists())
        finally:
            p.PINS['ctl-store.c'] = old
        with self.assertRaises(ValueError):
            p.prepare(helper, self.work/'save')
        bad = self.work/'save-drifted-helper.c'
        bad.write_text(helper.read_text().replace('ctl_legacy_edit,output', 'ctl_legacy_edit,NULL'))
        with self.assertRaisesRegex(ValueError, 'save seam'):
            p.prepare(bad, dest)
        self.assertFalse(dest.exists())
        alias = self.work/'save-helper-link.c';alias.symlink_to(helper)
        with self.assertRaises(ValueError):
            p.prepare(alias, dest)
        run = subprocess.run([*self.flags, '-ULX06_EXTENSION_HELPER_SAVE_FIXTURE',
            self.composition['helper'], *self.sources[1:], '-o', str(self.work/'save-must-not-build')],
            capture_output=True, text=True)
        self.assertNotEqual(run.returncode, 0)
        self.assertIn('helper save integration is fixture-only', run.stderr)


if __name__ == '__main__':
    unittest.main()

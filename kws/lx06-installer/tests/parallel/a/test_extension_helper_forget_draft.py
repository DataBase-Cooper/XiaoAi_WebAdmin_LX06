"""Real isolated helper forget, same original lock/codecs; synthetic Linux only."""
import fcntl
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import unittest
import zlib

import test_extension_reserved_schema_draft as prior


class ExtensionHelperForget(prior.ExtensionReservedSchema):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        path = prior.parent.DRAFT/'prepare-extension-helper-forget.py'
        spec = importlib.util.spec_from_file_location('helper_forget_prepare', path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        cls.forget_preparer = module
        cls.forget_before = cls.binary
        cls.composition = module.prepare(cls.work/'script-settings.c', cls.work/'forget')
        cls.flags += cls.composition['flags']
        cls.sources = [str(prior.parent.DRAFT/'test-extension-helper-forget.c'), *cls.sources[1:]]
        cls.binary = cls.work/'forget-helper'
        cls.compile([*cls.flags, *cls.sources, '-o', str(cls.binary)])
        cls.unbound = cls.work/'forget-unbound'
        cls.compile([*cls.flags, cls.composition['helper'], *cls.sources[1:], '-o', str(cls.unbound)])
        cls.sanitized = cls.work/'forget-sanitized'
        cls.compile([*cls.flags, '-fsanitize=address,undefined', '-fno-omit-frame-pointer',
                     '-g', '-no-pie', *cls.sources, '-o', str(cls.sanitized)])
        cls.iofault = cls.work/'forget-iofault'
        cls.compile([*cls.flags, '-DRHF_TEST_IO_FAULTS', '-Wl,--wrap=unlinkat',
                     '-Wl,--wrap=fsync', *cls.sources, '-o', str(cls.iofault)])
        cls.encoded = {}
        for version in (1, 2):
            run = subprocess.run([str(cls.binary), '--fixture-v'+str(version)],
                                 capture_output=True, check=True)
            cls.encoded[version] = run.stdout.strip().decode()
        cls.forget_native = []

    @classmethod
    def tearDownClass(cls):
        report = os.environ.get('LX06_HELPER_FORGET_REPORT')
        if report:
            paths = [cls.binary, cls.forget_before, cls.unbound, cls.sanitized, cls.iofault]
            Path(report).write_text(json.dumps(dict(methods=cls.results, compile_commands=cls.commands,
                artifacts={p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in paths},
                composition=cls.composition, native=cls.forget_native, fixture_only=True,
                production_integrated=False, scope=['forget']), indent=2)+'\n')
        super().tearDownClass()

    def forget(self, rc=2, mode=None, binary=None, **env):
        if mode is not None:
            env['RHF_TEST_OWNER'] = mode
        return self.invoke('forget', rc=rc, binary=binary,
                           env=dict(os.environ, **env))

    def pending_record(self, version):
        raw = json.dumps(dict(model='kept', opaque='fixture_opaque',
            lx06_extension_intent_v1=self.encoded[version]), separators=(',', ':')).encode()
        self.record(raw)
        return raw

    def test_forget_pending_v1_v2_expired_deadline_is_never_retirement(self):
        for version in (1, 2):
            raw = self.pending_record(version)
            inode = self.path.stat().st_ino
            self.forget()
            self.assertEqual((self.path.read_bytes(), self.path.stat().st_ino), (raw, inode))
            self.assertEqual((self.cache/'dynamic.json').read_bytes(), b'synthetic cache untouched')

    def test_forget_counterfactual_previous_helper_deletes_pending_normal_schema(self):
        for version in (1, 2):
            self.pending_record(version)
            self.invoke('forget', binary=self.forget_before)
            self.assertFalse(self.path.exists())
            raw = self.pending_record(version)
            self.forget()
            self.assertEqual(self.path.read_bytes(), raw)

    def test_forget_malformed_unknown_truncated_and_duplicate_record_preserves_bytes(self):
        unknown = bytearray.fromhex(self.encoded[1])
        unknown[4:6] = (3).to_bytes(2, 'big')
        unknown[-4:] = zlib.crc32(unknown[:-4]).to_bytes(4, 'big')
        for raw in [b'{bad}', b'[]', b'{"x":"a","x":"b"}', b'{"x":{}}',
                    b'{"x":"a"}\0junk', b'{"lx06_extension_intent_v1":""}',
                    b'{"lx06_extension_intent_v1":"bad"}',
                    b'{"lx06_extension_intent_v1":"'+self.encoded[2][:-2].encode()+b'"}',
                    b'{"lx06_extension_intent_v1":"'+self.encoded[1].upper().encode()+b'"}',
                    b'{"lx06_extension_intent_v1":"'+unknown.hex().encode()+b'"}',
                    b'{"lx06_extension_intent_v1":"bad","lx06_extension_intent_v1":"bad"}',
                    b'{"pad":"'+b'x'*8192+b'"}']:
            self.record(raw)
            before = self.path.stat().st_ino
            self.forget()
            self.assertEqual((self.path.read_bytes(), self.path.stat().st_ino), (raw, before))

    def test_forget_full_record_8192_and_absent_clean_are_accepted_only_with_owner(self):
        raw = b'{"opaque":"'+b'x'*(8192-13)+b'"}'
        self.assertEqual(len(raw), 8192)
        for value in (raw, b'{}', b' { "model":"kept", "opaque":"\\u0061" } \n'):
            self.record(value)
            self.forget(rc=0)
            self.assertFalse(self.path.exists())
        self.forget(rc=0)
        self.assertFalse(self.path.exists())

    def test_forget_missing_owner_never_falls_back_to_absence_or_deadline(self):
        for binary, mode in [(self.unbound, None), (self.binary, 'missing'), (self.binary, 'deny')]:
            self.record(b'{"model":"kept"}')
            self.forget(binary=binary, mode=mode)
            self.assertEqual(self.path.read_bytes(), b'{"model":"kept"}')
            self.path.unlink()
            self.forget(binary=binary, mode=mode)
            self.assertFalse(self.path.exists())

    def test_forget_owner_cancelled_at_last_check_preserves_original(self):
        self.record(b'{"model":"kept"}')
        for mode in ('cancel_second', 'revoke_binding'):
            self.forget(mode=mode)
            self.assertEqual(self.path.read_bytes(), b'{"model":"kept"}')

    def test_forget_missing_directory_has_no_lock_and_no_new_store(self):
        parked = self.work/'settings-parked-for-forget'
        self.store.rename(parked)
        try:
            self.forget()
            self.assertFalse(self.store.exists())
        finally:
            parked.rename(self.store)

    def test_forget_bad_directory_permissions_do_not_create_lock_or_unlink(self):
        self.record(b'{}')
        self.store.chmod(0o755)
        try:
            self.forget()
            self.assertEqual(self.path.read_bytes(), b'{}')
        finally:
            self.store.chmod(0o700)

    def test_forget_owner_record_change_latches_refusal_before_unlink(self):
        self.record(b'{}')
        self.forget(mode='replace_record')
        self.assertEqual(self.path.read_bytes(), b'{"model":"external"}')

    def test_forget_owner_lock_replacement_refuses_and_retains_record(self):
        self.record(b'{}')
        lock = self.store/'.lock'
        try:
            self.forget(mode='replace_lock')
            self.assertEqual(self.path.read_bytes(), b'{}')
        finally:
            lock.unlink()
            (self.store/'.saved-lock').rename(lock)

    def test_forget_competing_original_lock_refuses_then_clean_retry_succeeds(self):
        self.record(b'{"model":"kept"}')
        with (self.store/'.lock').open('w') as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            self.forget()
            self.assertEqual(self.path.read_bytes(), b'{"model":"kept"}')
        self.forget(rc=0)
        self.assertFalse(self.path.exists())

    def test_forget_untrusted_record_nodes_do_not_unlink_or_touch_target(self):
        target = self.work/'forget-synthetic-target'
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
            self.forget()
            self.assertTrue(self.path.exists())
            self.path.rmdir() if kind == 'directory' else self.path.unlink()
        self.assertEqual(target.read_bytes(), b'{}')

    def test_forget_fsync_uncertainty_keeps_deleted_outcome_and_no_auto_retry(self):
        self.record(b'{"model":"kept"}')
        result = self.forget(rc=3, binary=self.iofault, RHF_TEST_FSYNC_FAIL='1')
        self.assertEqual(result, {'message':'durability_uncertain'})
        self.assertFalse(self.path.exists())
        self.assertEqual((self.cache/'dynamic.json').read_bytes(), b'synthetic cache untouched')

    def test_forget_unlink_error_preserves_record_and_does_not_fsync_or_retry(self):
        self.record(b'{}')
        self.forget(binary=self.iofault, RHF_TEST_UNLINK_FAIL='1')
        self.assertEqual(self.path.read_bytes(), b'{}')

    def test_forget_materializer_drift_paths_repeat_and_fixture_guard(self):
        p = self.forget_preparer
        helper = self.work/'script-settings.c'
        dest = self.work/'forget-invalid'
        old = p.HELPER_SHA
        try:
            p.HELPER_SHA = '0'*64
            with self.assertRaisesRegex(ValueError, 'helper drift'):
                p.prepare(helper, dest)
            self.assertFalse(dest.exists())
        finally:
            p.HELPER_SHA = old
        with self.assertRaises(ValueError):
            p.prepare(helper, self.work/'forget')
        alias = self.work/'forget-helper-link.c';alias.symlink_to(helper)
        with self.assertRaises(ValueError):
            p.prepare(alias, dest)
        self.assertFalse(dest.exists())
        run = subprocess.run([*self.flags, '-ULX06_EXTENSION_HELPER_FORGET_FIXTURE',
            self.composition['helper'], *self.sources[1:], '-o', str(self.work/'must-not-build')],
            capture_output=True, text=True)
        self.assertNotEqual(run.returncode, 0)
        self.assertIn('helper forget integration is fixture-only', run.stderr)

    def test_forget_native_original_main_cycles_normal_sanitized_fd_stable(self):
        for binary in (self.binary, self.sanitized):
            run = subprocess.run([str(binary), '--fixture-cycles', str(self.script)],
                capture_output=True, text=True, timeout=30, env=dict(os.environ,
                    ASAN_OPTIONS='detect_leaks=1:halt_on_error=1', UBSAN_OPTIONS='halt_on_error=1'))
            self.assertEqual((run.returncode, run.stderr), (0, ''), run.stdout+run.stderr)
            self.assertIn('helper_forget_native pending=80 invalid=40 removed=40 fd_stable=1', run.stdout)
            self.forget_native.append(dict(binary=binary.name, exit_code=run.returncode,
                stdout=run.stdout, stderr=run.stderr))


if __name__ == '__main__':
    unittest.main()

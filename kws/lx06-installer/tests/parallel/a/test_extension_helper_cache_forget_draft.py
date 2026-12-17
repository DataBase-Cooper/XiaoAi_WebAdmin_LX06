"""Original forget-options: unresolved responsibility blocks even TMP mutation."""
import fcntl
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import unittest
import zlib

import test_extension_helper_save_draft as prior


class ExtensionHelperCacheForget(prior.ExtensionHelperSave):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        path = prior.prior.prior.parent.DRAFT/'prepare-extension-helper-cache-forget.py'
        spec = importlib.util.spec_from_file_location('helper_cache_forget_prepare', path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        cls.cache_preparer = module
        cls.cache_before = cls.binary
        cls.composition = module.prepare(cls.work/'script-settings.c', cls.work/'cache-forget')
        cls.flags = cls.flags[:1]+cls.composition['flags']+cls.flags[1:]
        cls.sources = [str(path.parent/'test-extension-helper-cache-forget.c'), *cls.sources[1:]]
        cls.binary = cls.work/'cache-forget-helper'
        cls.compile([*cls.flags, *cls.sources, '-o', str(cls.binary)])
        cls.cache_unbound = cls.work/'cache-forget-unbound'
        cls.compile([*cls.flags, cls.composition['helper'], *cls.sources[1:], '-o', str(cls.cache_unbound)])
        cls.sanitized = cls.work/'cache-forget-sanitized'
        cls.compile([*cls.flags, '-fsanitize=address,undefined', '-fno-omit-frame-pointer',
            '-g', '-no-pie', *cls.sources, '-o', str(cls.sanitized)])
        cls.cache_iofault = cls.work/'cache-forget-iofault'
        cls.compile([*cls.flags, '-DRHC_TEST_IO_FAULTS', '-Wl,--wrap=unlinkat',
            '-Wl,--wrap=openat', *cls.sources, '-o', str(cls.cache_iofault)])
        cls.cache_native = []

    @classmethod
    def tearDownClass(cls):
        report = os.environ.get('LX06_HELPER_CACHE_FORGET_REPORT')
        if report:
            paths = [cls.binary, cls.cache_before, cls.cache_unbound, cls.sanitized, cls.cache_iofault]
            Path(report).write_text(json.dumps(dict(methods=cls.results, compile_commands=cls.commands,
                artifacts={p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in paths},
                composition=cls.composition, native=cls.cache_native, inherited_save_native=cls.save_native,
                inherited_forget_native=cls.forget_native, fixture_only=True,
                production_integrated=False, scope=['forget', 'ordinary save', 'forget-options']), indent=2)+'\n')
        super().tearDownClass()

    def cache_seed(self, reset=False):
        for p in self.cache.iterdir():
            p.rmdir() if p.is_dir() and not p.is_symlink() else p.unlink()
        for name, raw in [('dynamic.json', b'malformed cache'), ('dynamic.new', b'partial cache')]:
            (self.cache/name).write_bytes(raw)
            (self.cache/name).chmod(0o600)
        if reset:
            (self.cache/'dynamic.reset').write_bytes(b'')
            (self.cache/'dynamic.reset').chmod(0o600)

    def cache_snapshot(self):
        return {p.name: (p.read_bytes(), p.stat().st_ino) for p in self.cache.iterdir()}

    def cache_forget(self, rc=2, binary=None, **env):
        return self.invoke('forget-options', rc=rc, binary=binary,
            env=dict(os.environ, LX06_EXTENSION_DIR=str(self.cache), **env))

    def test_cache_pending_v1_v2_and_previous_helper_counterfactual(self):
        for version in (1, 2):
            raw = self.pending_record(version)
            self.cache_seed()
            self.cache_forget(rc=0, binary=self.cache_before)
            self.assertEqual(set(p.name for p in self.cache.iterdir()), {'dynamic.reset'})
            self.cache_seed()
            snapshot = self.cache_snapshot()
            self.cache_forget(binary=self.cache_iofault, RHC_TEST_NO_WRITE='1')
            self.assertEqual(self.cache_snapshot(), snapshot)
            self.assertEqual(self.path.read_bytes(), raw)

    def test_cache_invalid_envelope_and_complete_record_preserve_every_node(self):
        unknown = bytearray.fromhex(self.encoded[1])
        unknown[4:6] = (3).to_bytes(2, 'big')
        unknown[-4:] = zlib.crc32(unknown[:-4]).to_bytes(4, 'big')
        for raw in [b'{bad}', b'[]', b'{"model":"a","model":"b"}', b'{"x":{}}',
                    b'{"x":"a"}\0junk', b'{"lx06_extension_intent_v1":""}',
                    b'{"lx06_extension_intent_v1":"bad"}',
                    b'{"lx06_extension_intent_v1":"'+unknown.hex().encode()+b'"}']:
            self.record(raw);self.cache_seed(reset=True)
            snapshot = self.cache_snapshot()
            self.cache_forget(binary=self.cache_iofault, RHC_TEST_NO_WRITE='1')
            self.assertEqual((self.path.read_bytes(), self.cache_snapshot()), (raw, snapshot))

    def test_cache_missing_owner_absent_record_and_absent_cache_still_refuse(self):
        self.cache_seed();snapshot = self.cache_snapshot()
        for binary, mode in [(self.cache_unbound, None), (self.binary, 'missing'), (self.binary, 'deny')]:
            self.assertFalse(self.path.exists())
            self.cache_forget(binary=binary, **({} if mode is None else dict(RHF_TEST_OWNER=mode)))
            self.assertEqual(self.cache_snapshot(), snapshot)
        self.record(b'{"model":"kept"}')
        parked = self.cache.with_name(self.cache.name+'-parked')
        self.cache.rename(parked)
        try:
            self.cache_forget(binary=self.cache_unbound)
            self.cache_forget(RHF_TEST_OWNER='deny')
            self.cache_forget(rc=0)
            self.assertFalse(self.cache.exists())
            self.pending_record(2);self.cache_forget()
        finally:
            parked.rename(self.cache)

    def test_cache_clean_8192_record_unchanged_existing_reset_is_idempotent(self):
        raw = b'{"opaque":"'+b'x'*(8192-13)+b'"}'
        self.assertEqual(len(raw), 8192)
        for reset in (False, True):
            self.record(raw);inode = self.path.stat().st_ino
            self.cache_seed(reset=reset)
            reset_inode = (self.cache/'dynamic.reset').stat().st_ino if reset else None
            self.cache_forget(rc=0)
            self.assertEqual((self.path.read_bytes(), self.path.stat().st_ino), (raw, inode))
            self.assertEqual(self.cache_snapshot().keys(), {'dynamic.reset'})
            if reset:
                self.assertEqual((self.cache/'dynamic.reset').stat().st_ino, reset_inode)
            self.cache_forget(rc=0)

    def test_cache_cancel_source_lock_and_binding_changes_before_first_mutation(self):
        for mode in ('deny', 'cancel_second', 'revoke_binding', 'replace_record', 'replace_lock'):
            self.record(b'{"model":"kept"}');self.cache_seed()
            snapshot = self.cache_snapshot()
            try:
                self.cache_forget(binary=self.cache_iofault, RHF_TEST_OWNER=mode, RHC_TEST_NO_WRITE='1')
                self.assertEqual(self.cache_snapshot(), snapshot)
                self.assertEqual(self.path.read_bytes(), b'{"model":"external"}' if mode == 'replace_record' else b'{"model":"kept"}')
            finally:
                saved = self.store/'.saved-lock'
                if saved.exists():
                    (self.store/'.lock').unlink();saved.rename(self.store/'.lock')
        for mode in ('cancel_before_first', 'cache_environment_changed', 'cache_changed'):
            self.record(b'{}');self.cache_seed();snapshot = self.cache_snapshot()
            self.cache_forget(binary=self.cache_iofault, RHC_TEST_OWNER=mode, RHC_TEST_NO_WRITE='1')
            self.assertEqual((self.cache/'dynamic.json').read_bytes(), snapshot['dynamic.json'][0])
            self.assertEqual((self.cache/'dynamic.new').read_bytes(), b'external cache' if mode == 'cache_changed' else snapshot['dynamic.new'][0])
            self.assertFalse((self.cache/'dynamic.reset').exists())

    def test_cache_partial_cancellation_or_new_responsibility_is_not_rolled_back(self):
        for mode in ('cancel_after_first', 'pending_after_first'):
            self.record(b'{"model":"kept"}');self.cache_seed()
            result = self.cache_forget(rc=3, RHC_TEST_OWNER=mode)
            self.assertEqual(result, {'message':'cache_mutation_incomplete'})
            self.assertFalse((self.cache/'dynamic.json').exists())
            self.assertEqual((self.cache/'dynamic.new').read_bytes(), b'partial cache')
            self.assertFalse((self.cache/'dynamic.reset').exists())
            if mode == 'pending_after_first':
                self.assertIn('lx06_extension_intent_v1', self.stored())
            else:
                self.assertEqual(self.stored(), {'model':'kept'})

    def test_cache_syscall_first_second_unlink_and_create_failures_never_retry(self):
        for failure, rc in [('1', 2), ('2', 3), ('create', 3)]:
            self.record(b'{}');self.cache_seed()
            env = dict(RHC_TEST_CREATE_FAIL='1') if failure == 'create' else dict(RHC_TEST_UNLINK_FAIL=failure)
            result = self.cache_forget(rc=rc, binary=self.cache_iofault, **env)
            self.assertEqual((self.cache/'dynamic.json').exists(), failure == '1')
            self.assertEqual((self.cache/'dynamic.new').exists(), failure != 'create')
            self.assertFalse((self.cache/'dynamic.reset').exists())
            self.assertEqual(self.path.read_bytes(), b'{}')
            if rc == 3:
                self.assertEqual(result, {'message':'cache_mutation_incomplete'})

    def test_cache_competing_original_lock_and_missing_store_do_not_mutate(self):
        self.record(b'{}');self.cache_seed();snapshot = self.cache_snapshot()
        with (self.store/'.lock').open('w') as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            self.cache_forget(binary=self.cache_iofault, RHC_TEST_NO_WRITE='1')
            self.assertEqual(self.cache_snapshot(), snapshot)
        parked = self.work/'cache-forget-parked-store'
        self.store.rename(parked)
        try:
            self.cache_forget(binary=self.cache_iofault, RHC_TEST_NO_WRITE='1')
            self.assertFalse(self.store.exists())
            self.assertEqual(self.cache_snapshot(), snapshot)
        finally:
            parked.rename(self.store)
        self.cache_forget(rc=0)

    def test_cache_unsafe_nodes_refuse_before_any_original_unlink(self):
        self.record(b'{}')
        target = self.work/'cache-synthetic-target'
        target.write_bytes(b'untouched');target.chmod(0o600)
        for name in ('dynamic.json', 'dynamic.new', 'dynamic.reset'):
            for kind in ('mode', 'symlink', 'hardlink', 'fifo', 'directory', 'oversize'):
                self.cache_seed();path = self.cache/name
                if path.exists():
                    path.unlink()
                if kind == 'symlink': path.symlink_to(target)
                elif kind == 'hardlink': os.link(target, path)
                elif kind == 'fifo': os.mkfifo(path, 0o600)
                elif kind == 'directory': path.mkdir(mode=0o700)
                else:
                    path.write_bytes(b'x'*(50000 if kind == 'oversize' else 1))
                    path.chmod(0o644 if kind == 'mode' else 0o600)
                self.cache_forget(binary=self.cache_iofault, RHC_TEST_NO_WRITE='1')
                self.assertTrue(path.exists())
                self.assertEqual(self.path.read_bytes(), b'{}')
        self.assertEqual(target.read_bytes(), b'untouched')

    def test_cache_directory_identity_and_permissions_are_rechecked(self):
        self.record(b'{}');self.cache_seed();snapshot = self.cache_snapshot()
        parked = self.cache.with_name(self.cache.name+'-parked')
        try:
            self.cache_forget(binary=self.cache_iofault, RHC_TEST_OWNER='cache_directory_changed', RHC_TEST_NO_WRITE='1')
            self.assertEqual(list(self.cache.iterdir()), [])
        finally:
            if parked.exists():
                self.cache.rmdir();parked.rename(self.cache)
        self.assertEqual(self.cache_snapshot(), snapshot)
        for path, normal in [(self.cache, 0o700), (self.store, 0o700), (self.cache_root, 0o755)]:
            path.chmod(0o755 if normal == 0o700 else 0o777)
            try:
                self.cache_forget(binary=self.cache_iofault, RHC_TEST_NO_WRITE='1')
                self.assertEqual(self.cache_snapshot(), snapshot)
            finally:
                path.chmod(normal)

    def test_cache_unsafe_settings_nodes_and_overflow_do_not_delete_cache(self):
        self.cache_seed();snapshot = self.cache_snapshot()
        target = self.work/'cache-settings-synthetic-target'
        target.write_bytes(b'{}');target.chmod(0o600)
        for kind in ('mode', 'symlink', 'hardlink', 'fifo', 'directory', 'oversize'):
            if kind == 'symlink': self.path.symlink_to(target)
            elif kind == 'hardlink': os.link(target, self.path)
            elif kind == 'fifo': os.mkfifo(self.path, 0o600)
            elif kind == 'directory': self.path.mkdir(mode=0o700)
            else:
                self.record(b'{"pad":"'+b'x'*8192+b'"}' if kind == 'oversize' else b'{}')
                if kind == 'mode': self.path.chmod(0o644)
            self.cache_forget(binary=self.cache_iofault, RHC_TEST_NO_WRITE='1')
            self.assertTrue(self.path.exists())
            self.assertEqual(self.cache_snapshot(), snapshot)
            self.path.rmdir() if kind == 'directory' else self.path.unlink()
        self.assertEqual(target.read_bytes(), b'{}')

    def test_cache_materializer_pins_seams_paths_and_fixture_guard(self):
        p = self.cache_preparer
        helper, dest = self.work/'script-settings.c', self.work/'cache-forget-invalid'
        old = p.PINS['extract-helper-cache-forget.py']
        try:
            p.PINS['extract-helper-cache-forget.py'] = '0'*64
            with self.assertRaisesRegex(ValueError, 'dependency drift'):
                p.prepare(helper, dest)
            self.assertFalse(dest.exists())
        finally:
            p.PINS['extract-helper-cache-forget.py'] = old
        with self.assertRaises(ValueError): p.prepare(helper, self.work/'cache-forget')
        alias = self.work/'cache-forget-helper-link.c';alias.symlink_to(helper)
        with self.assertRaises(ValueError): p.prepare(alias, dest)
        bad = self.work/'cache-forget-drift.c'
        bad.write_text(helper.read_text().replace('ext_cache_forget(cachedir)', 'ext_cache_forget(-1)'))
        with self.assertRaisesRegex(ValueError, 'cache-forget seam'): p.prepare(bad, dest)
        self.assertFalse(dest.exists())
        run = subprocess.run([*self.flags, '-ULX06_EXTENSION_HELPER_CACHE_FORGET_FIXTURE',
            self.composition['helper'], *self.sources[1:], '-o', str(self.work/'cache-must-not-build')],
            capture_output=True, text=True)
        self.assertNotEqual(run.returncode, 0)
        self.assertIn('helper cache forget integration is fixture-only', run.stderr)

    def test_cache_native_original_main_normal_and_sanitized_cycles(self):
        self.cache_seed()
        for binary in (self.binary, self.sanitized):
            run = subprocess.run([str(binary), '--fixture-cache-forget-cycles', str(self.script)],
                capture_output=True, text=True, timeout=30, env=dict(os.environ,
                    LX06_EXTENSION_DIR=str(self.cache), ASAN_OPTIONS='detect_leaks=1:halt_on_error=1',
                    UBSAN_OPTIONS='halt_on_error=1'))
            self.assertEqual((run.returncode, run.stderr), (0, ''), run.stdout+run.stderr)
            self.assertIn('helper_cache_forget_native pending=80 invalid=40 cleared=40 fd_stable=1', run.stdout)
            self.cache_native.append(dict(binary=binary.name, exit_code=run.returncode,
                stdout=run.stdout, stderr=run.stderr))


if __name__ == '__main__':
    unittest.main()

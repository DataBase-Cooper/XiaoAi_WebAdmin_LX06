"""Original CTL save/restore share the unresolved-responsibility gate; host only."""
import fcntl
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import unittest
import zlib

import test_extension_helper_run_draft as prior

DRAFT = prior.DRAFT


class ExtensionHelperCtl(prior.ExtensionHelperRun):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        spec = importlib.util.spec_from_file_location('helper_ctl_prepare', DRAFT/'prepare-extension-helper-ctl.py')
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        cls.ctl_preparer = module
        cls.ctl_before = cls.binary
        cls.composition = module.prepare(cls.work/'script-settings.c', cls.work/'ctl')
        cls.flags = cls.flags[:1]+cls.composition['flags']+cls.flags[1:]
        cls.sources = [str(DRAFT/'test-extension-helper-ctl.c'), *cls.sources[1:]]
        cls.flags += ['-Wl,--wrap=renameat', '-Wl,--wrap=fsync']
        cls.binary = cls.work/'ctl-helper'
        cls.compile([*cls.flags, *cls.sources, '-o', str(cls.binary)])
        cls.ctl_unbound = cls.work/'ctl-unbound'
        cls.compile([*cls.flags[:-4], cls.composition['helper'], *cls.sources[1:], '-o', str(cls.ctl_unbound)])
        cls.sanitized = cls.work/'ctl-sanitized'
        cls.compile([*cls.flags, '-fsanitize=address,undefined', '-fno-omit-frame-pointer',
            '-g', '-no-pie', *cls.sources, '-o', str(cls.sanitized)])
        cls.ctl_native = []

    @classmethod
    def tearDownClass(cls):
        report = os.environ.get('LX06_EXTENSION_HELPER_CTL_REPORT')
        if report:
            generated_dir = Path(report).parent/'generated'
            generated_dir.mkdir(exist_ok=True)
            for name in ('reserved-script-settings.generated.c', 'save-mutation-gate.generated.h',
                         'helper-ctl.generated.h', 'ctl-inherited-driver.generated.h'):
                (generated_dir/name).write_bytes((cls.work/'ctl'/name).read_bytes())
            paths = [cls.binary, cls.ctl_before, cls.ctl_unbound, cls.sanitized]
            Path(report).write_text(json.dumps(dict(methods=cls.results, compile_commands=cls.commands,
                artifacts={p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in paths},
                composition=cls.composition, native=cls.ctl_native, inherited_run_native=cls.run_native,
                inherited_cache_native=cls.cache_native, inherited_save_native=cls.save_native,
                inherited_forget_native=cls.forget_native, inherited_parser_native=cls.native,
                fixture_only=True, production_integrated=False,
                scope=['forget', 'ordinary save', 'forget-options', 'run', 'ctl-save', 'ctl-restore']), indent=2)+'\n')
        # Parent report writers are opt-in and remain unchanged.
        super().tearDownClass()

    def ctl(self, restoring=False, rc=2, binary=None, values=None, **env):
        data = dict(version=1, keys=['LX06-DEMO-CTL']) if restoring else dict(
            version=1, values=values or {'LX06-DEMO-CTL':'synthetic => go'})
        return self.invoke('ctl-restore' if restoring else 'ctl-save', data, rc=rc,
            binary=binary, env=dict(os.environ, **env))

    def test_sanitized_helper_and_io_failure_statuses(self):
        # Exercise every original assertion against the NEW gated helper.
        # That test supplies its own syscall wrappers for the fault binary;
        # its first sanitized build needs no wrappers for these two syscalls.
        flags = self.flags
        self.flags = [f for f in flags if f not in ('-Wl,--wrap=renameat', '-Wl,--wrap=fsync')]
        self.flags += ['-DRHCTL_TEST_EXTERNAL_IO']
        try: super().test_sanitized_helper_and_io_failure_statuses()
        finally: self.flags = flags

    def test_ctl_pending_both_versions_previous_helper_really_edits_and_restores(self):
        for version in (1, 2):
            self.pending_record(version)
            self.ctl(rc=0, binary=self.ctl_before)
            self.assertIn('lx06_ctl_v1', self.stored())
            self.assertEqual(self.stored()['lx06_extension_intent_v1'], self.encoded[version])
            raw = self.path.read_bytes();inode = self.path.stat().st_ino
            for restoring in (False, True):
                for binary in (self.binary, self.sanitized):
                    self.ctl(restoring, binary=binary, RHCTL_TEST_NO_WRITE='1')
                    self.assertEqual((self.path.read_bytes(), self.path.stat().st_ino), (raw, inode))
            self.ctl(True, rc=0, binary=self.ctl_before)
            self.assertNotIn('lx06_ctl_v1', self.stored())
            self.assertEqual(self.stored()['lx06_extension_intent_v1'], self.encoded[version])

    def test_ctl_noop_and_target_absence_do_not_bypass_pending(self):
        for version in (1, 2):
            raw = self.pending_record(version);inode = self.path.stat().st_ino
            self.ctl(True, RHCTL_TEST_NO_WRITE='1')
            self.ctl(rc=0, binary=self.ctl_before)
            raw = self.path.read_bytes();inode = self.path.stat().st_ino
            self.ctl(RHCTL_TEST_NO_WRITE='1')
            self.assertEqual((self.path.read_bytes(), self.path.stat().st_ino), (raw, inode))
            self.assert_no_temporary()

    def test_ctl_invalid_full_record_envelopes_and_crc_correct_unknown_version(self):
        unknown = bytearray.fromhex(self.encoded[1]);unknown[4:6] = (3).to_bytes(2, 'big')
        unknown[-4:] = zlib.crc32(unknown[:-4]).to_bytes(4, 'big')
        for raw in [b'{bad}', b'[]', b'{"x":{}}', b'{"model":"a","model":"b"}',
                    b'{"x":"a"}\0junk', b'{"lx06_ctl_v1":"bad"}',
                    b'{"lx06_extension_intent_v1":""}', b'{"lx06_extension_intent_v1":"bad"}',
                    b'{"lx06_extension_intent_v1":"'+unknown.hex().encode()+b'"}',
                    b'{"pad":"'+b'x'*8192+b'"}']:
            self.record(raw);inode = self.path.stat().st_ino
            for restoring in (False, True):
                self.ctl(restoring, RHCTL_TEST_NO_WRITE='1')
                self.assertEqual((self.path.read_bytes(), self.path.stat().st_ino), (raw, inode))
                self.assert_no_temporary()

    def test_ctl_missing_owner_and_missing_store_do_not_initialize_or_create_lock(self):
        lock = self.store/'.lock';saved = self.store/'.ctl-saved-lock'
        existed = lock.exists()
        if existed: lock.rename(saved)
        try:
            for record in (None, b'{}'):
                if record is not None: self.record(record)
                for restoring in (False, True):
                    for binary, env in [(self.ctl_unbound, {}), (self.binary, {'RHF_TEST_OWNER':'missing'})]:
                        self.ctl(restoring, binary=binary, RHCTL_TEST_NO_WRITE='1', **env)
                        self.assertFalse(lock.exists())
                        self.assertEqual(self.path.read_bytes() if self.path.exists() else None, record)
        finally:
            if existed: saved.rename(lock)
        parked = self.work/'ctl-parked-store';self.store.rename(parked)
        try:
            for restoring in (False, True):
                for binary in (self.binary, self.ctl_unbound):
                    self.ctl(restoring, binary=binary)
                    self.assertFalse(self.store.exists())
        finally: parked.rename(self.store)

    def test_ctl_original_lock_competition_directory_mode_and_identity_refuse(self):
        self.record(b'{"model":"kept"}')
        for restoring in (False, True):
            with (self.store/'.lock').open('w') as lock:
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
                self.ctl(restoring, RHCTL_TEST_NO_WRITE='1')
            self.store.chmod(0o755)
            try: self.ctl(restoring, RHCTL_TEST_NO_WRITE='1')
            finally: self.store.chmod(0o700)
            self.ctl(restoring, RHF_TEST_OWNER='replace_lock', RHCTL_TEST_NO_WRITE='1')
            (self.store/'.lock').unlink();(self.store/'.saved-lock').rename(self.store/'.lock')
            self.assertEqual(self.path.read_bytes(), b'{"model":"kept"}')

    def test_ctl_source_binding_and_cancellation_rechecked_before_edit(self):
        for restoring in (False, True):
            for mode in ('deny', 'cancel_second', 'revoke_binding', 'replace_record'):
                self.record(b'{"model":"kept"}')
                self.ctl(restoring, RHF_TEST_OWNER=mode, RHCTL_TEST_NO_WRITE='1')
                self.assertEqual(self.path.read_bytes(), b'{"model":"external"}' if mode == 'replace_record' else b'{"model":"kept"}')
                self.assert_no_temporary()

    def test_ctl_final_guard_cancellation_or_new_responsibility_preserves_fact(self):
        for restoring in (False, True):
            for mode in ('cancel_before_rename', 'pending_before_rename'):
                self.record(b'{"model":"kept"}')
                if restoring: self.ctl(rc=0)
                raw = self.path.read_bytes()
                self.ctl(restoring, RHCTL_TEST_OWNER=mode)
                if mode == 'cancel_before_rename': self.assertEqual(self.path.read_bytes(), raw)
                else: self.assertEqual(self.stored()['lx06_extension_intent_v1'], self.encoded[2])
                self.assert_no_temporary()

    def test_ctl_clean_original_merge_restore_order_and_noop_retain_raw_secrets(self):
        raw = b'{"model":"kept","opaque":"fixture_opaque_\\u0078","removed":"\\u0061"}'
        self.record(raw)
        view = self.ctl(rc=0, values={'LX06-DEMO-CTL':'second => stop\nfirst => start',
            'LX06-LOCAL-CHANNEL':'', '小爱通道唤醒词':''})
        self.assertEqual(self.app(view)['rows'], ['second => stop', 'first => start'])
        self.assertIn(b'"opaque":"fixture_opaque_\\u0078"', self.path.read_bytes())
        self.assertIn(b'"removed":"\\u0061"', self.path.read_bytes())
        self.ctl(True, rc=0)
        self.assertEqual(json.loads(self.stored()['lx06_ctl_v1']), {'LX06-LOCAL-CHANNEL':'', '小爱通道唤醒词':''})
        before = self.path.read_bytes();inode = self.path.stat().st_ino
        self.ctl(True, rc=0, RHCTL_TEST_NO_WRITE='1')
        self.assertEqual((self.path.read_bytes(), self.path.stat().st_ino), (before, inode))
        self.restore(['LX06-LOCAL-CHANNEL', '小爱通道唤醒词'])
        self.assertEqual(self.path.read_bytes(), raw)

    def test_ctl_absent_record_with_bound_owner_and_clean_noop_preserves_absence(self):
        self.ctl(True, rc=0, RHCTL_TEST_NO_WRITE='1')
        self.assertFalse(self.path.exists())
        self.ctl(rc=0)
        self.assertIn('lx06_ctl_v1', self.stored())
        self.ctl(True, rc=0)
        self.assertEqual(self.path.read_bytes(), b'{}')

    def test_ctl_full_8192_noop_and_overflow_use_complete_encoded_budget(self):
        raw = b'{"pad":"'+b'x'*(8192-10)+b'"}'
        self.assertEqual(len(raw), 8192);self.record(raw);inode = self.path.stat().st_ino
        self.ctl(True, rc=0, RHCTL_TEST_NO_WRITE='1')
        self.ctl(RHCTL_TEST_NO_WRITE='1')
        self.assertEqual((self.path.read_bytes(), self.path.stat().st_ino), (raw, inode))
        self.assert_no_temporary()

    def test_ctl_unsafe_record_and_lock_nodes_refuse_without_touching_targets(self):
        target = self.work/'ctl-node-target';target.write_bytes(b'{}');target.chmod(0o600)
        lock = self.store/'.lock';saved = self.store/'.ctl-saved-node-lock'
        existed = lock.exists()
        if existed: lock.rename(saved)
        try:
            for node in (self.path, lock):
                if node == lock: self.record(b'{}')
                for kind in ('mode', 'symlink', 'hardlink', 'fifo', 'directory'):
                    if kind == 'symlink': node.symlink_to(target)
                    elif kind == 'hardlink': os.link(target, node)
                    elif kind == 'fifo': os.mkfifo(node, 0o600)
                    elif kind == 'directory': node.mkdir(mode=0o700)
                    else: node.write_bytes(b'{}');node.chmod(0o644)
                    for restoring in (False, True): self.ctl(restoring, RHCTL_TEST_NO_WRITE='1')
                    self.assertTrue(node.exists())
                    node.rmdir() if kind == 'directory' else node.unlink()
                if node == self.path: lock.unlink(missing_ok=True)
            self.assertEqual((target.read_bytes(), self.path.read_bytes()), (b'{}', b'{}'))
        finally:
            lock.unlink(missing_ok=True)
            if existed: saved.rename(lock)

    def test_ctl_writer_faults_preserve_before_rename_and_report_uncertainty_after(self):
        for restoring in (False, True):
            for fault, rc in [('RHCTL_TEST_FILE_FSYNC_FAIL', 2), ('RHCTL_TEST_RENAME_FAIL', 2),
                              ('RHCTL_TEST_DIR_FSYNC_FAIL', 3)]:
                self.record(b'{"model":"kept"}')
                if restoring: self.ctl(rc=0)
                raw = self.path.read_bytes();inode = self.path.stat().st_ino
                out = self.ctl(restoring, rc=rc, **{fault:'1'})
                if rc == 3:
                    self.assertEqual(out, {'message':'durability_uncertain'})
                    self.assertNotEqual(self.path.stat().st_ino, inode)
                    self.assertEqual('lx06_ctl_v1' in self.stored(), not restoring)
                else: self.assertEqual((self.path.read_bytes(), self.path.stat().st_ino), (raw, inode))
                self.assert_no_temporary()

    def test_ctl_show_remains_readonly_unbound_and_hides_pending_bytes(self):
        raw = self.pending_record(2);inode = self.path.stat().st_ino
        out = self.invoke('ctl-show', binary=self.ctl_unbound)
        self.assertEqual(out['status'], 'offline_unverified')
        self.assertNotIn('lx06_extension_intent_v1', json.dumps(out))
        self.assertEqual((self.path.read_bytes(), self.path.stat().st_ino), (raw, inode))

    def test_ctl_materializer_seams_pins_paths_and_fixture_guard(self):
        p = self.ctl_preparer;helper = self.work/'script-settings.c';dest = self.work/'ctl-invalid'
        key = 'ctl-helper.inc';old = p.PINS[key]
        try:
            p.PINS[key] = '0'*64
            with self.assertRaisesRegex(ValueError, 'dependency drift'): p.prepare(helper, dest)
            self.assertFalse(dest.exists())
        finally: p.PINS[key] = old
        with self.assertRaises(ValueError): p.prepare(helper, self.work/'ctl')
        alias = self.work/'ctl-helper-link.c';alias.symlink_to(helper)
        with self.assertRaises(ValueError): p.prepare(alias, dest)
        bad = self.work/'ctl-drift.c';bad.write_text(helper.read_text().replace('"ctl-helper.inc"', '"changed.inc"'))
        with self.assertRaisesRegex(ValueError, 'CTL seam'): p.prepare(bad, dest)
        self.assertFalse(dest.exists())
        run = subprocess.run([*self.flags[:-4], '-ULX06_EXTENSION_HELPER_CTL_FIXTURE',
            self.composition['helper'], *self.sources[1:], '-o', str(self.work/'ctl-must-not-build')], capture_output=True, text=True)
        self.assertNotEqual(run.returncode, 0)
        self.assertIn('helper CTL integration is fixture-only', run.stderr)

    def test_ctl_native_original_main_normal_and_sanitized_cycles(self):
        for binary in (self.binary, self.sanitized):
            run = subprocess.run([str(binary), '--fixture-ctl-cycles', str(self.script)],
                capture_output=True, text=True, timeout=30, env=dict(os.environ,
                    ASAN_OPTIONS='detect_leaks=1:halt_on_error=1', UBSAN_OPTIONS='halt_on_error=1'))
            self.assertEqual((run.returncode, run.stderr), (0, ''), run.stdout+run.stderr)
            self.assertEqual(run.stdout, 'helper_ctl_native pending=160 invalid=80 clean=80 fd_stable=1\n')
            self.ctl_native.append(dict(binary=binary.name, exit_code=run.returncode, stdout=run.stdout, stderr=run.stderr))


if __name__ == '__main__':
    unittest.main()

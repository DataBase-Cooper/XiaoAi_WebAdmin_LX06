"""Original run must not launch through unresolved extension responsibility."""
import fcntl
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import unittest
import zlib

import test_extension_helper_cache_forget_draft as prior

DRAFT = Path(__file__).resolve().parents[5]/'docs/plan/parallel-evidence/a/settings-draft'


class ExtensionHelperRun(prior.ExtensionHelperCacheForget):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        spec = importlib.util.spec_from_file_location('helper_run_prepare', DRAFT/'prepare-extension-helper-run.py')
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        cls.run_preparer = module
        cls.run_before = cls.binary
        cls.composition = module.prepare(cls.work/'script-settings.c', cls.work/'run')
        cls.flags = cls.flags[:1]+cls.composition['flags']+cls.flags[1:]
        cls.sources = [str(DRAFT/'test-extension-helper-run.c'), *cls.sources[1:]]
        cls.flags += ['-Wl,--wrap=execvp', '-Wl,--wrap=setenv']
        cls.binary = cls.work/'run-helper'
        cls.compile([*cls.flags, *cls.sources, '-o', str(cls.binary)])
        cls.run_unbound = cls.work/'run-unbound'
        # Unbound original main has no driver, hence no wrapper functions.
        cls.compile([*cls.flags[:-2], cls.composition['helper'], *cls.sources[1:], '-o', str(cls.run_unbound)])
        cls.sanitized = cls.work/'run-sanitized'
        cls.compile([*cls.flags, '-fsanitize=address,undefined', '-fno-omit-frame-pointer',
            '-g', '-no-pie', *cls.sources, '-o', str(cls.sanitized)])
        cls.run_native = []

    @classmethod
    def tearDownClass(cls):
        report = os.environ.get('LX06_HELPER_RUN_REPORT')
        if report:
            paths = [cls.binary, cls.run_before, cls.run_unbound, cls.sanitized]
            generated_dir = Path(report).parent/'generated'
            generated_dir.mkdir(exist_ok=True)
            for name in ('reserved-script-settings.generated.c', 'save-mutation-gate.generated.h',
                         'helper-run.generated.h', 'run-inherited-driver.generated.h'):
                (generated_dir/name).write_bytes((cls.work/'run'/name).read_bytes())
            Path(report).write_text(json.dumps(dict(methods=cls.results, compile_commands=cls.commands,
                artifacts={p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in paths},
                composition=cls.composition, native=cls.run_native, inherited_cache_native=cls.cache_native,
                inherited_save_native=cls.save_native, inherited_forget_native=cls.forget_native,
                inherited_parser_native=cls.native,
                fixture_only=True, production_integrated=False,
                scope=['forget', 'ordinary save', 'forget-options', 'run']), indent=2)+'\n')
        super().tearDownClass()

    def launch(self, rc=2, binary=None, command=None, **env):
        marker = self.work/'run-must-not-execute'
        marker.unlink(missing_ok=True)
        run = subprocess.run([str(binary or self.binary), 'run', str(self.script),
            *(command or ['/usr/bin/touch', str(marker)])], capture_output=True, timeout=10,
            env=dict(os.environ, **env))
        self.assertEqual(run.returncode, rc, run.stdout+run.stderr)
        self.assertEqual(run.stdout, b'')
        self.assertIn(run.stderr, (b'', b'script-settings: invalid or unavailable configuration; not starting session\n'))
        if rc == 2:
            self.assertFalse(marker.exists())
        return marker

    def test_run_pending_v1_v2_previous_helper_really_launches(self):
        for version in (1, 2):
            raw = self.pending_record(version);inode = self.path.stat().st_ino
            self.assertTrue(self.launch(rc=0, binary=self.run_before).exists())
            for binary in (self.binary, self.sanitized):
                self.launch(binary=binary, RHR_TEST_NO_EXEC='1', RHR_TEST_NO_EXPORT='1')
                self.assertEqual((self.path.read_bytes(), self.path.stat().st_ino), (raw, inode))

    def test_run_malformed_full_record_envelopes_and_crc_correct_unknown_version(self):
        unknown = bytearray.fromhex(self.encoded[1]);unknown[4:6] = (3).to_bytes(2, 'big')
        unknown[-4:] = zlib.crc32(unknown[:-4]).to_bytes(4, 'big')
        for raw in [b'{bad}', b'[]', b'{"model":"a","model":"b"}', b'{"x":{}}',
                    b'{"x":"a"}\0junk', b'{"lx06_extension_intent_v1":""}',
                    b'{"lx06_extension_intent_v1":"bad"}',
                    b'{"lx06_extension_intent_v1":"'+self.encoded[2][:-2].encode()+b'"}',
                    b'{"lx06_extension_intent_v1":"'+unknown.hex().encode()+b'"}',
                    b'{"pad":"'+b'x'*8192+b'"}']:
            self.record(raw);inode = self.path.stat().st_ino
            self.launch(RHR_TEST_NO_EXEC='1', RHR_TEST_NO_EXPORT='1')
            self.assertEqual((self.path.read_bytes(), self.path.stat().st_ino), (raw, inode))

    def test_run_missing_owner_and_absence_never_grant_launch_or_initialize(self):
        for record in (None, b'{}'):
            if record is not None: self.record(record)
            for binary, mode in [(self.run_unbound, None), (self.binary, 'missing'), (self.binary, 'deny')]:
                self.launch(binary=binary, RHR_TEST_NO_EXEC='1', RHR_TEST_NO_EXPORT='1',
                    **({} if mode is None else dict(RHF_TEST_OWNER=mode)))
            self.assertEqual(self.path.read_bytes() if self.path.exists() else None, record)
        parked = self.work/'run-parked-store';self.store.rename(parked)
        try:
            for binary in (self.binary, self.run_unbound):
                self.launch(binary=binary, RHR_TEST_NO_EXEC='1', RHR_TEST_NO_EXPORT='1')
                self.assertFalse(self.store.exists())
        finally:
            parked.rename(self.store)

    def test_run_original_lock_competition_permissions_and_identity_refuse(self):
        self.record(b'{"model":"kept"}')
        with (self.store/'.lock').open('w') as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            self.launch(RHR_TEST_NO_EXEC='1', RHR_TEST_NO_EXPORT='1')
        self.store.chmod(0o755)
        try: self.launch(RHR_TEST_NO_EXEC='1', RHR_TEST_NO_EXPORT='1')
        finally: self.store.chmod(0o700)
        self.launch(RHF_TEST_OWNER='replace_lock', RHR_TEST_NO_EXEC='1', RHR_TEST_NO_EXPORT='1')
        (self.store/'.lock').unlink();(self.store/'.saved-lock').rename(self.store/'.lock')
        self.assertEqual(self.path.read_bytes(), b'{"model":"kept"}')
        self.assertTrue(self.launch(rc=0).exists())

    def test_run_source_binding_and_cancel_checks_before_environment_projection(self):
        for mode in ('deny', 'cancel_second', 'revoke_binding', 'replace_record'):
            self.record(b'{"model":"kept"}')
            self.launch(RHF_TEST_OWNER=mode, RHR_TEST_NO_EXEC='1', RHR_TEST_NO_EXPORT='1')
            self.assertEqual(self.path.read_bytes(), b'{"model":"external"}' if mode == 'replace_record' else b'{"model":"kept"}')

    def test_run_final_guard_after_exports_cancels_or_detects_new_responsibility(self):
        for mode in ('cancel_before_exec', 'pending_before_exec'):
            self.record(b'{"model":"kept","opaque":"fixture_opaque"}')
            self.launch(RHR_TEST_OWNER=mode, RHR_TEST_NO_EXEC='1')
            self.assertEqual('lx06_extension_intent_v1' in self.stored(), mode == 'pending_before_exec')

    def test_run_original_environment_projection_ctl_and_cloexec_lock_release(self):
        self.record(b'{"model":"user model","opaque":"fixture_opaque_\\u0078","retired":"kept"}')
        self.save({'LX06-DEMO-CTL':'synthetic => go'})
        raw = self.path.read_bytes();inode = self.path.stat().st_ino
        code = ("import os,fcntl;from pathlib import Path;"
            "assert os.environ['DEMO_MODEL']=='user model';"
            "assert os.environ['DEMO_OPAQUE']=='fixture_opaque_x';"
            "assert 'lx06_ctl_v1' not in os.environ;"
            "assert 'lx06_extension_intent_v1' not in os.environ;"
            "p=Path(os.environ['RHR_TEST_STORE']);"
            "targets=[os.readlink('/proc/self/fd/'+n) for n in os.listdir('/proc/self/fd') if os.path.exists('/proc/self/fd/'+n)];"
            "assert not any(t.startswith(str(p)) for t in targets);"
            "f=(p/'.lock').open('w');fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)")
        for binary in (self.binary, self.sanitized):
            self.launch(rc=0, binary=binary, command=['/usr/bin/python3', '-c', code], RHR_TEST_STORE=str(self.store))
        self.assertEqual((self.path.read_bytes(), self.path.stat().st_ino), (raw, inode))

    def test_run_clean_8192_and_absent_record_do_not_persist_script_defaults(self):
        raw = b'{"removed":"'+b'x'*(8192-14)+b'"}'
        self.assertEqual(len(raw), 8192)
        for record in (raw, None):
            if record is None: self.path.unlink(missing_ok=True)
            else: self.record(record)
            code = "import os;assert os.environ['DEMO_MODEL']=='inherited';assert os.environ['DEMO_OPAQUE']=='inherited_opaque'"
            self.launch(rc=0, command=['/usr/bin/python3', '-c', code], DEMO_MODEL='inherited', DEMO_OPAQUE='inherited_opaque')
            self.assertEqual(self.path.read_bytes() if self.path.exists() else None, record)

    def test_run_unsafe_settings_nodes_never_export_or_exec(self):
        target = self.work/'run-synthetic-target';target.write_bytes(b'{}');target.chmod(0o600)
        for kind in ('mode', 'symlink', 'hardlink', 'fifo', 'directory'):
            if kind == 'symlink': self.path.symlink_to(target)
            elif kind == 'hardlink': os.link(target, self.path)
            elif kind == 'fifo': os.mkfifo(self.path, 0o600)
            elif kind == 'directory': self.path.mkdir(mode=0o700)
            else: self.record(b'{}');self.path.chmod(0o644)
            self.launch(RHR_TEST_NO_EXEC='1', RHR_TEST_NO_EXPORT='1')
            self.assertTrue(self.path.exists())
            self.path.rmdir() if kind == 'directory' else self.path.unlink()
        self.assertEqual(target.read_bytes(), b'{}')

    def test_run_unsafe_lock_nodes_and_missing_owner_never_create_lock(self):
        self.record(b'{}');lock = self.store/'.lock';saved = self.store/'.run-saved-lock'
        existed = lock.exists()
        if existed: lock.rename(saved)
        target = self.work/'run-lock-target';target.write_bytes(b'');target.chmod(0o600)
        try:
            self.launch(binary=self.run_unbound)
            self.assertFalse(lock.exists())
            for kind in ('mode', 'symlink', 'hardlink', 'fifo', 'directory'):
                if kind == 'symlink': lock.symlink_to(target)
                elif kind == 'hardlink': os.link(target, lock)
                elif kind == 'fifo': os.mkfifo(lock, 0o600)
                elif kind == 'directory': lock.mkdir(mode=0o700)
                else: lock.write_bytes(b'');lock.chmod(0o644)
                self.launch(RHR_TEST_NO_EXEC='1', RHR_TEST_NO_EXPORT='1')
                self.assertTrue(lock.exists())
                lock.rmdir() if kind == 'directory' else lock.unlink()
            self.assertEqual((self.path.read_bytes(), target.read_bytes()), (b'{}', b''))
        finally:
            if existed: saved.rename(lock)

    def test_run_export_and_exec_failure_do_not_retry_or_write(self):
        raw = b'{"model":"kept","opaque":"fixture_opaque"}';self.record(raw)
        self.launch(RHR_TEST_EXPORT_FAIL='1', RHR_TEST_NO_EXEC='1')
        self.launch(rc=127, RHR_TEST_EXEC_FAIL='1')
        self.launch(rc=127, command=['/fixture/nonexistent'])
        self.assertEqual(self.path.read_bytes(), raw)
        with (self.store/'.lock').open('w') as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)

    def test_run_materializer_seams_pins_paths_and_fixture_guard(self):
        p = self.run_preparer;helper = self.work/'script-settings.c';dest = self.work/'run-invalid'
        key = 'prepare-extension-helper-cache-forget.py';old = p.PINS[key]
        try:
            p.PINS[key] = '0'*64
            with self.assertRaisesRegex(ValueError, 'dependency drift'): p.prepare(helper, dest)
            self.assertFalse(dest.exists())
        finally: p.PINS[key] = old
        with self.assertRaises(ValueError): p.prepare(helper, self.work/'run')
        alias = self.work/'run-helper-link.c';alias.symlink_to(helper)
        with self.assertRaises(ValueError): p.prepare(alias, dest)
        bad = self.work/'run-drift.c';bad.write_text(helper.read_text().replace('execvp(argv[3],argv+3)', 'execvp(argv[3],NULL)'))
        with self.assertRaisesRegex(ValueError, 'run seam'): p.prepare(bad, dest)
        self.assertFalse(dest.exists())
        run = subprocess.run([*self.flags[:-2], '-ULX06_EXTENSION_HELPER_RUN_FIXTURE',
            self.composition['helper'], *self.sources[1:], '-o', str(self.work/'run-must-not-build')], capture_output=True, text=True)
        self.assertNotEqual(run.returncode, 0)
        self.assertIn('helper run integration is fixture-only', run.stderr)

    def test_run_native_original_main_normal_and_sanitized_cycles(self):
        for binary in (self.binary, self.sanitized):
            run = subprocess.run([str(binary), '--fixture-run-cycles', str(self.script)],
                capture_output=True, text=True, timeout=30, env=dict(os.environ,
                    ASAN_OPTIONS='detect_leaks=1:halt_on_error=1', UBSAN_OPTIONS='halt_on_error=1'))
            self.assertEqual((run.returncode, run.stderr), (0, ''), run.stdout+run.stderr)
            self.assertIn('helper_run_native pending=80 invalid=40 failed_exec=40 fd_stable=1', run.stdout)
            self.run_native.append(dict(binary=binary.name, exit_code=run.returncode, stdout=run.stdout, stderr=run.stderr))


if __name__ == '__main__':
    unittest.main()

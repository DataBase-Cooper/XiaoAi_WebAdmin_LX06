"""Original helper admission observes orphan records; no production binding."""
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import unittest

import test_ctl_helper_draft as original
import test_extension_helper_source_draft as source
import test_extension_helper_webcatalog_draft as catalog

DRAFT = original.DRAFT
OPERATIONS = source.OPERATIONS


class ExtensionHelperRecords(unittest.TestCase):
    record = original.CtlHelper.record
    write_script = original.CtlHelper.write_script
    setUp = source.ExtensionHelperSource.setUp
    no_mutation = source.ExtensionHelperSource.no_mutation
    call = catalog.ExtensionHelperWebcatalog.call
    tearDown = source.ExtensionHelperSource.tearDown

    @classmethod
    def setUpClass(cls):
        original.CtlHelper.setUpClass.__func__(cls)
        cls.addClassCleanup(cls.tmp.cleanup)
        cls.cache_root = cls.work/'options-root';cls.cache_root.mkdir(mode=0o755)
        spec = importlib.util.spec_from_file_location('records_prepare', DRAFT/'prepare-extension-helper-records.py')
        cls.preparer = importlib.util.module_from_spec(spec);spec.loader.exec_module(cls.preparer)
        cls.composition = cls.preparer.prepare(cls.work/'script-settings.c', cls.work/'webcatalog')
        cls.flags += [*cls.composition['flags'], '-DEXT_OPTIONS_ROOT="'+str(cls.cache_root)+'"',
                      '-Wl,--wrap=execvp', '-Wl,--wrap=setenv', '-Wl,--wrap=renameat', '-Wl,--wrap=fsync']
        cls.sources = [str(DRAFT/'test-extension-helper-records.c'), *cls.sources[1:]]
        cls.runners = [];cls.commands = [];cls.native = [];cls.methods = []
        for name, extra in [('records-normal', []), ('records-sanitized',
                ['-fsanitize=address,undefined', '-fno-omit-frame-pointer', '-g', '-no-pie'])]:
            output = cls.work/name;command = [*cls.flags, *extra, *cls.sources, '-o', str(output)]
            run = subprocess.run(command, capture_output=True, text=True)
            if run.returncode:raise AssertionError(run.stdout+run.stderr)
            cls.commands.append(command);cls.runners.append(output)

    @classmethod
    def tearDownClass(cls):
        report = os.environ.get('LX06_EXTENSION_HELPER_RECORDS_REPORT')
        if report:
            dest = Path(report).parent/'generated';dest.mkdir(exist_ok=True)
            for name in cls.composition['generated_sha256']:
                (dest/name).write_bytes((cls.work/'webcatalog'/name).read_bytes())
            Path(report).write_text(json.dumps(dict(methods=cls.methods, native=cls.native,
                composition=cls.composition, compile_commands=cls.commands,
                artifacts={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in cls.runners},
                fixture_only=True, production_integrated=False), indent=2)+'\n')

    def seed(self):
        # All files in this class's private synthetic store belong to the test.
        for p in self.store.iterdir():
            if p.name != '.lock':
                if p.is_dir() and not p.is_symlink():p.rmdir()
                else:p.unlink()
        catalog.ExtensionHelperWebcatalog.seed(self)
        self.orphan = self.store/'orphan.json';self.orphan.write_bytes(b'{"synthetic":"kept"}')
        self.orphan.chmod(0o600)

    def envelope(self, version):
        encoded = subprocess.run([str(self.runners[0]), '--fixture-v'+str(version)],
                                 capture_output=True, check=True).stdout.strip().decode()
        return json.dumps({'lx06_extension_intent_v1':encoded}).encode()

    def test_all_six_clean_operations_keep_orphan_and_peer_bytes(self):
        for binary in self.runners:
            for op in OPERATIONS:
                self.seed();before = self.orphan.read_bytes(), self.orphan.stat().st_ino, self.peer_record.read_bytes()
                self.call(op, binary=binary)
                self.assertEqual((self.orphan.read_bytes(), self.orphan.stat().st_ino, self.peer_record.read_bytes()), before)
                if op == 'forget':self.assertFalse(self.path.exists())
                elif op == 'save':self.assertEqual(json.loads(self.path.read_bytes())['model'], 'edited')
                elif op == 'run':self.assertTrue((self.case/'must-not-execute').exists())

    def test_previous_web_catalog_misses_pending_orphan_new_gate_refuses(self):
        for version in (1, 2):
            raw = self.envelope(version)
            for op in OPERATIONS:
                self.seed();self.orphan.write_bytes(raw);self.call(op, RHN_LEGACY='1')
                self.seed();self.orphan.write_bytes(raw);self.no_mutation(op, RHM_CHECKS='0')

    def test_pending_peer_also_refuses_without_deadline_retirement(self):
        for binary in self.runners:
            for version in (1, 2):
                for op in OPERATIONS:
                    self.seed();self.peer_record.write_bytes(self.envelope(version))
                    self.no_mutation(op, binary=binary, RHM_CHECKS='0')

    def test_bad_records_use_original_strict_codecs_and_do_not_leak(self):
        for raw in (b'', b'not-json', b'[]', b'{"x":1}', b'{"x":"a","x":"b"}',
                    b'{"lx06_extension_intent_v1":"bad"}', b'{"x":"a"}\x00{}', b'{"x":"\xff"}'):
            for binary in self.runners:
                for op in OPERATIONS:
                    self.seed();self.orphan.write_bytes(raw);self.no_mutation(op, binary=binary, RHM_CHECKS='0')

    def test_full_8192_record_inclusive_and_overflow_refuses(self):
        self.orphan.write_bytes(b'{'+b' '*(8192-2)+b'}');self.call('ctl-restore')
        self.orphan.write_bytes(b'x'*8193)
        for op in OPERATIONS:self.no_mutation(op, RHM_CHECKS='0')

    def test_32_settings_records_include_target_and_orphans(self):
        # target + peer + orphan + 29 = 32. No shadow copy double count.
        for i in range(29):
            p = self.store/f'additional-{i}.json';p.write_bytes(b'{}');p.chmod(0o600)
        self.call('ctl-restore')
        p = self.store/'one-too-many.json';p.write_bytes(b'{}');p.chmod(0o600)
        for op in OPERATIONS:self.no_mutation(op, RHM_CHECKS='0')

    def test_64_byte_settings_names_do_not_require_script_suffix(self):
        self.orphan.rename(self.store/('x'*64+'.json'));self.call('ctl-restore')
        for op in OPERATIONS:
            self.seed();self.orphan.rename(self.store/('z'*64+'.json'))
            (self.store/('z'*64+'.json')).write_bytes(self.envelope(2))
            self.no_mutation(op, RHM_CHECKS='0')

    def test_namespace_and_original_transaction_temporary_files(self):
        for op in OPERATIONS:
            self.seed()
            for name in ('ignored', 'x'*65+'.json', '.ignored.json', 'bad name.json', '.pending.new'):
                p = self.store/name;p.write_bytes(b'not a record');p.chmod(0o600)
            self.call(op)
            self.assertEqual((self.store/'.pending.new').read_bytes(), b'not a record')

    def test_total_directory_scan_budget_counts_ignored_entries(self):
        # '.', '..', '.lock', target/peer/orphan records = 6 entries.
        for i in range(1018):(self.store/f'ignored-{i}').touch(mode=0o600)
        self.call('ctl-restore')
        (self.store/'extra-ignored').touch(mode=0o600)
        self.no_mutation('ctl-save', RHM_CHECKS='0')

    def test_unsafe_orphans_refuse_before_external_owner_and_cleanup(self):
        for fault in ('symlink', 'hardlink', 'fifo', 'directory', 'mode'):
            for binary in self.runners:
                self.seed();self.orphan.unlink()
                if fault == 'symlink':self.orphan.symlink_to(self.peer_record)
                elif fault == 'hardlink':os.link(self.peer_record, self.orphan)
                elif fault == 'fifo':os.mkfifo(self.orphan, 0o600)
                elif fault == 'directory':self.orphan.mkdir(mode=0o700)
                else:self.orphan.write_bytes(b'{}');self.orphan.chmod(0o640)
                self.no_mutation('ctl-save', binary=binary, RHM_CHECKS='0')

    def test_partial_capture_failure_does_not_leak_retained_records(self):
        for binary in self.runners:
            self.seed()
            p = self.store/'zz-last.json';p.write_bytes(b'x'*8193);p.chmod(0o600)
            self.no_mutation('ctl-save', binary=binary, RHM_CHECKS='0')
            p.unlink();self.call('ctl-save', binary=binary)

    def test_membership_body_identity_mode_and_nested_changes_refuse(self):
        for binary in self.runners:
            for mode in ('body', 'replace', 'remove', 'add', 'mode', 'nested'):
                for op in OPERATIONS:
                    self.seed();self.no_mutation(op, binary=binary, RHN_TEST_MODE=mode)

    def test_late_owner_recheck_covers_all_six_original_operations(self):
        for op in OPERATIONS:
            self.seed();self.no_mutation(op, RHN_TEST_MODE='body', RHN_TEST_AT='2')

    def test_file_sync_rejects_stale_record_directory_sync_preserves_commit(self):
        for binary in self.runners:
            for op in ('save', 'ctl-save'):
                self.seed();self.no_mutation(op, binary=binary, RHN_AFTER_FILE_SYNC='body')
                for uncertain in (False, True):
                    self.seed();before = self.path.read_bytes();env = {'RHN_AFTER_DIR_SYNC':'body'}
                    if uncertain:env['RHCTL_TEST_DIR_FSYNC_FAIL'] = '1'
                    run = self.call(op, binary=binary, rc=3 if uncertain else 0, **env)
                    self.assertNotEqual(self.path.read_bytes(), before)
                    if uncertain:self.assertEqual(json.loads(run.stdout), {'message':'durability_uncertain'})

    def test_original_guards_remain_mandatory(self):
        for env in ({'RHD_TEST_NO_OWNER':'1'}, {'RHM_TEST_MODE':'deny'},
                    {'RHD_TEST_MODE':'wake_bytes'}, {'RHM_TEST_MODE':'meta_body'},
                    {'RHM_TEST_MODE':'persist_body'}):
            for op in OPERATIONS:
                self.seed();self.no_mutation(op, **env)

    def test_exec_drops_all_borrowed_fds(self):
        code = 'import os,sys; p=[os.readlink("/proc/self/fd/"+n) for n in os.listdir("/proc/self/fd") if int(n)>2 and os.path.exists("/proc/self/fd/"+n)]; assert not any(sys.argv[1] in x or sys.argv[2] in x for x in p),p'
        for binary in self.runners:
            self.seed();self.call('run', binary=binary, exec_args=['/usr/bin/python3', '-c', code, str(self.case), str(self.store)])

    def test_same_process_cycles_release_on_success_pending_invalid_and_stale(self):
        for binary in self.runners:
            for mode in ('clean', 'pending', 'invalid', 'stale'):
                self.seed();env = {}
                if mode == 'pending':self.orphan.write_bytes(self.envelope(2))
                elif mode == 'invalid':self.orphan.write_bytes(b'{"lx06_extension_intent_v1":"bad"}')
                elif mode == 'stale':env['RHN_TEST_MODE'] = 'body'
                if mode != 'clean':env['RHN_REFUSAL'] = '1'
                run = self.call('forget', cycles=True, binary=binary, **env)
                self.assertEqual(run.stdout, f'records_cycles count=80 refusal={int(mode != "clean")} fd_stable=1 locks_released=1\n'.encode())
                self.native.append(dict(binary=binary.name, mode=mode, stdout=run.stdout.decode(), stderr=run.stderr.decode()))

    def test_materializer_pins_private_tmp_and_fixture_guard(self):
        p = self.preparer;helper = self.work/'script-settings.c';dest = self.work/'invalid-records'
        key = 'extension-helper-webcatalog.inc';old = p.PINS[key]
        try:
            p.PINS[key] = '0'*64
            with self.assertRaisesRegex(ValueError, 'dependency drift'):p.prepare(helper, dest)
            self.assertFalse(dest.exists())
        finally:p.PINS[key] = old
        with self.assertRaises(ValueError):p.prepare(helper, self.work/'webcatalog')
        alias = self.work/'helper-alias';alias.symlink_to(helper)
        with self.assertRaises(ValueError):p.prepare(alias, dest)
        self.assertFalse(dest.exists())
        run = subprocess.run([*self.flags, '-ULX06_EXTENSION_HELPER_RECORDS_FIXTURE', *self.sources,
                              '-o', str(self.work/'must-not-build')], capture_output=True, text=True)
        self.assertNotEqual(run.returncode, 0);self.assertIn('helper records composition is fixture-only', run.stderr)


if __name__ == '__main__':unittest.main()

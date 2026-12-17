"""Whole selected-script/root dependency borrow around the original helper."""
import fcntl
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import unittest

import test_ctl_helper_draft as parent

DRAFT = parent.DRAFT
OPERATIONS = ('save', 'forget', 'forget-options', 'run', 'ctl-save', 'ctl-restore')


class ExtensionHelperSource(unittest.TestCase):
    record = parent.CtlHelper.record
    write_script = parent.CtlHelper.write_script

    @classmethod
    def setUpClass(cls):
        parent.CtlHelper.setUpClass.__func__(cls)
        cls.addClassCleanup(cls.tmp.cleanup)
        cls.commands = []
        cls.cache_root = cls.work/'options-root'
        cls.cache_root.mkdir(mode=0o755)
        spec = importlib.util.spec_from_file_location('source_prepare', DRAFT/'prepare-extension-helper-source.py')
        cls.preparer = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cls.preparer)
        cls.composition = cls.preparer.prepare(cls.work/'script-settings.c', cls.work/'source')
        cls.flags += [*cls.composition['flags'], '-DEXT_OPTIONS_ROOT="'+str(cls.cache_root)+'"',
                      '-Wl,--wrap=execvp', '-Wl,--wrap=setenv', '-Wl,--wrap=renameat', '-Wl,--wrap=fsync']
        cls.sources = [str(DRAFT/'test-extension-helper-source.c'), *cls.sources[1:]]
        cls.runners = []
        for name, extra in [('source-normal', []), ('source-sanitized', ['-fsanitize=address,undefined',
                '-fno-omit-frame-pointer', '-g', '-no-pie'])]:
            output = cls.work/name
            command = [*cls.flags, *extra, *cls.sources, '-o', str(output)]
            run = subprocess.run(command, capture_output=True, text=True)
            if run.returncode: raise AssertionError(run.stdout+run.stderr)
            cls.commands.append(command)
            cls.runners.append(output)
        cls.native = []
        cls.methods = []

    @classmethod
    def tearDownClass(cls):
        report = os.environ.get('LX06_EXTENSION_HELPER_SOURCE_REPORT')
        if report:
            dest = Path(report).parent/'generated'
            dest.mkdir(exist_ok=True)
            for name in cls.composition['generated_sha256']:
                (dest/name).write_bytes((cls.work/'source'/name).read_bytes())
            Path(report).write_text(json.dumps(dict(methods=cls.methods, native=cls.native,
                composition=cls.composition, compile_commands=cls.commands,
                artifacts={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in cls.runners},
                fixture_only=True, production_integrated=False), indent=2)+'\n')

    def setUp(self):
        self.case = self.work/('case-'+hashlib.sha256(self.id().encode()).hexdigest()[:12])
        self.case.mkdir(mode=0o700)
        self.scripts = self.case/'scripts';self.scripts.mkdir(mode=0o700)
        self.wake = self.case/'wake';self.wake.mkdir(mode=0o700)
        self.script = self.scripts/'synthetic.sh'
        self.write_script()
        with self.script.open('ab') as out: out.write(b'#'+b'x'*10000+b'\n')
        self.script_bytes = self.script.read_bytes()
        self.path = self.store/(self.script.name+'.json')
        self.cache = self.cache_root/('ext-'+hashlib.sha256(self.id().encode()).hexdigest()[:32])
        self.cache.mkdir(mode=0o700)
        self.seed()

    def tearDown(self):
        self.methods.append(self.id())

    def seed(self):
        # Restore ONLY synthetic injections owned by this case.
        for root in (self.scripts, self.wake, self.store):
            parked = Path(str(root)+'.parked')
            if parked.exists():
                root.rmdir();parked.rename(root)
        self.case.chmod(0o700)
        for p in (self.scripts/'synthetic.sh.parked', self.wake/'official_xiaoai.parked'):
            p.unlink(missing_ok=True)
        if self.script.is_symlink(): self.script.unlink()
        self.script.write_bytes(self.script_bytes);self.script.chmod(0o600)
        for name, data in [('wakeword.conf', b'synthetic wake bytes\n'), ('official_xiaoai', b'1\n')]:
            p = self.wake/name;p.write_bytes(data);p.chmod(0o600)
        (self.wake/'official_bind').unlink(missing_ok=True)
        self.record(b'{"model":"kept","opaque":"fixture_opaque_\\u0078"}')
        for p in self.cache.iterdir(): p.unlink()
        for name, data in [('dynamic.json', b'fixture cache'), ('dynamic.new', b'partial')]:
            p = self.cache/name;p.write_bytes(data);p.chmod(0o600)

    def call(self, op, binary=None, rc=0, legacy=False, cycles=False, script=None, **env):
        payload = {'action':'save', 'values':{'model':'edited', 'opaque':''}} if op == 'save' else (
            {'version':1,'values':{'LX06-DEMO-CTL':'synthetic => go'}} if op == 'ctl-save' else (
            {'version':1,'keys':['LX06-DEMO-CTL']} if op == 'ctl-restore' else None))
        mode = '--fixture-source-cycles' if cycles else '--fixture-source-legacy' if legacy else '--fixture-source'
        marker = self.case/'must-not-execute';marker.unlink(missing_ok=True)
        command = [str(binary or self.runners[0]), mode, str(self.scripts), str(self.wake), op,
                   str(script or self.script)]
        if op == 'run': command += ['/usr/bin/touch', str(marker)]
        run = subprocess.run(command, input=json.dumps(payload).encode() if payload else b'',
            capture_output=True, timeout=30, env=dict(os.environ, LX06_EXTENSION_DIR=str(self.cache),
                ASAN_OPTIONS='detect_leaks=1:halt_on_error=1', UBSAN_OPTIONS='halt_on_error=1', **env))
        self.assertEqual(run.returncode, rc, run.stdout+run.stderr)
        self.assertIn(run.stderr, (b'', b'script-settings: invalid or unavailable configuration; not starting session\n'))
        if rc == 2: self.assertFalse(marker.exists())
        if op != 'run': self.assertNotIn(b'fixture_opaque', run.stdout)
        return run

    def no_mutation(self, op, **env):
        before = self.path.read_bytes(), self.path.stat().st_ino
        cache = {p.name:(p.read_bytes(), p.stat().st_ino) for p in self.cache.iterdir()}
        self.call(op, rc=2, RHD_TEST_NO_MUTATION='1', **env)
        # A replaced root is intentionally left parked by the injected owner.
        path = Path(str(self.store)+'.parked')/self.path.name if Path(str(self.store)+'.parked').exists() else self.path
        self.assertEqual((path.read_bytes(), path.stat().st_ino), before)
        self.assertEqual({p.name:(p.read_bytes(),p.stat().st_ino) for p in self.cache.iterdir()}, cache)
        self.assertFalse(list(path.parent.glob('.*.new')))
        with (path.parent/'.lock').open('rb') as lock: fcntl.flock(lock, fcntl.LOCK_EX|fcntl.LOCK_NB)

    def test_clean_all_six_original_operations_normal_and_sanitized(self):
        for binary in self.runners:
            for op in OPERATIONS:
                self.seed();self.call(op, binary=binary)
                if op == 'forget': self.assertFalse(self.path.exists())
                elif op == 'forget-options': self.assertEqual({p.name for p in self.cache.iterdir()}, {'dynamic.reset'})
                elif op == 'save': self.assertEqual(json.loads(self.path.read_bytes())['model'], 'edited')
                elif op == 'ctl-save': self.assertIn('lx06_ctl_v1',json.loads(self.path.read_bytes()))
                elif op == 'run': self.assertTrue((self.case/'must-not-execute').exists())

    def test_whole_body_changed_under_same_owner_previous_helper_really_mutates(self):
        for op in OPERATIONS:
            self.seed();self.call(op, legacy=True, RHD_TEST_MODE='script_tail')
            self.assertNotEqual(self.script.read_bytes(), self.script_bytes)
            self.seed();self.no_mutation(op, RHD_TEST_MODE='script_tail', RHD_TEST_CHECKS='1')

    def test_same_bytes_reupload_invalidates_selected_script(self):
        for op in OPERATIONS:
            self.seed();self.no_mutation(op, RHD_TEST_MODE='script_reupload')
            self.assertEqual(self.script.read_bytes(), self.script_bytes)

    def test_settings_scripts_and_wake_root_replacement_preserve_original_record(self):
        for mode in ('store_root', 'scripts_root', 'wake_root'):
            for op in OPERATIONS:
                self.seed();self.no_mutation(op, RHD_TEST_MODE=mode)
        self.seed()

    def test_wake_bytes_reupload_and_previously_absent_binding_invalidate(self):
        for mode in ('wake_bytes', 'wake_reupload', 'wake_disappears', 'binding_appears'):
            for op in OPERATIONS:
                self.seed();self.no_mutation(op, RHD_TEST_MODE=mode)

    def test_cancel_rebind_nested_and_ancestor_mode_fail_closed(self):
        for mode in ('deny', 'rebind', 'nested', 'ancestor_mode', 'script_mode'):
            for op in OPERATIONS:
                self.seed();self.no_mutation(op, RHD_TEST_MODE=mode)

    def test_later_owner_change_is_rechecked_before_each_original_commit(self):
        for mode in ('deny', 'script_tail', 'binding_appears'):
            for op in OPERATIONS:
                self.seed();self.no_mutation(op, RHD_TEST_MODE=mode, RHD_TEST_AT='2')

    def test_sanitizers_cover_dependency_failure_and_nested_refusal(self):
        for op in OPERATIONS:
            for mode in ('script_tail', 'nested', 'binding_appears'):
                self.seed();self.no_mutation(op, binary=self.runners[1], RHD_TEST_MODE=mode)

    def test_pending_v1_v2_still_refuse_before_external_owner(self):
        for version in (1, 2):
            encoded = subprocess.run([str(self.runners[0]), '--fixture-v'+str(version)],
                capture_output=True,check=True).stdout.strip().decode()
            for op in OPERATIONS:
                self.seed();self.record(json.dumps({'lx06_extension_intent_v1':encoded}).encode())
                self.no_mutation(op, RHD_TEST_CHECKS='0')

    def test_missing_owner_missing_store_and_invalid_path_do_not_create_lock(self):
        lock = self.store/'.lock';lock.unlink(missing_ok=True)
        for op in OPERATIONS:
            self.call(op, rc=2, RHD_TEST_NO_OWNER='1');self.assertFalse(lock.exists())
            self.call(op, rc=2, script=str(self.scripts)+'/../scripts/synthetic.sh')
            self.assertFalse(lock.exists())
        parked=self.work/'missing-source-store';self.store.rename(parked)
        try:
            for op in OPERATIONS:
                self.call(op, rc=2);self.assertFalse(self.store.exists())
        finally: parked.rename(self.store)

    def test_unsafe_script_nodes_and_oversize_body_refuse_before_original_blocking_open(self):
        self.script.unlink()
        for kind in ('symlink','hardlink','fifo','directory','oversize'):
            target = self.case/'target';target.write_bytes(self.script_bytes);target.chmod(0o600)
            if kind == 'symlink': self.script.symlink_to(target)
            elif kind == 'hardlink': os.link(target,self.script)
            elif kind == 'fifo': os.mkfifo(self.script,0o600)
            elif kind == 'directory': self.script.mkdir(mode=0o700)
            else: self.script.write_bytes(b'x'*(1024*1024+1));self.script.chmod(0o600)
            for op in OPERATIONS: self.call(op,rc=2,RHD_TEST_CHECKS='0')
            self.script.rmdir() if kind=='directory' else self.script.unlink()
            self.assertEqual(target.read_bytes(),self.script_bytes)

    def test_missing_wake_files_are_distinct_from_unsafe_or_oversize(self):
        for p in self.wake.iterdir(): p.unlink()
        self.call('ctl-restore')
        self.seed();p=self.wake/'official_bind';p.write_bytes(b'x'*80);p.chmod(0o600)
        self.call('ctl-restore',rc=2,RHD_TEST_CHECKS='0')
        p.unlink();p.symlink_to(self.wake/'official_xiaoai')
        self.call('ctl-restore',rc=2,RHD_TEST_CHECKS='0')

    def test_symlink_root_and_symlink_ancestor_refuse_before_original_owner(self):
        for root in (self.scripts,self.wake,self.case):
            parked=Path(str(root)+'.symlink-target');root.rename(parked);root.symlink_to(parked)
            try:
                for op in OPERATIONS:self.call(op,rc=2,RHD_TEST_CHECKS='0')
            finally:root.unlink();parked.rename(root)

    def test_complete_8192_record_noop_keeps_bytes_and_inode(self):
        raw=b'{"pad":"'+b'x'*(8192-10)+b'"}';self.assertEqual(len(raw),8192)
        self.record(raw);inode=self.path.stat().st_ino
        self.call('ctl-restore');self.assertEqual((self.path.read_bytes(),self.path.stat().st_ino),(raw,inode))
        self.no_mutation('ctl-save')

    def test_original_lock_competition_and_unchanged_public_projection(self):
        lock=self.store/'.lock';lock.touch(mode=0o600,exist_ok=True)
        with lock.open('rb') as fd:
            fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
            before=self.path.read_bytes(),self.path.stat().st_ino
            for op in OPERATIONS:
                self.call(op,rc=2,RHD_TEST_CHECKS='0',RHD_TEST_NO_MUTATION='1')
                self.assertEqual((self.path.read_bytes(),self.path.stat().st_ino),before)
        with lock.open('rb') as fd: fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
        direct=self.call('ctl-save',legacy=True).stdout
        self.seed();self.assertEqual(self.call('ctl-save').stdout,direct)

    def test_original_fsync_uncertainty_is_preserved_without_postcheck_or_retry(self):
        for op in ('ctl-save','save'):
            self.seed();run=self.call(op,rc=3,RHCTL_TEST_DIR_FSYNC_FAIL='1')
            self.assertEqual(json.loads(run.stdout),{'message':'durability_uncertain'})
        for fault in ('RHCTL_TEST_FILE_FSYNC_FAIL','RHCTL_TEST_RENAME_FAIL'):
            self.seed();self.no_mutation('ctl-save',**{fault:'1'})

    def test_native_cycles_release_snapshots_roots_and_original_lock(self):
        for binary in self.runners:
            for phase in range(4):
                self.seed();env={'RHD_TEST_CYCLE_PHASE':str(phase)}
                if phase==1:env['RHD_TEST_MODE']='script_tail'
                run=self.call('forget',cycles=True,binary=binary,**env)
                self.assertEqual(run.stdout,f'source_cycles phase={phase} count=80 fd_stable=1 binding_restored=1\n'.encode())
                self.native.append(dict(binary=binary.name,stdout=run.stdout.decode(),stderr=run.stderr.decode()))

    def test_complete_script_cap_is_inclusive_and_failed_borrow_never_parses_prefix(self):
        self.script.write_bytes(self.script_bytes+b'#'*(1024*1024-len(self.script_bytes)))
        self.call('ctl-restore')
        with self.script.open('ab') as out:out.write(b'#')
        self.call('ctl-restore',rc=2,RHD_TEST_CHECKS='0')

    def test_invalid_full_record_still_rejected_without_owner_callback(self):
        for raw in (b'{bad}',b'[]',b'{"x":"a","x":"b"}',b'{"x":"a"}\0junk'):
            for op in OPERATIONS:
                self.seed();self.record(raw);self.no_mutation(op,RHD_TEST_CHECKS='0')

    def test_materializer_pin_paths_and_fixture_guard(self):
        p=self.preparer;helper=self.work/'script-settings.c';dest=self.work/'source-invalid'
        key='ctl-owner.inc';old=p.PINS[key]
        try:
            p.PINS[key]='0'*64
            with self.assertRaisesRegex(ValueError,'dependency drift'):p.prepare(helper,dest)
            self.assertFalse(dest.exists())
        finally:p.PINS[key]=old
        alias=self.work/'source-helper-alias';alias.symlink_to(helper)
        with self.assertRaises(ValueError):p.prepare(alias,dest)
        with self.assertRaises(ValueError):p.prepare(helper,self.work/'source')
        run=subprocess.run([*self.flags,'-ULX06_EXTENSION_HELPER_SOURCE_FIXTURE',*self.sources,
            '-o',str(self.work/'source-must-not-build')],capture_output=True,text=True)
        self.assertNotEqual(run.returncode,0)
        self.assertIn('helper source integration is fixture-only',run.stderr)


if __name__ == '__main__':
    unittest.main()

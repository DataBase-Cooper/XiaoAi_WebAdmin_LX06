"""Existing managed catalog/wake-lock owners with the original helper, host only."""
import fcntl
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import unittest

import test_ctl_helper_draft as original
import test_extension_helper_source_draft as source

DRAFT = original.DRAFT
OPERATIONS = source.OPERATIONS


class ExtensionHelperDirectory(unittest.TestCase):
    record = original.CtlHelper.record
    write_script = original.CtlHelper.write_script
    setUp = source.ExtensionHelperSource.setUp
    tearDown = source.ExtensionHelperSource.tearDown
    no_mutation = source.ExtensionHelperSource.no_mutation

    @classmethod
    def setUpClass(cls):
        original.CtlHelper.setUpClass.__func__(cls)
        cls.addClassCleanup(cls.tmp.cleanup)
        cls.commands = []
        cls.cache_root = cls.work/'options-root';cls.cache_root.mkdir(mode=0o755)
        spec = importlib.util.spec_from_file_location('directory_prepare', DRAFT/'prepare-extension-helper-directory.py')
        cls.preparer = importlib.util.module_from_spec(spec);spec.loader.exec_module(cls.preparer)
        cls.composition = cls.preparer.prepare(cls.work/'script-settings.c', cls.work/'directory')
        cls.flags += [*cls.composition['flags'], '-DEXT_OPTIONS_ROOT="'+str(cls.cache_root)+'"',
                      '-Wl,--wrap=execvp', '-Wl,--wrap=setenv', '-Wl,--wrap=renameat', '-Wl,--wrap=fsync']
        cls.sources = [str(DRAFT/'test-extension-helper-directory.c'), *cls.sources[1:]]
        cls.runners = []
        for name, extra in [('directory-normal', []), ('directory-sanitized',
                ['-fsanitize=address,undefined','-fno-omit-frame-pointer','-g','-no-pie'])]:
            output = cls.work/name;command = [*cls.flags,*extra,*cls.sources,'-o',str(output)]
            run = subprocess.run(command,capture_output=True,text=True)
            if run.returncode: raise AssertionError(run.stdout+run.stderr)
            cls.commands.append(command);cls.runners.append(output)
        cls.native = [];cls.methods = []

    @classmethod
    def tearDownClass(cls):
        report = os.environ.get('LX06_EXTENSION_HELPER_DIRECTORY_REPORT')
        if report:
            dest=Path(report).parent/'generated';dest.mkdir(exist_ok=True)
            for name in cls.composition['generated_sha256']:
                (dest/name).write_bytes((cls.work/'directory'/name).read_bytes())
            Path(report).write_text(json.dumps(dict(methods=cls.methods,native=cls.native,
                composition=cls.composition,compile_commands=cls.commands,
                artifacts={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in cls.runners},
                fixture_only=True,production_integrated=False),indent=2)+'\n')

    def seed(self):
        source.ExtensionHelperSource.seed(self)
        for p in self.scripts.iterdir():
            if p != self.script: p.rmdir() if p.is_dir() and not p.is_symlink() else p.unlink()
        for p in self.store.glob('peer*.json'):p.unlink()
        self.peer=self.scripts/'peer.sh';self.peer.write_bytes(b'#!/bin/sh\n#'+b'p'*10000+b'\nexit 2\n');self.peer.chmod(0o600)
        self.peer_record=self.store/'peer.sh.json';self.peer_record.write_bytes(b'{"peer":"fixture"}');self.peer_record.chmod(0o600)
        self.locks=self.case/'locks'
        parked=Path(str(self.locks)+'.parked')
        if parked.exists():self.locks.rmdir();parked.rename(self.locks)
        self.locks.mkdir(mode=0o700,exist_ok=True)
        for p in self.locks.iterdir():p.unlink()
        (self.locks/'lx06-ww-mutate.lock').touch(mode=0o600)

    def call(self,op,binary=None,rc=0,legacy=False,cycles=False,script=None,exec_args=None,**env):
        payload={'action':'save','values':{'model':'edited','opaque':''}} if op=='save' else (
            {'version':1,'values':{'LX06-DEMO-CTL':'synthetic => go'}} if op=='ctl-save' else (
            {'version':1,'keys':['LX06-DEMO-CTL']} if op=='ctl-restore' else None))
        mode='--fixture-directory-cycles' if cycles else '--fixture-directory-legacy' if legacy else '--fixture-directory'
        marker=self.case/'must-not-execute';marker.unlink(missing_ok=True)
        command=[str(binary or self.runners[0]),mode,str(self.scripts),str(self.wake),str(self.locks),op,str(script or self.script)]
        if op=='run':command+=exec_args or ['/usr/bin/touch',str(marker)]
        run=subprocess.run(command,input=json.dumps(payload).encode() if payload else b'',capture_output=True,
            timeout=30,env=dict(os.environ,LX06_EXTENSION_DIR=str(self.cache),
                ASAN_OPTIONS='detect_leaks=1:halt_on_error=1',UBSAN_OPTIONS='halt_on_error=1',**env))
        self.assertEqual(run.returncode,rc,run.stdout+run.stderr)
        self.assertIn(run.stderr,(b'',b'script-settings: invalid or unavailable configuration; not starting session\n'))
        if rc==2:self.assertFalse(marker.exists())
        if op!='run':self.assertNotIn(b'fixture_opaque',run.stdout)
        return run

    def test_all_six_clean_original_operations_normal_and_sanitized(self):
        for binary in self.runners:
            for op in OPERATIONS:
                self.seed();before=self.peer.read_bytes(),self.peer_record.read_bytes()
                self.call(op,binary=binary)
                self.assertEqual((self.peer.read_bytes(),self.peer_record.read_bytes()),before)
                if op=='forget':self.assertFalse(self.path.exists())
                elif op=='run':self.assertTrue((self.case/'must-not-execute').exists())
                elif op=='save':self.assertEqual(json.loads(self.path.read_bytes())['model'],'edited')
                elif op=='forget-options':self.assertEqual({p.name for p in self.cache.iterdir()},{'dynamic.reset'})

    def test_peer_script_body_identity_mode_and_membership_change_refuse(self):
        for mode in ('peer_body','peer_replace','peer_mode','peer_add','peer_remove'):
            for op in OPERATIONS:
                self.seed();self.no_mutation(op,RHL_TEST_MODE=mode)

    def test_previous_source_adapter_really_allows_peer_change_new_composition_refuses(self):
        for mode in ('peer_body','peer_record'):
            for op in OPERATIONS:
                self.seed();before=self.peer.read_bytes(),self.peer_record.read_bytes()
                self.call(op,legacy=True,RHL_TEST_MODE=mode)
                self.assertNotEqual((self.peer.read_bytes(),self.peer_record.read_bytes()),before)
                if op=='run':self.assertTrue((self.case/'must-not-execute').exists())
                if op=='forget':self.assertFalse(self.path.exists())
                self.seed();self.no_mutation(op,RHL_TEST_MODE=mode)

    def test_peer_setting_change_removal_and_absent_to_empty_refuse(self):
        for mode in ('peer_record','peer_record_remove','peer_record_absent_to_empty'):
            for op in OPERATIONS:
                self.seed()
                if mode=='peer_record_absent_to_empty':self.peer_record.unlink()
                self.no_mutation(op,RHL_TEST_MODE=mode)

    def test_wake_lock_identity_and_lock_root_changes_refuse(self):
        for mode in ('wake_lock_replace','locks_root_replace'):
            for op in OPERATIONS:
                self.seed();self.no_mutation(op,RHL_TEST_MODE=mode)

    def test_late_peer_change_refuses_each_original_mutation(self):
        for mode in ('peer_body','peer_record','wake_lock_replace'):
            for op in OPERATIONS:
                self.seed();self.no_mutation(op,RHL_TEST_MODE=mode,RHL_TEST_AT='2')

    def test_external_live_duty_refusal_nested_cancel_and_source_gate_preserved(self):
        for op in OPERATIONS:
            for key,mode in [('RHL_TEST_MODE','deny'),('RHL_TEST_MODE','nested'),
                    ('RHD_TEST_MODE','deny'),('RHD_TEST_MODE','rebind'),('RHD_TEST_MODE','nested'),
                    ('RHD_TEST_MODE','script_tail'),('RHD_TEST_MODE','wake_bytes')]:
                self.seed();self.no_mutation(op,**{key:mode})

    def test_sanitizers_cover_peer_failure_and_nested_refusal(self):
        for mode in ('peer_body','peer_record','wake_lock_replace','nested'):
            for op in OPERATIONS:
                self.seed();self.no_mutation(op,binary=self.runners[1],RHL_TEST_MODE=mode)

    def test_wake_mutation_contention_refuses_without_wait_or_external_owner(self):
        with (self.locks/'lx06-ww-mutate.lock').open('rb') as fd:
            fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
            for op in OPERATIONS:self.no_mutation(op,RHL_TEST_CHECKS='0')
        self.call('ctl-restore')

    def test_missing_unsafe_wake_lock_is_never_bootstrapped(self):
        lock=self.locks/'lx06-ww-mutate.lock'
        for kind in ('missing','symlink','hardlink','fifo','directory','writable'):
            self.seed();lock.unlink()
            if kind=='symlink':lock.symlink_to(self.peer)
            elif kind=='hardlink':os.link(self.peer,lock)
            elif kind=='fifo':os.mkfifo(lock,0o600)
            elif kind=='directory':lock.mkdir(mode=0o700)
            elif kind=='writable':lock.touch(mode=0o666);lock.chmod(0o666)
            for op in OPERATIONS:self.no_mutation(op,RHL_TEST_CHECKS='0')
            if kind=='missing':self.assertFalse(lock.exists())
            if kind=='directory':lock.rmdir()

    def test_unsafe_peer_node_and_oversize_record_refuse_whole_catalog(self):
        for kind in ('symlink','hardlink','fifo','directory','writable','oversize_record'):
            self.seed();self.peer.unlink()
            if kind=='symlink':self.peer.symlink_to(self.script)
            elif kind=='hardlink':os.link(self.script,self.peer)
            elif kind=='fifo':os.mkfifo(self.peer,0o600)
            elif kind=='directory':self.peer.mkdir(mode=0o700)
            else:self.peer.write_bytes(b'#!/bin/sh\n');self.peer.chmod(0o666 if kind=='writable' else 0o600)
            if kind=='oversize_record':self.peer_record.write_bytes(b'x'*8193)
            for op in OPERATIONS:self.no_mutation(op,RHL_TEST_CHECKS='0')
            if kind=='directory':self.peer.rmdir()

    def test_original_32_entries_limit_includes_target_and_never_truncates(self):
        for i in range(30):
            p=self.scripts/f'entry{i}.sh';p.write_bytes(b'#!/bin/sh\nexit 2\n');p.chmod(0o600)
        self.call('ctl-restore')
        p=self.scripts/'entry30.sh';p.write_bytes(b'#!/bin/sh\nexit 2\n');p.chmod(0o600)
        for op in OPERATIONS:self.no_mutation(op,RHL_TEST_CHECKS='0')

    def test_original_2mib_aggregate_budget_counts_selected_script(self):
        self.script.write_bytes(self.script_bytes+b'#'*(1024*1024-len(self.script_bytes)))
        self.peer.write_bytes(b'#'*(1024*1024))
        self.call('ctl-restore')
        extra=self.scripts/'extra.sh';extra.write_bytes(b'#');extra.chmod(0o600)
        for op in OPERATIONS:self.no_mutation(op,RHL_TEST_CHECKS='0')

    def test_pending_v1_v2_and_invalid_target_still_precede_external_owner(self):
        for version in (1,2):
            encoded=subprocess.run([str(self.runners[0]),'--fixture-v'+str(version)],capture_output=True,check=True).stdout.strip().decode()
            for op in OPERATIONS:
                self.seed();self.record(json.dumps({'lx06_extension_intent_v1':encoded}).encode())
                self.no_mutation(op,RHL_TEST_CHECKS='0')
        for op in OPERATIONS:
            self.seed();self.record(b'{"lx06_extension_intent_v1":"bad"}');self.no_mutation(op,RHL_TEST_CHECKS='0')

    def test_no_owner_and_missing_roots_do_not_create_lock_or_directory(self):
        for op in OPERATIONS:self.no_mutation(op,RHD_TEST_NO_OWNER='1',RHL_TEST_CHECKS='0')
        (self.locks/'lx06-ww-mutate.lock').unlink();self.locks.rmdir()
        for op in OPERATIONS:self.no_mutation(op,RHL_TEST_CHECKS='0')
        self.assertFalse(self.locks.exists())

    def test_original_8192_noop_and_overflow_keep_exact_record(self):
        raw=b'{"pad":"'+b'x'*(8192-10)+b'"}';self.record(raw);inode=self.path.stat().st_ino
        self.call('ctl-restore');self.assertEqual((self.path.read_bytes(),self.path.stat().st_ino),(raw,inode))
        self.no_mutation('ctl-save')

    def test_original_durability_uncertainty_and_precommit_failures_remain(self):
        for op in ('save','ctl-save'):
            self.seed();run=self.call(op,rc=3,RHCTL_TEST_DIR_FSYNC_FAIL='1')
            self.assertEqual(json.loads(run.stdout),{'message':'durability_uncertain'})
        for fault in ('RHCTL_TEST_FILE_FSYNC_FAIL','RHCTL_TEST_RENAME_FAIL'):
            self.seed();self.no_mutation('ctl-save',**{fault:'1'})

    def test_peer_change_after_file_fsync_refuses_but_after_commit_keeps_exact_outcome(self):
        for binary in self.runners:
            for op in ('save','ctl-save'):
                self.seed();self.no_mutation(op,binary=binary,RHL_TEST_AFTER_FILE_SYNC='1')
                for uncertain in (False,True):
                    self.seed();env={'RHL_TEST_AFTER_DIR_SYNC':'1'}
                    if uncertain:env['RHCTL_TEST_DIR_FSYNC_FAIL']='1'
                    before=self.path.read_bytes()
                    run=self.call(op,binary=binary,rc=3 if uncertain else 0,**env)
                    self.assertNotEqual(self.path.read_bytes(),before)
                    if uncertain:self.assertEqual(json.loads(run.stdout),{'message':'durability_uncertain'})

    def test_exec_closes_all_borrowed_root_catalog_and_wake_fds(self):
        code='import os,sys; paths=[os.readlink("/proc/self/fd/"+n) for n in os.listdir("/proc/self/fd") if n.isdigit() and int(n)>2 and os.path.exists("/proc/self/fd/"+n)]; assert not any(sys.argv[1] in p or sys.argv[2] in p for p in paths),paths'
        for binary in self.runners:self.call('run',binary=binary,exec_args=['/usr/bin/python3','-c',code,str(self.case),str(self.store)])

    def test_native_cycles_release_both_original_locks_and_all_borrows(self):
        for binary in self.runners:
            for phase in range(4):
                self.seed();env={'RHL_TEST_PHASE':str(phase)}
                if phase==1:env['RHL_TEST_MODE']='peer_body'
                run=self.call('forget',cycles=True,binary=binary,**env)
                self.assertEqual(run.stdout,f'directory_cycles phase={phase} count=80 fd_stable=1 locks_released=1\n'.encode())
                self.native.append(dict(binary=binary.name,stdout=run.stdout.decode(),stderr=run.stderr.decode()))

    def test_materializer_pin_path_and_fixture_guard(self):
        p=self.preparer;helper=self.work/'script-settings.c';dest=self.work/'directory-invalid'
        key='ctl-catalog.inc';old=p.PINS[key]
        try:
            p.PINS[key]='0'*64
            with self.assertRaisesRegex(ValueError,'dependency drift'):p.prepare(helper,dest)
            self.assertFalse(dest.exists())
        finally:p.PINS[key]=old
        alias=self.work/'directory-helper-alias';alias.symlink_to(helper)
        with self.assertRaises(ValueError):p.prepare(alias,dest)
        with self.assertRaises(ValueError):p.prepare(helper,self.work/'directory')
        run=subprocess.run([*self.flags,'-ULX06_EXTENSION_HELPER_DIRECTORY_FIXTURE',*self.sources,
            '-o',str(self.work/'directory-must-not-build')],capture_output=True,text=True)
        self.assertNotEqual(run.returncode,0);self.assertIn('helper directory composition is fixture-only',run.stderr)


if __name__=='__main__':unittest.main()

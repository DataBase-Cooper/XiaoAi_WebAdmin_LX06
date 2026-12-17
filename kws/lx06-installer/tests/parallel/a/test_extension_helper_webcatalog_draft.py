"""Original web88 readonly catalog under the original helper transaction lock."""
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
import test_extension_helper_directory_draft as directory

DRAFT=original.DRAFT
OPERATIONS=source.OPERATIONS


class ExtensionHelperWebcatalog(unittest.TestCase):
    record=original.CtlHelper.record
    write_script=original.CtlHelper.write_script
    setUp=source.ExtensionHelperSource.setUp
    no_mutation=source.ExtensionHelperSource.no_mutation

    @classmethod
    def setUpClass(cls):
        original.CtlHelper.setUpClass.__func__(cls);cls.addClassCleanup(cls.tmp.cleanup)
        cls.cache_root=cls.work/'options-root';cls.cache_root.mkdir(mode=0o755)
        spec=importlib.util.spec_from_file_location('helper_webcatalog_prepare',DRAFT/'prepare-extension-helper-webcatalog.py')
        cls.preparer=importlib.util.module_from_spec(spec);spec.loader.exec_module(cls.preparer)
        cls.composition=cls.preparer.prepare(cls.work/'script-settings.c',cls.work/'webcatalog')
        cls.flags += [*cls.composition['flags'],'-DEXT_OPTIONS_ROOT="'+str(cls.cache_root)+'"',
                      '-Wl,--wrap=execvp','-Wl,--wrap=setenv','-Wl,--wrap=renameat','-Wl,--wrap=fsync']
        cls.sources=[str(DRAFT/'test-extension-helper-webcatalog.c'),*cls.sources[1:]]
        cls.runners=[];cls.commands=[];cls.native=[];cls.methods=[]
        for name,extra in [('webcatalog-normal',[]),('webcatalog-sanitized',
                ['-fsanitize=address,undefined','-fno-omit-frame-pointer','-g','-no-pie'])]:
            output=cls.work/name;command=[*cls.flags,*extra,*cls.sources,'-o',str(output)]
            run=subprocess.run(command,capture_output=True,text=True)
            if run.returncode:raise AssertionError(run.stdout+run.stderr)
            cls.commands.append(command);cls.runners.append(output)

    @classmethod
    def tearDownClass(cls):
        report=os.environ.get('LX06_EXTENSION_HELPER_WEBCATALOG_REPORT')
        if report:
            dest=Path(report).parent/'generated';dest.mkdir(exist_ok=True)
            for name in cls.composition['generated_sha256']:
                (dest/name).write_bytes((cls.work/'webcatalog'/name).read_bytes())
            Path(report).write_text(json.dumps(dict(methods=cls.methods,native=cls.native,
                composition=cls.composition,compile_commands=cls.commands,
                artifacts={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in cls.runners},
                fixture_only=True,production_integrated=False),indent=2)+'\n')

    def tearDown(self):self.methods.append(self.id())

    def seed(self):
        directory.ExtensionHelperDirectory.seed(self)
        self.temporary=self.case/'temporary';self.metadata=self.case/'metadata'
        for root in (self.temporary,self.metadata):
            parked=Path(str(root)+'.parked')
            if parked.exists():root.rmdir();parked.rename(root)
            root.mkdir(mode=0o700,exist_ok=True)
            for p in root.iterdir():
                if p.is_dir() and not p.is_symlink():p.rmdir()
                else:p.unlink()
        self.meta=self.metadata/'.appmeta';self.meta.write_bytes(b'peer.sh|1\nsynthetic.sh|2\n');self.meta.chmod(0o600)
        self.shadow=self.temporary/'synthetic.sh';self.shadow.write_bytes(b'# synthetic shadow\n');self.shadow.chmod(0o600)
        self.temp_peer=self.temporary/'peer.sh';self.temp_peer.write_bytes(b'# synthetic temp peer\n');self.temp_peer.chmod(0o600)

    def call(self,op,binary=None,rc=0,legacy=False,cycles=False,script=None,exec_args=None,**env):
        payload={'action':'save','values':{'model':'edited','opaque':''}} if op=='save' else (
            {'version':1,'values':{'LX06-DEMO-CTL':'synthetic => go'}} if op=='ctl-save' else (
            {'version':1,'keys':['LX06-DEMO-CTL']} if op=='ctl-restore' else None))
        mode='--fixture-webcatalog-cycles' if cycles else '--fixture-webcatalog-legacy' if legacy else '--fixture-webcatalog'
        marker=self.case/'must-not-execute';marker.unlink(missing_ok=True)
        selected=Path(script or self.script)
        command=[str(binary or self.runners[0]),mode,str(self.temporary),str(self.scripts),str(self.metadata),
                 str(self.wake),str(self.locks),str(selected.parent),op,str(selected)]
        if op=='run':command+=exec_args or ['/usr/bin/touch',str(marker)]
        run=subprocess.run(command,input=json.dumps(payload).encode() if payload else b'',capture_output=True,timeout=30,
            env=dict(os.environ,LX06_EXTENSION_DIR=str(self.cache),ASAN_OPTIONS='detect_leaks=1:halt_on_error=1',
                     UBSAN_OPTIONS='halt_on_error=1',**env))
        self.assertEqual(run.returncode,rc,run.stdout+run.stderr)
        self.assertIn(run.stderr,(b'',b'script-settings: invalid or unavailable configuration; not starting session\n'))
        if rc==2:self.assertFalse(marker.exists())
        if op!='run':self.assertNotIn(b'fixture_opaque',run.stdout)
        return run

    def test_six_clean_original_operations_both_builds(self):
        for binary in self.runners:
            for op in OPERATIONS:
                self.seed();before=self.meta.read_bytes(),self.temp_peer.read_bytes(),self.shadow.read_bytes()
                self.call(op,binary=binary)
                self.assertEqual((self.meta.read_bytes(),self.temp_peer.read_bytes(),self.shadow.read_bytes()),before)
                if op=='forget':self.assertFalse(self.path.exists())
                elif op=='run':self.assertTrue((self.case/'must-not-execute').exists())
                elif op=='save':self.assertEqual(json.loads(self.path.read_bytes())['model'],'edited')

    def test_previous_flat_catalog_allows_changes_new_composition_refuses(self):
        for mode in ('body','meta_body','target_body'):
            for op in OPERATIONS:
                self.seed();self.call(op,legacy=True,RHM_TEST_MODE=mode)
                if op=='run':self.assertTrue((self.case/'must-not-execute').exists())
                self.seed();self.no_mutation(op,RHM_TEST_MODE=mode)

    def test_both_directories_complete_peer_bytes_identity_mode_and_membership(self):
        for mode in ('body','replace','mode','remove','add','persist_body','persist_replace','persist_add','persist_remove'):
            for op in OPERATIONS:
                self.seed();self.no_mutation(op,RHM_TEST_MODE=mode)

    def test_target_shadow_bytes_identity_absence_and_presence(self):
        for mode in ('target_body','target_replace','target_remove','target_appear'):
            for op in OPERATIONS:
                self.seed()
                if mode=='target_appear':self.shadow.unlink()
                self.no_mutation(op,RHM_TEST_MODE=mode)

    def test_metadata_content_identity_mode_removal_and_appearance(self):
        for mode in ('meta_body','meta_replace','meta_mode','meta_remove','meta_appear'):
            for op in OPERATIONS:
                self.seed()
                if mode=='meta_appear':self.meta.unlink()
                self.no_mutation(op,RHM_TEST_MODE=mode)

    def test_peer_record_same_bytes_replacement_now_refuses(self):
        for mode in ('record','record_replace'):
            for op in OPERATIONS:
                self.seed();self.no_mutation(op,RHM_TEST_MODE=mode)

    def test_root_replacement_of_either_directory_or_metadata_refuses(self):
        for mode in ('root','persist_root','meta_root'):
            for op in OPERATIONS:
                self.seed();self.no_mutation(op,RHM_TEST_MODE=mode)

    def test_missing_metadata_is_explicit_and_stale_row_is_failure(self):
        for op in OPERATIONS:
            self.seed();self.meta.unlink();self.call(op)
            self.seed();self.meta.write_bytes(b'missing.sh|1\n');self.no_mutation(op,RHM_CHECKS='0')

    def test_persistent_precedence_temp_shadow_cannot_be_authoritative(self):
        for op in OPERATIONS:
            self.seed();self.shadow.write_bytes(self.script_bytes)
            self.no_mutation(op,script=self.shadow,RHM_CHECKS='0')

    def test_temporary_fallback_and_peer_present_in_only_temporary_directory(self):
        for op in OPERATIONS:
            self.seed();self.shadow.write_bytes(self.script_bytes);self.script.unlink()
            self.peer.unlink();self.call(op,script=self.shadow)

    def test_persistent_copy_appears_during_temporary_fallback_refuses(self):
        for binary in self.runners:
            for op in OPERATIONS:
                self.seed();self.shadow.write_bytes(self.script_bytes);self.script.unlink()
                self.no_mutation(op,binary=binary,script=self.shadow,RHM_TEST_MODE='persist_target_appear')

    def test_partial_capture_refusals_are_leak_free_with_sanitizers(self):
        for fault in ('metadata','shadow','record','stale_metadata','alias_roots'):
            self.seed()
            if fault=='metadata':self.meta.unlink();self.meta.symlink_to(self.script)
            elif fault=='shadow':self.shadow.write_bytes(b'#'*(1024*1024+1))
            elif fault=='record':self.peer_record.write_bytes(b'x'*8193)
            elif fault=='stale_metadata':self.meta.write_bytes(b'missing.sh|1\n')
            else:
                for p in self.temporary.iterdir():p.unlink()
                self.temporary.rmdir();self.temporary.symlink_to(self.scripts)
            self.no_mutation('ctl-save',binary=self.runners[1],RHM_CHECKS='0')
            if fault=='alias_roots':self.temporary.unlink()

    def test_32_logical_scripts_include_target_and_copies_deduplicate(self):
        for i in range(30):
            for root in (self.scripts,self.temporary):
                p=root/f'entry{i}.sh';p.write_bytes(b'# fixture\n');p.chmod(0o600)
        self.call('ctl-restore')
        p=self.temporary/'extra.sh';p.write_bytes(b'# fixture\n');p.chmod(0o600)
        for op in OPERATIONS:self.no_mutation(op,RHM_CHECKS='0')

    def test_2mib_counts_both_target_copies_and_all_peer_copies(self):
        self.script.write_bytes(self.script_bytes+b'#'*(1024*1024-len(self.script_bytes)))
        self.shadow.write_bytes(b'#'*(1024*1024-4));self.peer.write_bytes(b'#');self.temp_peer.write_bytes(b'###')
        self.call('ctl-restore')
        self.temp_peer.write_bytes(b'####')
        for op in OPERATIONS:self.no_mutation(op,RHM_CHECKS='0')

    def test_original_per_script_1mib_and_record_8192_limits(self):
        self.peer_record.write_bytes(b'{' + b' '*(8192-2)+b'}');self.call('ctl-restore')
        self.peer_record.write_bytes(b'x'*8193);self.no_mutation('ctl-save',RHM_CHECKS='0')
        self.seed();self.shadow.write_bytes(b'#'*(1024*1024+1));self.no_mutation('ctl-save',RHM_CHECKS='0')

    def test_metadata_16382_inclusive_and_nul_rejected(self):
        self.meta.write_bytes(b'synthetic.sh|'+b'0'*(16382-len(b'synthetic.sh|')));self.call('ctl-restore')
        for raw in (b'x'*16383,b'synthetic.sh|0\x00\n'):
            self.meta.write_bytes(raw);self.no_mutation('ctl-save',RHM_CHECKS='0')

    def test_unsafe_secondary_nodes_fail_closed(self):
        for leaf in ('peer.sh','synthetic.sh','.appmeta'):
            for kind in ('symlink','hardlink','fifo','directory','writable'):
                self.seed();p=self.metadata/leaf if leaf=='.appmeta' else self.temporary/leaf;p.unlink()
                if kind=='symlink':p.symlink_to(self.script)
                elif kind=='hardlink':os.link(self.script,p)
                elif kind=='fifo':os.mkfifo(p,0o600)
                elif kind=='directory':p.mkdir(mode=0o700)
                else:p.touch(mode=0o666);p.chmod(0o666)
                self.no_mutation('ctl-save',RHM_CHECKS='0')

    def test_late_owner_callback_and_sanitized_adversarial_changes(self):
        for binary in self.runners:
            for mode in ('body','target_body','meta_body','record_replace','nested'):
                for op in OPERATIONS:
                    self.seed();self.no_mutation(op,binary=binary,RHM_TEST_MODE=mode,RHM_TEST_AT='2')

    def test_original_source_and_live_duty_guards_preserved(self):
        for op in OPERATIONS:
            for env in ({'RHM_TEST_MODE':'deny'},{'RHM_TEST_MODE':'nested'},
                    {'RHD_TEST_MODE':'wake_bytes'},{'RHD_TEST_MODE':'rebind'},{'RHD_TEST_MODE':'nested'}):
                self.seed();self.no_mutation(op,**env)

    def test_pending_v1_v2_and_invalid_envelope_precede_external_owner(self):
        for version in (1,2):
            encoded=subprocess.run([str(self.runners[0]),'--fixture-v'+str(version)],capture_output=True,check=True).stdout.strip().decode()
            for op in OPERATIONS:
                self.seed();self.record(json.dumps({'lx06_extension_intent_v1':encoded}).encode())
                self.no_mutation(op,RHM_CHECKS='0')
        for op in OPERATIONS:
            self.seed();self.record(b'{"lx06_extension_intent_v1":"bad"}');self.no_mutation(op,RHM_CHECKS='0')

    def test_no_owner_and_missing_secondary_root_never_bootstrap(self):
        for op in OPERATIONS:self.no_mutation(op,RHD_TEST_NO_OWNER='1',RHM_CHECKS='0')
        for p in self.temporary.iterdir():p.unlink()
        self.temporary.rmdir()
        for op in OPERATIONS:self.no_mutation(op,RHM_CHECKS='0')
        self.assertFalse(self.temporary.exists())

    def test_wake_lock_contention_and_missing_lock_refuse(self):
        p=self.locks/'lx06-ww-mutate.lock'
        with p.open('rb') as lock:
            fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
            for op in OPERATIONS:self.no_mutation(op,RHM_CHECKS='0')
        p.unlink()
        for op in OPERATIONS:self.no_mutation(op,RHM_CHECKS='0')
        self.assertFalse(p.exists())

    def test_file_fsync_changes_refuse_commit_dir_fsync_keeps_exact_outcome(self):
        for binary in self.runners:
            for op in ('save','ctl-save'):
                for mode in ('body','meta_body','target_body'):
                    self.seed();self.no_mutation(op,binary=binary,RHM_AFTER_FILE_SYNC=mode)
                    for uncertain in (False,True):
                        self.seed();before=self.path.read_bytes();env={'RHM_AFTER_DIR_SYNC':mode}
                        if uncertain:env['RHCTL_TEST_DIR_FSYNC_FAIL']='1'
                        run=self.call(op,binary=binary,rc=3 if uncertain else 0,**env)
                        self.assertNotEqual(self.path.read_bytes(),before)
                        if uncertain:self.assertEqual(json.loads(run.stdout),{'message':'durability_uncertain'})

    def test_exec_closes_all_borrowed_catalog_and_root_fds(self):
        code='import os,sys; p=[os.readlink("/proc/self/fd/"+n) for n in os.listdir("/proc/self/fd") if int(n)>2 and os.path.exists("/proc/self/fd/"+n)]; assert not any(sys.argv[1] in x or sys.argv[2] in x for x in p),p'
        for binary in self.runners:self.call('run',binary=binary,exec_args=['/usr/bin/python3','-c',code,str(self.case),str(self.store)])

    def test_native_cycles_release_borrows_locks_and_previous_owner(self):
        for binary in self.runners:
            for phase in range(4):
                self.seed();env={'RHM_PHASE':str(phase)}
                if phase==1:env['RHM_TEST_MODE']='meta_body'
                run=self.call('forget',cycles=True,binary=binary,**env)
                self.assertEqual(run.stdout,f'webcatalog_cycles phase={phase} count=80 fd_stable=1 locks_released=1\n'.encode())
                self.native.append(dict(binary=binary.name,stdout=run.stdout.decode(),stderr=run.stderr.decode()))

    def test_materializer_pins_new_tmp_and_fixture_guard(self):
        p=self.preparer;helper=self.work/'script-settings.c';dest=self.work/'invalid-webcatalog';key='ctl-web-declaration-catalog.inc';old=p.PINS[key]
        try:
            p.PINS[key]='0'*64
            with self.assertRaisesRegex(ValueError,'dependency drift'):p.prepare(helper,dest)
            self.assertFalse(dest.exists())
        finally:p.PINS[key]=old
        with self.assertRaises(ValueError):p.prepare(helper,self.work/'webcatalog')
        alias=self.work/'webcatalog-helper-alias';alias.symlink_to(helper)
        with self.assertRaises(ValueError):p.prepare(alias,dest)
        self.assertFalse(dest.exists())
        run=subprocess.run([*self.flags,'-ULX06_EXTENSION_HELPER_WEBCATALOG_FIXTURE',*self.sources,'-o',str(self.work/'must-not-build')],capture_output=True,text=True)
        self.assertNotEqual(run.returncode,0);self.assertIn('helper webcatalog composition is fixture-only',run.stderr)


if __name__=='__main__':unittest.main()

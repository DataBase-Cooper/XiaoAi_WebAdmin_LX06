"""Request-long wake sources through original complete HTTP uninstall."""
import ctypes as C
import fcntl
import importlib.util
import os
from pathlib import Path
import subprocess
import unittest

import test_extension_uninstall_metadata_draft as prior

DRAFT = prior.DRAFT


class ExtensionUninstallWake(prior.ExtensionUninstallMetadata):
    @classmethod
    def setUpClass(cls):
        prior.ExtensionUninstallMetadata.setUpClass.__func__(cls)
        cls.previous_wake_library=cls.http_lib
        spec=importlib.util.spec_from_file_location('uninstall_wake_prepare',
            DRAFT/'prepare-extension-uninstall-wake.py')
        cls.wake_preparer=importlib.util.module_from_spec(spec);spec.loader.exec_module(cls.wake_preparer)
        cls.wake_composition=cls.wake_preparer.prepare(Path(cls.metadata_composition['wrapper']),cls.work)
        for name,old,new in [
            ('extension-uninstall-wake-binding.generated.h',
             '    if(rks_commit_current()) return -1;',
             '    rku_test_before_commit(1);\n    if(rks_commit_current()) return -1;'),
            ('extension-uninstall-metadata-web.generated.h',
             '    rkt_test_before_rename();',
             '    rku_test_before_commit(2);\n    rkt_test_before_rename();')]:
            path=cls.work/name
            path.write_text('static void rku_test_before_commit(int);\n'+cls.preparer.once(path.read_text(),old,new))
        wrapper=Path(cls.wake_composition['wrapper'])
        wrapper.write_text(wrapper.read_text()+'\n#include "test-extension-uninstall-wake.c"\n')
        driver=cls.work/'extension-uninstall-driver.generated.h'
        driver.write_text('#ifdef UNINSTALL_BINDING_HTTP_RUNNER\n'
            'static void rku_native_cases(const char *,const char *,const char *);\n#endif\n'+
            cls.preparer.once(driver.read_text(),'    rkt_native_cases(wake,locks,binding);',
                '    rkt_native_cases(wake,locks,binding);\n    rku_native_cases(wake,locks,binding);'))
        cls.flags+=cls.wake_composition['flags'];cls.sources[1]=cls.wake_composition['wrapper']
        cls.build('extension-uninstall-wake.so',['-shared','-fPIC','-Wl,-z,defs'])
        cls.http_library=cls.work/'extension-uninstall-wake.so';cls.http_lib=C.CDLL(str(cls.http_library))
        for name,function in cls.previous_wake_library.__dict__.items():
            if isinstance(function,C._CFuncPtr):
                getattr(cls.http_lib,name).argtypes=function.argtypes
                getattr(cls.http_lib,name).restype=function.restype
        cls.http_lib.uc_first_init();cls.addClassCleanup(cls.http_lib.http_init)
        cls.http_lib.rku_test_config.argtypes=[C.c_int]
        cls.http_runners=[];cls.http_outputs=[]
        for name,flags in [('wake-normal',[]),('wake-sanitized',
                ['-O1','-g','-fsanitize=address,undefined','-fno-omit-frame-pointer','-fno-pie','-no-pie'])]:
            cls.build(name,['-DUNINSTALL_BINDING_HTTP_RUNNER',*flags]);cls.http_runners.append(cls.work/name)
        cls.extension_report['wake_composition']=cls.wake_composition

    @classmethod
    def tearDownClass(cls):
        report=os.environ.get('LX06_EXTENSION_UNINSTALL_WAKE_REPORT')
        if report:
            saved=os.environ.get('LX06_EXTENSION_UNINSTALL_REPORT')
            try:
                os.environ['LX06_EXTENSION_UNINSTALL_REPORT']=report
                prior.prior.prior.ExtensionUninstall.tearDownClass.__func__(cls)
            finally:
                if saved is None:os.environ.pop('LX06_EXTENSION_UNINSTALL_REPORT',None)
                else:os.environ['LX06_EXTENSION_UNINSTALL_REPORT']=saved

    def wake_seed(self):
        for name,raw in [('wakeword.conf',b'# preserved complete config\n'),('official_xiaoai',b'1\n')]:
            path=self.wake/name;path.write_bytes(raw);path.chmod(0o600)

    def setUp(self):
        super().setUp();self.lib.rku_test_config(0)

    def test_each_wake_file_change_across_external_stages_is_not_adopted(self):
        for name in ('wakeword.conf','official_xiaoai','official_bind'):
            for at in (1,2,4,7,8,9):
                for mode in ('bytes','inode','missing'):
                    self.fresh();self.wake_seed();path=self.wake/name;changed=[]
                    def event(stage):
                        if stage!=at:return
                        if mode=='bytes':path.write_bytes(b'peer.sh\n' if name=='official_bind' else b'0\n')
                        elif mode=='inode':self.replace_metadata_inode(path)
                        else:path.unlink()
                        changed.append(stage)
                    self.events(event);self.assertEqual(self.attempt(),503);self.assertEqual(changed,[at])
                    self.assertTrue(self.record.exists());self.assertEqual(self.receipt()[2:4],[0,0])
                    self.assert_released()

    def test_previous_chain_adopts_wake_change_new_chain_refuses(self):
        current=self.http_lib
        try:
            self.http_lib=self.previous_wake_library;self.lib=self.http_lib;self.fresh();self.wake_seed()
            self.events(lambda stage:(self.wake/'official_xiaoai').write_bytes(b'0\n') if stage==1 else None)
            self.assertEqual(self.attempt(),200)
        finally:self.http_lib=current;self.lib=current
        self.fresh();self.wake_seed()
        self.events(lambda stage:(self.wake/'official_xiaoai').write_bytes(b'0\n') if stage==1 else None)
        self.assertEqual(self.attempt(),503);self.assertTrue(self.record.exists())

    def test_absent_and_empty_sources_are_preserved_but_arrivals_refuse(self):
        for name in ('wakeword.conf','official_xiaoai','official_bind'):
            for raw in (None,b''):
                for arrival in (False,True):
                    self.fresh();self.wake_seed();path=self.wake/name
                    if raw is None:path.unlink()
                    else:path.write_bytes(raw)
                    self.events(lambda stage:path.write_bytes(b'') if arrival and stage==1 else None)
                    self.assertEqual(self.attempt(),503 if arrival else 200)
                    if not arrival:self.assertEqual(path.read_bytes() if path.exists() else None,raw)
                    self.assert_released()

    def test_original_binding_clear_advances_only_binding_and_keeps_complete_other_bytes(self):
        self.fresh();self.wake_seed();paths=[self.wake/n for n in ('wakeword.conf','official_xiaoai')]
        before=[(p.read_bytes(),p.stat().st_ino) for p in paths]
        self.assertEqual(self.attempt(),200);self.assertEqual(self.binding.read_bytes(),b'')
        self.assertEqual(self.receipt(),[6,1,1,1,0,0,0]);self.assertEqual(self.lib.rkt_test_commits(),1)
        self.assertEqual([(p.read_bytes(),p.stat().st_ino) for p in paths],before);self.assert_released()

    def test_wake_lock_is_released_during_external_callbacks(self):
        self.fresh();seen=[]
        def event(stage):
            if not 1<=stage<=9:return
            with self.lock.open('rb') as fd:fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
            seen.append(stage)
        self.events(event);self.assertEqual(self.attempt(),200);self.assertTrue(seen);self.assert_released()

    def test_wake_lock_identity_replaced_between_steps_refuses(self):
        self.fresh()
        self.events(lambda stage:self.replace_metadata_inode(self.lock) if stage==1 else None)
        self.assertEqual(self.attempt(),503);self.assertTrue(self.record.exists());self.assert_released()

    def test_wake_or_lock_directory_replacement_is_not_a_new_root(self):
        for root_name in ('wake','locks'):
            self.fresh();self.wake_seed();root=getattr(self,root_name);old=root.with_name('old-'+root_name)
            def event(stage):
                if stage!=1:return
                root.rename(old);root.mkdir(mode=0o700)
                for source in old.iterdir():
                    target=root/source.name;target.write_bytes(source.read_bytes());target.chmod(0o600)
            self.events(event);self.assertEqual(self.attempt(),503);self.assertTrue(self.record.exists())
            self.assertEqual(self.receipt()[2:4],[0,0]);self.assert_released()

    def test_busy_original_wake_lock_refuses_before_external_callback(self):
        self.fresh();seen=[];self.events(seen.append)
        # The inherited HTTP helper checks that the lock can be acquired on
        # return. Defer that check until THIS fixture releases its own lock.
        released=self.assert_released
        try:
            self.assert_released=lambda:None
            with self.lock.open('rb') as fd:
                fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
                status=self.attempt()
        finally:self.assert_released=released
        self.assertEqual(status,503)
        self.assertFalse([s for s in seen if 1<=s<=12]);self.assertTrue(self.record.exists())
        self.assert_released()

    def test_full_wake_source_boundaries_and_tail_are_retained(self):
        self.fresh();conf=self.wake/'wakeword.conf';official=self.wake/'official_xiaoai'
        conf.write_bytes(b'#'+b'x'*8190+b'\n');conf.chmod(0o600)
        official.write_bytes(b'1\n'+b' '*8190);official.chmod(0o600)
        self.binding.write_bytes(b'peer.sh'+b' '*72)
        before=[p.read_bytes() for p in (conf,official,self.binding)]
        self.assertEqual(self.attempt(),200);self.assertEqual([p.read_bytes() for p in (conf,official,self.binding)],before)
        self.fresh();self.wake_seed();official.write_bytes(b'1\n'+b' '*8190)
        self.events(lambda stage:official.write_bytes(b'1\n'+b' '*8189+b'x') if stage==1 else None)
        self.assertEqual(self.attempt(),503);self.assertTrue(self.record.exists());self.assert_released()

    def test_wake_preparer_refuses_existing_outputs_and_non_tmp_paths(self):
        with self.assertRaisesRegex(ValueError,'refuse existing wake generated output'):
            self.wake_preparer.prepare(Path(self.metadata_composition['wrapper']),self.work)
        with self.assertRaisesRegex(ValueError,'existing direct private TMP wrapper required'):
            self.wake_preparer.prepare(DRAFT/'extension-uninstall-wake.inc',DRAFT)

    def test_final_reader_fence_after_original_writer_gate_blocks_late_wake_changes(self):
        for kind in (1,2):
            self.fresh();self.wake_seed();self.lib.rku_test_config(kind)
            self.assertEqual(self.attempt(),503);self.assertEqual(self.lib.rku_test_count(),1)
            self.assertEqual(self.receipt()[3],0 if kind==1 else 1)
            self.assertEqual(self.lib.rkt_test_commits(),0);self.assertFalse(self.record.exists())
            self.assert_released()
        self.lib.rku_test_config(0)

    def test_wake_change_after_binding_rename_preserves_partial_commit_and_sync(self):
        self.fresh();self.wake_seed();seen=[]
        def event(stage):
            if stage==4001:(self.wake/'official_xiaoai').write_bytes(b'0\n');seen.append(stage)
        self.events(event);self.assertEqual(self.attempt(),503);self.assertEqual(seen,[4001])
        self.assertEqual(self.receipt()[2:4],[1,1]);self.assertEqual(self.receipt()[5],0)
        self.assertEqual(self.binding.read_bytes(),b'');self.assertFalse(self.record.exists())
        self.assertEqual(self.lib.rkt_test_commits(),0);self.assert_released()

    def test_native_ordinary_and_sanitized_http_joint_lifecycle(self):
        super().test_native_ordinary_and_sanitized_http_joint_lifecycle()
        for output in self.http_outputs:
            self.assertIn('wake_sources cases=40 borrowed_clean=1 fd_stable=1',output['stdout'])

    def test_source_limits_and_unsafe_nodes_refuse_before_external_action(self):
        for name,limit in [('wakeword.conf',8192),('official_xiaoai',8192),('official_bind',79)]:
            for kind in ('large','link','fifo'):
                self.fresh();self.wake_seed();path=self.wake/name;path.unlink()
                if kind=='large':path.write_bytes(b'x'*(limit+1));path.chmod(0o600)
                elif kind=='link':path.symlink_to(self.record)
                else:os.mkfifo(path)
                seen=[];self.events(seen.append);self.assertEqual(self.attempt(),503)
                self.assertFalse([s for s in seen if 1<=s<=12]);self.assertTrue(self.record.exists())
                path.unlink();self.assert_released()

    def test_wake_fixture_requires_its_macro(self):
        source=self.work/'missing-wake-macro.c';source.write_text('#include "extension-uninstall-wake.inc"\n')
        p=subprocess.run(['gcc','-I',str(DRAFT),'-fsyntax-only',str(source)],capture_output=True,text=True)
        self.assertNotEqual(p.returncode,0);self.assertIn('uninstall wake sources are fixture-only',p.stderr)


if __name__=='__main__':unittest.main()

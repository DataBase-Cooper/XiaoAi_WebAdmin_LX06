"""Request-long dual script sources through the complete original HTTP chain."""
import ctypes as C
import importlib.util
import os
from pathlib import Path
import subprocess
import unittest

import test_extension_uninstall_draft as prior

DRAFT = prior.DRAFT


class ExtensionUninstallScripts(prior.ExtensionUninstall):
    @classmethod
    def setUpClass(cls):
        prior.ExtensionUninstall.setUpClass.__func__(cls)
        cls.previous_scripts_library = cls.http_lib
        spec = importlib.util.spec_from_file_location('uninstall_scripts_prepare',
            DRAFT/'prepare-extension-uninstall-scripts.py')
        cls.scripts_preparer = importlib.util.module_from_spec(spec);spec.loader.exec_module(cls.scripts_preparer)
        cls.scripts_composition = cls.scripts_preparer.prepare(Path(cls.composition['wrapper']),cls.work)
        wrapper=Path(cls.scripts_composition['wrapper'])
        wrapper.write_text(cls.preparer.once(wrapper.read_text(),'#include "test-recognition-uninstall.c"',
            '#define __wrap_unlinkat rks_original_wrap_unlinkat\n#include "test-recognition-uninstall.c"\n'
            '#undef __wrap_unlinkat\n#define RKS_TEST_IO\n#include "test-extension-uninstall-scripts.c"\n'
            '#undef RKS_TEST_IO'))
        # Mutation at the end of the ORIGINAL writer gate, before syscall.
        # This injection exposes the gap if the final source fence is removed.
        for name,kind in [('extension-uninstall-scripts-web.generated.h',1),
                          ('extension-uninstall-scripts-binding.generated.h',2)]:
            p=cls.work/name
            p.write_text('static void rks_test_before_commit(int);\n'+cls.preparer.once(p.read_text(),
                '    if(rks_commit_current()) return -1;',
                '    rks_test_before_commit(%d);\n    if(rks_commit_current()) return -1;'%kind))
        driver = cls.work/'extension-uninstall-driver.generated.h'
        source = driver.read_text()
        source = cls.preparer.once(source,'    rkn_native_cases(wake,locks,binding);',
            '    rkn_native_cases(wake,locks,binding);\n    rks_native_cases(wake,locks,binding);')
        driver.write_text('#ifdef UNINSTALL_BINDING_HTTP_RUNNER\n'
            'static void rks_native_cases(const char *,const char *,const char *);\n#endif\n'+source+
            '\n#include "test-extension-uninstall-scripts.c"\n')
        cls.flags += cls.scripts_composition['flags'];cls.sources[1] = cls.scripts_composition['wrapper']
        cls.build('extension-uninstall-scripts.so',['-shared','-fPIC','-Wl,-z,defs'])
        cls.http_library = cls.work/'extension-uninstall-scripts.so';cls.http_lib = C.CDLL(str(cls.http_library))
        for name, function in cls.previous_scripts_library.__dict__.items():
            if isinstance(function,C._CFuncPtr):
                getattr(cls.http_lib,name).argtypes=function.argtypes
                getattr(cls.http_lib,name).restype=function.restype
        cls.http_lib.uc_first_init();cls.addClassCleanup(cls.http_lib.http_init)
        cls.http_lib.rks_test_fault.argtypes=[C.c_int,C.c_int]
        cls.http_lib.rks_test_late.argtypes=[C.c_int]
        cls.http_runners=[];cls.http_outputs=[]
        for name,flags in [('uninstall-scripts-normal',[]),('uninstall-scripts-sanitized',
                ['-O1','-g','-fsanitize=address,undefined','-fno-omit-frame-pointer','-fno-pie','-no-pie'])]:
            cls.build(name,['-DUNINSTALL_BINDING_HTTP_RUNNER',*flags]);cls.http_runners.append(cls.work/name)
        cls.extension_report['scripts_composition']=cls.scripts_composition

    @classmethod
    def tearDownClass(cls):
        report=os.environ.get('LX06_EXTENSION_UNINSTALL_SCRIPTS_REPORT')
        if report:
            saved=os.environ.get('LX06_EXTENSION_UNINSTALL_REPORT')
            try:
                os.environ['LX06_EXTENSION_UNINSTALL_REPORT']=report
                prior.ExtensionUninstall.tearDownClass.__func__(cls)
            finally:
                if saved is None:os.environ.pop('LX06_EXTENSION_UNINSTALL_REPORT',None)
                else:os.environ['LX06_EXTENSION_UNINSTALL_REPORT']=saved

    def replace_inode(self,path):
        temporary=path.parent/'test-replacement'
        temporary.write_bytes(path.read_bytes());temporary.chmod(0o755);temporary.replace(path)

    def setUp(self):
        super().setUp();self.lib.rks_test_fault(0,0);self.lib.rks_test_late(0)

    def test_external_target_mutation_is_not_a_new_source(self):
        for root in (self.uploads,self.persistent):
            for mode in ('body','inode','missing','symlink','fifo'):
                self.fresh();path=root/self.name;changed=[]
                def event(stage):
                    if stage!=1:return
                    if mode=='body':path.write_bytes(path.read_bytes()+b'# changed body\n')
                    elif mode=='inode':self.replace_inode(path)
                    else:
                        path.unlink()
                        if mode=='symlink':path.symlink_to(self.record)
                        if mode=='fifo':os.mkfifo(path,0o600)
                    changed.append(stage)
                self.events(event);self.assertEqual(self.attempt(),503);self.assertEqual(changed,[1])
                self.assertTrue(self.record.exists());self.assertTrue(self.meta.exists())
                self.assertEqual(self.binding.read_bytes(),b'uninstall.sh\n')

    def test_previous_chain_adopts_external_target_change_new_chain_refuses(self):
        current=self.http_lib
        try:
            self.http_lib=self.previous_scripts_library;self.lib=self.http_lib;self.fresh()
            path=self.persistent/self.name
            self.events(lambda stage:path.write_bytes(b'#!/bin/sh\n# replacement\nexit 2\n') if stage==1 else None)
            self.assertEqual(self.attempt(),200)
        finally:self.http_lib=current;self.lib=current
        self.fresh();path=self.persistent/self.name
        self.events(lambda stage:path.write_bytes(b'#!/bin/sh\n# replacement\nexit 2\n') if stage==1 else None)
        self.assertEqual(self.attempt(),503);self.assertEqual(self.state(),(True,True,True,True))

    def test_peer_or_shadow_change_between_locked_stages_is_rejected(self):
        for root in (self.uploads,self.persistent):
            for mode in ('body','inode','remove','add'):
                self.fresh();self.peer(self.persistent)
                peer=self.peer(root);before=self.record.read_bytes()
                def event(stage):
                    if stage!=4:return
                    if mode=='body':peer.write_bytes(peer.read_bytes()+b'# changed\n')
                    elif mode=='inode':self.replace_inode(peer)
                    elif mode=='remove':peer.unlink()
                    else:self.peer(root,name='late.sh')
                self.events(event);self.assertEqual(self.attempt(),503)
                self.assertEqual(self.record.read_bytes(),before);self.assertTrue((self.uploads/self.name).exists())
                self.assertEqual(self.binding.read_bytes(),b'uninstall.sh\n')

    def test_missing_target_copy_is_pinned_and_original_noop_still_works(self):
        for root in (self.uploads,self.persistent):
            for arrive in (False,True):
                self.fresh();path=root/self.name;path.unlink()
                if arrive:
                    self.events(lambda stage:self.peer(root,self.name,raw=b'#!/bin/sh\nexit 2\n') if stage==1 else None)
                else:self.events(lambda stage:None)
                self.assertEqual(self.attempt(),503 if arrive else 200)
                if arrive:self.assertTrue(self.record.exists())
                else:self.assertEqual(self.state(),(False,False,False,False))

    def test_own_delete_does_not_authorize_reappearance_before_other_delete(self):
        for root in (self.uploads,self.persistent):
            self.fresh();path=root/self.name;inserted=[]
            def event(stage):
                if stage>=1000 and not path.exists() and not inserted:
                    self.peer(root,self.name,raw=b'#!/bin/sh\n# arrived after delete\nexit 2\n');inserted.append(stage)
            self.events(event);self.assertEqual(self.attempt(),503);self.assertTrue(inserted)
            self.assertIn(b'arrived after delete',path.read_bytes());self.assertTrue(self.record.exists())
            self.assertEqual(self.binding.read_bytes(),b'uninstall.sh\n')

    def test_original_delete_failure_keeps_both_sources_and_later_request_can_retry_explicitly(self):
        self.lib.rks_test_fault(5,0)
        self.assertEqual(self.attempt(),503);self.assertEqual(self.state(),(True,True,True,True))
        self.assertEqual(self.lib.rks_test_commits(),0)
        self.lib.rks_test_fault(0,0);self.init();self.assertEqual(self.attempt(),200)
        self.assertEqual(self.lib.rks_test_commits(),2)

    def test_immediate_post_unlink_reappearance_preserves_successful_syscall_fact(self):
        self.lib.rks_test_fault(0,1);self.assertEqual(self.attempt(),503)
        self.assertEqual(self.lib.rks_test_commits(),1)
        self.assertEqual(self.state(),(True,True,True,True))
        self.assertEqual((self.uploads/self.name).read_bytes(),b'foreign after unlink\n')
        self.assertEqual(self.binding.read_bytes(),b'uninstall.sh\n')

    def test_shadow_change_after_original_metadata_or_binding_gate_blocks_rename(self):
        for kind in (1,2):
            self.fresh();self.peer(self.uploads);self.peer(self.persistent)
            self.lib.rks_test_late(kind);self.assertEqual(self.attempt(),503)
            self.assertEqual(self.lib.rks_test_late_hits(),1)
            self.assertEqual(self.state(),(False,False,False,True))
            self.assertEqual(self.binding.read_bytes(),b'' if kind==1 else b'uninstall.sh\n')
            self.assertIn(b'changed at writer gate',(self.uploads/'peer.sh').read_bytes())
            self.assertEqual(self.receipt()[2:4],[1,1] if kind==1 else [1,0])

    def test_full_executable_tail_beyond_header_is_a_source(self):
        peer=self.peer(raw=b'#!/bin/sh\n'+b'# padding\n'*2000+b'exit 2\n')
        before=peer.read_bytes()
        self.events(lambda stage:peer.write_bytes(before[:-7]+b'exit 3\n') if stage==7 else None)
        self.assertEqual(self.attempt(),503);self.assertEqual(self.state(),(True,True,True,True))

    def test_bad_unselected_shadow_refuses_initial_admission_without_external_stop(self):
        for node in ('symlink','fifo','oversized'):
            self.fresh();self.peer(self.persistent);path=self.uploads/'peer.sh'
            if node=='symlink':path.symlink_to(self.record)
            elif node=='fifo':os.mkfifo(path,0o600)
            else:self.peer(self.uploads,raw=b'x'*(1024*1024+1))
            seen=[];self.events(seen.append);self.assertEqual(self.attempt(),503)
            self.assertEqual([s for s in seen if 1<=s<=12],[])
            self.assertEqual(self.state(),(True,True,True,True))

    def test_two_mebibyte_budget_includes_both_targets_and_shadow_copies(self):
        for extra in (0,1):
            self.fresh()
            # Target bodies are deliberately not reparsed by uninstall. Keep
            # the selected peer's header within the ORIGINAL parser budget.
            for root in (self.uploads,self.persistent):
                (root/self.name).write_bytes(b'#'*(1024*1024-8))
                self.peer(root,raw=b'exit 2\n\n'+b'\n'*extra)
            seen=[];self.events(seen.append);self.assertEqual(self.attempt(),503 if extra else 200)
            if extra:self.assertEqual([s for s in seen if 1<=s<=12],[])

    def test_logical_catalog_union_is_bounded_across_directories(self):
        for overflow in (False,True):
            self.fresh()
            for i in range(31+int(overflow)):
                self.peer(self.uploads if i%2 else self.persistent,name='peer%02d.sh'%i,raw=b'#!/bin/sh\nexit 2\n')
            seen=[];self.events(seen.append);self.assertEqual(self.attempt(),503 if overflow else 200)
            if overflow:self.assertEqual([s for s in seen if 1<=s<=12],[])

    def test_script_source_opt_in_required(self):
        flags=[f for f in self.flags if f!='-DLX06_EXTENSION_UNINSTALL_SCRIPTS_FIXTURE']
        p=subprocess.run([*flags,*self.sources,'-shared','-fPIC','-o',str(self.work/'forbidden-scripts.so')],
            capture_output=True,text=True)
        self.assertNotEqual(p.returncode,0);self.assertIn('uninstall script sources are fixture-only',p.stderr)

    def test_native_ordinary_and_sanitized_http_joint_lifecycle(self):
        super().test_native_ordinary_and_sanitized_http_joint_lifecycle()
        for result in self.http_outputs:
            self.assertIn('script_sources cases=40 borrowed_clean=1 fd_stable=1',result['stdout'])


if __name__=='__main__':unittest.main()

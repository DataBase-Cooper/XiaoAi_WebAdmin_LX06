"""Request-long metadata plus original complete HTTP uninstall and scripts."""
import ctypes as C
import importlib.util
import os
from pathlib import Path
import subprocess
import unittest

import test_extension_uninstall_scripts_draft as prior

DRAFT = prior.DRAFT


class ExtensionUninstallMetadata(prior.ExtensionUninstallScripts):
    @classmethod
    def setUpClass(cls):
        prior.ExtensionUninstallScripts.setUpClass.__func__(cls)
        cls.previous_metadata_library = cls.http_lib
        spec = importlib.util.spec_from_file_location('uninstall_metadata_prepare',
            DRAFT/'prepare-extension-uninstall-metadata.py')
        cls.metadata_preparer = importlib.util.module_from_spec(spec);spec.loader.exec_module(cls.metadata_preparer)
        cls.metadata_composition = cls.metadata_preparer.prepare(Path(cls.scripts_composition['wrapper']),cls.work)
        # Test-only immediate post-syscall replacement; production fixture
        # source and original syscall reports stay intact.
        body = (DRAFT/'extension-uninstall-metadata.inc').read_text()
        body = cls.preparer.once(body,'    int rc=renameat(a,from,b,to);',
            '    int rc=rkt_test_rename(a,from,b,to);')
        (cls.work/'metadata-test.generated.h').write_text(
            'static int rkt_test_rename(int,const char *,int,const char *);\n'+body)
        owner = cls.work/'extension-uninstall-metadata-owner.generated.h'
        owner.write_text(cls.preparer.once(owner.read_text(),'#include "extension-uninstall-metadata.inc"',
            '#include "metadata-test.generated.h"'))
        web=cls.work/'extension-uninstall-metadata-web.generated.h'
        web.write_text('static void rkt_test_before_rename(void);\n'+cls.preparer.once(web.read_text(),
            '    int rc=rkt_rename(a,from,b,to);',
            '    rkt_test_before_rename();\n    int rc=rkt_rename(a,from,b,to);'))
        wrapper = Path(cls.metadata_composition['wrapper'])
        wrapper.write_text(wrapper.read_text()+'\n#include "test-extension-uninstall-metadata.c"\n')
        driver = cls.work/'extension-uninstall-driver.generated.h'
        driver.write_text('#ifdef UNINSTALL_BINDING_HTTP_RUNNER\n'
            'static void rkt_native_cases(const char *,const char *,const char *);\n#endif\n'+
            cls.preparer.once(driver.read_text(),'    rks_native_cases(wake,locks,binding);',
                '    rks_native_cases(wake,locks,binding);\n    rkt_native_cases(wake,locks,binding);'))
        cls.flags += cls.metadata_composition['flags'];cls.sources[1] = str(wrapper)
        cls.build('extension-uninstall-metadata.so',['-shared','-fPIC','-Wl,-z,defs'])
        cls.http_library=cls.work/'extension-uninstall-metadata.so';cls.http_lib=C.CDLL(str(cls.http_library))
        for name,function in cls.previous_metadata_library.__dict__.items():
            if isinstance(function,C._CFuncPtr):
                getattr(cls.http_lib,name).argtypes=function.argtypes
                getattr(cls.http_lib,name).restype=function.restype
        cls.http_lib.rkt_test_config.argtypes=[C.c_int]
        cls.http_lib.uc_first_init();cls.addClassCleanup(cls.http_lib.http_init)
        cls.http_runners=[];cls.http_outputs=[]
        for name,flags in [('metadata-normal',[]),('metadata-sanitized',
                ['-O1','-g','-fsanitize=address,undefined','-fno-omit-frame-pointer','-fno-pie','-no-pie'])]:
            cls.build(name,['-DUNINSTALL_BINDING_HTTP_RUNNER',*flags]);cls.http_runners.append(cls.work/name)
        cls.extension_report['metadata_composition']=cls.metadata_composition

    @classmethod
    def tearDownClass(cls):
        report=os.environ.get('LX06_EXTENSION_UNINSTALL_METADATA_REPORT')
        if report:
            saved=os.environ.get('LX06_EXTENSION_UNINSTALL_REPORT')
            try:
                os.environ['LX06_EXTENSION_UNINSTALL_REPORT']=report
                prior.prior.ExtensionUninstall.tearDownClass.__func__(cls)
            finally:
                if saved is None:os.environ.pop('LX06_EXTENSION_UNINSTALL_REPORT',None)
                else:os.environ['LX06_EXTENSION_UNINSTALL_REPORT']=saved

    def setUp(self):
        super().setUp();self.lib.rkt_test_config(0)

    def replace_metadata_inode(self,path):
        temporary=path.parent/'test-metadata-replacement'
        mode=path.stat().st_mode&0o777
        temporary.write_bytes(path.read_bytes());temporary.chmod(mode);temporary.replace(path)

    def test_metadata_mutation_at_each_external_stage_never_rebaselines(self):
        for at in (1,2,4,7,8,9):
            for mode in ('bytes','inode','missing'):
                self.fresh();before=self.meta.read_bytes();changed=[]
                def event(stage):
                    if stage!=at:return
                    if mode=='bytes':self.meta.write_bytes(before+b'foreign.sh|4\n')
                    elif mode=='inode':self.replace_metadata_inode(self.meta)
                    else:self.meta.unlink()
                    changed.append(stage)
                self.events(event);self.assertEqual(self.attempt(),503);self.assertEqual(changed,[at])
                self.assertEqual(self.lib.rkt_test_commits(),0)
                self.assertTrue(self.record.exists());self.assertEqual(self.binding.read_bytes(),b'uninstall.sh\n')

    def test_previous_chain_adopts_changed_metadata_new_chain_refuses(self):
        current=self.http_lib
        try:
            self.http_lib=self.previous_metadata_library;self.lib=self.http_lib;self.fresh()
            self.events(lambda stage:self.meta.write_bytes(self.meta.read_bytes()+b'peer.sh|4\n') if stage==1 else None)
            self.assertEqual(self.attempt(),200)
        finally:self.http_lib=current;self.lib=current
        self.fresh();self.events(lambda stage:self.meta.write_bytes(self.meta.read_bytes()+b'peer.sh|4\n') if stage==1 else None)
        self.assertEqual(self.attempt(),503);self.assertEqual(self.lib.rkt_test_commits(),0)

    def test_metadata_initial_safety_and_full_capacity_before_external_stop(self):
        for kind in ('oversize','nul','symlink','fifo','hardlink','writable'):
            self.fresh();original=self.meta.read_bytes()
            if kind=='oversize':self.meta.write_bytes(b'x'*16383)
            elif kind=='nul':self.meta.write_bytes(original+b'\0')
            elif kind in ('symlink','fifo','hardlink'):
                self.meta.unlink()
                if kind=='symlink':self.meta.symlink_to(self.record)
                elif kind=='fifo':os.mkfifo(self.meta,0o600)
                else:os.link(self.record,self.meta)
            else:self.meta.chmod(0o666)
            seen=[];self.events(seen.append);self.assertEqual(self.attempt(),503)
            self.assertEqual([s for s in seen if 1<=s<=12],[])
            self.assertTrue(self.record.exists());self.assertEqual(self.lib.rkt_test_commits(),0)

    def test_empty_and_missing_metadata_remain_distinct_and_original_noop_works(self):
        for missing in (False,True):
            for arrive in (False,True):
                self.fresh();self.lib.rkt_test_config(0)
                if missing:self.meta.unlink()
                else:self.meta.write_bytes(b'')
                self.events(lambda stage:self.meta.write_bytes(b'') if arrive and stage==1 else None)
                # Rewriting an empty file changes stat; missing -> empty is
                # also a source change, even though parsed row count is zero.
                self.assertEqual(self.attempt(),503 if arrive else 200)
                if not arrive:
                    self.assertEqual(self.lib.rkt_test_commits(),0 if missing else 1)
                    self.assertEqual(self.meta.exists(),not missing)

    def test_exact_metadata_limit_retains_peer_tail_and_rmw_order(self):
        self.meta.write_bytes(b'uninstall.sh|2\n'+b'\n'*(16382-15))
        self.assertEqual(self.meta.stat().st_size,16382)
        self.assertEqual(self.attempt(),200);self.assertEqual(self.meta.read_bytes(),b'')
        self.assertEqual(self.lib.rkt_test_commits(),1)
        self.fresh();self.lib.rkt_test_config(0)
        raw=b'first.sh|1\n\nfirst.sh|5\nuninstall.sh|2\nlast.sh|3\n\n'
        self.meta.write_bytes(raw);self.assertEqual(self.attempt(),200)
        self.assertEqual(self.meta.read_bytes(),b'first.sh|1\n\nfirst.sh|5\nlast.sh|3\n')
        self.assertEqual(self.lib.rkt_test_commits(),1)

    def test_metadata_change_after_original_final_gate_blocks_rename(self):
        # Final reader fence must check metadata too, including changes
        # arriving after the original request/semantic callbacks.
        self.lib.rkt_test_config(3)
        before=self.meta.read_bytes();self.assertEqual(self.attempt(),503)
        self.assertNotEqual(self.meta.read_bytes(),before);self.assertEqual(self.lib.rkt_test_commits(),0)
        self.assertFalse(self.record.exists());self.assertEqual(self.binding.read_bytes(),b'')

    def test_temporary_bytes_or_same_bytes_inode_replacement_are_rejected(self):
        for kind in ('bytes','inode','symlink','fifo'):
            self.fresh();changed=[]
            def event(stage):
                paths=list(self.metadata.glob('.webd-*'))
                if stage<1000 or not paths or changed:return
                path=paths[0]
                if kind=='bytes':path.write_bytes(b'foreign metadata\n')
                elif kind=='inode':self.replace_metadata_inode(path)
                else:
                    path.unlink()
                    if kind=='symlink':path.symlink_to(self.record)
                    else:os.mkfifo(path,0o600)
                changed.append(path)
            self.events(event);before=self.meta.read_bytes();self.assertEqual(self.attempt(),503)
            self.assertEqual(self.meta.read_bytes(),before);self.assertEqual(self.lib.rkt_test_commits(),0)
            self.assertEqual(len(changed),1)
            if kind=='bytes':self.assertFalse(changed[0].exists())
            else:self.assertTrue(os.path.lexists(changed[0]))  # foreign inode survives cleanup

    def test_failed_rename_preserves_metadata_source_and_partial_receipt(self):
        before=self.meta.read_bytes(),self.meta.stat().st_ino
        self.lib.rkt_test_config(1);self.assertEqual(self.attempt(),503)
        self.assertEqual((self.meta.read_bytes(),self.meta.stat().st_ino),before)
        self.assertEqual(self.lib.rkt_test_commits(),0);self.assertEqual(self.state(),(False,False,False,True))
        self.assertEqual(self.binding.read_bytes(),b'');self.assertEqual(self.receipt()[2:4],[1,1])

    def test_immediate_post_rename_replacement_is_not_authorized_but_commit_stays(self):
        self.lib.rkt_test_config(2);self.assertEqual(self.attempt(),503)
        self.assertEqual(self.lib.rkt_test_commits(),1)
        self.assertEqual(self.meta.read_bytes(),b'foreign after metadata rename\n')
        self.assertEqual(self.lib.rkt_test_published(),1);self.assertEqual(self.lib.rkt_test_parent_sync(),1)
        self.assertFalse(self.record.exists());self.assertEqual(self.binding.read_bytes(),b'')

    def test_metadata_parent_sync_failure_keeps_commit_and_does_not_retry(self):
        seen=[]
        self.events(lambda stage:seen.append(stage-1000) if stage>=1000 and
            self.meta.read_bytes()==b'first.sh|1\nlast.sh|3\n' and not seen else None)
        self.assertEqual(self.attempt(),200);self.assertTrue(seen)
        self.fresh();self.lib.rkt_test_config(0);self.events(lambda stage:None)
        self.lib.uninst_config(0,0,1,0,0,seen[0]);self.assertEqual(self.attempt(),503)
        self.assertEqual(self.lib.rkt_test_commits(),1);self.assertEqual(self.lib.rkt_test_published(),1)
        self.assertEqual(self.lib.rkt_test_sync_error(),1)
        self.assertEqual(self.meta.read_bytes(),b'first.sh|1\nlast.sh|3\n')

    def test_metadata_source_opt_in_required(self):
        flags=[f for f in self.flags if f!='-DLX06_EXTENSION_UNINSTALL_METADATA_FIXTURE']
        p=subprocess.run([*flags,*self.sources,'-shared','-fPIC','-o',str(self.work/'forbidden-metadata.so')],
            capture_output=True,text=True)
        self.assertNotEqual(p.returncode,0);self.assertIn('uninstall metadata sources are fixture-only',p.stderr)

    def test_native_ordinary_and_sanitized_http_joint_lifecycle(self):
        super().test_native_ordinary_and_sanitized_http_joint_lifecycle()
        for result in self.http_outputs:
            self.assertIn('metadata_sources cases=40 borrowed_clean=1 fd_stable=1',result['stdout'])


if __name__=='__main__':unittest.main()

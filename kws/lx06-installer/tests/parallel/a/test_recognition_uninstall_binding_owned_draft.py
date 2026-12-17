"""Hold the exclusively created uninstall binding inode until owner release."""
import ctypes as C
import fcntl
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import unittest

import test_recognition_uninstall_binding_draft as prior

DRAFT = prior.DRAFT


class RecognitionUninstallBindingOwned(unittest.TestCase):
    build=prior.RecognitionUninstallBinding.__dict__['build']
    run_patch=prior.RecognitionUninstallBinding.__dict__['run_patch']
    for _name in ('seed', 'configure', 'callbacks', 'begin',
                  'attempt', 'run_owner', 'response', 'state', 'peer', 'policy',
                  'receipt', 'assert_released'):
        locals()[_name] = getattr(prior.RecognitionUninstallBinding, _name)

    @classmethod
    def setUpClass(cls):
        prior.RecognitionUninstallBinding.setUpClass.__func__(cls)
        # Only test IO gains close/fsync observation. No production hook.
        raw=cls.wrapper.read_text()
        marker='#include "test-recognition-uninstall-binding.c"'
        if raw.count(marker)!=1:raise AssertionError('binding fixture inclusion drift')
        cls.wrapper=cls.work/'uninstall-binding-owned.c'
        cls.wrapper.write_text(raw.replace(marker,
            '#define __wrap_fsync ubo_prior_fsync\n'+marker+'\n#undef __wrap_fsync\n'
            '#include "test-recognition-uninstall-binding-owned.c"'))
        cls.sources[1]=str(cls.wrapper);cls.flags+=['-Wl,--wrap=close']
        cls.build('uninstall-binding-owned.so',['-shared','-fPIC','-Wl,-z,defs'])
        cls.uninstall_library=cls.work/'uninstall-binding-owned.so'
        cls.owned_runners=[];cls.owned_outputs=[]
        for name,flags in [('uninstall-binding-owned-runner',[]),('uninstall-binding-owned-sanitized',
                ['-O1','-g','-fsanitize=address,undefined','-fno-omit-frame-pointer','-fno-pie','-no-pie'])]:
            cls.build(name,['-DUNINSTALL_BINDING_OWNED_RUNNER',*flags]);cls.owned_runners.append(cls.work/name)
        if os.environ.get('LX06_UNINSTALL_BINDING_OWNED_REPORT'):
            def report():
                names=('uninstall-binding-owned.c','ub-original.generated.h','ub-readers.generated.h',
                       'web-uninstall.generated.h','uninstall-binding-owned.so',*[p.name for p in cls.owned_runners])
                Path(os.environ['LX06_UNINSTALL_BINDING_OWNED_REPORT']).write_text(json.dumps(dict(
                    original_binding_sha256=cls.binding_pins,reader_sha256=cls.reader_pins,
                    original_uninstall_sha256=cls.uninstall_pins,
                    private_build_sha256={n:hashlib.sha256((cls.work/n).read_bytes()).hexdigest() for n in names},
                    executed_runners=cls.owned_outputs),indent=2)+'\n')
            cls.addClassCleanup(report)

    def setUp(self):
        prior.RecognitionUninstallBinding.setUp(self)
        self.lib.ubo_config.argtypes=[C.c_int]*3;self.lib.ubo_config(1,0,0)
        self.lib.ub_enable_gate_events.argtypes=[C.c_int]

    def held_refs(self,stat):
        refs=[]
        for name in os.listdir('/proc/self/fd'):
            try:st=os.fstat(int(name))
            except OSError:continue
            if (st.st_dev,st.st_ino)==(stat.st_dev,stat.st_ino):refs.append(int(name))
        return refs

    def assert_both_locks(self):
        for path in (self.lock,self.store/'.lock'):
            with path.open('rb') as fd:
                with self.assertRaises(BlockingIOError):fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)

    def test_inode_already_held_after_original_close_before_rename_hook(self):
        seen=[]
        def event(stage):
            if stage in (2003,2001):
                path=self.wake/('official_bind.tmp' if stage==2003 else 'official_bind')
                self.assertTrue(self.held_refs(path.stat()));self.assert_both_locks();seen.append(stage)
        self.assertEqual(self.run_owner(event=event),(0,1,0));self.assertEqual(seen,[2003,2001])
        self.assertEqual(self.lib.uninst_status(),200);self.assertEqual(self.binding.read_bytes(),b'')
        self.assert_released()

    def test_unlinked_empty_temp_cannot_reuse_or_release_the_original_inode(self):
        changed=[];temp=self.wake/'official_bind.tmp'
        def event(stage):
            if stage==2003:
                st=temp.stat();temp.unlink()
                self.assertTrue(self.held_refs(st));temp.write_bytes(b'');temp.chmod(0o600)
                self.assertNotEqual((temp.stat().st_dev,temp.stat().st_ino),(st.st_dev,st.st_ino))
                changed.append(temp.stat())
        self.assertEqual(self.run_owner(event=event),(0,1,0));self.assertEqual(len(changed),1)
        self.assertEqual(self.lib.uninst_status(),503);self.assertEqual(self.receipt()[1:4],[1,1,0])
        self.assertEqual(temp.stat(),changed[0]);self.assertEqual(temp.read_bytes(),b'')
        self.assertEqual(self.binding.read_bytes(),b'uninstall.sh\n');self.assertEqual(self.state(),(False,False,False,True))
        self.assert_released()

    def test_gate_replacement_nodes_survive_failure_cleanup(self):
        for kind in ('empty','text','symlink','hardlink','fifo','directory'):
            with self.subTest(kind=kind):
                self.seed();self.binding.write_bytes(b'uninstall.sh\n');changed=[]
                temp=self.wake/'official_bind.tmp';held=self.wake/'held.tmp'
                self.lib.ub_config(os.fsencode(self.wake),0);self.lib.ubo_config(1,0,0)
                self.lib.ub_enable_gate_events(1)
                def event(stage):
                    if stage!=2002 or changed:return
                    self.assert_both_locks();temp.rename(held)
                    if kind in ('empty','text'):temp.write_bytes(b'' if kind=='empty' else b'foreign');temp.chmod(0o600)
                    elif kind=='symlink':temp.symlink_to(self.binding)
                    elif kind=='hardlink':os.link(self.binding,temp)
                    elif kind=='fifo':os.mkfifo(temp,0o600)
                    else:temp.mkdir(mode=0o700)
                    changed.append(temp.lstat())
                self.assertEqual(self.run_owner(event=event),(0,1,0));self.assertTrue(changed)
                self.assertEqual(self.lib.uninst_status(),503);self.assertEqual(self.receipt()[1:4],[1,1,0])
                self.assertEqual(temp.lstat(),changed[0]);self.assertEqual(self.binding.read_bytes(),b'uninstall.sh\n')
                self.assert_released()
                if kind=='directory':temp.rmdir()
                else:temp.unlink()
                held.unlink()

    def test_cancellation_does_not_clean_a_replacement(self):
        changed=[];temp=self.wake/'official_bind.tmp';held=self.wake/'held.tmp'
        self.lib.ub_enable_gate_events(1)
        def event(stage):
            if stage==2002 and not changed:
                temp.rename(held);temp.write_bytes(b'foreign');temp.chmod(0o600)
                changed.append(temp.stat());self.lib.uninst_cancel()
        self.assertEqual(self.run_owner(event=event),(0,1,0));self.assertTrue(changed)
        self.assertEqual(temp.stat(),changed[0]);self.assertEqual(self.binding.read_bytes(),b'uninstall.sh\n')
        self.assertEqual(self.lib.uninst_status(),503);self.assert_released()

    def test_sync_failure_before_rename_preserves_substituted_temp(self):
        temp=self.wake/'official_bind.tmp';held=self.wake/'held.tmp';changed=[]
        self.lib.ubo_config(1,1,0)
        def event(stage):
            if stage==2004:
                temp.rename(held);temp.write_bytes(b'foreign');temp.chmod(0o600);changed.append(temp.stat())
        self.assertEqual(self.run_owner(event=event),(0,1,0));self.assertEqual(len(changed),1)
        self.assertEqual(temp.stat(),changed[0]);self.assertEqual(temp.read_bytes(),b'foreign')
        self.assertEqual(self.binding.read_bytes(),b'uninstall.sh\n');self.assertEqual(self.receipt()[1:4],[1,1,0])
        self.assertEqual(self.lib.uninst_status(),503);self.assert_released()

    def test_original_inode_content_or_metadata_changes_are_rejected(self):
        for change in ('write','chmod','touch','rewrite_empty'):
            with self.subTest(change=change):
                self.seed();self.binding.write_bytes(b'uninstall.sh\n');changed=[]
                self.lib.ub_config(os.fsencode(self.wake),0);self.lib.ubo_config(1,0,0)
                temp=self.wake/'official_bind.tmp'
                def event(stage):
                    if stage==2003:
                        if change=='write':temp.write_bytes(b'changed')
                        elif change=='chmod':temp.chmod(0o644)
                        elif change=='touch':os.utime(temp,ns=(1,1))
                        else:temp.write_bytes(b'')
                        changed.append(True)
                self.assertEqual(self.run_owner(event=event),(0,1,0));self.assertTrue(changed)
                self.assertEqual(self.lib.uninst_status(),503);self.assertEqual(self.receipt()[1:4],[1,1,0])
                self.assertFalse(temp.exists());self.assertEqual(self.binding.read_bytes(),b'uninstall.sh\n')
                self.assert_released()

    def test_postrename_empty_replacement_is_uncertain_and_still_synced(self):
        changed=[]
        def event(stage):
            if stage==2001:
                st=self.binding.stat();self.binding.unlink();self.assertTrue(self.held_refs(st))
                self.binding.write_bytes(b'');self.binding.chmod(0o600);changed.append(self.binding.stat())
        self.assertEqual(self.run_owner(event=event),(0,1,0));self.assertEqual(len(changed),1)
        self.assertEqual(self.receipt(),[6,1,1,1,0,0,0]);self.assertEqual(self.lib.ub_value(9),1)
        self.assertEqual(self.binding.stat(),changed[0]);self.assertEqual(self.lib.uninst_status(),503)
        self.assertEqual(self.state(),(False,False,False,True));self.assert_released()

    def test_directory_sync_callback_cannot_rebaseline_committed_binding(self):
        changed=[];self.lib.ubo_config(1,0,1)
        def event(stage):
            if stage==2005:
                self.binding.unlink();self.binding.write_bytes(b'peer.sh\n');self.binding.chmod(0o600)
                changed.append(self.binding.stat())
        self.assertEqual(self.run_owner(event=event),(0,1,0));self.assertEqual(len(changed),1)
        self.assertEqual(self.lib.uninst_status(),503);self.assertEqual(self.receipt()[1:4],[1,1,1])
        self.assertEqual(self.lib.ub_value(9),1);self.assertEqual(self.binding.stat(),changed[0]);self.assert_released()

    def test_ordinary_and_sanitized_native_owned_cycles(self):
        for runner in self.owned_runners:
            for root in (self.uploads,self.persistent,self.metadata,self.logs,self.oldlogs,self.backup):
                shutil.rmtree(root)  # class-owned TMP roots only
            result=subprocess.run([str(runner)],capture_output=True,text=True,timeout=60,
                env={**os.environ,'ASAN_OPTIONS':'detect_leaks=1:halt_on_error=1','UBSAN_OPTIONS':'halt_on_error=1'})
            self.assertEqual((result.returncode,result.stderr),(0,''),result.stdout+result.stderr)
            self.assertIn('20 owned uninstall cycles; cases=240',result.stdout)
            self.owned_outputs.append(dict(name=runner.name,stdout=result.stdout.strip(),stderr_empty=True))
            print(runner.name+': '+result.stdout.strip(),flush=True)


if __name__=='__main__':unittest.main()

"""Original UID cache serializer in an exclusive child of the same owner."""
import ctypes as C
import errno
import hashlib
import os
from pathlib import Path
import subprocess
import unittest

import test_recognition_extension_budget_draft as budget
import test_recognition_extension_exchange_draft as exchange

DRAFT, ROOT = exchange.DRAFT, exchange.ROOT


class CacheView(C.Structure):
    _fields_ = [('running',C.c_void_p),('dir',C.c_int),('fd',C.c_int),
                ('bytes',C.c_void_p),('length',C.c_size_t),('current',C.c_void_p)]


class CacheReceipt(C.Structure):
    _fields_ = [(n,C.c_int) for n in ('attempted','created','prepared','entered',
                                    'observer_result','current_failed','cleanup_failed')]


Observe = C.CFUNCTYPE(C.c_int,C.POINTER(CacheView),C.c_void_p)


class RecognitionExtensionCache(unittest.TestCase):
    prepare_file = 'prepare-extension-cache.py'
    client_file = 'test-extension-budget-client.c'
    for _name in ('run_patch','peer','policy','audit','meta_write','new_session','declare','visible',
                  'invoke','assert_free','cache_bytes','write_cache','request','handoff','state','clean',
                  'resource_stage','launch_stage','build','control','session_peer'):
        locals()[_name] = exchange.RecognitionExtensionExchange.__dict__[_name]

    @classmethod
    def compile(cls, command):
        exchange.RecognitionExtensionExchange.compile.__func__(cls,
            [*command[:1],'-DLX06_RECOGNITION_EXTENSION_CACHE_FIXTURE',*command[1:]])

    @classmethod
    def setUpClass(cls):
        exchange.RecognitionExtensionExchange.setUpClass.__func__(cls)
        cls.lib.rxb_config.argtypes=[C.c_int64,C.c_uint]
        cls.lib.rxb_fault.argtypes=[C.c_int,C.c_int]
        cls.lib.rxb_value.argtypes=[C.c_int];cls.lib.rxb_value.restype=C.c_int64
        cls.lib.rxct_consume.argtypes=[C.c_void_p,Observe,C.c_void_p,C.POINTER(CacheReceipt)]
        cls.lib.rxct_current.argtypes=[C.POINTER(CacheView)]
        cls.lib.rxct_config.argtypes=[C.c_int]

    def setUp(self):
        exchange.RecognitionExtensionExchange.setUp(self)
        self.assertEqual(self.lib.rxb_value(0),0)
        self.assertEqual(self.lib.rxb_config(2000,512),0)
        self.lib.rxct_config(0)

    def stage(self,mode='normal',*,observe=None,before=None,fault=0,repeat=False,**kwargs):
        errors=[];seen=[];receipt=CacheReceipt(*([77]*7));calls=[]
        def source_identity():
            st=(self.cache/'dynamic.json').stat()
            return (st.st_dev,st.st_ino,st.st_uid,st.st_gid,st.st_mode,st.st_nlink,
                    st.st_size,st.st_mtime_ns,st.st_ctime_ns)
        cache_before=(self.cache/'dynamic.json').read_bytes(),source_identity()
        @Observe
        def observer(p,ctx):
            try:
                self.assertEqual(self.lib.rxct_current(p),0)
                self.assertEqual(self.lib.rxrt_current(C.cast(p.contents.running,
                    C.POINTER(exchange.prior.View))),0)
                seen.append(C.cast(p,C.c_void_p).value)
                self.assertFalse((self.cache/'input.json').exists())
                self.assertEqual(((self.cache/'dynamic.json').read_bytes(),source_identity()),cache_before)
                return 0 if observe is None else observe(p)
            except BaseException as error:errors.append(error);return -1
        def running(p,control):
            if before:before(p,control)
            self.lib.rxct_config(fault)
            rc=self.lib.rxct_consume(p,observer,None,C.byref(receipt));calls.append(rc)
            if repeat:
                again=CacheReceipt(*([77]*7))
                self.assertLess(self.lib.rxct_consume(p,observer,None,C.byref(again)),0)
                self.assertEqual(again.attempted,77)
            return rc
        # Admitted cache bytes and held identity must survive this staging step.
        # Unexpected private children are inspected by individual refusal tests.
        original_clean=self.clean
        self.clean=lambda: self.assert_free()
        try:result=budget.RecognitionExtensionBudget.stage(self,mode,observe=running,**kwargs)
        finally:self.clean=original_clean
        if errors:raise errors[0]
        self.assertEqual(self.lib.rxct_active(),0)
        self.executed.append(dict(method=self.id(),stage_receipt={n:getattr(receipt,n)
            for n,_ in receipt._fields_},stage_calls=calls,fault=fault))
        return result,receipt,seen

    def test_original_full_cache_bytes_uid_and_same_owner(self):
        expected=(self.cache/'dynamic.json').read_bytes()
        def observe(p):
            v=p.contents;st=os.fstat(v.fd)
            self.assertEqual((st.st_uid,st.st_gid,st.st_nlink,st.st_mode&0o7777),(61000,61000,1,0o600))
            self.assertEqual(C.string_at(v.bytes,v.length),expected)
            self.assertEqual(os.pread(v.fd,v.length,0),expected)
            self.assertEqual((os.fstat(v.dir).st_uid,os.fstat(v.dir).st_mode&0o7777),(0,0o700))
            self.assertEqual(sorted(os.listdir(v.dir)),['dynamic.json'])
            self.assertLess(self.lib.rxct_current(C.cast(1,C.POINTER(CacheView))),0)
            return 0
        result,r,seen=self.stage(observe=observe,repeat=True)
        self.assertEqual((result[0],r.attempted,r.created,r.prepared,r.entered,r.cleanup_failed),(0,1,1,1,1,0))
        self.assertEqual(len(seen),1)
        self.assertLess(self.lib.rxct_current(C.cast(seen[0],C.POINTER(CacheView))),0)
        self.clean()

    def test_explicit_root_identity_uses_same_original_handoff(self):
        self.script.write_bytes(b'# LX06-RUN: root\n'+self.script.read_bytes());self.session.load()
        def observe(p):self.assertEqual(os.fstat(p.contents.fd).st_uid,0);return 0
        self.assertEqual(self.stage(observe=observe)[0][0],0);self.clean()

    def test_stale_source_cache_uses_seed_without_adopting_stale_file(self):
        self.write_cache(declaration=b'old-declaration');self.session.load()
        def observe(p):
            self.assertEqual((p.contents.fd,p.contents.length,os.listdir(p.contents.dir)),(-1,0,[]))
            return 0
        raw=self.request(values=dict(model='seed',credential='fixture_private'))
        result,r,_=self.stage(raw=raw,observe=observe)
        self.assertEqual((result[0],r.prepared,r.entered,r.cleanup_failed),(0,1,1,0));self.clean()

    def test_options_and_current_values_keep_original_encoded_bytes(self):
        self.write_cache(current=dict(values=dict(model='fresh')));self.session.load()
        expected=(self.cache/'dynamic.json').read_bytes()
        def observe(p):self.assertEqual(C.string_at(p.contents.bytes,p.contents.length),expected);return 0
        self.assertEqual(self.stage(observe=observe)[0][0],0);self.clean()

    def test_write_partial_rename_and_chown_errors_cleanup_without_source_changes(self):
        for fault in (1,2,4,5):
            self.session.load()
            result,r,seen=self.stage(fault=fault,repeat=True)
            self.assertEqual((result[0],r.created,r.prepared,r.entered,r.cleanup_failed,seen),(1,1,0,0,0,[]))
            self.clean()

    def test_short_writes_use_original_loop_without_truncation(self):
        expected=(self.cache/'dynamic.json').read_bytes()
        def observe(p):self.assertEqual(C.string_at(p.contents.bytes,p.contents.length),expected);return 0
        self.assertEqual(self.stage(fault=3,observe=observe)[0][0],0);self.clean()

    def test_pathological_one_byte_writes_exhaust_shared_budget_without_publish(self):
        result,r,seen=self.stage(fault=6,repeat=True)
        self.assertEqual((result[0],r.prepared,r.entered,r.current_failed,r.cleanup_failed,seen),(1,0,0,1,0,[]))
        self.assertEqual(self.lib.rxb_value(1),errno.E2BIG);self.clean()

    def test_observer_error_is_not_success_and_cleans_owned_child(self):
        result,r,_=self.stage(observe=lambda p:-9)
        self.assertEqual((result[0],r.observer_result,r.current_failed,r.cleanup_failed),(1,-9,0,0));self.clean()

    def test_upstream_identity_revocation_cleans_local_owned_inode(self):
        control=[]
        def before(p,c):control.append(c)
        def observe(p):self.control(control[0],'mode:ticks-change');return 0
        result,r,_=self.stage(before=before,observe=observe)
        self.assertEqual((result[0],r.current_failed,r.cleanup_failed),(1,1,0));self.clean()

    def test_source_revocation_then_restore_does_not_reopen_cache_borrow(self):
        def observe(p):
            raw=self.script.read_bytes();self.script.write_bytes(raw+b'# revoked\n')
            self.assertLess(self.lib.rxct_current(p),0)
            self.script.write_bytes(raw)
            self.assertLess(self.lib.rxct_current(p),0);return 0
        result,r,_=self.stage(observe=observe)
        self.assertEqual((result[0],r.current_failed,r.cleanup_failed),(1,1,0));self.clean()

    def test_shared_budget_expiry_closes_staging_and_still_cleans(self):
        def observe(p):self.lib.rxb_fault(1,10000);return 0
        result,r,_=self.stage(observe=observe)
        self.assertEqual((result[0],r.current_failed,r.cleanup_failed),(1,1,0));self.clean()

    def test_foreign_replacement_is_not_unlinked_or_chowned(self):
        def observe(p):
            v=p.contents;os.unlink('dynamic.json',dir_fd=v.dir)
            fd=os.open('dynamic.json',os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600,dir_fd=v.dir)
            os.write(fd,b'foreign');os.close(fd);return 0
        result,r,_=self.stage(observe=observe)
        self.assertEqual((result[0],r.current_failed,r.cleanup_failed),(1,1,1))
        child=next(self.cache.glob('.webd-cache-*'));foreign=child/'dynamic.json'
        self.assertEqual((foreign.read_bytes(),foreign.stat().st_uid),(b'foreign',0))
        foreign.unlink();child.rmdir();self.clean()

    def test_same_inode_rewrite_or_permission_change_quarantines_child(self):
        for kind in ('bytes','mode','hardlink','gid'):
            self.session.load()
            def observe(p):
                v=p.contents
                if kind=='bytes':os.pwrite(v.fd,b'X',0)
                elif kind=='mode':os.fchmod(v.fd,0o644)
                elif kind=='gid':os.fchown(v.fd,61000,61001)
                else:os.link('dynamic.json','alias',src_dir_fd=v.dir,dst_dir_fd=v.dir)
                return 0
            result,r,_=self.stage(observe=observe)
            self.assertEqual((result[0],r.current_failed,r.cleanup_failed),(1,1,1))
            child=next(self.cache.glob('.webd-cache-*'))
            for f in child.iterdir():f.unlink()
            child.rmdir();self.clean()

    def test_uncertain_or_wrong_start_identity_never_creates_stage(self):
        for mode in ('lost','ticks-change','uid-change'):
            self.session.load();result,r,seen=self.stage(mode)
            self.assertEqual((result[0],r.attempted,seen),(1,77,[]));self.clean()

    def test_exposed_view_mutation_latches_and_never_closes_foreign_fd(self):
        for field in ('running','dir','fd','bytes','length','current'):
            self.session.load();foreign=os.open('/dev/null',os.O_RDONLY|os.O_CLOEXEC)
            try:
                def observe(p):
                    v=p.contents;old=getattr(v,field)
                    setattr(v,field,foreign if field in ('dir','fd') else 1)
                    self.assertLess(self.lib.rxct_current(p),0)
                    setattr(v,field,old)
                    self.assertLess(self.lib.rxct_current(p),0);return 0
                result,r,_=self.stage(observe=observe)
                self.assertEqual((result[0],r.current_failed,r.cleanup_failed),(1,1,0))
                os.fstat(foreign);self.clean()
            finally:os.close(foreign)

    def test_stage_directory_replacement_is_preserved(self):
        names=[]
        def observe(p):
            child=Path(os.readlink('/proc/self/fd/'+str(p.contents.dir)))
            moved=child.with_name(child.name+'-held');child.rename(moved)
            child.mkdir(mode=0o700);(child/'foreign').write_bytes(b'keep')
            names.extend((child,moved));return 0
        result,r,_=self.stage(observe=observe)
        self.assertEqual((result[0],r.current_failed,r.cleanup_failed),(1,1,1))
        child,moved=names;self.assertEqual((child/'foreign').read_bytes(),b'keep')
        for folder in (child,moved):
            for f in folder.iterdir():f.unlink()
            folder.rmdir()
        self.clean()

    def test_native_normal_and_sanitized_execute_staging(self):
        for runner,server in zip(self.runners,self.servers):
            with self.session_peer(server=server) as control:
                p=subprocess.run([str(runner),str(self.work)],pass_fds=(control.fileno(),),
                    capture_output=True,text=True,timeout=90,
                    env=dict(os.environ,LX06_SESSION_CONTROL_FD=str(control.fileno()),
                             ASAN_OPTIONS='detect_leaks=1:abort_on_error=1',UBSAN_OPTIONS='halt_on_error=1'))
                self.assertEqual((p.returncode,p.stderr),(0,''),p.stdout+p.stderr)
                self.assertEqual(p.stdout.count('uid_cache_staged=1 source_unchanged=1 input_published=0'),4)
                self.assertEqual(p.stdout.count('uid_cache_native_fault='),10)
                for fault in range(6):self.assertIn('uid_cache_native_fault='+str(fault)+' ',p.stdout)
                self.executed.append(dict(runner=runner.name,server=server.name,stdout=p.stdout,
                    stats=self.control(control,'stats')))

    def test_source_drift_and_private_output_guard(self):
        spec=self.prepare
        with self.assertRaises(ValueError):spec.prepare(exchange.KEEPER,self.wrapper,self.composed)
        fake=self.work/'cache-source-drift';(fake/'webd').mkdir(parents=True)
        original=exchange.KEEPER.parent.parent/'webd/app-extension-options.h'
        (fake/'webd/app-extension-options.h').write_bytes(original.read_bytes()+b'\n')
        refused=self.work/'cache-source-refused'
        with self.assertRaisesRegex(ValueError,'source drift'):
            spec.prepare(fake/'robust/keeper.c',self.wrapper,refused)
        self.assertFalse(refused.exists())
        self.assertFalse(self.pins['uid_cache_staging']['source_cache_replaced'])
        for name in ('recognition-extension-cache.inc','test-extension-cache.c'):
            p=subprocess.run(['gcc','-x','c','-fsyntax-only',str(DRAFT/name)],capture_output=True,text=True,timeout=10)
            self.assertNotEqual(p.returncode,0);self.assertIn('fixture-only',p.stderr)


if __name__=='__main__':unittest.main()

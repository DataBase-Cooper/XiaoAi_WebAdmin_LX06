"""Same-call directory UID handoff; real host DAC, synthetic keeper identity."""
import ctypes as C
import hashlib
import json
import os
import subprocess
import sys
import unittest

import test_recognition_extension_publish_draft as publish
import test_recognition_extension_exchange_draft as exchange


class View(C.Structure):
    _fields_=[('publish',C.POINTER(publish.View)),('dir',C.c_int),('current',C.c_void_p)]


class Receipt(C.Structure):
    _fields_=[(n,C.c_int) for n in ('attempted','granted','entered','observer_result',
                                 'current_failed','restored','restore_failed','uncertain')]


Observe=C.CFUNCTYPE(C.c_int,C.POINTER(View),C.c_void_p)


class RecognitionExtensionDirectory(unittest.TestCase):
    prepare_file='prepare-extension-directory.py'
    client_file='test-extension-budget-client.c'
    for _name in ('run_patch','peer','policy','audit','meta_write','new_session','declare','visible',
                  'invoke','assert_free','cache_bytes','write_cache','request','handoff','state','clean',
                  'resource_stage','launch_stage','build','control','session_peer'):
        locals()[_name]=exchange.RecognitionExtensionExchange.__dict__[_name]

    @classmethod
    def compile(cls,command):
        publish.RecognitionExtensionPublish.compile.__func__(cls,
            [*command[:1],'-DLX06_RECOGNITION_EXTENSION_DIRECTORY_FIXTURE',*command[1:]])

    @classmethod
    def setUpClass(cls):
        publish.RecognitionExtensionPublish.setUpClass.__func__(cls)
        cls.lib.rxdt_consume.argtypes=[C.POINTER(publish.View),Observe,C.c_void_p,C.POINTER(Receipt)]
        cls.lib.rxdt_current.argtypes=[C.POINTER(View)]
        cls.lib.rxdt_config.argtypes=[C.c_int]

    def setUp(self):
        publish.RecognitionExtensionPublish.setUp(self)
        self.lib.rxdt_config(0)

    def stage(self,*,observe=None,before=None,after=None,fault=0,repeat=False,**kwargs):
        errors=[];seen=[];receipt=Receipt(*([77]*8));original=[]
        def published(p,control):
            try:
                original.append(os.fstat(p.contents.dir))
                if before:before(p,control)
                @Observe
                def observer(v,ctx):
                    try:
                        self.assertEqual(self.lib.rxdt_current(v),0)
                        seen.append(C.cast(v,C.c_void_p).value)
                        return 0 if observe is None else observe(v,control)
                    except BaseException as error:errors.append(error);return -1
                self.lib.rxdt_config(fault)
                rc=self.lib.rxdt_consume(p,observer,None,C.byref(receipt))
                if repeat:
                    again=Receipt(*([77]*8))
                    self.assertLess(self.lib.rxdt_consume(p,observer,None,C.byref(again)),0)
                    self.assertEqual(again.attempted,77)
                if receipt.restored:
                    actual=os.fstat(p.contents.dir);expected=original[-1]
                    fields=('st_dev','st_ino','st_uid','st_gid','st_mode','st_size','st_nlink','st_mtime_ns')
                    self.assertEqual(tuple(getattr(actual,n) for n in fields),
                                     tuple(getattr(expected,n) for n in fields))
                if after:after(p,control)
                return rc
            except BaseException as error:errors.append(error);return -1
        result=publish.RecognitionExtensionPublish.stage(self,observe=published,**kwargs)
        if errors:raise errors[0]
        self.assertEqual(self.lib.rxdt_active(),0)
        self.executed.append(dict(method=self.id(),directory_receipt={n:getattr(receipt,n) for n,_ in receipt._fields_},
                                  directory_calls=self.lib.rxdt_call_count()))
        return result,receipt,seen

    def probe(self,dirfd,uid,mutate=False):
        # Separate HOST child only, never the synthetic keeper job or script.
        # Inherited directory fd removes unrelated /tmp ancestor permissions
        # from this DAC test; no input/cache file descriptor is inherited.
        code='''import os,sys,json,hashlib
d=int(sys.argv[1]);out={}
for name in ('input.json','dynamic.json','state.json','input.new'):
    try:
        f=os.open(name,os.O_RDONLY|os.O_NOFOLLOW,dir_fd=d)
        try:out[name]=hashlib.sha256(os.read(f,65536)).hexdigest()
        finally:os.close(f)
    except OSError as e:out[name]=e.errno
if sys.argv[2]=='mutate':
    f=os.open('input.json',os.O_WRONLY|os.O_NOFOLLOW,dir_fd=d)
    try:out['mutated']=os.write(f,b'changed')
    finally:os.close(f)
print(json.dumps(out,sort_keys=True))
'''
        def drop():os.setgroups([]);os.setresgid(uid,uid,uid);os.setresuid(uid,uid,uid)
        p=subprocess.run([sys.executable,'-c',code,str(dirfd),'mutate' if mutate else 'read'],pass_fds=(dirfd,),
                         preexec_fn=drop,capture_output=True,text=True,timeout=10)
        self.assertEqual((p.returncode,p.stderr),(0,''))
        result=json.loads(p.stdout)
        self.executed.append(dict(method=self.id(),host_dac_uid=uid,mutated=mutate,result=result,
                                  inherited_file_fds=0,actual_keeper_job=False))
        return result

    def repair_private_fixture(self):
        # Explicit test repair is NOT a runtime restoration claim.
        os.chown(self.cache,0,0);self.cache.chmod(0o700)
        for path in self.cache.iterdir():
            if path.is_dir():
                for child in path.iterdir():child.unlink()
                path.rmdir()
            else:path.unlink()
        self.write_cache()
        self.clean()

    def test_same_uid_mode_original_bytes_and_conditional_restore_all_cache_branches(self):
        for kind in ('cached','missing','stale'):
            def observer(p,c):
                v=p.contents;st=os.fstat(v.dir)
                self.assertEqual((st.st_uid,st.st_gid,st.st_mode&0o7777),(61000,61000,0o700))
                self.assertEqual(self.lib.rxpt_current(v.publish),0)
                return 0
            result,r,seen=self.stage(kind=kind,observe=observer,repeat=True)
            self.assertEqual((result[0],r.attempted,r.granted,r.entered,r.current_failed,r.restored,
                              r.restore_failed,r.uncertain),(0,1,1,1,0,1,0,0))
            self.assertEqual(self.lib.rxdt_call_count(),2)
            self.assertLess(self.lib.rxdt_current(C.cast(seen[0],C.POINTER(View))),0)
            self.assertEqual((self.cache.stat().st_uid,self.cache.stat().st_mode&0o7777),(0,0o700))
            self.assert_free()

    def test_real_uid_can_read_only_during_grant_unrelated_uid_cannot(self):
        for kind in ('cached','missing','stale'):
            def before(p,c):self.assertEqual(self.probe(p.contents.dir,61000)['input.json'],13)
            def observer(p,c):
                permitted=self.probe(p.contents.dir,61000)
                raw=self.request() if kind=='cached' else self.request(values=dict(model='seed',credential='fixture_private'))
                self.assertEqual(permitted['input.json'],hashlib.sha256(raw).hexdigest())
                self.assertEqual(permitted['state.json'],13)
                self.assertEqual(permitted['input.new'],2)
                if kind=='cached':self.assertIsInstance(permitted['dynamic.json'],str)
                else:self.assertEqual(permitted['dynamic.json'],2)
                self.assertEqual(set(self.probe(p.contents.dir,61001).values()),{13})
                return 0
            result,r,_=self.stage(kind=kind,before=before,observe=observer,after=before)
            self.assertEqual((result[0],r.restored),(0,1));self.assert_free()

    def test_root_job_uses_confirmed_grant_and_inverse(self):
        self.script.write_bytes(b'# LX06-RUN: root\n'+self.script.read_bytes())
        result,r,_=self.stage(observe=lambda p,c:self.assertEqual(os.fstat(p.contents.dir).st_uid,0) or 0)
        self.assertEqual((result[0],r.granted,r.restored,self.lib.rxdt_call_count()),(0,1,1,2));self.clean()

    def test_forward_refusal_and_lost_reply_never_open_observer(self):
        for fault,calls in ((1,1),(11,2)):
            result,r,seen=self.stage(fault=fault,repeat=True)
            self.assertEqual((result[0],r.granted,r.entered,r.current_failed,r.restored,r.uncertain,len(seen)),
                             (1,0,0,1,1,1,0))
            self.assertEqual(self.lib.rxdt_call_count(),calls);self.clean()

    def test_lost_inverse_reply_restores_but_remains_failure(self):
        result,r,_=self.stage(fault=12)
        self.assertEqual((result[0],r.entered,r.restored,r.restore_failed,r.uncertain),(1,1,1,0,1));self.clean()

    def test_failed_inverse_quarantines_original_directory_and_files(self):
        result,r,_=self.stage(fault=2)
        self.assertEqual((result[0],r.entered,r.restored,r.restore_failed,r.uncertain),(1,1,0,1,1))
        self.assertEqual(self.cache.stat().st_uid,61000)
        self.assertEqual((self.cache/'input.json').read_bytes(),self.request())
        self.repair_private_fixture()

    def test_observer_error_restores_without_retry(self):
        result,r,_=self.stage(observe=lambda p,c:-9)
        self.assertEqual((result[0],r.observer_result,r.current_failed,r.restored),(1,-9,1,1));self.clean()

    def test_source_recovery_cannot_reopen_grant(self):
        def observer(p,c):
            raw=self.script.read_bytes();self.script.write_bytes(raw+b'# revoked\n')
            self.assertLess(self.lib.rxdt_current(p),0)
            self.script.write_bytes(raw);self.assertLess(self.lib.rxdt_current(p),0);return 0
        result,r,_=self.stage(observe=observer)
        self.assertEqual((result[0],r.current_failed,r.restored),(1,1,1));self.clean()

    def test_same_job_full_ticks_and_uid_are_still_required(self):
        for mode in ('ticks-change','uid-change'):
            result,r,_=self.stage(observe=lambda p,c:self.control(c,'mode:'+mode) and 0)
            self.assertEqual((result[0],r.current_failed,r.restored),(1,1,1));self.clean()

    def test_budget_is_shared_and_revocation_still_restores(self):
        for kind in ('clock','rpc'):
            def observer(p,c):
                if kind=='clock':self.lib.rxb_fault(1,10000)
                else:
                    for _ in range(512):
                        if self.lib.rxdt_current(p)<0:break
                    self.assertGreaterEqual(self.lib.rxb_value(1),1)
                return 0
            result,r,_=self.stage(observe=observer)
            self.assertEqual((result[0],r.current_failed,r.restored),(1,1,1));self.clean()

    def test_invalid_and_reentrant_views_do_not_touch_receipts(self):
        def observer(p,c):
            nested=Receipt(*([77]*8))
            @Observe
            def forbidden(v,ctx):raise AssertionError('reentry')
            self.assertLess(self.lib.rxdt_consume(p.contents.publish,forbidden,None,C.byref(nested)),0)
            self.assertEqual(nested.attempted,77)
            self.assertLess(self.lib.rxdt_current(C.cast(1,C.POINTER(View))),0)
            self.assertEqual(self.lib.rxdt_current(p),0);return 0
        result,r,_=self.stage(observe=observer)
        self.assertEqual((result[0],r.restored),(0,1));self.clean()

    def test_borrowed_view_cannot_redirect_cleanup(self):
        for field in ('publish','dir','current'):
            def observer(p,c):
                v=p.contents;old=getattr(v,field)
                if field=='publish':old=C.cast(old,C.c_void_p).value
                setattr(v,field,C.cast(1,C.POINTER(publish.View)) if field=='publish' else 1)
                self.assertLess(self.lib.rxdt_current(p),0)
                setattr(v,field,C.cast(old,C.POINTER(publish.View)) if field=='publish' else old)
                self.assertLess(self.lib.rxdt_current(p),0);return 0
            result,r,_=self.stage(observe=observer)
            self.assertEqual((result[0],r.current_failed,r.restored),(1,1,1));self.clean()

    def test_mode_gid_entry_and_input_mutation_revoke_and_quarantine(self):
        for kind in ('mode','gid','entry','input'):
            def observer(p,c):
                if kind=='mode':self.cache.chmod(0o750)
                elif kind=='gid':os.chown(self.cache,61000,61001)
                elif kind=='entry':(self.cache/'foreign').write_bytes(b'foreign')
                else:(self.cache/'input.json').write_bytes(b'changed')
                return 0
            result,r,_=self.stage(observe=observer)
            self.assertEqual((result[0],r.current_failed),(1,1))
            if kind=='input':self.assertEqual((r.restored,r.restore_failed),(1,0))
            else:self.assertEqual((r.restored,r.restore_failed),(0,1))
            self.repair_private_fixture()

    def test_replaced_directory_is_never_adopted_or_chowned(self):
        saved=self.cache.with_name(self.cache.name+'-held')
        def observer(p,c):
            self.cache.rename(saved);self.cache.mkdir(mode=0o700)
            (self.cache/'foreign').write_bytes(b'foreign');return 0
        result,r,_=self.stage(observe=observer)
        self.assertEqual((result[0],r.current_failed,r.restored,r.restore_failed),(1,1,0,1))
        self.assertEqual((self.cache.stat().st_uid,(self.cache/'foreign').read_bytes()),(0,b'foreign'))
        self.assertEqual(saved.stat().st_uid,61000)
        (self.cache/'foreign').unlink();self.cache.rmdir();saved.rename(self.cache)
        self.repair_private_fixture()

    def test_real_same_uid_mutation_is_detected_without_adopting_new_bytes(self):
        def observer(p,c):
            self.assertEqual(self.probe(p.contents.dir,61000,mutate=True)['mutated'],7)
            return 0
        result,r,_=self.stage(observe=observer)
        self.assertEqual((result[0],r.current_failed,r.restored),(1,1,1))
        self.assertEqual((self.cache/'input.json').read_bytes()[:7],b'changed')
        self.repair_private_fixture()

    def test_ancestor_change_quarantines_even_with_same_leaf_inode(self):
        parent=self.cache.parent;mode=parent.stat().st_mode&0o7777
        def observer(p,c):parent.chmod(mode^0o010);return 0
        try:
            result,r,_=self.stage(observe=observer)
            self.assertEqual((result[0],r.current_failed,r.restored,r.restore_failed),(1,1,0,1))
            self.assertEqual(self.cache.stat().st_uid,61000)
        finally:parent.chmod(mode)
        self.repair_private_fixture()

    def test_original_native_owner_and_sanitizers_execute_directory_handoff(self):
        for runner,server in zip([*self.runners,*self.seed_runners],self.servers*2):
            with self.session_peer(server=server) as control:
                p=subprocess.run([str(runner),str(self.work)],pass_fds=(control.fileno(),),
                    capture_output=True,text=True,timeout=90,
                    env=dict(os.environ,LX06_SESSION_CONTROL_FD=str(control.fileno()),
                        ASAN_OPTIONS='detect_leaks=1:abort_on_error=1',UBSAN_OPTIONS='halt_on_error=1'))
                self.assertEqual((p.returncode,p.stderr),(0,''),p.stdout+p.stderr)
                self.assertEqual(p.stdout.count('directory_handoff_native=1 same_uid=1 mode=0700 executor=0'),
                                 10 if runner in self.seed_runners else 4)
                self.executed.append(dict(runner=runner.name,server=server.name,stdout=p.stdout,
                    stats=self.control(control,'stats')))

    def test_new_output_is_required_and_source_seams_are_exact(self):
        with self.assertRaises(ValueError):self.prepare.prepare(exchange.KEEPER,self.wrapper,self.composed)
        with self.assertRaises(ValueError):self.prepare.replace('x x','x','y')

    def test_original_directory_and_publish_dependency_drift_is_refused_before_output(self):
        fake=self.work/'directory-dependency-drift';fake.mkdir()
        for name in self.prepare.PINS:(fake/name).write_bytes((exchange.DRAFT/name).read_bytes())
        original=self.prepare.DRAFT
        try:
            self.prepare.DRAFT=fake
            for name in self.prepare.PINS:
                path=fake/name;raw=path.read_bytes();path.write_bytes(raw+b'\n')
                destination=self.work/('refused-'+name)
                with self.assertRaisesRegex(ValueError,'directory dependency drift'):
                    self.prepare.prepare(exchange.KEEPER,self.wrapper,destination)
                self.assertFalse(destination.exists());path.write_bytes(raw)
        finally:self.prepare.DRAFT=original

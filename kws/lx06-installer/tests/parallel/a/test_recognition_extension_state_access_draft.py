"""Original state creation inode UID access inside the same directory grant."""
import ctypes as C
import hashlib
import os
import subprocess
import sys
import unittest

import test_recognition_extension_directory_draft as directory
import test_recognition_extension_exchange_draft as exchange


class View(C.Structure):
    _fields_=[('directory',C.POINTER(directory.View)),('dir',C.c_int),('fd',C.c_int),('current',C.c_void_p)]


class Receipt(C.Structure):
    _fields_=directory.Receipt._fields_


Observe=C.CFUNCTYPE(C.c_int,C.POINTER(View),C.c_void_p)


class RecognitionExtensionStateAccess(unittest.TestCase):
    prepare_file='prepare-extension-state-access.py'
    client_file='test-extension-budget-client.c'
    for _name in ('run_patch','peer','policy','audit','meta_write','new_session','declare','visible',
                  'invoke','assert_free','cache_bytes','write_cache','request','handoff','state','clean',
                  'resource_stage','launch_stage','build','control','session_peer'):
        locals()[_name]=exchange.RecognitionExtensionExchange.__dict__[_name]
    probe=directory.RecognitionExtensionDirectory.probe
    repair_private_fixture=directory.RecognitionExtensionDirectory.repair_private_fixture

    @classmethod
    def compile(cls,command):
        directory.RecognitionExtensionDirectory.compile.__func__(cls,
            [*command[:1],'-DLX06_RECOGNITION_EXTENSION_STATE_ACCESS_FIXTURE',*command[1:]])

    @classmethod
    def setUpClass(cls):
        directory.RecognitionExtensionDirectory.setUpClass.__func__(cls)
        cls.lib.rxsat_consume.argtypes=[C.POINTER(directory.View),Observe,C.c_void_p,C.POINTER(Receipt)]
        cls.lib.rxsat_current.argtypes=[C.POINTER(View)]
        cls.lib.rxsat_config.argtypes=[C.c_int]

    def setUp(self):
        directory.RecognitionExtensionDirectory.setUp(self)
        self.lib.rxsat_config(0)

    def stage(self,*,observe=None,before=None,after=None,fault=0,repeat=False,**kwargs):
        errors=[];seen=[];receipt=Receipt(*([77]*8));original=[]
        def granted(p,control):
            try:
                original.append(os.stat('state.json',dir_fd=p.contents.dir,follow_symlinks=False))
                if before:before(p,control)
                @Observe
                def observer(v,ctx):
                    try:
                        self.assertEqual(self.lib.rxsat_current(v),0)
                        seen.append(C.cast(v,C.c_void_p).value)
                        return 0 if observe is None else observe(v,control)
                    except BaseException as error:errors.append(error);return -1
                self.lib.rxsat_config(fault)
                rc=self.lib.rxsat_consume(p,observer,None,C.byref(receipt))
                if repeat:
                    again=Receipt(*([77]*8))
                    self.assertLess(self.lib.rxsat_consume(p,observer,None,C.byref(again)),0)
                    self.assertEqual(again.attempted,77)
                if receipt.restored==1:
                    actual=os.stat('state.json',dir_fd=p.contents.dir,follow_symlinks=False)
                    fields=('st_dev','st_ino','st_uid','st_gid','st_mode','st_size','st_nlink','st_mtime_ns')
                    self.assertEqual(tuple(getattr(actual,n) for n in fields),
                                     tuple(getattr(original[-1],n) for n in fields))
                if after:after(p,control)
                return rc
            except BaseException as error:errors.append(error);return -1
        result=directory.RecognitionExtensionDirectory.stage(self,observe=granted,**kwargs)
        if errors:raise errors[0]
        self.assertEqual(self.lib.rxsat_active(),0)
        self.executed.append(dict(method=self.id(),state_access_receipt={n:getattr(receipt,n) for n,_ in receipt._fields_},
                                  state_access_calls=self.lib.rxsat_call_count()))
        return result,receipt,seen

    def test_state_input_cache_share_uid_only_during_nested_grant(self):
        for kind in ('cached','missing','stale'):
            before=[]
            def denied(p,c):self.assertEqual(self.probe(p.contents.dir,61000)['state.json'],13)
            def observer(p,c):
                v=p.contents;st=os.fstat(v.fd)
                self.assertEqual((st.st_uid,st.st_gid,st.st_mode&0o7777,st.st_nlink),(61000,61000,0o600,1))
                raw=os.pread(v.fd,65536,0);before.append(raw)
                self.assertEqual(self.probe(v.dir,61000)['state.json'],hashlib.sha256(raw).hexdigest())
                self.assertEqual(set(self.probe(v.dir,61001).values()),{13})
                self.assertEqual(self.lib.rxdt_current(v.directory),0)
                self.assertFalse((self.cache/'state.new').exists())
                return 0
            result,r,seen=self.stage(kind=kind,before=denied,after=denied,observe=observer,repeat=True)
            self.assertEqual((result[0][0],r.granted,r.entered,r.restored,r.uncertain),(0,1,1,1,0))
            self.assertTrue(before[0]);self.assertEqual(self.lib.rxsat_call_count(),2)
            self.assertLess(self.lib.rxsat_current(C.cast(seen[0],C.POINTER(View))),0)
            self.assert_free()

    def test_root_job_still_requires_confirmed_forward_and_inverse(self):
        self.script.write_bytes(b'# LX06-RUN: root\n'+self.script.read_bytes())
        result,r,_=self.stage(observe=lambda p,c:self.assertEqual(os.fstat(p.contents.fd).st_uid,0) or 0)
        self.assertEqual((result[0][0],r.granted,r.restored,self.lib.rxsat_call_count()),(0,1,1,2));self.clean()

    def test_forward_refusal_or_lost_reply_never_opens_observer(self):
        for fault,calls in ((1,1),(11,2)):
            result,r,seen=self.stage(fault=fault,repeat=True)
            self.assertEqual((result[0][0],r.granted,r.entered,r.current_failed,r.restored,r.uncertain,len(seen)),
                             (1,0,0,1,1,1,0))
            self.assertEqual(self.lib.rxsat_call_count(),calls);self.clean()

    def test_inverse_lost_reply_is_failure_even_with_owner_restored(self):
        result,r,_=self.stage(fault=12)
        self.assertEqual((result[0][0],r.entered,r.restored,r.restore_failed,r.uncertain),(1,1,1,0,1));self.clean()

    def test_inverse_refusal_quarantines_state_while_parent_directory_restores(self):
        result,r,_=self.stage(fault=2)
        self.assertEqual((result[0][0],r.entered,r.restored,r.restore_failed,r.uncertain),(1,1,0,1,1))
        self.assertEqual((self.cache.stat().st_uid,(self.cache/'state.json').stat().st_uid),(0,61000))
        self.repair_private_fixture()

    def test_observer_error_restores_and_cannot_regrant(self):
        result,r,_=self.stage(observe=lambda p,c:-9,repeat=True)
        self.assertEqual((result[0][0],r.observer_result,r.current_failed,r.restored),(1,-9,1,1));self.clean()

    def test_source_recovery_never_reopens_authority(self):
        def observer(p,c):
            raw=self.script.read_bytes();self.script.write_bytes(raw+b'# revoked\n')
            self.assertLess(self.lib.rxsat_current(p),0)
            self.script.write_bytes(raw);self.assertLess(self.lib.rxsat_current(p),0);return 0
        result,r,_=self.stage(observe=observer)
        self.assertEqual((result[0][0],r.current_failed,r.restored),(1,1,1));self.clean()

    def test_full_same_job_ticks_and_uid_remain_required(self):
        for mode in ('ticks-change','uid-change'):
            result,r,_=self.stage(observe=lambda p,c:self.control(c,'mode:'+mode) and 0)
            self.assertEqual((result[0][0],r.current_failed,r.restored),(1,1,1));self.clean()

    def test_shared_clock_and_rpc_budget_revoke_with_conditional_restore(self):
        for kind in ('clock','rpc'):
            def observer(p,c):
                if kind=='clock':self.lib.rxb_fault(1,10000)
                else:
                    for _ in range(512):
                        if self.lib.rxsat_current(p)<0:break
                    self.assertGreaterEqual(self.lib.rxb_value(1),1)
                return 0
            result,r,_=self.stage(observe=observer)
            self.assertEqual((result[0][0],r.current_failed,r.restored),(1,1,1));self.clean()

    def test_reset_marker_revokes_without_removal(self):
        marker=self.cache/'dynamic.reset'
        result,r,_=self.stage(observe=lambda p,c:marker.write_bytes(b'fixture reset') and 0)
        # Creating a new directory entry also changes the pinned directory.
        # Quarantine rather than rebase that chain merely to restore owners.
        self.assertEqual((result[0][0],r.current_failed,r.restored,r.restore_failed),(1,1,0,1))
        self.assertEqual(marker.read_bytes(),b'fixture reset');marker.unlink();self.repair_private_fixture()

    def test_invalid_or_nested_view_cannot_consume_or_touch_receipt(self):
        @Observe
        def forbidden(v,ctx):raise AssertionError('nested observer')
        def observer(p,c):
            r=Receipt(*([77]*8))
            self.assertLess(self.lib.rxsat_consume(p.contents.directory,forbidden,None,C.byref(r)),0)
            self.assertEqual(r.attempted,77)
            self.assertLess(self.lib.rxsat_current(C.cast(1,C.POINTER(View))),0)
            self.assertEqual(self.lib.rxsat_current(p),0);return 0
        result,r,_=self.stage(observe=observer)
        self.assertEqual((result[0][0],r.restored),(0,1));self.clean()

    def test_borrowed_fields_cannot_redirect_cleanup_or_recover_authority(self):
        for field in ('directory','dir','fd','current'):
            def observer(p,c):
                v=p.contents;old=getattr(v,field)
                if field=='directory':old=C.cast(old,C.c_void_p).value
                setattr(v,field,C.cast(1,C.POINTER(directory.View)) if field=='directory' else 1)
                self.assertLess(self.lib.rxsat_current(p),0)
                setattr(v,field,C.cast(old,C.POINTER(directory.View)) if field=='directory' else old)
                self.assertLess(self.lib.rxsat_current(p),0);return 0
            result,r,_=self.stage(observe=observer)
            self.assertEqual((result[0][0],r.current_failed,r.restored),(1,1,1));self.clean()

    def test_state_bytes_mode_gid_and_hardlink_changes_are_quarantined(self):
        for kind in ('bytes','mode','gid','hardlink'):
            path=self.cache/'state.json';alias=self.work/'state-alias'
            def observer(p,c):
                if kind=='bytes':path.write_bytes(b'changed')
                elif kind=='mode':path.chmod(0o640)
                elif kind=='gid':os.chown(path,61000,61001)
                else:os.link(path,alias)
                return 0
            result,r,_=self.stage(observe=observer)
            self.assertEqual((result[0][0],r.current_failed,r.restored,r.restore_failed),(1,1,0,1))
            self.assertTrue(path.exists());alias.unlink(missing_ok=True);self.repair_private_fixture()

    def test_foreign_state_path_is_never_adopted_or_chowned(self):
        saved=self.work/'held-state'
        def observer(p,c):
            (self.cache/'state.json').rename(saved);(self.cache/'state.json').write_bytes(b'foreign');return 0
        result,r,_=self.stage(observe=observer)
        self.assertEqual((result[0][0],r.current_failed,r.restored,r.restore_failed),(1,1,0,1))
        self.assertEqual(((self.cache/'state.json').read_bytes(),(self.cache/'state.json').stat().st_uid),(b'foreign',0))
        self.assertEqual(saved.stat().st_uid,61000);saved.unlink();self.repair_private_fixture()

    def test_real_job_uid_state_write_revokes_and_preserves_changed_inode(self):
        def observer(p,c):
            def drop():os.setgroups([]);os.setresgid(61000,61000,61000);os.setresuid(61000,61000,61000)
            code=('import os,sys; d=int(sys.argv[1]); '
                  'f=os.open("state.json",os.O_WRONLY|os.O_NOFOLLOW,dir_fd=d); '
                  'assert os.write(f,b"changed")==7; os.close(f)')
            child=subprocess.run([sys.executable,'-c',code,str(p.contents.dir)],
                pass_fds=(p.contents.dir,),preexec_fn=drop,capture_output=True,text=True,timeout=10)
            self.assertEqual((child.returncode,child.stderr),(0,''))
            self.executed.append(dict(method=self.id(),host_state_write_uid=61000,
                                      actual_keeper_job=False,inherited_file_fds=0))
            return 0
        result,r,_=self.stage(observe=observer)
        self.assertEqual((result[0][0],r.current_failed,r.restored,r.restore_failed),(1,1,0,1))
        self.assertEqual((self.cache/'state.json').read_bytes()[:7],b'changed');self.repair_private_fixture()

    def test_preexisting_state_drift_refuses_before_any_chown_or_observer(self):
        result,r,seen=self.stage(before=lambda p,c:(self.cache/'state.json').chmod(0o640))
        self.assertEqual((result[0][0],r.attempted,self.lib.rxsat_call_count(),len(seen)),(1,77,0,0))
        self.repair_private_fixture()

    def test_ancestor_change_denies_state_inverse_without_chowning_new_chain(self):
        parent=self.cache.parent;mode=parent.stat().st_mode&0o7777
        def observer(p,c):parent.chmod(mode^0o010);return 0
        try:
            result,r,_=self.stage(observe=observer)
            self.assertEqual((result[0][0],r.current_failed,r.restored,r.restore_failed),(1,1,0,1))
        finally:parent.chmod(mode)
        self.repair_private_fixture()

    def test_original_native_owner_and_sanitizers_execute_state_grant(self):
        for runner,server in zip([*self.runners,*self.seed_runners],self.servers*2):
            with self.session_peer(server=server) as control:
                p=subprocess.run([str(runner),str(self.work)],pass_fds=(control.fileno(),),
                    capture_output=True,text=True,timeout=90,
                    env=dict(os.environ,LX06_SESSION_CONTROL_FD=str(control.fileno()),
                        ASAN_OPTIONS='detect_leaks=1:abort_on_error=1',UBSAN_OPTIONS='halt_on_error=1'))
                self.assertEqual((p.returncode,p.stderr),(0,''),p.stdout+p.stderr)
                self.assertEqual(p.stdout.count('state_access_native=1 held_inode=1 same_uid=1 executor=0'),
                                 10 if runner in self.seed_runners else 4)
                self.executed.append(dict(runner=runner.name,server=server.name,stdout=p.stdout,
                                          stats=self.control(control,'stats')))

    def test_new_output_and_exact_source_seams_required(self):
        with self.assertRaises(ValueError):self.prepare.prepare(exchange.KEEPER,self.wrapper,self.composed)
        with self.assertRaises(ValueError):self.prepare.replace('x x','x','y')

    def test_original_state_and_directory_dependency_drift_refused_before_output(self):
        fake=self.work/'access-dependency-drift';fake.mkdir()
        for name in self.prepare.PINS:(fake/name).write_bytes((exchange.DRAFT/name).read_bytes())
        original=self.prepare.DRAFT
        try:
            self.prepare.DRAFT=fake
            for name in self.prepare.PINS:
                path=fake/name;raw=path.read_bytes();path.write_bytes(raw+b'\n')
                destination=self.work/('refused-'+name)
                with self.assertRaisesRegex(ValueError,'state access dependency drift'):
                    self.prepare.prepare(exchange.KEEPER,self.wrapper,destination)
                self.assertFalse(destination.exists());path.write_bytes(raw)
        finally:self.prepare.DRAFT=original

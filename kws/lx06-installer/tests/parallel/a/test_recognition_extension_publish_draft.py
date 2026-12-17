"""Same-call input publication after held cache transition; no directory grant."""
import ctypes as C
import os
import subprocess
import unittest

import test_recognition_extension_cache_draft as cache
import test_recognition_extension_exchange_draft as exchange
import test_recognition_extension_swap_draft as swap


class View(C.Structure):
    _fields_=[('swap',C.POINTER(swap.View)),('dir',C.c_int),('fd',C.c_int),('current',C.c_void_p)]


class Receipt(C.Structure):
    _fields_=[(n,C.c_int) for n in ('attempted','uid_changed','published','entered','observer_result',
                                 'current_failed','restored','restore_failed','uncertain')]


Observe=C.CFUNCTYPE(C.c_int,C.POINTER(View),C.c_void_p)


class RecognitionExtensionPublish(unittest.TestCase):
    prepare_file='prepare-extension-publish.py'
    client_file='test-extension-budget-client.c'
    for _name in ('run_patch','peer','policy','audit','meta_write','new_session','declare','visible',
                  'invoke','assert_free','cache_bytes','write_cache','request','handoff','state','clean',
                  'resource_stage','launch_stage','build','control','session_peer'):
        locals()[_name]=exchange.RecognitionExtensionExchange.__dict__[_name]

    @classmethod
    def compile(cls,command):
        swap.RecognitionExtensionSwap.compile.__func__(cls,
            [*command[:1],'-DLX06_RECOGNITION_EXTENSION_PUBLISH_FIXTURE',*command[1:]])

    @classmethod
    def setUpClass(cls):
        swap.RecognitionExtensionSwap.setUpClass.__func__(cls)
        cls.lib.rxtt_consume.argtypes=[C.POINTER(cache.CacheView),swap.Observe,C.c_void_p,C.POINTER(swap.Receipt)]
        cls.lib.rxtt_config.argtypes=[C.c_int]
        cls.lib.rxpt_consume.argtypes=[C.POINTER(swap.View),Observe,C.c_void_p,C.POINTER(Receipt)]
        cls.lib.rxpt_current.argtypes=[C.POINTER(View)]
        cls.lib.rxpt_config.argtypes=[C.c_int]

    def setUp(self):
        cache.RecognitionExtensionCache.setUp(self)
        self.lib.rxtt_config(0);self.lib.rxpt_config(0)

    def stage(self,*,kind='cached',fault=0,observe=None,repeat=False,mode='normal'):
        if kind=='missing':(self.cache/'dynamic.json').unlink(missing_ok=True)
        elif kind=='stale':self.write_cache(declaration=b'old-declaration')
        self.session.load()
        raw=self.request() if kind=='cached' else self.request(values=dict(model='seed',credential='fixture_private'))
        errors=[];seen=[];r=Receipt(*([77]*9));sr=swap.Receipt();cr=cache.CacheReceipt()
        input_before=[];fd_before=len(os.listdir('/proc/self/fd'))
        with self.session_peer(mode) as control:
            @exchange.prior.Observe
            def running(p,ctx):
                @cache.Observe
                def staged(c,ctx):
                    @swap.Observe
                    def swapped(s,ctx):
                        try:
                            input_before.append((self.cache/'input.new').stat())
                            @Observe
                            def published(v,ctx):
                                try:
                                    self.assertEqual(self.lib.rxpt_current(v),0)
                                    seen.append(C.cast(v,C.c_void_p).value)
                                    return 0 if observe is None else observe(v,control)
                                except BaseException as error:errors.append(error);return -1
                            self.lib.rxpt_config(fault)
                            rc=self.lib.rxpt_consume(s,published,None,C.byref(r))
                            if repeat:
                                again=Receipt(*([77]*9))
                                self.assertLess(self.lib.rxpt_consume(s,published,None,C.byref(again)),0)
                                self.assertEqual(again.attempted,77)
                            if r.restored:
                                restored=(self.cache/'input.new').stat();original=input_before[-1]
                                fields=('st_dev','st_ino','st_uid','st_gid','st_mode','st_nlink','st_size','st_mtime_ns')
                                self.assertEqual(tuple(getattr(restored,n) for n in fields),
                                                 tuple(getattr(original,n) for n in fields))
                            return rc
                        except BaseException as error:errors.append(error);return -1
                    return self.lib.rxtt_consume(c,swapped,None,C.byref(sr))
                return self.lib.rxct_consume(p,staged,None,C.byref(cr))
            rr=exchange.prior.Receipt()
            result=self.launch_stage(observe=lambda v:self.lib.rxx_consume(v,running,None,C.byref(rr)),raw=raw)
            stats=self.control(control,'stats')
            self.assertEqual((stats['starts'],stats['stops'],stats['fd_delta']),(1,0,0))
            self.executed.append(dict(method=self.id(),kind=kind,fault=fault,stats=stats,
                publish_receipt={n:getattr(r,n) for n,_ in r._fields_},
                swap_receipt={n:getattr(sr,n) for n,_ in sr._fields_},
                cache_receipt={n:getattr(cr,n) for n,_ in cr._fields_},syscalls=self.lib.rxpt_call_count()))
        if errors:raise errors[0]
        self.assertEqual((self.lib.rxpt_active(),self.lib.rxtt_active(),self.lib.rxct_active()),(0,0,0))
        self.assertEqual(len(os.listdir('/proc/self/fd')),fd_before);self.assert_free()
        return result[0],r,sr,cr,seen

    def test_complete_original_bytes_and_same_job_uid_in_all_cache_branches(self):
        for kind in ('cached','missing','stale'):
            def observe(p,ctl):
                v=p.contents;st=os.fstat(v.fd);named=(self.cache/'input.json').stat()
                self.assertEqual((st.st_ino,st.st_uid,st.st_gid,st.st_mode&0o7777),
                                 (named.st_ino,61000,61000,0o600))
                expected=self.request() if kind=='cached' else self.request(values=dict(model='seed',credential='fixture_private'))
                self.assertEqual(os.pread(v.fd,len(expected)+1,0),expected)
                self.assertFalse((self.cache/'input.new').exists())
                self.assertEqual((os.fstat(v.dir).st_uid,os.fstat(v.dir).st_mode&0o7777),(0,0o700))
                self.assertTrue((self.cache/'state.json').exists())
                return 0
            rc,r,s,c,seen=self.stage(kind=kind,observe=observe,repeat=True)
            self.assertEqual((rc,r.attempted,r.uid_changed,r.published,r.entered,r.restored,
                              r.current_failed,r.restore_failed,r.uncertain),(0,1,1,1,1,1,0,0,0))
            self.assertEqual((s.restored,c.cleanup_failed,len(seen)),(1,0,1))
            self.assertEqual(self.lib.rxpt_call_count(),4)
            self.assertLess(self.lib.rxpt_current(C.cast(seen[0],C.POINTER(View))),0)
            self.assertEqual(sorted(p.name for p in self.cache.iterdir()),
                             [] if kind=='missing' else ['dynamic.json']);self.assert_free()

    def test_root_job_still_uses_same_confirmed_handoff(self):
        self.script.write_bytes(b'# LX06-RUN: root\n'+self.script.read_bytes())
        def observe(p,ctl):self.assertEqual(os.fstat(p.contents.fd).st_uid,0);return 0
        rc,r,*_=self.stage(observe=observe)
        self.assertEqual((rc,r.restored,r.uncertain),(0,1,0));self.clean()

    def test_forward_failures_and_lost_receipts_do_not_open_observer(self):
        for fault in (1,2,11,12):
            rc,r,s,c,seen=self.stage(fault=fault,repeat=True)
            self.assertEqual((rc,r.entered,r.current_failed,r.restored,r.restore_failed,r.uncertain,len(seen)),
                             (1,0,1,1,0,1,0));self.clean()

    def test_lost_inverse_receipts_still_fail_after_conditional_restore(self):
        for fault in (13,14):
            rc,r,s,c,_=self.stage(fault=fault)
            self.assertEqual((rc,r.entered,r.restored,r.restore_failed,r.uncertain,c.cleanup_failed),
                             (1,1,1,0,1,0));self.clean()

    def test_failed_inverse_preserves_owned_input_for_review(self):
        for fault in (3,4):
            rc,r,s,c,_=self.stage(fault=fault)
            self.assertEqual((rc,r.restored,r.restore_failed,r.uncertain),(1,0,1,1))
            path=self.cache/('input.json' if fault==3 else 'input.new')
            self.assertEqual((path.stat().st_uid,path.read_bytes()),(61000,self.request()))
            # Explicit test-only review/removal, never runtime repair.
            path.unlink();self.clean()

    def test_observer_error_restores_without_regrant(self):
        rc,r,*_=self.stage(observe=lambda p,c:-9,repeat=True)
        self.assertEqual((rc,r.observer_result,r.current_failed,r.restored),(1,-9,1,1));self.clean()

    def test_source_recovery_does_not_reopen_authority(self):
        def observe(p,c):
            raw=self.script.read_bytes();self.script.write_bytes(raw+b'# revoked\n')
            self.assertLess(self.lib.rxpt_current(p),0)
            self.script.write_bytes(raw);self.assertLess(self.lib.rxpt_current(p),0);return 0
        rc,r,*_=self.stage(observe=observe)
        self.assertEqual((rc,r.current_failed,r.restored),(1,1,1));self.clean()

    def test_same_job_ticks_or_uid_change_revokes_publication(self):
        for mode in ('ticks-change','uid-change'):
            rc,r,*_=self.stage(observe=lambda p,c:self.control(c,'mode:'+mode) and 0)
            self.assertEqual((rc,r.current_failed,r.restored),(1,1,1));self.clean()

    def test_whole_budget_exhaustion_allows_only_conditional_cleanup(self):
        def observe(p,c):self.lib.rxb_fault(1,10000);return 0
        rc,r,*_=self.stage(observe=observe)
        self.assertEqual((rc,r.current_failed,r.restored),(1,1,1));self.clean()

    def test_reset_revokes_but_marker_is_never_removed(self):
        marker=self.cache/'dynamic.reset'
        def observe(p,c):marker.write_bytes(b'fixture reset');return 0
        rc,r,*_=self.stage(observe=observe)
        self.assertEqual((rc,r.current_failed,r.restored),(1,1,1))
        self.assertEqual(marker.read_bytes(),b'fixture reset');marker.unlink();self.clean()

    def test_shared_rpc_cap_is_not_reset_for_input_publication(self):
        def observe(p,c):
            for _ in range(512):
                if self.lib.rxpt_current(p)<0:break
            self.assertGreaterEqual(self.lib.rxb_value(1),1);return 0
        rc,r,*_=self.stage(observe=observe)
        self.assertEqual((rc,r.current_failed,r.restored),(1,1,1));self.clean()

    def test_reentrant_attempt_and_invalid_view_do_not_touch_receipt(self):
        def observe(p,c):
            nested=Receipt(*([77]*9))
            @Observe
            def forbidden(v,ctx):raise AssertionError('reentered')
            self.assertLess(self.lib.rxpt_consume(p.contents.swap,forbidden,None,C.byref(nested)),0)
            self.assertEqual(nested.attempted,77)
            self.assertLess(self.lib.rxpt_current(C.cast(1,C.POINTER(View))),0)
            self.assertEqual(self.lib.rxpt_current(p),0);return 0
        rc,r,*_=self.stage(observe=observe)
        self.assertEqual((rc,r.restored),(0,1));self.clean()

    def test_mutated_borrowed_directory_is_never_used_for_cleanup(self):
        foreign=os.open('/dev/null',os.O_RDONLY|os.O_CLOEXEC)
        try:
            def observe(p,c):p.contents.dir=foreign;return 0
            rc,r,*_=self.stage(observe=observe)
            self.assertEqual((rc,r.current_failed,r.restored),(1,1,1))
            os.fstat(foreign);self.clean()
        finally:os.close(foreign)

    def test_borrowed_view_edits_revoke_and_cannot_redirect_cleanup(self):
        for field in ('swap','dir','fd','current'):
            def observe(p,c):
                v=p.contents;old=getattr(v,field)
                # Pointer fields are ctypes views; retain the raw address.
                if field=='swap':old=C.cast(old,C.c_void_p).value
                setattr(v,field,C.cast(1,C.POINTER(swap.View)) if field=='swap' else 1)
                self.assertLess(self.lib.rxpt_current(p),0)
                setattr(v,field,C.cast(old,C.POINTER(swap.View)) if field=='swap' else old)
                self.assertLess(self.lib.rxpt_current(p),0);return 0
            rc,r,*_=self.stage(observe=observe)
            self.assertEqual((rc,r.current_failed,r.restored),(1,1,1));self.clean()

    def test_foreign_destination_is_not_overwritten_on_restore(self):
        def observe(p,c):(self.cache/'input.new').write_bytes(b'foreign');return 0
        rc,r,*_=self.stage(observe=observe)
        self.assertEqual((rc,r.restored,r.restore_failed),(1,0,1))
        self.assertEqual((self.cache/'input.new').read_bytes(),b'foreign')
        self.assertEqual((self.cache/'input.json').read_bytes(),self.request())
        (self.cache/'input.new').unlink();(self.cache/'input.json').unlink();self.clean()

    def test_changed_held_bytes_mode_gid_or_hardlink_are_quarantined(self):
        for kind in ('bytes','mode','gid','link'):
            def observe(p,c):
                path=self.cache/'input.json'
                if kind=='bytes':os.pwrite(p.contents.fd,b'X',0)
                elif kind=='mode':path.chmod(0o640)
                elif kind=='gid':os.chown(path,61000,61001)
                else:os.link(path,self.cache/'held-link')
                return 0
            rc,r,*_=self.stage(observe=observe)
            self.assertEqual((rc,r.restored,r.restore_failed),(1,0,1))
            self.assertTrue((self.cache/'input.json').exists())
            (self.cache/'held-link').unlink(missing_ok=True)
            (self.cache/'input.json').unlink();self.clean()

    def test_replaced_published_path_is_not_adopted_or_chowned(self):
        def observe(p,c):
            (self.cache/'input.json').rename(self.cache/'saved-input')
            (self.cache/'input.json').write_bytes(b'foreign');return 0
        rc,r,*_=self.stage(observe=observe)
        self.assertEqual((rc,r.restored,r.restore_failed),(1,0,1))
        self.assertEqual(((self.cache/'input.json').read_bytes(),(self.cache/'input.json').stat().st_uid),
                         (b'foreign',0))
        self.assertEqual((self.cache/'saved-input').stat().st_uid,61000)
        (self.cache/'input.json').unlink();(self.cache/'saved-input').unlink();self.clean()

    def test_original_owner_normal_and_sanitized_drivers_execute_input_publication(self):
        for runner,server in zip([*self.runners,*self.seed_runners],self.servers*2):
            with self.session_peer(server=server) as control:
                p=subprocess.run([str(runner),str(self.work)],pass_fds=(control.fileno(),),
                    capture_output=True,text=True,timeout=90,
                    env=dict(os.environ,LX06_SESSION_CONTROL_FD=str(control.fileno()),
                        ASAN_OPTIONS='detect_leaks=1:abort_on_error=1',UBSAN_OPTIONS='halt_on_error=1'))
                self.assertEqual((p.returncode,p.stderr),(0,''),p.stdout+p.stderr)
                self.assertEqual(p.stdout.count('input_publish_native=1 held_inode=1 directory_handoff=0'),
                                 10 if runner in self.seed_runners else 4)
                self.executed.append(dict(runner=runner.name,server=server.name,stdout=p.stdout,
                    stats=self.control(control,'stats')))

    def test_original_input_source_pin_and_new_private_output_guard(self):
        with self.assertRaises(ValueError):
            self.prepare.prepare(exchange.KEEPER,self.wrapper,self.composed)
        fake=self.work/'input-owner-drift';fake.mkdir()
        source=exchange.DRAFT/'recognition-extension-input.inc'
        (fake/source.name).write_bytes(source.read_bytes()+b'\n')
        original=self.prepare.DRAFT;destination=self.work/'refused-input-output'
        try:
            self.prepare.DRAFT=fake
            with self.assertRaisesRegex(ValueError,'original input owner drift'):
                self.prepare.prepare(exchange.KEEPER,self.wrapper,destination)
        finally:self.prepare.DRAFT=original
        self.assertFalse(destination.exists())

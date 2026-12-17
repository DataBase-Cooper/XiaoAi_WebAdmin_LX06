"""Same-owner cache inode transition, with conditional restoration and no input."""
import ctypes as C
import errno
import os
from pathlib import Path
import subprocess
import unittest

import test_recognition_extension_cache_draft as prior
import test_recognition_extension_exchange_draft as exchange


class View(C.Structure):
    _fields_=[('cache',C.POINTER(prior.CacheView)),('dir',C.c_int),('fd',C.c_int),('current',C.c_void_p)]


class Receipt(C.Structure):
    _fields_=[(n,C.c_int) for n in ('attempted','old_parked','new_installed','entered','observer_result',
                                 'current_failed','restored','restore_failed','uncertain')]


Observe=C.CFUNCTYPE(C.c_int,C.POINTER(View),C.c_void_p)


class RecognitionExtensionSwap(unittest.TestCase):
    prepare_file='prepare-extension-swap.py'
    client_file='test-extension-budget-client.c'
    for _name in ('run_patch','peer','policy','audit','meta_write','new_session','declare','visible',
                  'invoke','assert_free','cache_bytes','write_cache','request','handoff','state','clean',
                  'resource_stage','launch_stage','build','control','session_peer'):
        locals()[_name]=exchange.RecognitionExtensionExchange.__dict__[_name]

    @classmethod
    def compile(cls,command):
        prior.RecognitionExtensionCache.compile.__func__(cls,
            [*command[:1],'-DLX06_RECOGNITION_EXTENSION_SWAP_FIXTURE',*command[1:]])

    @classmethod
    def setUpClass(cls):
        prior.RecognitionExtensionCache.setUpClass.__func__(cls)
        cls.lib.rxtt_consume.argtypes=[C.POINTER(prior.CacheView),Observe,C.c_void_p,C.POINTER(Receipt)]
        cls.lib.rxtt_current.argtypes=[C.POINTER(View)]
        cls.lib.rxtt_config.argtypes=[C.c_int]
        # Same original native owner chain, with only mode-0 cache/input data
        # changed. All refusal cases remain; no new parser or runner framework.
        native=(cls.composed/'exchange-native.generated.h').read_text()
        old='        ra_write(ra_cache,"dynamic.json",ra_mode==3?"bad":cached);'
        new=('        if(ra_mode==0) {\n'
             '            if(loop%2) ra_write(ra_cache,"dynamic.json","3 0 0\\nold");\n'
             '        } else ra_write(ra_cache,"dynamic.json",ra_mode==3?"bad":cached);')
        if native.count(old)!=1:raise AssertionError('seed native cache seam drift')
        native=native.replace(old,new)
        old='        const char *request=ra_mode==1?wrong:ra_mode==2?bad:valid;'
        new=('        const char *seed="{\\"name\\":\\"target.sh\\",\\"action\\":\\"connect\\",'
             '\\"values\\":{\\"model\\":\\"seed\\"}}";\n'
             '        const char *request=ra_mode==1?wrong:ra_mode==2?bad:ra_mode==0?seed:valid;')
        if native.count(old)!=1:raise AssertionError('seed native request seam drift')
        (cls.composed/'seed-native.generated.h').write_text(native.replace(old,new))
        cls.seed_runners=[]
        for suffix,flags in (('normal',[]),('sanitized',exchange.SANITIZE)):
            runner=cls.work/('seed-'+suffix)
            cls.compile([*cls.flags,*flags,'-DREC_EXTENSION_EXCHANGE_RUNNER',
                '-DLX06_EXTENSION_SEED_NATIVE',*cls.sources,'-o',str(runner)])
            cls.seed_runners.append(runner)

    def setUp(self):
        prior.RecognitionExtensionCache.setUp(self)
        self.lib.rxtt_config(0)

    def seed_source(self,kind):
        if kind=='stale':self.write_cache(declaration=b'old-declaration')
        else:(self.cache/'dynamic.json').unlink(missing_ok=True)
        self.session.load()

    def seed_stage(self,*,observe=None,fault=0,mode='normal',repeat=False,raw=None):
        errors=[];receipt=Receipt(*([77]*9));cache_receipt=prior.CacheReceipt();seen=[]
        fd_before=len(os.listdir('/proc/self/fd'))
        with self.session_peer(mode) as control:
            @exchange.prior.Observe
            def running(p,ctx):
                @prior.Observe
                def staged(c,unused):
                    @Observe
                    def observer(v,unused):
                        try:
                            self.assertEqual(self.lib.rxtt_current(v),0)
                            seen.append(C.cast(v,C.c_void_p).value)
                            self.assertEqual((v.contents.fd,v.contents.cache.contents.length),(-1,0))
                            self.assertFalse((self.cache/'dynamic.json').exists())
                            self.assertFalse((self.cache/'input.json').exists())
                            return 0 if observe is None else observe(v,control)
                        except BaseException as error:errors.append(error);return -1
                    self.lib.rxtt_config(fault)
                    rc=self.lib.rxtt_consume(c,observer,None,C.byref(receipt))
                    if repeat:
                        again=Receipt(*([77]*9))
                        self.assertLess(self.lib.rxtt_consume(c,observer,None,C.byref(again)),0)
                        self.assertEqual(again.attempted,77)
                    return rc
                return self.lib.rxct_consume(p,staged,None,C.byref(cache_receipt))
            run_receipt=exchange.prior.Receipt()
            def launch(v):return self.lib.rxx_consume(v,running,None,C.byref(run_receipt))
            result=self.launch_stage(observe=launch,raw=raw or self.request(
                values=dict(model='seed',credential='fixture_private')))
            stats=self.control(control,'stats')
            self.assertEqual((stats['stops'],stats['fd_delta']),(0,0))
            self.executed.append(dict(method=self.id(),mode=mode,stats=stats,
                transition_receipt={n:getattr(receipt,n) for n,_ in receipt._fields_},
                cache_receipt={n:getattr(cache_receipt,n) for n,_ in cache_receipt._fields_},
                moves=self.lib.rxtt_move_count()))
        if errors:raise errors[0]
        self.assertEqual((self.lib.rxtt_active(),self.lib.rxct_active(),self.lib.rxb_value(0)),(0,0,0))
        self.assertEqual(len(os.listdir('/proc/self/fd')),fd_before);self.assert_free()
        return result,receipt,cache_receipt,seen

    def stage(self,*,observe=None,fault=0,repeat=False,quarantine=False,**kwargs):
        errors=[];receipt=Receipt(*([77]*9));seen=[]
        fd_before=len(os.listdir('/proc/self/fd'))
        def cache_observer(p):
            @Observe
            def observer(v,ctx):
                try:
                    self.assertEqual(self.lib.rxtt_current(v),0)
                    seen.append(C.cast(v,C.c_void_p).value)
                    return 0 if observe is None else observe(v)
                except BaseException as error:errors.append(error);return -1
            self.lib.rxtt_config(fault)
            rc=self.lib.rxtt_consume(p,observer,None,C.byref(receipt))
            if repeat:
                again=Receipt(*([77]*9))
                self.assertLess(self.lib.rxtt_consume(p,observer,None,C.byref(again)),0)
                self.assertEqual(again.attempted,77)
            return rc
        # Cache's outer assertions require original source bytes after restore.
        # Quarantine cases intentionally preserve replacement bytes for review.
        if not quarantine:
            result,cache_receipt,_=prior.RecognitionExtensionCache.stage(self,observe=cache_observer,**kwargs)
        else:
            original_clean=self.clean;self.clean=lambda:self.assert_free()
            # The test below drives the exact original pipeline directly so a
            # foreign source is not mistaken for a test cleanup obligation.
            try:
                with self.session_peer() as control:
                    @exchange.prior.Observe
                    def running(p,ctx):
                        @prior.Observe
                        def staged(v,unused):
                            return cache_observer(v)
                        return self.lib.rxct_consume(p,staged,None,C.byref(cache_receipt))
                    cache_receipt=prior.CacheReceipt()
                    run_receipt=exchange.prior.Receipt()
                    def launch(v):
                        return self.lib.rxx_consume(v,running,None,C.byref(run_receipt))
                    result=self.launch_stage(observe=launch,**kwargs)
                    stats=self.control(control,'stats')
                    self.assertEqual((stats['starts'],stats['stops'],stats['fd_delta']),(1,0,0))
                    self.executed.append(dict(method=self.id(),stats=stats))
            finally:self.clean=original_clean
        if errors:raise errors[0]
        self.assertEqual(self.lib.rxtt_active(),0)
        self.assertEqual(len(os.listdir('/proc/self/fd')),fd_before)
        self.executed.append(dict(method=self.id(),fault=fault,
            transition_receipt={n:getattr(receipt,n) for n,_ in receipt._fields_}))
        return result,receipt,cache_receipt,seen

    def test_same_original_owner_accepts_only_created_inode_then_restores(self):
        original=(self.cache/'dynamic.json').stat();expected=(self.cache/'dynamic.json').read_bytes()
        def observe(p):
            v=p.contents;c=v.cache.contents
            self.assertEqual((os.fstat(v.fd).st_ino,os.stat('dynamic.json',dir_fd=v.dir).st_ino),
                             (os.fstat(c.fd).st_ino,)*2)
            self.assertNotEqual(os.fstat(v.fd).st_ino,original.st_ino)
            self.assertEqual((os.fstat(v.fd).st_uid,os.fstat(v.dir).st_uid),(61000,0))
            self.assertEqual(os.pread(v.fd,c.length,0),expected)
            self.assertEqual(self.lib.rxct_current(v.cache),0)
            self.assertEqual(self.lib.rxrt_current(C.cast(c.running,C.POINTER(exchange.prior.View))),0)
            self.assertFalse((self.cache/'input.json').exists())
            self.assertEqual(os.listdir(c.dir),['previous.json'])
            self.assertLess(self.lib.rxtt_current(C.cast(1,C.POINTER(View))),0)
            return 0
        result,r,c,seen=self.stage(observe=observe,repeat=True)
        self.assertEqual((result[0],r.attempted,r.old_parked,r.new_installed,r.entered,r.restored,
                          r.current_failed,r.restore_failed,r.uncertain),(0,1,1,1,1,1,0,0,0))
        restored=(self.cache/'dynamic.json').stat()
        self.assertEqual((restored.st_dev,restored.st_ino,restored.st_uid,restored.st_gid,
                          restored.st_mode,restored.st_mtime_ns,restored.st_nlink),
                         (original.st_dev,original.st_ino,original.st_uid,original.st_gid,
                          original.st_mode,original.st_mtime_ns,original.st_nlink))
        self.assertLess(self.lib.rxtt_current(C.cast(seen[0],C.POINTER(View))),0)
        self.assertEqual(c.cleanup_failed,0);self.clean()

    def test_root_identity_and_options_current_follow_same_transition(self):
        self.script.write_bytes(b'# LX06-RUN: root\n'+self.script.read_bytes())
        self.write_cache(current=dict(values=dict(model='fresh')));self.session.load()
        def observe(p):self.assertEqual(os.fstat(p.contents.fd).st_uid,0);return 0
        self.assertEqual(self.stage(observe=observe)[0][0],0);self.clean()

    def test_each_forward_move_failure_preserves_original_without_observer(self):
        for fault in (1,2):
            self.session.load();result,r,c,seen=self.stage(fault=fault,repeat=True)
            self.assertEqual((result[0],r.entered,r.restored,r.restore_failed,r.uncertain,c.cleanup_failed,seen),
                             (1,0,1,0,1,0,[]));self.clean()

    def test_lost_move_receipt_never_authorizes_observer_even_if_mutation_completed(self):
        for fault in (11,12):
            self.session.load();result,r,c,seen=self.stage(fault=fault,repeat=True)
            self.assertEqual((result[0],r.entered,r.restored,r.restore_failed,r.uncertain,c.cleanup_failed,seen),
                             (1,0,1,0,1,0,[]));self.clean()

    def test_observer_error_restores_without_regrant(self):
        result,r,c,_=self.stage(observe=lambda p:-9,repeat=True)
        self.assertEqual((result[0],r.observer_result,r.restored,r.current_failed,c.cleanup_failed),(1,-9,1,1,0))
        self.clean()

    def test_source_revocation_and_recovery_do_not_reopen_borrow(self):
        def observe(p):
            raw=self.script.read_bytes();self.script.write_bytes(raw+b'# revoked\n')
            self.assertLess(self.lib.rxtt_current(p),0)
            self.script.write_bytes(raw);self.assertLess(self.lib.rxtt_current(p),0);return 0
        result,r,c,_=self.stage(observe=observe)
        self.assertEqual((result[0],r.current_failed,r.restored,c.cleanup_failed),(1,1,1,0));self.clean()

    def test_shared_deadline_revokes_transition_but_not_owned_cleanup(self):
        def observe(p):self.lib.rxb_fault(1,10000);return 0
        result,r,c,_=self.stage(observe=observe)
        self.assertEqual((result[0],r.current_failed,r.restored,c.cleanup_failed),(1,1,1,0));self.clean()

    def test_same_table_identity_change_revokes_before_owned_restore(self):
        controls=[]
        def before(p,c):controls.append(c)
        def observe(p):self.control(controls[0],'mode:ticks-change');return 0
        result,r,c,_=self.stage(observe=observe,before=before)
        self.assertEqual((result[0],r.current_failed,r.restored,c.cleanup_failed),(1,1,1,0));self.clean()

    def test_stale_seed_parks_old_cache_without_promoting_it(self):
        self.write_cache(declaration=b'old-declaration');self.session.load()
        expected=(self.cache/'dynamic.json').read_bytes()
        def observe(p):
            v=p.contents
            self.assertEqual((v.fd,v.cache.contents.fd,v.cache.contents.length),(-1,-1,0))
            self.assertFalse((self.cache/'dynamic.json').exists())
            self.assertEqual(os.listdir(v.cache.contents.dir),['previous.json'])
            return 0
        result,r,c,seen=self.stage(observe=observe,
            raw=self.request(values=dict(model='seed',credential='fixture_private')))
        self.assertEqual((result[0],r.attempted,r.old_parked,r.new_installed,r.entered,r.restored,
                          r.restore_failed,c.cleanup_failed,len(seen)),(0,1,1,0,1,1,0,0,1))
        self.assertEqual((self.cache/'dynamic.json').read_bytes(),expected);self.clean()

    def test_missing_cache_keeps_absence_without_any_rename_or_uid_handoff(self):
        self.seed_source('missing')
        def observe(p,c):
            self.assertEqual(os.listdir(p.contents.cache.contents.dir),[])
            self.assertEqual(self.lib.rxtt_move_count(),0)
            self.assertEqual(os.fstat(p.contents.dir).st_uid,0)
            return 0
        result,r,c,seen=self.seed_stage(observe=observe,repeat=True,fault=1)
        self.assertEqual((result[0],r.attempted,r.old_parked,r.new_installed,r.entered,r.restored,
                          r.uncertain,c.cleanup_failed,len(seen)),(0,1,0,0,1,1,0,0,1))
        self.assertEqual(list(self.cache.iterdir()),[])
        self.assertLess(self.lib.rxtt_current(C.cast(seen[0],C.POINTER(View))),0)

    def test_seed_never_licenses_a_nonseed_selection(self):
        for kind in ('missing','stale'):
            self.seed_source(kind)
            result,r,c,seen=self.seed_stage(raw=self.request())
            self.assertLess(result[0],0)
            self.assertEqual((r.attempted,seen),(77,[]))
            self.assertEqual(self.executed[-1]['stats']['starts'],0)

    def test_seed_observer_error_restores_only_original_layout(self):
        for kind in ('missing','stale'):
            self.seed_source(kind)
            result,r,c,_=self.seed_stage(observe=lambda p,c:-9)
            self.assertEqual((result[0],r.entered,r.observer_result,r.restored,r.current_failed,
                              r.restore_failed,c.cleanup_failed),(1,1,-9,1,1,0,0))
            self.assertEqual((self.cache/'dynamic.json').exists(),kind=='stale')

    def test_seed_source_revocation_and_restore_cannot_reauthorize(self):
        for kind in ('missing','stale'):
            self.seed_source(kind)
            def observe(p,c):
                raw=self.script.read_bytes();self.script.write_bytes(raw+b'# revoke\n')
                self.assertLess(self.lib.rxtt_current(p),0)
                self.script.write_bytes(raw);self.assertLess(self.lib.rxtt_current(p),0);return 0
            result,r,c,_=self.seed_stage(observe=observe)
            self.assertEqual((result[0],r.current_failed,r.restored,c.cleanup_failed),(1,1,1,0))

    def test_seed_current_rechecks_same_job_ticks_and_uid(self):
        for kind in ('missing','stale'):
            for mode in ('ticks-change','uid-change'):
                self.seed_source(kind)
                def observe(p,c):self.control(c,'mode:'+mode);return 0
                result,r,c,_=self.seed_stage(observe=observe)
                self.assertEqual((result[0],r.current_failed,r.restored,c.cleanup_failed),(1,1,1,0))

    def test_seed_timeout_or_call_cap_does_not_extend_budget_for_empty_cache(self):
        for kind in ('missing','stale'):
            for fault in ('time','calls'):
                self.seed_source(kind)
                def observe(p,c):
                    if fault=='time':self.lib.rxb_fault(1,10000)
                    else:
                        for _ in range(512):
                            if self.lib.rxtt_current(p)<0:break
                        self.assertEqual(self.lib.rxb_value(1),errno.E2BIG)
                    return 0
                result,r,c,_=self.seed_stage(observe=observe)
                self.assertEqual((result[0],r.current_failed,r.restored,c.cleanup_failed),(1,1,1,0))
                # Reinitialize only between separate requests, never in consume.
                self.assertEqual(self.lib.rxb_config(2000,512),0)

    def test_seed_foreign_appearance_is_preserved_and_never_claimed(self):
        for kind in ('missing','stale'):
            self.seed_source(kind)
            def observe(p,c):
                (self.cache/'dynamic.json').write_bytes(b'foreign');return 0
            result,r,c,_=self.seed_stage(observe=observe)
            self.assertEqual((result[0],r.current_failed,r.restore_failed,r.restored),(1,1,1,0))
            target=self.cache/'dynamic.json';self.assertEqual(target.read_bytes(),b'foreign')
            # Test-only review/repair; never runtime cleanup.
            target.unlink()
            if kind=='stale':
                child=next(self.cache.glob('.webd-cache-*'))
                self.assertEqual(c.cleanup_failed,1)
                (child/'previous.json').rename(target);child.rmdir()
            else:self.assertEqual((c.cleanup_failed,list(self.cache.iterdir())),(0,[]))

    def test_seed_reset_marker_revokes_without_deleting_marker(self):
        for kind in ('missing','stale'):
            self.seed_source(kind)
            marker=self.cache/'dynamic.reset'
            def observe(p,c):marker.write_bytes(b'');marker.chmod(0o600);return 0
            result,r,c,_=self.seed_stage(observe=observe)
            self.assertEqual((result[0],r.current_failed,r.restored,c.cleanup_failed),(1,1,1,0))
            self.assertEqual(marker.read_bytes(),b'');marker.unlink()

    def test_seed_changed_parked_inode_is_quarantined_without_restoring_it(self):
        for kind in ('bytes','mode','gid','hardlink'):
            self.seed_source('stale')
            original=(self.cache/'dynamic.json').read_bytes()
            def observe(p,c):
                folder=p.contents.cache.contents.dir
                fd=os.open('previous.json',os.O_RDWR|os.O_CLOEXEC,dir_fd=folder)
                try:
                    if kind=='bytes':os.pwrite(fd,b'X',0)
                    elif kind=='mode':os.fchmod(fd,0o644)
                    elif kind=='gid':os.fchown(fd,0,61001)
                    else:os.link('previous.json','alias',src_dir_fd=folder,dst_dir_fd=folder)
                finally:os.close(fd)
                return 0
            result,r,c,_=self.seed_stage(observe=observe)
            self.assertEqual((result[0],r.current_failed,r.restored,r.restore_failed,c.cleanup_failed),(1,1,0,1,1))
            self.assertFalse((self.cache/'dynamic.json').exists())
            # Explicit fixture-only disposal of the quarantined test inode.
            child=next(self.cache.glob('.webd-cache-*'))
            for f in child.iterdir():f.unlink()
            child.rmdir();target=self.cache/'dynamic.json'
            target.write_bytes(original);target.chmod(0o600)

    def test_stale_seed_rename_failure_and_lost_reply_remain_failures(self):
        for fault in (1,2,11,12):
            self.seed_source('stale');old=(self.cache/'dynamic.json').stat()
            result,r,c,seen=self.seed_stage(fault=fault)
            self.assertEqual((result[0],r.uncertain),(1,1))
            self.assertEqual(len(seen),int(fault in (2,12)))
            if fault==2:
                self.assertEqual((r.restore_failed,c.cleanup_failed,r.restored),(1,1,0))
                child=next(self.cache.glob('.webd-cache-*'))
                (child/'previous.json').rename(self.cache/'dynamic.json');child.rmdir()
            else:self.assertEqual((r.restored,r.restore_failed,c.cleanup_failed),(1,0,0))
            self.assertEqual((self.cache/'dynamic.json').stat().st_ino,old.st_ino)

    def test_seed_edited_view_cannot_select_a_different_inode_or_callback(self):
        for kind in ('missing','stale'):
            for field in ('cache','dir','fd','current'):
                self.seed_source(kind)
                def observe(p,c):
                    old=getattr(p.contents,field)
                    # A ctypes pointer field returns a borrowed wrapper into
                    # the struct: retain its address, not the mutable wrapper.
                    if field=='cache':
                        old=C.cast(old,C.c_void_p).value
                        setattr(p.contents,field,C.cast(1,C.POINTER(prior.CacheView)))
                    else:setattr(p.contents,field,1)
                    self.assertLess(self.lib.rxtt_current(p),0)
                    setattr(p.contents,field,C.cast(old,C.POINTER(prior.CacheView)) if field=='cache' else old)
                    self.assertLess(self.lib.rxtt_current(p),0);return 0
                result,r,c,_=self.seed_stage(observe=observe)
                self.assertEqual((result[0],r.current_failed,r.restored,c.cleanup_failed),(1,1,1,0))

    def test_native_seed_normal_and_sanitized_execute_both_absence_states(self):
        for runner,server in zip(self.seed_runners,self.servers):
            with self.session_peer(server=server) as control:
                p=subprocess.run([str(runner),str(self.work)],pass_fds=(control.fileno(),),
                    capture_output=True,text=True,timeout=90,
                    env=dict(os.environ,LX06_SESSION_CONTROL_FD=str(control.fileno()),
                             ASAN_OPTIONS='detect_leaks=1:abort_on_error=1',UBSAN_OPTIONS='halt_on_error=1'))
                self.assertEqual((p.returncode,p.stderr),(0,''),p.stdout+p.stderr)
                self.assertEqual(p.stdout.count('cache_seed_native=1 no_catalogue_promotion=1 input_published=0'),10)
                self.assertEqual(p.stdout.count('uid_cache_native_fault='),10)
                self.assertNotIn('cache_transition_native=1',p.stdout)
                self.executed.append(dict(runner=runner.name,server=server.name,stdout=p.stdout,
                    stats=self.control(control,'stats')))

    def test_exposed_view_edits_cannot_choose_directory_fd_or_running_owner(self):
        for field in ('cache','dir','fd','current'):
            self.session.load();foreign=os.open('/dev/null',os.O_RDONLY|os.O_CLOEXEC)
            try:
                def observe(p):
                    v=p.contents;old=getattr(v,field)
                    setattr(v,field,C.cast(1,C.POINTER(prior.CacheView)) if field=='cache' else foreign)
                    self.assertLess(self.lib.rxtt_current(p),0)
                    setattr(v,field,old);self.assertLess(self.lib.rxtt_current(p),0);return 0
                result,r,c,_=self.stage(observe=observe)
                self.assertEqual((result[0],r.current_failed,r.restored,c.cleanup_failed),(1,1,1,0))
                os.fstat(foreign);self.clean()
            finally:os.close(foreign)

    def test_lost_inverse_receipt_is_failure_even_when_original_restored(self):
        for fault in (13,14):
            self.session.load();result,r,c,_=self.stage(fault=fault)
            self.assertEqual((result[0],r.restored,r.restore_failed,r.uncertain,c.cleanup_failed),(1,1,0,1,0))
            self.clean()

    def test_failed_inverse_does_not_overwrite_or_retry_and_quarantines_old_inode(self):
        for fault in (3,4):
            self.session.load();result,r,c,_=self.stage(fault=fault,quarantine=True)
            self.assertEqual((result[0],r.restored,r.restore_failed,r.uncertain,c.cleanup_failed),(1,0,1,1,1))
            child=next(self.cache.glob('.webd-cache-*'))
            self.assertTrue((child/'previous.json').exists())
            # Explicit test-only inspection/repair of this private test root.
            target=self.cache/'dynamic.json'
            if target.exists():target.unlink()
            (child/'previous.json').rename(target)
            for f in child.iterdir():f.unlink()
            child.rmdir();self.clean()

    def test_foreign_published_path_is_preserved_without_inverse_rename(self):
        def observe(p):
            v=p.contents;os.unlink('dynamic.json',dir_fd=v.dir)
            fd=os.open('dynamic.json',os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600,dir_fd=v.dir)
            os.write(fd,b'foreign');os.close(fd);return 0
        result,r,c,_=self.stage(observe=observe,quarantine=True)
        self.assertEqual((result[0],r.current_failed,r.restored,r.restore_failed,c.cleanup_failed),(1,1,0,1,1))
        target=self.cache/'dynamic.json';self.assertEqual(target.read_bytes(),b'foreign')
        child=next(self.cache.glob('.webd-cache-*'));self.assertTrue((child/'previous.json').exists())
        target.unlink();(child/'previous.json').rename(target)
        for f in child.iterdir():f.unlink()
        child.rmdir();self.clean()

    def test_mutated_old_or_new_held_inode_is_quarantined_without_rebase(self):
        original=(self.cache/'dynamic.json').read_bytes()
        for old,kind in ((False,'bytes'),(False,'mode'),(False,'gid'),(False,'hardlink'),
                         (True,'bytes'),(True,'mode'),(True,'gid'),(True,'hardlink')):
            self.session.load()
            def observe(p):
                v=p.contents;c=v.cache.contents
                fd=os.open('previous.json',os.O_RDWR|os.O_CLOEXEC,dir_fd=c.dir) if old else os.dup(v.fd)
                try:
                    if kind=='bytes':os.pwrite(fd,b'X',0)
                    elif kind=='mode':os.fchmod(fd,0o644)
                    elif kind=='gid':os.fchown(fd,os.fstat(fd).st_uid,61001)
                    else:os.link('previous.json' if old else 'dynamic.json','alias',
                        src_dir_fd=c.dir if old else v.dir,dst_dir_fd=c.dir)
                finally:os.close(fd)
                return 0
            result,r,c,_=self.stage(observe=observe,quarantine=True)
            self.assertEqual((result[0],r.current_failed,r.restored,r.restore_failed,c.cleanup_failed),(1,1,0,1,1))
            child=next(self.cache.glob('.webd-cache-*'))
            self.assertTrue((child/'previous.json').exists())
            # Test-only repair never counts as runtime restore evidence.
            (self.cache/'dynamic.json').unlink()
            for f in child.iterdir():f.unlink()
            child.rmdir();(self.cache/'dynamic.json').write_bytes(original)
            (self.cache/'dynamic.json').chmod(0o600);self.clean()

    def test_native_normal_and_sanitized_execute_complete_owner_transition(self):
        for runner,server in zip(self.runners,self.servers):
            with self.session_peer(server=server) as control:
                p=subprocess.run([str(runner),str(self.work)],pass_fds=(control.fileno(),),
                    capture_output=True,text=True,timeout=90,
                    env=dict(os.environ,LX06_SESSION_CONTROL_FD=str(control.fileno()),
                             ASAN_OPTIONS='detect_leaks=1:abort_on_error=1',UBSAN_OPTIONS='halt_on_error=1'))
                self.assertEqual((p.returncode,p.stderr),(0,''),p.stdout+p.stderr)
                self.assertEqual(p.stdout.count('cache_transition_native=1 held_inode=1 input_published=0'),4)
                self.executed.append(dict(runner=runner.name,server=server.name,stdout=p.stdout,
                    stats=self.control(control,'stats')))

    def test_private_guard_and_original_serializer_remain(self):
        self.assertTrue(self.pins['reversible_cache_transition']['ordinary_renameat'])
        self.assertFalse(self.pins['reversible_cache_transition']['input_published'])
        for name in ('recognition-extension-swap.inc','test-extension-swap.c'):
            p=subprocess.run(['gcc','-x','c','-fsyntax-only',str(exchange.DRAFT/name)],
                capture_output=True,text=True,timeout=10)
            self.assertNotEqual(p.returncode,0);self.assertIn('fixture-only',p.stderr)
        with self.assertRaises(ValueError):
            self.prepare.prepare(exchange.KEEPER,self.wrapper,self.composed)


if __name__=='__main__':unittest.main()

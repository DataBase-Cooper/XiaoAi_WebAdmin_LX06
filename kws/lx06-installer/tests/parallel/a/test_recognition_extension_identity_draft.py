"""Synthetic same-call keeper identity evidence; original idle gate stays intact."""
import ctypes as C
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import unittest

import test_recognition_extension_launch_draft as prior

DRAFT, ROOT = prior.DRAFT, prior.ROOT


class Job(C.Structure):
    _fields_ = [('pid',C.c_int64),('start_ticks',C.c_uint64),('rss_kb',C.c_uint64),
                ('uid',C.c_uint32),('members',C.c_uint32),('name',C.c_char*65)]


class Reply(C.Structure):
    _fields_ = [('magic',C.c_uint32),('error',C.c_int32),('pid',C.c_int64),
                ('start_ticks',C.c_uint64),('rss_kb',C.c_uint64),('budget_kb',C.c_uint64),
                ('safe_mode',C.c_uint32),('jobs',C.c_uint32),('reason',C.c_char*160),('job',Job*8)]


class IdentityView(C.Structure):
    _fields_ = [('launch',C.POINTER(prior.LaunchView)),('job',C.POINTER(Job)),('current',C.c_void_p)]


class Receipt(C.Structure):
    _fields_ = [(n,C.c_int) for n in ('attempted','start_returned','start_valid','status_valid',
                                    'entered','observer_result','current_failed')]


Start = C.CFUNCTYPE(C.c_int,C.POINTER(prior.Request),C.POINTER(Reply),C.c_void_p)
Status = C.CFUNCTYPE(C.c_int,C.POINTER(Reply),C.c_void_p)
Observe = C.CFUNCTYPE(C.c_int,C.POINTER(IdentityView),C.c_void_p)


class RecognitionExtensionIdentity(unittest.TestCase):
    for _name in ('run_patch','peer','policy','audit','meta_write','new_session','declare','visible',
                  'invoke','assert_free','cache_bytes','write_cache','request','handoff','state','clean'):
        locals()[_name] = prior.RecognitionExtensionLaunch.__dict__[_name]
    resource_stage = prior.RecognitionExtensionLaunch.resource_stage
    launch_stage = prior.RecognitionExtensionLaunch.stage

    @classmethod
    def build(cls,name,extra=()):
        if not name.endswith('.so') and name not in ('identity-runner','identity-sanitized'):
            cls.unused_ancestor_runners.append(name);return
        return prior.prior.RecognitionExtensionState.build.__func__(cls,name,extra)

    @classmethod
    def setUpClass(cls):
        prior.RecognitionExtensionLaunch.setUpClass.__func__(cls)
        spec=importlib.util.spec_from_file_location('identity_extract',DRAFT/'extract-extension-identity.py')
        cls.extractor=importlib.util.module_from_spec(spec);spec.loader.exec_module(cls.extractor)
        cls.keeper=ROOT/'kws/lx06-installer/hooks/robust/keeper.c'
        cls.pins=cls.extractor.extract(cls.keeper,cls.work/'extension-identity.generated.h')
        native=(cls.work/'admission-native.generated.h').read_text()
        for old,new in {'REC_EXTENSION_ADMISSION_RUNNER':'REC_EXTENSION_IDENTITY_RUNNER',
                        'rex_native_invoke(':'rxjt_native_invoke(',
                        '20 runtime admission cycles':'20 identity-evidence cycles',
                        'zero_writes=1':'zero_settings_writes=1',
                        '    free(ctl);close(ra_cache);':
                            '    assert(rxjt_attempts==120&&rxjt_starts==120);\n'
                            '    puts("identity_attempts=120 start_evidence=120 actual_rpc=0");\n'
                            '    free(ctl);close(ra_cache);'}.items():
            if native.count(old)!=1:raise AssertionError('identity native drift: '+old)
            native=native.replace(old,new)
        (cls.work/'identity-native.generated.h').write_text(native)
        with cls.wrapper.open('a') as out:
            out.write('#define calloc ro_calloc\n#define free ro_free\n'
                      '#include "recognition-extension-identity.inc"\n#undef calloc\n#undef free\n'
                      '#include "test-recognition-extension-identity.c"\n')
        cls.flags+=['-DLX06_RECOGNITION_EXTENSION_IDENTITY_FIXTURE']
        cls.build('extension-identity.so',['-shared','-fPIC','-Wl,-z,defs'])
        old_library=cls.lib
        cls.library=cls.work/'extension-identity.so';cls.lib=C.CDLL(str(cls.library))
        for name in ('rr_config','rc_io_fault','ru_io_config','rex_config','rex_fixture','rah_current',
                     'rah_check_view','rxit_consume','rxit_current','rxst_consume','rxst_current',
                     'rxlt_consume','rxlt_current'):
            getattr(cls.lib,name).argtypes=getattr(old_library,name).argtypes
        cls.lib.rah_fixture=cls.lib.rex_fixture
        cls.lib.rxjt_consume.argtypes=[C.POINTER(prior.LaunchView),Start,Status,C.c_void_p,
                                       Observe,C.c_void_p,C.POINTER(Receipt)]
        cls.lib.rxjt_current.argtypes=[C.POINTER(IdentityView)]
        cls.runners=[];cls.outputs=[]
        for name,flags in [('identity-runner',[]),('identity-sanitized',
                ['-O1','-g','-fsanitize=address,undefined','-fno-omit-frame-pointer','-fno-pie','-no-pie'])]:
            cls.build(name,['-DREC_EXTENSION_IDENTITY_RUNNER',*flags]);cls.runners.append(cls.work/name)
        if os.environ.get('LX06_EXTENSION_IDENTITY_REPORT'):
            def report():
                paths=[cls.wrapper,cls.work/'extension-identity.generated.h',cls.work/'identity-native.generated.h',
                       cls.library,*cls.runners]
                Path(os.environ['LX06_EXTENSION_IDENTITY_REPORT']).write_text(json.dumps(dict(
                    extraction=cls.pins,actually_executed_runners=cls.outputs,compile_flags=cls.flags,
                    unused_ancestor_runners_not_built=cls.unused_ancestor_runners,
                    compile_sources=cls.sources,build_sha256={p.name:hashlib.sha256(p.read_bytes()).hexdigest()
                    for p in paths}),indent=2)+'\n')
            cls.addClassCleanup(report)

    def setUp(self):
        prior.RecognitionExtensionLaunch.setUp(self)

    def stage(self,*,start=None,status=None,observe=None,launch_before=None,allocation_fault=0,**kwargs):
        errors=[];seen=[];r=Receipt(*([77]*7));counts=dict(start=0,status=0)
        def valid_reply(out):
            C.memset(out,0,C.sizeof(Reply));v=out.contents;v.magic=0x4c4b3031;v.jobs=1
            v.job[0].name=b'ext-'+hashlib.md5(b'target.sh').hexdigest().encode()
            v.job[0].pid=1234;v.job[0].start_ticks=0x100000001;v.job[0].uid=61000
            return v
        @Start
        def start_cb(q,out,ctx):
            try:
                counts['start']+=1;v=valid_reply(out)
                v.pid=v.job[0].pid;v.start_ticks=v.job[0].start_ticks
                self.assertEqual((q.contents.action,q.contents.argc),(1,5))
                return 0 if start is None else start(q,v)
            except BaseException as e:errors.append(e);return -1
        @Status
        def status_cb(out,ctx):
            try:
                counts['status']+=1;v=valid_reply(out)
                return 0 if status is None else status(v,counts['status'])
            except BaseException as e:errors.append(e);return -1
        @Observe
        def observer(p,ctx):
            try:
                seen.append(C.cast(p,C.c_void_p).value)
                self.assertEqual(self.lib.rxjt_current(p),0)
                return 0 if observe is None else observe(p)
            except BaseException as e:errors.append(e);return -1
        def launch_observer(p):
            if launch_before:launch_before(p)
            self.lib.rxjt_scope_fault(allocation_fault)
            try:rc=self.lib.rxjt_consume(p,start_cb,status_cb,None,observer,None,C.byref(r))
            finally:self.lib.rxjt_scope_fault(0)
            # Every entered evidence exchange consumes this same launch, even
            # if its response was lost/malformed. No implicit or manual retry.
            if r.attempted!=77:
                again=Receipt(*([77]*7))
                self.assertLess(self.lib.rxjt_consume(p,start_cb,status_cb,None,observer,None,C.byref(again)),0)
                self.assertEqual(again.attempted,77)
            return rc
        outer=self.launch_stage(observe=launch_observer,**kwargs)
        if errors:raise errors[0]
        self.assertEqual(self.lib.rxjt_active(),0)
        return outer[0],r,seen,counts

    def test_matching_start_and_fresh_status_borrow_identity_only(self):
        before=self.visible(),(self.cache/'dynamic.json').read_bytes()
        def observe(p):
            j=p.contents.job.contents
            self.assertEqual((j.pid,j.start_ticks,j.uid,j.rss_kb,j.members),(1234,0x100000001,61000,0,0))
            self.assertFalse((self.cache/'input.json').exists());return 0
        rc,r,seen,c=self.stage(observe=observe)
        self.assertEqual((rc,r.attempted,r.start_returned,r.start_valid,r.status_valid,r.entered,
                          r.observer_result,r.current_failed),(0,1,1,1,1,1,0,0))
        self.assertEqual(c,dict(start=1,status=3));self.clean()
        self.assertEqual((self.visible(),(self.cache/'dynamic.json').read_bytes()),before)
        self.assertLess(self.lib.rxjt_current(C.cast(seen[0],C.POINTER(IdentityView))),0)

    def test_lost_error_reply_consumes_attempt_no_status_or_observation(self):
        rc,r,seen,c=self.stage(start=lambda q,v:-1)
        self.assertEqual((rc,r.attempted,r.start_returned,r.start_valid,r.entered),(1,1,0,0,0))
        self.assertEqual((seen,c),([],dict(start=1,status=0)));self.clean()

    def test_start_envelope_pid_ticks_and_table_fail_closed(self):
        for kind in ('magic','error','negative_error','safe','jobs','missing','pid','ticks','row_pid',
                     'row_ticks','zero','one','negative','overflow','zero_ticks','unterminated','name',
                     'uid_low','uid_high','root'):
            self.session.load()
            def start(q,v):
                if kind=='magic':v.magic=0
                elif kind=='error':v.error=5
                elif kind=='negative_error':v.error=-1
                elif kind=='safe':v.safe_mode=1
                elif kind=='jobs':v.jobs=9
                elif kind=='missing':v.jobs=0
                elif kind=='pid':v.pid+=1
                elif kind=='ticks':v.start_ticks+=1
                elif kind=='row_pid':v.job[0].pid+=1
                elif kind=='row_ticks':v.job[0].start_ticks+=1
                elif kind=='zero':v.pid=v.job[0].pid=0
                elif kind=='one':v.pid=v.job[0].pid=1
                elif kind=='negative':v.pid=v.job[0].pid=-1
                elif kind=='overflow':v.pid=v.job[0].pid=0x80000000
                elif kind=='zero_ticks':v.start_ticks=v.job[0].start_ticks=0
                elif kind=='unterminated':v.job[0].name=b'x'*65
                elif kind=='name':v.job[0].name=b'../unsafe'
                elif kind=='uid_low':v.job[0].uid=60999
                elif kind=='uid_high':v.job[0].uid=61032
                elif kind=='root':v.job[0].uid=0
                return 0
            with self.subTest(kind=kind):
                rc,r,seen,c=self.stage(start=start)
                self.assertEqual((rc,r.start_returned,r.start_valid,r.entered),(1,1,0,0))
                self.assertEqual((seen,c),([],dict(start=1,status=0)));self.clean()

    def test_status_replacement_and_unavailable_refuse_before_observer(self):
        for kind in ('missing','pid','ticks','uid','error','safe','unavailable','unmatched_top_pid'):
            self.session.load()
            def status(v,n):
                if kind=='missing':v.jobs=0
                elif kind=='pid':v.job[0].pid+=1
                elif kind=='ticks':v.job[0].start_ticks+=0x100000000
                elif kind=='uid':v.job[0].uid+=1
                elif kind=='error':v.error=5
                elif kind=='safe':v.safe_mode=1
                elif kind=='unmatched_top_pid':v.pid=9999;v.start_ticks=100
                return -1 if kind=='unavailable' else 0
            rc,r,seen,c=self.stage(status=status)
            if kind=='unmatched_top_pid':
                # STATUS top-level pid/ticks have no identity meaning. Its job
                # table is authoritative; unlike START these are not echoed.
                self.assertEqual(rc,0)
            else:
                self.assertEqual((rc,r.start_valid,r.entered,r.current_failed),(1,1,0,1))
                self.assertEqual((seen,c),([],dict(start=1,status=1)))
            self.clean()

    def test_reordered_full_table_and_counter_changes_preserve_exact_identity(self):
        def status(v,n):
            target=Job.from_buffer_copy(v.job[0]);v.jobs=8
            for i in range(8):
                v.job[i].name=('other-'+str(i)).encode();v.job[i].pid=2000+i
                v.job[i].uid=61001+i;v.job[i].start_ticks=4000+i
            v.job[n%8]=target;v.job[n%8].rss_kb=n*400;v.job[n%8].members=n
            return 0
        self.assertEqual(self.stage(status=status)[0],0);self.clean()

    def test_original_integer_boundaries_preserve_full_ticks_and_last_reserved_uid(self):
        def start(q,v):
            v.pid=v.job[0].pid=0x7fffffff
            v.start_ticks=v.job[0].start_ticks=0xffffffffffffffff;v.job[0].uid=61031;return 0
        def status(v,n):
            v.job[0].pid=0x7fffffff;v.job[0].start_ticks=0xffffffffffffffff
            v.job[0].uid=61031;return 0
        def observe(p):
            j=p.contents.job.contents
            self.assertEqual((j.pid,j.start_ticks,j.uid),(0x7fffffff,0xffffffffffffffff,61031));return 0
        self.assertEqual(self.stage(start=start,status=status,observe=observe)[0],0);self.clean()

    def test_duplicate_name_pid_reserved_uid_and_malformed_unrelated_row_refuse(self):
        for kind in ('name','pid','uid','malformed'):
            self.session.load()
            def status(v,n):
                v.jobs=2;v.job[1]=Job.from_buffer_copy(v.job[0])
                if kind!='name':v.job[1].name=b'other'
                if kind!='pid':v.job[1].pid=2000
                if kind!='uid':v.job[1].uid=61002
                if kind=='malformed':v.job[1].name=b'x'*65
                return 0
            rc,r,_,_=self.stage(status=status)
            self.assertEqual((rc,r.entered,r.current_failed),(1,0,1));self.clean()

    def test_explicit_root_marker_requires_uid_zero_not_reserved_uid(self):
        self.script.write_bytes(b'# LX06-RUN: root\n'+self.script.read_bytes());self.session.load()
        def start(q,v):
            self.assertEqual(q.contents.flags,12);v.job[0].uid=0;return 0
        def status(v,n):
            v.job[0].uid=0;v.jobs=2;v.job[1].name=b'other-root'
            v.job[1].pid=2000;v.job[1].start_ticks=4000;v.job[1].uid=0;return 0
        self.assertEqual(self.stage(start=start,status=status)[0],0);self.clean()
        self.session.load()
        rc,r,_,_=self.stage() # reserved UID is not an explicit root job
        self.assertEqual((rc,r.start_valid,r.entered),(1,0,0));self.clean()

    def test_late_identity_loss_latches_even_when_old_values_return(self):
        fail=[False]
        def status(v,n):
            if fail[0]:v.job[0].pid+=1
            return 0
        def observe(p):
            fail[0]=True;self.assertLess(self.lib.rxjt_current(p),0)
            fail[0]=False;self.assertLess(self.lib.rxjt_current(p),0);return 0
        rc,r,_,c=self.stage(status=status,observe=observe)
        self.assertEqual((rc,r.entered,r.current_failed,c['status']),(1,1,1,3));self.clean()

    def test_observer_and_start_request_mutations_refuse(self):
        def mutate(q,v):q.contents.flags|=8;return 0
        rc,r,_,_=self.stage(start=mutate)
        self.assertEqual((rc,r.start_valid,r.entered,r.current_failed),(1,0,0,1));self.clean()
        for field in ('pid','ticks','uid','padding','launch','job','current'):
            self.session.load()
            def observe(p):
                if field=='pid':p.contents.job.contents.pid+=1
                elif field=='ticks':p.contents.job.contents.start_ticks+=1
                elif field=='uid':p.contents.job.contents.uid+=1
                elif field=='padding':p.contents.job.contents.members=1
                elif field=='launch':p.contents.launch=C.cast(1,C.POINTER(prior.LaunchView))
                elif field=='job':p.contents.job=C.cast(1,C.POINTER(Job))
                else:p.contents.current=1
                self.assertLess(self.lib.rxjt_current(p),0);return 0
            rc,r,_,_=self.stage(observe=observe)
            self.assertEqual((rc,r.entered,r.current_failed),(1,1,1));self.clean()

    def test_retained_start_request_mutation_during_status_is_detected(self):
        saved=[]
        def start(q,v):saved.append(q);return 0
        def status(v,n):saved[0].contents.argv[4].value=b'changed';return 0
        rc,r,seen,_=self.stage(start=start,status=status)
        self.assertEqual((rc,r.start_valid,r.entered,r.current_failed,seen),(1,1,0,1,[]));self.clean()

    def test_start_callback_revocation_precedes_any_status_or_observer(self):
        def start(q,v):self.lib.rex_config(1,1);return 0
        rc,r,seen,c=self.stage(start=start)
        self.assertEqual((rc,r.attempted,r.start_valid,r.entered,r.current_failed,seen),(1,1,0,0,1,[]))
        self.assertEqual(c,dict(start=1,status=0));self.lib.rex_config(1,0);self.clean()

    def test_status_provider_current_reentry_has_no_recursive_status_call(self):
        saved=[];reentries=[]
        def status(v,n):
            if saved:reentries.append(self.lib.rxjt_current(saved[0]))
            return 0
        def observe(p):
            saved.append(p);self.assertEqual(self.lib.rxjt_current(p),0);return 0
        rc,r,_,c=self.stage(status=status,observe=observe)
        self.assertEqual((rc,r.current_failed,c['status']),(0,0,4))
        self.assertEqual(reentries,[-1,-1]);self.clean()

    def test_original_busy_gate_source_and_permission_revocation_still_refuse(self):
        for kind in ('busy','unavailable','source','off','input','state'):
            self.session.load()
            def status(v,n):
                if kind=='busy':self.lib.rex_config(1,1)
                elif kind=='unavailable':self.lib.rex_config(0,0)
                elif kind=='source':self.script.write_bytes(self.script.read_bytes()+b'# changed\n')
                elif kind=='off':self.state('autostart',b'off')
                else:(self.cache/('input.new' if kind=='input' else 'state.json')).write_bytes(b'foreign')
                return 0
            rc,r,seen,_=self.stage(status=status)
            self.assertEqual((rc,r.start_valid,r.entered,r.current_failed,seen),(1,1,0,1,[]))
            self.lib.rex_config(1,0)
            for name in ('input.new','state.json'):(self.cache/name).unlink(missing_ok=True)
            (self.runtime_policy/'autostart').unlink(missing_ok=True);self.clean()

    def test_error_observer_is_single_entered_and_no_new_exchange_without_reload(self):
        rc,r,seen,c=self.stage(observe=lambda p:-9)
        self.assertEqual((rc,r.entered,r.observer_result,r.current_failed,len(seen)),(1,1,-9,0,1))
        self.assertEqual(c['start'],1);self.clean();self.assertLess(self.stage()[0],0)

    def test_forged_launch_and_nested_consumer_refuse_before_callbacks(self):
        @Start
        def never_start(q,r,ctx):self.fail('forged start');return -1
        @Status
        def never_status(r,ctx):self.fail('forged status');return -1
        @Observe
        def never_observe(p,ctx):self.fail('forged observer');return -1
        def launch_before(p):
            fake=prior.LaunchView.from_buffer_copy(p.contents);fake.request=C.cast(1,C.POINTER(prior.Request))
            r=Receipt(*([77]*7))
            self.assertLess(self.lib.rxjt_consume(C.byref(fake),never_start,never_status,None,
                                                 never_observe,None,C.byref(r)),0)
            self.assertEqual(r.attempted,77)
        def observe(p):
            r=Receipt(*([77]*7))
            self.assertLess(self.lib.rxjt_consume(p.contents.launch,never_start,never_status,None,
                                                 never_observe,None,C.byref(r)),0)
            self.assertEqual(r.attempted,77);return 0
        self.assertEqual(self.stage(launch_before=launch_before,observe=observe)[0],0);self.clean()

    def test_preview_zero_evidence_and_allocation_failure_preserves_receipt(self):
        rc,r,seen,c=self.stage(preview=True)
        self.assertEqual((rc,r.attempted,seen,c),(0,77,[],dict(start=0,status=0)));self.clean()
        rc,r,seen,c=self.stage(allocation_fault=1)
        self.assertEqual((rc,r.attempted,seen,c),(1,77,[],dict(start=0,status=0)));self.clean()

    def test_native_and_sanitized_evidence_and_original_busy_gate(self):
        for runner in self.runners:
            p=subprocess.run([str(runner),str(self.work)],capture_output=True,timeout=60,
                env=dict(os.environ,ASAN_OPTIONS='detect_leaks=1:abort_on_error=1',UBSAN_OPTIONS='halt_on_error=1'))
            self.assertEqual((p.returncode,p.stderr),(0,b''),p.stdout)
            self.assertIn(b'cases=220',p.stdout)
            self.assertIn(b'identity_attempts=120 start_evidence=120 actual_rpc=0',p.stdout)
            self.outputs.append(dict(name=runner.name,stdout=p.stdout.decode(),stderr_empty=True))

    def test_extractor_rejects_keeper_and_abi_drift_and_untrusted_output(self):
        for name in ('keeper.c','keeper_client.h'):
            folder=self.work/('identity-drift-'+name);folder.mkdir()
            for source in (self.keeper,self.keeper.with_name('keeper_client.h')):
                (folder/source.name).write_bytes(source.read_bytes()+(b'\n' if source.name==name else b''))
            with self.assertRaises(ValueError):
                self.extractor.extract(folder/'keeper.c',self.work/('refuse-identity-'+name))
        for dest in (self.work/'extension-identity.generated.h',ROOT/'_input/refuse-identity.h'):
            with self.assertRaises(ValueError):self.extractor.extract(self.keeper,dest)


if __name__=='__main__':unittest.main()

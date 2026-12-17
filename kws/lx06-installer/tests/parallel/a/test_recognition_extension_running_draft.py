"""Scoped idle-to-running owner. Evidence providers are synthetic, no daemon."""
import ctypes as C
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import unittest

import test_recognition_extension_identity_draft as prior

DRAFT, ROOT = prior.DRAFT, prior.ROOT
Job, Reply, Start, Status = prior.Job, prior.Reply, prior.Start, prior.Status
LaunchView = prior.prior.LaunchView


class View(C.Structure):
    _fields_ = [('launch',C.POINTER(LaunchView)),('job',C.POINTER(Job)),('current',C.c_void_p)]


class Receipt(C.Structure):
    _fields_ = [(n,C.c_int) for n in ('attempted','start_returned','start_valid','entered',
                                    'observer_result','current_failed')]


Observe = C.CFUNCTYPE(C.c_int,C.POINTER(View),C.c_void_p)


class RecognitionExtensionRunning(unittest.TestCase):
    for _name in ('run_patch','peer','policy','audit','meta_write','new_session','declare','visible',
                  'invoke','assert_free','cache_bytes','write_cache','request','handoff','state','clean'):
        locals()[_name] = prior.RecognitionExtensionIdentity.__dict__[_name]
    resource_stage = prior.RecognitionExtensionIdentity.resource_stage
    launch_stage = prior.RecognitionExtensionIdentity.launch_stage

    @classmethod
    def build(cls,name,extra=()):
        if not name.endswith('.so') and name not in ('running-runner','running-sanitized'):
            cls.unused_ancestor_runners.append(name);return
        return prior.prior.prior.RecognitionExtensionState.build.__func__(cls,name,extra)

    @classmethod
    def setUpClass(cls):
        prior.RecognitionExtensionIdentity.setUpClass.__func__(cls)
        spec=importlib.util.spec_from_file_location('running_extract',DRAFT/'extract-extension-running.py')
        cls.extractor=importlib.util.module_from_spec(spec);spec.loader.exec_module(cls.extractor)
        cls.pins=cls.extractor.extract(cls.api.with_name('webd.c'),cls.work/'extension-running.generated.h')
        native=(cls.work/'admission-native.generated.h').read_text()
        for old,new in {'REC_EXTENSION_ADMISSION_RUNNER':'REC_EXTENSION_RUNNING_RUNNER',
                        'rex_native_invoke(':'rxrt_native_invoke(',
                        '20 runtime admission cycles':'20 phase-owner cycles',
                        'zero_writes=1':'zero_settings_writes=1',
                        '    free(ctl);close(ra_cache);':
                            '    assert(rxrt_attempts==20&&rxrt_starts==20);\n'
                            '    puts("running_attempts=20 start_evidence=20 actual_rpc=0");\n'
                            '    free(ctl);close(ra_cache);'}.items():
            if native.count(old)!=1:raise AssertionError('running native drift: '+old)
            native=native.replace(old,new)
        (cls.work/'running-native.generated.h').write_text(native)
        with cls.wrapper.open('a') as out:
            out.write('#define calloc ro_calloc\n#define free ro_free\n'
                      '#include "recognition-extension-running.inc"\n#undef calloc\n#undef free\n'
                      '#include "test-recognition-extension-running.c"\n')
        cls.flags+=['-DLX06_RECOGNITION_EXTENSION_RUNNING_FIXTURE']
        cls.build('extension-running.so',['-shared','-fPIC','-Wl,-z,defs'])
        old_library=cls.lib
        cls.library=cls.work/'extension-running.so';cls.lib=C.CDLL(str(cls.library))
        for name in ('rr_config','rc_io_fault','ru_io_config','rex_config','rex_fixture','rah_current',
                     'rah_check_view','rxit_consume','rxit_current','rxst_consume','rxst_current',
                     'rxlt_consume','rxlt_current'):
            getattr(cls.lib,name).argtypes=getattr(old_library,name).argtypes
        cls.lib.rah_fixture=cls.lib.rex_fixture
        cls.lib.rxrt_consume.argtypes=[C.POINTER(LaunchView),Start,Status,C.c_void_p,
                                       Observe,C.c_void_p,C.POINTER(Receipt)]
        cls.lib.rxrt_current.argtypes=[C.POINTER(View)]
        cls.lib.rex_original.argtypes=[C.c_char_p]
        cls.runners=[];cls.outputs=[]
        for name,flags in [('running-runner',[]),('running-sanitized',
                ['-O1','-g','-fsanitize=address,undefined','-fno-omit-frame-pointer','-fno-pie','-no-pie'])]:
            cls.build(name,['-DREC_EXTENSION_RUNNING_RUNNER',*flags]);cls.runners.append(cls.work/name)
        if os.environ.get('LX06_EXTENSION_RUNNING_REPORT'):
            def report():
                paths=[cls.wrapper,cls.work/'extension-running.generated.h',cls.work/'running-native.generated.h',
                       cls.library,*cls.runners]
                Path(os.environ['LX06_EXTENSION_RUNNING_REPORT']).write_text(json.dumps(dict(
                    extraction=cls.pins,actually_executed_runners=cls.outputs,compile_flags=cls.flags,
                    unused_ancestor_runners_not_built=cls.unused_ancestor_runners,
                    compile_sources=cls.sources,build_sha256={p.name:hashlib.sha256(p.read_bytes()).hexdigest()
                    for p in paths}),indent=2)+'\n')
            cls.addClassCleanup(report)

    def setUp(self):
        prior.RecognitionExtensionIdentity.setUp(self)

    def stage(self,*,start=None,status=None,observe=None,after=None,launch_before=None,
              allocation_fault=0,**kwargs):
        errors=[];seen=[];r=Receipt(*([77]*6));counts=dict(start=0,status=0)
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
                self.assertEqual(self.lib.rxrt_phase(),1)
                # Same synthetic busy table that the ORIGINAL idle gate rejects.
                self.lib.rex_config(1,1)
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
                self.assertEqual(self.lib.rxrt_phase(),2)
                self.assertEqual(self.lib.rxrt_current(p),0)
                return 0 if observe is None else observe(p)
            except BaseException as e:errors.append(e);return -1
        def launch_observer(p):
            if launch_before:launch_before(p)
            self.lib.rxrt_scope_fault(allocation_fault)
            try:rc=self.lib.rxrt_consume(p,start_cb,status_cb,None,observer,None,C.byref(r))
            finally:self.lib.rxrt_scope_fault(0)
            if r.attempted!=77:
                again=Receipt(*([77]*6))
                self.assertLess(self.lib.rxrt_consume(p,start_cb,status_cb,None,observer,None,C.byref(again)),0)
                self.assertEqual(again.attempted,77)
                # The phase must remain installed while state/input/handoff unwind.
                self.assertEqual(self.lib.rxrt_active(),1)
                if after:after(p)
            return rc
        outer=self.launch_stage(observe=launch_observer,**kwargs)
        if errors:raise errors[0]
        self.assertEqual(self.lib.rxrt_active(),0)
        return outer[0],r,seen,counts

    def test_busy_own_job_survives_entire_joint_owner_unwind(self):
        before=self.visible(),(self.cache/'dynamic.json').read_bytes()
        def observe(p):
            v=p.contents;j=v.job.contents
            self.assertEqual((j.pid,j.start_ticks,j.uid,j.rss_kb,j.members),(1234,0x100000001,61000,0,0))
            self.assertEqual(self.lib.rxlt_current(v.launch),0)
            self.assertEqual(self.lib.rxst_current(v.launch.contents.state),0)
            self.assertEqual(self.lib.rah_check_view(v.launch.contents.state.contents.input.contents.request),0)
            self.assertLess(self.lib.rex_original(b'target.sh'),0) # original idle gate unchanged
            self.assertFalse((self.cache/'input.json').exists());return 0
        rc,r,seen,c=self.stage(observe=observe)
        self.assertEqual((rc,r.attempted,r.start_returned,r.start_valid,r.entered,r.observer_result,r.current_failed),
                         (0,1,1,1,1,0,0));self.assertEqual(c['start'],1)
        self.assertGreater(c['status'],3);self.clean()
        self.assertEqual((self.visible(),(self.cache/'dynamic.json').read_bytes()),before)
        self.assertLess(self.lib.rxrt_current(C.cast(seen[0],C.POINTER(View))),0)

    def test_lost_reply_closes_without_status_adoption_or_retry(self):
        rc,r,seen,c=self.stage(start=lambda q,v:-1)
        self.assertEqual((rc,r.attempted,r.start_returned,r.start_valid,r.entered,r.current_failed),
                         (1,1,0,0,0,1))
        self.assertEqual((seen,c),([],dict(start=1,status=0)));self.clean()

    def test_bad_start_envelope_closes_without_observer(self):
        for kind in ('error','magic','safe','jobs','missing','pid','ticks','uid','zero','overflow'):
            self.session.load();self.lib.rex_config(1,0)
            def start(q,v):
                if kind=='error':v.error=5
                elif kind=='magic':v.magic=0
                elif kind=='safe':v.safe_mode=1
                elif kind=='jobs':v.jobs=9
                elif kind=='missing':v.jobs=0
                elif kind=='pid':v.pid+=1
                elif kind=='ticks':v.start_ticks+=1
                elif kind=='uid':v.job[0].uid=0
                elif kind=='zero':v.pid=v.job[0].pid=0
                else:v.pid=v.job[0].pid=0x80000000
                return 0
            rc,r,seen,c=self.stage(start=start)
            self.assertEqual((rc,r.start_valid,r.entered,r.current_failed),(1,0,0,1))
            self.assertEqual((seen,c),([],dict(start=1,status=0)));self.clean()

    def test_fresh_status_exact_identity_missing_replaced_unavailable_refuse(self):
        for kind in ('missing','pid','ticks','uid','safe','error','unavailable','duplicate'):
            self.session.load();self.lib.rex_config(1,0)
            def status(v,n):
                if kind=='missing':v.jobs=0
                elif kind=='pid':v.job[0].pid+=1
                elif kind=='ticks':v.job[0].start_ticks+=0x100000000
                elif kind=='uid':v.job[0].uid+=1
                elif kind=='safe':v.safe_mode=1
                elif kind=='error':v.error=5
                elif kind=='duplicate':v.jobs=2;v.job[1]=Job.from_buffer_copy(v.job[0])
                return -1 if kind=='unavailable' else 0
            rc,r,seen,_=self.stage(status=status)
            self.assertEqual((rc,r.start_valid,r.entered,r.current_failed,seen),(1,1,0,1,[]));self.clean()

    def test_reordered_table_and_status_top_level_not_start_identity(self):
        def status(v,n):
            target=Job.from_buffer_copy(v.job[0]);v.jobs=2
            v.job[0].name=b'other';v.job[0].pid=2000;v.job[0].uid=61001;v.job[0].start_ticks=9
            v.job[1]=target;v.pid=777;v.start_ticks=888
            v.job[1].members=n;v.job[1].rss_kb=n*2;return 0
        self.assertEqual(self.stage(status=status)[0],0);self.clean()

    def test_original_idle_busy_before_start_never_submits(self):
        self.lib.rex_config(1,1)
        rc,r,seen,c=self.stage()
        self.assertLess(rc,0);self.assertEqual((r.attempted,seen,c),(77,[],dict(start=0,status=0)));self.clean()

    def test_start_scope_and_source_revocations_prevent_observation(self):
        for kind in ('off','deploy','source','input','state'):
            self.session.load();self.lib.rex_config(1,0)
            def start(q,v):
                if kind=='off':self.state('autostart',b'off')
                elif kind=='deploy':self.state('.deploy.lock',b'other.sh')
                elif kind=='source':self.script.write_bytes(self.script.read_bytes()+b'# changed\n')
                else:(self.cache/('input.new' if kind=='input' else 'state.json')).write_bytes(b'foreign')
                return 0
            rc,r,seen,_=self.stage(start=start)
            self.assertEqual((rc,r.entered,r.current_failed,seen),(1,0,1,[]))
            for name in ('input.new','state.json'):(self.cache/name).unlink(missing_ok=True)
            for name in ('autostart','.deploy.lock'):(self.runtime_policy/name).unlink(missing_ok=True)
            self.clean()

    def test_status_scope_source_cache_and_input_revocations_refuse(self):
        for kind in ('off','deploy','source','cache','input','state'):
            self.session.load();self.lib.rex_config(1,0)
            def status(v,n):
                if kind=='off':self.state('autostart',b'off')
                elif kind=='deploy':self.state('.deploy.lock',b'other.sh')
                elif kind=='source':self.script.write_bytes(self.script.read_bytes()+b'# changed\n')
                elif kind=='cache':self.write_cache(options=dict(options=dict(model=['fresh'])))
                else:(self.cache/('input.new' if kind=='input' else 'state.json')).write_bytes(b'foreign')
                return 0
            rc,r,seen,_=self.stage(status=status)
            self.assertEqual((rc,r.entered,r.current_failed,seen),(1,0,1,[]))
            for name in ('input.new','state.json'):(self.cache/name).unlink(missing_ok=True)
            for name in ('autostart','.deploy.lock'):(self.runtime_policy/name).unlink(missing_ok=True)
            self.write_cache();self.clean()

    def test_running_identity_loss_is_latched_even_if_status_restores(self):
        fail=[False]
        def status(v,n):
            if fail[0]:v.job[0].pid+=1
            return 0
        def observe(p):
            fail[0]=True;self.assertLess(self.lib.rxrt_current(p),0)
            fail[0]=False;self.assertLess(self.lib.rxrt_current(p),0);return 0
        rc,r,_,_=self.stage(status=status,observe=observe)
        self.assertEqual((rc,r.entered,r.current_failed),(1,1,1));self.clean()

    def test_exposed_identity_and_view_mutations_are_detected(self):
        for field in ('pid','ticks','uid','padding','launch','job','current'):
            self.session.load();self.lib.rex_config(1,0)
            def observe(p):
                if field=='pid':p.contents.job.contents.pid+=1
                elif field=='ticks':p.contents.job.contents.start_ticks+=1
                elif field=='uid':p.contents.job.contents.uid+=1
                elif field=='padding':p.contents.job.contents.members=1
                elif field=='launch':p.contents.launch=C.cast(1,C.POINTER(LaunchView))
                elif field=='job':p.contents.job=C.cast(1,C.POINTER(Job))
                else:p.contents.current=1
                self.assertLess(self.lib.rxrt_current(p),0);return 0
            rc,r,_,_=self.stage(observe=observe)
            self.assertEqual((rc,r.entered,r.current_failed),(1,1,1));self.clean()

    def test_start_request_mutation_is_not_adopted(self):
        def start(q,v):q.contents.flags|=8;return 0
        rc,r,seen,_=self.stage(start=start)
        self.assertEqual((rc,r.start_valid,r.entered,r.current_failed,seen),(1,0,0,1,[]));self.clean()

    def test_status_request_mutation_is_detected_before_and_after_borrow(self):
        saved=[]
        def start(q,v):saved.append(q);return 0
        def status(v,n):saved[0].contents.argv[4].value=b'changed';return 0
        rc,r,seen,_=self.stage(start=start,status=status)
        self.assertEqual((rc,r.entered,r.current_failed,seen),(1,0,1,[]));self.clean()
        self.session.load();self.lib.rex_config(1,0);saved.clear()
        rc,r,_,_=self.stage(start=start,after=lambda p:setattr(saved[0].contents,'flags',8))
        # Inner receipt is historical; outer unwind separately observes revocation.
        self.assertEqual((rc,r.entered,r.current_failed),(1,1,0));self.clean()

    def test_borrow_is_closed_before_launch_observer_returns(self):
        saved=[]
        def observe(p):saved.append(p);return 0
        def after(p):
            self.assertLess(self.lib.rxrt_current(saved[0]),0)
            self.assertEqual(self.lib.rxlt_current(p),0)
        self.assertEqual(self.stage(observe=observe,after=after)[0],0);self.clean()

    def test_status_change_during_outer_unwind_is_not_hidden_by_inner_success(self):
        fail=[False]
        def status(v,n):
            if fail[0]:v.job[0].start_ticks+=1
            return 0
        rc,r,_,_=self.stage(status=status,after=lambda p:fail.__setitem__(0,True))
        self.assertEqual((rc,r.entered,r.current_failed),(1,1,0));self.clean()

    def test_uncertain_phase_reentrant_current_cannot_resume_as_running(self):
        launch=[]
        def start(q,v):self.assertLess(self.lib.rxlt_current(launch[0]),0);return 0
        rc,r,seen,c=self.stage(start=start,launch_before=lambda p:launch.append(p))
        self.assertEqual((rc,r.start_valid,r.entered,r.current_failed,seen),(1,0,0,1,[]))
        self.assertEqual(c,dict(start=1,status=0));self.clean()

    def test_status_reentrant_current_has_no_recursive_provider_call(self):
        saved=[];reentries=[]
        def status(v,n):
            if saved:reentries.append(self.lib.rxrt_current(saved[0]))
            return 0
        def observe(p):saved.append(p);self.assertEqual(self.lib.rxrt_current(p),0);return 0
        self.assertEqual(self.stage(status=status,observe=observe)[0],0)
        self.assertTrue(reentries);self.assertEqual(set(reentries),{-1});self.clean()

    def test_external_gate_revocation_after_start_remains_latched(self):
        allowed=[True]
        def observe(p):
            allowed[0]=False;self.assertLess(self.lib.rxrt_current(p),0)
            allowed[0]=True;self.assertLess(self.lib.rxrt_current(p),0);return 0
        rc,r,_,_=self.stage(observe=observe,gate=lambda:allowed[0])
        self.assertEqual((rc,r.entered,r.current_failed),(1,1,1));self.clean()

    def test_forged_launch_and_nested_consume_do_not_enter_providers(self):
        @Start
        def never_start(q,r,ctx):self.fail('nested start');return -1
        @Status
        def never_status(r,ctx):self.fail('nested status');return -1
        @Observe
        def never_observe(p,ctx):self.fail('nested observer');return -1
        def launch_before(p):
            fake=LaunchView.from_buffer_copy(p.contents);fake.request=C.cast(1,C.POINTER(prior.prior.Request))
            r=Receipt(*([77]*6))
            self.assertLess(self.lib.rxrt_consume(C.byref(fake),never_start,never_status,None,
                                                 never_observe,None,C.byref(r)),0)
            self.assertEqual(r.attempted,77)
        def observe(p):
            r=Receipt(*([77]*6))
            self.assertLess(self.lib.rxrt_consume(p.contents.launch,never_start,never_status,None,
                                                 never_observe,None,C.byref(r)),0)
            self.assertEqual(r.attempted,77);return 0
        self.assertEqual(self.stage(observe=observe,launch_before=launch_before)[0],0);self.clean()

    def test_observer_failure_closes_phase_no_idle_fallback(self):
        rc,r,_,c=self.stage(observe=lambda p:-9)
        self.assertEqual((rc,r.entered,r.observer_result,r.current_failed),(1,1,-9,1))
        self.assertEqual(c['start'],1);self.clean();self.assertLess(self.stage()[0],0)

    def test_preview_and_allocation_failure_zero_evidence(self):
        for kwargs in (dict(preview=True),dict(allocation_fault=1)):
            rc,r,seen,c=self.stage(**kwargs)
            self.assertEqual(rc,0 if 'preview' in kwargs else 1)
            self.assertEqual((r.attempted,seen,c),(77,[],dict(start=0,status=0)));self.clean()

    def test_explicit_root_marker_preserves_original_uid_rule(self):
        self.script.write_bytes(b'# LX06-RUN: root\n'+self.script.read_bytes());self.session.load()
        def start(q,v):self.assertEqual(q.contents.flags,12);v.job[0].uid=0;return 0
        def status(v,n):v.job[0].uid=0;return 0
        self.assertEqual(self.stage(start=start,status=status)[0],0);self.clean()

    def test_full_8192_input_stays_private_through_running_owner(self):
        self.schema['fields'][-1]['dynamic']=False;self.declare()
        raw=self.request(values=dict(model='seed',credential='fixture_private'))
        raw+=b' '*(8192-len(raw))
        def observe(p):
            self.assertEqual((self.cache/'input.new').read_bytes(),raw)
            self.assertNotIn(b'fixture_private',bytes(p.contents.launch.contents.request.contents));return 0
        self.assertEqual(self.stage(raw=raw,dynamic=0,observe=observe)[0],0);self.clean()

    def test_native_and_sanitized_entire_joint_owner_release(self):
        for runner in self.runners:
            p=subprocess.run([str(runner),str(self.work)],capture_output=True,timeout=60,
                env=dict(os.environ,ASAN_OPTIONS='detect_leaks=1:abort_on_error=1',UBSAN_OPTIONS='halt_on_error=1'))
            self.assertEqual((p.returncode,p.stderr),(0,b''),p.stdout)
            self.assertIn(b'cases=220',p.stdout)
            self.assertIn(b'running_attempts=20 start_evidence=20 actual_rpc=0',p.stdout)
            self.outputs.append(dict(name=runner.name,stdout=p.stdout.decode(),stderr_empty=True))

    def test_extractor_rejects_drift_existing_or_nonprivate_output(self):
        for source in (self.api,self.api.with_name('webd.c')):
            folder=self.work/('running-drift-'+source.stem);folder.mkdir()
            for path in (self.api,self.api.with_name('webd.c')):
                (folder/path.name).write_bytes(path.read_bytes()+(b'\n' if path==source else b''))
            with self.assertRaises(ValueError):
                self.extractor.extract(folder/'webd.c',self.work/('refuse-running-'+source.stem))
        for dest in (self.work/'extension-running.generated.h',ROOT/'_input/refuse-running.h'):
            with self.assertRaises(ValueError):self.extractor.extract(self.api.with_name('webd.c'),dest)


if __name__=='__main__':unittest.main()

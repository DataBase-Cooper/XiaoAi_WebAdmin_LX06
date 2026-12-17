"""Original START request construction under the SAME state/input/locked owner."""
import ctypes as C
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import unittest

import test_recognition_extension_state_draft as prior

DRAFT, ROOT = prior.DRAFT, prior.ROOT


class Request(C.Structure):
    _fields_ = [(n,C.c_uint32) for n in ('magic','action','flags','argc','timeout_sec','reserved')]+[
        ('name',C.c_char*65),('argv',(C.c_char*512)*16)]


class LaunchView(C.Structure):
    _fields_ = [('state',C.POINTER(prior.StateView)),('request',C.POINTER(Request)),('current',C.c_void_p)]


class Receipt(C.Structure):
    _fields_ = [(n,C.c_int) for n in ('prepared','entered','observer_result','current_failed','close_failed')]


Observe = C.CFUNCTYPE(C.c_int,C.POINTER(LaunchView),C.c_void_p)


class RecognitionExtensionLaunch(unittest.TestCase):
    for _name in ('build','run_patch','peer','policy','audit','meta_write','new_session','declare',
                  'visible','invoke','assert_free','cache_bytes','write_cache','request','handoff','state','clean'):
        locals()[_name] = prior.RecognitionExtensionState.__dict__[_name]
    resource_stage = prior.RecognitionExtensionState.stage

    @classmethod
    def build(cls,name,extra=()):
        # Ancestor setup supplies the real generated source chain and SO ABI.
        # Its unrelated executable runners are never consumed by this suite;
        # build and execute only this slice's final ordinary/sanitized runners.
        if not name.endswith('.so') and name not in ('launch-runner','launch-sanitized'):
            cls.unused_ancestor_runners.append(name);return
        return prior.RecognitionExtensionState.build.__func__(cls,name,extra)

    @classmethod
    def setUpClass(cls):
        cls.unused_ancestor_runners=[]
        prior.RecognitionExtensionState.setUpClass.__func__(cls)
        spec=importlib.util.spec_from_file_location('launch_extract',DRAFT/'extract-extension-launch.py')
        cls.extractor=importlib.util.module_from_spec(spec);spec.loader.exec_module(cls.extractor)
        cls.pins=cls.extractor.extract(cls.api.with_name('webd.c'),cls.work/'extension-launch.generated.h')
        native=(cls.work/'admission-native.generated.h').read_text()
        for old,new in {'REC_EXTENSION_ADMISSION_RUNNER':'REC_EXTENSION_LAUNCH_RUNNER',
                        'rex_native_invoke(':'rxlt_native_invoke(',
                        '20 runtime admission cycles':'20 launch-construction cycles',
                        'zero_writes=1':'zero_settings_writes=1',
                        '    free(ctl);close(ra_cache);':
                            '    assert(rxlt_attempts==80);\n'
                            '    puts("launch_preparations=80 keeper_start_stop=0");\n'
                            '    free(ctl);close(ra_cache);'}.items():
            if native.count(old)!=1:raise AssertionError('launch native drift: '+old)
            native=native.replace(old,new)
        (cls.work/'launch-native.generated.h').write_text(native)
        with cls.wrapper.open('a') as out:
            out.write('#define calloc ro_calloc\n#define free ro_free\n'
                '#include "recognition-extension-launch.inc"\n#undef calloc\n#undef free\n'
                '#include "test-recognition-extension-launch.c"\n')
        cls.flags += ['-DLX06_RECOGNITION_EXTENSION_LAUNCH_FIXTURE']
        cls.build('extension-launch.so',['-shared','-fPIC','-Wl,-z,defs'])
        old_library=cls.lib
        cls.library=cls.work/'extension-launch.so';cls.lib=C.CDLL(str(cls.library))
        # Preserve the inherited ABI on the newly loaded SO, not its ancestor SO.
        for name in ('rr_config','rc_io_fault','ru_io_config','rex_config','rex_fixture','rah_current',
                     'rah_check_view','rxit_consume','rxit_current','rxst_consume','rxst_current'):
            getattr(cls.lib,name).argtypes=getattr(old_library,name).argtypes
        cls.lib.rah_fixture=cls.lib.rex_fixture
        cls.lib.rxlt_consume.argtypes=[C.POINTER(prior.StateView),Observe,C.c_void_p,C.POINTER(Receipt)]
        cls.lib.rxlt_current.argtypes=[C.POINTER(LaunchView)]
        cls.lib.rxlt_markers.argtypes=[C.c_char_p,C.c_size_t];cls.lib.rxlt_markers.restype=C.c_uint
        cls.lib.rxlt_arguments.argtypes=[C.c_char_p]*5
        cls.runners=[];cls.outputs=[]
        for name,flags in [('launch-runner',[]),('launch-sanitized',
                ['-O1','-g','-fsanitize=address,undefined','-fno-omit-frame-pointer','-fno-pie','-no-pie'])]:
            cls.build(name,['-DREC_EXTENSION_LAUNCH_RUNNER',*flags]);cls.runners.append(cls.work/name)
        if os.environ.get('LX06_EXTENSION_LAUNCH_REPORT'):
            def report():
                paths=[cls.wrapper,cls.work/'extension-launch.generated.h',cls.work/'launch-native.generated.h',
                       cls.library,*cls.runners]
                Path(os.environ['LX06_EXTENSION_LAUNCH_REPORT']).write_text(json.dumps(dict(
                    extraction=cls.pins,actually_executed_runners=cls.outputs,compile_flags=cls.flags,
                    unused_ancestor_runners_not_built=cls.unused_ancestor_runners,
                    compile_sources=cls.sources,build_sha256={p.name:hashlib.sha256(p.read_bytes()).hexdigest()
                    for p in paths}),indent=2)+'\n')
            cls.addClassCleanup(report)

    def setUp(self):
        prior.RecognitionExtensionState.setUp(self)

    def stage(self,*,observe=None,before=None,allocation_fault=None,**kwargs):
        errors=[];seen=[];receipt=Receipt(*([77]*5))
        @Observe
        def observer(p,ctx):
            try:
                self.assertEqual(self.lib.rxlt_current(p),0);seen.append(C.cast(p,C.c_void_p).value)
                return 0 if observe is None else observe(p)
            except BaseException as e:errors.append(e);return -1
        def state_observer(p):
            if before:before(p)
            start=self.lib.ro_memory(0)
            if allocation_fault is not None:self.lib.rxlt_scope_fault(allocation_fault)
            try:return self.lib.rxlt_consume(p,observer,None,C.byref(receipt))
            finally:
                if allocation_fault is not None:
                    self.allocations=self.lib.ro_memory(0)-start;self.lib.rxlt_scope_fault(0)
        result=self.resource_stage(observe=state_observer,**kwargs)
        if errors:raise errors[0]
        self.assertEqual(self.lib.rxlt_active(),0)
        return result[0],receipt,seen

    def test_original_request_exact_args_zero_fields_and_no_private_values(self):
        before=self.visible(),(self.cache/'dynamic.json').read_bytes()
        def observe(p):
            q=p.contents.request.contents
            self.assertEqual((q.magic,q.action,q.flags,q.argc,q.timeout_sec,q.reserved),(0x4c4b3031,1,4,5,0,0))
            self.assertEqual(q.name,b'ext-'+hashlib.md5(b'target.sh').hexdigest().encode())
            self.assertEqual([bytes(a).split(b'\0',1)[0] for a in q.argv[:5]],
                [os.fsencode(Path('/proc/self/exe').resolve()),b'--extension-run',os.fsencode(self.cache),
                 os.fsencode(self.script),b'connect'])
            self.assertEqual(bytes(q.argv)[5*512:],b'\0'*(11*512))
            self.assertNotIn(b'fixture_private',bytes(q));self.assertFalse((self.cache/'input.json').exists())
            return 0
        rc,r,seen=self.stage(observe=observe)
        self.assertEqual((rc,r.prepared,r.entered,r.observer_result,r.current_failed,r.close_failed),(0,1,1,0,0,0))
        self.assertEqual(len(seen),1);self.assertEqual((self.visible(),(self.cache/'dynamic.json').read_bytes()),before)
        self.assertLess(self.lib.rxlt_current(C.cast(seen[0],C.POINTER(LaunchView))),0);self.clean()

    def test_root_marker_uses_original_run_not_install_or_unrelated_flags(self):
        original=self.script.read_bytes()
        for marker,root in ((b'# LX06-RUN: root',True),(b'isroot=1',True),(b'# isroot=1',True),
                            (b'# LX06-INSTALL: root',False),(b'# LX06-COPY-CODES: on',False),
                            (b'# LX06-RUN: rootx',False)):
            # The original extension reader stops at noncomment code before
            # its declaration. Place the real shell assignment after that
            # declaration; the original 8KiB marker scanner still sees it.
            script=(original.replace(b'exit 2\n',marker+b'\nexit 2\n')
                    if marker==b'isroot=1' else marker+b'\n'+original)
            self.script.write_bytes(script);self.session.load()
            def observe(p):self.assertEqual(p.contents.request.contents.flags,4|(8 if root else 0));return 0
            with self.subTest(marker=marker):self.assertEqual(self.stage(observe=observe)[0],0);self.clean()

    def test_noncomment_preamble_still_refuses_original_extension_reader(self):
        self.script.write_bytes(b'isroot=1\n'+self.script.read_bytes());self.session.load()
        rc,r,seen=self.stage()
        self.assertLess(rc,0);self.assertEqual((r.prepared,seen),(77,[]));self.clean()

    def test_original_scanner_caps_at_8192_and_handles_full_nonterminated_header(self):
        marker=b'# LX06-RUN: root\n'
        self.assertTrue(self.lib.rxlt_markers(marker,len(marker))&(1<<17))
        for header in (b'x'*8192,b'# padding\n'*820+marker,b'\0'+marker):
            self.assertEqual(self.lib.rxlt_markers(header,len(header))&(1<<17),0)

    def test_original_argument_byte_limits_refuse_before_strcpy_without_truncation(self):
        values=[b'/runner',b'/cache',b'/script',b'target.sh',b'connect']
        for index,limit in enumerate((511,128,256,65,33)):
            for length in (limit-1,limit,limit+1):
                args=values[:];args[index]=(b'/' if index<3 else b'x')+b'x'*(length-1)
                self.assertEqual(self.lib.rxlt_arguments(*args)==0,length<limit)
            for bad in (None,b''):
                args=values[:];args[index]=bad;self.assertLess(self.lib.rxlt_arguments(*args),0)
        for index in range(3):
            args=values[:];args[index]=b'relative';self.assertLess(self.lib.rxlt_arguments(*args),0)
        # All path capacities are UTF-8 bytes; never silently cut a code point.
        args=values[:];args[2]=b'/'+('字'*85).encode();self.assertLess(self.lib.rxlt_arguments(*args),0)

    def test_preview_zero_resource_or_launch_observation(self):
        rc,r,seen=self.stage(preview=True)
        self.assertEqual((rc,r.prepared,seen),(0,77,[]));self.clean()
        self.assertEqual(self.stage()[0],0)

    def test_observer_error_is_once_entered_requires_explicit_reload(self):
        rc,r,seen=self.stage(observe=lambda p:-9)
        self.assertEqual((rc,r.entered,r.observer_result,r.current_failed,len(seen)),(1,1,-9,0,1));self.clean()
        self.assertLess(self.stage()[0],0)

    def test_exposed_request_mutation_refuses_without_changing_input_or_state(self):
        for field in ('flags','name','argv','unused'):
            self.session.load()
            def observe(p):
                q=p.contents.request.contents
                if field=='flags':q.flags|=8
                elif field=='name':q.name=b'ext-foreign'
                elif field=='argv':q.argv[4].value=b'other'
                else:q.argv[15].value=b'foreign'
                self.assertLess(self.lib.rxlt_current(p),0);return 0
            rc,r,_=self.stage(observe=observe);self.assertEqual((rc,r.current_failed),(1,1));self.clean()

    def test_switch_deploy_status_and_source_revocation_remain_latched(self):
        for kind in ('switch','deploy','busy','unavailable','script','cache','state','input'):
            self.session.load()
            def observe(p):
                if kind=='switch':self.state('autostart',b'off')
                elif kind=='deploy':self.state('.deploy.lock',b'other.sh')
                elif kind=='busy':self.lib.rex_config(1,1)
                elif kind=='unavailable':self.lib.rex_config(0,0)
                elif kind=='script':self.script.write_bytes(self.script.read_bytes()+b'# changed\n')
                elif kind=='cache':self.write_cache(options=dict(options=dict(model=['fresh'])))
                else:(self.cache/('state.json' if kind=='state' else 'input.new')).write_bytes(b'foreign')
                self.assertLess(self.lib.rxlt_current(p),0)
                self.lib.rex_config(1,0)
                for name in ('autostart','.deploy.lock'):(self.runtime_policy/name).unlink(missing_ok=True)
                self.assertLess(self.lib.rxlt_current(p),0);return 0
            rc,r,_=self.stage(observe=observe);self.assertEqual((rc,r.current_failed),(1,1))
            for name in ('state.json','input.new'):(self.cache/name).unlink(missing_ok=True)
            self.write_cache();self.clean()

    def test_forged_state_and_reentry_do_not_invoke_callback(self):
        @Observe
        def never(p,ctx):self.fail('nested observer');return 0
        def observe(p):
            r=Receipt(*([77]*5));state=p.contents.state
            fake=prior.StateView.from_buffer_copy(state.contents);fake.input=C.cast(1,C.POINTER(prior.prior.InputView))
            self.assertLess(self.lib.rxlt_consume(C.byref(fake),never,None,C.byref(r)),0)
            self.assertLess(self.lib.rxlt_consume(state,never,None,C.byref(r)),0)
            self.assertEqual(r.prepared,77);return 0
        self.assertEqual(self.stage(observe=observe)[0],0);self.clean()

    def test_exposed_view_pointer_changes_refuse_before_dereference(self):
        for field in ('state','request','current'):
            self.session.load()
            def observe(p):
                if field=='state':p.contents.state=C.cast(1,C.POINTER(prior.StateView))
                elif field=='request':p.contents.request=C.cast(1,C.POINTER(Request))
                else:p.contents.current=1
                self.assertLess(self.lib.rxlt_current(p),0);return 0
            rc,r,_=self.stage(observe=observe)
            self.assertEqual((rc,r.current_failed),(1,1));self.clean()

    def test_full_8192_input_remains_private_and_does_not_enter_argv(self):
        self.schema['fields'][-1]['dynamic']=False;self.declare()
        raw=self.request(values=dict(model='seed',credential='fixture_private'))
        raw+=b' '*(8192-len(raw))
        def observe(p):
            self.assertEqual((self.cache/'input.new').read_bytes(),raw)
            self.assertNotIn(b'fixture_private',bytes(p.contents.request.contents))
            return 0
        self.assertEqual(self.stage(raw=raw,dynamic=0,observe=observe)[0],0);self.clean()

    def test_late_source_change_before_preparation_never_enters(self):
        def before(p):self.script.write_bytes(self.script.read_bytes()+b'# changed\n')
        rc,r,seen=self.stage(before=before)
        self.assertEqual((rc,r.prepared,seen),(1,77,[]));self.clean()

    def test_close_failure_is_reported_with_all_resources_released(self):
        def observe(p):self.lib.rxlt_close_fault();return 0
        rc,r,_=self.stage(observe=observe)
        self.assertEqual((rc,r.entered,r.current_failed,r.close_failed),(1,1,0,1));self.clean()

    def test_allocation_failure_preserves_receipt_and_resource_pair_cleanup(self):
        self.lib.ro_fault(0)
        rc,r,seen=self.stage(allocation_fault=1)
        self.assertEqual((rc,r.prepared,seen),(1,77,[]));self.clean();self.lib.ro_fault(0)

    def test_native_and_sanitized_original_request_construction(self):
        for runner in self.runners:
            p=subprocess.run([str(runner),str(self.work)],capture_output=True,timeout=60,
                env=dict(os.environ,ASAN_OPTIONS='detect_leaks=1:abort_on_error=1',UBSAN_OPTIONS='halt_on_error=1'))
            self.assertEqual((p.returncode,p.stderr),(0,b''),p.stdout)
            self.assertIn(b'cases=220',p.stdout);self.assertIn(b'launch_preparations=80 keeper_start_stop=0',p.stdout)
            self.outputs.append(dict(name=runner.name,stdout=p.stdout.decode(),stderr_empty=True))

    def test_extractor_rejects_drift_and_untrusted_outputs(self):
        for source in (self.api,self.api.with_name('webd.c')):
            changed=self.work/('launch-drift-'+source.name);changed.write_bytes(source.read_bytes()+b'\n')
            # Both files must be present beside one another, as with real inputs.
            folder=self.work/('drift-'+source.stem);folder.mkdir()
            for path in (self.api,self.api.with_name('webd.c')):
                (folder/path.name).write_bytes(changed.read_bytes() if path==source else path.read_bytes())
            with self.assertRaises(ValueError):self.extractor.extract(folder/'webd.c',self.work/('refuse-'+source.stem))
        for dest in (self.work/'extension-launch.generated.h',ROOT/'_input/refuse-launch.h'):
            with self.assertRaises(ValueError):self.extractor.extract(self.api.with_name('webd.c'),dest)


if __name__=='__main__':unittest.main()

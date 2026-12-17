"""Original runtime switch/deploy/forced-status admission in the joint handoff."""
import ctypes as C
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import unittest

import test_recognition_extension_handoff_draft as prior

DRAFT, ROOT = prior.DRAFT, prior.ROOT


class RecognitionExtensionAdmission(unittest.TestCase):
    for _name in ('build','run_patch','peer','policy','audit','meta_write','new_session','declare',
                  'visible','invoke','assert_free','cache_bytes','write_cache','request','handoff'):
        locals()[_name] = prior.RecognitionExtensionHandoff.__dict__[_name]

    @classmethod
    def setUpClass(cls):
        prior.RecognitionExtensionHandoff.setUpClass.__func__(cls)
        spec=importlib.util.spec_from_file_location('runtime_admission_extract',DRAFT/'extract-extension-admission.py')
        cls.admission_extractor=importlib.util.module_from_spec(spec);spec.loader.exec_module(cls.admission_extractor)
        cls.admission_pins=cls.admission_extractor.extract(cls.api.with_name('webd.c'),
                                                         cls.work/'extension-admission.generated.h')
        cls.runtime_policy=cls.work/'runtime-policy'
        cls.flags += ['-DLX06_RECOGNITION_EXTENSION_ADMISSION_FIXTURE',
                      f'-DREX_POLICY_DIR="{cls.runtime_policy}"',
                      '-I'+str(ROOT/'kws/lx06-installer/hooks/robust')]
        native=(cls.work/'handoff-native.generated.h').read_text()
        changes={
            'REC_EXTENSION_HANDOFF_RUNNER': 'REC_EXTENSION_ADMISSION_RUNNER',
            'rah_native_invoke(': 'rex_native_invoke(',
            'ra_mode<8': 'ra_mode<11',
            '        unlinkat(ra_cache,"dynamic.reset",0);':
                '        rex_reset();\n'
                '        if(ra_mode==8) {int p=open(REX_POLICY_DIR "/autostart",O_WRONLY|O_CREAT,0600);assert(p>=0);assert(write(p,"off",3)==3);close(p);}\n'
                '        if(ra_mode==9) {int p=open(REX_POLICY_DIR "/.deploy.lock",O_WRONLY|O_CREAT,0600);assert(p>=0);assert(write(p,"other.sh",8)==8);close(p);}\n'
                '        if(ra_mode==10) rex_config(1,1);\n'
                '        unlinkat(ra_cache,"dynamic.reset",0);',
            '20 locked action handoff cycles': '20 runtime admission cycles',
        }
        for old,new in changes.items():
            if native.count(old)!=1:raise AssertionError('native admission harness drift: '+old)
            native=native.replace(old,new)
        (cls.work/'admission-native.generated.h').write_text(native)
        with cls.wrapper.open('a') as out:
            out.write('#include "recognition-extension-admission.inc"\n'
                      '#include "test-recognition-extension-admission.c"\n')
        cls.build('extension-admission.so',['-shared','-fPIC','-Wl,-z,defs'])
        cls.library=cls.work/'extension-admission.so';cls.lib=C.CDLL(str(cls.library))
        cls.lib.rr_config.argtypes=[C.c_int]*3
        cls.lib.rc_io_fault.argtypes=[C.c_char_p,C.c_int];cls.lib.ru_io_config.argtypes=[C.c_char_p,C.c_int]
        cls.lib.rex_fixture.argtypes=[C.c_int,C.c_int,C.c_char_p,C.c_char_p,C.c_void_p,
            C.c_void_p,C.c_size_t,C.c_int,prior.ScopedAudit,prior.Gate,C.c_char_p,C.c_char_p,
            C.POINTER(prior.Root),C.POINTER(C.c_void_p),prior.Consume,C.c_void_p,C.POINTER(prior.Receipt),C.c_int]
        cls.lib.rah_fixture=cls.lib.rex_fixture  # reuse exact inherited caller, new consumer entry
        cls.lib.rah_current.argtypes=[C.POINTER(prior.View)];cls.lib.rah_check_view.argtypes=[C.POINTER(prior.View)]
        cls.lib.rex_config.argtypes=[C.c_int,C.c_int];cls.lib.rex_original.argtypes=[C.c_char_p]
        cls.lib.rex_job.argtypes=[C.c_char_p,C.c_void_p]
        cls.admission_runners=[];cls.admission_outputs=[]
        for name,flags in [('admission-runner',[]),('admission-sanitized',
                ['-O1','-g','-fsanitize=address,undefined','-fno-omit-frame-pointer','-fno-pie','-no-pie'])]:
            cls.build(name,['-DREC_EXTENSION_ADMISSION_RUNNER',*flags]);cls.admission_runners.append(cls.work/name)
        if os.environ.get('LX06_EXTENSION_ADMISSION_REPORT'):
            def report():
                paths=[cls.wrapper,cls.work/'extension-admission.generated.h',cls.work/'admission-native.generated.h',
                       cls.library,*cls.admission_runners]
                Path(os.environ['LX06_EXTENSION_ADMISSION_REPORT']).write_text(json.dumps(dict(
                    extraction=cls.admission_pins,actually_executed_runners=cls.admission_outputs,
                    compile_flags=cls.flags,compile_sources=cls.sources,
                    build_sha256={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}),indent=2)+'\n')
            cls.addClassCleanup(report)

    def setUp(self):
        prior.RecognitionExtensionHandoff.setUp(self);self.lib.rex_reset()

    def state(self,name,data):
        path=self.runtime_policy/name;path.write_bytes(data);path.chmod(0o600);return path

    def test_original_job_identity_matches_md5_not_script_basename(self):
        out=C.create_string_buffer(40);self.lib.rex_job(b'target.sh',out)
        self.assertEqual(out.value,b'ext-'+hashlib.md5(b'target.sh').hexdigest().encode())

    def test_default_on_and_on_state_admit_without_any_writes(self):
        for state in (None,b'on',b'on\n'):
            self.lib.rex_reset();self.session.load()
            if state:self.state('autostart',state)
            before=self.visible(),(self.cache/'dynamic.json').read_bytes()
            rc,r,seen=self.handoff();self.assertEqual((rc,r.entered,len(seen)),(0,1,1))
            self.assertEqual((self.visible(),(self.cache/'dynamic.json').read_bytes()),before)
            self.assertGreater(self.lib.rex_value(0),0);self.assertEqual(self.lib.rex_value(1),0)
            self.assert_free()

    def test_off_malformed_oversized_symlink_fifo_and_unsafe_state_refuse(self):
        p=self.runtime_policy/'autostart'
        for state in (b'off',b'',b'ON',b'on ',b'on\r\n',b'on\0',b'x'*16):
            self.lib.rex_reset();self.state('autostart',state)
            self.assertLess(self.handoff()[0],0);self.assertEqual(self.lib.rex_value(0),0)
        for kind in ('symlink','fifo','mode','hardlink'):
            self.lib.rex_reset()
            if kind=='symlink':p.symlink_to('/dev/null')
            elif kind=='fifo':os.mkfifo(p,0o600)
            elif kind=='mode':self.state('autostart',b'on').chmod(0o666)
            else:
                source=self.work/('policy-link-'+self.id());source.write_bytes(b'on');source.chmod(0o600)
                os.link(source,p);self.addCleanup(source.unlink)
            self.assertLess(self.handoff()[0],0)

    def test_deploy_held_invalid_empty_symlink_fifo_and_unsafe_refuse(self):
        p=self.runtime_policy/'.deploy.lock'
        for state in (b'other.sh\n',b'target.sh',b'',b'../bad'):
            self.lib.rex_reset();self.state('.deploy.lock',state)
            self.assertLess(self.handoff()[0],0);self.assertTrue(p.exists());self.assertEqual(self.lib.rex_value(0),0)
        for kind in ('symlink','fifo','mode'):
            self.lib.rex_reset()
            if kind=='symlink':p.symlink_to('/dev/null')
            elif kind=='fifo':os.mkfifo(p,0o600)
            else:self.state('.deploy.lock',b'target.sh').chmod(0o666)
            self.assertLess(self.handoff()[0],0)

    def test_unavailable_or_unsafe_metadata_directory_refuses_without_repair(self):
        self.runtime_policy.rmdir();self.assertLess(self.handoff()[0],0)
        self.assertFalse(self.runtime_policy.exists());self.lib.rex_reset()
        self.runtime_policy.chmod(0o777);self.assertLess(self.handoff()[0],0)
        self.assertEqual(self.runtime_policy.stat().st_mode&0o777,0o777)
        self.runtime_policy.chmod(0o755)

    def test_running_extension_with_zero_members_blocks_other_jobs_do_not(self):
        self.lib.rex_config(1,1);self.assertLess(self.handoff()[0],0)
        for other in (2,3):
            self.session.load();self.lib.rex_config(1,other)
            self.assertEqual(self.handoff()[0],0)

    def test_keeper_failure_never_reuses_last_idle_or_batch_cached_success(self):
        self.assertEqual(self.lib.rex_original(b'target.sh'),0)
        calls=self.lib.rex_value(0);self.lib.rex_config(0,0)
        self.assertLess(self.handoff()[0],0)
        self.assertGreater(self.lib.rex_value(0),calls)
        self.assertEqual((self.lib.rex_value(2),self.lib.rex_value(3)),(1,0))

    def test_external_gate_changes_rechecked_before_consumer(self):
        for kind in ('switch','deploy','busy','unavailable'):
            self.lib.rex_reset();self.session.load()
            def gate():
                if kind=='switch':self.state('autostart',b'off')
                elif kind=='deploy':self.state('.deploy.lock',b'other.sh')
                elif kind=='busy':self.lib.rex_config(1,1)
                else:self.lib.rex_config(0,0)
                return True
            rc,_,seen=self.handoff(gate=gate);self.assertLess(rc,0);self.assertEqual(seen,[])

    def test_audit_changes_are_rechecked_before_consumer(self):
        def audit(obj):self.audit(obj);self.state('autostart',b'off');return True
        rc,_,seen=self.handoff(audit=audit);self.assertLess(rc,0);self.assertEqual(seen,[])

    def test_mid_consumer_switch_busy_deploy_and_failure_latch_even_after_recovery(self):
        for kind in ('switch','deploy','busy','unavailable'):
            self.lib.rex_reset();self.session.load()
            def consume(p):
                if kind=='switch':self.state('autostart',b'off')
                elif kind=='deploy':self.state('.deploy.lock',b'other.sh')
                else:self.lib.rex_config(int(kind!='unavailable'),int(kind=='busy'))
                self.assertLess(self.lib.rah_current(p),0)
                for path in ('autostart','.deploy.lock'):(self.runtime_policy/path).unlink(missing_ok=True)
                self.lib.rex_config(1,0)
                self.assertLess(self.lib.rah_current(p),0);return 0
            rc,r,seen=self.handoff(consume=consume)
            self.assertEqual((rc,r.entered,r.consumer_result,r.current_failed,len(seen)),(1,1,0,1,1))
            self.assertLess(self.handoff()[0],0)

    def test_consumer_zero_without_current_cannot_hide_late_revocation(self):
        def consume(p):self.lib.rex_config(1,1);return 0
        rc,r,_=self.handoff(consume=consume)
        self.assertEqual((rc,r.entered,r.current_failed),(1,1,1))

    def test_preview_checks_runtime_state_without_consuming_or_invalidating_editor(self):
        self.assertEqual(self.handoff(preview=True)[0],0)
        self.lib.rex_config(1,1);self.assertLess(self.handoff(preview=True)[0],0)
        self.lib.rex_config(1,0);self.assertEqual(self.handoff()[0],0)

    def test_nested_admission_refuses_and_borrow_expires(self):
        held=[]
        def consume(p):
            held.append(C.cast(p,C.c_void_p).value)
            self.assertLess(self.handoff(nested=True)[0],0);return 0
        self.assertEqual(self.handoff(consume=consume)[0],0)
        self.assertLess(self.lib.rah_current(C.cast(held[0],C.POINTER(prior.View))),0)
        self.assertEqual(self.lib.rex_value(4),0)

    def test_allocation_failure_retains_receipt_and_frees_owners(self):
        self.lib.ro_fault(0);self.assertEqual(self.handoff(preview=True)[0],0)
        count=self.lib.ro_memory(0);before=len(os.listdir('/proc/self/fd'))
        for at in range(1,count+1):
            self.lib.ro_fault(at);self.assertLess(self.handoff()[0],0)
            self.assertEqual(len(os.listdir('/proc/self/fd')),before);self.assertEqual(self.lib.rex_value(4),0)
        self.lib.ro_fault(0)

    def test_shared_source_cache_binding_record_and_peer_checks_remain_active(self):
        prior.RecognitionExtensionHandoff.test_source_or_cache_change_during_callback_is_uncertain_without_repair(self)

    def test_static_schema_without_cache_retains_runtime_admission(self):
        self.schema['fields'][-1]['dynamic']=False;self.declare()
        raw=self.request(values=dict(model='seed',credential=''))
        self.lib.rex_config(1,1);self.assertLess(self.handoff(raw,dynamic=0)[0],0)
        self.lib.rex_config(1,0);self.assertEqual(self.handoff(raw,dynamic=0)[0],0)

    def test_full_capacity_empty_action_registry_and_release_receipt_are_unchanged(self):
        prior.RecognitionExtensionHandoff.test_full_request_capacity_and_maximum_empty_action_use_original_registry(self)
        self.session.load()
        prior.RecognitionExtensionHandoff.test_release_error_keeps_entered_result_and_releases_actual_fd_and_locks(self)

    def test_extractor_refuses_drift_and_non_private_or_existing_output(self):
        changed=self.work/'changed-webd.c';changed.write_bytes(self.api.with_name('webd.c').read_bytes()+b'\n')
        with self.assertRaises(ValueError):self.admission_extractor.extract(changed,self.work/'drift.h')
        for dest in (self.work/'extension-admission.generated.h',ROOT/'_input/reject-admission.h'):
            with self.assertRaises(ValueError):self.admission_extractor.extract(self.api.with_name('webd.c'),dest)

    def test_native_and_sanitized_admission_lifecycles(self):
        for runner in self.admission_runners:
            p=subprocess.run([str(runner),str(self.work)],capture_output=True,timeout=40,
                env=dict(os.environ,ASAN_OPTIONS='detect_leaks=1:abort_on_error=1',UBSAN_OPTIONS='halt_on_error=1'))
            self.assertEqual((p.returncode,p.stderr),(0,b''),p.stdout);self.assertIn(b'cases=220',p.stdout)
            self.admission_outputs.append(dict(name=runner.name,stdout=p.stdout.decode(),stderr_empty=True))


if __name__=='__main__':unittest.main()

"""Original HTTP uninstall chain with retained per-step recognition review."""
import ctypes as C
import importlib.util
import os
import subprocess
import unittest

import test_recognition_uninstall_draft as recognition
import test_web_uninstall_http_draft as http
import test_web_connection_draft as connections

DRAFT=recognition.DRAFT


class RecognitionUninstallHttp(http.WebUninstallHttp):
    build=recognition.RecognitionUninstall.__dict__['build']
    run_patch=recognition.RecognitionUninstall.__dict__['run_patch']

    @classmethod
    def setUpClass(cls):
        recognition.RecognitionUninstall.setUpClass.__func__(cls)
        cls.connection_pins=connections.extractor.extract(cls.webd,cls.work/'web-connections.generated.h')
        spec=importlib.util.spec_from_file_location('rh_extract',DRAFT/'extract-web-uninstall-http.py')
        cls.http_extractor=importlib.util.module_from_spec(spec);spec.loader.exec_module(cls.http_extractor)
        cls.sessions=cls.work/'sessions';cls.http_header=cls.work/'web-uninstall-http.generated.h'
        cls.http_pins=cls.http_extractor.extract(cls.webd,cls.http_header,cls.sessions)
        source=cls.wrapper.read_text().replace('#include "test-web-uninstall-hooks.c"',
            '#include "web-uninstall-http.generated.h"\n#define app_json_str uninstall_name_shim\n'
            '#include "test-web-uninstall-hooks.c"\n#undef app_json_str').replace(
            '#include "ctl-web-uninstall.inc"',
            '#include "ctl-web-request.inc"\n#include "web-connections.generated.h"\n'
            '#include "ctl-web-connection.inc"\n#include "ctl-web-uninstall.inc"\n'
            '#include "ctl-web-uninstall-connection.inc"\n#include "ctl-web-uninstall-http.inc"')
        cls.wrapper=cls.work/'recognition-http.c'
        cls.wrapper.write_text(source+'\n#include "recognition-uninstall-http.inc"\n'
            '#define route uc_synthetic_route\n#define WEB_UNINSTALL_CONNECTION_NO_MAIN\n'
            '#include "test-web-uninstall-connection.c"\n#undef route\n'
            '#include "test-recognition-uninstall-http.c"\n')
        cls.sources[1]=str(cls.wrapper);cls.flags+=['-DLX06_RECOGNITION_UNINSTALL_HTTP_FIXTURE']
        cls.build('recognition-http.so',['-fPIC','-shared','-Wl,-z,defs','-DWEB_UNINSTALL_HTTP_NO_MAIN'])
        cls.http_library=cls.work/'recognition-http.so';cls.http_lib=C.CDLL(str(cls.http_library))
        cls.http_command=[*cls.flags,*cls.sources]
        cls.http_runner,cls.http_sanitized=[cls.work/n for n in ('recognition-http-runner','recognition-http-sanitized')]
        for target,flags in ((cls.http_runner,[]),(cls.http_sanitized,
                ['-O1','-g','-fsanitize=address,undefined','-fno-omit-frame-pointer','-fno-pie','-no-pie'])):
            cls.build(target.name,flags)
        cls.http_lib.uc_first_init()
        cls.addClassCleanup(cls.http_lib.rh_init)

    def setUp(self):
        super().setUp()
        self.lib.rh_init()
        for name,args in {'rh_value':[C.c_int],'rh_config':[C.c_int],'ro_fault':[C.c_int],
                'ro_memory':[C.c_int],'rr_config':[C.c_int]*3,'ru_unlink_fault':[C.c_int]}.items():
            getattr(self.lib,name).argtypes=args
        self.addCleanup(self.lib.rh_init)
        for record in self.store.glob('*.json'):
            if record!=self.record:record.unlink()

    peer=recognition.RecognitionUninstall.peer
    policy=recognition.RecognitionUninstall.policy

    def fresh(self):
        self.lib.rh_init();self.seed()

    def assert_released(self):
        super().assert_released()
        self.assertEqual([self.lib.rh_value(k) for k in (1,8)],[0,0])
        self.assertEqual((self.lib.ro_memory(1),self.lib.ro_memory(2)),(0,0))

    def test_complete_http_with_peer_preserves_full_record_and_response_sink_borrow(self):
        p=self.peer();r=self.policy();before=[(x.read_bytes(),x.stat().st_ino) for x in (p,r)]
        self.assertEqual(self.attempt(),200)
        self.assertEqual([(x.read_bytes(),x.stat().st_ino) for x in (p,r)],before)
        self.assertEqual([self.lib.rh_value(k) for k in range(8)],[1,0,1,1,1,1,0,0])

    def test_invalid_surviving_last_app_refuses_from_real_authenticated_http(self):
        self.peer(raw=('# LX06-PHONE-APPS: first,last\n# LX06-FIRST-CTL: 暂停 => pause\n'
            '# LX06-LAST-CTL: 播放{query} => play value={query}\nexit 2\n').encode())
        self.policy(policy={'recognition':{'regex_enabled':False}})
        self.assertEqual(self.attempt(),503);self.assertEqual(self.state(),(True,True,True,True))
        self.assertEqual(self.value(13),0)
        self.assertEqual([self.lib.rh_value(k) for k in (3,4,5)],[1,1,0])

    def test_unauthorized_does_not_call_model_or_enter_recognition_owner(self):
        self.peer(raw=b'# malformed \xff\n');self.lib.ro_fault(1)
        self.assertEqual(self.attempt(cookie=None),401)
        self.assertEqual(self.lib.ro_memory(0),0);self.assertEqual(self.lib.rh_value(0),0)
        self.assertEqual(self.state(),(True,True,True,True))

    def test_peer_record_changed_in_review_refuses_before_delete(self):
        self.peer();self.policy();self.lib.rh_config(2)
        self.assertEqual(self.attempt(),503);self.assertEqual(self.state(),(True,True,True,True))
        self.assertEqual(self.value(13),1)

    def test_model_readiness_revocation_in_real_borrow_is_not_execution_permission(self):
        self.peer();self.policy(policy={'model_understanding':{'enabled':True},
            'channels':{'local':{'mode':'model','connection_id':'example'}}})
        self.lib.rh_config(1)
        self.assertEqual(self.attempt(),503);self.assertEqual(self.state(),(True,True,True,True))
        self.assertEqual(self.value(13),1)

    def test_cancel_during_model_readiness_is_checked_before_first_syscall(self):
        self.peer();self.policy(policy={'model_understanding':{'enabled':True},
            'channels':{'local':{'mode':'model','connection_id':'example'}}})
        self.lib.rh_config(3)
        self.assertEqual(self.attempt(),503);self.assertEqual(self.state(),(True,True,True,True))
        self.assertEqual(self.value(13),1);self.assertNotEqual(self.value(4),0)

    def test_retirement_at_each_locked_review_keeps_original_partial_progress(self):
        for action in (1,2,4,5,6,9,10):
            for index in range(1,7):
                with self.subTest(action=action,index=index):
                    self.fresh();self.peer();self.lib.uc_config(2000+index,action,0)
                    self.assertEqual(self.attempt(),503)
                    expected=(True,True,True,True) if index==1 else (
                        (False,True,True,True) if index==2 else (False,False,True,True))
                    self.assertEqual(self.state(),expected)
                    self.assertEqual(self.lib.rh_value(0),1)

    def test_complete_8192_record_and_8193_refusal_via_http(self):
        for size in (8192,8193):
            self.fresh();self.peer();raw=b'{"opaque":"'+b'x'*(size-13)+b'"}'
            self.record.write_bytes(raw)
            self.assertEqual(self.attempt(),200 if size==8192 else 503)
            self.assertEqual(self.record.exists(),size==8193)

    def test_unlink_refusal_then_explicit_new_http_request_rereads_partial_state(self):
        self.peer();self.lib.ru_unlink_fault(13)
        self.assertEqual(self.attempt(),503);self.assertEqual(self.state(),(False,False,True,True))
        self.lib.rh_init();self.assertEqual(self.attempt(),200)
        self.assertEqual(self.state(),(False,False,False,False))

    def test_invalid_recognition_options_do_not_replace_existing_request(self):
        self.assertEqual(self.lib.rh_invalid(),0)

    def test_new_opt_in_macro_is_required(self):
        flags=[x for x in self.flags if x!='-DLX06_RECOGNITION_UNINSTALL_HTTP_FIXTURE']
        result=subprocess.run([*flags,*self.sources,'-DWEB_UNINSTALL_HTTP_NO_MAIN','-fPIC','-shared',
            '-o',str(self.work/'no-http-opt-in.so')],capture_output=True,text=True)
        self.assertNotEqual(result.returncode,0);self.assertIn('recognition uninstall HTTP is fixture-only',result.stderr)

    def test_fixture_macro_is_required(self):
        flags=[x for x in self.flags if not x.startswith('-DLX06_SETTINGS_DRAFT_FIXTURE')]
        result=subprocess.run([*flags,*self.sources,'-DWEB_UNINSTALL_HTTP_NO_MAIN','-fPIC','-shared',
            '-o',str(self.work/'no-fixture.so')],capture_output=True,text=True)
        self.assertNotEqual(result.returncode,0);self.assertIn('fixture-only',result.stderr)

    def test_native_matrix_and_sanitizers(self):
        for binary in (self.http_runner,self.http_sanitized):
            result=subprocess.run([str(binary)],capture_output=True,text=True,timeout=180,
                env={**os.environ,'ASAN_OPTIONS':'detect_leaks=1:halt_on_error=1','UBSAN_OPTIONS':'halt_on_error=1'})
            self.assertEqual(result.returncode,0,result.stdout+result.stderr)
            self.assertIn('original HTTP uninstall rounds=20',result.stdout)
            self.assertIn('recognition HTTP rounds=10',result.stdout)
            self.assertFalse(result.stderr);print(binary.name+': '+result.stdout.strip(),flush=True)


if __name__=='__main__':unittest.main()

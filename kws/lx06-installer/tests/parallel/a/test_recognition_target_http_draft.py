"""Original socket receive/auth/sender -> complete target original transaction."""
import ctypes as C
import errno
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import subprocess
from types import SimpleNamespace
import unittest

import test_recognition_target_form_draft as prior
import test_recognition_joint_http_draft as transport_tests
from recognition_joint_http_service_draft import HttpService
from recognition_target_http_service_draft import TargetRecognitionHttpService
from settings_draft import Invalid

DRAFT = transport_tests.DRAFT


class RecognitionTargetHttpTest(prior.RecognitionTargetFormTest):
    # These are the existing socketpair harness, never a listener or new parser.
    for _name in ('wire', 'attach', 'attempt'):
        locals()[_name] = getattr(transport_tests.RecognitionJointHttp, _name)

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.webd = Path(__file__).resolve().parents[5]/'kws/lx06-installer/hooks/webd/webd.c'
        cls.http_pins = {}
        for name, destination in (('extract-web-connections', 'web-connections.generated.h'),
                                  ('extract-web-response', 'web-response.generated.h'),
                                  ('extract-web-uninstall-http', 'web-joint-http.generated.h')):
            spec = importlib.util.spec_from_file_location(name, DRAFT/(name+'.py'))
            module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
            args = [cls.webd, cls.work/destination]
            if name.endswith('http'):
                cls.sessions = cls.work/'target-http-sessions'; args.append(cls.sessions)
            cls.http_pins[name] = module.extract(*args)
        cls.http_command = ['gcc', '-std=c11', '-D_GNU_SOURCE', '-Wall', '-Wextra', '-Werror',
            '-Wno-unused-function', '-Wno-unused-variable', '-DLX06_SETTINGS_DRAFT_FIXTURE',
            '-DLX06_RECOGNITION_JOINT_HTTP_FIXTURE', '-DJOINT_HTTP_OUTPUT=524288',
            '-I'+str(cls.work), '-I'+str(DRAFT),
            str(DRAFT/'test-recognition-joint-http.c'), str(DRAFT/'ctl-request.c')]
        cls.http_builds = []
        cls.http_runners = []
        for name, extra in [('target-http.so', ['-shared','-fPIC','-Wl,-z,defs']),
                ('target-http-normal', ['-DJOINT_HTTP_RUNNER']),
                ('target-http-sanitized', ['-DJOINT_HTTP_RUNNER','-O1','-g',
                 '-fsanitize=address,undefined','-fno-omit-frame-pointer','-fno-pie','-no-pie'])]:
            command = [*cls.http_command,*extra,'-o',str(cls.work/name)]
            result = subprocess.run(command,capture_output=True,text=True)
            if result.returncode: raise AssertionError(result.stderr)
            cls.http_builds.append(command)
            if not name.endswith('.so'): cls.http_runners.append(cls.work/name)
        cls.http_lib = C.CDLL(str(cls.work/'target-http.so'))
        cls.http_lib.jh_begin.argtypes = [C.c_char_p, HttpService]
        for name, types in {'jh_attach':[C.c_int]*2, 'jh_config':[C.c_int]*3,
                'jh_value':[C.c_int], 'jh_cancel':[C.c_int], 'jh_gate':[],
                'jh_receive':[], 'jh_close':[], 'jh_end':[]}.items():
            getattr(cls.http_lib,name).argtypes = types
        cls.http_outputs = []

    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        report = os.environ.get('LX06_TARGET_HTTP_REPORT')
        if report:
            names = ('target-http.so','target-http-normal','target-http-sanitized',
                     'web-joint-http.generated.h','web-connections.generated.h','web-response.generated.h')
            Path(report).write_text(json.dumps(dict(fixture_only=True,
                extracted_original_sha256=cls.http_pins, commands=cls.http_builds,
                artifacts={n:hashlib.sha256((cls.work/n).read_bytes()).hexdigest() for n in names},
                native_transport_only=cls.http_outputs),indent=2)+'\n')

    def setUp(self):
        super().setUp()
        self.h = self.http_lib
        self.service = TargetRecognitionHttpService(self.session,self.audit,
            lambda:self.h.jh_gate()==0,fixture_only=True)
        self.addCleanup(self.service.dispose)
        self.addCleanup(self.h.jh_end)
        self.cookie = b'webd=fixture-editor-one'
        self.sessions.write_text('fixture-editor-one\nfixture-editor-two\n')
        self.sessions.chmod(0o600)
        self.assertEqual(self.h.jh_begin(self.cookie,self.service.callback),0)
        self.h.jh_config(0,0,0)

    def receive_response(self, client):
        if self.h.jh_value(10)<0: self.fd_cleanup()
        received = bytearray()
        while True:
            part = client.recv(65536)
            if not part: break
            received += part
        client.close()  # client endpoint is owned here; do not wait for test teardown
        self.assertEqual([self.h.jh_value(k) for k in (8,10,11,12,13)],[0,-1,0,0,0])
        self.assertEqual((self.lib.ro_memory(1),self.lib.ro_memory(2)),(0,0))
        return bytes(received)

    def http_load(self):
        self.full()
        status,result,_ = self.attempt(0)
        self.assertEqual(status,200)
        return result

    def http_adopt(self):
        status,result,_ = self.attempt(3)
        self.assertEqual(status,200)
        self.assertEqual(self.attempt(4,dict(revision=result['view']['revision']))[0],200)
        return result['view']

    def test_http_complete_load_review_save_readback_one_snapshot(self):
        self.policy(name='target.sh',opaque='synthetic_private')
        loaded = self.http_load()
        self.assertGreater(len(json.dumps(loaded,ensure_ascii=False).encode()),8192)
        self.assertEqual(len(loaded['ctl']['apps'][0]['rows']),287)
        handle = self.service.form._editor.snapshot.handle.value
        request = self.request(loaded,{'local.mode':'off'})
        status,review,_ = self.attempt(1,request)
        self.assertEqual((status,review['saveable']),(200,True))
        self.assertEqual(self.service.form._editor.snapshot.handle.value,handle)
        self.assertEqual(json.loads(self.record.read_bytes()),{'opaque':'synthetic_private'})
        status,saved,response = self.attempt(2,request)
        self.assertEqual((status,saved['rc'],saved['outcome']),(200,0,'confirmed'))
        self.assertEqual(saved['view']['ctl'],review['ctl'])
        self.assertEqual(self.lib.rtv_test_live(),0)
        self.assertNotIn(b'synthetic_private',response)
        self.assertEqual(self.attempt(2,request)[0],503)
        self.assertEqual(self.http_adopt()['effective'],saved['view']['effective'])

    def test_http_projection_above_default_budget_preserves_full_source_row_order(self):
        rows = ''.join(f'# LX06-QISHUI-CTL: 容量测试{i:03d} => control op=pause\n' for i in range(160)).encode()
        header = self.snapshots.header.read_bytes()
        self.assertLess(len(header)+len(rows),65536)
        self.script.write_bytes(header+rows+b'echo opaque_body\n')
        status,loaded,response = self.attempt(0)
        self.assertEqual(status,200)
        self.assertGreater(len(response.split(b'\r\n\r\n',1)[1]),32768)
        self.assertEqual(len(loaded['ctl']['apps'][0]['rows']),447)
        original = [v for k,v in self.snapshots.declaration.fields if k=='LX06-QISHUI-CTL']
        self.assertEqual(loaded['ctl']['apps'][0]['rows'][:287],original)
        request = self.request(loaded,{'local.mode':'off'})
        self.assertTrue(self.attempt(1,request)[1]['saveable'])
        status,saved,response = self.attempt(2,request)
        self.assertEqual((status,saved['rc']),(200,0))
        self.assertEqual(saved['view']['ctl']['apps'][0]['rows'],loaded['ctl']['apps'][0]['rows'])
        self.assertGreater(len(response.split(b'\r\n\r\n',1)[1]),32768)
        self.assertLessEqual(len(self.record.read_bytes()),8192)
        self.assertEqual(self.lib.rtv_test_live(),0)

    def test_http_same_transaction_selected_ctl_and_recognition_restore(self):
        self.policy(name='target.sh',opaque='kept',
            policy=dict(channels=dict(local=dict(mode='off'))),
            lx06_ctl_v1=json.dumps({'LX06-LOCAL-CHANNEL':''}))
        loaded = self.http_load()
        request = self.request(loaded,restore=['local'],ctl=dict(action='ctl-restore',
            body=dict(version=1,keys=['LX06-LOCAL-CHANNEL'])))
        self.assertTrue(self.attempt(1,request)[1]['saveable'])
        status,saved,_ = self.attempt(2,request)
        self.assertEqual((status,saved['rc']),(200,0))
        self.assertEqual(json.loads(self.record.read_bytes()),{'opaque':'kept'})
        self.assertEqual(saved['view']['effective']['dispatch'],'listen')

    def test_http_auth_rejects_other_login_before_target_snapshot(self):
        self.full()
        for cookie in (None,b'webd=missing',b'webd=fixture-editor-two'):
            self.assertEqual(self.attempt(0,raw=b'not-json',cookie=cookie)[0],401)
            self.assertEqual(self.h.jh_value(0),0)
            self.assertEqual(self.lib.rtv_test_live(),0)
        self.assertFalse(self.record.exists())

    def test_http_fragmented_body_revocation_before_target_load(self):
        self.full(); client = self.attach(0); raw = self.wire()
        client.sendall(raw[:-1]); self.h.jh_receive()
        self.assertEqual(self.h.jh_value(4),0)
        self.sessions.write_text('fixture-editor-two\n')
        client.sendall(raw[-1:]); self.h.jh_receive()
        response = self.receive_response(client)
        self.assertIn(b'401',response.split(b'\r\n')[0])
        self.assertEqual(self.lib.rtv_test_live(),0)

    def test_http_invalid_json_and_oversized_request_preserve_editor_and_record(self):
        loaded = self.http_load(); handle = self.service.form._editor.snapshot.handle.value
        for raw in (b'{',b'[]',b'{"a":1,"a":2}',b'{"a":NaN}',b'{"a":"\xff"}',b'{}\0'):
            self.assertEqual(self.attempt(2,raw=raw)[0],503)
            self.assertFalse(self.record.exists())
            self.assertEqual(self.service.form._editor.snapshot.handle.value,handle)
        self.assertEqual(self.attempt(2,raw=b' '*8193)[0],503)
        self.assertEqual(self.h.jh_value(0),0)
        self.assertEqual(self.attempt(2,self.request(loaded,{'local.mode':'off'}))[1]['rc'],0)

    def test_http_lost_save_response_requires_new_read_not_replay(self):
        loaded = self.http_load(); request = self.request(loaded,{'local.mode':'off'})
        self.h.jh_config(errno.EPIPE,0,0)
        status,_,_ = self.attempt(2,request)
        self.assertIsNone(status)
        self.assertEqual(self.h.jh_value(1),0)
        self.assertEqual(self.lib.rtv_test_live(),0)
        committed = self.record.read_bytes()
        self.h.jh_config(0,0,0)
        self.assertEqual(self.attempt(2,request)[0],503)
        self.assertEqual(self.record.read_bytes(),committed)
        self.policy(name='target.sh',opaque='later-edit')
        before = self.record.read_bytes()
        observed = self.http_adopt()
        self.assertEqual(observed['effective']['dispatch'],'listen')
        self.assertNotIn('later-edit',json.dumps(observed))
        self.assertEqual(self.record.read_bytes(),before)

    def test_http_small_response_loan_after_commit_is_unknown_without_replay(self):
        loaded = self.http_load(); original = self.service.callback
        @HttpService
        def too_small(operation,body,length,output,capacity,context):
            self.assertEqual(capacity,524288)  # separately allocated NUL remains extra
            return original(operation,body,length,output,8192,context)
        self.assertEqual(self.h.jh_begin(self.cookie,too_small),0)
        request = self.request(loaded,{'local.mode':'off'})
        status,result,response = self.attempt(2,request)
        self.assertEqual((status,result),(503,dict(fixture_result_unavailable=True)))
        self.assertEqual(self.h.jh_value(1),-1)
        committed = self.record.read_bytes()
        self.assertEqual(json.loads(json.loads(committed)['fixture_rec'])['channels']['local']['mode'],'off')
        self.assertNotIn(b'revision',response)
        self.assertEqual(self.lib.rtv_test_live(),0)
        self.assertEqual(self.h.jh_begin(self.cookie,original),0)
        self.assertEqual(self.attempt(2,request)[0],503)
        self.assertEqual(self.record.read_bytes(),committed)
        self.assertEqual(self.http_adopt()['effective']['dispatch'],'direct')

    def test_http_uncertain_fsync_readback_never_promotes_historical_outcome(self):
        loaded = self.http_load(); request = self.request(loaded,{'local.mode':'off'})
        self.lib.wo_fault(2)
        try:
            status,result,_ = self.attempt(2,request)
        finally:
            self.lib.wo_fault(0)
        self.assertEqual((status,result['rc'],result['outcome']),(200,1,'uncertain'))
        self.assertNotIn('view',result)
        before = self.record.read_bytes(),self.record.stat().st_ino
        self.assertEqual(self.attempt(2,request)[0],503)
        self.assertEqual(self.http_adopt()['effective']['dispatch'],'direct')
        self.assertEqual((self.record.read_bytes(),self.record.stat().st_ino),before)
        self.assertEqual(result['outcome'],'uncertain')

    def test_http_lost_adoption_response_needs_new_readback(self):
        loaded = self.http_load(); _,staged,_ = self.attempt(3)
        self.h.jh_config(errno.EPIPE,0,0)
        request = dict(revision=staged['view']['revision'])
        self.assertIsNone(self.attempt(4,request)[0])
        self.h.jh_config(0,0,0)
        self.assertEqual(self.attempt(4,request)[0],503)
        self.assertEqual(self.attempt(2,self.request(loaded))[0],503)
        self.assertFalse(self.record.exists())
        self.http_adopt()
        self.assertFalse(self.record.exists())

    def test_http_readback_replaces_staged_token_and_adoption_does_not_write(self):
        loaded = self.http_load()
        _,first,_ = self.attempt(3); _,second,_ = self.attempt(3)
        self.assertEqual(self.lib.rtv_test_live(),1)
        for view in (loaded,first['view'],second['view']):
            self.assertEqual(self.attempt(2,self.request(view))[0],503)
        self.assertEqual(self.attempt(4,dict(revision=first['view']['revision']))[0],503)
        self.assertEqual(self.attempt(4,dict(revision=second['view']['revision']))[0],200)
        self.assertFalse(self.record.exists())
        self.assertTrue(self.attempt(1,self.request(second['view']))[1]['saveable'])

    def test_http_revocation_during_audit_prevents_write(self):
        loaded = self.http_load()
        def audit(candidate):
            self.sessions.write_text('fixture-editor-two\n')
            return self.audit(candidate)
        self.service.form._audit = audit
        status,result,response = self.attempt(2,self.request(loaded,{'local.mode':'off'}))
        self.assertEqual((status,result),(503,dict(fixture_result_unavailable=True)))
        self.assertFalse(self.record.exists())
        self.assertNotIn(b'revision',response)
        self.assertEqual(self.lib.rtv_test_live(),0)

    def test_http_revocation_after_commit_withholds_only_response(self):
        loaded = self.http_load(); original = self.service.callback
        @HttpService
        def consume(*args):
            rc = original(*args)
            self.sessions.write_text('fixture-editor-two\n')
            return rc
        self.assertEqual(self.h.jh_begin(self.cookie,consume),0)
        status,result,response = self.attempt(2,self.request(loaded,{'local.mode':'off'}))
        self.assertEqual((status,result),(503,dict(fixture_result_unavailable=True)))
        self.assertEqual([self.h.jh_value(k) for k in (0,1,2)],[1,0,1])
        self.assertEqual(json.loads(json.loads(self.record.read_bytes())['fixture_rec'])['channels']['local']['mode'],'off')
        self.assertNotIn(b'revision',response)
        self.assertEqual(self.lib.rtv_test_live(),0)

    def test_http_sender_eintr_partial_send_and_deferred_retirement(self):
        loaded = self.http_load()
        self.h.jh_config(errno.EINTR,1000,1)
        status,result,response = self.attempt(2,self.request(loaded,{'local.mode':'off'}))
        self.assertEqual((status,result['rc']),(200,0))
        self.assertEqual(response.count(b'HTTP/1.1'),1)
        self.assertGreater(self.h.jh_value(5),30)
        self.assertEqual(self.h.jh_value(7),1)
        self.assertEqual(self.lib.rtv_test_live(),0)

    def test_http_stale_source_after_preview_refuses_and_retires_editor(self):
        loaded = self.http_load(); request = self.request(loaded,{'local.mode':'off'})
        self.assertTrue(self.attempt(1,request)[1]['saveable'])
        self.script.write_bytes(self.script.read_bytes()+b'# changed\n')
        status,result,_ = self.attempt(2,request)
        self.assertEqual(status,200); self.assertNotEqual(result['rc'],0)
        self.assertNotIn('view',result)
        self.assertFalse(self.record.exists())
        self.assertEqual(self.lib.rtv_test_live(),0)
        self.assertEqual(self.attempt(2,request)[0],503)

    def test_http_twenty_full_save_read_adopt_cycles_release_resources(self):
        loaded = self.http_load(); before = len(os.listdir('/proc/self/fd'))
        for i in range(20):
            request = self.request(loaded,{'local.mode':'off' if i%2==0 else 'regex'})
            self.assertTrue(self.attempt(1,request)[1]['saveable'])
            self.assertEqual(self.attempt(2,request)[1]['rc'],0)
            self.assertEqual(self.lib.rtv_test_live(),0)
            loaded = self.http_adopt()
        self.assertEqual(len(os.listdir('/proc/self/fd')),before)
        self.service.dispose()
        self.assertEqual(self.lib.rtv_test_live(),0)

    def test_http_transport_with_full_budget_plain_and_sanitizer(self):
        for target in self.http_runners:
            result = subprocess.run([str(target)],capture_output=True,text=True,timeout=30,
                env=dict(os.environ,ASAN_OPTIONS='detect_leaks=1:halt_on_error=1',UBSAN_OPTIONS='halt_on_error=1'))
            self.assertEqual(result.returncode,0,result.stdout+result.stderr)
            self.assertEqual(result.stderr,'')
            self.assertIn('rounds=20 cases=140',result.stdout)
            self.http_outputs.append(dict(name=target.name,stdout=result.stdout,exit_code=result.returncode))

    def test_http_original_node_form_over_actual_native_http_roundtrips(self):
        # Reuse the exact original controller and JSONL driver. Only its RPC
        # destination changes: every operation now traverses original native
        # HTTP receive/session/sender over socketpair before the form/native save.
        def invoke(operation):
            def call(request=None):
                status,result,_ = self.attempt(operation,request)
                if status != 200: raise Invalid('fixture_http_unavailable')
                return result
            return call
        proxy = SimpleNamespace(**{name:invoke(op) for op,name in enumerate(
            ('load','review','write_observed','readback','adopt_readback'))})
        self.form = lambda:proxy
        try:
            prior.RecognitionTargetFormTest.test_target_form_real_original_node_controller_over_native_full_target(self)
        finally:
            del self.form
        self.assertEqual(self.lib.rtv_test_live(),1)

    def test_http_full_budget_optin_and_fixture_guards(self):
        with self.assertRaises(Invalid): TargetRecognitionHttpService(self.session,self.audit,lambda:True)
        with self.assertRaises(Invalid): TargetRecognitionHttpService(self.session,self.audit,None,fixture_only=True)
        for budget in (0,524289):
            command = [v for v in self.http_command if not v.startswith('-DJOINT_HTTP_OUTPUT=')]
            result = subprocess.run([*command,'-DJOINT_HTTP_OUTPUT='+str(budget),'-fsyntax-only'],
                                    capture_output=True,text=True)
            self.assertNotEqual(result.returncode,0)
            self.assertIn('host HTTP projection budget',result.stderr)


if __name__ == '__main__':
    unittest.main()

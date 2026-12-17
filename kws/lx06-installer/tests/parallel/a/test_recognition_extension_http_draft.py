"""Original extension validation -> retained joint owner; no script execution."""
import ctypes as C
import errno
import fcntl
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import socket
import subprocess
import unittest

import test_recognition_joint_http_draft as prior
from recognition_extension_http_service_draft import ExtensionRecognitionHttpService
from recognition_joint_http_service_draft import HttpService
from recognition_joint_service_draft import JointRecognitionTransaction

DRAFT=prior.DRAFT
ROOT=Path(__file__).resolve().parents[5]


class RecognitionExtensionHttp(unittest.TestCase):
    for _name in ('build','run_patch','peer','policy','audit','meta_write','new_session',
                  'assert_free','visible','attach','receive_response','attempt','load','save_request'):
        locals()[_name]=prior.RecognitionJointHttp.__dict__[_name]

    @classmethod
    def setUpClass(cls):
        prior.RecognitionJointHttp.setUpClass.__func__(cls)
        cls.extension_inputs=[DRAFT/n for n in ('extract-web-extension-action.py',
            'extract-web-uninstall-http.py','recognition-extension-http.inc',
            'recognition-joint-http.inc','test-recognition-joint-http.c',
            'test-recognition-extension-http-runner.c')]+[Path(__file__),
            ROOT/'kws/lx06-installer/scripts/bridge-generator/recognition_extension_http_service_draft.py']
        cls.extension_before={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in cls.extension_inputs}
        def module(name):
            spec=importlib.util.spec_from_file_location(name,DRAFT/(name+'.py'))
            result=importlib.util.module_from_spec(spec);spec.loader.exec_module(result);return result
        generated=cls.work/'web-joint-http.generated.h';generated.unlink()
        cls.extension_route_pins=module('extract-web-uninstall-http').extract(
            cls.webd,generated,cls.sessions,extension=True)
        cls.extension_action_pins=module('extract-web-extension-action').extract(
            cls.webd.with_name('app-extension-api.h'),cls.webd,cls.work/'extension-action.generated.h')
        cls.extension_command=cls.http_command+['-DLX06_RECOGNITION_EXTENSION_HTTP_FIXTURE',
            '-I'+str(cls.webd.parent),'-I'+str(cls.webd.parent.parent/'robust')]
        result=subprocess.run([*cls.extension_command,'-shared','-fPIC','-Wl,-z,defs',
            '-o',str(cls.work/'extension-http.so')],capture_output=True,text=True)
        if result.returncode:raise AssertionError(result.stderr)
        cls.http_lib=C.CDLL(str(cls.work/'extension-http.so'))
        cls.http_lib.jh_begin.argtypes=[C.c_char_p,HttpService]
        cls.http_lib.ea_configure.argtypes=[C.c_int,C.c_char_p]
        cls.http_lib.ea_flags.argtypes=[C.c_int]*3
        cls.http_lib.ea_value.argtypes=[C.c_int]
        for name,types in {'jh_attach':[C.c_int]*2,'jh_config':[C.c_int]*3,'jh_value':[C.c_int],
                           'jh_cancel':[C.c_int],'jh_gate':[],'jh_receive':[],'jh_end':[], 'ea_end':[]}.items():
            getattr(cls.http_lib,name).argtypes=types
        cls.extension_runners=[];cls.extension_outputs=[]
        command=[str(DRAFT/'test-recognition-extension-http-runner.c') if p==str(DRAFT/'test-recognition-joint-http.c') else p
                 for p in cls.extension_command]
        for name,flags in (('extension-runner',[]),('extension-sanitized',
                ['-O1','-g','-fsanitize=address,undefined','-fno-omit-frame-pointer','-fno-pie','-no-pie'])):
            target=cls.work/name
            result=subprocess.run([*command,*flags,'-o',str(target)],capture_output=True,text=True)
            if result.returncode:raise AssertionError(result.stderr)
            cls.extension_runners.append(target)
        if os.environ.get('LX06_EXTENSION_HTTP_REPORT'):
            def report():
                artifacts=('extension-action.generated.h','web-joint-http.generated.h',
                    'web-response.generated.h','web-connections.generated.h','extension-http.so',
                    'extension-runner','extension-sanitized','recognition-readback.so')
                Path(os.environ['LX06_EXTENSION_HTTP_REPORT']).write_text(json.dumps(dict(
                    input_before_sha256=cls.extension_before,
                    input_after_sha256={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in cls.extension_inputs},
                    original_action_sha256=cls.extension_action_pins,original_route_sha256=cls.extension_route_pins,
                    original_unbind_sha256=cls.pins,
                    build_sha256={n:hashlib.sha256((cls.work/n).read_bytes()).hexdigest() for n in artifacts},
                    actually_executed_runners=cls.extension_outputs),indent=2)+'\n')
            cls.addClassCleanup(report)

    def setUp(self):
        prior.prior.prior.RecognitionReadback.setUp(self)
        self.schema=dict(version=1,title='Fixture only',fields=[dict(name='edit',label='Fixture form',type='textarea')],
            actions=[dict(id='fixture_save',label='Fixture save',fields=['edit']),
                     dict(id='fixture_other',label='Unavailable action',fields=['edit'])])
        self.schema_bytes=self.script.read_bytes()+b'# LX06-EXTENSION-BEGIN\n# '+json.dumps(self.schema).encode()+b'\n# LX06-EXTENSION-END\n'
        # Declaration must be in the leading comment block, before executable content.
        self.schema_bytes=self.schema_bytes.replace(b'exit 2\n',b'')+b'exit 2\n'
        self.script.write_bytes(self.schema_bytes)
        self.session=JointRecognitionTransaction(self.library,self.persistent,self.uploads,self.metadata,
            'target.sh',wake=self.wake,locks=self.locks,fixture_only=True)
        self.addCleanup(self.session.close)
        self.h=self.http_lib
        self.service=ExtensionRecognitionHttpService(self.session,self.audit,
            lambda:self.h.jh_gate()==0,fixture_only=True)
        self.addCleanup(self.service.dispose);self.addCleanup(self.h.ea_end);self.addCleanup(self.h.jh_end)
        self.cookie=b'webd=fixture-editor-one'
        self.sessions.write_text('fixture-editor-one\nfixture-editor-two\n');self.sessions.chmod(0o600)
        self.assertEqual(self.h.jh_begin(self.cookie,self.service.callback),0)
        with self.script.open('rb') as f:self.assertEqual(self.h.ea_configure(f.fileno(),b'target.sh'),0)
        self.h.jh_config(0,0,0)

    def wire(self,body=b'{}',cookie=True):
        header=b'' if cookie is None else b'Cookie: '+(self.cookie if cookie is True else cookie)+b'\r\n'
        return (b'POST /api/apps/extension/action HTTP/1.1\r\nHost: fixture.invalid\r\n'
                b'Content-Type: application/json\r\nOrigin: http://fixture.invalid\r\n'+header+
                b'Content-Length: '+str(len(body)).encode()+b'\r\n\r\n'+body)

    def envelope(self,loaded,changes=None,**kwargs):
        return dict(name='target.sh',action='fixture_save',values=dict(edit=json.dumps(
            dict(revision=loaded['revision'],changes=changes or {},**kwargs),ensure_ascii=False)))

    def test_original_route_schema_and_joint_save_preserve_unknown_values(self):
        self.policy(name='target.sh',policy={},opaque='fixture_private')
        loaded=self.load()
        status,result,wire=self.attempt(2,self.envelope(loaded,{'official.mode':'off'}))
        self.assertEqual((status,result['rc']),(200,0));self.assertEqual(self.binding.read_bytes(),b'')
        self.assertEqual(json.loads(self.record.read_bytes())['opaque'],'fixture_private')
        self.assertEqual([self.h.ea_value(i) for i in range(3)],[1,1,0])
        self.assertNotIn(b'fixture_private',wire);self.assertEqual(self.lib.rec_test_calls(),0)

    def test_partial_commit_and_explicit_readback_adoption_never_replay(self):
        loaded=self.load();payload=self.envelope(loaded,{'official.mode':'off'})
        self.lib.ru_io_config(os.fsencode(self.wake),1)
        self.assertEqual(self.attempt(2,payload)[:2],(200,dict(fixture_only=True,rc=2)))
        self.lib.ru_io_config(os.fsencode(self.wake),0);before=self.visible()
        self.assertEqual(self.attempt(2,payload)[0],503);self.assertEqual(self.visible(),before)
        status,observed,_=self.attempt(3);self.assertEqual(status,200)
        self.assertEqual(observed['observation']['unbind_required'],1);self.assertEqual(self.visible(),before)
        self.assertEqual(self.attempt(4,dict(revision=observed['view']['revision']))[0],200)
        self.assertEqual(self.attempt(2,self.envelope(observed['view']))[1]['rc'],0)
        self.assertEqual(self.binding.read_bytes(),b'')

    def test_durability_uncertain_status_is_not_extension_running_success(self):
        loaded=self.load();self.lib.ru_io_config(os.fsencode(self.wake),2)
        status,result,wire=self.attempt(2,self.envelope(loaded,{'official.mode':'off'}))
        self.assertEqual((status,result),(200,dict(fixture_only=True,rc=1)))
        self.assertNotIn(b'running',wire);self.assertNotIn(b'success',wire)
        self.assertEqual(self.h.ea_value(2),0)

    def test_original_same_origin_method_and_route_boundaries(self):
        loaded=self.load();body=json.dumps(self.envelope(loaded)).encode();before=self.visible()
        cases=((b'Origin: http://fixture.invalid',b'Origin: http://other.invalid',403),
               (b'Content-Type: application/json',b'Content-Type: text/plain',403),
               (b'Origin: http://fixture.invalid',b'Sec-Fetch-Site: cross-site',403),
               (b'POST /api/apps/extension/action',b'GET /api/apps/extension/action',404),
               (b'/api/apps/extension/action',b'/api/unknown',404))
        for old,new,status in cases:
            with self.subTest(status=status,new=new):
                client=self.attach(2);client.sendall(self.wire(body).replace(old,new));self.h.jh_receive()
                response=self.receive_response(client)
                self.assertEqual(int(response.split(b' ')[1]),status)
        self.assertEqual(self.h.ea_value(0),0);self.assertEqual(self.visible(),before)

    def test_original_request_rejects_missing_extra_duplicate_nonstring_or_wrong_action_fields(self):
        loaded=self.load();valid=self.envelope(loaded);before=self.visible()
        cases=[dict(valid,action='undeclared'),dict(valid,name='../target.sh'),dict(valid,values={}),
               dict(valid,values={'edit':False}),dict(valid,values={'edit':valid['values']['edit'],'extra':'x'}),
               dict(valid,extra=True)]
        for payload in cases:self.assertEqual(self.attempt(2,payload)[0],400)
        raw=json.dumps(valid).replace('"values": {','"values": {"edit":"x",',1).encode()
        self.assertEqual(self.attempt(2,raw=raw)[0],400)
        self.assertEqual(self.h.ea_value(0),0);self.assertEqual(self.visible(),before)

    def test_declared_other_action_is_denied_without_legacy_backend(self):
        loaded=self.load();payload=self.envelope(loaded);payload['action']='fixture_other'
        before=self.visible();self.assertEqual(self.attempt(2,payload)[0],403)
        self.assertEqual(self.h.ea_value(0),0);self.assertEqual(self.h.ea_value(2),0)
        self.assertEqual(self.visible(),before)

    def test_global_disabled_deployment_busy_and_extension_running_preserve_editor(self):
        loaded=self.load();payload=self.envelope(loaded,{'official.mode':'off'});before=self.visible()
        for flags,code in (((0,0,0),403),((1,1,0),409),((1,0,1),409),((1,0,-1),409)):
            self.h.ea_flags(*flags);self.assertEqual(self.attempt(2,payload)[0],code)
            self.assertEqual(self.visible(),before)
        self.h.ea_flags(1,0,0);self.assertEqual(self.attempt(2,payload)[1]['rc'],0)

    def test_wrong_login_and_fragmented_revocation_never_reach_schema(self):
        loaded=self.load();payload=self.envelope(loaded);before=self.visible()
        for cookie in (None,b'webd=missing',b'webd=fixture-editor-two'):
            self.assertEqual(self.attempt(2,payload,cookie=cookie)[0],401)
        client=self.attach(2);wire=self.wire(json.dumps(payload).encode())
        client.sendall(wire[:-1]);self.h.jh_receive();self.assertEqual(self.h.jh_value(4),0)
        self.sessions.write_text('fixture-editor-two\n');client.sendall(wire[-1:]);self.h.jh_receive()
        self.assertIn(b'401',self.receive_response(client).split(b'\r\n')[0])
        self.assertEqual(self.h.ea_value(1),0);self.assertEqual(self.visible(),before)

    def test_duplicate_inner_json_and_stale_handle_refuse_without_repair(self):
        loaded=self.load();payload=self.envelope(loaded);before=self.visible()
        payload['values']['edit']='{"revision":"x","revision":"y","changes":{}}'
        self.assertEqual(self.attempt(2,payload)[0],503);self.assertEqual(self.visible(),before)
        payload=self.envelope(loaded);payload['values']['edit']=payload['values']['edit'].replace(loaded['revision'],'invalid')
        self.assertEqual(self.attempt(2,payload)[0],503);self.assertEqual(self.visible(),before)
        self.assertEqual(self.attempt(2,self.envelope(loaded,{'official.mode':'off'}))[1]['rc'],0)

    def test_source_changed_after_schema_validation_is_refused_by_same_native_owner(self):
        loaded=self.load();before=self.binding.read_bytes()
        original=self.service.form.write_observed
        def change_after_validation(request):
            self.script.write_bytes(self.schema_bytes+b'# changed\n');return original(request)
        self.service.form.write_observed=change_after_validation
        status,result,_=self.attempt(2,self.envelope(loaded,{'official.mode':'off'}))
        self.assertEqual(status,200);self.assertLess(result['rc'],0)
        self.assertFalse(self.record.exists());self.assertEqual(self.binding.read_bytes(),before)

    def test_lock_contention_and_locked_session_revoke_do_not_commit(self):
        loaded=self.load();payload=self.envelope(loaded,{'official.mode':'off'});before=self.visible()
        free=self.assert_free
        try:
            # receive_response normally verifies both locks are free. This
            # test itself owns one until the expected refusal is observed.
            self.assert_free=lambda:None
            with (self.store/'.lock').open('rb') as f:
                fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
                self.assertLess(self.attempt(2,payload)[1]['rc'],0)
        finally:self.assert_free=free
        self.assert_free()
        self.assertEqual(self.visible(),before)
        # Explicit observation/adoption is required after an attempted native write.
        _,observed,_=self.attempt(3);self.attempt(4,dict(revision=observed['view']['revision']))
        original=self.service.form._audit
        def revoke(candidate):
            result=original(candidate);self.sessions.write_text('fixture-editor-two\n');return result
        self.service.form._audit=revoke
        self.assertEqual(self.attempt(2,self.envelope(observed['view'],{'official.mode':'off'}))[0],503)
        self.assertEqual(self.visible(),before);self.assert_free()

    def test_postcommit_disconnect_does_not_undo_save_or_retry_callback(self):
        loaded=self.load();original=self.service.form.write_observed
        def close_after(request):
            result=original(request);self.h.jh_cancel(1);return result
        self.service.form.write_observed=close_after
        status,_,_=self.attempt(2,self.envelope(loaded,{'official.mode':'off'}))
        self.assertEqual(status,503);self.assertEqual(self.binding.read_bytes(),b'')
        self.assertEqual(self.h.ea_value(0),1);self.assertEqual(self.h.ea_value(2),0)

    def test_policy_revoked_during_locked_audit_refuses_before_save(self):
        loaded=self.load();before=self.visible();original=self.service.form._audit
        def revoke(candidate):
            result=original(candidate);self.h.ea_flags(0,0,0);return result
        self.service.form._audit=revoke
        self.assertEqual(self.attempt(2,self.envelope(loaded,{'official.mode':'off'}))[0],503)
        self.assertEqual(self.visible(),before);self.assert_free()

    def test_lost_response_preserves_commit_and_does_not_repeat_save(self):
        loaded=self.load();self.h.jh_config(errno.EPIPE,0,0)
        status,result,wire=self.attempt(2,self.envelope(loaded,{'official.mode':'off'}))
        self.assertEqual((status,result,wire),(None,None,b''))
        self.assertEqual(self.binding.read_bytes(),b'');self.assertEqual(self.h.ea_value(0),1)
        self.h.jh_config(0,0,0);before=self.visible();self.attempt(3)
        self.assertEqual(self.visible(),before);self.assertEqual(self.h.ea_value(0),1)

    def test_postcommit_policy_revoke_withholds_projection_and_preserves_commit(self):
        loaded=self.load();original=self.service.form.write_observed;outcomes=[]
        def revoke_after_commit(request):
            result=original(request);outcomes.append(result['rc']);self.h.ea_flags(0,0,0);return result
        self.service.form.write_observed=revoke_after_commit
        status,_,wire=self.attempt(2,self.envelope(loaded,{'official.mode':'off'}))
        self.assertEqual((status,outcomes,self.h.jh_value(2)),(503,[0],1))
        self.assertEqual(self.binding.read_bytes(),b'');self.assertEqual(self.h.ea_value(0),1)
        self.assertNotIn(b'revision',wire);self.assertNotIn(b'"rc":0',wire)

    def test_original_unverified_mode_env_alias_is_still_refused(self):
        changed=self.schema_bytes.replace(b'"type": "textarea"',
            b'"type": "textarea", "env": "MODEL_BARGE_ANY"')
        self.assertNotEqual(changed,self.schema_bytes);self.script.write_bytes(changed)
        loaded=self.load();before=self.visible()
        self.assertEqual(self.attempt(2,self.envelope(loaded))[0],403)
        self.assertEqual(self.h.ea_value(0),0);self.assertEqual(self.visible(),before)

    def test_nul_and_textarea_limit_are_transport_refusals_not_partial_saves(self):
        loaded=self.load();before=self.visible();raw=json.dumps(self.envelope(loaded)).encode()+b'\0{}'
        self.assertEqual(self.attempt(2,raw=raw)[0],503)
        payload=self.envelope(loaded);payload['values']['edit']='x'*2049
        self.assertEqual(self.attempt(2,payload)[0],400)
        self.assertEqual(self.h.ea_value(0),0);self.assertEqual(self.visible(),before)

    def test_actual_original_sender_eintr_shortwrite_and_retirement(self):
        loaded=self.load();self.h.jh_config(errno.EINTR,3,2)
        status,result,_=self.attempt(2,self.envelope(loaded,{'official.mode':'off'}))
        self.assertEqual((status,result['rc']),(200,0));self.assertEqual(self.h.jh_value(8),0)
        self.assertEqual(self.binding.read_bytes(),b'')

    def test_native_ordinary_and_sanitized_original_extension_transport(self):
        for target in self.extension_runners:
            env=dict(os.environ,ASAN_OPTIONS='detect_leaks=1:abort_on_error=1',UBSAN_OPTIONS='halt_on_error=1')
            result=subprocess.run([str(target)],capture_output=True,text=True,env=env,timeout=30)
            self.assertEqual(result.returncode,0,result.stderr);self.assertEqual(result.stderr,'')
            self.assertIn('extension transport rounds=20 cases=140',result.stdout)
            self.extension_outputs.append(dict(target=target.name,stdout=result.stdout,stderr=result.stderr))

    def test_extractor_refuses_source_drift_and_optin_requires_boolean(self):
        path=self.work/'extension-drift.h';path.write_bytes(self.webd.with_name('app-extension-api.h').read_bytes()+b'\n')
        spec=importlib.util.spec_from_file_location('extension_refuse',DRAFT/'extract-web-extension-action.py')
        module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
        with self.assertRaises(ValueError):module.extract(path,self.webd,self.work/'must-not-exist.h')
        self.assertFalse((self.work/'must-not-exist.h').exists())
        spec=importlib.util.spec_from_file_location('extension_route_refuse',DRAFT/'extract-web-uninstall-http.py')
        route=importlib.util.module_from_spec(spec);spec.loader.exec_module(route)
        for flags in ({'extension':1},{'extension':True,'upload':True}):
            with self.assertRaises(ValueError):route.extract(self.webd,self.work/'invalid-route.h',self.sessions,**flags)
        command=[p for p in self.extension_command if p!='-DLX06_RECOGNITION_EXTENSION_HTTP_FIXTURE']
        result=subprocess.run([*command,'-shared','-fPIC','-o',str(self.work/'missing-optin.so')],capture_output=True,text=True)
        # Without the opt-in, the new seam is absent; the ordinary HTTP fixture
        # still builds and cannot expose ea_configure or action dispatch.
        self.assertEqual(result.returncode,0,result.stderr)
        lib=C.CDLL(str(self.work/'missing-optin.so'))
        with self.assertRaises(AttributeError):getattr(lib,'ea_configure')


if __name__=='__main__':unittest.main()

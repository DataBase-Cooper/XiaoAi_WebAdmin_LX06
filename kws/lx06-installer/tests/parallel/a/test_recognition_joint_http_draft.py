"""Original HTTP/session/sender -> joint native save/readback, socketpair only."""
import ctypes as C
import errno
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import socket
import selectors
import shutil
import subprocess
import time
import unittest

import test_recognition_joint_form_draft as prior
from recognition_joint_http_service_draft import JointRecognitionHttpService, HttpService
from recognition_joint_service_draft import JointRecognitionTransaction

DRAFT = prior.prior.DRAFT


class RecognitionJointHttp(unittest.TestCase):
    for _name in ('build', 'run_patch', 'peer', 'policy', 'audit', 'meta_write', 'new_session',
                  'assert_free', 'visible'):
        locals()[_name] = prior.RecognitionJointForm.__dict__[_name]

    @classmethod
    def setUpClass(cls):
        prior.RecognitionJointForm.setUpClass.__func__(cls)
        cls.http_pins = {}
        for name, destination in (('extract-web-connections', 'web-connections.generated.h'),
                                  ('extract-web-response', 'web-response.generated.h'),
                                  ('extract-web-uninstall-http', 'web-joint-http.generated.h')):
            spec = importlib.util.spec_from_file_location(name, DRAFT/(name+'.py'))
            module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
            args = [cls.webd, cls.work/destination]
            if name.endswith('http'):
                cls.sessions = cls.work/'http-sessions'; args.append(cls.sessions)
            cls.http_pins[name] = module.extract(*args)
        cls.http_command = ['gcc', '-std=c11', '-D_GNU_SOURCE', '-Wall', '-Wextra', '-Werror',
            '-Wno-unused-function', '-Wno-unused-variable', '-DLX06_SETTINGS_DRAFT_FIXTURE',
            '-DLX06_RECOGNITION_JOINT_HTTP_FIXTURE', '-I'+str(cls.work), '-I'+str(DRAFT),
            str(DRAFT/'test-recognition-joint-http.c'), str(DRAFT/'ctl-request.c')]
        result = subprocess.run([*cls.http_command, '-shared', '-fPIC', '-Wl,-z,defs',
                                 '-o', str(cls.work/'joint-http.so')],capture_output=True,text=True)
        if result.returncode: raise AssertionError(result.stderr)
        cls.http_lib = C.CDLL(str(cls.work/'joint-http.so'))
        cls.http_runners=[];cls.http_outputs=[]
        for name,extra in (('joint-http-runner',[]),('joint-http-sanitized',
                ['-O1','-g','-fsanitize=address,undefined','-fno-omit-frame-pointer','-fno-pie','-no-pie'])):
            target=cls.work/name
            result=subprocess.run([*cls.http_command,'-DJOINT_HTTP_RUNNER',*extra,'-o',str(target)],
                                  capture_output=True,text=True)
            if result.returncode: raise AssertionError(result.stderr)
            cls.http_runners.append(target)
        cls.http_lib.jh_begin.argtypes = [C.c_char_p, HttpService]
        for name, types in {'jh_attach':[C.c_int]*2, 'jh_config':[C.c_int]*3,
                            'jh_value':[C.c_int], 'jh_cancel':[C.c_int], 'jh_gate':[],
                            'jh_receive':[], 'jh_close':[], 'jh_end':[]}.items():
            getattr(cls.http_lib,name).argtypes = types
        if os.environ.get('LX06_JOINT_HTTP_REPORT'):
            def report():
                names=('web-joint-http.generated.h','web-connections.generated.h','web-response.generated.h',
                       'joint-http.so','joint-http-runner','joint-http-sanitized','recognition-readback.so')
                Path(os.environ['LX06_JOINT_HTTP_REPORT']).write_text(json.dumps(dict(
                    extracted_http_sha256=cls.http_pins,extracted_unbind_sha256=cls.pins,
                    extracted_wake_readers_sha256=cls.reader_pins,
                    build_sha256={n:hashlib.sha256((cls.work/n).read_bytes()).hexdigest() for n in names},
                    actually_executed_runners=cls.http_outputs),indent=2)+'\n')
            cls.addClassCleanup(report)

    def setUp(self):
        prior.prior.RecognitionReadback.setUp(self)
        self.session = JointRecognitionTransaction(self.library,self.persistent,self.uploads,self.metadata,
            'target.sh',wake=self.wake,locks=self.locks,fixture_only=True)
        self.addCleanup(self.session.close)
        self.h = self.http_lib
        self.service = JointRecognitionHttpService(self.session,self.audit,
            lambda:self.h.jh_gate()==0,fixture_only=True)
        self.addCleanup(self.service.dispose)
        self.addCleanup(self.h.jh_end)
        self.cookie = b'webd=fixture-editor-one'
        self.sessions.write_text('fixture-editor-one\nfixture-editor-two\n'); self.sessions.chmod(0o600)
        self.assertEqual(self.h.jh_begin(self.cookie,self.service.callback),0)
        self.h.jh_config(0,0,0)

    def wire(self, body=b'{}', cookie=True):
        header = b'' if cookie is None else b'Cookie: '+(self.cookie if cookie is True else cookie)+b'\r\n'
        return b'POST /fixture-only HTTP/1.1\r\n'+header+b'Content-Length: '+str(len(body)).encode()+b'\r\n\r\n'+body

    def attach(self, operation):
        server, client = socket.socketpair(); client.settimeout(4)
        fd = server.detach(); identity = os.fstat(fd)
        def cleanup():
            try:
                current = os.fstat(fd)
                if (current.st_dev,current.st_ino)==(identity.st_dev,identity.st_ino): os.close(fd)
            except OSError: pass
        self.addCleanup(cleanup); self.addCleanup(client.close)
        self.fd_cleanup=cleanup
        self.assertEqual(self.h.jh_attach(fd,operation),0)
        return client

    def receive_response(self, client):
        # Original conn_reset deliberately leaves its old fd to the host.
        # Close only this captured socket identity after deferred reset returns.
        if self.h.jh_value(10)<0: self.fd_cleanup()
        received = bytearray()
        while True:
            part = client.recv(65536)
            if not part: break
            received += part
        self.assertEqual([self.h.jh_value(k) for k in (8,10,11,12,13)],[0,-1,0,0,0])
        self.assert_free()
        return bytes(received)

    def attempt(self, operation, payload=None, *, raw=None, cookie=True):
        if raw is None: raw=json.dumps(payload or {},ensure_ascii=False).encode()
        client=self.attach(operation);client.sendall(self.wire(raw,cookie))
        while self.h.jh_value(10)>=0 and self.h.jh_value(4)==0:
            self.h.jh_receive()
        data=self.receive_response(client)
        if b'\r\n\r\n' not in data: return None,None,data
        head,body=data.split(b'\r\n\r\n',1)
        try: result=json.loads(body)
        except (ValueError,UnicodeError): result=None
        return int(head.split(b' ')[1]),result,data

    def load(self):
        status,result,_=self.attempt(0);self.assertEqual(status,200);return result

    def save_request(self, loaded, **changes):
        return dict(revision=loaded['revision'],changes=changes)

    def test_complete_socket_save_partial_readback_adopt_and_distinct_edit(self):
        loaded=self.load();request=self.save_request(loaded,**{'official.mode':'off'})
        before=self.visible();status,result,_=self.attempt(1,request)
        self.assertEqual((status,result['saveable']),(200,True));self.assertEqual(self.visible(),before)
        self.lib.ru_io_config(os.fsencode(self.wake),1)
        self.assertEqual(self.attempt(2,request)[:2],(200,dict(fixture_only=True,rc=2)))
        self.lib.ru_io_config(os.fsencode(self.wake),0);before=self.visible()
        status,observed,wire=self.attempt(3)
        self.assertEqual((status,observed['observation']['unbind_required']),(200,1))
        self.assertEqual(self.visible(),before);self.assertNotIn(b'target.sh',wire)
        self.assertEqual(self.attempt(2,request)[0],503)
        self.assertEqual(self.attempt(4,dict(revision=observed['view']['revision']))[0],200)
        self.assertEqual(self.visible(),before)
        self.assertEqual(self.attempt(2,self.save_request(observed['view'],**{'local.mode':'off'}))[1]['rc'],0)
        self.assertEqual(self.binding.read_bytes(),b'');self.assertEqual(self.lib.rec_test_calls(),0)

    def test_unauthorized_and_other_valid_login_cannot_borrow_editor(self):
        before=self.visible()
        for cookie in (None,b'webd=missing',b'webd=fixture-editor-two'):
            status,_,_=self.attempt(0,raw=b'not-json',cookie=cookie)
            self.assertEqual(status,401);self.assertEqual(self.h.jh_value(0),0)
        self.assertEqual(self.visible(),before);self.assertEqual(self.lib.rec_test_calls(),0)
        self.assertEqual(self.load()['effective']['official'],'regex')

    def test_fragmented_request_authenticates_after_complete_body(self):
        client=self.attach(0);wire=self.wire()
        for part in (wire[:7],wire[7:-1]):
            client.sendall(part);self.h.jh_receive();self.assertEqual(self.h.jh_value(4),0)
        self.sessions.write_text('fixture-editor-two\n')
        client.sendall(wire[-1:]);self.h.jh_receive()
        data=self.receive_response(client);self.assertIn(b'401',data.split(b'\r\n')[0])
        self.assertEqual(self.h.jh_value(0),0)

    def test_bad_json_duplicate_keys_and_nonfinite_refuse_before_native_write(self):
        self.load();before=self.visible()
        for raw in (b'{',b'[]',b'{"revision":NaN}',b'{"a":1,"a":2}',b'{"x":"\xff"}',b'{}\0'):
            self.assertEqual(self.attempt(2,raw=raw)[0],503)
            self.assertEqual(self.visible(),before)

    def test_http_length_rejection_never_enters_service(self):
        client=self.attach(0)
        client.sendall(b'POST /fixture HTTP/1.1\r\nContent-Length: 0\r\nContent-Length: 0\r\n\r\n')
        self.h.jh_receive();wire=self.receive_response(client)
        self.assertIn(b'400',wire.split(b'\r\n')[0]);self.assertEqual(self.h.jh_value(4),0)

    def test_lost_save_response_does_not_replay_or_prove_earlier_request(self):
        loaded=self.load();request=self.save_request(loaded,**{'official.mode':'off'})
        self.h.jh_config(errno.EPIPE,0,0);self.attempt(2,request)
        self.assertEqual(self.h.jh_value(1),0);self.assertEqual(self.h.jh_value(3),1)
        self.h.jh_config(0,0,0)
        self.assertEqual(self.attempt(2,request)[0],503)
        self.policy({},name='target.sh',opaque='later-edit');before=self.visible()
        status,result,wire=self.attempt(3)
        self.assertEqual((status,result['view']['effective']['official']),(200,'regex'))
        self.assertNotIn(b'later-edit',wire);self.assertEqual(self.visible(),before)

    def test_partial_sender_and_eintr_keep_one_response_and_original_result(self):
        loaded=self.load();self.h.jh_config(errno.EINTR,3,1)
        status,result,wire=self.attempt(2,self.save_request(loaded,**{'official.mode':'off'}))
        self.assertEqual((status,result['rc']),(200,0));self.assertEqual(wire.count(b'HTTP/1.1'),1)
        self.assertGreater(self.h.jh_value(5),10);self.assertEqual(self.h.jh_value(7),1)
        self.assertEqual(self.binding.read_bytes(),b'')

    def test_response_retirement_defers_body_and_fd_until_sender_returns(self):
        for retire in (1,2):
            self.h.jh_config(0,7,retire)
            status,result,_=self.attempt(3)
            self.assertEqual(status,200);self.assertIn('observation',result)
            self.assertEqual(self.h.jh_value(8),0)

    def test_disclosure_revoked_after_commit_keeps_result_without_projection(self):
        loaded=self.load();original=self.service.callback
        @HttpService
        def consume(*args):
            rc=original(*args);self.sessions.write_text('fixture-editor-two\n');return rc
        self.assertEqual(self.h.jh_begin(self.cookie,consume),0)
        status,result,wire=self.attempt(2,self.save_request(loaded,**{'official.mode':'off'}))
        self.assertEqual((status,result),(503,dict(fixture_result_unavailable=True)))
        self.assertEqual([self.h.jh_value(k) for k in (0,1,2)],[1,0,1])
        self.assertEqual(self.binding.read_bytes(),b'');self.assertNotIn(b'revision',wire)

    def test_revocation_under_native_audit_refuses_before_save(self):
        loaded=self.load();before=self.visible()
        def revoke(raw): self.sessions.write_text('fixture-editor-two\n');return self.audit(raw)
        self.service.form._audit=revoke
        self.assertEqual(self.attempt(2,self.save_request(loaded,**{'official.mode':'off'}))[0],503)
        self.assertEqual(self.visible(),before);self.assertEqual(self.h.jh_value(2),1)

    def test_lost_adoption_response_requires_explicit_new_read(self):
        loaded=self.load();_,read,_=self.attempt(3);before=self.visible()
        self.h.jh_config(errno.EPIPE,0,0)
        self.attempt(4,dict(revision=read['view']['revision']))
        self.h.jh_config(0,0,0)
        self.assertEqual(self.attempt(4,dict(revision=read['view']['revision']))[0],503)
        self.assertEqual(self.attempt(2,self.save_request(loaded,**{'local.mode':'off'}))[0],503)
        self.assertEqual(self.visible(),before);self.assertEqual(self.attempt(3)[0],200)

    def test_half_close_allows_response_and_40_reads_keep_fd_count(self):
        # One retained pending snapshot has its own bounded native descriptors.
        self.attempt(3)
        baseline=len(os.listdir('/proc/self/fd'))
        for _ in range(40):
            client=self.attach(3);client.sendall(self.wire());client.shutdown(socket.SHUT_WR)
            self.h.jh_receive();wire=self.receive_response(client);client.close()
            self.assertIn(b'200',wire.split(b'\r\n')[0])
        self.assertEqual(len(os.listdir('/proc/self/fd')),baseline)
        self.assertEqual(self.lib.rec_test_calls(),0)

    def test_actual_new_transport_plain_and_sanitizer_drivers(self):
        for target in self.http_runners:
            result=subprocess.run([str(target)],capture_output=True,text=True,timeout=30,
                env=dict(os.environ,ASAN_OPTIONS='detect_leaks=1:halt_on_error=1',UBSAN_OPTIONS='halt_on_error=1'))
            self.assertEqual(result.returncode,0,result.stdout+result.stderr);self.assertEqual(result.stderr,'')
            self.assertIn('rounds=20 cases=140',result.stdout)
            self.http_outputs.append(dict(name=target.name,stdout=result.stdout,stderr=result.stderr,exit_code=result.returncode))

    def test_body_over_budget_and_latched_deadline_cannot_call_service(self):
        before=self.visible()
        self.assertEqual(self.attempt(2,raw=b' '*8193)[0],503)
        self.assertEqual(self.h.jh_value(0),0);self.assertEqual(self.visible(),before)
        self.h.jh_cancel(3)
        self.assertEqual(self.attempt(3)[0],503);self.assertEqual(self.h.jh_value(0),0)

    def test_fixture_opt_in_required_for_transport_and_service(self):
        from settings_draft import Invalid
        with self.assertRaises(Invalid): JointRecognitionHttpService(self.session,self.audit,lambda:True)
        command=[part for part in self.http_command if part!='-DLX06_RECOGNITION_JOINT_HTTP_FIXTURE']
        result=subprocess.run([*command,'-shared','-fPIC','-o',str(self.work/'guard-refused.so')],capture_output=True,text=True)
        self.assertNotEqual(result.returncode,0);self.assertIn('joint HTTP is fixture-only',result.stderr)

    def test_sync_uncertain_receipt_is_preserved_and_readback_does_not_claim_success(self):
        loaded=self.load();self.lib.ru_io_config(os.fsencode(self.wake),2)
        status,result,_=self.attempt(2,self.save_request(loaded,**{'official.mode':'off'}))
        self.assertEqual((status,result),(200,dict(fixture_only=True,rc=1)))
        self.lib.ru_io_config(os.fsencode(self.wake),0);before=self.visible()
        status,result,wire=self.attempt(3)
        self.assertEqual((status,result['observation']['unbind_required']),(200,0))
        self.assertEqual(self.visible(),before);self.assertNotIn(b'durability',wire);self.assertNotIn(b'success',wire)

    def test_post_rename_foreign_empty_binding_is_uncertain_through_actual_http(self):
        loaded=self.load();self.lib.ru_io_config(os.fsencode(self.wake),5)
        status,result,_=self.attempt(2,self.save_request(loaded,**{'official.mode':'off'}))
        self.assertEqual((status,result),(200,dict(fixture_only=True,rc=1)))
        self.assertEqual(tuple(self.lib.ru_io_stat(i) for i in range(3)),(1,1,1))
        self.lib.ru_io_config(os.fsencode(self.wake),0);before=self.visible()
        status,result,wire=self.attempt(3)
        self.assertEqual((status,result['observation']['binding'],result['observation']['unbind_required']),(200,1,0))
        self.assertEqual(self.visible(),before)
        self.assertNotIn(b'success',wire);self.assertNotIn(b'durability',wire)
        self.assertEqual(self.lib.rec_test_calls(),0)

    def test_real_node_controller_consumes_native_http_response_bytes(self):
        node=shutil.which('node') or shutil.which('node.exe');self.assertIsNotNone(node)
        driver=Path(__file__).with_name('recognition_joint_form_integration.cjs')
        name=subprocess.check_output(['wslpath','-w',str(driver)],text=True).strip() if node.endswith('.exe') else str(driver)
        process=subprocess.Popen([node,name],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,
                                 text=True,encoding='utf-8')
        self.addCleanup(lambda:process.kill() if process.poll() is None else None)
        selector=selectors.DefaultSelector();self.addCleanup(selector.close)
        selector.register(process.stdout,selectors.EVENT_READ);done=None;counts={};deadline=time.monotonic()+35
        while time.monotonic()<deadline:
            self.assertTrue(selector.select(max(0,deadline-time.monotonic())),'Node HTTP RPC timeout')
            line=process.stdout.readline()
            if not line: break
            request=json.loads(line)
            if request.get('done'): done=request;break
            kind,payload=request['kind'],request.get('payload');counts[kind]=counts.get(kind,0)+1
            if kind=='fault':
                self.lib.ru_io_config(os.fsencode(self.wake),payload);response=dict(ok=True,result=True)
            else:
                operation={'load':0,'review':1,'write':2,'readback':3,'adopt':4}[kind]
                status,result,_=self.attempt(operation,payload)
                response=dict(ok=status==200,**(dict(result=result) if status==200 else {}))
            process.stdin.write(json.dumps(response,ensure_ascii=False)+'\n');process.stdin.flush()
        process.stdin.close();process.wait(timeout=10)
        self.assertEqual(process.returncode,0,process.stderr.read());process.stdout.close();process.stderr.close()
        self.assertEqual(done,dict(done=True,joint_native='passed',runtime_authorized=False))
        self.assertEqual((counts['write'],counts['readback'],counts['adopt']),(2,2,2))
        self.assertEqual(self.binding.read_bytes(),b'');self.assertEqual(self.lib.rec_test_calls(),0)


if __name__=='__main__': unittest.main()

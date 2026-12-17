"""A22 original store/HTTP/Node, plus fixed B16 real TLS/caps consumer."""
import ctypes as C
import errno
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import unittest

import test_t267_flow_object as objects
from token_sync_draft import NativeTokenSession, TokenSyncFormService, TokenSyncHttpService
from settings_draft import Invalid
from token_sync_b16_draft import B16CapsProfile

ROOT,DRAFT=objects.ROOT,objects.DRAFT


def schema_script():
    names=('host','port','ca_file','spki','token','phone_allowlist','speaker_allowlist','untouched')
    fields=[dict(name=n,label=n,type='password' if n=='token' else 'text',maxBytes=128 if n=='token' else 2048)
            for n in names]
    schema=dict(version=1,title='Sample connection',fields=fields,
                actions=[dict(id='save',label='Save',fields=list(names))])
    return '#!/bin/sh\n# LX06-EXTENSION-BEGIN\n'+''.join('# '+line+'\n' for line in json.dumps(schema,indent=2).splitlines())+'# LX06-EXTENSION-END\nexit 2\n'


def initial():
    return dict(host='127.0.0.1',port='18765',ca_file='/fixture/ca.pem',spki='a'*64,
                token='A'*32,phone_allowlist='sample.speaker',speaker_allowlist='sample.phone',untouched='keep')


class ProfileStub:
    """br_profile_dial -> BR_DISC_CAPS shape only, no TLS/readiness claim."""
    def __init__(self):self.calls=[];self.status='caps_ready';self.code=None;self.old=False
    def caps_request(self,config,request_id,current):
        if not current():raise Invalid('cancelled')
        self.calls.append({name:getattr(config,name) for name,_ in config._fields_})
        return dict(request_id='stale' if self.old else request_id,status=self.status,code=self.code)


class TokenSync(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp=tempfile.TemporaryDirectory(prefix='lx06-t267-token-');cls.addClassCleanup(cls.temp.cleanup)
        cls.work=Path(cls.temp.name)
        cls.library=cls.work/'token.so'
        cls.command=['gcc','-std=c11','-Wall','-Wextra','-Werror','-Wno-unused-function',
            '-DLX06_SETTINGS_DRAFT_FIXTURE','-DLX06_TOKEN_SYNC_FIXTURE','-shared','-fPIC',
            '-I'+str(ROOT/'kws/lx06-installer/runtime/model-adapter'),
            '-I'+str(ROOT/'kws/lx06-installer/runtime/common'),'-I'+str(DRAFT),
            str(DRAFT/'test-token-sync.c'),str(DRAFT/'ctl-config.c'),'-Wl,--wrap=fsync','-o',str(cls.library)]
        result=subprocess.run(cls.command,capture_output=True,text=True,timeout=90)
        if result.returncode:raise AssertionError(result.stderr)
        cls.commands=[cls.command]
        for name,extra in [('token-native',[]),('token-asan',['-O1','-g','-fsanitize=address,undefined','-fno-omit-frame-pointer','-fno-pie','-no-pie'])]:
            command=[a for a in cls.command[:-2] if a not in ('-shared','-fPIC')]
            command.extend(['-DTS_NATIVE_RUNNER',*extra,'-o',str(cls.work/name)])
            result=subprocess.run(command,capture_output=True,text=True,timeout=90)
            if result.returncode:raise AssertionError(result.stderr)
            cls.commands.append(command)
        web=ROOT/'kws/lx06-installer/hooks/webd/webd.c';cls.sessions=cls.work/'sessions'
        cls.http_pins={}
        for name,out in [('extract-web-connections','web-connections.generated.h'),
                         ('extract-web-response','web-response.generated.h'),
                         ('extract-web-uninstall-http','web-joint-http.generated.h')]:
            spec=importlib.util.spec_from_file_location(name,DRAFT/(name+'.py'));mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
            cls.http_pins[name]=mod.extract(web,cls.work/out,*([cls.sessions] if name.endswith('http') else []))
        command=['gcc','-std=c11','-D_GNU_SOURCE','-Wall','-Wextra','-Werror','-Wno-unused-function','-Wno-unused-variable',
                 '-DLX06_SETTINGS_DRAFT_FIXTURE','-DLX06_RECOGNITION_JOINT_HTTP_FIXTURE',
                 '-I'+str(cls.work),'-I'+str(DRAFT),'-shared','-fPIC',str(DRAFT/'test-recognition-joint-http.c'),
                 str(DRAFT/'ctl-request.c'),'-o',str(cls.work/'http.so')]
        result=subprocess.run(command,capture_output=True,text=True,timeout=90)
        if result.returncode:raise AssertionError(result.stderr)
        cls.commands.append(command)
        cls.native_runs=[]

    @classmethod
    def tearDownClass(cls):objects.emit_report(cls,'A22-save')

    def setUp(self):
        self.case=tempfile.TemporaryDirectory(prefix='case-',dir=self.work);self.addCleanup(self.case.cleanup)
        self.root=Path(self.case.name);self.scripts=self.root/'scripts';self.store=self.root/'settings'
        self.scripts.mkdir(mode=0o755);self.store.mkdir(mode=0o700)
        self.script=self.scripts/'sample.sh';self.script.write_text(schema_script());self.script.chmod(0o600)
        self.record=self.store/'sample.sh.json';self.record.write_text(json.dumps(initial()));self.record.chmod(0o600)
        self.sfd=os.open(self.scripts,os.O_RDONLY|os.O_DIRECTORY);self.dfd=os.open(self.store,os.O_RDONLY|os.O_DIRECTORY)
        self.addCleanup(os.close,self.sfd);self.addCleanup(os.close,self.dfd)
        self.session=NativeTokenSession(self.library,self.sfd,self.dfd,'sample.sh',
            fields=('host','ca_file','token','spki','phone_allowlist','speaker_allowlist','port'))
        self.profile=ProfileStub();self.current=True
        self.service=TokenSyncFormService(self.session,self.profile,fixture_only=True,gate=lambda:self.current)
        self.addCleanup(self.service.dispose);self.session.lib.ts_test_fault(0)

    def save(self,values):
        view=self.service.load() if not self.service._initialized else self.readback()
        review=self.service.review(dict(revision=view['revision'],values=values))
        return self.service.write_observed({'approval':review['approval']})

    def readback(self):
        view=self.service.readback()['view'];self.service.adopt_readback({'revision':view['revision']});return view

    def test_explicit_save_only_profile_receives_whole_saved_connection(self):
        view=self.service.load();self.assertEqual(self.profile.calls,[])
        review=self.service.review({'revision':view['revision'],'values':dict(token='B'*32,host='127.0.0.2',port='19999',
           ca_file='/fixture/new-ca.pem',spki='b'*64,phone_allowlist='new.speaker',speaker_allowlist='new.phone')})
        self.assertEqual(self.profile.calls,[])
        result=self.service.write_observed({'approval':review['approval']})
        self.assertEqual((result['saved'],result['sync']),('committed','caps_ready'))
        self.assertEqual(len(self.profile.calls),1);profile=self.profile.calls[0]
        self.assertEqual((profile['host'],profile['port'],profile['token']),(b'127.0.0.2',19999,b'B'*32))
        self.assertEqual((profile['ca_file'],profile['spki']),(b'/fixture/new-ca.pem',b'b'*64))
        self.assertEqual((profile['phone_allowlist'],profile['speaker_allowlist']),(b'new.speaker',b'new.phone'))
        self.assertEqual(json.loads(self.record.read_text())['untouched'],'keep')
        self.assertNotIn('token',json.dumps(result));self.readback();self.assertEqual(len(self.profile.calls),1)
        with self.assertRaises(Invalid):self.service.write_observed({'approval':review['approval']})

    def test_empty_placeholder_keep_user_token_and_no_reupload_dial(self):
        for token in ('','@@TOKEN@@'):
            result=self.save({'token':token});self.assertEqual(result['saved'],'committed')
            self.assertEqual(self.profile.calls[-1]['token'],b'A'*32)
        count=len(self.profile.calls);self.readback();self.assertEqual(len(self.profile.calls),count)

    def test_refusal_uncertain_and_cancel_require_readback_no_probe_or_replay(self):
        before=self.record.read_bytes();self.session.lib.ts_test_fault(1)
        self.assertEqual(self.save({'token':'B'*32})['saved'],'refused')
        self.assertEqual(self.record.read_bytes(),before);self.assertEqual(self.profile.calls,[])
        self.session.lib.ts_test_fault(2)
        self.assertEqual(self.save({'token':'B'*32})['saved'],'uncertain')
        self.assertEqual(json.loads(self.record.read_text())['token'],'B'*32);self.assertEqual(self.profile.calls,[])
        self.session.lib.ts_test_fault(0)
        view=self.readback();review=self.service.review({'revision':view['revision'],'values':{'token':'C'*32}})
        self.current=False
        with self.assertRaises(Invalid):self.service.write_observed({'approval':review['approval']})
        self.current=True;self.assertEqual(self.profile.calls,[])
        with self.assertRaises(Invalid):self.service.write_observed({'approval':review['approval']})

    def test_4001_submitted_old_event_failure_feedback_separate_from_save(self):
        for status,code,old,want in [('failed',4001,False,'token_invalid'),('caps_ready',4001,False,'token_invalid'),('submitted',None,False,'pending'),
                                   ('caps_ready',None,True,'unconfirmed'),('failed',None,False,'failed')]:
            self.profile.status,self.profile.code,self.profile.old=status,code,old
            result=self.save({'token':'B'*32})
            self.assertEqual((result['saved'],result['sync']),('committed',want))

    def test_stale_record_source_and_removed_field_refuse_without_overwrite(self):
        self.service.load();self.record.write_text(json.dumps(dict(initial(),untouched='external')))
        review=self.service.review({'revision':self.service._revision,'values':{'token':'B'*32}})
        self.assertEqual(self.service.write_observed({'approval':review['approval']})['saved'],'refused')
        self.assertEqual(self.profile.calls,[])
        view=self.readback();self.script.write_text(schema_script()+'# changed\n')
        review=self.service.review({'revision':view['revision'],'values':{'token':'B'*32}})
        self.assertEqual(self.service.write_observed({'approval':review['approval']})['saved'],'refused')
        self.record.write_text(json.dumps(dict(initial(),removed='preserve')))
        self.assertEqual(self.save({'token':'C'*32})['saved'],'refused')
        self.assertEqual(json.loads(self.record.read_text())['removed'],'preserve')

    def test_native_validation_invalid_token_missing_fields_and_capacity_preserve(self):
        before=self.record.read_bytes()
        for values in ({'token':'short'},{'token':'?'*32},{'port':'0'},{'spki':'x'*64},{'unknown':'discard'}):
            self.assertEqual(self.save(values)['saved'],'refused')
            self.assertEqual(self.record.read_bytes(),before)
        self.assertEqual(self.profile.calls,[])

    def test_http_service_original_dispatch_shape_and_response_loss_no_replay(self):
        # Same original HTTP callback used by TargetRecognitionHttpService.
        self.http=TokenSyncHttpService(self.session,self.profile,lambda:self.current,fixture_only=True)
        self.addCleanup(self.http.dispose)
        def request(operation,payload,capacity=8193):
            raw=json.dumps(payload).encode();body=C.create_string_buffer(raw);out=C.create_string_buffer(capacity)
            rc=self.http.consume(operation,body,len(raw),out,capacity,None)
            return rc,json.loads(out.value) if not rc else None
        _,view=request(0,{})
        _,review=request(1,{'revision':view['revision'],'values':{'token':'B'*32}})
        rc,_=request(2,{'approval':review['approval']},capacity=2)
        self.assertEqual(rc,-1);self.assertEqual(len(self.profile.calls),1)
        self.assertEqual(request(2,{'approval':review['approval']})[0],-1)
        self.assertEqual(len(self.profile.calls),1)
        _,readback=request(3,{})
        self.assertEqual(request(4,{'revision':readback['view']['revision']})[0],0)
        self.assertEqual(len(self.profile.calls),1)

    def test_node_controller(self):
        node=shutil.which('node') or '/mnt/c/Users/developer/AppData/Local/hermes/node/node.exe'
        path=str(ROOT/'kws/lx06-installer/tests/parallel/a/test_t267_token_sync.cjs')
        if node.endswith('.exe'):
            path=subprocess.check_output(['wslpath','-w',path],text=True).strip()
        result=subprocess.run([node,path],
                              capture_output=True,text=True,timeout=30)
        self.assertEqual(result.returncode,0,result.stdout+result.stderr)
        self.assertIn('token controller: 5 cases',result.stdout)

    def http_begin(self):
        self.h=C.CDLL(str(self.work/'http.so'))
        from recognition_joint_http_service_draft import HttpService
        self.h.jh_begin.argtypes=[C.c_char_p,HttpService]
        self.h.jh_attach.argtypes=[C.c_int,C.c_int]
        self.h.jh_config.argtypes=[C.c_int,C.c_int,C.c_int]
        self.h.jh_value.argtypes=[C.c_int]
        self.sessions.write_text('fixture-token-editor\n');self.sessions.chmod(0o600)
        self.http=TokenSyncHttpService(self.session,self.profile,lambda:self.h.jh_gate()==0,fixture_only=True)
        self.addCleanup(self.http.dispose);self.addCleanup(self.h.jh_end)
        self.assertEqual(self.h.jh_begin(b'webd=fixture-token-editor',self.http.callback),0)
        self.h.jh_config(0,0,0)

    def http_request(self,operation,payload,cookie='fixture-token-editor'):
        server,client=socket.socketpair();client.settimeout(5)
        fd=os.dup(server.fileno());server.close()
        self.assertEqual(self.h.jh_attach(fd,operation),0)
        raw=json.dumps(payload).encode()
        client.sendall(b'POST /fixture HTTP/1.1\r\nCookie: webd='+cookie.encode()+b'\r\nContent-Length: '+str(len(raw)).encode()+b'\r\n\r\n'+raw)
        self.h.jh_receive();wire=bytearray()
        while True:
            chunk=client.recv(65536)
            if not chunk:break
            wire.extend(chunk)
        client.close()
        self.assertEqual([self.h.jh_value(k) for k in (8,10,11,12,13)],[0,-1,0,0,0])
        if b'200 OK' not in wire:return False,None
        return True,json.loads(wire.split(b'\r\n\r\n',1)[1])

    def test_original_native_auth_http_node_and_store_combination(self):
        self.http_begin();self.profile.status='submitted'
        node=shutil.which('node') or '/mnt/c/Users/developer/AppData/Local/hermes/node/node.exe'
        path=str(ROOT/'kws/lx06-installer/tests/parallel/a/token_sync_integration.cjs')
        if node.endswith('.exe'):path=subprocess.check_output(['wslpath','-w',path],text=True).strip()
        process=subprocess.Popen([node,path],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
        self.addCleanup(lambda:process.poll() is None and process.kill())
        completed=False
        fault='none'
        for line in process.stdout:
            message=json.loads(line)
            if message.get('done'):completed=True;break
            if 'fault' in message:
                fault=message['fault'];ok,result=True,None
            else:
                self.h.jh_config(errno.EPIPE if fault=='lost' and message['op']==2 else 0,0,0)
                ok,result=self.http_request(message['op'],message['payload'])
            process.stdin.write(json.dumps(dict(ok=ok,result=result))+'\n');process.stdin.flush()
        process.stdin.close();process.wait(timeout=10);errors=process.stderr.read()
        process.stdout.close();process.stderr.close()
        self.assertTrue(completed,errors);self.assertEqual(process.returncode,0,errors)
        self.assertEqual(len(self.profile.calls),2)
        self.assertEqual(json.loads(self.record.read_text())['token'],'C'*32)
        self.assertEqual(self.http_request(3,{},cookie='wrong-editor'),(False,None))
        self.assertEqual(len(self.profile.calls),2)

    def test_http_projection_capacity_includes_nul(self):
        http=TokenSyncHttpService(self.session,self.profile,lambda:self.current,fixture_only=True)
        self.addCleanup(http.dispose)
        body=C.create_string_buffer(b'{}');out=C.create_string_buffer(8193)
        self.assertEqual(http.consume(3,body,2,out,8193,None),0)
        size=len(out.value);guarded=C.create_string_buffer(b'X'*(size+1))
        self.assertEqual(http.consume(3,body,2,guarded,size,None),-1)
        self.assertEqual(guarded.raw[:size+1],b'X'*(size+1))

    def test_native_normal_and_sanitizer_20_lifecycles(self):
        for name in ('token-native','token-asan'):
            # Each candidate starts with the same synthetic saved values.
            self.record.write_text(json.dumps(initial()))
            result=subprocess.run([str(self.work/name),str(self.scripts),str(self.store)],capture_output=True,text=True,timeout=60,
                                  env={**os.environ,'ASAN_OPTIONS':'detect_leaks=1:halt_on_error=1'})
            self.native_runs.append(dict(command=[str(self.work/name),str(self.scripts),str(self.store)],exit_code=result.returncode,
                                         stdout=result.stdout,stderr=result.stderr))
            self.assertEqual(result.returncode,0,result.stdout+result.stderr)
            self.assertIn('20 original token save lifecycles',result.stdout)


class B16TokenSync(unittest.TestCase):
    """Actual A save -> A adapter -> original B profile/TLS/discovery.

    Frozen B inputs are exported by git show, never read from B's WIP. The
    fixture peer/cert builder is B's original test code; it is not a dial stub.
    """
    @classmethod
    def setUpClass(cls):
        TokenSync.setUpClass.__func__(cls)
        fixed=ROOT/'_input/t268-b16'
        manifest=json.loads((ROOT/'_input/t268-b16-inputs.json').read_text())
        if manifest['commit']!='ece6bc441f4dee597a1bc877c77ef3d21504a8e4':raise AssertionError('wrong B input commit')
        cls.b_inputs={}
        # Check the declared fixed-object inventory; report the narrower native
        # non-system dependency closure separately (gcc -MM below).
        for path,want in manifest['files'].items():
            actual=hashlib.sha256((fixed/path).read_bytes()).hexdigest()
            if actual!=want:raise AssertionError('B input changed: '+path)
            cls.b_inputs[path]=actual
        path=fixed/'kws/lx06-installer/tests/parallel/b/test_t267_bridge_profile.py'
        spec=importlib.util.spec_from_file_location('t268_fixed_b16',path)
        cls.peer_module=importlib.util.module_from_spec(spec);spec.loader.exec_module(cls.peer_module)
        b=cls.peer_module
        b.BridgeProfile.setUpClass();cls.addClassCleanup(b.BridgeProfile.tearDownClass)
        cls.commands.append(b.BridgeProfile.compile_command)
        sources=[b.COMMON/n for n in ('caps.c','caps_json.c','describe.c')]
        sources += [b.BRIDGE/n for n in ('wire.c','discovery.c','operation.c','session.c','profile.c')]
        sources += [b.BRIDGE/'../adapters/support/xiaozhi/ws_frame.c',DRAFT/'token-sync-b16.c']
        cls.b_library=cls.work/'token-b16.so'
        command=['gcc','-std=c11','-D_POSIX_C_SOURCE=200809L','-DLX06_TOKEN_SYNC_FIXTURE',
            '-Wall','-Wextra','-Werror','-Wno-deprecated-declarations','-O2','-shared','-fPIC',
            '-I'+str(b.BRIDGE),'-I'+str(DRAFT),*map(str,sources),'-lssl','-lcrypto','-o',str(cls.b_library)]
        result=subprocess.run(command,capture_output=True,text=True,timeout=90)
        if result.returncode:raise AssertionError(result.stderr)
        cls.commands.append(command)
        command=['gcc','-std=c11','-D_POSIX_C_SOURCE=200809L','-DLX06_TOKEN_SYNC_FIXTURE',
            '-I'+str(b.BRIDGE),'-I'+str(DRAFT),'-MM',*map(str,sources)]
        result=subprocess.run(command,capture_output=True,text=True,timeout=30)
        if result.returncode:raise AssertionError(result.stderr)
        cls.commands.append(command);cls.b_dependencies={}
        for line in result.stdout.replace('\\\n',' ').splitlines():
            for name in line.split(': ',1)[1].split():
                path=Path(name).resolve();sha=hashlib.sha256(path.read_bytes()).hexdigest()
                if path.is_relative_to(fixed):
                    relative=path.relative_to(fixed).as_posix()
                    if manifest['files'].get(relative)!=sha:raise AssertionError('unfixed B dependency: '+relative)
                    key='B@'+manifest['commit']+':'+relative
                else:
                    key='A:'+path.relative_to(ROOT).as_posix()
                cls.b_dependencies[key]=sha

    @classmethod
    def tearDownClass(cls):
        objects.emit_report(cls,'A22-save-b16')
        folder=os.environ.get('LX06_T267_REPORT_DIR')
        if folder:
            Path(folder,'A22-save-b16-dependencies.json').write_text(json.dumps(dict(
                scope='gcc -MM non-system native adapter dependencies; excludes system headers, Python and tests',
                files=cls.b_dependencies),indent=2)+'\n')
            Path(folder,'B16-fixed-inputs.json').write_text(json.dumps(dict(
                commit='ece6bc441f4dee597a1bc877c77ef3d21504a8e4',files=cls.b_inputs),indent=2)+'\n')

    def setUp(self):
        TokenSync.setUp(self);self.service.dispose()
        self.peers=[];self.claims=[];self.admissions=[];self.identity=0
        self.admitted=True;self.claim_override=None
        self.ca=self.root/'ca.pem';self.ca.write_bytes(self.peer_module.BridgeProfile.cert.read_bytes())
        self.pin=self.peer_module.BridgeProfile.pin.hex()
        self.cert=self.peer_module.BridgeProfile.cert;self.key=self.peer_module.BridgeProfile.key
        self.profile=B16CapsProfile(self.b_library,fixture_only=True,
            admit_saved=self.admit,claim_identity=self.claim)
        self.addCleanup(self.profile.dispose)
        self.service=TokenSyncFormService(self.session,self.profile,fixture_only=True,gate=lambda:self.current)
        self.addCleanup(self.service.dispose)
        self.addCleanup(self.close_peers)

    def close_peers(self):
        for peer in self.peers:peer.close()

    def admit(self,projection):
        self.admissions.append({n:hashlib.sha256(str(v).encode()).hexdigest() for n,v in projection.items()})
        # This fixture admission is not C26's real whitelist attestation.
        self.assertEqual(set(projection),{n for n,_ in self.peer_module_profile_fields()})
        with self.assertRaises(TypeError):projection['token']=b'changed'
        return self.admitted

    @staticmethod
    def peer_module_profile_fields():
        from token_sync_draft import Profile
        return Profile._fields_

    def claim(self):
        self.identity+=1
        run,epoch=(self.identity,100+self.identity) if self.claim_override is None else self.claim_override
        self.claims.append((run,epoch))
        return run,epoch,self.peer_module.encoded(self.peer_module.envelope(epoch=epoch))

    def peer(self,*,mode='caps',token='B'*32,patch=None,**kwargs):
        b=self.peer_module
        caps=json.loads((b.COMMON/'caps.fixture.json').read_text())
        def exchange(peer,conn):
            opcode,frame=b.read_ws(conn);peer.frames.put((opcode,frame))
            opened=json.loads(frame[48:]);epoch=opened['epoch']
            if mode=='4001':conn.sendall(b.ws(b'\x0f\xa1',8))
            elif mode=='caps':conn.sendall(b.ws(b.wire(32,patch or caps,epoch=epoch)))
            while not peer.stop.wait(.02):pass
        peer=b.Peer(self,handler=exchange,token=token,**kwargs);self.peers.append(peer)
        return peer

    def settings(self,peer,**extra):
        return dict(host='127.0.0.1',port=str(peer.port),ca_file=str(self.ca),spki=self.pin,
                    token='B'*32,phone_allowlist='new.speaker',speaker_allowlist='new.phone',**extra)

    save=TokenSync.save
    readback=TokenSync.readback
    http_begin=TokenSync.http_begin
    http_request=TokenSync.http_request

    def test_actual_save_calls_native_profile_tls_then_validated_caps(self):
        peer=self.peer();values=self.settings(peer)
        result=self.save(values)
        self.assertEqual((result['saved'],result['sync']),('committed','caps_ready'))
        self.assertEqual(len(peer.requests),1);self.assertEqual(self.claims,[(1,101)])
        self.assertEqual(json.loads(peer.frames.get(timeout=1)[1][48:])['action'],'caps.request')
        for name,value in values.items():
            raw=int(value) if name=='port' else value.encode()
            self.assertEqual(self.admissions[0][name],hashlib.sha256(str(raw).encode()).hexdigest())
        self.readback();self.assertEqual(len(self.claims),1)
        self.assertEqual(json.loads(self.record.read_text())['untouched'],'keep')
        self.assertNotIn('token',json.dumps(result))
        self.assertTrue(peer.frames.empty())

    def test_second_save_uses_whole_new_connection_fresh_identity_and_rejects_old_callbacks(self):
        one=self.peer();self.assertEqual(self.save(self.settings(one))['sync'],'caps_ready')
        two=self.peer();self.checked_old=False
        original_current=self.service.gate
        def gate():
            if two.requests and not self.checked_old:
                self.checked_old=True
                self.assertEqual(self.profile.lib.ts_b16_pump(self.profile._handle,1,101),-1)
                self.profile.lib.ts_b16_close(self.profile._handle,1,101)
            return original_current()
        self.service.gate=gate
        self.assertEqual(self.save(self.settings(two))['sync'],'caps_ready')
        self.assertTrue(self.checked_old);self.assertEqual(self.claims,[(1,101),(2,102)])
        self.assertEqual((len(one.requests),len(two.requests)),(1,1))

    def test_bad_ca_pin_rejected_before_bearer_and_save_not_rolled_back(self):
        for field,value in [('ca_file',str(self.peer_module.BridgeProfile.wrong_ca)),('spki','0'*64)]:
            with self.subTest(field=field):
                peer=self.peer();values=self.settings(peer);values[field]=value
                result=self.save(values)
                self.assertEqual((result['saved'],result['sync']),('committed','failed'))
                self.assertEqual(peer.requests,[])
                self.assertEqual(json.loads(self.record.read_text())[field],value)
        self.assertEqual(len(self.claims),2)

    def test_actual_http401_and_ws4001_map_to_token_invalid(self):
        for peer in (self.peer(token='C'*32),self.peer(mode='4001')):
            result=self.save(self.settings(peer))
            self.assertEqual((result['saved'],result['sync']),('committed','token_invalid'))
            self.readback()
        self.assertEqual(len(self.claims),2)

    def test_authenticated_open_without_valid_caps_never_reports_success(self):
        peer=self.peer(patch={'kind':'phone_status','call_ready':True})
        result=self.save(self.settings(peer))
        self.assertEqual((result['saved'],result['sync']),('committed','failed'))
        self.assertEqual(len(peer.requests),1)

    def test_caps_deadline_no_retry_no_second_open(self):
        peer=self.peer(mode='silent');start=time.monotonic()
        result=self.save(self.settings(peer))
        self.assertEqual((result['saved'],result['sync']),('committed','failed'))
        self.assertGreaterEqual(time.monotonic()-start,4.8)
        self.assertLess(time.monotonic()-start,6.5)
        self.assertEqual(len(peer.requests),1)
        self.assertEqual(json.loads(peer.frames.get(timeout=1)[1][48:])['action'],'caps.request')
        self.assertTrue(peer.frames.empty());self.readback();self.assertEqual(len(self.claims),1)

    def test_cancellation_after_submit_is_unconfirmed_and_never_replays(self):
        peer=self.peer(mode='silent')
        def gate():return not peer.requests
        self.service.gate=gate
        result=self.save(self.settings(peer))
        self.assertEqual((result['saved'],result['sync']),('committed','unconfirmed'))
        self.service.gate=lambda:True;self.readback();self.assertEqual(len(self.claims),1)

    def test_reused_identity_refused_before_network_then_fresh_identity_recovers(self):
        self.assertEqual(self.save(self.settings(self.peer()))['sync'],'caps_ready')
        peer=self.peer();self.claim_override=(1,101)
        self.assertEqual(self.save(self.settings(peer))['sync'],'unconfirmed')
        self.assertEqual(peer.requests,[])
        self.claim_override=None
        self.assertEqual(self.save(self.settings(peer))['sync'],'caps_ready')
        self.assertEqual(self.claims,[(1,101),(1,101),(3,103)])

    def test_ca_snapshot_sealed_through_dial_and_pump_with_no_fd_leak(self):
        before=len(os.listdir('/proc/self/fd'));calls=0;proof=[]
        def gate():
            nonlocal calls
            calls+=1
            # Find the private immutable trust loan while live. Changing the
            # source path now must not change what B actually loads.
            for entry in os.listdir('/proc/self/fd'):
                try:target=os.readlink('/proc/self/fd/'+entry)
                except OSError:continue
                if target.startswith('/memfd:lx06-caps-ca') and not proof:
                    with self.assertRaises(OSError):os.write(int(entry),b'bad')
                    self.ca.write_bytes(self.peer_module.BridgeProfile.wrong_ca.read_bytes());proof.append(True)
            return True
        self.service.gate=gate
        self.assertEqual(self.save(self.settings(self.peer()))['sync'],'caps_ready')
        self.assertTrue(proof)
        # Native save closes its borrowed handle; allow peer's accepted socket.
        self.close_peers();self.peers=[]
        self.assertLessEqual(len(os.listdir('/proc/self/fd')),before)

    def test_retained_admission_and_unsafe_ca_fail_without_dial(self):
        peer=self.peer();self.admitted=False
        self.assertEqual(self.save(self.settings(peer))['sync'],'unconfirmed')
        self.assertEqual(self.claims,[]);self.admitted=True
        self.ca.chmod(0o666)
        self.assertEqual(self.save(self.settings(peer))['sync'],'unconfirmed')
        self.assertEqual(peer.requests,[])

    def test_original_store_refused_and_uncertain_do_not_dial_real_adapter(self):
        peer=self.peer()
        for fault,want in [(1,'refused'),(2,'uncertain')]:
            self.session.lib.ts_test_fault(fault)
            self.assertEqual(self.save(self.settings(peer))['saved'],want)
            self.assertEqual(self.claims,[])
        self.session.lib.ts_test_fault(0);self.readback()
        self.assertEqual(peer.requests,[])

    def test_auth_http_node_native_store_real_tls_and_epipe_readback_no_replay(self):
        # Both Node saves use their distinct stored tokens and a new TLS peer.
        peers=[self.peer(token=token*32) for token in ('B','C')]
        record=initial();record.update(self.settings(peers[0]));self.record.write_text(json.dumps(record))
        self.http_begin()
        node=shutil.which('node') or '/mnt/c/Users/developer/AppData/Local/hermes/node/node.exe'
        path=str(ROOT/'kws/lx06-installer/tests/parallel/a/token_sync_integration.cjs')
        if node.endswith('.exe'):path=subprocess.check_output(['wslpath','-w',path],text=True).strip()
        process=subprocess.Popen([node,path,'caps_ready',','.join(str(p.port) for p in peers)],
            stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
        self.addCleanup(lambda:process.poll() is None and process.kill())
        completed=False;fault='none'
        for line in process.stdout:
            message=json.loads(line)
            if message.get('done'):completed=True;break
            if 'fault' in message:fault=message['fault'];ok,result=True,None
            else:
                self.h.jh_config(errno.EPIPE if fault=='lost' and message['op']==2 else 0,0,0)
                ok,result=self.http_request(message['op'],message['payload'])
            process.stdin.write(json.dumps(dict(ok=ok,result=result))+'\n');process.stdin.flush()
        process.stdin.close();process.wait(timeout=10);errors=process.stderr.read()
        process.stdout.close();process.stderr.close()
        self.assertTrue(completed,errors);self.assertEqual(process.returncode,0,errors)
        self.assertEqual(len(self.claims),2)
        self.assertEqual([len(p.requests) for p in peers],[1,1])
        self.assertEqual(json.loads(self.record.read_text())['token'],'C'*32)
        self.assertEqual(self.http_request(3,{},cookie='wrong-editor'),(False,None))
        self.assertEqual(len(self.claims),2)


if __name__=='__main__':unittest.main()

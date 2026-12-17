"""A30 original modal/route/action -> complete native joint save -> B16 TLS.

Only the phone/cert peer and DOM are host models. No synthetic operation
dispatch: even load/review/read/adopt traverse the original extension route.
"""
import ctypes as C
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import selectors
import shutil
import socket
import subprocess
import time
import threading

import test_t269_source_owner as prior
from recognition_joint_http_service_draft import HttpService
from token_entry_http_service_draft import TokenEntryHttpService
from settings_draft import Invalid

ROOT=prior.ROOT
DRAFT=prior.DRAFT


class TokenEntry(prior.SourceOwner):
    for _name in dir(prior.SourceOwner):
        if _name.startswith('test_'):
            locals()[_name]=None

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        def module(name):
            spec=importlib.util.spec_from_file_location(name,DRAFT/(name+'.py'))
            mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod);return mod
        generated=cls.work/'web-joint-http.generated.h';generated.unlink()
        cls.route_pins=module('extract-web-uninstall-http').extract(cls.webd,generated,
            cls.sessions,extension=True,target_entry=True)
        cls.action_pins=module('extract-web-extension-action').extract(
            cls.webd.with_name('app-extension-api.h'),cls.webd,cls.work/'extension-action.generated.h',target_entry=True)
        cls.modal=cls.work/'token-entry-modal.generated.js'
        cls.modal_pins=module('prepare-token-entry').prepare(cls.webd.with_name('index.html'),cls.modal)
        # Node cold start + full modal load/review precede the actual dial.
        # Extend only the HOST peer's pre-connect wait, never B16's dial/caps
        # budgets. Shutdown wakes accept so refusal cases still join promptly.
        class ModalPeer(cls.peer_module.Peer):
            def run(self):
                self.socket.settimeout(30)
                super().run()
            def close(self):
                try:self.socket.shutdown(socket.SHUT_RDWR)
                except OSError:pass
                super().close()
        cls.peer_module.Peer=ModalPeer
        command=[*cls.http_command,'-DLX06_RECOGNITION_EXTENSION_HTTP_FIXTURE','-DLX06_TOKEN_ENTRY_FIXTURE',
            '-I'+str(cls.webd.parent),'-I'+str(cls.webd.parent.parent/'robust'),
            '-shared','-fPIC','-Wl,-z,defs','-o',str(cls.work/'token-entry-http.so')]
        result=subprocess.run(command,capture_output=True,text=True)
        if result.returncode:raise AssertionError(result.stderr)
        cls._compile_commands.append(command)
        cls.http_lib=C.CDLL(str(cls.work/'token-entry-http.so'))
        production=[a for a in command if a not in ('-DLX06_TOKEN_ENTRY_FIXTURE',str(cls.work/'token-entry-http.so'))]
        production[-1:]=['-DAPP_COPY_CODES=4194304','-o',str(cls.work/'token-entry-production-refusal.so')]
        result=subprocess.run(production,capture_output=True,text=True)
        if result.returncode:raise AssertionError(result.stderr)
        cls._compile_commands.append(production)
        cls.production_http_lib=C.CDLL(str(cls.work/'token-entry-production-refusal.so'))
        cls.http_lib.jh_begin.argtypes=[C.c_char_p,HttpService]
        for name,types in {'ea_configure':[C.c_int,C.c_char_p],'ea_flags':[C.c_int]*3,
            'ea_value':[C.c_int],'jh_attach':[C.c_int]*2,'jh_config':[C.c_int]*3,'jh_value':[C.c_int],
            'jh_cancel':[C.c_int],'jh_gate':[],'jh_receive':[],'jh_end':[],'ea_end':[]}.items():
            getattr(cls.http_lib,name).argtypes=types
        for name,fn in cls.http_lib.__dict__.copy().items():
            if isinstance(fn,C._CFuncPtr):
                target=getattr(cls.production_http_lib,name);target.argtypes,target.restype=fn.argtypes,fn.restype

    @classmethod
    def tearDownClass(cls):
        report=os.environ.get('LX06_A30_REPORT_DIR')
        if report:
            folder=Path(report);folder.mkdir(parents=True,exist_ok=True)
            (folder/'entry-native.json').write_text(json.dumps(dict(commands=cls._compile_commands,
                route=cls.route_pins,action=cls.action_pins,modal=cls.modal_pins,
                artifacts={n:hashlib.sha256((cls.work/n).read_bytes()).hexdigest() for n in
                    ('source-owner.so','token-entry-http.so','token-entry-production-refusal.so','token-entry-modal.generated.js')},
                consumers=cls.evidence,frozen_b16=cls.fixed_inputs,runtime_authorized=False),indent=2)+'\n')
        super().tearDownClass()

    def setUp(self):
        super().setUp()
        self.service.dispose()
        self.h=self.http_lib
        self.service=TokenEntryHttpService(self.session,self.audit_observer,
            lambda:self.h.jh_gate()==0,fixture_only=True)
        self.addCleanup(self.service.dispose);self.addCleanup(self.h.ea_end)
        self.h.jh_begin(self.cookie,self.service.callback)
        self.url='/api/apps/extension/action';self.http_method='POST'
        full=self.full
        def entry_full():
            full()
            raw=self.script.read_text();start=raw.index('# LX06-EXTENSION-BEGIN');end=raw.index('# LX06-EXTENSION-END')+len('# LX06-EXTENSION-END')
            fields=[dict(name=n,label=n,type='password' if n=='token' else 'text',maxBytes=128 if n=='token' else 2048,
                         placeholder='留空保留' if n=='token' else '') for n in
                ('host','port','ca_file','spki','token','phone_allowlist','speaker_allowlist')]
            fields.append(dict(name='edit',label='完整表单请求',type='textarea',maxBytes=2048))
            actions=[dict(id=n,label=n,fields=['edit']) for n in
                ('entry_load','entry_review','save','entry_readback','entry_adopt','entry_encode')]
            header=json.dumps(dict(version=1,title='Host candidate connection',fields=fields,actions=actions))
            self.script.write_text(raw[:start]+'# LX06-EXTENSION-BEGIN\n# '+header+'\n# LX06-EXTENSION-END'+raw[end:])
            with self.script.open('rb') as fd:self.assertEqual(self.h.ea_configure(fd.fileno(),b'target.sh'),0)
        self.full=entry_full

    def wire(self,body=b'{}',cookie=True):
        header=b'' if cookie is None else b'Cookie: '+(self.cookie if cookie is True else cookie)+b'\r\n'
        return (f'{self.http_method} {self.url} HTTP/1.1\r\nHost: fixture.invalid\r\n'
            'Content-Type: application/json\r\nOrigin: http://fixture.invalid\r\n').encode()+header+\
            b'Content-Length: '+str(len(body)).encode()+b'\r\n\r\n'+body

    def entry(self,action,body=None,**kwargs):
        return self.attempt(2,dict(name='target.sh',action=action,values=dict(edit=json.dumps(body or {},ensure_ascii=False))),**kwargs)

    def seed(self,peer,**updates):
        self.full();values=self.connection(peer);values.update(updates)
        self.policy(name='target.sh',opaque='synthetic_private',removed_field='keep unknown',**values)
        return values

    def test_original_entry_auth_and_atomic_connection_ctl_recognition_save(self):
        peer=self.peer(token='C'*32);values=self.seed(peer)
        before=self.visible()
        for cookie in (None,b'webd=missing',b'webd=fixture-editor-two'):
            self.assertEqual(self.entry('entry_load',cookie=cookie)[0],401)
            self.assertEqual(self.entry('save',{},cookie=cookie)[0],401)
            self.assertEqual(self.visible(),before);self.assertEqual(peer.requests,[])
        for flags,code in (((0,0,0),403),((1,1,0),409),((1,0,1),409)):
            self.h.ea_flags(*flags)
            self.assertEqual(self.entry('save')[0],code)
            self.assertEqual(self.visible(),before);self.assertEqual(peer.requests,[])
        self.h.ea_flags(1,0,0)
        view=self.entry('entry_load')[1];req=self.patch(view,changes={'local.mode':'off'},connection={'token':'C'*32})
        before=self.record.read_bytes();self.assertTrue(self.entry('entry_review',req)[1]['saveable'])
        self.assertEqual(self.record.read_bytes(),before);self.assertEqual(peer.requests,[])
        saved=self.entry('save',req)[1];self.assertEqual((saved['rc'],saved['sync']),(0,'caps_ready'))
        disk=json.loads(self.record.read_bytes());self.assertEqual(disk['token'],'C'*32)
        self.assertEqual(disk['removed_field'],'keep unknown')
        self.assertEqual(json.loads(disk['fixture_rec'])['channels']['local']['mode'],'off')
        self.assertEqual(json.loads(disk['lx06_ctl_v1'])['LX06-QISHUI-CTL-TIMEOUT'],'end')
        for name,value in values.items():
            if name!='token':self.assertEqual(disk[name],value)
        self.assertEqual(len(peer.requests),1);self.assertEqual(self.entry('save',req)[0],503)
        read=self.entry('entry_readback')[1];self.entry('entry_adopt',dict(revision=read['view']['revision']))
        self.assertEqual(len(peer.requests),1)
        self.assertEqual(self.h.ea_value(2),0)
        for secret in ('C'*32,'B'*32,'synthetic_private'):
            self.assertNotIn(secret,json.dumps(saved))

    def test_original_handler_production_refuses_candidate_operations(self):
        original=self.h;original.jh_end();self.service.dispose()
        self.h=self.production_http_lib
        try:
            self.service=TokenEntryHttpService(self.session,self.audit_observer,
                lambda:self.h.jh_gate()==0,fixture_only=True)
            self.assertEqual(self.h.jh_begin(self.cookie,self.service.callback),0)
            peer=self.peer();self.seed(peer);before=self.visible()
            for action in ('entry_load','entry_review','entry_readback','entry_adopt','entry_encode'):
                self.assertEqual(self.entry(action)[0],403)
            self.assertEqual(self.visible(),before);self.assertEqual(peer.requests,[])
            self.assertEqual(self.h.ea_value(0),0);self.assertEqual(self.h.ea_value(2),0)
        finally:
            self.service.dispose();self.h.jh_end();self.h.ea_end();self.h=original

    def test_complete_new_seven_fields_share_one_commit_and_one_native_attempt(self):
        old=self.peer();self.seed(old);new=self.peer(token='D'*32)
        view=self.entry('entry_load')[1]
        fields=self.connection(new);fields.update(token='D'*32,
            phone_allowlist='fixture.new.speaker',speaker_allowlist='fixture.new.phone')
        request=self.patch(view,changes={'local.mode':'off'},connection=fields)
        self.assertTrue(self.entry('entry_review',request)[1]['saveable'])
        editor=self.service.form._editor;native=editor._native_edit;calls=[]
        projections=[];admit=self.session._admit_target_caps
        def observe(projection):
            projections.append(dict(projection));return admit(projection)
        self.session._admit_target_caps=observe
        def count(*args):calls.append(1);return native(*args)
        editor._native_edit=count
        saved=self.entry('save',request)[1]
        self.assertEqual((saved['rc'],saved['sync']),(0,'caps_ready'));self.assertEqual(calls,[1])
        disk=json.loads(self.record.read_bytes())
        for key,value in fields.items():self.assertEqual(disk[key],value)
        self.assertEqual(len(projections),1)
        for key,value in fields.items():
            actual=projections[0][key]
            self.assertEqual(actual,int(value) if key=='port' else value.encode())
        self.assertEqual(old.requests,[]);self.assertEqual(len(new.requests),1)
        frame=new.frames.get(timeout=1)[1]
        self.assertNotIn(b'D'*32,frame)
        self.assertEqual(self.entry('save',request)[0],503);self.assertEqual(calls,[1])

    def test_literal_token_placeholder_is_preserved_in_original_complete_save(self):
        peer=self.peer();self.seed(peer);view=self.entry('entry_load')[1]
        result=self.entry('save',self.patch(view,changes={'local.mode':'off'},connection={'token':'@@TOKEN@@'}))[1]
        self.assertEqual(result['sync'],'caps_ready')
        self.assertEqual(json.loads(self.record.read_bytes())['token'],'B'*32)
        self.assertEqual(len(peer.requests),1)

    def test_ordinary_multipart_reupload_placeholder_preserves_complete_saved_record_without_dial(self):
        import test_web_upload_declaration_draft as upload
        # The existing original multipart/authenticated uploader and its native
        # complete declaration review, not a simulated rewrite of the store.
        upload.UploadDeclaration.setUpClass()
        self.addCleanup(upload.UploadDeclaration.doClassCleanups)
        case=upload.UploadDeclaration('test_complete_multipart_auth_writer_and_response_preserve_record')
        case.setUp();self.addCleanup(case.doCleanups)
        peer=self.peer();self.seed(peer)
        fields=[dict(name=n,label=n,type='password' if n=='token' else 'text',
                     default='@@TOKEN@@' if n=='token' else '') for n in
                ('host','port','ca_file','spki','token','phone_allowlist','speaker_allowlist')]
        schema=dict(version=1,title='Connection',fields=fields,
                    actions=[dict(id='save',label='Save',fields=[f['name'] for f in fields])])
        header=('# LX06-EXTENSION-BEGIN\n# '+json.dumps(schema)+'\n# LX06-EXTENSION-END\n').encode()
        case.content=b'#!/bin/sh\n'+header+case.raw
        old=self.record.read_bytes();case.record.write_bytes(old);case.record.chmod(0o600)
        inode=case.record.stat().st_ino
        result=case.decode(case.attempt(),200)
        self.assertEqual(result,{'fixture_saved':True,'run_executed':False})
        self.assertEqual((case.record.read_bytes(),case.record.stat().st_ino),(old,inode))
        self.assertIn(b'@@TOKEN@@',(case.persistent/case.name).read_bytes())
        self.assertEqual(self.record.read_bytes(),old);self.assertEqual(peer.requests,[])

    def test_complete_form_row_codec_uses_original_parser_without_saving_or_dialing(self):
        peer=self.peer();self.seed(peer);self.entry('entry_load');before=self.visible()
        result=self.entry('entry_encode',dict(phrases=['映射测试'],op='control',params=[dict(key='op',value='pause')]))
        self.assertEqual(result[0],200);self.assertEqual(result[1]['row'],'映射测试 => control op=pause')
        self.assertEqual(self.visible(),before);self.assertEqual(peer.requests,[])

    def test_blank_password_invalid_half_and_stale_source_are_not_partial_saves(self):
        peer=self.peer();self.seed(peer)
        view=self.entry('entry_load')[1]
        request=self.patch(view,changes={'local.mode':'off'},connection={'token':''})
        saved=self.entry('save',request)[1];self.assertEqual(saved['sync'],'caps_ready')
        self.assertEqual(json.loads(self.record.read_bytes())['token'],'B'*32)
        for bad in ({'unknown':'x'},{'token':5},{'token':'x'*129},{'host':'x'*2049}):
            view=self.entry('entry_readback')[1]['view'];self.entry('entry_adopt',{'revision':view['revision']})
            before=self.record.read_bytes();req=self.patch(view,changes={'local.mode':'regex'},connection=bad)
            status,result,_=self.entry('save',req)
            self.assertTrue(status!=200 or result['rc']!=0);self.assertEqual(self.record.read_bytes(),before)
        view=self.entry('entry_readback')[1]['view'];self.entry('entry_adopt',{'revision':view['revision']})
        self.script.write_bytes(self.script.read_bytes()+b'# changed\n');before=self.record.read_bytes()
        result=self.entry('save',self.patch(view,changes={'local.mode':'regex'},connection={'token':'D'*32}))[1]
        self.assertNotEqual(result['rc'],0);self.assertEqual(self.record.read_bytes(),before)
        self.assertEqual(len(peer.requests),1)

    def node_scenario(self,mode):
        peer=self.peer(mode='4001' if mode=='4001' else 'caps',token='C'*32)
        if mode=='bad_san':
            wrong=self.peer_module.BridgeProfile.cert.parent/'wrong-ip.pem'
            peer.context.load_cert_chain(str(wrong),str(self.key))
        self.seed(peer,**({'ca_file':str(self.peer_module.BridgeProfile.wrong_ca)} if mode=='bad_ca' else
                          {'spki':'0'*64} if mode=='bad_pin' else
                          {'ca_file':str(wrong)} if mode=='bad_san' else {}))
        if mode=='4001':
            self.start_existing_error_consumer()
        node=shutil.which('node');self.assertIsNotNone(node,'Linux Node required')
        def arg(path):return subprocess.check_output(['wslpath','-w',str(path)],text=True).strip() if node.endswith('.exe') else str(path)
        driver=Path(__file__).with_name('t268d_token_entry.cjs')
        process=subprocess.Popen([node,arg(driver),arg(self.modal),mode],stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,encoding='utf-8')
        self.addCleanup(lambda:process.kill() if process.poll() is None else None)
        sel=selectors.DefaultSelector();self.addCleanup(sel.close);sel.register(process.stdout,selectors.EVENT_READ)
        done=None;calls=[];deadline=time.monotonic()+100
        while time.monotonic()<deadline:
            self.assertTrue(sel.select(max(0,deadline-time.monotonic())),'Node original entry timeout')
            line=process.stdout.readline()
            if not line:break
            msg=json.loads(line)
            if msg.get('done'):done=msg;break
            path=msg['path'];payload=msg.get('payload');self.url=path;self.http_method='POST' if payload else 'GET'
            action=payload.get('action') if payload else 'state' if '/state?' in path else 'schema';calls.append(action)
            self.lib.wo_fault(1 if mode=='refuse' and action=='save' else 2 if mode=='fsync' and action=='save' else 0)
            self.h.jh_config(32 if mode=='lost' and action=='save' else 0,0,0)
            status,result,_=self.attempt(2,payload or {})
            self.lib.wo_fault(0);self.h.jh_config(0,0,0)
            process.stdin.write(json.dumps(dict(ok=status==200,result=result),ensure_ascii=False)+'\n');process.stdin.flush()
        process.stdin.close();process.wait(timeout=10);error=process.stderr.read();process.stdout.close();process.stderr.close()
        self.assertEqual(process.returncode,0,error);self.assertIsNotNone(done,error)
        if mode=='production':
            self.assertEqual(calls,['schema','state'])
            self.assertEqual(peer.requests,[]);self.assertEqual(self.session._caps_sequence,0)
            self.assertEqual(json.loads(self.record.read_bytes())['token'],'B'*32)
            self.evidence.append(dict(consumer='original openExtension without candidate capability',
                candidate_mounted=False,saves=0,dials=0))
            return
        self.assertEqual(calls,['schema','entry_load','entry_review','save']+
            ([] if mode=='late' else ['entry_readback','entry_adopt']))
        count=0 if mode in ('refuse','fsync','bad_ca','bad_pin','bad_san') else 1
        self.assertEqual(len(peer.requests),count);self.assertEqual(self.h.ea_value(2),0)
        self.assertEqual(self.session._caps_sequence,0 if mode in ('refuse','fsync') else 1)
        disk=json.loads(self.record.read_bytes());self.assertEqual(disk['token'],'B'*32 if mode=='refuse' else 'C'*32)
        self.assertEqual(disk['opaque'],'synthetic_private');self.assertEqual(disk['removed_field'],'keep unknown')
        if mode=='4001':
            voice=self.voice
            voice.wait(lambda:voice.count('listening')==1)
            self.assertEqual(voice.count('provider error notice'),1)
            self.assertEqual(voice.count('answer'),0)
            self.assertEqual((voice.p/'played').read_text().strip(),'桥接失败，请检查')
            self.assertEqual(len(voice.requests()),0)
            self.evidence.append(dict(consumer='existing model-voice stream_poll -> error notice -> TTS/player callback',
                                      text='桥接失败，请检查',count=1,acoustic_accepted=False))
        self.evidence.append(dict(consumer='original openExtension/extensionExecute -> original route/action -> joint store -> B16',
            scenario=mode,actions=calls,tls_requests=count,node=done))

    def test_node_original_modal_complete_save_and_explicit_readback(self):self.node_scenario('good')
    def test_node_original_modal_4001_red_feedback(self):self.node_scenario('4001')
    def test_node_original_modal_bad_ca_red_feedback(self):self.node_scenario('bad_ca')
    def test_node_original_modal_bad_pin_red_feedback(self):self.node_scenario('bad_pin')
    def test_node_original_modal_bad_san_red_feedback(self):self.node_scenario('bad_san')
    def test_node_original_modal_production_does_not_mount_candidate(self):self.node_scenario('production')
    def test_node_original_modal_refusal_readback_zero_replay(self):self.node_scenario('refuse')
    def test_node_original_modal_ambiguous_fsync_readback_zero_dial(self):self.node_scenario('fsync')
    def test_node_original_modal_epipe_readback_zero_replay(self):self.node_scenario('lost')
    def test_node_original_modal_late_response_cannot_clear_or_repaint_reused_registry(self):self.node_scenario('late')

    def start_existing_error_consumer(self):
        # Run the unchanged existing event loop with its SDK/audio host harness.
        # Only the uploaded-adapter stream is supplied by this candidate; no new
        # TTS implementation and no acoustic/ARM claim.
        path=ROOT/'kws/lx06-installer/runtime/model-adapter/test_model_voice.py'
        spec=importlib.util.spec_from_file_location('a30_existing_voice',path)
        mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
        mod.VoiceTest.setUpClass();self.addCleanup(mod.VoiceTest.tearDownClass)
        voice=mod.VoiceTest('test_typed_provider_error_spoken_once_without_history_or_reconnect')
        voice.setUp();self.addCleanup(voice.doCleanups);self.voice=voice
        fifo=voice.p/'bridge-error';os.mkfifo(fifo,0o600)
        (voice.p/'request').write_text('#!/bin/sh\nexec cat "$FIXTURE/bridge-error"\n')
        voice.start(PLAY_DELAY='0.1');voice.speaker.emit('验证桥接配置')
        deadline=time.monotonic()+4
        while True:
            try:fd=os.open(fifo,os.O_WRONLY|os.O_NONBLOCK|os.O_CLOEXEC);break
            except OSError:
                self.assertLess(time.monotonic(),deadline);time.sleep(.01)
        try:
            self.service.dispose()
            self.service=TokenEntryHttpService(self.session,self.audit_observer,
                lambda:self.h.jh_gate()==0,fixture_only=True,error_stream=fd)
            self.addCleanup(self.service.dispose)
            self.assertEqual(self.h.jh_begin(self.cookie,self.service.callback),0)
        finally:os.close(fd)

    def test_entry_busy_cancel_new_session_stale_request_and_callback(self):
        peer=self.peer(mode='silent');self.seed(peer)
        view=self.entry('entry_load')[1];request=self.patch(view,changes={'local.mode':'off'})
        form=self.service.form;gate=form._gate;callbacks=[]
        def cancel():
            if peer.requests and not callbacks:
                callbacks.append(self.session._caps_loan[1])
                with self.assertRaises(Invalid):form.readback()
                with self.assertRaises(Invalid):self.session.close()
                with self.assertRaises(Invalid):self.session.sync_saved_target(form._editor.snapshot,form,lambda:True)
                form.dispose()
            return gate()
        form._gate=cancel
        self.assertEqual(self.entry('save',request)[0],503)
        self.assertEqual(self.session._caps_sequence,1);self.assertFalse(callbacks[0]())
        self.assertEqual(self.entry('save',request)[0],503);self.assertEqual(len(peer.requests),1)
        old=self.session;old.close();self.assertFalse(callbacks[0]())
        self.session=self.new_session();self.assertNotEqual(old._caps_namespace,self.session._caps_namespace)
        self.session._joint_wake,self.session._joint_locks=self.wake,self.locks
        self.service=TokenEntryHttpService(self.session,self.audit_observer,
            lambda:self.h.jh_gate()==0,fixture_only=True)
        self.addCleanup(self.service.dispose)
        self.assertEqual(self.h.jh_begin(self.cookie,self.service.callback),0)
        next_peer=self.peer();self.seed(next_peer)
        self.assertEqual(self.entry('save',request)[0],503)
        view=self.entry('entry_load')[1]
        self.assertEqual(self.entry('save',self.patch(view,changes={'local.mode':'off'}))[1]['sync'],'caps_ready')
        self.assertFalse(callbacks[0]());self.assertEqual(len(next_peer.requests),1)

    def test_entry_same_version_seven_fields_and_source_expiry(self):
        peer=self.peer();self.seed(peer);view=self.entry('entry_load')[1]
        original=self.session.sync_saved_target
        def changed(snapshot,form,current):
            self.script.write_bytes(self.script.read_bytes()+b'# replaced source\n')
            return original(snapshot,form,current)
        self.session.sync_saved_target=changed
        result=self.entry('save',self.patch(view,changes={'local.mode':'off'}))[1]
        self.assertEqual((result['rc'],result['sync']),(0,'unconfirmed'))
        self.assertEqual(peer.requests,[]);self.assertEqual(self.session._caps_sequence,0)

    def test_entry_replacement_seven_fields_invalidates_old_callbacks_and_token(self):
        old=self.peer();self.seed(old);view=self.entry('entry_load')[1]
        loans=[];admit=self.session._admit_target_caps
        def observe(projection):
            loans.append(self.session._caps_loan[1]);return admit(projection)
        self.session._admit_target_caps=observe
        stale=self.patch(view,changes={'local.mode':'off'})
        self.assertEqual(self.entry('save',stale)[1]['sync'],'caps_ready')
        self.assertFalse(loans[0]())
        view=self.entry('entry_readback')[1]['view'];self.entry('entry_adopt',dict(revision=view['revision']))
        # One simulated phone credential authority. Old requests still upgrade
        # to WebSocket so its actual invalid-token outcome is close code 4001.
        current_token='D'*32
        new_ca,new_key=self.base/'replacement.pem',self.base/'replacement-key.pem'
        subprocess.run(['openssl','req','-x509','-newkey','rsa:2048','-nodes','-days','1',
            '-subj','/CN=LX06 REPLACEMENT FIXTURE','-addext','subjectAltName=IP:127.0.0.2',
            '-keyout',str(new_key),'-out',str(new_ca)],check=True,capture_output=True)
        new_ca.chmod(0o600)
        pub=subprocess.run(['openssl','x509','-in',str(new_ca),'-pubkey','-noout'],check=True,capture_output=True).stdout
        der=subprocess.run(['openssl','pkey','-pubin','-outform','DER'],input=pub,check=True,capture_output=True).stdout
        new_pin=hashlib.sha256(der).hexdigest()
        b=self.peer_module
        class ReplacementPeer(b.Peer):
            def __init__(peer,*args,**kwargs):
                peer.bound=threading.Event()
                super().__init__(*args,**kwargs)
                # Reuse original TLS/HTTP/WS peer loop, change only the fixture
                # endpoint/trust before allowing its accept thread to run.
                peer.socket.close();peer.socket=socket.socket()
                peer.socket.bind(('127.0.0.2',0));peer.socket.listen(1)
                peer.port=peer.socket.getsockname()[1]
                peer.bound.set()
            def run(peer):
                peer.bound.wait();super().run()
        def rotating_peer(offered):
            def exchange(peer,conn):
                opcode,frame=b.read_ws(conn);peer.frames.put((opcode,frame))
                auth=next(line for line in peer.requests[0].split(b'\r\n') if line.startswith(b'Authorization: '))
                if auth!=('Authorization: Bearer '+current_token).encode():
                    conn.sendall(b.ws(b'\x0f\xa1',8))
                else:
                    caps=json.loads((b.COMMON/'caps.fixture.json').read_text())
                    conn.sendall(b.ws(b.wire(32,caps,epoch=json.loads(frame[48:])['epoch'])))
                while not peer.stop.wait(.02):pass
            peer=ReplacementPeer(self,handler=exchange,token=offered,cert=new_ca)
            self.peers.append(peer);return peer
        # The original peer borrows case.key during construction.
        self.key=new_key
        new=rotating_peer('D'*32)
        replacement=self.connection(new)
        replacement.update(host='127.0.0.2',ca_file=str(new_ca),spki=new_pin,
            token='D'*32,phone_allowlist='replacement.speaker',speaker_allowlist='replacement.phone')
        req=self.patch(view,changes={'local.mode':'off'},connection=replacement)
        result=self.entry('save',req)[1]
        self.assertEqual(result['sync'],'caps_ready');self.assertFalse(loans[0]());self.assertFalse(loans[1]())
        self.assertEqual(len(old.requests),1);self.assertEqual(len(new.requests),1)
        for key,value in replacement.items():self.assertEqual(json.loads(self.record.read_bytes())[key],value)
        self.assertEqual(self.entry('save',stale)[0],503)
        self.assertEqual(self.session._caps_sequence,2)
        # Simulated rotated peer accepts TLS/OPEN then immediately closes 4001
        # for a former credential. This does not attest the real C26 phone.
        rotated=rotating_peer('B'*32)
        view=self.entry('entry_readback')[1]['view'];self.entry('entry_adopt',dict(revision=view['revision']))
        old_token=dict(replacement,port=str(rotated.port),token='B'*32)
        result=self.entry('save',self.patch(view,changes={'local.mode':'off'},connection=old_token))[1]
        self.assertEqual(result['sync'],'token_invalid');self.assertEqual(len(rotated.requests),1)

    def test_entry_lost_native_response_readback_zero_dial_and_stale_request(self):
        peer=self.peer();self.seed(peer);view=self.entry('entry_load')[1]
        request=self.patch(view,changes={'local.mode':'off'},connection={'token':'C'*32})
        native=self.service.form._editor._native_edit
        def lose(*args):
            self.assertEqual(native(*args),0);raise OSError('response lost')
        self.service.form._editor._native_edit=lose
        self.assertEqual(self.entry('save',request)[0],503)
        self.assertEqual(json.loads(self.record.read_bytes())['token'],'C'*32)
        self.assertEqual(self.entry('save',request)[0],503);self.assertEqual(peer.requests,[])
        before=self.visible();read=self.entry('entry_readback')[1]['view']
        self.entry('entry_adopt',dict(revision=read['revision']))
        self.assertEqual(self.visible(),before);self.assertEqual(peer.requests,[])
        self.assertEqual(self.entry('save',request)[0],503)

"""U40 original authenticated extension -> saved A object -> original B chain.

TLS peer and external resource/CTL certificates are HOST models. Files, native
source retention, parsers, consumers, sessions, stores and K6 are real objects.
No phone, production registry, audio, ARM or device acceptance is claimed.
"""
import ctypes as C
import hashlib
import json
import os
from pathlib import Path
import queue
import selectors
import subprocess
import sys
import tempfile
import time
import unittest

ROOT = Path(__file__).resolve().parents[5]
A = Path(__file__).parent.parent/'a'
sys.path.insert(0, str(A))
import test_t268d_token_entry as original
from token_entry_http_service_draft import TokenEntryHttpService
from recognition_joint_http_service_draft import HttpService

BRIDGE = ROOT/'kws/lx06-installer/runtime/dialogue-core/bridge'
COMMON = ROOT/'kws/lx06-installer/runtime/common/bridge-contract'
DRAFT = ROOT/'docs/plan/parallel-evidence/a/settings-draft'
WEB = ROOT/'kws/lx06-installer/hooks/webd'


class UnifiedFlow(original.TokenEntry):
    for _name in dir(original.TokenEntry):
        if _name.startswith('test_'):
            locals()[_name] = None

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.native_sources = [DRAFT/'extension-objects.c', DRAFT/'ctl-config.c']
        cls.native_sources += [DRAFT/'schedule-hash.c',ROOT/'kws/lx06-installer/hooks/unified/dropbear-2017.75/libtomcrypt/src/hashes/sha2/sha256.c']
        cls.native_sources += [COMMON/n for n in ('caps.c', 'caps_json.c', 'describe.c')]
        cls.native_sources += [BRIDGE/n for n in ('wire.c', 'discovery.c', 'operation.c', 'session.c',
            'profile.c', 'flow.c', 'system_op.c', 'system_file.c', 'flow_session.c', 'inbox_store.c',
            'flow_session_log.c', 'flow_owner_store.c', 'flow_owner_handoff.c', 'flow_session_ledger.c',
            'result_inbox.c', 'object_flow.c')]
        cls.native_sources += [BRIDGE/'../adapters/support/xiaozhi/ws_frame.c',
            Path(__file__).parent/'shared/t276_unified_flow_fixture.c']
        cls.native_flags = ['gcc', '-std=c11', '-Wall', '-Wextra', '-Werror', '-Wno-unused-function',
            '-Wno-misleading-indentation', '-Wno-deprecated-declarations',
            '-DLX06_EXTENSION_OBJECTS_FIXTURE', '-DLX06_SETTINGS_DRAFT_FIXTURE',
            '-DLX06_INTERACTIVE_FLOW_FIXTURE', '-I'+str(WEB), '-I'+str(DRAFT)]
        cls.native_flags += ['-DARGTYPE=4','-I'+str(ROOT/'kws/lx06-installer/hooks/unified/dropbear-2017.75'),
                  '-I'+str(ROOT/'kws/lx06-installer/hooks/unified/dropbear-2017.75/libtomcrypt/src/headers')]
        command = [*cls.native_flags, '-O2', '-shared', '-fPIC', *map(str, cls.native_sources),
            '-Wl,-z,defs', '-Wl,--wrap=fsync', '-lssl', '-lcrypto', '-o', str(cls.work/'u40.so')]
        r = subprocess.run(command, capture_output=True, text=True, timeout=120)
        if r.returncode: raise AssertionError(r.stderr)
        cls.u = C.CDLL(str(cls.work/'u40.so'))
        cls._compile_commands.append(command)
        cls.u.u40_new.restype = C.c_void_p
        cls.u.u40_new.argtypes = [C.c_char_p]*4
        signatures = dict(dial=[C.c_uint, C.c_char_p, C.c_char_p, C.c_void_p, C.c_void_p, C.c_size_t],
            start=[C.c_char_p, C.c_int], pump=[], dispatch=[C.c_uint, C.c_int], poll=[C.c_int],
            timeout=[], result=[], close=[], retire=[], reopen=[], stale=[], edit=[], source_close=[],
            current=[], prepare_new_intent=[], new_intent=[C.c_char_p], old_callback=[],
            proof=[C.c_uint, C.c_int], get=[C.c_uint], text=[], status=[], free=[])
        for name, args in signatures.items():
            getattr(cls.u, 'u40_'+name).argtypes = [C.c_void_p, *args]
        cls.u.u40_text.restype = C.c_char_p
        cls.u.u40_status.restype = C.c_char_p
        # The SAME original HTTP route/action extraction, now with U40's
        # explicitly gated saved-object branch. No alternate HTTP dispatcher.
        command = [*cls.http_command, '-DLX06_RECOGNITION_EXTENSION_HTTP_FIXTURE',
            '-DLX06_TOKEN_ENTRY_FIXTURE', '-DLX06_INTERACTIVE_FLOW_FIXTURE',
            '-I'+str(WEB), '-I'+str(WEB.parent/'robust'), '-shared', '-fPIC', '-Wl,-z,defs',
            '-o', str(cls.work/'u40-http.so')]
        r = subprocess.run(command, capture_output=True, text=True, timeout=120)
        if r.returncode: raise AssertionError(r.stderr)
        cls._compile_commands.append(command)
        cls.flow_http = C.CDLL(str(cls.work/'u40-http.so'))
        for name, fn in cls.http_lib.__dict__.copy().items():
            if isinstance(fn, C._CFuncPtr):
                target = getattr(cls.flow_http, name)
                target.argtypes, target.restype = fn.argtypes, fn.restype

    def setUp(self):
        super().setUp()
        self.f = None
        self.addCleanup(self.free_native)
        self.state = tempfile.TemporaryDirectory(prefix='lx06-u40-state-', dir='/tmp')
        self.addCleanup(self.state.cleanup)
        self.state_path = Path(self.state.name)
        self.actions = queue.Queue()
        self.service.dispose()
        self.h.jh_end()
        self.h = self.flow_http
        self.service = TokenEntryHttpService(self.session, self.audit_observer,
            lambda:self.h.jh_gate()==0, fixture_only=True, flow_consumer=self.consume_flow)
        self.addCleanup(self.service.dispose)
        self.assertEqual(self.h.jh_begin(self.cookie, self.service.callback), 0)

    def free_native(self):
        if self.f:
            self.u.u40_free(self.f)
            self.f = None

    def consume_flow(self, action, name):
        if name != 'sample' or self.f is None:
            raise ValueError('unavailable saved flow')
        if action == 'flow_run': rc = self.u.u40_start(self.f, name.encode(), 0)
        elif action == 'flow_poll': rc = self.u.u40_poll(self.f, 0)
        elif action == 'flow_result': rc = self.u.u40_result(self.f)
        elif action == 'flow_retire': rc = self.u.u40_retire(self.f)
        elif action == 'flow_readback': rc = self.u.u40_reopen(self.f)
        elif action == 'flow_new':
            rc=self.u.u40_prepare_new_intent(self.f)
            if rc==1:
                b=self.peer_module
                raw=b.encoded(dict(b.envelope(epoch=8),script_id='target.sh'))
                rc=self.u.u40_dial(self.f,self.next_remote.port,os.fsencode(self.ca),b'B'*32,bytes.fromhex(self.pin),raw,len(raw))
                if rc==1:
                    self.wait(lambda:self.get(0)==3)
                    rc=self.u.u40_new_intent(self.f,name.encode())
        else: raise ValueError('unknown saved action')
        # Fixed status + original typed K6 text. Never disclose source bytes,
        # credentials, callback addresses or a fabricated release receipt.
        outcome=self.u.u40_status(self.f).decode()
        message=self.u.u40_text(self.f).decode() or dict(failed='流程失败，保留待办',cancelled='流程已取消，保留待办',
            timeout='流程超时，结果尚未确认',UNKNOWN='流程结果尚未确认，保留待办').get(outcome,'')
        return dict(ok=rc>=0 and outcome not in ('failed','cancelled','timeout','UNKNOWN'), candidate=True, rc=rc, status=self.get(2),outcome=outcome,
            retained=bool(self.get(7)), message=message,
            runtime_authorized=False)

    def doc(self, steps=2):
        return dict(version=1, flows=[dict(name='sample', steps=[
            dict(id='s0', action='demo.search', params={'query':'first'}),
            *([dict(id='s1', action='demo.search', params={'query':{'$ref':'steps.s0.text'}})] if steps==2 else [])])])

    def create(self, doc=None, connection=None):
        self.full()
        # Existing schema declares the action rendered by extensionExecute.
        text=self.script.read_text();start=text.index('# LX06-EXTENSION-BEGIN')
        end=text.index('# LX06-EXTENSION-END')+len('# LX06-EXTENSION-END')
        schema=dict(version=1,title='Saved interactive flow candidate',
            fields=[dict(name='edit',label='Saved flow',type='textarea',maxBytes=2048)],
            actions=[dict(id=a,label=a,fields=['edit']) for a in
                ('flow_run','flow_poll','flow_result','flow_retire','flow_readback','flow_new')])
        self.script.write_text(text[:start]+'# LX06-EXTENSION-BEGIN\n# '+json.dumps(schema)+'\n# LX06-EXTENSION-END'+text[end:])
        self.script.chmod(0o600)
        # Original native settings owner writes this synthetic saved record.
        self.policy(name='target.sh', opaque='synthetic_private', **(connection or dict(token='B'*32)))
        (self.store/'.lock').touch(mode=0o600, exist_ok=True)
        carrier=self.state_path/'bridge_flows.json'
        carrier.write_text(json.dumps(doc or self.doc()));carrier.chmod(0o600)
        with self.script.open('rb') as f:self.assertEqual(self.h.ea_configure(f.fileno(), b'target.sh'), 0)
        self.f=self.u.u40_new(os.fsencode(self.state_path),os.fsencode(self.script.parent),
            os.fsencode(self.store),os.fsencode(self.record.name))
        self.assertTrue(self.f)

    def live(self, steps=2, doc=None, scheduled=False):
        b=self.peer_module
        caps=json.loads((COMMON/'caps.fixture.json').read_bytes())
        caps['features'].append('session.command_id')
        for op in caps['apps'][0]['ops']:op['session']='keep'
        def exchange(peer, conn):
            _,first=b.read_ws(conn);peer.frames.put((2,first))
            conn.sendall(b.ws(b.wire(32,caps,epoch=7)))
            while not peer.stop.is_set():
                try:
                    _,frame=b.read_ws(conn)
                except (TimeoutError, OSError):
                    continue
                peer.frames.put((2,frame))
                if frame[6] == 42:
                    conn.sendall(b.ws(b.wire(43,frame[48:],epoch=7)))
                    continue
                if frame[6] != 1:continue
                body=json.loads(frame[48:]);cmd=body['command_id']
                conn.sendall(b.ws(b.wire(6,dict(command_id=cmd,task_id='task-'+cmd[-1],state='started'),epoch=7,generation=5)))
                action=self.actions.get(timeout=8)
                if action=='unknown':return
                if action=='ready':
                    reply=dict(kind='result',command_id=cmd,task_id='task-'+cmd[-1],text='next' if cmd.endswith('2') else 'complete')
                    conn.sendall(b.ws(b.wire(32,reply,epoch=7,generation=5)))
                elif action=='error':
                    conn.sendall(b.ws(b.wire(40,dict(command_id=cmd,task_id='task-'+cmd[-1],code='unsupported',msg='synthetic refusal'),epoch=7,generation=5)))
                elif action=='wait':
                    peer.stop.wait(4)
        self.remote=b.Peer(self,handler=exchange,token='B'*32)
        self.peers.append(self.remote)
        self.create(doc,connection=self.connection(self.remote))
        raw=b.encoded(dict(b.envelope(epoch=7),script_id='target.sh'))
        # Exact B16/profile code, one actual authenticated WSS connection.
        self.assertEqual(self.u.u40_dial(self.f,self.remote.port,os.fsencode(self.ca),b'B'*32,bytes.fromhex(self.pin),raw,len(raw)),1)
        self.wait(lambda:self.get(0)==3)
        if scheduled:
            self.assertLess(self.u.u40_start(self.f,b'sample',1),0)
        else:
            self.assertEqual(self.entry('flow_run',dict(flow='sample'))[1]['rc'],1)
        self.assertEqual(len(self.remote.requests),1)
        return self.remote

    def get(self, key):return self.u.u40_get(self.f,key)

    def wait(self, predicate, limit=3):
        deadline=time.monotonic()+limit
        while time.monotonic()<deadline:
            self.u.u40_pump(self.f)
            if predicate():return
            time.sleep(.002)
        self.fail('original native lifecycle deadline: '+str([self.get(k) for k in range(15)]))

    def dispatch(self, ticket=1, fault=0):return self.u.u40_dispatch(self.f,ticket,fault)

    def successful(self):
        self.live()
        for ticket in (1,2):
            self.assertEqual(self.dispatch(ticket),2)
            self.wait(lambda:self.get(6)==1)
            self.assertEqual(self.get(2),2)
            self.actions.put('ready')
            self.wait(lambda:self.get(2)==3)
            self.assertIn(self.u.u40_poll(self.f,0),(1,4))
        self.assertEqual(self.get(2),4)

    def handed_off(self):
        self.successful()
        result=self.entry('flow_result',dict(flow='sample'))[1]
        self.assertEqual(result['rc'],1)
        self.assertEqual(result['message'],'complete')
        self.assertEqual((self.get(8),self.get(12),self.get(13)),(1,1,1))
        self.assertEqual(self.get(15),24*60*60*1000)
        self.assertEqual(self.u.u40_close(self.f),1)

    def test_saved_source_consumed_original_authenticated_entry(self):
        self.create()
        before=[p.read_bytes() for p in (self.script,self.record,self.state_path/'bridge_flows.json')]
        for cookie in (None,b'webd=missing'):
            self.assertEqual(self.entry('flow_run',dict(flow='sample'),cookie=cookie)[0],401)
        self.assertEqual(self.entry('flow_run',dict(flow='sample',origin='browser-is-not-source-proof'))[0],503)
        self.assertEqual(self.get(1),0)
        self.assertEqual(before,[p.read_bytes() for p in (self.script,self.record,self.state_path/'bridge_flows.json')])
        self.assertEqual(self.u.u40_current(self.f),1)
        directory=self.script.parent
        directory.rename(directory.with_name(directory.name+'-moved'))
        self.assertEqual(self.u.u40_current(self.f),0)

    def test_same_connection_two_steps(self):
        self.successful()
        frames=[]
        while not self.remote.frames.empty():frames.append(self.remote.frames.get()[1])
        opens=[json.loads(f[48:]) for f in frames if f[6]==1]
        self.assertEqual([f['action'] for f in opens],['caps.request','demo.search','demo.search'])
        self.assertEqual(opens[2]['params']['query'],'next')
        self.assertEqual((len(self.remote.requests),self.get(4),self.get(1)),(1,2,2))

    def test_prepare_before_send_and_ambiguous_durability(self):
        self.live()
        # First PREPARE fsync is refused. Original owner hook/send never runs.
        self.assertIn(self.dispatch(fault=1),(3,5))
        self.assertEqual(self.get(1),0)
        self.assertEqual(self.get(7),1)
        self.assertLess(self.u.u40_retire(self.f),0)
        before={p.name:p.read_bytes() for p in self.state_path.iterdir() if p.name.endswith('.v1')}
        self.u.u40_reopen(self.f)
        self.assertEqual(self.get(1),0)
        self.assertEqual(before,{p.name:p.read_bytes() for p in self.state_path.iterdir() if p.name.endswith('.v1')})

    def test_ack_not_terminal(self):
        self.live();self.assertEqual(self.dispatch(),2)
        self.wait(lambda:self.get(6)==1)
        self.assertEqual((self.get(2),self.get(5),self.get(7)),(2,1,1))
        self.assertLess(self.u.u40_result(self.f),0)
        self.assertLess(self.u.u40_retire(self.f),0)
        self.actions.put('unknown')

    def test_success_result_handoff_original_k6_to_a11(self):
        self.successful()
        node=subprocess.Popen(['node',str(Path(__file__).with_name('t276_unified_flow.cjs')),str(self.modal)],
            stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
        self.addCleanup(lambda:node.kill() if node.poll() is None else None)
        selector=selectors.DefaultSelector();self.addCleanup(selector.close);selector.register(node.stdout,selectors.EVENT_READ)
        deadline=time.monotonic()+30;done=None;calls=[]
        while time.monotonic()<deadline:
            self.assertTrue(selector.select(max(0,deadline-time.monotonic())),'original modal deadline')
            line=node.stdout.readline()
            if not line:break
            msg=json.loads(line)
            if msg.get('done'):done=msg;break
            self.url=msg['path'];body=msg.get('payload');self.http_method='POST' if body else 'GET'
            calls.append(body['action'] if body else 'schema')
            status,result,_=self.attempt(2,body or {})
            node.stdin.write(json.dumps(dict(ok=status==200,result=result))+'\n');node.stdin.flush()
        node.stdin.close();node.wait(timeout=5);err=node.stderr.read();node.stdout.close();node.stderr.close()
        self.assertEqual(node.returncode,0,err);self.assertIsNotNone(done)
        self.assertEqual(calls,['schema','flow_result']);self.http_method='POST';self.url='/api/apps/extension/action'
        self.assertEqual(self.u.u40_close(self.f),1)
        self.assertEqual(self.get(3),3)
        self.assertLess(self.u.u40_result(self.f),0)  # no duplicate receipt

    def test_failure_cancel_timeout_unknown_retain_obligations(self):
        for outcome in ('error','cancel','timeout','unknown'):
            with self.subTest(outcome=outcome):
                # Each branch gets its own original saved source/store/session.
                if self.f:
                    self.actions.put('unknown');self.free_native()
                    for peer in self.peers:peer.close()
                    self.peers=[]
                    for p in self.state_path.iterdir():p.unlink()
                    self.actions=queue.Queue()
                self.live();self.assertEqual(self.dispatch(),2);self.wait(lambda:self.get(6)==1)
                self.actions.put('error' if outcome=='error' else 'unknown' if outcome=='unknown' else 'wait')
                if outcome=='error':self.wait(lambda:self.get(2)==3)
                elif outcome=='cancel':self.assertIn(self.u.u40_poll(self.f,1),(3,6))
                elif outcome=='timeout':self.assertIn(self.u.u40_timeout(self.f),(3,5))
                else:self.wait(lambda:not self.get(0))
                self.assertEqual(self.get(7),1)
                self.assertEqual(self.u.u40_status(self.f).decode(),
                    dict(error='failed',cancel='cancelled',timeout='timeout',unknown='UNKNOWN')[outcome])
                self.assertLess(self.u.u40_retire(self.f),0)
                self.assertEqual(self.u.u40_source_close(self.f),-1)
                self.assertEqual(self.get(1),1)

    def test_current_proof_before_retire(self):
        self.handed_off()
        for key in (0,1,2):
            self.u.u40_proof(self.f,key,0)
            before=(self.state_path/'flow-journal.v1').read_bytes()
            self.assertLess(self.u.u40_retire(self.f),0)
            self.assertEqual((self.state_path/'flow-journal.v1').read_bytes(),before)
            self.assertEqual(self.get(7),1)
            self.u.u40_proof(self.f,key,1)
        self.assertEqual(self.u.u40_retire(self.f),1)
        self.assertEqual((self.get(3),self.get(7)),(6,0))

    def test_real_reopen_no_replay(self):
        self.handed_off();self.assertEqual(self.u.u40_retire(self.f),1)
        before={p.name:p.read_bytes() for p in self.state_path.iterdir() if p.name.endswith('.v1')}
        self.assertEqual(self.entry('flow_readback',dict(flow='sample'))[1]['rc'],6)
        self.assertEqual(self.get(1),2)
        self.assertEqual(before,{p.name:p.read_bytes() for p in self.state_path.iterdir() if p.name.endswith('.v1')})
        self.assertLess(self.dispatch(3),0)

    def test_source_revoke_and_release(self):
        self.live();self.assertEqual(self.u.u40_edit(self.f),-1)
        self.script.write_bytes(self.script.read_bytes()+b'# uncooperative replacement\n')
        self.assertEqual(self.u.u40_current(self.f),0)
        self.assertLess(self.dispatch(),0)
        self.assertEqual((self.get(1),self.get(7)),(0,1))
        self.assertLess(self.u.u40_source_close(self.f),0)

    def test_new_intent_no_old_callback(self):
        self.handed_off();self.assertEqual(self.u.u40_retire(self.f),1)
        self.assertEqual(self.u.u40_reopen(self.f),6)
        b=self.peer_module
        caps=json.loads((COMMON/'caps.fixture.json').read_bytes())
        caps['features'].append('session.command_id')
        for op in caps['apps'][0]['ops']:op['session']='keep'
        def successor(peer,conn):
            peer.frames.put(b.read_ws(conn))
            conn.sendall(b.ws(b.wire(32,caps,epoch=8)))
            _,frame=b.read_ws(conn);peer.frames.put((2,frame))
            command=json.loads(frame[48:])['command_id']
            conn.sendall(b.ws(b.wire(6,dict(command_id=command,task_id='new-task',state='started'),epoch=8,generation=6)))
            self.actions.get(timeout=8)
        # New TLS/WSS identity at the SAME saved endpoint and trust tuple.
        # The seven-field saved source remains byte-exact across new intent.
        port=self.remote.port;self.remote.close();self.peers.remove(self.remote)
        import socket
        import threading
        class SameEndpointPeer(b.Peer):
            def __init__(peer,*args,**kwargs):
                peer.bound=threading.Event();super().__init__(*args,**kwargs)
                peer.socket.close();peer.socket=socket.socket()
                peer.socket.setsockopt(socket.SOL_SOCKET,socket.SO_REUSEADDR,1)
                peer.socket.bind(('127.0.0.1',port));peer.socket.listen(1);peer.port=port;peer.bound.set()
            def run(peer):peer.bound.wait();super().run()
        self.next_remote=SameEndpointPeer(self,handler=successor,token='B'*32)
        self.peers.append(self.next_remote)
        self.assertEqual(self.entry('flow_new',dict(flow='sample'))[1]['rc'],1)
        self.assertEqual(self.u.u40_old_callback(self.f),1)
        self.assertEqual(self.dispatch(3),2);self.wait(lambda:self.get(6)==1)
        self.assertEqual(self.u.u40_old_callback(self.f),1)
        self.assertEqual((self.get(1),self.get(2),self.get(4)),(3,2,1))
        self.actions.put('unknown')

    def test_scheduled_still_refused(self):
        # Genuine authenticated READY caps/session, same object and stores.
        # The source category itself still forbids this retirement lifecycle.
        self.live(scheduled=True)
        self.assertEqual((self.get(1),self.get(7)),(0,0))

    def test_secret_redaction_and_retired_source_release(self):
        self.handed_off()
        response=self.entry('flow_retire',dict(flow='sample'))[1]
        self.assertEqual(response['rc'],1)
        for secret in ('B'*32,'synthetic_private'):
            self.assertNotIn(secret,json.dumps(response))
            for p in self.state_path.iterdir():
                if p.name.endswith('.v1'):self.assertNotIn(secret.encode(),p.read_bytes())
        self.assertEqual(self.u.u40_source_close(self.f),0)
        self.assertEqual(self.u.u40_edit(self.f),0)

    def test_native_asan_ubsan_leaks_complete_original_chain(self):
        self.create();self.free_native()
        out=self.work/'u40-sanitize'
        command=[*self.native_flags,'-DU40_NATIVE_MAIN','-O1','-g',
            '-fsanitize=address,undefined','-fno-omit-frame-pointer','-fno-pie','-no-pie',
            *map(str,self.native_sources),'-Wl,--wrap=fsync','-lssl','-lcrypto','-o',str(out)]
        compiled=subprocess.run(command,capture_output=True,text=True,timeout=120)
        self.assertEqual(compiled.returncode,0,compiled.stderr)
        b=self.peer_module;caps=json.loads((COMMON/'caps.fixture.json').read_bytes())
        caps['features'].append('session.command_id')
        for op in caps['apps'][0]['ops']:op['session']='keep'
        def exchange(peer,conn):
            peer.frames.put(b.read_ws(conn));conn.sendall(b.ws(b.wire(32,caps,epoch=7)))
            for i in range(2):
                _,frame=b.read_ws(conn);peer.frames.put((2,frame));cmd=json.loads(frame[48:])['command_id']
                conn.sendall(b.ws(b.wire(6,dict(command_id=cmd,task_id='native-'+str(i),state='started'),epoch=7,generation=5)))
                conn.sendall(b.ws(b.wire(32,dict(kind='result',command_id=cmd,task_id='native-'+str(i),text='native complete'),epoch=7,generation=5)))
            peer.stop.wait(1)
        for i in range(3):
            state=self.state_path/('sanitized-'+str(i));state.mkdir(mode=0o700)
            carrier=state/'bridge_flows.json';carrier.write_text(json.dumps(self.doc()));carrier.chmod(0o600)
            peer=b.Peer(self,handler=exchange,token='B'*32);self.peers.append(peer)
            self.policy(name='target.sh',opaque='synthetic_private',**self.connection(peer))
            run=subprocess.run([str(out),str(state),str(self.script.parent),str(self.store),self.record.name,
                str(peer.port),str(self.ca),'B'*32,self.pin],capture_output=True,text=True,timeout=30,
                env={**os.environ,'ASAN_OPTIONS':'detect_leaks=1:halt_on_error=1','UBSAN_OPTIONS':'halt_on_error=1'})
            self.assertEqual(run.returncode,0,run.stderr)
            self.assertIn('actual A saved source/TLS/FLOW/owner/K6/reopen: pass',run.stdout)


if __name__ == '__main__':unittest.main()

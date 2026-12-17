"""U41 actual original entry/preparation/consumer on Linux files and loopback TLS.

U40 HOST peer/DOM/resource certificates remain models. No runtime authorization.
The inherited U40 obligations execute again with nonempty scalar inputs.
"""
import ctypes as C
import hashlib
import json
import os
from pathlib import Path
import queue
import selectors
import shutil
import subprocess
import time
import unittest

import test_t276_unified_flow_chain as prior


class InteractiveInputs(prior.UnifiedFlow):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.native_sources[-1] = Path(__file__).parent/'shared/t282_interactive_inputs_fixture.c'
        command = [*cls.native_flags, '-O2', '-shared', '-fPIC', *map(str, cls.native_sources),
                   '-Wl,-z,defs', '-Wl,--wrap=fsync', '-lssl', '-lcrypto', '-o', str(cls.work/'u41.so')]
        r = subprocess.run(command, capture_output=True, text=True, timeout=120)
        if r.returncode: raise AssertionError(r.stderr)
        lib = C.CDLL(str(cls.work/'u41.so'))
        for name, fn in cls.u.__dict__.copy().items():
            if isinstance(fn, C._CFuncPtr):
                target = getattr(lib, name); target.argtypes, target.restype = fn.argtypes, fn.restype
        cls.u = lib; cls._compile_commands.append(command)
        for name, args in dict(prepare=[C.c_char_p,C.c_void_p,C.c_size_t], start=[C.c_char_p,C.c_int],
            new_intent=[C.c_char_p], describe=[C.c_void_p,C.c_size_t], count=[], prepared=[],
            discard=[],copy=[C.c_char_p],literal=[C.c_uint],input_hash=[],free=[]).items():
            getattr(lib,'u41_'+name).argtypes = [C.c_void_p,*args]
        lib.u41_literal.restype = lib.u41_input_hash.restype = C.c_char_p
        cls.native_outputs=[]

    @classmethod
    def tearDownClass(cls):
        folder=os.environ.get('LX06_U41_REPORT_DIR')
        if folder:
            artifacts=[cls.work/'u41.so',cls.work/'u40-http.so',cls.modal]
            if (cls.work/'u41-sanitize').exists():artifacts.append(cls.work/'u41-sanitize')
            retained=Path(folder)/'native-artifacts';retained.mkdir()
            for artifact in artifacts:shutil.copyfile(artifact,retained/artifact.name)
            Path(folder,'u41-native.json').write_text(json.dumps(dict(commands=cls._compile_commands,
                sources={str(p.relative_to(prior.ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in cls.native_sources},
                artifacts={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in artifacts},
                native_outputs=cls.native_outputs,runtime_authorized=False),indent=2)+'\n')
        super().tearDownClass()

    def free_native(self):
        if self.f:self.u.u41_free(self.f);self.f=None

    def doc(self, steps=2):
        d=super().doc(steps)
        f=d['flows'][0]
        f['inputs']=dict(FIRST=dict(type='string',min=1,max=64),SECOND=dict(type='string',min=1,max=64),
            N=dict(type='int',min=0,max=9,enum=[1,2]),FLAG=dict(type='bool'),OPTIONAL=dict(type='string',required=False))
        f['steps'][0]['params']=dict(query={'$ref':'input.FIRST'},count={'$ref':'input.N'},flag={'$ref':'input.FLAG'})
        if steps==2:f['steps'][1]['params']=dict(query={'$ref':'input.SECOND'},count={'$ref':'input.N'},flag={'$ref':'input.FLAG'})
        return d

    def input_values(self, new=False):
        return dict(FIRST='third' if new else 'first',SECOND='fourth' if new else 'second',N=1 if new else 2,FLAG=not new)

    def entry(self, action, payload, **kwargs):
        if action in ('flow_run','flow_new') and 'inputs' not in payload:
            payload={**payload,'inputs':self.input_values(action=='flow_new')}
        return super().entry(action,payload,**kwargs)

    def consume_flow(self, action, name, inputs=None):
        if action=='flow_describe':
            out=C.create_string_buffer(32769)
            rc=self.u.u41_describe(self.f,out,len(out))
            return dict(ok=rc==1,flows=json.loads(out.value) if rc==1 else [],runtime_authorized=False)
        if action not in ('flow_run','flow_new'):
            return super().consume_flow(action,name)
        if name!='sample' or self.f is None:raise ValueError('unavailable saved flow')
        if inputs is None:
            rc=self.u.u40_start(self.f,name.encode(),0)  # legacy API still refuses
        else:
            rc=self.u.u41_prepare(self.f,name.encode(),inputs,len(inputs))
            if rc==1 and action=='flow_run':rc=self.u.u41_start(self.f,name.encode(),0)
            elif rc==1:
                rc=self.u.u40_prepare_new_intent(self.f)
                if rc==1:
                    b=self.peer_module;raw=b.encoded(dict(b.envelope(epoch=8),script_id='target.sh'))
                    rc=self.u.u40_dial(self.f,self.next_remote.port,os.fsencode(self.ca),b'B'*32,bytes.fromhex(self.pin),raw,len(raw))
                    if rc==1:
                        self.wait(lambda:self.get(0)==3)
                        rc=self.u.u41_new_intent(self.f,name.encode())
        return dict(ok=rc==1,rc=rc,retained=bool(self.get(7)),outcome=self.u.u40_status(self.f).decode(),
                    runtime_authorized=False)

    def create(self, doc=None, connection=None):
        # Add only the declared read-only action before original saved-source
        # capture. The script content here is entirely synthetic test data.
        original_full=self.full
        # U40 builds the schema inside create; temporarily wrap policy, which
        # runs after that write and before configure/source capture.
        policy=self.policy
        def with_describe(*args,**kwargs):
            text=self.script.read_text()
            marker='# LX06-EXTENSION-BEGIN\n# '
            start=text.index(marker)+len(marker);end=text.index('\n# LX06-EXTENSION-END',start)
            schema=json.loads(text[start:end]);schema['actions'].append(dict(id='flow_describe',label='Inputs',fields=['edit']))
            self.script.write_text(text[:start]+json.dumps(schema)+text[end:])
            return policy(*args,**kwargs)
        self.policy=with_describe
        try:super().create(doc,connection)
        finally:self.policy=policy;self.full=original_full

    def live(self, steps=2, doc=None, scheduled=False, start=True):
        b=self.peer_module
        caps=json.loads((prior.COMMON/'caps.fixture.json').read_bytes());caps['features'].append('session.command_id')
        for op in caps['apps'][0]['ops']:op['session']='keep'
        caps['apps'][0]['ops'][0]['params'].update(count=dict(type='int',min=0,max=9),flag=dict(type='bool'))
        self.actual_caps=caps
        def exchange(peer, conn):
            peer.frames.put(b.read_ws(conn));conn.sendall(b.ws(b.wire(32,caps,epoch=7)))
            while not peer.stop.is_set():
                try:_,frame=b.read_ws(conn)
                except (TimeoutError,OSError):continue
                peer.frames.put((2,frame))
                if frame[6]==42:conn.sendall(b.ws(b.wire(43,frame[48:],epoch=7)));continue
                if frame[6]!=1:continue
                body=json.loads(frame[48:]);cmd=body['command_id']
                conn.sendall(b.ws(b.wire(6,dict(command_id=cmd,task_id='task-'+cmd[-1],state='started'),epoch=7,generation=5)))
                action=self.actions.get(timeout=8)
                if action=='unknown':return
                if action=='ready':
                    result=('result:'+body['params']['query']) if getattr(self,'actual_result',False) else ('next' if cmd.endswith('2') else 'complete')
                    conn.sendall(b.ws(b.wire(32,dict(kind='result',command_id=cmd,task_id='task-'+cmd[-1],text=result),epoch=7,generation=5)))
                elif action=='error':conn.sendall(b.ws(b.wire(40,dict(command_id=cmd,task_id='task-'+cmd[-1],code='unsupported',msg='synthetic refusal'),epoch=7,generation=5)))
                elif action=='wait':peer.stop.wait(4)
        self.remote=b.Peer(self,handler=exchange,token='B'*32);self.peers.append(self.remote)
        self.create(doc,connection=self.connection(self.remote))
        raw=b.encoded(dict(b.envelope(epoch=7),script_id='target.sh'))
        self.assertEqual(self.u.u40_dial(self.f,self.remote.port,os.fsencode(self.ca),b'B'*32,bytes.fromhex(self.pin),raw,len(raw)),1)
        self.wait(lambda:self.get(0)==3)
        if scheduled:
            raw=json.dumps(self.input_values()).encode();self.assertEqual(self.u.u41_prepare(self.f,b'sample',raw,len(raw)),1)
            self.assertLess(self.u.u41_start(self.f,b'sample',1),0)
        elif start:self.assertEqual(self.entry('flow_run',dict(flow='sample'))[1]['rc'],1)
        self.assertEqual(len(self.remote.requests),1)
        return self.remote

    def opens(self, peer=None):
        peer=peer or self.remote;frames=[]
        while not peer.frames.empty():frames.append(peer.frames.get()[1])
        return [json.loads(f[48:]) for f in frames if f[6]==1]

    def test_same_connection_two_steps(self):
        self.successful();opens=self.opens()
        self.assertEqual([f['action'] for f in opens],['caps.request','demo.search','demo.search'])
        self.assertEqual([f['params'] for f in opens[1:]],
                         [dict(query=q,count=2,flag=True) for q in ('first','second')])
        self.assertEqual((len(self.remote.requests),self.get(1),self.get(4)),(1,2,2))

    def test_native_rejects_values_before_business_send(self):
        self.live(start=False)
        valid=self.input_values()
        variants=[{},dict(valid,UNKNOWN='x'),dict(valid,FIRST=1),dict(valid,N=True),dict(valid,FLAG=1),
                  dict(valid,N=-1),dict(valid,N=10),dict(valid,N=3),dict(valid,FIRST='x'*65),
                  dict(valid,FIRST=[]),dict(valid,FIRST={}),dict(valid,FIRST=None),dict(valid,N=1.5),
                  {**valid,**{'K'+str(i):i for i in range(13)}}]
        for v in variants:
            with self.subTest(value=repr(v)[:90]):
                raw=json.dumps(v).encode()
                self.assertLess(self.u.u41_prepare(self.f,b'sample',raw,len(raw)),0)
                self.assertFalse(self.u.u41_prepared(self.f))
                self.assertLess(self.u.u41_start(self.f,b'sample',0),0)
                self.assertEqual((self.get(1),self.get(7),self.get(14)),(0,0,0))
                self.assertLess(self.entry('flow_run',dict(flow='sample',inputs=v))[1].get('rc',-1),0)
        for raw in (b'{"FIRST":"a","FIRST":"b"}',b'{"F\\u0049RST":"a","FIRST":"b"}',b'[]',b'null',b'{}'+b' '*8191):
            self.assertLess(self.u.u41_prepare(self.f,b'sample',raw,len(raw)),0)
        duplicate='{"flow":"sample","inputs":{"FIRST":"a","FIRST":"b"}}'
        self.assertEqual(self.attempt(2,dict(name='target.sh',action='flow_run',values={'edit':duplicate}))[0],503)
        self.assertEqual(self.get(1),0)

    def test_optional_absent_and_deep_copy_after_http_free_and_owner_discard(self):
        self.create();raw=json.dumps(self.input_values()).encode()
        self.assertEqual(self.u.u41_prepare(self.f,b'sample',raw,len(raw)),1)
        self.assertEqual(self.u.u41_copy(self.f,b'sample'),1)
        self.assertEqual(self.u.u41_count(self.f),4)  # OPTIONAL was not synthesized
        self.assertEqual(self.u.u41_discard(self.f),0)
        self.assertEqual(json.loads(self.u.u41_literal(self.f,0)),'first')
        self.assertEqual(json.loads(self.u.u41_literal(self.f,2)),2)
        self.assertIs(json.loads(self.u.u41_literal(self.f,3)),True)
        self.assertEqual(self.u.u40_start(self.f,b'sample',0),-1)
        self.assertEqual(self.get(1),0)

    def test_referenced_optional_absent_rejects_upfront(self):
        d=self.doc();d['flows'][0]['steps'][1]['params']['query']={'$ref':'input.OPTIONAL'}
        self.live(doc=d,start=False)
        self.assertLess(self.entry('flow_run',dict(flow='sample'))[1]['rc'],0)
        self.assertEqual(self.get(1),0)
        self.assertEqual(self.entry('flow_run',dict(flow='sample',inputs=dict(self.input_values(),OPTIONAL='present')))[1]['rc'],1)

    def test_snapshot_is_immutable_and_fresh_failure_clears_previous(self):
        self.live(start=False);raw=json.dumps(self.input_values()).encode()
        self.assertEqual(self.u.u41_prepare(self.f,b'sample',raw,len(raw)),1)
        self.assertLess(self.u.u41_prepare(self.f,b'sample',b'{}',2),0)
        self.assertFalse(self.u.u41_prepared(self.f))
        self.assertLess(self.u.u41_start(self.f,b'sample',0),0)
        self.assertEqual(self.entry('flow_run',dict(flow='sample'))[1]['rc'],1)
        before=self.u.u41_input_hash(self.f)
        changed=json.dumps(self.input_values(True)).encode()
        self.assertLess(self.u.u41_prepare(self.f,b'sample',changed,len(changed)),0)
        self.assertLess(self.u.u41_discard(self.f),0)
        self.assertEqual(self.u.u41_input_hash(self.f),before)
        self.assertEqual((self.get(7),self.get(14)),(1,1))

    def test_source_invalidation_before_preparation(self):
        self.create();self.script.write_bytes(self.script.read_bytes()+b'# changed\n')
        raw=json.dumps(self.input_values()).encode()
        self.assertLess(self.u.u41_prepare(self.f,b'sample',raw,len(raw)),0)
        self.assertEqual(self.get(1),0)

    def test_closed_saved_source_erases_unheld_inputs(self):
        self.create();raw=json.dumps(self.input_values()).encode()
        self.assertEqual(self.u.u41_prepare(self.f,b'sample',raw,len(raw)),1)
        self.assertEqual(self.u.u40_source_close(self.f),0)
        self.assertFalse(self.u.u41_prepared(self.f))
        self.assertLess(self.u.u41_copy(self.f,b'sample'),0)
        self.assertEqual(self.get(1),0)

    def test_source_invalidation_after_prepare_refuses_copy(self):
        self.create();raw=json.dumps(self.input_values()).encode()
        self.assertEqual(self.u.u41_prepare(self.f,b'sample',raw,len(raw)),1)
        self.script.write_bytes(self.script.read_bytes()+b'# invalidated after prepare\n')
        self.assertLess(self.u.u41_copy(self.f,b'sample'),0)
        self.assertEqual(self.get(1),0)

    def test_input_capacity_16_and_8192_byte_boundary(self):
        d=self.doc();f=d['flows'][0];f['inputs']={f'K{i}':dict(type='string') for i in range(16)}
        for step in f['steps']:step['params']={'query':{'$ref':'input.K0'}}
        self.create(d);values={f'K{i}':'x' for i in range(16)}
        raw=json.dumps(values,separators=(',',':')).encode()
        exact=raw+b' '*(8192-len(raw))
        self.assertEqual(self.u.u41_prepare(self.f,b'sample',exact,len(exact)),1)
        self.assertEqual(self.u.u41_copy(self.f,b'sample'),1);self.assertEqual(self.u.u41_count(self.f),16)
        self.assertLess(self.u.u41_prepare(self.f,b'sample',exact+b' ',8193),0)
        values['K16']='x';raw=json.dumps(values).encode()
        self.assertLess(self.u.u41_prepare(self.f,b'sample',raw,len(raw)),0)

    def test_invalid_saved_declarations_rejected_by_original_owner(self):
        self.create();self.free_native()
        declarations=[dict(X=dict(type='array')),dict(X=dict(type='object')),dict(X=dict(type='null')),
            dict(X=dict(type='int',min=True)),dict(X=dict(type='bool',min=0)),
            dict(X=dict(type='string',enum=[1])),dict(X=dict(type='int',min=3,max=1)),
            {f'K{i}':dict(type='string') for i in range(17)}]
        for declared in declarations:
            d=dict(version=1,flows=[dict(name='sample',inputs=declared,steps=[dict(id='s0',action='demo.search',params={'query':'x'})])])
            carrier=self.state_path/'bridge_flows.json';carrier.write_text(json.dumps(d));carrier.chmod(0o600)
            f=self.u.u40_new(os.fsencode(self.state_path),os.fsencode(self.script.parent),os.fsencode(self.store),os.fsencode(self.record.name))
            self.assertFalse(f,declared)
        self.assertFalse((self.state_path/'flow-journal.v1').exists())

    def test_new_intent_no_old_callback(self):
        self.handed_off();old_hash=self.u.u41_input_hash(self.f)
        self.assertEqual(self.u.u40_retire(self.f),1);self.assertFalse(self.u.u41_prepared(self.f))
        self.assertEqual(self.u.u40_reopen(self.f),6);self.assertLess(self.u.u41_copy(self.f,b'sample'),0)
        b=self.peer_module
        def successor(peer,conn):
            peer.frames.put(b.read_ws(conn));conn.sendall(b.ws(b.wire(32,self.actual_caps,epoch=8)))
            for i in range(2):
                _,frame=b.read_ws(conn);peer.frames.put((2,frame));body=json.loads(frame[48:]);cmd=body['command_id']
                conn.sendall(b.ws(b.wire(6,dict(command_id=cmd,task_id='new-'+str(i),state='started'),epoch=8,generation=6)))
                self.actions.get(timeout=8)
                conn.sendall(b.ws(b.wire(32,dict(kind='result',command_id=cmd,task_id='new-'+str(i),text='new:'+body['params']['query']),epoch=8,generation=6)))
            peer.stop.wait(1)
        port=self.remote.port;self.remote.close();self.peers.remove(self.remote)
        import socket
        import threading
        class SameEndpointPeer(b.Peer):
            def __init__(peer,*args,**kwargs):
                peer.bound=threading.Event();super().__init__(*args,**kwargs)
                peer.socket.close();peer.socket=socket.socket();peer.socket.setsockopt(socket.SOL_SOCKET,socket.SO_REUSEADDR,1)
                peer.socket.bind(('127.0.0.1',port));peer.socket.listen(1);peer.port=port;peer.bound.set()
            def run(peer):peer.bound.wait();super().run()
        self.next_remote=SameEndpointPeer(self,handler=successor,token='B'*32);self.peers.append(self.next_remote)
        self.assertEqual(self.entry('flow_new',dict(flow='sample',inputs=self.input_values(True)))[1]['rc'],1)
        self.assertNotEqual(old_hash,self.u.u41_input_hash(self.f))
        for ticket in (3,4):
            self.assertEqual(self.u.u40_old_callback(self.f),1)
            self.assertEqual(self.dispatch(ticket),2);self.wait(lambda:self.get(6)==1)
            self.assertEqual(self.u.u40_old_callback(self.f),1)
            self.assertEqual((self.get(1),self.get(2)),(ticket,2))
            self.actions.put('ready');self.wait(lambda:self.get(2)==3)
            self.assertIn(self.u.u40_poll(self.f,0),(1,4))
        business=[o for o in self.opens(self.next_remote) if o['action']=='demo.search']
        self.assertEqual([o['params'] for o in business],[dict(query=q,count=1,flag=False) for q in ('third','fourth')])
        self.assertEqual(self.entry('flow_result',dict(flow='sample'))[1]['message'],'new:fourth')
        self.assertEqual((self.get(1),self.get(8)),(4,2))

    def test_real_reopen_no_replay(self):
        super().test_real_reopen_no_replay()
        self.assertFalse(self.u.u41_prepared(self.f))
        self.assertLess(self.u.u41_copy(self.f,b'sample'),0)
        self.assertEqual(self.get(1),2)

    def test_production_refuses_input_entry(self):
        self.create();prod=self.production_http_lib
        self.h.jh_end();self.h=prod
        with self.script.open('rb') as f:self.assertEqual(prod.ea_configure(f.fileno(),b'target.sh'),0)
        self.assertEqual(prod.jh_begin(self.cookie,self.service.callback),0)
        self.assertEqual(self.entry('flow_run',dict(flow='sample'))[0],403)
        self.assertEqual(self.get(1),0)

    def test_success_result_handoff_original_k6_to_a11(self):
        self.actual_result=True;self.live(start=False)
        node=subprocess.Popen(['node',str(Path(__file__).with_name('t282_interactive_inputs.cjs')),str(self.modal)],
            stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
        self.addCleanup(lambda:node.kill() if node.poll() is None else None)
        selector=selectors.DefaultSelector();self.addCleanup(selector.close);selector.register(node.stdout,selectors.EVENT_READ)
        deadline=time.monotonic()+30;done=None;calls=[]
        while time.monotonic()<deadline:
            self.assertTrue(selector.select(max(0,deadline-time.monotonic())),'modal deadline')
            msg=json.loads(node.stdout.readline())
            if msg.get('done'):done=msg;break
            self.url=msg['path'];body=msg.get('payload');self.http_method='POST' if body else 'GET'
            calls.append(body['action'] if body else 'schema')
            status,result,_=self.attempt(2,body or {})
            if body and body['action']=='flow_run' and status==200 and result.get('rc')==1:
                for ticket in (1,2):
                    self.assertEqual(self.dispatch(ticket),2);self.wait(lambda:self.get(6)==1)
                    self.assertEqual((self.get(2),self.get(1)),(2,ticket))
                    self.actions.put('ready');self.wait(lambda:self.get(2)==3);self.u.u40_poll(self.f,0)
            node.stdin.write(json.dumps(dict(ok=status==200,result=result))+'\n');node.stdin.flush()
        node.stdin.close();node.wait(timeout=5);err=node.stderr.read();node.stdout.close();node.stderr.close()
        self.assertEqual(node.returncode,0,err);self.assertTrue(done)
        self.assertEqual(calls,['schema','flow_describe','flow_run','flow_result','schema','flow_describe'])
        self.assertEqual(self.u.u40_text(self.f).decode(),'result:page second')
        self.assertEqual(self.get(1),2)
        self.assertEqual([o['params']['query'] for o in self.opens() if o['action']=='demo.search'],['page first','page second'])

    def test_native_asan_ubsan_leaks_complete_original_chain(self):
        self.create();self.free_native();out=self.work/'u41-sanitize'
        command=[*self.native_flags,'-DU41_NATIVE_MAIN','-O1','-g','-fsanitize=address,undefined',
            '-fno-omit-frame-pointer','-fno-pie','-no-pie',*map(str,self.native_sources),
            '-Wl,--wrap=fsync','-lssl','-lcrypto','-o',str(out)]
        compiled=subprocess.run(command,capture_output=True,text=True,timeout=120)
        self.assertEqual(compiled.returncode,0,compiled.stderr);self._compile_commands.append(command)
        b=self.peer_module;caps=json.loads((prior.COMMON/'caps.fixture.json').read_bytes());caps['features'].append('session.command_id')
        for op in caps['apps'][0]['ops']:op['session']='keep'
        caps['apps'][0]['ops'][0]['params'].update(count=dict(type='int',min=0,max=9),flag=dict(type='bool'))
        def exchange(peer,conn):
            peer.frames.put(b.read_ws(conn));conn.sendall(b.ws(b.wire(32,caps,epoch=7)))
            for i in range(2):
                _,frame=b.read_ws(conn);peer.frames.put((2,frame));body=json.loads(frame[48:]);cmd=body['command_id']
                self.assertEqual(body['params'],dict(query='native first' if i==0 else 'native second',count=2,flag=True))
                conn.sendall(b.ws(b.wire(6,dict(command_id=cmd,task_id='native-'+str(i),state='started'),epoch=7,generation=5)))
                conn.sendall(b.ws(b.wire(32,dict(kind='result',command_id=cmd,task_id='native-'+str(i),text='native complete'),epoch=7,generation=5)))
            peer.stop.wait(1)
        state=self.state_path/'sanitized';state.mkdir(mode=0o700)
        carrier=state/'bridge_flows.json';carrier.write_text(json.dumps(self.doc()));carrier.chmod(0o600)
        peer=b.Peer(self,handler=exchange,token='B'*32);self.peers.append(peer)
        self.policy(name='target.sh',opaque='synthetic_private',**self.connection(peer))
        run=subprocess.run([str(out),str(state),str(self.script.parent),str(self.store),self.record.name,
            str(peer.port),str(self.ca),'B'*32,self.pin],capture_output=True,text=True,timeout=30,
            env=dict(PATH='/usr/bin:/bin',LANG='C.UTF-8',ASAN_OPTIONS='detect_leaks=1:halt_on_error=1',UBSAN_OPTIONS='halt_on_error=1'))
        self.native_outputs.append(dict(stdout=run.stdout,stderr=run.stderr,exit_code=run.returncode))
        self.assertEqual(run.returncode,0,run.stderr)
        self.assertIn('U41 original inputs/TLS/FLOW/owner/K6/reopen pass',run.stdout)


if __name__=='__main__':unittest.main()

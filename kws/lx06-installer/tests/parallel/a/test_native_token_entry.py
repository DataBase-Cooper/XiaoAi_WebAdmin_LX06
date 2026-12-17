"""Normal Web C handler -> original native joint -> real local B16 TLS caps.

Only filesystem paths point to a root-owned temporary host sandbox. Real Web
origin/session/declaration/busy/source gates and a real keeper daemon remain.
No fixture permission macro, Python product service or stub writer/profile.
"""
import ctypes as C,hashlib,importlib.util,json,os,socket,struct,subprocess,selectors,shutil,tempfile,threading,time,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[5]
INSTALLER=ROOT/'kws/lx06-installer'

class NativeTokenEntry(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base=Path(tempfile.mkdtemp(prefix='lx06-native-entry-',dir='/tmp'))
        cls.data=cls.base/'data';cls.apps=cls.data/'apps';cls.uploads=cls.base/'uploads';cls.settings=cls.data/'script-settings';cls.wake=cls.base/'wake';cls.locks=cls.base/'locks';cls.rundir=cls.base/'run';cls.ext=cls.base/'ext';cls.trust=cls.base/'trust';cls.logs=cls.base/'logs'
        for p in (cls.data,cls.apps,cls.uploads,cls.settings,cls.wake,cls.locks,cls.rundir,cls.ext,cls.trust,cls.logs):p.mkdir(mode=0o755 if p in (cls.data,cls.apps,cls.ext,cls.trust,cls.logs) else 0o700)
        cls.session=cls.logs/'sessions';cls.session.write_text('a'*64+'\n');cls.session.chmod(0o600)
        cls.socket=cls.rundir/'keeper.sock'
        robust=INSTALLER/'hooks/robust';native=INSTALLER/'hooks/webd/native-settings';bridge=INSTALLER/'runtime/dialogue-core/bridge';common=INSTALLER/'runtime/common/bridge-contract'
        cls.commands=[]
        paths=dict(APPDIR=cls.uploads,APPPERSIST=cls.apps,APPDATA=cls.data,SESSFILE=cls.session,EXT_DIR=cls.ext,RUNLOGDIR=cls.logs,LX06_SCRIPT_POLICY_DIR=cls.data,LX06_SETTINGS_DIR=cls.settings,LK_SOCKET=cls.socket,APP_TARGET_PERSIST=cls.apps,APP_TARGET_PERSIST_PARENT=cls.data,APP_TARGET_UPLOAD=cls.uploads,APP_TARGET_UPLOAD_PARENT=cls.base,APP_TARGET_META=cls.data,APP_TARGET_META_PARENT=cls.base,APP_TARGET_WAKE=cls.wake,APP_TARGET_LOCKS=cls.locks)
        driver=cls.base/'normal-handler.c'
        driver.write_text('#include "'+str(INSTALLER/'hooks/webd/webd.c')+'"\n__attribute__((visibility("default"))) void native_get(int fd,const char *head){h_extension_schema(fd,"name=target.sh",head);}\n__attribute__((visibility("default"))) void native_post(int fd,const char *head,const char *body){h_extension_action(fd,head,body);}\n')
        sources=[driver,INSTALLER/'hooks/webd/app-target-settings.c',*[native/n for n in ('ctl-config.c','bridge-view.c','declaration-reader.c')],native/'token-sync-b16.c',*[common/n for n in ('caps.c','caps_json.c','describe.c')],*[bridge/n for n in ('wire.c','discovery.c','operation.c','session.c','profile.c')],INSTALLER/'runtime/dialogue-core/adapters/support/xiaozhi/ws_frame.c']
        cls.libfile=cls.base/'normal-handler.so'
        command=['gcc','-std=c11','-O1','-g','-Wall','-Wextra','-Wno-unused-function','-Wno-misleading-indentation','-Wno-sign-compare','-Wno-deprecated-declarations','-fvisibility=hidden','-ffunction-sections','-fdata-sections','-shared','-fPIC','-Wl,--gc-sections,-z,defs','-DLX06_NATIVE_TOKEN_SETTINGS','-DLX06_NATIVE_TARGET_SETTINGS','-I'+str(robust),'-I'+str(native),'-I'+str(bridge),'-I'+str(INSTALLER/'runtime/doubao/src'),'-I'+str(INSTALLER/'hooks/unified/dropbear-2017.75'),'-I'+str(INSTALLER/'hooks/unified/dropbear-2017.75/libtomcrypt/src/headers'),*[f'-D{k}="{v}"' for k,v in paths.items()],*map(str,sources),'-lssl','-lcrypto','-lm','-o',str(cls.libfile)]
        cls.compile(command)
        cls.lib=C.CDLL(str(cls.libfile));cls.lib.native_get.argtypes=[C.c_int,C.c_char_p];cls.lib.native_post.argtypes=[C.c_int,C.c_char_p,C.c_char_p]
        keeper_paths=dict(LK_SOCKET=cls.socket,LK_STATE_DIR=cls.data/'keeper',LK_RUN_DIR=cls.rundir,LK_USER_DIR=cls.data/'users',LK_LOG_DIR=cls.logs,LK_UPLOAD_DIR=cls.uploads,LK_BK_DIR=cls.data/'bk')
        cls.keeper=cls.base/'keeper';cls.compile(['gcc','-std=c11','-O1','-I'+str(robust),*[f'-D{k}="{v}"' for k,v in keeper_paths.items()],str(robust/'keeper.c'),'-o',str(cls.keeper)])
        cls.keeper_log=open(cls.base/'keeper.log','wb');cls.daemon=subprocess.Popen([str(cls.keeper),'daemon'],stdout=cls.keeper_log,stderr=cls.keeper_log)
        cls.addClassCleanup(lambda: (cls.daemon.terminate(),cls.daemon.wait(timeout=5)) if cls.daemon.poll() is None else None)
        for _ in range(100):
            if cls.socket.exists():break
            if cls.daemon.poll() is not None:raise AssertionError('real keeper exited: '+(cls.base/'keeper.log').read_text())
            time.sleep(.02)
        else:raise AssertionError('real keeper socket unavailable')
        cls.cert=cls.trust/'phone.pem';cls.key=cls.trust/'phone.key';cls.wrong_ca=cls.trust/'wrong.pem'
        cls.compile(['openssl','req','-x509','-newkey','rsa:2048','-nodes','-days','1','-keyout',str(cls.key),'-out',str(cls.cert),'-subj','/CN=127.0.0.1','-addext','subjectAltName=IP:127.0.0.1'])
        cls.compile(['openssl','req','-x509','-newkey','rsa:2048','-nodes','-days','1','-keyout',str(cls.trust/'wrong.key'),'-out',str(cls.wrong_ca),'-subj','/CN=untrusted'])
        pub=subprocess.check_output(['openssl','x509','-in',str(cls.cert),'-pubkey','-noout']);der=subprocess.check_output(['openssl','pkey','-pubin','-outform','DER'],input=pub);cls.pin=hashlib.sha256(der).hexdigest()
        module_path=INSTALLER/'tests/parallel/b/test_t267_bridge_profile.py';spec=importlib.util.spec_from_file_location('native_entry_tls_peer',module_path);cls.peer_module=importlib.util.module_from_spec(spec);spec.loader.exec_module(cls.peer_module)
        cls.results=[]
    @classmethod
    def compile(cls,command):
        result=subprocess.run(command,capture_output=True,text=True,timeout=90);item=dict(command=command,exit_code=result.returncode,stdout=result.stdout,stderr=result.stderr);cls.commands.append(item);(cls.base/'commands.json').write_text(json.dumps(cls.commands,indent=2))
        if result.returncode:raise AssertionError(result.stdout+result.stderr)
    @classmethod
    def tearDownClass(cls):
        cls.daemon.terminate();cls.daemon.wait(timeout=5);cls.keeper_log.close();(cls.base/'results.json').write_text(json.dumps(cls.results,indent=2));print('NORMAL_NATIVE_ENTRY_EVIDENCE='+str(cls.base))
    def write(self,p,data,mode=0o600):p.write_bytes(data.encode() if isinstance(data,str) else data);p.chmod(mode)
    def setUp(self):
        self.peers=[]
        for p in (self.apps,self.uploads,self.settings,self.wake,self.locks):
            for item in p.iterdir():item.unlink()
        self.write(self.settings/'.lock',b'');self.write(self.locks/'lx06-ww-mutate.lock',b'');self.write(self.wake/'wakeword.conf',b'');self.write(self.wake/'official_xiaoai',b'1');self.write(self.wake/'official_bind',b'')
        self.token='local_test_token_'+'x'*32;self.values=dict(host='127.0.0.1',port='18765',ca_file=str(self.cert),spki=self.pin,token=self.token,phone_allowlist='phone-one',speaker_allowlist='speaker-one',ordinary='script default')
        fields=[dict(name=k,label=k,type='password' if k=='token' else 'text',maxBytes=2048,**(dict(default='script default') if k=='ordinary' else {})) for k in self.values]
        schema=dict(version=1,title='normal connection',fields=fields,actions=[dict(id='save',label='save',fields=list(self.values))])
        self.source='#!/bin/sh\n# LX06-AUDIO-MODE: phone-bridge\n# LX06-BRIDGE-PROTO: 2.0\n# LX06-PHONE-APPS: doubao\n# LX06-EXIT-DOUBAO: end normal\n# LX06-LOCAL-CHANNEL: normal target\n# 小爱通道唤醒词: official target\n# LX06-RECOGNITION-FIELD: recognition_settings\n# LX06-EXTENSION-BEGIN\n# '+json.dumps(schema)+'\n# LX06-EXTENSION-END\nexit 2\n'
        self.script=self.apps/'target.sh';self.record=self.settings/'target.sh.json';self.write(self.script,self.source)
    def tearDown(self):
        for peer in self.peers:peer.close()
    def head(self,method='GET',ticket=None,origin='http://local',auth=True):
        return (method+' /api/apps/extension HTTP/1.1\r\nHost: local\r\nContent-Type: application/json\r\nOrigin: '+origin+'\r\n'+('Cookie: webd='+'a'*64+'\r\n' if auth else '')+('X-LX06-Entry: '+ticket+'\r\n' if ticket else '')+'\r\n').encode()
    def call(self,body=None,**kwargs):
        left,right=socket.socketpair();right.settimeout(2)
        try:
            if body is None:self.lib.native_get(left.fileno(),self.head(**kwargs))
            else:self.lib.native_post(left.fileno(),self.head('POST',**kwargs),json.dumps(body).encode())
            left.shutdown(socket.SHUT_WR);raw=b''
            while True:
                data=right.recv(65536)
                if not data:break
                raw+=data
        finally:left.close();right.close()
        status=int(raw.split(b' ',2)[1]);parsed=json.loads(raw.split(b'\r\n\r\n',1)[1]);self.assertNotIn(self.token.encode(),raw)
        return status,parsed
    def load(self):
        status,result=self.call();self.assertEqual(status,200,result);self.assertIn('native_token',result);self.assertNotIn('token',result['native_token']['values']);return result['native_token']['ticket']
    def post(self,ticket,values=None,**kw):return self.call(dict(name='target.sh',action='save',values=values or self.values),ticket=ticket,**kw)
    def peer(self,kind='ready'):
        b=self.peer_module
        def exchange(peer,conn):
            opcode,frame=b.read_ws(conn);peer.frames.put((opcode,frame));request=json.loads(frame[48:]);self.assertEqual(request['action'],'caps.request');self.assertEqual(request['script_id'],'target.sh');self.assertEqual(request['wake_source'],'local')
            if kind=='4001':conn.sendall(b.ws(struct.pack('!H',4001),8))
            elif kind=='ready':
                caps=json.loads((INSTALLER/'runtime/common/bridge-contract/caps.fixture.json').read_text());conn.sendall(b.ws(b.wire(32,caps,epoch=request['epoch'])))
            peer.stop.wait(2)
        peer=b.Peer(self,handler=exchange,token=self.token);self.peers.append(peer);self.values['port']=str(peer.port);return peer
    def test_first_save_caps_and_replay_preserves_single_commit_and_dial(self):
        peer=self.peer();ticket=self.load();status,result=self.post(ticket);self.assertEqual(status,200);self.assertTrue(result['ready'],result);self.assertTrue(result['saved']);self.assertEqual(len(peer.requests),1);self.assertEqual(peer.frames.qsize(),1)
        saved=self.record.stat();before=self.record.read_bytes();status,result=self.post(ticket);self.assertEqual(status,409);self.assertEqual(self.record.read_bytes(),before);self.assertEqual(self.record.stat().st_ino,saved.st_ino);self.assertEqual(len(peer.requests),1)
        self.assertEqual(json.loads(before),{k:v for k,v in self.values.items() if k!='ordinary'});self.results.append(dict(case=self.id(),saved_once=True,tls_requests=1,caps_only=True,replay_http=409,second_write=False))
    def test_blank_and_placeholder_reuse_existing_secret_and_preserve_other_records(self):
        for placeholder in ('','@@TOKEN@@'):
            peer=self.peer();initial=dict(self.values,opaque='preserved');self.write(self.record,json.dumps(initial));ticket=self.load();values=dict(self.values,token=placeholder);status,result=self.post(ticket,values);self.assertTrue(result['ready'],result);self.assertEqual(json.loads(self.record.read_bytes()),initial);self.assertEqual(len(peer.requests),1)
        self.results.append(dict(case=self.id(),blank_preserved=True,placeholder_preserved=True,opaque_preserved=True))
    def test_ca_or_pin_refuse_before_bearer_and_no_automatic_redial(self):
        for change in (dict(ca_file=str(self.wrong_ca)),dict(spki='0'*64)):
            peer=self.peer();ticket=self.load();status,result=self.post(ticket,dict(self.values,**change));self.assertTrue(result['saved']);self.assertNotIn('ready',result);self.assertEqual(peer.requests,[]);self.assertEqual(self.post(ticket)[0],409);self.assertEqual(peer.requests,[])
        self.results.append(dict(case=self.id(),settings_saved=True,untrusted_tls_requests=0,replay_refused=True))
    def test_peer_4001_is_fixed_expired_token_feedback_without_retry(self):
        peer=self.peer('4001');ticket=self.load();status,result=self.post(ticket);self.assertEqual(status,200);self.assertEqual(result['code'],4001,result);self.assertTrue(result['saved']);self.assertEqual(len(peer.requests),1);self.assertEqual(self.post(ticket)[0],409)
        self.results.append(dict(case=self.id(),code=4001,tls_requests=1,source_unchanged=self.script.read_text()==self.source))
    def test_partial_unbind_saves_once_without_any_dial(self):
        peer=self.peer();initial=dict(self.values,recognition_settings=json.dumps(dict(channels=dict(official=dict(mode='off')))));self.write(self.record,json.dumps(initial));self.write(self.wake/'official_bind','target.sh\n');self.write(self.wake/'official_bind.tmp','occupied\n');ticket=self.load();values=dict(self.values,phone_allowlist='phone-two');status,result=self.post(ticket,values);self.assertTrue(result['saved'],result);self.assertNotIn('ready',result);self.assertIn('解绑',result['message']);self.assertEqual(peer.requests,[]);self.assertEqual((self.wake/'official_bind').read_text(),'target.sh\n');self.assertEqual(self.post(ticket,values)[0],409)
        self.results.append(dict(case=self.id(),partial_unbind_retained=True,tls_requests=0,replay_refused=True))
    def test_http_disconnect_cancels_caps_without_second_save_or_dial(self):
        peer=self.peer('silent');ticket=self.load();left,right=socket.socketpair()
        body=json.dumps(dict(name='target.sh',action='save',values=self.values)).encode()
        worker=threading.Thread(target=lambda:self.lib.native_post(left.fileno(),self.head('POST',ticket=ticket),body))
        worker.start();peer.frames.get(timeout=5);before=self.record.read_bytes();inode=self.record.stat().st_ino
        start=time.monotonic();right.close();worker.join(timeout=2);left.close()
        self.assertFalse(worker.is_alive(),'normal request disconnect must close the caps loan');self.assertEqual(self.record.read_bytes(),before);self.assertEqual(self.record.stat().st_ino,inode);self.assertEqual(len(peer.requests),1);self.assertEqual(self.post(ticket)[0],409)
        self.results.append(dict(case=self.id(),disconnect_closed_seconds=time.monotonic()-start,settings_committed_once=True,tls_requests=1,replay_refused=True))
    def node_modal(self,mode):
        peer=self.peer(mode);self.write(self.record,json.dumps(self.values))
        node=shutil.which('node') or '/mnt/c/Program Files/WindowsApps/OpenAI.CodexPrimaryRuntime.v26-1112-737-0_26.1112.737.0_x64__3k8sg7r9htsxt/dependencies/node/bin/node.exe'
        def arg(p):
            p=str(p)
            return 'C:/'+p[len('/mnt/c/'):] if node.endswith('.exe') and p.startswith('/mnt/c/') else p
        command=[node,arg(Path(__file__).with_name('native_token_entry.cjs')),arg(INSTALLER/'hooks/webd/index.html'),mode]
        process=subprocess.Popen(command,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,encoding='utf-8');self.addCleanup(lambda:process.kill() if process.poll() is None else None)
        selector=selectors.DefaultSelector();selector.register(process.stdout,selectors.EVENT_READ);calls=[];done=None;deadline=time.monotonic()+30
        try:
            while time.monotonic()<deadline:
                self.assertTrue(selector.select(deadline-time.monotonic()),'original page consumer deadline');line=process.stdout.readline()
                if not line:break
                message=json.loads(line)
                if message.get('done'):done=message;break
                payload=message['payload'];calls.append('save' if payload else 'schema');status,result=self.call(payload,ticket=message['headers'].get('X-LX06-Entry'))
                process.stdin.write(json.dumps(dict(status=status,result=result),ensure_ascii=False)+'\n');process.stdin.flush()
            process.stdin.close();process.wait(timeout=5);error=process.stderr.read();self.assertEqual(process.returncode,0,error);self.assertIsNotNone(done,error)
        finally:
            selector.close();process.stdout.close();process.stderr.close()
        self.assertEqual(calls,['schema','save','schema']);self.assertEqual(len(peer.requests),1);self.results.append(dict(case=self.id(),calls=calls,tls_requests=1,consumer=done))
    def test_original_product_modal_api_to_normal_handler_caps(self):self.node_modal('ready')
    def test_original_product_modal_api_to_normal_handler_4001(self):self.node_modal('4001')
    def test_unsupported_k4_declarations_refuse_original_handler_before_save_or_dial(self):
        cases=[('open {a}','open {b}','official target','peer official'),('normal target','peer local','"小明小明"','小智小智'),('"alpha" OR "beta"','alpha','official target','peer official')]
        for local,peer_local,official,peer_official in cases:
            peer=self.peer();self.write(self.script,self.source.replace('normal target',local).replace('official target',official));self.write(self.apps/'peer.sh',self.source.replace('normal target',peer_local).replace('official target',peer_official))
            status,result=self.call();self.assertEqual(status,409,result);self.assertNotIn('native_token',result);self.assertEqual(self.post('f'*64)[0],409);self.assertFalse(self.record.exists());self.assertEqual(peer.requests,[])
        self.results.append(dict(case=self.id(),declaration_classes=3,original_get_post_refused=True,settings_created=False,tls_requests=0))
    def test_original_origin_session_busy_and_changed_source_refuse_save(self):
        peer=self.peer();ticket=self.load();self.assertEqual(self.post(ticket,origin='https://foreign')[0],403);self.assertEqual(self.post(ticket,auth=False)[0],401);self.assertFalse(self.record.exists());self.write(self.data/'.deploy.lock','target.sh\n');self.assertEqual(self.post(ticket)[0],409);(self.data/'.deploy.lock').unlink();self.write(self.script,self.source+'# changed revision\n');self.assertEqual(self.post(ticket)[0],409);self.assertFalse(self.record.exists());self.assertEqual(peer.requests,[])
        self.results.append(dict(case=self.id(),origin_session_busy_source_enforced=True,settings_unchanged=True,tls_requests=0))

if __name__=='__main__':unittest.main(verbosity=2)

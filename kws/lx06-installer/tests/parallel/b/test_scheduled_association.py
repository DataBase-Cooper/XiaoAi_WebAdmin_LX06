"""Original scheduled ACK/TASK association and readonly K6 observation.

Actual loopback TLS and fixed-session owner; TASK is never a terminal event.
"""
import ctypes as C
import hashlib,json,os,queue,shlex,subprocess,tempfile,unittest
from pathlib import Path
from copy import deepcopy
import test_compact_scheduled_flow as prior
import test_t268d_schedule_session as old
ROOT=Path(__file__).resolve().parents[5]
INSTALLER=ROOT/'kws/lx06-installer';BRIDGE=INSTALLER/'runtime/dialogue-core/bridge'
CONTRACT=INSTALLER/'runtime/common/bridge-contract';DRAFT=ROOT/'docs/plan/parallel-evidence/a/settings-draft'
WEB=INSTALLER/'hooks/webd';VENDOR=INSTALLER/'hooks/unified/dropbear-2017.75'
class ScheduledAssociation(unittest.TestCase):
    setUp=old.ScheduleSession.setUp
    tearDown=old.ScheduleSession.tearDown
    until=old.ScheduleSession.until
    get=old.ScheduleSession.get
    start=old.ScheduleSession.start
    dispatch=old.ScheduleSession.dispatch
    create=prior.CompactScheduledFlow.create
    reset_case=prior.CompactScheduledFlow.reset_case
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory(prefix='lx06-compact-execute-',dir='/var/tmp')
        cls.addClassCleanup(cls.tmp.cleanup);work=Path(cls.tmp.name)
        cls.cert,cls.key=work/'cert.pem',work/'key.pem'
        subprocess.run(['openssl','req','-x509','-newkey','rsa:2048','-nodes','-days','1',
            '-subj','/CN=LX06 TEST FIXTURE','-addext','subjectAltName=IP:127.0.0.1',
            '-keyout',str(cls.key),'-out',str(cls.cert)],capture_output=True,check=True)
        pub=subprocess.run(['openssl','x509','-in',str(cls.cert),'-pubkey','-noout'],capture_output=True,check=True).stdout
        der=subprocess.run(['openssl','pkey','-pubin','-outform','DER'],input=pub,capture_output=True,check=True).stdout
        cls.pin=hashlib.sha256(der).digest()
        evidence=Path(os.environ.get('LX06_SCHEDULED_ASSOCIATION_EVIDENCE',work/'evidence'));evidence.mkdir(parents=True,exist_ok=True)
        sources=[DRAFT/n for n in ('extension-objects.c','ctl-config.c','schedule-hash.c','schedule-compact-directory.c')]
        sources += [VENDOR/'libtomcrypt/src/hashes/sha2/sha256.c',INSTALLER/'runtime/common/unicode-nfc.c']
        sources += [CONTRACT/n for n in ('caps.c','caps_json.c','describe.c')]
        sources += [BRIDGE/n for n in ('object_flow.c','object_schedule.c','object_schedule_compact.c','schedule_state_owner.c','schedule_state_catalogue.c','wire.c','discovery.c','operation.c',
            'profile.c','schedule_calendar.c','schedule.c','schedule_policy.c','schedule_run.c','inbox_store.c',
            'result_inbox.c','result_delivery.c','schedule_session.c','schedule_session_run.c','schedule_owner.c',
            'flow_session.c','flow_session_log.c','flow_owner_store.c','flow_owner_handoff.c','flow_session_ledger.c',
            'flow.c','flow_journal.c','system_op.c','system_file.c','session.c')]
        sources += [BRIDGE/'../adapters/support/xiaozhi/ws_frame.c',Path(__file__).parent/'shared/scheduled_association_fixture.c']
        flags=['gcc','-std=c11','-Wall','-Wextra','-Werror','-Wno-unused-function','-Wno-deprecated-declarations',
            '-Wno-misleading-indentation','-O2','-fPIC','-fstack-usage','-DLX06_EXTENSION_OBJECTS_FIXTURE',
            '-DLX06_SETTINGS_DRAFT_FIXTURE','-DLX06_INTERACTIVE_FLOW_FIXTURE','-DARGTYPE=4',
            '-I'+str(WEB),'-I'+str(DRAFT),'-I'+str(VENDOR),'-I'+str(VENDOR/'libtomcrypt/src/headers')]
        if os.environ.get('LX06_SCHEDULED_ASSOCIATION_UBSAN')=='1':flags+=['-fsanitize=undefined','-fno-sanitize-recover=all']
        dependencies=[];objects=[]
        for i,source in enumerate(sources):
            label=str(i);obj=work/(label+'.o');dep=evidence/(label+'.d')
            command=flags+['-MD','-MF',str(dep),'-c',str(source),'-o',str(obj)]
            p=subprocess.run(command,capture_output=True,text=True,timeout=120)
            (evidence/(label+'-command.json')).write_text(json.dumps(command,indent=2)+'\n')
            (evidence/(label+'-build.log')).write_text(p.stdout+p.stderr)
            if p.returncode:raise AssertionError(p.stderr)
            (evidence/(label+'.su')).write_text(obj.with_suffix('.su').read_text())
            entries=[]
            for value in shlex.split(dep.read_text().replace('\\\n',' ').split(':',1)[1]):
                path=Path(value).resolve();data=path.read_bytes();digest=hashlib.sha256(data).hexdigest()
                dest=evidence/'inputs'/digest;dest.parent.mkdir(exist_ok=True)
                if not dest.exists():dest.write_bytes(data)
                entries.append(dict(path=str(path),sha256=digest,bytes=len(data)))
            dependencies.append(dict(source=str(source),inputs=entries));objects.append(obj)
        binary=work/'consumer.so';command=flags+['-shared']+list(map(str,objects))+['-Wl,--wrap=fsync','-lssl','-lcrypto','-o',str(binary)]
        p=subprocess.run(command,capture_output=True,text=True,timeout=120)
        (evidence/'link-command.json').write_text(json.dumps(command,indent=2)+'\n');(evidence/'link.log').write_text(p.stdout+p.stderr)
        if p.returncode:raise AssertionError(p.stderr)
        (evidence/'dependencies.json').write_text(json.dumps(dependencies,indent=2)+'\n')
        (evidence/'binary.json').write_text(json.dumps(dict(sha256=hashlib.sha256(binary.read_bytes()).hexdigest(),runtime_authorized=False))+'\n')
        import shutil
        shutil.copy2(binary,evidence/'consumer.so')
        for obj in objects:shutil.copy2(obj,evidence/obj.name)
        cls.lib=C.CDLL(str(binary));cls.lib.b30_new.restype=C.c_void_p;cls.lib.b30_new.argtypes=[C.c_char_p]
        for name,args in dict(dial=[C.c_uint,C.c_char_p,C.c_char_p,C.c_void_p,C.c_void_p,C.c_size_t],
            start=[C.c_int],dispatch=[C.c_uint,C.c_int],poll=[C.c_int],pump=[],sync=[],get=[C.c_uint],free=[]).items():
            getattr(cls.lib,'b30_'+name).argtypes=[C.c_void_p,*args]
        for name,args in dict(sf_reap=[],sf_retire=[C.c_int],cf_reopen=[],aa_arm=[C.c_int,C.c_int,C.c_int],aa_get=[C.c_uint],aa_direct=[],aa_deliver=[],aa_observe=[C.c_uint,C.c_int],aa_reopen_block=[]).items():
            getattr(cls.lib,name).argtypes=[C.c_void_p,*args]

    def live(self,variant=None,ack=True):
        self.create(steps=2);caps=deepcopy(self.caps)
        def exchange(peer,conn):
            peer.frames.put(old.read_ws(conn));conn.sendall(old.ws(old.wire(32,caps)))
            for number in (1,2):
                opcode,frame=old.read_ws(conn);peer.frames.put((opcode,frame));command=json.loads(frame[48:])['command_id']
                if ack:conn.sendall(old.ws(old.wire(6,dict(command_id=command,task_id='real-'+str(number),state='started'),generation=5)))
                while not peer.stop.is_set():
                    try:action=self.control.get(timeout=.05)
                    except queue.Empty:continue
                    value=dict(kind='result',command_id=command,task_id='real-'+str(number),epoch=7,app_version='real-app-1',hook_version='real-hook-1',text='真实原TASK结果',json={'marker':'observed'})
                    if variant=='task':value['task_id']='unbound-task'
                    if variant=='command':value['command_id']='01939000-0000-7000-8000-999999999999'
                    if variant=='epoch':value['epoch']=8
                    if variant=='notify':value['kind']='notify'
                    if action=='task':conn.sendall(old.ws(old.wire(45,value,generation=5)))
                    elif action=='ready':
                        conn.sendall(old.ws(old.wire(32,dict(kind='result',command_id=command,task_id='real-'+str(number),text='actual step complete'),generation=5)));break
                    else:raise AssertionError(action)
                else:return
            peer.frames.put(('closed',conn.recv(1)))
        peer=old.Peer(self,handler=exchange);self.peers.append(peer);request=old.encoded(old.envelope())
        self.assertEqual(self.lib.b30_dial(self.f,peer.port,str(self.cert).encode(),old.TOKEN.encode(),self.pin,request,len(request)),1)
        self.until(lambda r:r==1);peer.frames.get(timeout=1);self.assertEqual(self.start(),1);return peer

    def task(self,number=1,ack=True):
        self.assertEqual(self.dispatch(number),2)
        if ack:self.until(lambda r:r==2)
        self.control.put('task');self.until(lambda r:r==4)

    def finish_step(self,last=False):
        self.control.put('ready');self.until(lambda r:r==3)
        self.assertEqual(self.lib.b30_poll(self.f,0),3)
        self.assertEqual(self.lib.sf_reap(self.f),1)
        self.assertEqual(self.lib.b30_poll(self.f,0),4 if last else 1)

    def test_two_actual_ack_task_associations_survive_append_and_reopen_k6_observation(self):
        peer=self.live();self.assertEqual(self.lib.aa_direct(self.f),-1)
        self.task();self.assertEqual((self.lib.aa_get(self.f,0),self.lib.aa_get(self.f,1)),(1,1))
        self.assertEqual((self.lib.aa_get(self.f,3),self.lib.aa_get(self.f,4),self.get(9),self.get(6)),(0,0,3,2))
        self.assertEqual(self.lib.aa_observe(self.f,0,0),1);self.assertEqual(self.lib.aa_reopen_block(self.f),-1)
        self.finish_step();self.task(2)
        self.assertEqual(self.lib.aa_get(self.f,0),1)
        self.assertEqual(self.lib.aa_observe(self.f,0,0),1);self.assertEqual(self.lib.aa_observe(self.f,1,0),1)
        self.finish_step(True);self.assertEqual(self.lib.b30_sync(self.f),1);self.assertEqual(self.lib.sf_retire(self.f,0),1)
        self.assertEqual((self.get(1),self.get(4),self.get(9),self.get(15)),(2,3,0,1))
        print('actual TLS ACK/TASK per step -> original owner association -> original K6 -> READY and waitpid; both known identities retained after next PREPARE; readonly original Ledger observation only',flush=True)

    def test_exact_duplicate_is_readonly_and_conflicting_identities_never_match(self):
        self.live();self.task();state=Path(self.state.name);before={str(p):p.read_bytes() for p in (state/'stores').iterdir() if p.is_file()}
        self.control.put('task');self.until(lambda r:r==4)
        self.assertEqual((self.lib.aa_get(self.f,0),self.lib.aa_get(self.f,2),self.get(4)),(1,0,1))
        self.assertEqual(before,{str(p):p.read_bytes() for p in (state/'stores').iterdir() if p.is_file()})
        for bad in range(1,7):self.assertEqual(self.lib.aa_observe(self.f,0,bad),-1)
        self.assertEqual((self.get(1),self.get(9),self.lib.aa_get(self.f,3)),(1,3,0))

    def test_missing_original_k6_is_unresolved_even_with_known_durable_owner(self):
        self.live();self.assertEqual(self.lib.aa_arm(self.f,0,0,1),1);self.task()
        self.assertEqual(self.lib.aa_get(self.f,0),1);self.assertEqual(self.lib.aa_observe(self.f,0,0),0)
        self.assertEqual(self.lib.aa_deliver(self.f),1);self.assertEqual(self.lib.aa_observe(self.f,0,0),1)
        self.assertEqual((self.get(1),self.get(9),self.lib.aa_get(self.f,3)),(1,3,0))

    def test_unbound_or_wrong_task_command_epoch_and_notify_never_associate(self):
        for variant,ack in [(None,False),('task',True),('command',True),('epoch',True),('notify',True)]:
            with self.subTest(variant=variant,ack=ack):
                self.live(variant,ack);self.assertEqual(self.dispatch(1),2)
                if ack:self.until(lambda r:r==2)
                state=Path(self.state.name);before={str(p):p.read_bytes() for p in (state/'stores').iterdir() if p.is_file()}
                self.control.put('task');self.until(lambda r:r==4)
                self.assertEqual(self.lib.aa_get(self.f,0),-1);self.assertEqual(self.get(4),0)
                self.assertEqual(before,{str(p):p.read_bytes() for p in (state/'stores').iterdir() if p.is_file()})
                self.assertEqual((self.get(1),self.get(9)),(1,3));self.reset_case()

    def test_each_owner_fsync_ambiguity_keeps_original_claim_without_receipt_or_replay(self):
        for fault in (1,2):
            with self.subTest(fault=fault):
                self.live();self.lib.aa_arm(self.f,fault,0,0);self.task()
                self.assertEqual((self.lib.aa_get(self.f,0),self.get(12),self.get(13),self.get(9),self.get(4)),(-1,1,1,3,0))
                self.assertEqual(self.lib.sf_retire(self.f,0),-1);self.assertEqual(self.get(1),1);self.reset_case()

    def test_source_caps_ticket_and_scheduler_revocation_during_durable_write_keep_holds(self):
        for bad in range(1,9):
            with self.subTest(bad=bad):
                self.live();self.lib.aa_arm(self.f,0,bad,0);self.task()
                self.assertEqual(self.lib.aa_get(self.f,0),-1);self.assertEqual(self.get(4),0)
                self.assertEqual((self.get(12),self.get(13),self.get(9),self.get(1)),(1,1,3,1));self.reset_case()

if __name__=='__main__':unittest.main()

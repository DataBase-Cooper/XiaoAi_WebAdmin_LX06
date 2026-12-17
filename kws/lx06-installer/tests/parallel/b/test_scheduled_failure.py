"""Actual compact directory -> typed saved FLOW -> fixed-session TLS -> K6.

Host consumer evidence only; full FLOW allocations and device RSS remain open.
"""
import ctypes as C
import hashlib
import json
import os
from pathlib import Path
import shlex
import subprocess
import tempfile
import unittest
import queue
from copy import deepcopy
import test_compact_scheduled_flow as prior
import test_scheduled_turnover as turnover
import test_t268d_schedule_session as old

ROOT=Path(__file__).resolve().parents[5]
INSTALLER=ROOT/'kws/lx06-installer';BRIDGE=INSTALLER/'runtime/dialogue-core/bridge'
CONTRACT=INSTALLER/'runtime/common/bridge-contract';DRAFT=ROOT/'docs/plan/parallel-evidence/a/settings-draft'
WEB=INSTALLER/'hooks/webd';VENDOR=INSTALLER/'hooks/unified/dropbear-2017.75'

class ScheduledFailure(unittest.TestCase):
    setUp=old.ScheduleSession.setUp
    tearDown=old.ScheduleSession.tearDown
    live=old.ScheduleSession.live
    get=old.ScheduleSession.get
    until=old.ScheduleSession.until
    start=old.ScheduleSession.start
    dispatch=old.ScheduleSession.dispatch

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
        evidence=Path(os.environ.get('LX06_SCHEDULED_FAILURE_EVIDENCE',work/'evidence'));evidence.mkdir(parents=True,exist_ok=True)
        sources=[DRAFT/n for n in ('extension-objects.c','ctl-config.c','schedule-hash.c','schedule-compact-directory.c')]
        sources += [VENDOR/'libtomcrypt/src/hashes/sha2/sha256.c',INSTALLER/'runtime/common/unicode-nfc.c']
        sources += [CONTRACT/n for n in ('caps.c','caps_json.c','describe.c')]
        sources += [BRIDGE/n for n in ('object_flow.c','object_schedule.c','object_schedule_compact.c','schedule_state_owner.c','schedule_state_catalogue.c','wire.c','discovery.c','operation.c',
            'profile.c','schedule_calendar.c','schedule.c','schedule_policy.c','schedule_run.c','inbox_store.c',
            'result_inbox.c','result_delivery.c','schedule_session.c','schedule_session_run.c','schedule_owner.c',
            'flow_session.c','flow_session_log.c','flow_owner_store.c','flow_owner_handoff.c','flow_session_ledger.c',
            'flow.c','flow_journal.c','system_op.c','system_file.c','session.c')]
        sources += [BRIDGE/'../adapters/support/xiaozhi/ws_frame.c',Path(__file__).parent/'shared/scheduled_failure_fixture.c']
        flags=['gcc','-std=c11','-Wall','-Wextra','-Werror','-Wno-unused-function','-Wno-deprecated-declarations',
            '-Wno-misleading-indentation','-O2','-fPIC','-fstack-usage','-DLX06_EXTENSION_OBJECTS_FIXTURE',
            '-DLX06_SETTINGS_DRAFT_FIXTURE','-DLX06_INTERACTIVE_FLOW_FIXTURE','-DARGTYPE=4',
            '-I'+str(WEB),'-I'+str(DRAFT),'-I'+str(VENDOR),'-I'+str(VENDOR/'libtomcrypt/src/headers')]
        if os.environ.get('LX06_SCHEDULED_FAILURE_UBSAN')=='1':flags+=['-fsanitize=undefined','-fno-sanitize-recover=all']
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
        cls.lib=C.CDLL(str(binary));cls.lib.b30_new.restype=C.c_void_p;cls.lib.b30_new.argtypes=[C.c_char_p]
        for name,args in dict(dial=[C.c_uint,C.c_char_p,C.c_char_p,C.c_void_p,C.c_void_p,C.c_size_t],
            start=[C.c_int],dispatch=[C.c_uint,C.c_int],poll=[C.c_int],pump=[],sync=[],get=[C.c_uint],free=[]).items():
            getattr(cls.lib,'b30_'+name).argtypes=[C.c_void_p,*args]
        for name,args in dict(sf_reap=[],sf_retire=[C.c_int],cf_discard=[],cf_mutate=[C.c_uint],cf_old_release=[],cf_partial=[],cf_reopen=[],cf_next_connection=[],cf_prepare_next=[C.c_int],cf_start_next=[C.c_int],cf_identity=[C.c_uint],cf_reopen_second=[],cf_legacy=[],su_defer=[C.c_int,C.c_int],su_allow=[C.c_int],su_reopen=[],su_damage=[C.c_uint],su_pending=[],su_backoff=[],su_codec=[],ff_arm=[C.c_int,C.c_int],ff_get=[C.c_uint],ff_poll=[],ff_retire=[C.c_int],ff_reopen=[],ff_direct=[]).items():
            getattr(cls.lib,name).argtypes=[C.c_void_p,*args]
        for name in ('ff_text','ff_code'):
            getattr(cls.lib,name).argtypes=[C.c_void_p];getattr(cls.lib,name).restype=C.c_char_p


    create=prior.CompactScheduledFlow.create
    reset_case=prior.CompactScheduledFlow.reset_case

    complete=turnover.ScheduledTurnover.complete
    MESSAGE='今天额度已用完，请明天再试。'

    def failing_peer(self,audible=True,code='quota_exhausted',message=MESSAGE,fail_step=2):
        self.create(steps=2,audible=audible);caps=deepcopy(self.caps)
        def exchange(peer,conn):
            peer.frames.put(old.read_ws(conn));conn.sendall(old.ws(old.wire(32,caps)))
            for number in range(1,fail_step+1):
                opcode,frame=old.read_ws(conn);peer.frames.put((opcode,frame));command=json.loads(frame[48:])['command_id']
                conn.sendall(old.ws(old.wire(6,dict(command_id=command,task_id='real-'+str(number),state='started'),generation=5)))
                while not peer.stop.is_set():
                    try:action=self.control.get(timeout=.05);break
                    except queue.Empty:continue
                else:return
                self.assertEqual(action,'ready' if number<fail_step else 'failure')
                value=dict(command_id=command,task_id='real-'+str(number))
                if number<fail_step:value.update(kind='result',text='first actual step complete');kind=32
                else:value.update(code=code,msg=message);kind=40
                conn.sendall(old.ws(old.wire(kind,value,generation=5)))
            peer.frames.put(('closed',conn.recv(1)))
        peer=old.Peer(self,handler=exchange);self.peers.append(peer);request=old.encoded(old.envelope())
        self.assertEqual(self.lib.b30_dial(self.f,peer.port,str(self.cert).encode(),old.TOKEN.encode(),self.pin,request,len(request)),1)
        self.until(lambda r:r==1);self.assertEqual(json.loads(peer.frames.get(timeout=1)[1][48:])['action'],'caps.request')
        self.assertEqual(self.start(),1);return peer

    def observed(self,fault=0,bad=0,audible=True,fail_step=2,message=MESSAGE):
        peer=self.failing_peer(audible=audible,fail_step=fail_step,message=message);self.assertEqual(self.lib.ff_direct(self.f),-1)
        self.assertEqual(self.lib.ff_arm(self.f,fault,bad),1)
        if fail_step==2:self.complete(1,False)
        self.assertEqual(self.dispatch(fail_step),2);self.until(lambda r:r==2);self.control.put('failure');self.until(lambda r:r==-2)
        self.assertEqual(self.lib.ff_get(self.f,1),1);return peer

    def test_real_second_step_error_original_chinese_aggregate_and_actual_reap_before_failure_retirement(self):
        for audible in (True,False):
            with self.subTest(audible=audible):
                peer=self.observed(audible=audible)
                self.assertEqual(self.lib.ff_get(self.f,0),1)
                self.assertEqual((self.get(1),self.get(2),self.get(3),self.get(4),self.get(9),self.get(10)),(2,10,5,1,3,1))
                self.assertEqual(self.lib.ff_text(self.f).decode(),self.MESSAGE);self.assertEqual(self.lib.ff_code(self.f),b'quota_exhausted')
                self.assertEqual((self.lib.ff_get(self.f,5),self.lib.ff_get(self.f,6),self.get(11)),(1,int(audible),1))
                self.assertEqual(self.lib.sf_retire(self.f,0),-1);self.assertEqual(self.lib.ff_retire(self.f,0),-1)
                self.assertEqual(self.lib.ff_poll(self.f),3);self.assertEqual(self.get(9),3)
                self.assertEqual(self.lib.sf_reap(self.f),1);self.assertEqual(self.lib.ff_poll(self.f),5)
                self.assertEqual(self.lib.ff_retire(self.f,0),1)
                self.assertEqual((self.get(2),self.get(9),self.get(10),self.get(4)),(11,0,0,1))
                frames=[peer.frames.get(timeout=1) for _ in range(3)]
                self.assertEqual(frames[-1],('closed',b''));self.assertEqual(len({json.loads(x[1][48:])['command_id'] for x in frames[:2]}),2)
                self.assertEqual(self.lib.ff_reopen(self.f),115);self.assertEqual(self.lib.ff_direct(self.f),-1)
                print('actual second-step ERROR quota_exhausted; original Chinese msg retained in scheduled', 'audible' if audible else 'silent', 'aggregate; schema12 failure distinct; waitpid and closed original profile before both source releases',flush=True)
                self.reset_case()

    def test_first_step_failure_retains_partial_prefix_and_empty_quota_text_is_not_invented(self):
        self.observed(fail_step=1,message='');self.assertEqual(self.lib.ff_get(self.f,0),1)
        self.assertEqual((self.lib.ff_get(self.f,8),self.lib.ff_get(self.f,9)),(0,2))
        self.assertEqual(self.lib.ff_text(self.f),b'');self.assertEqual(self.lib.ff_code(self.f),b'quota_exhausted')
        self.assertEqual(self.lib.ff_get(self.f,7),7)
        self.assertEqual(self.lib.ff_poll(self.f),3);self.assertEqual(self.lib.sf_reap(self.f),1);self.assertEqual(self.lib.ff_poll(self.f),5)
        self.assertEqual(self.lib.ff_retire(self.f,0),1);self.assertEqual(self.lib.ff_reopen(self.f),115)

    def test_witness_and_retirement_recheck_owner_scheduler_fingerprint_and_current_reap_after_write(self):
        for mode in (401,402,403):
            with self.subTest(witness=mode):
                self.observed(fault=-mode);self.assertEqual(self.lib.ff_get(self.f,0),-1)
                self.assertEqual((self.get(9),self.get(10),self.get(13)),(3,1,1));self.reset_case()
        for mode in (301,302,303):
            with self.subTest(retirement=mode):
                self.observed();self.assertEqual(self.lib.ff_poll(self.f),3);self.assertEqual(self.lib.sf_reap(self.f),1)
                self.assertEqual(self.lib.ff_poll(self.f),5);self.assertEqual(self.lib.ff_retire(self.f,-mode),-1)
                self.assertEqual((self.get(9),self.get(10),self.get(13)),(3,1,1));self.reset_case()

    def test_original_terminal_fingerprint_owner_state_and_k6_are_mandatory(self):
        for bad in (1,2,3,4):
            with self.subTest(bad=bad):
                self.observed(bad=bad);self.assertEqual(self.lib.ff_get(self.f,0),-1)
                self.assertEqual((self.get(9),self.get(10)),(3,1));self.assertEqual(self.lib.ff_retire(self.f,0),-1)
                self.assertEqual(self.lib.ff_direct(self.f),-1);self.reset_case()

    def test_ack_then_original_preemption_stays_unknown_without_failure_receipt(self):
        self.failing_peer();self.assertEqual(self.lib.ff_arm(self.f,0,0),1);self.complete(1,False)
        self.assertEqual(self.dispatch(2),2);self.until(lambda r:r==2)
        self.assertEqual(self.lib.b30_poll(self.f,1),3)
        self.assertEqual((self.get(3),self.get(4),self.get(9),self.get(10)),(4,0,3,1))
        self.assertEqual(self.lib.ff_direct(self.f),-1);self.assertEqual(self.lib.ff_retire(self.f,0),-1)

    def test_each_aggregate_scheduler_and_witness_ambiguous_write_retains_original_claim(self):
        for fault in range(1,7):
            with self.subTest(fsync=fault):
                self.observed(fault=fault);self.assertEqual(self.lib.ff_get(self.f,0),-1)
                self.assertEqual((self.get(1),self.get(9),self.get(10)),(2,3,1))
                self.assertEqual(self.lib.sf_reap(self.f),1)
                phase=self.lib.ff_reopen(self.f);self.assertIn(phase,(14,15,105))
                self.assertEqual(self.lib.ff_retire(self.f,0),-1);self.assertEqual(self.lib.ff_direct(self.f),-1)
                print('failure publication fsync',fault,'readonly original prefix',phase,'all holds retained',flush=True);self.reset_case()

    def test_failure_retirement_write_ambiguity_never_releases_or_becomes_success(self):
        for fault in (1,2):
            with self.subTest(fsync=fault):
                self.observed();self.assertEqual(self.lib.ff_get(self.f,0),1)
                self.assertEqual(self.lib.ff_poll(self.f),3);self.assertEqual(self.lib.sf_reap(self.f),1);self.assertEqual(self.lib.ff_poll(self.f),5)
                self.assertEqual(self.lib.ff_retire(self.f,fault),-1)
                self.assertEqual((self.get(9),self.get(10)),(3,1));self.assertEqual(self.lib.ff_reopen(self.f),105 if fault==1 else 115)
                self.assertEqual(self.lib.sf_retire(self.f,0),-1);self.assertEqual(self.lib.ff_retire(self.f,0),-1);self.reset_case()

if __name__=='__main__':unittest.main()

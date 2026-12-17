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
import test_t268d_schedule_session as old

ROOT=Path(__file__).resolve().parents[5]
INSTALLER=ROOT/'kws/lx06-installer';BRIDGE=INSTALLER/'runtime/dialogue-core/bridge'
CONTRACT=INSTALLER/'runtime/common/bridge-contract';DRAFT=ROOT/'docs/plan/parallel-evidence/a/settings-draft'
WEB=INSTALLER/'hooks/webd';VENDOR=INSTALLER/'hooks/unified/dropbear-2017.75'

class ScheduledTurnover(unittest.TestCase):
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
        evidence=Path(os.environ.get('LX06_SCHEDULED_TURNOVER_EVIDENCE',work/'evidence'));evidence.mkdir(parents=True,exist_ok=True)
        sources=[DRAFT/n for n in ('extension-objects.c','ctl-config.c','schedule-hash.c','schedule-compact-directory.c')]
        sources += [VENDOR/'libtomcrypt/src/hashes/sha2/sha256.c',INSTALLER/'runtime/common/unicode-nfc.c']
        sources += [CONTRACT/n for n in ('caps.c','caps_json.c','describe.c')]
        sources += [BRIDGE/n for n in ('object_flow.c','object_schedule.c','object_schedule_compact.c','schedule_state_owner.c','schedule_state_catalogue.c','wire.c','discovery.c','operation.c',
            'profile.c','schedule_calendar.c','schedule.c','schedule_policy.c','schedule_run.c','inbox_store.c',
            'result_inbox.c','result_delivery.c','schedule_session.c','schedule_session_run.c','schedule_owner.c',
            'flow_session.c','flow_session_log.c','flow_owner_store.c','flow_owner_handoff.c','flow_session_ledger.c',
            'flow.c','flow_journal.c','system_op.c','system_file.c','session.c')]
        sources += [BRIDGE/'../adapters/support/xiaozhi/ws_frame.c',Path(__file__).parent/'shared/scheduled_turnover_fixture.c']
        flags=['gcc','-std=c11','-Wall','-Wextra','-Werror','-Wno-unused-function','-Wno-deprecated-declarations',
            '-Wno-misleading-indentation','-O2','-fPIC','-fstack-usage','-DLX06_EXTENSION_OBJECTS_FIXTURE',
            '-DLX06_SETTINGS_DRAFT_FIXTURE','-DLX06_INTERACTIVE_FLOW_FIXTURE','-DARGTYPE=4',
            '-I'+str(WEB),'-I'+str(DRAFT),'-I'+str(VENDOR),'-I'+str(VENDOR/'libtomcrypt/src/headers')]
        if os.environ.get('LX06_SCHEDULED_TURNOVER_UBSAN')=='1':flags+=['-fsanitize=undefined','-fno-sanitize-recover=all']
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
        for name,args in dict(sf_reap=[],sf_retire=[C.c_int],cf_discard=[],cf_mutate=[C.c_uint],cf_old_release=[],cf_partial=[],cf_reopen=[],cf_next_connection=[],cf_prepare_next=[C.c_int],cf_start_next=[C.c_int],cf_identity=[C.c_uint],cf_reopen_second=[],cf_legacy=[]).items():
            getattr(cls.lib,name).argtypes=[C.c_void_p,*args]


    create=prior.CompactScheduledFlow.create
    reset_case=prior.CompactScheduledFlow.reset_case

    def complete(self,ticket=1,last=True):
        before=self.get(4);self.assertEqual(self.dispatch(ticket),2);self.until(lambda r:r==2)
        self.assertEqual((self.get(4),self.get(9)),(before,3))
        self.assertEqual(self.lib.sf_retire(self.f,0),-1)
        self.control.put('ready');self.until(lambda r:r==3)
        self.assertEqual(self.lib.b30_poll(self.f,0),3);self.assertEqual(self.lib.sf_retire(self.f,0),-1)
        self.assertEqual(self.lib.sf_reap(self.f),1)
        self.assertEqual(self.lib.b30_poll(self.f,0),4 if last else 1)

    def first(self,steps=1):
        peer=self.live(steps=steps);self.assertEqual(self.start(),1)
        for ticket in range(1,steps+1):self.complete(ticket,ticket==steps)
        self.assertEqual(self.lib.b30_sync(self.f),1);self.assertEqual(self.lib.sf_retire(self.f,0),1)
        self.assertEqual((self.get(2),self.get(3),self.get(9),self.get(10)),(8,5,0,0));return peer

    def images(self):
        path=Path(self.state.name)/'stores'
        return [(path/name).read_bytes() for name in ('flow-journal.v1','flow-owner.v1')]

    def next_connection(self,steps=1):
        self.assertEqual(self.lib.cf_next_connection(self.f),1);caps=deepcopy(self.caps)
        def exchange(peer,conn):
            peer.frames.put(old.read_ws(conn));conn.sendall(old.ws(old.wire(32,caps,epoch=8)))
            for number in range(1,steps+1):
                opcode,frame=old.read_ws(conn);peer.frames.put((opcode,frame))
                command=json.loads(frame[48:])['command_id']
                conn.sendall(old.ws(old.wire(6,dict(command_id=command,task_id='next-'+str(number),state='started'),epoch=8,generation=6)))
                while not peer.stop.is_set():
                    try:action=self.control.get(timeout=.05);break
                    except queue.Empty:continue
                else:return
                if action=='disconnect':return
                self.assertEqual(action,'ready')
                conn.sendall(old.ws(old.wire(32,dict(kind='result',command_id=command,task_id='next-'+str(number),text='second day '+str(number)),epoch=8,generation=6)))
            while not peer.stop.wait(.01):pass
        peer=old.Peer(self,handler=exchange);self.peers.append(peer);request=old.encoded(old.envelope(epoch=8))
        self.assertEqual(self.lib.b30_dial(self.f,peer.port,str(self.cert).encode(),old.TOKEN.encode(),self.pin,request,len(request)),1)
        self.until(lambda r:r==1);self.assertEqual(json.loads(peer.frames.get(timeout=1)[1][48:])['action'],'caps.request');return peer

    def test_second_actual_calendar_occurrence_new_ids_both_durable_files_and_real_steps(self):
        first=self.first(2);old_images=self.images();second=self.next_connection(2)
        self.assertEqual(self.lib.cf_prepare_next(self.f,0),1)
        self.assertEqual(self.images(),old_images)
        self.assertEqual((self.get(3),self.get(4),self.get(9),self.get(21)),(1,1,0,1))
        self.assertEqual(self.lib.cf_legacy(self.f),-1)
        self.assertEqual(self.lib.cf_start_next(self.f,0),1)
        self.assertEqual((self.get(2),self.get(3),self.get(9),self.get(14),self.get(22),self.get(1)),(5,2,3,2,2,2))
        self.assertTrue(all(a!=b for a,b in zip(self.images(),old_images)))
        self.complete(3,False);self.complete(4);self.assertEqual(self.lib.b30_sync(self.f),1)
        self.assertEqual(self.lib.sf_retire(self.f,0),1)
        self.assertEqual((self.get(2),self.get(3),self.get(9),self.get(14),self.get(24)),(8,5,0,2,2))
        one=[json.loads(first.frames.get(timeout=1)[1][48:]) for _ in range(2)]
        two=[json.loads(second.frames.get(timeout=1)[1][48:]) for _ in range(2)]
        self.assertEqual([v['epoch'] for v in one+two],[7,7,8,8])
        self.assertEqual([v['script_id'] for v in two],['b.sh']*2)
        self.assertEqual([v['params']['query'] for v in two],['actual typed\nquery']*2)
        self.assertEqual(len({v['command_id'] for v in one+two}),4)
        print('actual next calendar day: old phase8 + full owner + K6 + real old closure -> new INTENT -> BOUND -> owner -> two real TLS steps -> waitpid -> K6 -> both source releases',flush=True)

    def test_old_terminal_owner_log_k6_and_actual_reap_must_all_be_current_before_calendar_poll(self):
        for kind in range(1,9):
            with self.subTest(kind=kind):
                self.first();self.next_connection();self.assertEqual(self.lib.cf_prepare_next(self.f,kind),-1)
                self.assertEqual((self.get(1),self.get(9),self.get(16),self.get(21)),(1,0,0,0))
                self.reset_case()

    def test_all_four_next_identities_must_increase_before_claim_or_file_replacement(self):
        for kind in range(4):
            with self.subTest(kind=kind):
                self.first();self.next_connection();self.assertEqual(self.lib.cf_prepare_next(self.f,0),1);images=self.images()
                self.lib.cf_identity(self.f,kind);self.assertEqual(self.lib.cf_start_next(self.f,0),-1)
                self.assertEqual((self.get(1),self.get(9),self.get(16)),(1,0,0));self.assertEqual(self.images(),images)
                self.assertEqual(self.lib.cf_discard(self.f),1);self.reset_case()

    def test_busy_atomic_claim_leaves_old_files_and_cancels_never_sent_next_flow(self):
        self.first();self.next_connection();self.assertEqual(self.lib.cf_prepare_next(self.f,0),1);images=self.images()
        self.assertEqual(self.lib.cf_start_next(self.f,-1),0)
        self.assertEqual((self.get(1),self.get(6),self.get(9),self.get(16),self.get(18),self.get(22)),(1,0,0,0,0,0))
        self.assertEqual(self.images(),images);self.assertEqual(self.lib.cf_discard(self.f),1)

    def test_each_ambiguous_intent_bound_and_owner_write_reopens_only_observation(self):
        expected={1:1811,2:1814,3:1814,4:2514,5:2514,6:2524}
        for fail in range(1,7):
            with self.subTest(fsync=fail):
                self.first();self.next_connection();self.assertEqual(self.lib.cf_prepare_next(self.f,0),1)
                self.assertNotEqual(self.lib.cf_start_next(self.f,fail),1)
                self.assertEqual((self.get(1),self.get(9),self.get(22)),(1,3,2))
                self.assertEqual(self.lib.cf_reopen_second(self.f),expected[fail])
                self.assertEqual(self.lib.cf_start_next(self.f,0),-1);self.assertNotEqual(self.dispatch(),2)
                self.assertEqual((self.get(1),self.get(9)),(1,3));self.assertEqual(self.lib.cf_discard(self.f),-1)
                print('fsync boundary',fail,'readonly prefix',expected[fail],'no second-day send',flush=True);self.reset_case()

    def test_calendar_planning_write_failure_never_replaces_old_fixed_files(self):
        for fail in (101,102):
            with self.subTest(fsync=fail):
                self.first();self.next_connection();images=self.images();self.assertEqual(self.lib.cf_prepare_next(self.f,fail),-1)
                self.assertEqual(self.images(),images);self.assertEqual((self.get(1),self.get(9),self.get(16)),(1,0,0));self.reset_case()

    def test_changed_old_owner_old_reap_or_new_caps_after_bound_write_cannot_publish_owner_or_send(self):
        for mode in (201,202,203):
            with self.subTest(mode=mode):
                self.first();self.next_connection();self.assertEqual(self.lib.cf_prepare_next(self.f,0),1)
                self.assertNotEqual(self.lib.cf_start_next(self.f,mode),1)
                self.assertEqual((self.get(1),self.get(2),self.get(9),self.get(12),self.get(13)),(1,5,3,1,1))
                self.assertEqual(self.lib.cf_reopen_second(self.f),2514)
                self.assertEqual(self.lib.cf_start_next(self.f,0),-1);self.assertNotEqual(self.dispatch(),2)
                self.assertEqual(self.get(1),1);self.reset_case()

if __name__=='__main__':unittest.main()

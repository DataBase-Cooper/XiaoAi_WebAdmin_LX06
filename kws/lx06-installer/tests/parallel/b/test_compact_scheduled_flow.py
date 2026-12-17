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
import test_t268d_schedule_session as old

ROOT=Path(__file__).resolve().parents[5]
INSTALLER=ROOT/'kws/lx06-installer';BRIDGE=INSTALLER/'runtime/dialogue-core/bridge'
CONTRACT=INSTALLER/'runtime/common/bridge-contract';DRAFT=ROOT/'docs/plan/parallel-evidence/a/settings-draft'
WEB=INSTALLER/'hooks/webd';VENDOR=INSTALLER/'hooks/unified/dropbear-2017.75'

class CompactScheduledFlow(unittest.TestCase):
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
        evidence=Path(os.environ.get('LX06_COMPACT_EXECUTION_EVIDENCE',work/'evidence'));evidence.mkdir(parents=True,exist_ok=True)
        sources=[DRAFT/n for n in ('extension-objects.c','ctl-config.c','schedule-hash.c','schedule-compact-directory.c')]
        sources += [VENDOR/'libtomcrypt/src/hashes/sha2/sha256.c',INSTALLER/'runtime/common/unicode-nfc.c']
        sources += [CONTRACT/n for n in ('caps.c','caps_json.c','describe.c')]
        sources += [BRIDGE/n for n in ('object_flow.c','object_schedule.c','object_schedule_compact.c','schedule_state_owner.c','schedule_state_catalogue.c','wire.c','discovery.c','operation.c',
            'profile.c','schedule_calendar.c','schedule.c','schedule_policy.c','schedule_run.c','inbox_store.c',
            'result_inbox.c','result_delivery.c','schedule_session.c','schedule_session_run.c','schedule_owner.c',
            'flow_session.c','flow_session_log.c','flow_owner_store.c','flow_owner_handoff.c','flow_session_ledger.c',
            'flow.c','flow_journal.c','system_op.c','system_file.c','session.c')]
        sources += [BRIDGE/'../adapters/support/xiaozhi/ws_frame.c',Path(__file__).parent/'shared/compact_scheduled_flow_fixture.c']
        flags=['gcc','-std=c11','-Wall','-Wextra','-Werror','-Wno-unused-function','-Wno-deprecated-declarations',
            '-Wno-misleading-indentation','-O2','-fPIC','-fstack-usage','-DLX06_EXTENSION_OBJECTS_FIXTURE',
            '-DLX06_SETTINGS_DRAFT_FIXTURE','-DLX06_INTERACTIVE_FLOW_FIXTURE','-DARGTYPE=4',
            '-I'+str(WEB),'-I'+str(DRAFT),'-I'+str(VENDOR),'-I'+str(VENDOR/'libtomcrypt/src/headers')]
        if os.environ.get('LX06_COMPACT_EXECUTION_UBSAN')=='1':flags+=['-fsanitize=undefined','-fno-sanitize-recover=all']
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
        for name,args in dict(cf_quota_enable=[],cf_quota_reconcile=[],sf_reap=[],sf_retire=[C.c_int],cf_discard=[],cf_mutate=[C.c_uint],cf_old_release=[],cf_partial=[],cf_reopen=[]).items():
            getattr(cls.lib,name).argtypes=[C.c_void_p,*args]

    def create(self,steps=1,audible=True,**kwargs):
        base=Path(self.state.name)
        for name in ('scripts','settings','carrier','flows','stores','state','state/0','state/1'):(base/name).mkdir(mode=0o700)
        def save(name,value,mode=0o600):
            path=base/name;path.write_text(value if isinstance(value,str) else json.dumps(value,ensure_ascii=False,separators=(',',':')));path.chmod(mode)
        save('settings/.lock','')
        for script,enabled in (('a.sh',False),('b.sh',True),('empty.sh',False)):
            save('scripts/'+script,'#!/bin/sh\n',0o755);save('settings/'+script+'.json',{'schema':1,'values':{}})
            items=[] if script=='empty.sh' else [dict(id='one',enabled=enabled,audible=audible,calendar={'kind':'daily'},
                time={'kind':'fixed','at':'10:00'},run={'flow':'é','inputs':{'QUERY':'actual typed\nquery'}})]
            save('carrier/'+script+'.json',dict(version=1,items=items))
        save('flows/b.sh.json',dict(version=1,flows=[dict(name='é',inputs={'QUERY':{'type':'string'}},
            steps=[dict(id='s'+str(i),action='demo.search',params={'query':{'$ref':'input.QUERY'}}) for i in range(steps)])]))
        self.f=self.lib.b30_new(self.state.name.encode());self.assertTrue(self.f)

    def reset_case(self):
        self.lib.b30_free(self.f);self.f=None
        for peer in self.peers:peer.close()
        self.peers=[];self.state.cleanup();self.state=tempfile.TemporaryDirectory(prefix='lx06-compact-case-',dir='/tmp');self.addCleanup(self.state.cleanup)

    def complete(self,ticket=1,last=True):
        self.assertEqual(self.dispatch(ticket),2);self.until(lambda r:r==2)
        self.assertEqual((self.get(4),self.get(9)),(0,3))
        self.assertEqual(self.lib.sf_retire(self.f,0),-1)
        self.control.put('ready');self.until(lambda r:r==3)
        self.assertEqual(self.lib.b30_poll(self.f,0),3)
        self.assertEqual(self.lib.sf_retire(self.f,0),-1)
        self.assertEqual(self.lib.sf_reap(self.f),1)
        self.assertEqual(self.lib.b30_poll(self.f,0),4 if last else 1)

    def test_complete_directory_typed_inputs_two_actual_steps_and_both_source_releases(self):
        peer=self.live(steps=2);self.assertEqual(self.start(),1)
        self.assertEqual((self.get(9),self.get(1),self.get(19)),(3,0,0)) # disabled first script is untouched
        self.assertEqual(self.lib.cf_old_release(self.f),-1)
        self.complete(1,False);self.complete(2)
        self.assertEqual(self.lib.b30_sync(self.f),1)
        self.assertEqual(self.lib.sf_retire(self.f,0),1)
        self.assertEqual((self.get(2),self.get(3),self.get(5),self.get(9),self.get(10),self.get(17),self.get(20)),(8,5,0,0,0,0,1))
        frames=[json.loads(peer.frames.get(timeout=1)[1][48:]) for _ in range(2)]
        self.assertEqual([v['script_id'] for v in frames],['b.sh','b.sh'])
        self.assertEqual([v['wake_source'] for v in frames],['scheduled','scheduled'])
        self.assertEqual([v['params']['query'] for v in frames],['actual typed\nquery']*2)
        self.assertNotEqual(frames[0]['command_id'],frames[1]['command_id'])
        print('real complete directory -> second script -> native NFC FLOW -> typed input OPEN twice -> waitpid -> aggregate K6 -> phase8 -> both A releases',flush=True)

    def test_global_quota_reserves_original_flow_pair_through_two_tls_steps_and_releases_after_k6_reap(self):
        peer=self.live(steps=2);self.lib.cf_quota_enable(self.f);self.assertEqual(self.start(),1)
        self.assertEqual(self.get(24),8741);self.assertLessEqual(self.get(21),65536)
        self.complete(1,False)
        self.assertEqual(self.lib.cf_quota_reconcile(self.f),1)
        self.assertGreater(self.get(23),0);self.assertEqual(self.get(24),8741)
        self.assertLessEqual(self.get(21),65536)
        self.complete(2);self.assertEqual(self.lib.b30_sync(self.f),1)
        self.assertEqual(self.lib.sf_retire(self.f,0),1)
        self.assertEqual(self.lib.cf_quota_reconcile(self.f),1)
        self.assertEqual((self.get(1),self.get(4),self.get(9),self.get(22),self.get(24),self.get(25)),(2,1,0,0,0,0))
        self.assertGreater(self.get(23),0);self.assertLessEqual(self.get(21),65536)
        frames=[json.loads(peer.frames.get(timeout=1)[1][48:]) for _ in range(2)]
        self.assertEqual([v['script_id'] for v in frames],['b.sh','b.sh'])
        self.assertNotEqual(frames[0]['command_id'],frames[1]['command_id'])
        print('original quota held8741 -> actual FLOW log/owner durable writes -> two TLS OPEN/READY -> one K6 -> waitpid -> original retire releases reservation',flush=True)

    def test_silent_schedule_preserves_original_k6_policy(self):
        self.live(audible=False);self.assertEqual(self.start(),1);self.complete()
        self.assertEqual(self.lib.b30_sync(self.f),5);self.assertEqual(self.lib.sf_retire(self.f,0),1)
        self.assertEqual((self.get(9),self.get(11)),(0,1))

    def test_prepare_can_discard_without_begin_claim_or_send(self):
        self.live();self.assertEqual(self.start(30),1)
        self.assertEqual((self.get(1),self.get(6),self.get(9),self.get(16),self.get(18)),(0,0,0,0,0))
        self.assertEqual(self.lib.cf_discard(self.f),1);self.assertEqual(self.get(17),0)

    def test_partial_source_release_remains_pinned_until_current_reap_proof_returns(self):
        self.live();self.assertEqual(self.start(),1);self.complete();self.assertEqual(self.lib.b30_sync(self.f),1)
        self.assertEqual(self.lib.cf_partial(self.f),-1)
        self.assertEqual((self.get(2),self.get(9),self.get(10),self.get(15),self.get(17)),(8,2,0,1,1))
        self.assertEqual(self.lib.cf_discard(self.f),-1);self.assertEqual(self.lib.cf_old_release(self.f),-1)
        self.assertEqual(self.lib.sf_retire(self.f,0),1);self.assertEqual((self.get(9),self.get(17)),(0,0))

    def test_changes_before_claim_refuse_without_holds_and_allow_explicit_discard(self):
        for mode in (1,2,3):
            with self.subTest(mode=mode):
                self.live();self.assertEqual(self.start(mode),-1)
                self.assertEqual((self.get(1),self.get(9),self.get(16),self.get(18)),(0,0,0,0))
                self.assertEqual(self.lib.cf_discard(self.f),1);self.reset_case()

    def test_atomic_busy_cancels_original_never_dispatched_flow_and_discards(self):
        self.live();self.assertEqual(self.start(4),0)
        self.assertEqual((self.get(1),self.get(6),self.get(9),self.get(16),self.get(18)),(0,0,0,0,0))
        self.assertEqual(self.lib.cf_discard(self.f),1)

    def test_changes_after_acquire_keep_original_obligations_without_send(self):
        for mode in (11,12,13):
            with self.subTest(mode=mode):
                self.live();self.assertNotEqual(self.start(mode),1)
                self.assertEqual((self.get(1),self.get(9),self.get(16),self.get(17)),(0,3,1,1))
                self.assertEqual(self.lib.cf_discard(self.f),-1);self.assertEqual(self.lib.sf_retire(self.f,0),-1);self.reset_case()

    def test_changes_during_durable_prepare_refuse_actual_send_and_keep_holds(self):
        for mode in (21,22,23):
            with self.subTest(mode=mode):
                self.live();self.assertEqual(self.start(),1);self.assertNotEqual(self.dispatch(fault=mode),2)
                self.assertEqual((self.get(1),self.get(9),self.get(17)),(0,3,1))
                self.assertEqual(self.lib.cf_old_release(self.f),-1);self.assertEqual(self.lib.sf_retire(self.f,0),-1);self.reset_case()

    def test_source_change_after_actual_send_does_not_erase_original_completion_identity(self):
        self.live();self.assertEqual(self.start(),1);self.assertEqual(self.dispatch(),2);self.until(lambda r:r==2)
        self.lib.cf_mutate(self.f,1);self.control.put('ready');self.until(lambda r:r==3)
        self.assertEqual(self.lib.sf_reap(self.f),1);self.assertEqual(self.lib.b30_poll(self.f,0),4)
        self.assertEqual(self.lib.b30_sync(self.f),1);self.assertEqual(self.lib.sf_retire(self.f,0),1)
        self.assertEqual((self.get(1),self.get(9)),(1,0))

    def test_ambiguous_prepare_and_retirement_fsync_keep_holds(self):
        for mode in (41,42,43,44):
            with self.subTest(prepare=mode):
                self.live();self.assertEqual(self.start(),1);self.assertNotEqual(self.dispatch(fault=mode),2)
                self.assertEqual((self.get(1),self.get(9),self.get(17)),(0,3,1));self.assertEqual(self.lib.sf_retire(self.f,0),-1);self.reset_case()
        for fail in (1,2):
            with self.subTest(retire=fail):
                self.live();self.assertEqual(self.start(),1);self.complete();self.assertEqual(self.lib.b30_sync(self.f),1)
                self.assertEqual(self.lib.sf_retire(self.f,fail),-1);self.assertEqual((self.get(9),self.get(10),self.get(17)),(3,1,1))
                self.assertEqual(self.lib.cf_reopen(self.f),3 if fail==1 else 8)
                self.assertEqual(self.lib.sf_retire(self.f,0),-1);self.reset_case()

    def test_disconnect_keeps_unknown_sources_and_zero_replay(self):
        self.live();self.assertEqual(self.start(),1);self.assertEqual(self.dispatch(),2);self.until(lambda r:r==2)
        self.control.put('disconnect');self.until(lambda r:r<0);self.lib.b30_poll(self.f,0)
        self.assertEqual(self.lib.sf_reap(self.f),1);self.lib.b30_poll(self.f,0)
        self.assertEqual((self.get(1),self.get(3),self.get(9)),(1,4,3));self.assertEqual(self.lib.sf_retire(self.f,0),-1)
        self.assertEqual(self.lib.cf_reopen(self.f),1);self.assertEqual(self.get(1),1)
        self.assertEqual(self.lib.cf_discard(self.f),-1)

    def test_changed_directory_between_steps_cannot_dispatch_successor(self):
        self.live(steps=2);self.assertEqual(self.start(),1);self.complete(1,False)
        self.lib.cf_mutate(self.f,3);self.assertEqual(self.dispatch(2),-3)
        self.assertEqual((self.get(1),self.get(3),self.get(9)),(1,4,3));self.assertEqual(self.lib.sf_retire(self.f,0),-1)

if __name__=='__main__':unittest.main()

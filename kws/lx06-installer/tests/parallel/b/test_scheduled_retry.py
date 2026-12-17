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
import test_scheduled_unsent as unsent
import test_scheduled_turnover as turnover
import test_t268d_schedule_session as old

ROOT=Path(__file__).resolve().parents[5]
INSTALLER=ROOT/'kws/lx06-installer';BRIDGE=INSTALLER/'runtime/dialogue-core/bridge'
CONTRACT=INSTALLER/'runtime/common/bridge-contract';DRAFT=ROOT/'docs/plan/parallel-evidence/a/settings-draft'
WEB=INSTALLER/'hooks/webd';VENDOR=INSTALLER/'hooks/unified/dropbear-2017.75'

class ScheduledRetry(unittest.TestCase):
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
        evidence=Path(os.environ.get('LX06_SCHEDULED_RETRY_EVIDENCE',work/'evidence'));evidence.mkdir(parents=True,exist_ok=True)
        sources=[DRAFT/n for n in ('extension-objects.c','ctl-config.c','schedule-hash.c','schedule-compact-directory.c')]
        sources += [VENDOR/'libtomcrypt/src/hashes/sha2/sha256.c',INSTALLER/'runtime/common/unicode-nfc.c']
        sources += [CONTRACT/n for n in ('caps.c','caps_json.c','describe.c')]
        sources += [BRIDGE/n for n in ('object_flow.c','object_schedule.c','object_schedule_compact.c','schedule_state_owner.c','schedule_state_catalogue.c','wire.c','discovery.c','operation.c',
            'profile.c','schedule_calendar.c','schedule.c','schedule_policy.c','schedule_run.c','inbox_store.c',
            'result_inbox.c','result_delivery.c','schedule_session.c','schedule_session_run.c','schedule_owner.c',
            'flow_session.c','flow_session_log.c','flow_owner_store.c','flow_owner_handoff.c','flow_session_ledger.c',
            'flow.c','flow_journal.c','system_op.c','system_file.c','session.c')]
        sources += [BRIDGE/'../adapters/support/xiaozhi/ws_frame.c',Path(__file__).parent/'shared/scheduled_retry_fixture.c']
        flags=['gcc','-std=c11','-Wall','-Wextra','-Werror','-Wno-unused-function','-Wno-deprecated-declarations',
            '-Wno-misleading-indentation','-O2','-fPIC','-fstack-usage','-DLX06_EXTENSION_OBJECTS_FIXTURE',
            '-DLX06_SETTINGS_DRAFT_FIXTURE','-DLX06_INTERACTIVE_FLOW_FIXTURE','-DARGTYPE=4',
            '-I'+str(WEB),'-I'+str(DRAFT),'-I'+str(VENDOR),'-I'+str(VENDOR/'libtomcrypt/src/headers')]
        if os.environ.get('LX06_SCHEDULED_RETRY_UBSAN')=='1':flags+=['-fsanitize=undefined','-fno-sanitize-recover=all']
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
        binary=work/'consumer.so';command=flags+['-shared']+list(map(str,objects))+['-Wl,--wrap=fsync','-Wl,--wrap=clock_gettime','-lssl','-lcrypto','-o',str(binary)]
        p=subprocess.run(command,capture_output=True,text=True,timeout=120)
        (evidence/'link-command.json').write_text(json.dumps(command,indent=2)+'\n');(evidence/'link.log').write_text(p.stdout+p.stderr)
        if p.returncode:raise AssertionError(p.stderr)
        (evidence/'dependencies.json').write_text(json.dumps(dependencies,indent=2)+'\n')
        (evidence/'binary.json').write_text(json.dumps(dict(sha256=hashlib.sha256(binary.read_bytes()).hexdigest(),runtime_authorized=False))+'\n')
        cls.lib=C.CDLL(str(binary));cls.lib.b30_new.restype=C.c_void_p;cls.lib.b30_new.argtypes=[C.c_char_p]
        for name,args in dict(dial=[C.c_uint,C.c_char_p,C.c_char_p,C.c_void_p,C.c_void_p,C.c_size_t],
            start=[C.c_int],dispatch=[C.c_uint,C.c_int],poll=[C.c_int],pump=[],sync=[],get=[C.c_uint],free=[]).items():
            getattr(cls.lib,'b30_'+name).argtypes=[C.c_void_p,*args]
        for name,args in dict(sf_reap=[],sf_retire=[C.c_int],cf_discard=[],cf_mutate=[C.c_uint],cf_old_release=[],cf_partial=[],cf_reopen=[],cf_next_connection=[],cf_prepare_next=[C.c_int],cf_start_next=[C.c_int],cf_identity=[C.c_uint],cf_reopen_second=[],cf_legacy=[],su_defer=[C.c_int,C.c_int],su_allow=[C.c_int],su_reopen=[],su_damage=[C.c_uint],su_pending=[],su_backoff=[],su_codec=[],rt_prepare=[C.c_uint,C.c_int],rt_start=[C.c_int],rt_old_entry=[]).items():
            getattr(cls.lib,name).argtypes=[C.c_void_p,*args]


    def create(self,steps=2,**kwargs):return prior.CompactScheduledFlow.create(self,steps=steps,**kwargs)
    reset_case=prior.CompactScheduledFlow.reset_case

    unsent_live=unsent.ScheduledUnsent.unsent_live
    images=turnover.ScheduledTurnover.images
    complete=turnover.ScheduledTurnover.complete
    next_connection=turnover.ScheduledTurnover.next_connection

    def deferred(self,auth=0):
        peer=self.unsent_live();self.assertEqual(self.lib.su_defer(self.f,0,auth),1)
        self.assertEqual(peer.frames.get(timeout=2),('closed',b''))
        self.assertEqual((self.get(1),self.get(2),self.get(4),self.get(9)),(0,9,0,0))
        return self.next_connection(steps=2)

    def test_original_backoff_then_new_intent_four_new_ids_actual_tls_and_retirement(self):
        peer=self.deferred();images=self.images()
        self.assertEqual(self.lib.rt_prepare(self.f,0,0),-1);self.assertEqual(self.images(),images)
        self.assertEqual((self.get(1),self.get(9),self.get(16)),(0,0,0))
        self.assertEqual(self.lib.rt_prepare(self.f,30001,0),1)
        self.assertEqual(self.lib.rt_old_entry(self.f),-1);self.assertEqual(self.lib.cf_legacy(self.f),-1)
        self.assertEqual(self.lib.rt_start(self.f,0),1)
        self.assertEqual((self.get(1),self.get(2),self.get(3),self.get(4),self.get(9),self.get(14)),(0,5,2,0,3,2))
        self.complete(1,False);self.complete(2);self.assertEqual(self.lib.b30_sync(self.f),1);self.assertEqual(self.lib.sf_retire(self.f,0),1)
        self.assertEqual((self.get(1),self.get(2),self.get(4),self.get(9),self.get(14)),(2,8,1,0,2))
        for _ in range(2):
            value=json.loads(peer.frames.get(timeout=1)[1][48:]);self.assertEqual((value['epoch'],value['script_id'],value['params']['query']),(8,'b.sh','actual typed\nquery'))
        print('controlled original monotonic30s backoff; old schema11 zero-row owner/current closure -> new serial+four IDs -> durable INTENT/BOUND/owner -> real TLS OPEN/ACK/READY/waitpid/K6/success retirement',flush=True)

    def test_auth_pause_needs_original_explicit_reset_even_when_backoff_elapsed(self):
        self.deferred(auth=1);images=self.images();self.assertEqual(self.lib.rt_prepare(self.f,30001,0),-1)
        self.assertEqual(self.images(),images);self.assertEqual((self.get(1),self.get(9)),(0,0))
        self.assertEqual(self.lib.su_backoff(self.f),1);self.assertEqual(self.lib.rt_prepare(self.f,30001,0),1)
        self.assertEqual(self.lib.cf_discard(self.f),1)

    def test_old_exact_prefix_actual_closure_and_live_handle_required(self):
        for fault in (2,3,4,5,7,9):
            with self.subTest(fault=fault):
                self.deferred();self.assertEqual(self.lib.rt_prepare(self.f,30001,fault),-1)
                self.assertEqual((self.get(1),self.get(9),self.get(16),self.get(21)),(0,0,0,0));self.reset_case()

    def test_each_identity_must_increase_and_busy_claim_preserves_old_tombstone(self):
        for kind in range(5):
            with self.subTest(kind=kind):
                self.deferred();self.assertEqual(self.lib.rt_prepare(self.f,30001,0),1);images=self.images()
                if kind<4:self.lib.cf_identity(self.f,kind)
                self.assertEqual(self.lib.rt_start(self.f,-1 if kind==4 else 0),0 if kind==4 else -1)
                self.assertEqual(self.images(),images);self.assertEqual((self.get(1),self.get(9),self.get(16)),(0,0,0))
                self.assertEqual(self.lib.cf_discard(self.f),1);self.reset_case()

    def test_six_ambiguous_new_prefixes_only_reopen_as_observations_without_replay(self):
        expected={1:1911,2:1914,3:1914,4:2514,5:2514,6:2524}
        for fault,prefix in expected.items():
            with self.subTest(fsync=fault):
                self.deferred();self.assertEqual(self.lib.rt_prepare(self.f,30001,0),1)
                self.assertNotEqual(self.lib.rt_start(self.f,fault),1)
                self.assertEqual((self.get(1),self.get(4),self.get(9)),(0,0,3))
                self.assertEqual(self.lib.cf_reopen_second(self.f),prefix)
                self.assertEqual(self.lib.rt_start(self.f,0),-1);self.assertNotEqual(self.dispatch(),2)
                print('retry fsync',fault,'readonly prefix',prefix,'zero sends/all holds retained',flush=True);self.reset_case()

    def test_post_bound_old_owner_reap_or_target_caps_loss_prevents_new_owner_and_send(self):
        for mode in (201,202,203):
            with self.subTest(mode=mode):
                self.deferred();self.assertEqual(self.lib.rt_prepare(self.f,30001,0),1)
                self.assertNotEqual(self.lib.rt_start(self.f,mode),1)
                self.assertEqual((self.get(1),self.get(2),self.get(9),self.get(12),self.get(13)),(0,5,3,1,1))
                self.assertNotEqual(self.dispatch(),2);self.reset_case()

if __name__=='__main__':unittest.main()

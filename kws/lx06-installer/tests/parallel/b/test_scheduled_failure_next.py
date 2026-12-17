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
import test_scheduled_failure as failure
import shutil
import test_t268d_schedule_session as old

ROOT=Path(__file__).resolve().parents[5]
INSTALLER=ROOT/'kws/lx06-installer';BRIDGE=INSTALLER/'runtime/dialogue-core/bridge'
CONTRACT=INSTALLER/'runtime/common/bridge-contract';DRAFT=ROOT/'docs/plan/parallel-evidence/a/settings-draft'
WEB=INSTALLER/'hooks/webd';VENDOR=INSTALLER/'hooks/unified/dropbear-2017.75'

class ScheduledFailureNext(unittest.TestCase):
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
        evidence=Path(os.environ.get('LX06_SCHEDULED_FAILURE_NEXT_EVIDENCE',work/'evidence'));evidence.mkdir(parents=True,exist_ok=True)
        sources=[DRAFT/n for n in ('extension-objects.c','ctl-config.c','schedule-hash.c','schedule-compact-directory.c')]
        sources += [VENDOR/'libtomcrypt/src/hashes/sha2/sha256.c',INSTALLER/'runtime/common/unicode-nfc.c']
        sources += [CONTRACT/n for n in ('caps.c','caps_json.c','describe.c')]
        sources += [BRIDGE/n for n in ('object_flow.c','object_schedule.c','object_schedule_compact.c','schedule_state_owner.c','schedule_state_catalogue.c','wire.c','discovery.c','operation.c',
            'profile.c','schedule_calendar.c','schedule.c','schedule_policy.c','schedule_run.c','inbox_store.c',
            'result_inbox.c','result_delivery.c','schedule_session.c','schedule_session_run.c','schedule_owner.c',
            'flow_session.c','flow_session_log.c','flow_owner_store.c','flow_owner_handoff.c','flow_session_ledger.c',
            'flow.c','flow_journal.c','system_op.c','system_file.c','session.c')]
        sources += [BRIDGE/'../adapters/support/xiaozhi/ws_frame.c',Path(__file__).parent/'shared/scheduled_failure_next_fixture.c']
        flags=['gcc','-std=c11','-Wall','-Wextra','-Werror','-Wno-unused-function','-Wno-deprecated-declarations',
            '-Wno-misleading-indentation','-O2','-fPIC','-fstack-usage','-DLX06_EXTENSION_OBJECTS_FIXTURE',
            '-DLX06_SETTINGS_DRAFT_FIXTURE','-DLX06_INTERACTIVE_FLOW_FIXTURE','-DARGTYPE=4',
            '-I'+str(WEB),'-I'+str(DRAFT),'-I'+str(VENDOR),'-I'+str(VENDOR/'libtomcrypt/src/headers')]
        if os.environ.get('LX06_SCHEDULED_FAILURE_NEXT_UBSAN')=='1':flags+=['-fsanitize=undefined','-fno-sanitize-recover=all']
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
        shutil.copyfile(binary,evidence/"consumer.so")
        for obj in objects:shutil.copyfile(obj,evidence/obj.name)
        cls.lib=C.CDLL(str(binary));cls.lib.b30_new.restype=C.c_void_p;cls.lib.b30_new.argtypes=[C.c_char_p]
        for name,args in dict(dial=[C.c_uint,C.c_char_p,C.c_char_p,C.c_void_p,C.c_void_p,C.c_size_t],
            start=[C.c_int],dispatch=[C.c_uint,C.c_int],poll=[C.c_int],pump=[],sync=[],get=[C.c_uint],free=[]).items():
            getattr(cls.lib,'b30_'+name).argtypes=[C.c_void_p,*args]
        for name,args in dict(sf_reap=[],sf_retire=[C.c_int],cf_discard=[],cf_mutate=[C.c_uint],cf_old_release=[],cf_partial=[],cf_reopen=[],cf_next_connection=[],cf_prepare_next=[C.c_int],cf_start_next=[C.c_int],cf_identity=[C.c_uint],cf_reopen_second=[],cf_legacy=[],su_defer=[C.c_int,C.c_int],su_allow=[C.c_int],su_reopen=[],su_damage=[C.c_uint],su_pending=[],su_backoff=[],su_codec=[],ff_arm=[C.c_int,C.c_int],ff_get=[C.c_uint],ff_poll=[],ff_retire=[C.c_int],ff_reopen=[],ff_direct=[],fn_old_entries=[]).items():
            getattr(cls.lib,name).argtypes=[C.c_void_p,*args]
        for name in ('ff_text','ff_code'):
            getattr(cls.lib,name).argtypes=[C.c_void_p];getattr(cls.lib,name).restype=C.c_char_p


    create=prior.CompactScheduledFlow.create
    reset_case=prior.CompactScheduledFlow.reset_case

    complete=turnover.ScheduledTurnover.complete
    MESSAGE='今天额度已用完，请明天再试。'

    failing_peer=failure.ScheduledFailure.failing_peer
    observed=failure.ScheduledFailure.observed
    next_connection=turnover.ScheduledTurnover.next_connection
    images=turnover.ScheduledTurnover.images

    def first(self,fail_step=1,audible=True):
        peer=self.observed(fail_step=fail_step,audible=audible)
        self.assertEqual(self.lib.ff_get(self.f,0),1)
        self.assertEqual(self.lib.ff_poll(self.f),3);self.assertEqual(self.lib.sf_reap(self.f),1)
        self.assertEqual(self.lib.ff_poll(self.f),5);self.assertEqual(self.lib.ff_retire(self.f,0),1)
        self.assertEqual((self.get(2),self.get(9),self.get(10)),(11,0,0));return peer

    def test_real_failed_prefix_then_next_calendar_occurrence_real_two_steps(self):
        for fail_step,audible in ((1,True),(2,True),(1,False)):
            with self.subTest(fail_step=fail_step,audible=audible):
                first=self.first(fail_step,audible);images=self.images();second=self.next_connection(2)
                self.assertEqual(self.lib.fn_old_entries(self.f),1)
                self.assertEqual(self.lib.cf_prepare_next(self.f,0),1);self.assertEqual(self.images(),images)
                self.assertEqual(self.lib.fn_old_entries(self.f),1);self.assertEqual(self.lib.cf_start_next(self.f,0),1)
                self.assertEqual((self.get(2),self.get(3),self.get(9),self.get(14),self.get(22),self.get(1)),(5,2,3,2,2,fail_step))
                self.complete(3,False);self.complete(4);self.assertEqual(self.lib.b30_sync(self.f),1 if audible else 5)
                self.assertEqual(self.lib.sf_retire(self.f,0),1)
                self.assertEqual((self.get(2),self.get(3),self.get(9),self.get(14),self.get(24)),(8,5,0,2,2))
                one=[json.loads(first.frames.get(timeout=1)[1][48:]) for _ in range(fail_step)]
                self.assertEqual(first.frames.get(timeout=1),('closed',b''))
                two=[json.loads(second.frames.get(timeout=1)[1][48:]) for _ in range(2)]
                self.assertEqual([v['epoch'] for v in one+two],[7]*fail_step+[8,8])
                self.assertEqual([v['script_id'] for v in two],['b.sh']*2)
                self.assertEqual([v['params']['query'] for v in two],['actual typed\nquery']*2)
                self.assertEqual(len({v['command_id'] for v in one+two}),fail_step+2)
                print('confirmed ERROR phase11 prefix',fail_step,'and actual old closure -> next calendar INTENT/new four IDs/BOUND/owner -> two real TLS steps/waitpid/K6/success retirement; audible',audible,flush=True)
                self.reset_case()

    def test_failure_k6_owner_prefix_current_closure_readonly_and_old_terminal_required(self):
        for kind in range(1,12):
            with self.subTest(kind=kind):
                self.first();self.next_connection(2);images=self.images()
                self.assertEqual(self.lib.cf_prepare_next(self.f,kind),-1)
                self.assertEqual((self.get(1),self.get(9),self.get(16),self.get(21)),(1,0,0,0))
                if kind not in (2,7):self.assertEqual(self.images(),images)
                self.reset_case()

    test_all_four_next_identities_must_increase_before_claim_or_file_replacement=turnover.ScheduledTurnover.test_all_four_next_identities_must_increase_before_claim_or_file_replacement
    test_busy_atomic_claim_leaves_old_files_and_cancels_never_sent_next_flow=turnover.ScheduledTurnover.test_busy_atomic_claim_leaves_old_files_and_cancels_never_sent_next_flow
    test_calendar_planning_write_failure_never_replaces_old_fixed_files=turnover.ScheduledTurnover.test_calendar_planning_write_failure_never_replaces_old_fixed_files

    def test_six_ambiguous_intent_bound_owner_writes_preserve_failure_or_new_prefix(self):
        expected={1:2111,2:2114,3:2114,4:2514,5:2514,6:2524}
        for fault in range(1,7):
            with self.subTest(fsync=fault):
                self.first();self.next_connection(2);self.assertEqual(self.lib.cf_prepare_next(self.f,0),1)
                self.assertNotEqual(self.lib.cf_start_next(self.f,fault),1)
                self.assertEqual((self.get(1),self.get(9),self.get(22)),(1,3,2))
                self.assertEqual(self.lib.cf_reopen_second(self.f),expected[fault])
                self.assertEqual(self.lib.cf_start_next(self.f,0),-1);self.assertNotEqual(self.dispatch(),2)
                self.assertEqual((self.get(1),self.get(9)),(1,3));self.assertEqual(self.lib.cf_discard(self.f),-1)
                print('failed predecessor successor fsync',fault,'readonly original/new prefix',expected[fault],'zero new dispatch/all holds retained',flush=True)
                self.reset_case()

    def test_old_owner_reap_new_caps_and_failure_k6_rechecked_after_bound(self):
        for mode in (201,202,203,204):
            with self.subTest(mode=mode):
                self.first();self.next_connection(2);self.assertEqual(self.lib.cf_prepare_next(self.f,0),1)
                self.assertNotEqual(self.lib.cf_start_next(self.f,mode),1)
                self.assertEqual((self.get(1),self.get(2),self.get(9),self.get(12),self.get(13)),(1,5,3,1,1))
                self.assertEqual(self.lib.cf_reopen_second(self.f),2514)
                self.assertEqual(self.lib.cf_start_next(self.f,0),-1);self.assertNotEqual(self.dispatch(),2)
                self.assertEqual(self.get(1),1);self.reset_case()

if __name__=='__main__':unittest.main()


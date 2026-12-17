"""Scheduled-success retirement through original TLS, durable stores and waitpid.

Only this new dependency is exercised; source-manager and device release remain
separate acceptance. Historical interactive retirement refusal is preserved.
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


class ScheduledRetirement(unittest.TestCase):
    setUp=old.ScheduleSession.setUp
    create=old.ScheduleSession.create
    live=old.ScheduleSession.live
    get=old.ScheduleSession.get
    until=old.ScheduleSession.until
    start=old.ScheduleSession.start
    dispatch=old.ScheduleSession.dispatch

    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory(prefix='lx06-scheduled-retire-',dir='/var/tmp')
        cls.addClassCleanup(cls.tmp.cleanup);work=Path(cls.tmp.name)
        cls.cert,cls.key=work/'cert.pem',work/'key.pem'
        subprocess.run(['openssl','req','-x509','-newkey','rsa:2048','-nodes','-days','1',
            '-subj','/CN=LX06 TEST FIXTURE','-addext','subjectAltName=IP:127.0.0.1',
            '-keyout',str(cls.key),'-out',str(cls.cert)],capture_output=True,check=True)
        pub=subprocess.run(['openssl','x509','-in',str(cls.cert),'-pubkey','-noout'],capture_output=True,check=True).stdout
        der=subprocess.run(['openssl','pkey','-pubin','-outform','DER'],input=pub,capture_output=True,check=True).stdout
        cls.pin=hashlib.sha256(der).digest()
        evidence=Path(os.environ.get('LX06_SCHEDULE_RETIRE_EVIDENCE',work/'evidence'));evidence.mkdir(parents=True,exist_ok=True)
        sources=[DRAFT/'extension-objects.c',DRAFT/'ctl-config.c',DRAFT/'schedule-hash.c',
            VENDOR/'libtomcrypt/src/hashes/sha2/sha256.c']
        sources += [CONTRACT/n for n in ('caps.c','caps_json.c','describe.c')]
        sources += [BRIDGE/n for n in ('object_flow.c','object_schedule.c','wire.c','discovery.c','operation.c',
            'profile.c','schedule_calendar.c','schedule.c','schedule_policy.c','schedule_run.c','inbox_store.c',
            'result_inbox.c','result_delivery.c','schedule_session.c','schedule_session_run.c','schedule_owner.c',
            'flow_session.c','flow_session_log.c','flow_owner_store.c','flow_owner_handoff.c','flow_session_ledger.c',
            'flow.c','flow_journal.c','system_op.c','system_file.c','session.c')]
        sources += [BRIDGE/'../adapters/support/xiaozhi/ws_frame.c',Path(__file__).parent/'shared/scheduled_flow_retirement_fixture.c']
        flags=['gcc','-std=c11','-Wall','-Wextra','-Werror','-Wno-unused-function','-Wno-deprecated-declarations',
            '-Wno-misleading-indentation','-O2','-fPIC','-fstack-usage','-DLX06_EXTENSION_OBJECTS_FIXTURE',
            '-DLX06_SETTINGS_DRAFT_FIXTURE','-DLX06_INTERACTIVE_FLOW_FIXTURE','-DARGTYPE=4',
            '-I'+str(WEB),'-I'+str(DRAFT),'-I'+str(VENDOR),'-I'+str(VENDOR/'libtomcrypt/src/headers')]
        if os.environ.get('LX06_SCHEDULE_RETIRE_UBSAN')=='1':flags+=['-fsanitize=undefined','-fno-sanitize-recover=all']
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
        cls.lib=C.CDLL(str(binary));cls.lib.b30_new.restype=C.c_void_p
        cls.lib.b30_new.argtypes=[C.c_char_p,C.c_void_p,C.c_size_t,C.c_void_p,C.c_size_t]
        for name,args in dict(dial=[C.c_uint,C.c_char_p,C.c_char_p,C.c_void_p,C.c_void_p,C.c_size_t],
            start=[C.c_int],dispatch=[C.c_uint,C.c_int],poll=[C.c_int],pump=[],sync=[],drained=[],
            get=[C.c_uint],set=[C.c_uint,C.c_int],retire=[],release=[],free=[],stale=[]).items():
            getattr(cls.lib,'b30_'+name).argtypes=[C.c_void_p,*args]
        for name,args in dict(bind=[],reap=[],cleanup=[],retire=[C.c_int],retired=[],held=[],current_terminal=[],
            reopen=[],break_=[C.c_uint],codec_mutation=[C.c_uint,C.c_uint]).items():
            getattr(cls.lib,'sf_'+name.rstrip('_')).argtypes=[C.c_void_p,*args]

    def tearDown(self):
        if self.f:self.lib.sf_cleanup(self.f)
        old.ScheduleSession.tearDown(self)

    def begin(self,steps=1,audible=True):
        peer=self.live(steps=steps,audible=audible);self.assertEqual(self.start(),1)
        self.lib.sf_bind(self.f);return peer

    def complete(self,ticket=1,last=True):
        self.assertEqual(self.dispatch(ticket),2);self.until(lambda r:r==2)
        self.assertEqual(self.get(4),0) # ACK cannot retire or create aggregate K6.
        self.control.put('ready');self.until(lambda r:r==3)
        self.assertEqual(self.lib.b30_poll(self.f,0),3) # real child still owned
        self.assertEqual(self.lib.sf_retire(self.f,0),-1)
        self.assertEqual(self.lib.sf_reap(self.f),1)
        self.assertEqual(self.lib.b30_poll(self.f,0),4 if last else 1)

    def success(self,steps=1,audible=True):
        peer=self.begin(steps,audible)
        for number in range(1,steps+1):self.complete(number,number==steps)
        self.assertEqual(self.lib.b30_sync(self.f),1 if audible else 5)
        self.assertEqual(self.lib.sf_current_terminal(self.f),1)
        return peer

    def test_two_real_steps_durable_tombstone_then_original_schedule_release(self):
        peer=self.success(2)
        self.assertEqual(self.lib.b30_retire(self.f),-1) # old interactive guard
        self.assertEqual(self.lib.b30_release(self.f),-1)
        self.assertEqual(self.lib.sf_retire(self.f,0),1)
        self.assertEqual((self.get(2),self.get(3),self.get(5),self.get(10)),(8,5,0,0))
        self.assertEqual((self.lib.sf_retired(self.f),self.lib.sf_held(self.f),self.get(1)),(1,3,2))
        self.assertEqual(self.lib.sf_reopen(self.f),8) # readonly, never resume
        self.assertEqual(self.lib.sf_retire(self.f,0),-1)
        self.assertEqual(self.lib.b30_release(self.f),1) # exact original A schedule API
        self.assertEqual(self.lib.sf_held(self.f),2) # independent flow source remains held
        frames=[json.loads(peer.frames.get(timeout=1)[1][48:]) for _ in range(2)]
        self.assertEqual([v['wake_source'] for v in frames],['scheduled','scheduled'])
        self.assertNotEqual(frames[0]['command_id'],frames[1]['command_id'])
        print('two real TLS steps -> per-step REAPED -> aggregate K6 -> on-disk TERMINAL -> schema10 tombstone -> scheduler release',flush=True)

    def test_silent_aggregate_retirement_preserves_original_k6_policy(self):
        self.success(audible=False);self.assertEqual(self.get(11),1)
        self.assertEqual(self.lib.sf_retire(self.f,0),1)
        self.assertEqual((self.get(4),self.get(11),self.get(1)),(1,1,1))

    def test_k6_owner_terminal_log_session_and_current_reap_are_all_required(self):
        for kind in range(10):
            with self.subTest(kind=kind):
                self.success()
                if kind==9:self.lib.b30_set(self.f,0,0)
                else:self.lib.sf_break(self.f,kind)
                self.assertEqual(self.lib.sf_retire(self.f,0),-1)
                self.assertEqual((self.get(2),self.get(10),self.lib.sf_held(self.f),self.get(1)),(3,1,3,1))
                self.assertEqual(self.lib.sf_retired(self.f),0)
                self.reset_case()

    def reset_case(self):
        self.lib.sf_cleanup(self.f);self.lib.b30_free(self.f);self.f=None
        for peer in self.peers:peer.close()
        self.peers=[];self.state.cleanup()
        self.state=tempfile.TemporaryDirectory(prefix='lx06-retire-case-',dir='/tmp');self.addCleanup(self.state.cleanup)

    def test_fsync_ambiguity_keeps_owned_sources_and_reopen_is_only_observation(self):
        for fail,phase in ((1,3),(2,8)):
            with self.subTest(fail=fail):
                self.success();self.assertEqual(self.lib.sf_retire(self.f,fail),-1)
                self.assertEqual((self.get(5),self.get(10),self.lib.sf_held(self.f),self.lib.sf_retired(self.f)),(5,1,3,0))
                self.assertEqual(self.lib.sf_reopen(self.f),phase)
                self.assertEqual(self.lib.sf_retire(self.f,0),-1)
                self.assertEqual((self.get(1),self.get(10),self.lib.sf_held(self.f)),(1,1,3))
                self.reset_case()

    def test_schema9_scheduled_tombstones_and_schema10_non_tombstones_still_refuse(self):
        for schema,phase in ((9,6),(9,7),(9,8),(10,3),(10,5),(11,8)):
            with self.subTest(schema=schema,phase=phase):
                self.success();self.assertEqual(self.lib.sf_retire(self.f,0),1)
                self.assertEqual(self.lib.sf_codec_mutation(self.f,schema,phase),-1)
                self.reset_case()

    def test_disconnect_unknown_retains_identity_and_zero_replay(self):
        self.begin();self.assertEqual(self.dispatch(),2);self.until(lambda r:r==2)
        self.control.put('disconnect');self.until(lambda r:r<0);self.lib.b30_poll(self.f,0)
        self.assertEqual(self.lib.sf_reap(self.f),1)
        self.lib.b30_poll(self.f,0) # original failure transition after actual drain
        self.assertEqual(self.lib.sf_retire(self.f,0),-1)
        self.assertEqual((self.get(1),self.get(3),self.get(10),self.lib.sf_held(self.f)),(1,4,1,3))


if __name__=='__main__':unittest.main()

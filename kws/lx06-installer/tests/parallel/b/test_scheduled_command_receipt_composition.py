"""Final packed ABI scheduling/receipt composition and exact refusal boundaries.

Existing APIs only. Fixed-session FLOW remains synchronous and refuses oneway;
shared K6 facts never grant terminal/resource authority to another path.
"""
import ctypes as C
import hashlib,json,os,queue,shlex,subprocess,tempfile,unittest
from pathlib import Path
from copy import deepcopy
import test_scheduled_association as original
import test_compact_scheduled_flow as prior
import test_t268d_schedule_session as old
ROOT=Path(__file__).resolve().parents[5]
INSTALLER=ROOT/'kws/lx06-installer';BRIDGE=INSTALLER/'runtime/dialogue-core/bridge'
CONTRACT=INSTALLER/'runtime/common/bridge-contract';DRAFT=ROOT/'docs/plan/parallel-evidence/a/settings-draft'
WEB=INSTALLER/'hooks/webd';VENDOR=INSTALLER/'hooks/unified/dropbear-2017.75'
class ScheduledCommandComposition(unittest.TestCase):
    setUp=old.ScheduleSession.setUp
    tearDown=old.ScheduleSession.tearDown
    until=old.ScheduleSession.until
    get=old.ScheduleSession.get
    start=old.ScheduleSession.start
    dispatch=old.ScheduleSession.dispatch
    create=prior.CompactScheduledFlow.create
    reset_case=prior.CompactScheduledFlow.reset_case
    live=original.ScheduledAssociation.live
    task=original.ScheduledAssociation.task
    finish_step=original.ScheduledAssociation.finish_step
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
        evidence=Path(os.environ.get('LX06_SCHEDULED_COMMAND_COMPOSITION_EVIDENCE',work/'evidence'));evidence.mkdir(parents=True,exist_ok=True)
        sources=[DRAFT/n for n in ('extension-objects.c','ctl-config.c','schedule-hash.c','schedule-compact-directory.c')]
        sources += [VENDOR/'libtomcrypt/src/hashes/sha2/sha256.c',INSTALLER/'runtime/common/unicode-nfc.c']
        sources += [CONTRACT/n for n in ('caps.c','caps_json.c','describe.c')]
        sources += [BRIDGE/n for n in ('object_flow.c','object_schedule.c','object_schedule_compact.c','schedule_state_owner.c','schedule_state_catalogue.c','wire.c','discovery.c','operation.c',
            'profile.c','schedule_calendar.c','schedule.c','schedule_policy.c','schedule_run.c','inbox_store.c',
            'result_inbox.c','result_delivery.c','schedule_session.c','schedule_session_run.c','schedule_owner.c',
            'flow_session.c','flow_session_log.c','flow_owner_store.c','flow_owner_handoff.c','flow_session_ledger.c',
            'flow.c','flow_journal.c','system_op.c','system_file.c','session.c')]
        sources += [BRIDGE/'../adapters/support/xiaozhi/ws_frame.c',Path(__file__).parent/'shared/scheduled_command_receipt_composition_fixture.c']
        sources += [INSTALLER/'runtime/dialogue-core/command_owner.c']
        flags=['gcc','-std=c11','-Wall','-Wextra','-Werror','-Wno-unused-function','-Wno-deprecated-declarations',
            '-Wno-misleading-indentation','-O2','-fPIC','-fstack-usage','-DLX06_EXTENSION_OBJECTS_FIXTURE',
            '-DLX06_SETTINGS_DRAFT_FIXTURE','-DLX06_INTERACTIVE_FLOW_FIXTURE','-DARGTYPE=4',
            '-I'+str(WEB),'-I'+str(DRAFT),'-I'+str(VENDOR),'-I'+str(VENDOR/'libtomcrypt/src/headers')]
        if os.environ.get('LX06_SCHEDULED_COMMAND_COMPOSITION_UBSAN')=='1':flags+=['-fsanitize=undefined','-fno-sanitize-recover=all']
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

        for name,args in dict(ac_receipt=[],ac_direct=[],ac_store=[C.c_int]).items():getattr(cls.lib,name).argtypes=[C.c_void_p,*args]

    def test_real_profile_task_association_k6_readonly_observation_does_not_upgrade_sync_flow(self):
        self.live();self.task()
        self.assertEqual((self.lib.aa_get(self.f,0),self.lib.aa_get(self.f,1),self.get(4)),(1,1,1))
        self.assertEqual(self.lib.aa_observe(self.f,0,0),1)
        self.assertEqual(self.lib.ac_receipt(self.f),-1)
        self.assertEqual(self.lib.ac_direct(self.f),-1)
        self.assertEqual((self.lib.aa_get(self.f,3),self.get(1),self.get(7),self.get(9),self.get(4)),(0,1,1,3,1))
        self.finish_step();self.task(2)
        self.assertEqual(self.lib.aa_observe(self.f,0,0),1);self.assertEqual(self.lib.aa_observe(self.f,1,0),1)
        self.assertEqual(self.lib.ac_receipt(self.f),-1)
        self.assertEqual((self.lib.aa_get(self.f,3),self.get(1),self.get(7),self.get(9)),(0,2,1,3))
        self.finish_step(True);self.assertEqual(self.lib.b30_sync(self.f),1);self.assertEqual(self.lib.sf_retire(self.f,0),1)
        self.assertEqual((self.get(1),self.get(4),self.get(9),self.get(15)),(2,3,0,1))
        print('same actual TLS TASK -> durable scheduled owner -> original delivery/K6 -> readonly observation; original nononeway session refuses command receipt, original READY/waitpid alone permit normal retirement',flush=True)

    def test_wrong_task_versions_epoch_and_namespace_never_qualify_as_readonly_receipt(self):
        self.live();self.task()
        for bad in range(1,7):self.assertLess(self.lib.aa_observe(self.f,0,bad),0)
        self.assertEqual((self.get(1),self.get(9),self.lib.aa_get(self.f,3)),(1,3,0))

    def test_closed_or_replaced_original_inbox_store_refuses_existing_ram_result(self):
        for mode in (1,2,3):
            with self.subTest(mode=mode):
                try:
                    self.live();self.task();self.assertEqual(self.lib.aa_observe(self.f,0,0),1)
                    self.lib.ac_store(self.f,mode)
                    self.assertLess(self.lib.aa_observe(self.f,0,0),0)
                    self.assertEqual((self.get(1),self.get(9),self.lib.aa_get(self.f,3)),(1,3,0))
                finally:self.reset_case()

    def test_pure_association_store_revocation_after_query_cannot_return_a_receipt(self):
        for mode in (4,5,6):
            with self.subTest(mode=mode):
                try:
                    self.live();self.task();self.lib.ac_store(self.f,mode)
                    self.assertLess(self.lib.aa_observe(self.f,0,0),0)
                    self.assertEqual((self.get(1),self.get(9),self.lib.aa_get(self.f,3)),(1,3,0))
                finally:self.reset_case()

if __name__=='__main__':unittest.main()

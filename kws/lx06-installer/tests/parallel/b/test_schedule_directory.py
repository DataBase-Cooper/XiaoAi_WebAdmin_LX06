"""Actual shared-root sources and original global runner, stores, OPEN and K6.

Host-only: clock/acquire/remote result remain explicit injected boundaries.
The adapter consumes a complete owner-supplied registry, not a production
directory enumerator or an acoustic/global-idle acceptance claim.
"""
import hashlib
import json
import os
from pathlib import Path
import shlex
import subprocess
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[5]
INSTALLER=ROOT/'kws/lx06-installer'
DRAFT=ROOT/'docs/plan/parallel-evidence/a/settings-draft'
WEB=INSTALLER/'hooks/webd'
BRIDGE=INSTALLER/'runtime/dialogue-core/bridge'
CONTRACT=INSTALLER/'runtime/common/bridge-contract'


class ScheduleDirectory(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temporary=tempfile.TemporaryDirectory(prefix='lx06-global-schedule-build-',dir='/var/tmp')
        cls.addClassCleanup(cls.temporary.cleanup);cls.work=Path(cls.temporary.name)
        cls.evidence=Path(os.environ.get('LX06_DIRECTORY_EVIDENCE',cls.work/'evidence'))
        cls.evidence.mkdir(parents=True,exist_ok=True)
        sources=[DRAFT/'extension-objects.c',DRAFT/'ctl-config.c',DRAFT/'schedule-directory.c',BRIDGE/'object_schedule_directory.c']
        sources += [DRAFT/'schedule-hash.c',ROOT/'kws/lx06-installer/hooks/unified/dropbear-2017.75/libtomcrypt/src/hashes/sha2/sha256.c']
        sources += [CONTRACT/n for n in ('caps.c','caps_json.c','describe.c')]
        sources += [BRIDGE/n for n in ('wire.c','discovery.c','operation.c','schedule_calendar.c','schedule.c',
            'schedule_policy.c','schedule_run.c','inbox_store.c','result_inbox.c','result_delivery.c',
            'object_flow.c','object_schedule.c','schedule_session.c','schedule_session_run.c','schedule_owner.c',
            'flow_session.c','flow_session_log.c','flow_owner_store.c','flow_owner_handoff.c',
            'flow_session_ledger.c','flow.c','flow_journal.c','system_op.c','system_file.c','session.c')]
        sources += [Path(__file__).parent/'shared/schedule_directory_fixture.c']
        flags=['gcc','-std=c11','-Wall','-Wextra','-Werror','-fstack-usage','-Wno-unused-function',
            '-Wno-misleading-indentation','-Wno-deprecated-declarations',
            '-DLX06_EXTENSION_OBJECTS_FIXTURE','-DLX06_SETTINGS_DRAFT_FIXTURE',
            '-DLX06_INTERACTIVE_FLOW_FIXTURE','-I'+str(WEB),'-I'+str(DRAFT)]
        flags += ['-DARGTYPE=4','-I'+str(ROOT/'kws/lx06-installer/hooks/unified/dropbear-2017.75'),
                  '-I'+str(ROOT/'kws/lx06-installer/hooks/unified/dropbear-2017.75/libtomcrypt/src/headers')]
        cls.binaries=[];observations=[];builds=[]
        for name,extra in [('native',['-O2']),('sanitized',['-O1','-g','-fsanitize=address,undefined','-fno-omit-frame-pointer','-no-pie'])]:
            target=cls.work/name;target.mkdir();objects=[]
            for i,source in enumerate(sources):
                obj=target/(str(i)+'-'+source.stem+'.o');dep=obj.with_suffix('.d')
                command=flags+extra+['-MD','-MF',str(dep),'-c',str(source),'-o',str(obj)]
                run=subprocess.run(command,capture_output=True,text=True,timeout=120)
                label=name+'-'+str(i)
                (cls.evidence/(label+'-build.log')).write_text(run.stdout+run.stderr)
                (cls.evidence/(label+'-command.json')).write_text(json.dumps(command,indent=2)+'\n')
                if run.returncode:raise AssertionError(run.stderr)
                usage=obj.with_suffix('.su')
                if usage.exists():(cls.evidence/(label+'.su')).write_text(usage.read_text())
                entries=[]
                for value in shlex.split(dep.read_text().replace('\\\n',' ').split(':',1)[1]):
                    path=Path(value).resolve();data=path.read_bytes();digest=hashlib.sha256(data).hexdigest()
                    frozen=cls.evidence/'inputs'/digest;frozen.parent.mkdir(exist_ok=True)
                    if not frozen.exists():frozen.write_bytes(data)
                    entries.append(dict(path=str(path),sha256=digest,bytes=len(data)))
                (cls.evidence/(label+'.d')).write_text(dep.read_text())
                observations.append(dict(build=name,source=str(source),inputs=entries));objects.append(obj)
            binary=target/'consumer'
            command=['gcc']+extra+list(map(str,objects))+['-Wl,--wrap=fsync','-Wl,--wrap=syscall','-lcrypto','-o',str(binary)]
            run=subprocess.run(command,capture_output=True,text=True,timeout=120)
            (cls.evidence/(name+'-link-command.json')).write_text(json.dumps(command,indent=2)+'\n')
            (cls.evidence/(name+'-link.log')).write_text(run.stdout+run.stderr)
            if run.returncode:raise AssertionError(run.stderr)
            builds.append(dict(build=name,sha256=hashlib.sha256(binary.read_bytes()).hexdigest()))
            cls.binaries.append((name,binary))
        (cls.evidence/'dependencies.json').write_text(json.dumps(observations,indent=2)+'\n')
        (cls.evidence/'builds.json').write_text(json.dumps(builds,indent=2)+'\n')

    @staticmethod
    def config(script,count=1):
        return {'version':1,'items':[dict(id='one' if i==0 else 'item_'+str(i),
            enabled=script=='second' and i==0,calendar={'kind':'daily'},time={'kind':'fixed','at':'10:00'},
            run={'action':'demo.search','params':{'query':script+' actual local data'}}) for i in range(count)]}

    def case(self,mode):
        reports=[]
        for build,binary in self.binaries:
            with self.subTest(build=build,mode=mode),tempfile.TemporaryDirectory(prefix='lx06-directory-state-',dir='/var/tmp') as temporary:
                base=Path(temporary)
                for name in ('scripts','settings','carrier','uploads','state','state/first','state/second'):(base/name).mkdir(mode=0o700)
                schema={'version':1,'title':'Actual directory config','fields':[],
                    'actions':[{'id':'save','label':'save','fields':[]}]}
                files={'settings/.lock':''}
                for short in ('first','second'):
                    name=(short+'.sh') if mode!=12 or short=='first' else ('z'*64)
                    files['scripts/'+name]='#!/bin/sh\n# '+short+'\n# LX06-EXTENSION-BEGIN\n# '+json.dumps(schema)+'\n# LX06-EXTENSION-END\nexit 2\n'
                    files['settings/'+name+'.json']='{"schema":1,"values":{}}'
                    count=(16 if short=='first' else 17) if mode==3 else (16 if mode==10 else 1)
                    files['carrier/'+name+'.json']=json.dumps(self.config(short,count))
                    files['uploads/'+name]='WRONG UPLOAD CONTENT MUST NOT BE LOADED'
                # Explicit empty carriers still belong to the global snapshot.
                files['scripts/empty.sh']=files['scripts/first.sh']
                files['settings/empty.sh.json']='{"schema":1,"values":{}}'
                files['carrier/empty.sh.json']='{"version":1,"items":[]}'
                if mode==1:files={'settings/.lock':''}
                if mode==2:
                    for i in range(300):files['scripts/unconfigured_'+str(i)]='ELF or script without schedules'
                if mode==11:
                    files={'settings/.lock':''}
                    for i in range(40):
                        name='empty_'+str(i)
                        files['scripts/'+name]='#!/bin/sh\n'
                        files['settings/'+name+'.json']='{"schema":1,"values":{}}'
                        files['carrier/'+name+'.json']='{"version":1,"items":[]}'
                if mode==4:files['carrier/first.sh.json']+=' '*65536
                if mode==5:files['carrier/orphan.sh.json']='{"version":1,"items":[]}'
                if mode==6:files['carrier/unrecognized']='{}'
                if mode==7:files['carrier/second.sh.json']='{"version":1,"items":['
                if mode==8:files.pop('scripts/second.sh')
                if mode==9:
                    for i in range(1100):files['scripts/'+('m'*55)+str(i)]='no schedule'
                if mode==13:
                    # Full encoded configuration is precisely 64KiB, not per-file.
                    total=sum(len(v.encode()) for k,v in files.items() if k.startswith('carrier/'))
                    files['carrier/first.sh.json']+=' '*(65536-total)
                files['scripts/.appmeta']='metadata is not executable'
                for name,value in files.items():
                    path=base/name;path.write_text(value);path.chmod(0o755 if name.startswith('scripts/') else 0o600)
                if mode==14:
                    # Invalid configured persistent source cannot fallback to uploads.
                    (base/'scripts/first.sh').unlink();(base/'scripts/first.sh').symlink_to(base/'uploads/first.sh')
                command=[str(binary),str(base),str(mode)]
                import time
                started=time.monotonic()
                run=subprocess.run(command,capture_output=True,text=True,timeout=40,
                    env={**os.environ,'ASAN_OPTIONS':'detect_leaks=1:abort_on_error=1'})
                label=self._testMethodName+'-'+str(mode)+'-'+build
                (self.evidence/(label+'.log')).write_text(run.stdout+run.stderr)
                (self.evidence/(label+'.json')).write_text(json.dumps(dict(command=command,exit_code=run.returncode,
                    input_sha256={name:hashlib.sha256(value.encode()).hexdigest() for name,value in files.items()},
                    stdout=run.stdout,elapsed_s=time.monotonic()-started,runtime_authorized=False),indent=2)+'\n')
                self.assertEqual(run.returncode,0,run.stderr)
                report=json.loads(run.stdout);reports.append(report);print(label,report,flush=True)
        return reports

    def test_actual_deployed_same_directory_sources_use_original_open_k6_reap(self):
        for r in self.case(0):
            self.assertEqual((r['sends'],r['k6_rows']),(1,1))
            self.assertEqual(r['open']['script_id'],'second.sh')
            self.assertEqual(r['open']['params'],{'query':'second actual local data'})
            self.assertGreater(r['A_retained_bytes'],128*1024)
    def test_empty_configuration_and_more_than_32_explicit_empty_carriers(self):
        for mode in (1,11):
            for r in self.case(mode):self.assertEqual((r['sends'],r['acquires']),(0,0))
    def test_complete_listing_exceeds_ui_256_without_omission(self):self.case(2)
    def test_global_32_disabled_count_33_and_total_encoded_64k(self):
        for mode in (3,4,10,13):self.case(mode)
    def test_orphan_ambiguous_malformed_and_absent_persistent_no_upload_fallback(self):
        for mode in (5,6,7,8,14):self.case(mode)
    def test_snapshot_scratch_overflow_fails_instead_of_truncating(self):self.case(9)
    def test_full_64_byte_script_name_69_byte_settings_and_carrier(self):self.case(12)
    def test_complete_snapshot_add_delete_rename_directory_empty_lock_and_permissions(self):
        for mode in (20,21,22,23,24,25,26,27,29):
            for r in self.case(mode):self.assertEqual((r['sends'],r['acquires']),(0,0))
    def test_failed_reload_leaves_original_registry_and_no_partial_publish(self):self.case(28)
    def test_successful_private_reload_shares_lock_without_replacing_old_consumer(self):self.case(30)
    def test_added_script_during_acquire_and_carrier_during_intent_never_send(self):
        for mode in (31,32):
            for r in self.case(mode):self.assertEqual((r['sends'],r['acquires']),(0,1))
    def test_directory_registry_requires_exact_script_association(self):self.case(34)
    def test_lexical_scan_refuses_concurrent_addition_and_malformed_getdents(self):
        for mode in (41,42):self.case(mode)

if __name__=='__main__':unittest.main()

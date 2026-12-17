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


class GlobalScheduleRegistry(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temporary=tempfile.TemporaryDirectory(prefix='lx06-global-schedule-build-',dir='/var/tmp')
        cls.addClassCleanup(cls.temporary.cleanup);cls.work=Path(cls.temporary.name)
        cls.evidence=Path(os.environ.get('LX06_GLOBAL_SCHEDULE_EVIDENCE',cls.work/'evidence'))
        cls.evidence.mkdir(parents=True,exist_ok=True)
        sources=[DRAFT/'extension-objects.c',DRAFT/'ctl-config.c']
        sources += [DRAFT/'schedule-hash.c',ROOT/'kws/lx06-installer/hooks/unified/dropbear-2017.75/libtomcrypt/src/hashes/sha2/sha256.c']
        sources += [CONTRACT/n for n in ('caps.c','caps_json.c','describe.c')]
        sources += [BRIDGE/n for n in ('wire.c','discovery.c','operation.c','schedule_calendar.c','schedule.c',
            'schedule_policy.c','schedule_run.c','inbox_store.c','result_inbox.c','result_delivery.c',
            'object_flow.c','object_schedule.c','schedule_session.c','schedule_session_run.c','schedule_owner.c',
            'flow_session.c','flow_session_log.c','flow_owner_store.c','flow_owner_handoff.c',
            'flow_session_ledger.c','flow.c','flow_journal.c','system_op.c','system_file.c','session.c')]
        sources += [Path(__file__).parent/'shared/global_schedule_registry_fixture.c']
        flags=['gcc','-std=c11','-Wall','-Wextra','-Werror','-Wno-unused-function',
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
                entries=[]
                for value in shlex.split(dep.read_text().replace('\\\n',' ').split(':',1)[1]):
                    path=Path(value).resolve();data=path.read_bytes();digest=hashlib.sha256(data).hexdigest()
                    frozen=cls.evidence/'inputs'/digest;frozen.parent.mkdir(exist_ok=True)
                    if not frozen.exists():frozen.write_bytes(data)
                    entries.append(dict(path=str(path),sha256=digest,bytes=len(data)))
                (cls.evidence/(label+'.d')).write_text(dep.read_text())
                observations.append(dict(build=name,source=str(source),inputs=entries));objects.append(obj)
            binary=target/'consumer'
            command=['gcc']+extra+list(map(str,objects))+['-Wl,--wrap=fsync','-lcrypto','-o',str(binary)]
            run=subprocess.run(command,capture_output=True,text=True,timeout=120)
            (cls.evidence/(name+'-link-command.json')).write_text(json.dumps(command,indent=2)+'\n')
            (cls.evidence/(name+'-link.log')).write_text(run.stdout+run.stderr)
            if run.returncode:raise AssertionError(run.stderr)
            builds.append(dict(build=name,sha256=hashlib.sha256(binary.read_bytes()).hexdigest()))
            cls.binaries.append((name,binary))
        (cls.evidence/'dependencies.json').write_text(json.dumps(observations,indent=2)+'\n')
        (cls.evidence/'builds.json').write_text(json.dumps(builds,indent=2)+'\n')

    @staticmethod
    def config(script,count=1,first=False):
        items=[]
        for i in range(count):
            items.append(dict(id='one' if i==0 else 'item_'+str(i),enabled=i==0 and (script=='second' or first),
                calendar={'kind':'daily'},time={'kind':'fixed','at':'10:00'},
                run={'action':'demo.search','params':{'query':script+' actual local data'}}))
        return dict(version=1,items=items)

    def case(self,mode):
        reports=[]
        for build,binary in self.binaries:
            with self.subTest(build=build,mode=mode),tempfile.TemporaryDirectory(prefix='lx06-global-schedule-state-',dir='/var/tmp') as temporary:
                base=Path(temporary)
                for name in ('scripts','settings','carrier','state','state/first','state/second'):(base/name).mkdir(mode=0o700)
                schema={'version':1,'title':'Synthetic shared config','fields':[],
                    'actions':[{'id':'save','label':'save','fields':[]}]}
                files={'settings/.lock':''}
                for i,name in enumerate(('first','second')):
                    files['scripts/'+name+'.sh']='#!/bin/sh\n# '+name+'\n# LX06-EXTENSION-BEGIN\n# '+json.dumps(schema)+'\n# LX06-EXTENSION-END\nexit 2\n'
                    files['settings/'+name+'.json']='{"schema":1,"values":{}}'
                    count=16 if mode in (9,10) else 1
                    if mode==10 and i:count=17
                    files['carrier/'+name+'.json']=json.dumps(self.config(name,count,mode==12))
                for name,value in files.items():
                    path=base/name;path.write_text(value);path.chmod(0o600)
                command=[str(binary),str(base),str(mode)]
                run=subprocess.run(command,capture_output=True,text=True,timeout=20,
                    env={**os.environ,'ASAN_OPTIONS':'detect_leaks=1:abort_on_error=1'})
                label=self._testMethodName+'-'+str(mode)+'-'+build
                (self.evidence/(label+'.log')).write_text(run.stdout+run.stderr)
                (self.evidence/(label+'.json')).write_text(json.dumps(dict(command=command,exit_code=run.returncode,
                    input_sha256={name:hashlib.sha256(value.encode()).hexdigest() for name,value in files.items()},
                    stdout=run.stdout,runtime_authorized=False),indent=2)+'\n')
                self.assertEqual(run.returncode,0,run.stderr)
                report=json.loads(run.stdout);reports.append(report);print(label,report,flush=True)
        return reports

    def test_second_script_uses_own_params_and_scoped_task_then_k6_reap(self):
        for r in self.case(0):
            self.assertEqual((r['selected'],r['sends'],r['k6_rows'],r['held']),(1,1,1,[0,0]))
            self.assertEqual(r['open']['script_id'],'second')
            self.assertEqual(r['open']['params'],{'query':'second actual local data'})
    def test_disabled_nonselected_script_settings_carrier_or_lock_change_blocks_start(self):
        for mode in (1,2,3,4):
            for r in self.case(mode):self.assertEqual((r['sends'],r['acquires']),(0,0))
    def test_complete_registry_coverage_and_owner_identity_required(self):
        for mode in (5,6):self.case(mode)
    def test_duplicate_script_name_and_duplicate_real_source_refuse(self):
        for mode in (7,8):self.case(mode)
    def test_32_total_including_disabled_and_33_refusal(self):
        for r in self.case(9):self.assertEqual((r['total'],r['sends']),(32,1))
        for r in self.case(10):self.assertEqual((r['total'],r['sends'],r['acquires']),(33,0,0))
    def test_unreconciled_nonselected_script_blocks_entire_runner(self):self.case(11)
    def test_actual_unknown_first_script_blocks_second_without_release(self):
        for r in self.case(12):self.assertEqual((r['sends'],r['held'],r['status']),(1,[1,0],4))
    def test_atomic_busy_has_no_claim_or_send(self):self.case(13)
    def test_source_change_inside_original_acquire_closes_without_send(self):self.case(14)
    def test_source_change_during_durable_intent_never_reaches_send(self):self.case(15)
    def test_single_script_compatibility_adapter_refuses_global_registry(self):self.case(16)
    def test_replaced_sources_do_not_erase_selected_terminal_retirement(self):self.case(17)
    def test_k6_and_reap_still_required_for_second_script_release(self):self.case(18)
    def test_reconfiguration_requires_candidate_invalidation_and_quiescence(self):self.case(19)
    def test_invalid_nonselected_source_clears_candidate_without_overwriting_output(self):self.case(20)
    def test_legacy_actual_consumer_after_shared_start_release_extraction(self):
        for mode in (21,22,23):self.case(mode)


if __name__=='__main__':unittest.main()

"""Actual shared-root sources and original global runner, stores, OPEN and K6.

Host-only: clock/acquire/remote result remain explicit injected boundaries.
The adapter consumes the actual complete-directory loader and original runner.
Production registration and acoustic/global-idle acceptance remain open.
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


class CompactSchedule(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temporary=tempfile.TemporaryDirectory(prefix='lx06-global-schedule-build-',dir='/var/tmp')
        cls.addClassCleanup(cls.temporary.cleanup);cls.work=Path(cls.temporary.name)
        cls.evidence=Path(os.environ.get('LX06_COMPACT_EVIDENCE',cls.work/'evidence'))
        cls.evidence.mkdir(parents=True,exist_ok=True)
        sources=[DRAFT/'extension-objects.c',DRAFT/'ctl-config.c',DRAFT/'schedule-compact-directory.c',BRIDGE/'object_schedule_compact.c']
        sources += [DRAFT/'schedule-hash.c',ROOT/'kws/lx06-installer/hooks/unified/dropbear-2017.75/libtomcrypt/src/hashes/sha2/sha256.c']
        sources += [CONTRACT/n for n in ('caps.c','caps_json.c','describe.c')]
        sources += [BRIDGE/n for n in ('wire.c','discovery.c','operation.c','schedule_calendar.c','schedule.c',
            'schedule_policy.c','schedule_run.c','schedule_state_owner.c','schedule_state_catalogue.c','inbox_store.c','result_inbox.c','result_delivery.c',
            'object_flow.c','object_schedule.c','schedule_session.c','schedule_session_run.c','schedule_owner.c',
            'flow_session.c','flow_session_log.c','flow_owner_store.c','flow_owner_handoff.c',
            'flow_session_ledger.c','flow.c','flow_journal.c','system_op.c','system_file.c','session.c')]
        sources += [Path(__file__).parent/'shared/compact_schedule_fixture.c']
        flags=['gcc','-std=c11','-Wall','-Wextra','-Werror','-fstack-usage','-Wno-unused-function',
            '-Wno-misleading-indentation',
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
            command=['gcc']+extra+list(map(str,objects))+['-Wl,--wrap=fsync','-Wl,--wrap=malloc','-Wl,--wrap=calloc','-Wl,--wrap=realloc','-Wl,--wrap=free','-lcrypto','-o',str(binary)]
            run=subprocess.run(command,capture_output=True,text=True,timeout=120)
            (cls.evidence/(name+'-link-command.json')).write_text(json.dumps(command,indent=2)+'\n')
            (cls.evidence/(name+'-link.log')).write_text(run.stdout+run.stderr)
            if run.returncode:raise AssertionError(run.stderr)
            builds.append(dict(build=name,sha256=hashlib.sha256(binary.read_bytes()).hexdigest()))
            cls.binaries.append((name,binary))
        (cls.evidence/'dependencies.json').write_text(json.dumps(observations,indent=2)+'\n')
        (cls.evidence/'builds.json').write_text(json.dumps(builds,indent=2)+'\n')

    def case(self,mode):
        reports=[]
        for build,binary in self.binaries:
            with self.subTest(build=build,mode=mode),tempfile.TemporaryDirectory(prefix='lx06-compact-state-',dir='/var/tmp') as temporary:
                base=Path(temporary)
                for name in ('scripts','settings','carrier','uploads','state'):(base/name).mkdir(mode=0o700)
                if 15<=mode<=18:(base/'global').mkdir(mode=0o700)
                for i in range(33):(base/'state'/('%02d'%i)).mkdir(mode=0o700)
                count=32 if mode in (1,12,13) else 33 if mode==10 else 2
                names=['s%02d.sh'%i for i in range(count)] if count>2 else ['first.sh','second.sh']
                files={'settings/.lock':''}
                if mode==11:names=[]
                for i,name in enumerate(names):
                    files['scripts/'+name]='#!/bin/sh\n# actual retained '+name+'\nexit 2\n'
                    files['settings/'+name+'.json']='{"schema":1,"values":{}}'
                    run={'action':'demo.search','params':{'query':'actual selected source '+name}}
                    if mode==7 and i==len(names)-1:run={'flow':'configured_flow'}
                    if mode==9 and i==len(names)-1:run['params']['query']='x'*8100
                    config={'version':1,'items':[{'id':'one','enabled':i==len(names)-1,
                        'calendar':{'kind':'daily'},'time':{'kind':'fixed','at':'10:00'},'run':run}]}
                    files['carrier/'+name+'.json']=json.dumps(config)
                    files['uploads/'+name]='WRONG uploaded source'
                if mode!=11:
                    files['scripts/empty.sh']='#!/bin/sh\n'
                    files['settings/empty.sh.json']='{"schema":1,"values":{}}'
                    files['carrier/empty.sh.json']='{"version":1,"items":[]}'
                files['scripts/.appmeta']='non-executable metadata'
                for name,value in files.items():
                    path=base/name;path.write_text(value);path.chmod(0o755 if name.startswith('scripts/') else 0o600)
                command=[str(binary),str(base),str(mode)]
                import time
                began=time.monotonic()
                run=subprocess.run(command,capture_output=True,text=True,timeout=60,
                    env={**os.environ,'ASAN_OPTIONS':'detect_leaks=1:abort_on_error=1'})
                label=self._testMethodName+'-'+str(mode)+'-'+build
                (self.evidence/(label+'.log')).write_text(run.stdout+run.stderr)
                (self.evidence/(label+'.json')).write_text(json.dumps(dict(command=command,exit_code=run.returncode,
                    elapsed_s=time.monotonic()-began,input_sha256={name:hashlib.sha256(value.encode()).hexdigest() for name,value in files.items()},
                    stdout=run.stdout,runtime_authorized=False),indent=2)+'\n')
                self.assertEqual(run.returncode,0,run.stderr)
                result=json.loads(run.stdout);reports.append(result);print(label,result,flush=True)
        return reports

    def test_actual_compact_source_to_original_open_k6_and_real_reap(self):
        for r in self.case(0):
            self.assertEqual((r['sends'],r['k6']),(1,1));self.assertLess(r['B_pool'],4608)
            self.assertEqual(r['open']['script_id'],'second.sh')
    def test_32_scripts_32_tasks_64_original_retired_history_records(self):
        for r in self.case(1):self.assertEqual((r['sends'],r['k6'],r['A_sources']),(1,1,32*392))
    def test_complete_directory_changes_after_acquire_and_during_intent_never_send(self):
        for mode in (2,3):
            for r in self.case(mode):self.assertEqual((r['sends'],r['acquires']),(0,1))
    def test_empty_source_change_invalidates_global_candidate(self):self.case(4)
    def test_actual_unknown_keeps_source_and_blocks_reset(self):self.case(5)
    def test_forged_run_reference_does_not_authorize_render_or_send(self):self.case(6)
    def test_scheduled_flow_is_saved_but_not_authorized(self):self.case(7)
    def test_atomic_busy_has_no_claim_and_releases_only_unsent_hold(self):self.case(8)
    def test_one_open_buffer_accounts_for_identity_suffix_and_wipes_on_overflow(self):self.case(9)
    def test_33_tasks_discard_complete_unpublished_stage_without_partial_registry(self):self.case(10)
    def test_empty_config_retains_real_root_scope_until_unbind(self):self.case(11)
    def test_old_and_new_32_source_generations_share_original_state_and_workspace(self):
        for r in self.case(12):
            self.assertEqual((r['sends'],r['k6']),(1,1))
            retained=sum(r[k] for k in ('B_pool','B_original_storage','A_root','A_sources','directory','A_workspace','OPEN','staged_additional'))
            self.assertLess(retained,128*1024)
            print('actual retained old/new generation bytes',retained,'plus measured stack and allocator overhead',flush=True)
    def test_paired_original_k6_baseline_and_schedule_full_staging_heap(self):
        baseline=self.case(100);scheduled=self.case(13)
        for base,run in zip(baseline,scheduled):
            self.assertEqual(base['k6_added_heap_peak'],185392+192*1024)
            self.assertEqual(run['k6_added_heap_peak']-base['k6_added_heap_peak'],2864)
            self.assertEqual((base['k6'],run['k6'],run['sends'],run['heap_remaining']),(1,1,1,0))
            self.assertEqual(sorted(x['bytes'] for x in base['k6_allocations']),[185392,192*1024])
            self.assertEqual(sorted(x['bytes'] for x in run['k6_allocations']),[2864,185392,192*1024])

    def test_global_65th_history_edit_refuses_without_mutating_state_or_poisoning_legal_action(self):
        for r in self.case(15):
            self.assertEqual((r['quota_history'],r['quota_edit_denied'],r['sends'],r['k6']),(64,1,1,1))
    def test_exact_global_64kib_refuses_growth_but_allows_same_size_original_action(self):
        for r in self.case(16):
            self.assertEqual((r['quota_bytes'],r['quota_edit_denied'],r['sends'],r['k6']),(65536,1,1,1))
    def test_global_lease_loss_after_durable_intent_never_reaches_original_send(self):
        for r in self.case(17):self.assertEqual((r['sends'],r['quota_post_refused']),(0,1))
    def test_existing_unknown_resumes_only_original_durable_k6_and_real_reap_when_overquota(self):
        for r in self.case(18):
            self.assertEqual((r['quota_history'],r['quota_recovery_closed'],r['sends'],r['k6']),(65,1,1,1))

if __name__=='__main__':unittest.main()

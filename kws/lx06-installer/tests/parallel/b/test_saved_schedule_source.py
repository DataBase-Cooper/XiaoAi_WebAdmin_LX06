"""Retained native schedule files through original config/runner/disk/K6.

Host clock, atomic resource owner and remote result are synthetic boundaries.
Production registration, all-device idle and device acceptance remain absent.
"""
import hashlib
import json
import os
from pathlib import Path
import shlex
import shutil
import subprocess
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[5]
INSTALLER=ROOT/'kws/lx06-installer'
DRAFT=ROOT/'docs/plan/parallel-evidence/a/settings-draft'
WEB=INSTALLER/'hooks/webd'
BRIDGE=INSTALLER/'runtime/dialogue-core/bridge'
COMMON=INSTALLER/'runtime/common/bridge-contract'


class SavedScheduleSource(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temporary=tempfile.TemporaryDirectory(prefix='lx06-saved-schedule-build-')
        cls.addClassCleanup(cls.temporary.cleanup);cls.work=Path(cls.temporary.name)
        cls.evidence=Path(os.environ.get('LX06_SAVED_SCHEDULE_EVIDENCE',cls.work/'evidence'))
        cls.evidence.mkdir(parents=True,exist_ok=True)
        sources=[DRAFT/'extension-objects.c',DRAFT/'ctl-config.c']
        sources += [DRAFT/'schedule-hash.c',ROOT/'kws/lx06-installer/hooks/unified/dropbear-2017.75/libtomcrypt/src/hashes/sha2/sha256.c']
        sources += [COMMON/n for n in ('caps.c','caps_json.c','describe.c')]
        sources += [BRIDGE/n for n in ('wire.c','discovery.c','operation.c','schedule_calendar.c','schedule.c',
            'schedule_policy.c','schedule_run.c','inbox_store.c','result_inbox.c','result_delivery.c',
            'object_flow.c','object_schedule.c','schedule_session.c','schedule_session_run.c','schedule_owner.c',
            'flow_session.c','flow_session_log.c','flow_owner_store.c','flow_owner_handoff.c',
            'flow_session_ledger.c','flow.c','flow_journal.c','system_op.c','system_file.c','session.c')]
        sources += [Path(__file__).parent/'shared/saved_schedule_source_fixture.c']
        # Same current saved-source compilation flags as the original U40
        # consumer. No fixed-A export override, second parser or relaxed gate.
        flags=['gcc','-std=c11','-Wall','-Wextra','-Werror','-Wno-unused-function',
               '-Wno-misleading-indentation','-Wno-deprecated-declarations','-MD',
               '-DLX06_EXTENSION_OBJECTS_FIXTURE','-DLX06_SETTINGS_DRAFT_FIXTURE',
               '-DLX06_INTERACTIVE_FLOW_FIXTURE','-I'+str(WEB),'-I'+str(DRAFT)]
        flags += ['-DARGTYPE=4','-I'+str(ROOT/'kws/lx06-installer/hooks/unified/dropbear-2017.75'),
                  '-I'+str(ROOT/'kws/lx06-installer/hooks/unified/dropbear-2017.75/libtomcrypt/src/headers')]
        cls.binaries=[]
        for name,extra in [('native',['-O2']),('sanitized',['-O1','-g','-fsanitize=address,undefined','-fno-omit-frame-pointer','-no-pie'])]:
            binary=cls.work/name
            command=flags+extra+list(map(str,sources))+['-Wl,--wrap=fsync','-lcrypto','-o',str(binary)]
            result=subprocess.run(command,capture_output=True,text=True,timeout=120)
            (cls.evidence/(name+'-build.log')).write_text(result.stdout+result.stderr)
            (cls.evidence/(name+'-command.json')).write_text(json.dumps(command,indent=2)+'\n')
            if result.returncode:raise AssertionError(result.stderr)
            cls.binaries.append((name,binary))
        observations=[]
        for dep in sorted(cls.work.glob('*.d')):
            shutil.copyfile(dep,cls.evidence/dep.name);entries=[]
            for name in shlex.split(dep.read_text().replace('\\\n',' ').split(':',1)[1]):
                path=Path(name).resolve();data=path.read_bytes();digest=hashlib.sha256(data).hexdigest()
                target=cls.evidence/'inputs'/digest;target.parent.mkdir(parents=True,exist_ok=True)
                if not target.exists():target.write_bytes(data)
                entries.append({'path':str(path),'sha256':digest,'bytes':len(data)})
            observations.append({'depfile':dep.name,'inputs':entries})
        (cls.evidence/'dependencies.json').write_text(json.dumps(observations,indent=2)+'\n')

    @staticmethod
    def config():
        return {'version':1,'items':[{'id':'one','enabled':True,'calendar':{'kind':'daily'},
            'time':{'kind':'fixed','at':'10:00'},'run':{'action':'demo.search','params':{'query':'synthetic'}}}]}

    def case(self,mode,config=None,raw=None,symlink=False):
        self.case_sequence=getattr(self,'case_sequence',0)+1
        results=[]
        for build,binary in self.binaries:
            with self.subTest(build=build),tempfile.TemporaryDirectory(prefix='lx06-saved-schedule-state-') as temporary:
                base=Path(temporary)
                for name in ('scripts','settings','carrier','state'):(base/name).mkdir(mode=0o700)
                schema={'version':1,'title':'Synthetic schedule','fields':[],
                        'actions':[{'id':'save','label':'save','fields':[]}]}
                files={'scripts/fixture.sh':'#!/bin/sh\n# LX06-EXTENSION-BEGIN\n# '+json.dumps(schema)+'\n# LX06-EXTENSION-END\nexit 2\n',
                       'settings/fixture.json':'{"schema":1,"values":{}}',
                       'settings/.lock':'',
                       'carrier/definition.json':raw if raw is not None else json.dumps(config or self.config())}
                for name,data in files.items():
                    path=base/name;path.write_text(data);path.chmod(0o600)
                if symlink:
                    path=base/'scripts/fixture.sh';path.rename(base/'scripts/actual.sh');path.symlink_to('actual.sh')
                command=[str(binary),str(base),str(mode)]
                result=subprocess.run(command,capture_output=True,text=True,timeout=15,
                    env={**os.environ,'ASAN_OPTIONS':'detect_leaks=1:abort_on_error=1'})
                label=self._testMethodName+'-'+str(self.case_sequence)+'-'+str(mode)+'-'+build
                (self.evidence/(label+'.log')).write_text(result.stdout+result.stderr)
                (self.evidence/(label+'.json')).write_text(json.dumps({
                    'command':command,'exit_code':result.returncode,'symlink':symlink,
                    'input_sha256':{name:hashlib.sha256(data.encode()).hexdigest() for name,data in files.items()},
                    'stdout':result.stdout,'runtime_authorized':False},indent=2)+'\n')
                self.assertEqual(result.returncode,0,result.stderr)
                report=json.loads(result.stdout);results.append(report)
                print(label,report,flush=True)
        return results

    def test_saved_source_to_actual_open_terminal_k6_and_release(self):
        for result in self.case(0):self.assertEqual((result['sends'],result['k6_rows'],result['held']),(1,1,0))
    def test_source_changes_before_start_never_acquire_or_send(self):
        for mode in range(1,6):
            for result in self.case(mode):self.assertEqual((result['acquires'],result['sends']),(0,0))
    def test_bad_config_retains_no_dispatchable_owner(self):
        for raw in ('{"version":1,"items":[{}]}','{"version":1,"flows":[]}', '{"version":1,"items":[],"unknown":1}'):
            self.case(6,raw=raw)
    def test_default_disabled_and_silent(self):
        doc=self.config();del doc['items'][0]['enabled'];self.case(7,config=doc)
    def test_unknown_retains_exact_original_hold(self):self.case(8)
    def test_changed_source_does_not_erase_original_terminal_obligations(self):self.case(9)
    def test_source_close_revokes_unheld_schedule_view(self):self.case(10)
    def test_original_settings_lock_contention_refuses(self):self.case(11)
    def test_symlink_source_refuses(self):self.case(12,symlink=True)
    def test_full_64k_carrier_uses_original_schedule_limit(self):
        raw=json.dumps(self.config());self.case(0,raw=raw+' '*(65536-len(raw)))
        self.case(6,raw=raw+' '*(65537-len(raw)))
    def test_change_during_loading_preserves_previous_object_and_busy_guard(self):self.case(14)
    def test_original_flow_loader_and_close_behavior_remain(self):
        raw='{"version":1,"flows":[]}'
        self.case(15,raw=raw+' '*(32768-len(raw)))
        self.case(19,raw=raw+' '*(32769-len(raw)))
    def test_schedule_carrier_is_not_accepted_by_legacy_flow_entry(self):self.case(19)
    def test_current_caps_clock_and_idle_gates_remain(self):
        for mode in (16,17,18):self.case(mode)


if __name__=='__main__':unittest.main()

"""Actual same-settings-root lock sharing for retained schedule sources."""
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
WEB=ROOT/'kws/lx06-installer/hooks/webd'
DRAFT=ROOT/'docs/plan/parallel-evidence/a/settings-draft'


class SavedScheduleLock(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temporary=tempfile.TemporaryDirectory(prefix='lx06-schedule-lock-build-')
        cls.addClassCleanup(cls.temporary.cleanup);cls.work=Path(cls.temporary.name)
        cls.evidence=Path(os.environ.get('LX06_SCHEDULE_LOCK_EVIDENCE',cls.work/'evidence'))
        cls.evidence.mkdir(parents=True,exist_ok=True);cls.binaries=[];commands=[]
        sources=[DRAFT/'extension-objects.c',DRAFT/'ctl-config.c',Path(__file__).parent/'shared/saved_schedule_lock_fixture.c']
        sources += [DRAFT/'schedule-hash.c',ROOT/'kws/lx06-installer/hooks/unified/dropbear-2017.75/libtomcrypt/src/hashes/sha2/sha256.c']
        flags=['gcc','-std=c11','-Wall','-Wextra','-Werror','-Wno-unused-function',
               '-Wno-misleading-indentation','-Wno-deprecated-declarations',
               '-DLX06_EXTENSION_OBJECTS_FIXTURE','-DLX06_SETTINGS_DRAFT_FIXTURE',
               '-DLX06_INTERACTIVE_FLOW_FIXTURE','-I'+str(WEB),'-I'+str(DRAFT)]
        flags += ['-DARGTYPE=4','-I'+str(ROOT/'kws/lx06-installer/hooks/unified/dropbear-2017.75'),
                  '-I'+str(ROOT/'kws/lx06-installer/hooks/unified/dropbear-2017.75/libtomcrypt/src/headers')]
        for build,extra in [('native',['-O2']),('sanitized',['-O1','-g','-fsanitize=address,undefined','-fno-omit-frame-pointer','-no-pie'])]:
            objects=[]
            for index,source in enumerate(sources):
                obj=cls.work/(build+'-'+str(index)+'.o');dep=cls.evidence/(build+'-'+str(index)+'.d')
                command=flags+extra+['-c','-MD','-MF',str(dep),str(source),'-o',str(obj)]
                commands.append(command);r=subprocess.run(command,capture_output=True,text=True,timeout=120)
                (cls.evidence/(obj.stem+'.log')).write_text(r.stdout+r.stderr)
                (cls.evidence/'commands.json').write_text(json.dumps(commands,indent=2)+'\n')
                if r.returncode:raise AssertionError(r.stderr)
                objects.append(obj)
            binary=cls.work/build;command=['gcc',*extra,*map(str,objects),'-lcrypto','-o',str(binary)]
            commands.append(command);r=subprocess.run(command,capture_output=True,text=True,timeout=120)
            (cls.evidence/(build+'-link.log')).write_text(r.stdout+r.stderr)
            (cls.evidence/'commands.json').write_text(json.dumps(commands,indent=2)+'\n')
            if r.returncode:raise AssertionError(r.stderr)
            cls.binaries.append((build,binary))
        observations=[]
        for dep in sorted(cls.evidence.glob('*.d')):
            entries=[]
            for value in shlex.split(dep.read_text().replace('\\\n',' ').split(':',1)[1]):
                path=Path(value).resolve();data=path.read_bytes();digest=hashlib.sha256(data).hexdigest()
                frozen=cls.evidence/'inputs'/digest;frozen.parent.mkdir(parents=True,exist_ok=True)
                if not frozen.exists():frozen.write_bytes(data)
                entries.append({'path':str(path),'sha256':digest,'bytes':len(data)})
            observations.append({'depfile':dep.name,'inputs':entries})
        (cls.evidence/'dependencies.json').write_text(json.dumps(observations,indent=2)+'\n')

    def case(self,mode):
        for build,binary in self.binaries:
            with self.subTest(build=build),tempfile.TemporaryDirectory(prefix='lx06-schedule-lock-state-') as temp:
                base=Path(temp)
                for name in ('scripts','settings','carriers','other-settings'):(base/name).mkdir(mode=0o700)
                for directory in ('settings','other-settings'):(base/directory/'.lock').touch(mode=0o600)
                for name in ('first','second'):
                    files={f'scripts/{name}.sh':f'#!/bin/sh\n# synthetic {name}\nexit 2\n',
                           f'settings/{name}.json':json.dumps({'schema':1,'values':{'label':name}}),
                           f'other-settings/{name}.json':'{}'}
                    doc={'version':1,'items':[{'id':name,'enabled':True,'calendar':{'kind':'daily'},
                        'time':{'kind':'fixed','at':'10:00'},'run':{'action':'demo.search','params':{'query':name}}}]}
                    if mode==7 and name=='second':doc={'version':1,'items':[{}]}
                    if mode==9 and name=='first':doc={'version':1,'flows':[]}
                    files[f'carriers/{name}.json']=json.dumps(doc)
                    for path,data in files.items():(base/path).write_text(data);(base/path).chmod(0o600)
                command=[str(binary),str(base),str(mode)]
                r=subprocess.run(command,capture_output=True,text=True,timeout=10,
                    env={**os.environ,'ASAN_OPTIONS':'detect_leaks=1:abort_on_error=1'})
                label=self._testMethodName+'-'+str(mode)+'-'+build
                (self.evidence/(label+'.log')).write_text(r.stdout+r.stderr)
                self.assertEqual(r.returncode,0,r.stderr);report=json.loads(r.stdout)
                (self.evidence/(label+'.json')).write_text(json.dumps({'command':command,'exit_code':r.returncode,
                    'consumer_result':report,'runtime_authorized':False},indent=2)+'\n')
                print(label,report,flush=True)

    def test_two_real_scripts_share_same_root_and_donor_may_close_first(self):self.case(0)
    def test_child_may_close_first_without_unlocking_donor(self):self.case(5)
    def test_held_sources_keep_original_close_and_revoke_obligations(self):self.case(6)
    def test_bad_new_config_preserves_owner_and_releases_failed_dup(self):self.case(7)
    def test_other_root_stale_lock_source_and_unbound_donor_refuse(self):
        for mode in (1,2,3,4,9,10,11):self.case(mode)


if __name__=='__main__':unittest.main()

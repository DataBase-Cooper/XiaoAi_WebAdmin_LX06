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


class SavedSourceNames(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temporary=tempfile.TemporaryDirectory(prefix='lx06-schedule-lock-build-')
        cls.addClassCleanup(cls.temporary.cleanup);cls.work=Path(cls.temporary.name)
        cls.evidence=Path(os.environ.get('LX06_SAVED_NAMES_EVIDENCE',cls.work/'evidence'))
        cls.evidence.mkdir(parents=True,exist_ok=True);cls.binaries=[];commands=[]
        sources=[DRAFT/'extension-objects.c',DRAFT/'ctl-config.c',Path(__file__).parent/'shared/saved_source_names_fixture.c']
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

    def case(self,lengths,mode=0,reject=False):
        for build,binary in self.binaries:
            with self.subTest(build=build,lengths=lengths,mode=mode),tempfile.TemporaryDirectory(prefix='lx06-saved-names-state-') as temp:
                base=Path(temp);names=['s'*lengths[0],'s'*(lengths[1]-5)+'.json','s'*(lengths[2]-5)+'.json']
                for name in ('scripts','settings','carriers'):(base/name).mkdir(mode=0o700)
                (base/'settings/.lock').touch(mode=0o600)
                schedule=json.dumps({'version':1,'items':[{'id':'one','enabled':True,'calendar':{'kind':'daily'},'time':{'kind':'fixed','at':'10:00'},'run':{'action':'demo.search','params':{'query':'original typed consumer'}}}]})
                for index,directory in enumerate(('scripts','settings','carriers')):
                    data=['#!/bin/sh\nexit 2\n','{"schema":1,"values":{"label":"retained"}}',json.dumps({'version':1,'flows':[]}) if mode==1 else schedule][index]
                    for name in (names[index],('donor.sh','donor.json','donor.json')[index]):
                        (base/directory/name).write_text(data);(base/directory/name).chmod(0o600)
                command=[str(binary),str(base),*names,str(mode),'1' if reject else '0']
                r=subprocess.run(command,capture_output=True,text=True,timeout=10,env={**os.environ,'ASAN_OPTIONS':'detect_leaks=1:abort_on_error=1'})
                label=self._testMethodName+'-'+str(lengths)+'-'+str(mode)+'-'+build
                (self.evidence/(label+'.log')).write_text(r.stdout+r.stderr)
                self.assertEqual(r.returncode,0,r.stderr);report=json.loads(r.stdout)
                (self.evidence/(label+'.json')).write_text(json.dumps({'command':command,'exit_code':r.returncode,'consumer_result':report,'runtime_authorized':False},indent=2)+'\n')
                print(label,report,flush=True)

    def test_full_script_name_and_json_suffix_use_actual_consumer(self):self.case((64,69,69))
    def test_full_names_with_original_shared_lock(self):self.case((64,69,69),2)
    def test_storage_boundary_and_each_overflow_refuse_without_owner_change(self):
        self.case((79,79,79))
        for i in range(3):
            sizes=[64,69,69];sizes[i]=80;self.case(tuple(sizes),reject=True)
    def test_previous_short_names_and_flow_family_remain_usable(self):
        self.case((8,10,10));self.case((8,10,10),1);self.case((64,69,69),1)

if __name__=='__main__':unittest.main()

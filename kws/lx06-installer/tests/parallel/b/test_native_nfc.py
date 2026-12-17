"""Pinned Unicode conformance and real original EO/compact callback consumers."""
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
COMMON=INSTALLER/'runtime/common'
BRIDGE=INSTALLER/'runtime/dialogue-core/bridge'
DRAFT=ROOT/'docs/plan/parallel-evidence/a/settings-draft'
WEB=INSTALLER/'hooks/webd'
SHARED=Path(__file__).parent/'shared'
VENDOR=INSTALLER/'hooks/unified/dropbear-2017.75'


class NativeNfc(unittest.TestCase):
    def test_pinned_unicode_vectors_original_flow_and_compact_source_callbacks(self):
        data=Path(os.environ['LX06_NFC_DATA'])
        self.assertEqual(hashlib.sha256((data/'NormalizationTest.txt').read_bytes()).hexdigest(),
            '871238e37e3be0696ec2bd0891119a041b052da1a84485eda05a5438724b223e')
        with tempfile.TemporaryDirectory(prefix='lx06-native-nfc-build-',dir='/var/tmp') as temporary:
            work=Path(temporary);evidence=Path(os.environ.get('LX06_NFC_EVIDENCE',work/'evidence'))
            evidence.mkdir(parents=True,exist_ok=True);observations=[]
            sources=[COMMON/'unicode-nfc.c',SHARED/'native_nfc_vectors.c',DRAFT/'extension-objects.c',
                BRIDGE/'object_flow.c',DRAFT/'schedule-compact-directory.c',BRIDGE/'object_schedule_compact.c',BRIDGE/'schedule_state_owner.c',BRIDGE/'schedule_state_catalogue.c',
                BRIDGE/'schedule_calendar.c',SHARED/'native_nfc_consumer.c',DRAFT/'ctl-config.c',
                DRAFT/'schedule-hash.c',VENDOR/'libtomcrypt/src/hashes/sha2/sha256.c']
            flags=['-std=c11','-Wall','-Wextra','-Werror','-fstack-usage','-ffunction-sections','-fdata-sections']
            old_flags=['-Wno-unused-function','-Wno-misleading-indentation',
                '-DLX06_EXTENSION_OBJECTS_FIXTURE','-DLX06_SETTINGS_DRAFT_FIXTURE','-DLX06_INTERACTIVE_FLOW_FIXTURE',
                '-I'+str(WEB),'-I'+str(DRAFT),'-DARGTYPE=4','-I'+str(VENDOR),'-I'+str(VENDOR/'libtomcrypt/src/headers')]
            for build,extra in [('native',['-O2']),('sanitized',['-O1','-g','-fsanitize=address,undefined','-fno-omit-frame-pointer','-no-pie'])]:
                objects=[]
                for i,source in enumerate(sources):
                    label=build+'-'+str(i);obj=work/(label+'.o');dep=evidence/(label+'.d')
                    command=['gcc']+flags+extra+([] if i==0 else old_flags)+['-MD','-MF',str(dep),'-c',str(source),'-o',str(obj)]
                    result=subprocess.run(command,capture_output=True,text=True,timeout=120)
                    (evidence/(label+'-command.json')).write_text(json.dumps(command,indent=2)+'\n')
                    (evidence/(label+'-build.log')).write_text(result.stdout+result.stderr)
                    self.assertEqual(result.returncode,0,result.stderr)
                    (evidence/(label+'.su')).write_text(obj.with_suffix('.su').read_text())
                    entries=[]
                    for value in shlex.split(dep.read_text().replace('\\\n',' ').split(':',1)[1]):
                        path=Path(value).resolve();raw=path.read_bytes();digest=hashlib.sha256(raw).hexdigest()
                        frozen=evidence/'inputs'/digest;frozen.parent.mkdir(exist_ok=True)
                        if not frozen.exists():frozen.write_bytes(raw)
                        entries.append(dict(path=str(path),sha256=digest,bytes=len(raw)))
                    observations.append(dict(build=build,source=str(source),inputs=entries));objects.append(obj)
                for kind,indices in [('vectors',[0,1]),('consumer',[0,2,3,4,5,6,7,8,9,10])]:
                    selected=os.environ.get('LX06_NFC_CASES')
                    if selected and build+'-'+kind not in selected.split(','):continue
                    binary=work/(build+'-'+kind)
                    command=['gcc']+extra+['-Wl,--gc-sections']+[str(objects[i]) for i in indices]+['-lcrypto','-o',str(binary)]
                    result=subprocess.run(command,capture_output=True,text=True,timeout=120)
                    (evidence/(build+'-'+kind+'-link-command.json')).write_text(json.dumps(command,indent=2)+'\n')
                    (evidence/(build+'-'+kind+'-link.log')).write_text(result.stdout+result.stderr)
                    self.assertEqual(result.returncode,0,result.stderr)
                    state=work/(build+'-state');state.mkdir(exist_ok=True)
                    for name in ('scripts','settings','carrier'):(state/name).mkdir(exist_ok=True,mode=0o700)
                    for relative,text in {'scripts/actual.sh':'#!/bin/sh\n','settings/actual.sh.json':'{"schema":1,"values":{}}',
                        'settings/.lock':'','carrier/actual.sh.json':'{}'}.items():
                        path=state/relative;path.write_text(text);path.chmod(0o755 if relative.startswith('scripts/') else 0o600)
                    command=[str(binary),str(data/'NormalizationTest.txt' if kind=='vectors' else state)]
                    result=subprocess.run(command,capture_output=True,text=True,timeout=120,env={**os.environ,'ASAN_OPTIONS':'detect_leaks=1:abort_on_error=1'})
                    (evidence/(build+'-'+kind+'.log')).write_text(result.stdout+result.stderr)
                    (evidence/(build+'-'+kind+'.json')).write_text(json.dumps(dict(command=command,binary_sha256=hashlib.sha256(binary.read_bytes()).hexdigest(),exit_code=result.returncode,stdout=result.stdout,runtime_authorized=False),indent=2)+'\n')
                    self.assertEqual(result.returncode,0,result.stderr);print(build,kind,result.stdout.strip(),flush=True)
                if build=='native':
                    for tool in ('size','nm'):
                        command=[tool,'-A' if tool=='size' else '-u',str(objects[0])]
                        result=subprocess.run(command,capture_output=True,text=True,check=True)
                        (evidence/('native-provider-'+tool+'.txt')).write_text(result.stdout)
                        if tool=='nm':self.assertEqual(result.stdout.strip(),'','provider must have no unresolved library/allocator dependencies')
            (evidence/'dependencies.json').write_text(json.dumps(observations,indent=2)+'\n')


if __name__=='__main__':unittest.main()

"""Real retained compact source -> original saved FLOW -> original typed inputs."""
import hashlib,json,os,shlex,subprocess,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[5]
INSTALLER=ROOT/'kws/lx06-installer';DRAFT=ROOT/'docs/plan/parallel-evidence/a/settings-draft'
WEB=INSTALLER/'hooks/webd';VENDOR=INSTALLER/'hooks/unified/dropbear-2017.75'


class CompactSavedFlow(unittest.TestCase):
    def test_actual_source_lock_schema_identity_and_original_typed_consumer(self):
        with tempfile.TemporaryDirectory(prefix='lx06-compact-saved-flow-',dir='/var/tmp') as temporary:
            work=Path(temporary);evidence=Path(os.environ.get('LX06_COMPACT_FLOW_SOURCE_EVIDENCE',work/'evidence'))
            evidence.mkdir(parents=True,exist_ok=True);dependencies=[]
            sources=[DRAFT/'extension-objects.c',DRAFT/'ctl-config.c',DRAFT/'schedule-hash.c',
                VENDOR/'libtomcrypt/src/hashes/sha2/sha256.c',INSTALLER/'runtime/common/unicode-nfc.c',
                INSTALLER/'runtime/dialogue-core/bridge/object_flow.c',Path(__file__).parent/'shared/compact_saved_flow_fixture.c']
            flags=['gcc','-std=c11','-Wall','-Wextra','-Werror','-Wno-unused-function','-Wno-misleading-indentation',
                '-ffunction-sections','-fdata-sections','-fstack-usage','-DLX06_EXTENSION_OBJECTS_FIXTURE',
                '-DLX06_SETTINGS_DRAFT_FIXTURE','-DLX06_INTERACTIVE_FLOW_FIXTURE','-DARGTYPE=4',
                '-I'+str(WEB),'-I'+str(DRAFT),'-I'+str(VENDOR),'-I'+str(VENDOR/'libtomcrypt/src/headers')]
            for build,extra in [('native',['-O2']),('sanitized',['-O1','-g','-fsanitize=address,undefined','-fno-omit-frame-pointer','-no-pie'])]:
                objects=[]
                for i,source in enumerate(sources):
                    label=build+'-'+str(i);obj=work/(label+'.o');dep=evidence/(label+'.d')
                    command=flags+extra+['-MD','-MF',str(dep),'-c',str(source),'-o',str(obj)]
                    p=subprocess.run(command,capture_output=True,text=True,timeout=120)
                    (evidence/(label+'-command.json')).write_text(json.dumps(command,indent=2)+'\n')
                    (evidence/(label+'-build.log')).write_text(p.stdout+p.stderr);self.assertEqual(p.returncode,0,p.stderr)
                    (evidence/(label+'.su')).write_text(obj.with_suffix('.su').read_text());entries=[]
                    for value in shlex.split(dep.read_text().replace('\\\n',' ').split(':',1)[1]):
                        path=Path(value).resolve();data=path.read_bytes();digest=hashlib.sha256(data).hexdigest();out=evidence/'inputs'/digest;out.parent.mkdir(exist_ok=True)
                        if not out.exists():out.write_bytes(data)
                        entries.append(dict(path=str(path),sha256=digest,bytes=len(data)))
                    dependencies.append(dict(build=build,source=str(source),inputs=entries));objects.append(obj)
                binary=work/build;command=['gcc']+extra+['-Wl,--gc-sections']+list(map(str,objects))+['-o',str(binary)]
                p=subprocess.run(command,capture_output=True,text=True,timeout=120)
                (evidence/(build+'-link-command.json')).write_text(json.dumps(command,indent=2)+'\n')
                (evidence/(build+'-link.log')).write_text(p.stdout+p.stderr);self.assertEqual(p.returncode,0,p.stderr)
                for mode in range(11):
                    state=work/(build+'-'+str(mode));state.mkdir(mode=0o700)
                    for name in ('scripts','settings','carrier','flows'):(state/name).mkdir(mode=0o700)
                    inputs={'QUERY':'typed\nquery','COUNT':2,'FLAG':True}
                    schedule={'version':1,'items':[{'id':'task','calendar':{'kind':'daily'},'time':{'kind':'fixed','at':'10:00'},'run':{'flow':'é','inputs':inputs}}]}
                    flow={'version':1,'flows':[{'name':'é','inputs':{'QUERY':{'type':'string'},'COUNT':{'type':'int'},'FLAG':{'type':'bool'}},
                        'steps':[{'id':'step','action':'demo.search','params':{'query':{'$ref':'input.QUERY'},'count':{'$ref':'input.COUNT'},'flag':{'$ref':'input.FLAG'}}}]}]}
                    files={'scripts/actual.sh':'#!/bin/sh\n','settings/actual.sh.json':'{"schema":1,"values":{}}','settings/.lock':'',
                        'carrier/actual.sh.json':json.dumps(schedule,ensure_ascii=False),'flows/actual.sh.json':json.dumps(flow,ensure_ascii=False)}
                    for relative,data in files.items():
                        path=state/relative;path.write_text(data);path.chmod(0o755 if relative.startswith('scripts/') else 0o600)
                    command=[str(binary),str(state),str(mode)];p=subprocess.run(command,capture_output=True,text=True,timeout=60,env={**os.environ,'ASAN_OPTIONS':'detect_leaks=1:abort_on_error=1'})
                    (evidence/(build+'-'+str(mode)+'.log')).write_text(p.stdout+p.stderr)
                    (evidence/(build+'-'+str(mode)+'.json')).write_text(json.dumps(dict(command=command,exit_code=p.returncode,stdout=p.stdout,
                        inputs={k:hashlib.sha256(v.encode()).hexdigest() for k,v in files.items()},binary_sha256=hashlib.sha256(binary.read_bytes()).hexdigest(),runtime_authorized=False),indent=2)+'\n')
                    self.assertEqual(p.returncode,0,p.stderr);print(build,json.loads(p.stdout),flush=True)
            (evidence/'dependencies.json').write_text(json.dumps(dependencies,indent=2)+'\n')


if __name__=='__main__':unittest.main()

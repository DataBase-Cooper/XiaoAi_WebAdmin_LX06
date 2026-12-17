"""Small-stack full-source hashing through the retained A owner and typed B copy."""
import hashlib,json,os,shlex,subprocess,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[5]
INSTALLER=ROOT/'kws/lx06-installer';DRAFT=ROOT/'docs/plan/parallel-evidence/a/settings-draft'
WEB=INSTALLER/'hooks/webd';VENDOR=INSTALLER/'hooks/unified/dropbear-2017.75'
class CompactSavedHash(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory(prefix='lx06-compact-saved-hash-',dir='/var/tmp');cls.addClassCleanup(cls.tmp.cleanup);cls.work=Path(cls.tmp.name)
        cls.evidence=Path(os.environ.get('LX06_COMPACT_SAVED_HASH_EVIDENCE',cls.work/'evidence'));cls.evidence.mkdir(parents=True,exist_ok=True)
        sources=[DRAFT/'extension-objects.c',DRAFT/'ctl-config.c',DRAFT/'schedule-hash.c',VENDOR/'libtomcrypt/src/hashes/sha2/sha256.c',INSTALLER/'runtime/common/unicode-nfc.c',INSTALLER/'runtime/dialogue-core/bridge/object_flow.c',Path(__file__).parent/'shared/compact_saved_hash_fixture.c']
        flags=['gcc','-std=c11','-Wall','-Wextra','-Werror','-Wno-unused-function','-Wno-misleading-indentation','-ffunction-sections','-fdata-sections','-fstack-usage','-DLX06_EXTENSION_OBJECTS_FIXTURE','-DLX06_SETTINGS_DRAFT_FIXTURE','-DLX06_INTERACTIVE_FLOW_FIXTURE','-DARGTYPE=4','-I'+str(WEB),'-I'+str(DRAFT),'-I'+str(VENDOR),'-I'+str(VENDOR/'libtomcrypt/src/headers'),'-I'+str(INSTALLER/'runtime/common'),'-I'+str(INSTALLER/'runtime/dialogue-core/bridge')]
        cls.binaries=[];dependencies=[]
        for build,extra in [('native',['-O2']),('sanitized',['-O1','-g','-fsanitize=address,undefined','-fno-omit-frame-pointer','-no-pie'])]:
            objects=[]
            for i,source in enumerate(sources):
                label=f'{build}-{i}';obj=cls.work/(label+'.o');dep=cls.evidence/(label+'.d');cmd=flags+extra+['-MD','-MF',str(dep),'-c',str(source),'-o',str(obj)]
                p=subprocess.run(cmd,capture_output=True,text=True,timeout=120);(cls.evidence/(label+'-build.json')).write_text(json.dumps(dict(command=cmd,exit_code=p.returncode,stdout=p.stdout,stderr=p.stderr),indent=2)+'\n')
                if p.returncode:raise AssertionError(p.stderr)
                (cls.evidence/(label+'.su')).write_text(obj.with_suffix('.su').read_text());rows=[]
                for token in shlex.split(dep.read_text().replace('\\\n',' ').split(':',1)[1]):
                    path=Path(token).resolve();data=path.read_bytes();sha=hashlib.sha256(data).hexdigest();q=cls.evidence/'inputs'/sha;q.parent.mkdir(exist_ok=True)
                    if not q.exists():q.write_bytes(data)
                    rows.append(dict(path=str(path),sha256=sha,bytes=len(data)))
                dependencies.append(dict(build=build,source=str(source),inputs=rows));objects.append(obj)
            binary=cls.work/build;cmd=['gcc']+extra+['-Wl,--gc-sections']+list(map(str,objects))+['-Wl,--wrap=pread','-o',str(binary)]
            p=subprocess.run(cmd,capture_output=True,text=True,timeout=120);(cls.evidence/(build+'-link.json')).write_text(json.dumps(dict(command=cmd,exit_code=p.returncode,stdout=p.stdout,stderr=p.stderr),indent=2)+'\n')
            if p.returncode:raise AssertionError(p.stderr)
            cls.binaries.append((build,binary))
        (cls.evidence/'dependencies.json').write_text(json.dumps(dependencies,indent=2)+'\n')
    def case(self,label,script_size=4097,mode=0,which=0,expected=True):
        for build,binary in self.binaries:
            with self.subTest(case=label,build=build):
                state=self.work/(build+'-'+label);state.mkdir(mode=0o700)
                for name in ('scripts','settings','carrier','flows'):(state/name).mkdir(mode=0o700)
                schedule={'version':1,'items':[{'id':'task','calendar':{'kind':'daily'},'time':{'kind':'fixed','at':'10:00'},'run':{'flow':'f','inputs':{'QUERY':'actual'}}}]}
                flow={'version':1,'flows':[{'name':'f','inputs':{'QUERY':{'type':'string'}},'steps':[{'id':'s','action':'demo.search','params':{'query':{'$ref':'input.QUERY'}}}]}]}
                raw=json.dumps(flow,separators=(',',':')).encode();settings=b'{"schema":1,"values":{}}'
                files={'scripts/actual.sh':b'#!/bin/sh\n'+b'#'*(script_size-10),'settings/actual.sh.json':settings+b' '*(8192-len(settings)),'settings/.lock':b'','carrier/actual.sh.json':json.dumps(schedule,separators=(',',':')).encode(),'flows/actual.sh.json':raw+b' '*(32768-len(raw))}
                for name,data in files.items():
                    q=state/name;q.write_bytes(data);q.chmod(0o755 if name.startswith('scripts/') else 0o600)
                cmd=[str(binary),str(state),str(mode),str(which),str(int(expected))]
                p=subprocess.run(cmd,capture_output=True,text=True,timeout=90,env={**os.environ,'ASAN_OPTIONS':'detect_leaks=1:abort_on_error=1'})
                (self.evidence/(build+'-'+label+'.json')).write_text(json.dumps(dict(command=cmd,exit_code=p.returncode,stdout=p.stdout,stderr=p.stderr,binary_sha256=hashlib.sha256(binary.read_bytes()).hexdigest(),inputs={k:hashlib.sha256(v).hexdigest() for k,v in files.items()},runtime_authorized=False),indent=2)+'\n')
                self.assertEqual(p.returncode,0,p.stdout+p.stderr);result=json.loads(p.stdout);self.assertEqual(result['current'],int(expected))
    def test_all_source_bytes_at_stream_boundaries_and_original_capacity(self):
        for size in (511,512,513,4095,4096,4097,1048576):self.case('bytes-'+str(size),script_size=size)
    def test_original_short_reads_and_interrupted_reads_hash_every_byte(self):
        self.case('short',mode=1)
        for slot in range(3):self.case('eintr-'+str(slot),mode=2,which=slot)
    def test_eof_error_and_last_byte_corruption_refuse_without_releasing_original_hold(self):
        for mode in (3,4,5):
            for slot in range(3):self.case(f'failure-{mode}-{slot}',mode=mode,which=slot,expected=False)
if __name__=='__main__':unittest.main()

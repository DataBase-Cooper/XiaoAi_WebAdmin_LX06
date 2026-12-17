# Readonly complete catalogue through real original stores and shared codec.
import hashlib,json,os,shlex,subprocess,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[5]
BRIDGE=ROOT/'kws/lx06-installer/runtime/dialogue-core/bridge'
DRAFT=ROOT/'docs/plan/parallel-evidence/a/settings-draft'
VENDOR=ROOT/'kws/lx06-installer/hooks/unified/dropbear-2017.75'
class StateCatalogue(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.work=Path(tempfile.mkdtemp(prefix='lx06-catalogue-consumer-',dir='/var/tmp'))
        cls.evidence=Path(os.environ.get('LX06_CATALOGUE_EVIDENCE',cls.work/'evidence'));cls.evidence.mkdir(parents=True)
        sources=[BRIDGE/x for x in ('schedule_state_catalogue.c','schedule.c','schedule_calendar.c','inbox_store.c')]+[DRAFT/'schedule-hash.c',VENDOR/'libtomcrypt/src/hashes/sha2/sha256.c',Path(__file__).parent/'shared/schedule_state_catalogue_fixture.c']
        flags=['gcc','-std=c11','-Wall','-Wextra','-Werror','-Wno-misleading-indentation','-Wno-unused-function','-DARGTYPE=4','-fstack-usage','-I'+str(BRIDGE),'-I'+str(DRAFT),'-I'+str(VENDOR),'-I'+str(VENDOR/'libtomcrypt/src/headers')]
        cls.binaries=[];dependencies=[]
        for build,extra in [('native',['-O2']),('sanitized',['-O1','-g','-fsanitize=address,undefined','-fno-omit-frame-pointer','-no-pie'])]:
            objects=[]
            for i,source in enumerate(sources):
                label=f'{build}-{i}';obj=cls.evidence/(label+'.o');dep=cls.evidence/(label+'.d');cmd=flags+extra+['-MD','-MF',str(dep),'-c',str(source),'-o',str(obj)]
                p=subprocess.run(cmd,capture_output=True,text=True,timeout=120);(cls.evidence/(label+'-build.json')).write_text(json.dumps(dict(command=cmd,exit_code=p.returncode,stdout=p.stdout,stderr=p.stderr),indent=2)+'\n');assert p.returncode==0,p.stderr
                rows=[]
                for token in shlex.split(dep.read_text().replace('\\\n',' ').split(':',1)[1]):
                    q=Path(token).resolve();raw=q.read_bytes();sha=hashlib.sha256(raw).hexdigest();blob=cls.evidence/'inputs'/sha;blob.parent.mkdir(exist_ok=True)
                    if not blob.exists():blob.write_bytes(raw)
                    rows.append(dict(path=str(q),sha256=sha,bytes=len(raw)))
                dependencies.append(dict(build=build,source=str(source),inputs=rows,object_sha256=hashlib.sha256(obj.read_bytes()).hexdigest()));objects.append(obj)
            binary=cls.evidence/build
            cmd=['gcc']+extra+list(map(str,objects))+['-Wl,--wrap='+x for x in ('openat','write','unlinkat','renameat','mkdirat','fsync','flock')]+['-o',str(binary)]
            p=subprocess.run(cmd,capture_output=True,text=True,timeout=120);(cls.evidence/(build+'-link.json')).write_text(json.dumps(dict(command=cmd,exit_code=p.returncode,stdout=p.stdout,stderr=p.stderr),indent=2)+'\n');assert p.returncode==0,p.stderr
            cls.binaries.append((build,binary))
        (cls.evidence/'dependencies.json').write_text(json.dumps(dependencies,indent=2)+'\n')
    def case(self,mode):
        for build,binary in self.binaries:
            with self.subTest(build=build,mode=mode):
                state=self.work/f'{build}-{mode}';state.mkdir(mode=0o700);cmd=[str(binary),str(state),str(mode)]
                p=subprocess.run(cmd,capture_output=True,text=True,timeout=90,env={**os.environ,'ASAN_OPTIONS':'detect_leaks=1:abort_on_error=1'})
                (self.evidence/f'{build}-case-{mode}.json').write_text(json.dumps(dict(command=cmd,exit_code=p.returncode,stdout=p.stdout,stderr=p.stderr,binary_sha256=hashlib.sha256(binary.read_bytes()).hexdigest(),runtime_authorized=False),indent=2)+'\n')
                self.assertEqual(p.returncode,0,p.stdout+p.stderr);r=json.loads(p.stdout);self.assertEqual(r['rc'],1 if mode==0 else -1)
    def test_complete_more_than32_archives_real_history_intent_and_owned_store(self):self.case(0)
    def test_work_bound_self_lock_absent_unsafe_temp_crc_and_resolver_refuse_without_publication(self):
        for mode in (1,2,3,4,5,6,7,11,12,13,14,15,16):self.case(mode)
    def test_added_alias_and_busy_guards_preserve_original_borrowed_scratch(self):
        for mode in (0,17,18,19):self.case(mode)
    def test_root_and_child_swap_refuse_preserve_state_and_borrowed_offsets(self):
        for mode in (8,9):self.case(mode)
if __name__=='__main__':unittest.main()

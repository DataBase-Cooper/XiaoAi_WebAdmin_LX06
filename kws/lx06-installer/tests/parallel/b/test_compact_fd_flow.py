"""Original compact saved FLOW byte-source equivalence and real refusal owner.

No device, network, dispatch or resource-budget acceptance is supplied here.
"""
import hashlib,json,os,shlex,subprocess,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[5]
INSTALLER=ROOT/'kws/lx06-installer';DRAFT=ROOT/'docs/plan/parallel-evidence/a/settings-draft'
WEB=INSTALLER/'hooks/webd';VENDOR=INSTALLER/'hooks/unified/dropbear-2017.75'

class CompactFDFlow(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory(prefix='lx06-compact-fd-flow-',dir='/var/tmp');cls.addClassCleanup(cls.tmp.cleanup);cls.work=Path(cls.tmp.name)
        cls.evidence=Path(os.environ.get('LX06_COMPACT_FD_EVIDENCE',cls.work/'evidence'));cls.evidence.mkdir(parents=True,exist_ok=True)
        flags=['gcc','-std=c11','-Wall','-Wextra','-Werror','-Wno-unused-function','-Wno-misleading-indentation','-ffunction-sections','-fdata-sections','-fstack-usage','-DLX06_EXTENSION_OBJECTS_FIXTURE','-DLX06_SETTINGS_DRAFT_FIXTURE','-DLX06_INTERACTIVE_FLOW_FIXTURE','-DARGTYPE=4','-I'+str(WEB),'-I'+str(DRAFT),'-I'+str(VENDOR),'-I'+str(VENDOR/'libtomcrypt/src/headers'),'-I'+str(INSTALLER/'runtime/common'),'-I'+str(INSTALLER/'runtime/dialogue-core/bridge')]
        sources=[DRAFT/'extension-objects.c',DRAFT/'ctl-config.c',DRAFT/'schedule-hash.c',VENDOR/'libtomcrypt/src/hashes/sha2/sha256.c',INSTALLER/'runtime/common/unicode-nfc.c',INSTALLER/'runtime/dialogue-core/bridge/object_flow.c',Path(__file__).parent/'shared/compact_fd_flow_fixture.c']
        dependencies=[];cls.binaries=[]
        for build,extra in [('native',['-O2']),('sanitized',['-O1','-g','-fsanitize=address,undefined','-fno-omit-frame-pointer','-no-pie'])]:
            objects=[]
            for i,source in enumerate(sources):
                label=f'{build}-{i}';obj=cls.work/(label+'.o');dep=cls.evidence/(label+'.d');cmd=flags+extra+['-MD','-MF',str(dep),'-c',str(source),'-o',str(obj)]
                p=subprocess.run(cmd,capture_output=True,text=True,timeout=120);(cls.evidence/(label+'-command.json')).write_text(json.dumps(cmd,indent=2)+'\n');(cls.evidence/(label+'-build.log')).write_text(p.stdout+p.stderr)
                if p.returncode:raise AssertionError(p.stderr)
                (cls.evidence/(label+'.su')).write_text(obj.with_suffix('.su').read_text());rows=[]
                for token in shlex.split(dep.read_text().replace('\\\n',' ').split(':',1)[1]):
                    path=Path(token).resolve();data=path.read_bytes();sha=hashlib.sha256(data).hexdigest();q=cls.evidence/'inputs'/sha;q.parent.mkdir(exist_ok=True)
                    if not q.exists():q.write_bytes(data)
                    rows.append(dict(path=str(path),sha256=sha,bytes=len(data)))
                dependencies.append(dict(build=build,source=str(source),inputs=rows));objects.append(obj)
            binary=cls.work/build;cmd=['gcc']+extra+['-Wl,--gc-sections']+list(map(str,objects))+['-Wl,--wrap=pread,--wrap=calloc,--wrap=free','-o',str(binary)]
            p=subprocess.run(cmd,capture_output=True,text=True,timeout=120);(cls.evidence/(build+'-link-command.json')).write_text(json.dumps(cmd,indent=2)+'\n');(cls.evidence/(build+'-link.log')).write_text(p.stdout+p.stderr)
            if p.returncode:raise AssertionError(p.stderr)
            cls.binaries.append((build,binary))
        (cls.evidence/'dependencies.json').write_text(json.dumps(dependencies,indent=2)+'\n')

    def raw(self,value='boundary',position=None,needle=None,ascii_only=False):
        flow={'version':1,'flows':[{'name':'é','inputs':{'QUERY':{'type':'string','max':8192}},'steps':[{'id':'step','action':'demo.search','params':{'query':{'$ref':'input.QUERY'},'value':value}}]}]}
        raw=json.dumps(flow,ensure_ascii=ascii_only,separators=(',',':')).encode()
        prefix=32 if position is None else position-raw.index(needle)
        self.assertGreaterEqual(prefix,0);raw=b' '*prefix+raw;self.assertLessEqual(len(raw),32768)
        return raw+b' '*(32768-len(raw))

    def case(self,label,raw,mode=0,expected=True):
        for build,binary in self.binaries:
            with self.subTest(case=label,build=build):
                folder=self.work/(build+'-'+label);folder.mkdir(mode=0o700)
                for name in ('scripts','settings','carrier','flows'):(folder/name).mkdir(mode=0o700)
                schedule={'version':1,'items':[{'id':'task','calendar':{'kind':'daily'},'time':{'kind':'fixed','at':'10:00'},'run':{'flow':'é','inputs':{'QUERY':'typed'}}}]}
                files={'scripts/actual.sh':b'#!/bin/sh\n','settings/actual.sh.json':b'{"schema":1,"values":{}}','settings/.lock':b'','settings/replacement.lock':b'','carrier/actual.sh.json':json.dumps(schedule,ensure_ascii=False,separators=(',',':')).encode(),'flows/actual.sh.json':raw,'flows/replacement.json':raw}
                for name,data in files.items():
                    q=folder/name;q.write_bytes(data);q.chmod(0o755 if name.startswith('scripts/') else 0o600)
                cmd=[str(binary),str(folder),str(mode),str(int(expected))];p=subprocess.run(cmd,capture_output=True,text=True,timeout=60,env={**os.environ,'ASAN_OPTIONS':'detect_leaks=1:abort_on_error=1'})
                target=self.evidence/(build+'-'+label);target.with_suffix('.log').write_text(p.stdout+p.stderr);target.with_suffix('.json').write_text(json.dumps(dict(command=cmd,exit_code=p.returncode,raw_flow_sha256=hashlib.sha256(raw).hexdigest(),binary_sha256=hashlib.sha256(binary.read_bytes()).hexdigest(),stdout=p.stdout,runtime_authorized=False),indent=2)+'\n')
                self.assertEqual(p.returncode,0,p.stderr);result=json.loads(p.stdout);self.assertEqual(result['load_rc']==1,expected)
                if mode==0:self.assertEqual(result['raw_rc']==0,expected)
                if 13<=mode<=17:self.assertTrue(result['candidate_seen'] and result['fill_fault'])
                if 16<=mode<=17:self.assertTrue(result['backward_fault'])

    def test_actual_verified_fd_and_raw_typed_values_match_at_all_utf8_splits(self):
        for char in ('č','界','🎵'):
            encoded=char.encode()
            for left in range(1,len(encoded)):
                self.case(f'utf8-{len(encoded)}-{left}',self.raw('prefix'+char+'suffix',4096-left,encoded))
        self.case('primitive',self.raw(9223372036854775807,4093,b'9223372036854775807'))
        self.case('canonical-key',self.raw('key',4094,b'value'))
        self.case('escape',self.raw('界\n\t\\"',4093,b'\\u754c',True))

    def test_original_utf8_and_literal_key_rejections_survive_boundaries(self):
        for i,bad in enumerate((b'\x80',b'\xc0\xaf',b'\xed\xa0\x80',b'\xf4\x90\x80\x80',b'\x00')):
            raw=self.raw('MARK',4095,b'MARK');raw=raw.replace(b'MARK',bad,1);raw=raw[:32768]+b' '*max(0,32768-len(raw));self.case('invalid-'+str(i),raw,expected=False)
        raw=self.raw('alias').replace(b'"value":',b'"va\\u006cue":',1);self.case('escaped-key',raw[:32768],expected=False)
        raw=self.raw('duplicate').replace(b'"value":',b'"query":',1);self.case('duplicate-key',raw,expected=False)

    def test_changed_block_read_errors_and_original_named_lock_identity_refuse_unpublished(self):
        for mode in (1,2,3,5,6,7,8,9,10,12):self.case('fault-'+str(mode),self.raw('identity'),mode,False)

    def test_original_partial_positive_reads_and_private_busy_borrow(self):
        self.case('short-positive',self.raw('short'),4,True)
        self.case('private-busy',self.raw('busy'),11,True)

    def test_actual_eof_fill_refill_and_old_key_backread_refuse_unpublished(self):
        for i,tail in enumerate((b'\xc4',b'\xe7',b'\xe7\x95',b'\xf0',b'\xf0\x9f',b'\xf0\x9f\x8e')):
            self.case('actual-eof-'+str(i),self.raw('eof')[:-len(tail)]+tail,expected=False)
        for mode in (13,14,15):self.case('fill-refill-'+str(mode),self.raw('fill'),mode,False)
        # Every token is short and contained in one block. Only whitespace
        # crosses the block: after the second five-byte params key is decoded,
        # the original same-length key cache must revisit its old block0 key.
        raw=self.raw('backread');position=raw.index(b'"value"')
        raw=(raw[:position]+b' '*5000+raw[position:])[:32768]
        self.case('backread-positive-control',raw)
        for mode in (16,17):self.case('old-key-backread-'+str(mode),raw,mode,False)

if __name__=='__main__':unittest.main()

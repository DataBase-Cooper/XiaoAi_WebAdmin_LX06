"""Inspect actual original registered ARM outputs; never executes target ELFs."""
import hashlib,json,os,re,struct,subprocess,unittest
from pathlib import Path

def digest(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
class CurrentRegisteredArmBuild(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result_file=Path(os.environ['LX06_FINAL_BUILD_RESULT'])
        cls.result=json.loads(cls.result_file.read_text())
        cls.attempt=Path(cls.result['attempt']);cls.repo=Path(cls.result['repo'])
        cls.report=json.loads((cls.attempt/'relink.json').read_text())
        cls.components={x['name']:x for x in cls.report['components']}
        cls.required={'webd','processed-mic','official-router','official-play-gate','listen-window'}
    def command(self,*args):
        return subprocess.check_output(args,env={**os.environ,'LC_ALL':'C'},text=True,timeout=30)
    def test_mandatory_registered_outputs_are_actual_current_arm_files(self):
        self.assertEqual(set(self.components),self.required)
        for name,row in self.components.items():
            with self.subTest(component=name):
                binary=self.attempt/row['output'];raw=binary.read_bytes()
                self.assertEqual(digest(binary),row['sha256'])
                self.assertEqual(raw[:7],b'\x7fELF\x01\x01\x01')
                self.assertEqual(struct.unpack_from('<H',raw,18)[0],40)
                self.assertTrue(struct.unpack_from('<I',raw,36)[0]&0x400)
                program=self.command('arm-linux-gnueabihf-readelf','-lW',str(binary))
                dynamic=self.command('arm-linux-gnueabihf-readelf','-dW',str(binary))
                if row['linkage']=='dynamic':self.assertIn('/lib/ld-linux-armhf.so.3',program)
                else:self.assertNotIn('INTERP',program)
                self.assertNotRegex(dynamic,r'\((?:RPATH|RUNPATH)\)')
                versions=self.command('arm-linux-gnueabihf-readelf','--version-info','-W',str(binary))
                for version in re.findall(r'GLIBC_([0-9.]+)',versions):self.assertLessEqual(tuple(map(int,version.split('.'))),(2,25))
                self.assertNotIn('GLIBC_PRIVATE',versions)
                # Inspect the dynamic ABI. The original hidden C23 shims and
                # statically linked libc implementations are definitions, not
                # unresolved imports from a newer target libc.
                dynamic_symbols=self.command('arm-linux-gnueabihf-readelf','--dyn-syms','-W',str(binary))
                forbidden=[line for line in dynamic_symbols.splitlines()
                    if re.search(r'\b(?:__\w*time64\w*|__isoc23_\w*)\b',line)]
                self.assertEqual(forbidden,[],name)
                if row['linkage']=='static':
                    self.assertIn('There is no dynamic section',dynamic)
                    undefined=self.command('arm-linux-gnueabihf-nm','--undefined-only',str(binary))
                    self.assertEqual([line for line in undefined.splitlines()
                        if line.split() and line.split()[0] not in ('w','v')],[])
    def test_current_webd_clock_source_is_in_real_link_and_imports(self):
        row=self.components['webd'];inputs={x['name']:x['sha256'] for x in row['inputs']}
        for name in ('hooks/webd/webd.c','hooks/webd/app-system-clock.h','runtime/common/system-clock.c'):
            self.assertEqual(inputs[name],digest(self.repo/'kws/lx06-installer'/name))
        binary=self.attempt/row['output']
        symbols=self.command('arm-linux-gnueabihf-readelf','--dyn-syms','-W',str(binary))
        self.assertRegex(symbols,r'\bUND\s+adjtimex@GLIBC_2\.4\b')
        disassembly=self.command('arm-linux-gnueabihf-objdump','-d',str(binary))
        self.assertRegex(disassembly,r'\bblx?\s+[^\n]*<adjtimex@plt>')
    def test_full_observed_source_and_approved_opus_still_match(self):
        before=self.result_file.parent/'source-before.json'
        self.assertEqual(digest(before),self.result['source_before_sha256'])
        for name,expected in json.loads(before.read_text()).items():
            self.assertEqual(digest(self.repo/name),expected,name)
        inputs=self.components['listen-window']['inputs']
        self.assertTrue(any(x['name']=='external/libopus.a' and x['sha256']=='5165847e3fd3494f3f6fc958bd4b3a0f74a2e5bedcf9e5ffe6f43bea567e2718' for x in inputs))
        self.assertEqual(self.report['sysroot_sha256'],'6a904fc3daefe10e74e4c3c42eb4e663d65ce3c682df929defa6b14eb9bae7aa')

if __name__=='__main__':unittest.main()

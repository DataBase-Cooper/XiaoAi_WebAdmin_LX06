import importlib.util
from pathlib import Path
import struct
import subprocess
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[3]
def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);return module
m=load('elfaudit',ROOT/'scripts/parallel_build.py')
probe=load('elf_probe',ROOT/'tests/stat225/build_probe.py')

class ElfAuditTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp=tempfile.TemporaryDirectory(prefix='t283-elf-',dir='/tmp')
        try:
            cls.binary,cls.result=probe.build_probe(Path(cls.temp.name)/'probe')
            cls.libraries=Path(cls.temp.name)/'probe/candidate/kws/lx06-installer/sysroot/oem-glibc-2.25/lib'
        except BaseException:
            cls.temp.cleanup();raise
    @classmethod
    def tearDownClass(cls):cls.temp.cleanup()
    def test_supported_mock_is_only_abi_not_load(self):
        # Retain the original test identity, now require a real ARM ELF graph.
        audit=m.inspect_elf(self.binary,self.libraries,require_shims=True)
        self.assertEqual(audit['arm_load'],'pending')
        self.assertEqual(audit['abi'],'pass')
        self.assertIn('ld-linux-armhf.so.3',{r['name'] for r in audit['runtime_dependencies']})
        self.assertTrue(self.result['synthetic_probe'])
    def test_abi_rejects_wrong_target_symbols_paths_and_shim(self):
        data=self.binary.read_bytes()
        wrong_arch=bytearray(data);struct.pack_into('<H',wrong_arch,18,183)
        wrong_interpreter=data.replace(b'/lib/ld-linux-armhf.so.3',b'/bad/ld-linux-armhf.so.3')
        wrong_version=data.replace(b'GLIBC_2.4',b'GLIBC_9.9')
        self.assertNotEqual(wrong_interpreter,data);self.assertNotEqual(wrong_version,data)
        self.assertIn(b'close\0',data)
        missing_symbol=data.replace(b'close\0',b'noXXX\0')
        self.assertIn(b'ftruncate64\0',data)
        c23_symbol=data.replace(b'ftruncate64\0',b'__isoc23_xx\0')
        rpath=bytearray(data)
        # Patch a real numeric shim's first ARM instruction to b <itself>.
        syms=subprocess.check_output(['arm-linux-gnueabihf-readelf','-Ws',str(self.binary)],text=True)
        value=int(next(row.split()[1] for row in syms.splitlines() if row.endswith(' __isoc23_strtol')),16)
        address=value & ~1
        recursive=bytearray(data)
        phoff=struct.unpack_from('<I',data,28)[0]
        phsize,phnum=struct.unpack_from('<HH',data,42)
        for i in range(phnum):
            kind,offset,vaddr,_,files,_,_,_=struct.unpack_from('<8I',data,phoff+i*phsize)
            if kind==1 and vaddr<=address< vaddr+files:
                if value & 1:
                    struct.pack_into('<H',recursive,offset+address-vaddr,0xe7fe)
                else:
                    struct.pack_into('<I',recursive,offset+address-vaddr,0xeafffffe)
                break
        else:raise AssertionError('numeric shim not in file-backed LOAD')
        for i in range(phnum):
            kind,offset,_,_,files,_,_,_=struct.unpack_from('<8I',data,phoff+i*phsize)
            if kind==2:
                debug=next(j for j in range(offset,offset+files,8) if struct.unpack_from('<I',data,j)[0]==21)
                struct.pack_into('<I',rpath,debug,15);break
        else:raise AssertionError('no actual PT_DYNAMIC')
        for name,payload in [('arch',wrong_arch),('interpreter',wrong_interpreter),
                             ('version',wrong_version),('symbol',missing_symbol),('c23',c23_symbol),
                             ('rpath',rpath),('numeric-self',recursive)]:
            with self.subTest(negative=name):
                bad=self.binary.with_name(name);bad.write_bytes(payload)
                if name=='numeric-self':
                    with self.assertRaisesRegex(ValueError,'numeric shim self branch'):
                        m.inspect_elf(bad,self.libraries,require_shims=True)
                else:
                    with self.assertRaises(ValueError):m.inspect_elf(bad,self.libraries,require_shims=True)
    def test_unsupported_isolated_component_refused_before_attempt(self):
        with tempfile.TemporaryDirectory(dir='/tmp') as d:
            with self.assertRaises(ValueError):m.relink('a'*40,Path(d),['unregistered-component'],Path(d)/'new','a'*64)
            self.assertFalse((Path(d)/'new').exists())

if __name__=='__main__':unittest.main()

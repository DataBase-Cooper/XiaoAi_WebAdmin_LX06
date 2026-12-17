"""Current local object ABI: original limits, typed consumers and failure ownership."""
import ctypes as C
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
import test_t267_flow_object as original

ROOT=Path(__file__).resolve().parents[5]
INSTALLER=ROOT/'kws/lx06-installer'
DRAFT=ROOT/'docs/plan/parallel-evidence/a/settings-draft'
VENDOR=INSTALLER/'hooks/unified/dropbear-2017.75'
BRIDGE=INSTALLER/'runtime/dialogue-core/bridge'

class ObjectArena(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp=tempfile.TemporaryDirectory(prefix='lx06-object-arena-')
        cls.addClassCleanup(cls.temp.cleanup);cls.work=Path(cls.temp.name)
        cls.commands=original.build(cls.work)
        sources=[Path(__file__).parent/'shared/extension_object_arena_fixture.c',DRAFT/'ctl-config.c',DRAFT/'schedule-hash.c',
            VENDOR/'libtomcrypt/src/hashes/sha2/sha256.c',BRIDGE/'object_flow.c']
        flags=['gcc','-std=c11','-Wall','-Wextra','-Werror','-Wno-unused-function','-Wno-misleading-indentation',
            '-ffunction-sections','-fdata-sections','-DLX06_EXTENSION_OBJECTS_FIXTURE','-DLX06_SETTINGS_DRAFT_FIXTURE',
            '-DLX06_INTERACTIVE_FLOW_FIXTURE','-DARGTYPE=4','-I'+str(INSTALLER/'hooks/webd'),'-I'+str(DRAFT),
            '-I'+str(VENDOR),'-I'+str(VENDOR/'libtomcrypt/src/headers'),'-I'+str(BRIDGE)]
        cls.runners=[]
        for name,extra in [('native',['-O2']),('sanitized',['-O1','-g','-fsanitize=address,undefined','-fno-omit-frame-pointer','-fno-pie','-no-pie'])]:
            runner=cls.work/name;cmd=[*flags,*extra,*map(str,sources),'-Wl,--gc-sections,--wrap=calloc,--wrap=free','-o',str(runner)]
            result=subprocess.run(cmd,capture_output=True,text=True,timeout=120)
            if result.returncode:raise AssertionError(result.stdout+result.stderr)
            cls.commands.append(cmd);cls.runners.append(runner)

    def test_full_capacity_failed_replacement_wipe_and_actual_b_scalar_consumers(self):
        value={'version':1,'flows':[{'name':'f'+str(f),'steps':[{'id':'s'+str(k),'action':'d.x','params':{}} for k in range(16)]} for f in range(16)]}
        def nodes(v):
            if isinstance(v,dict):return 1+sum(1+nodes(x) for x in v.values())
            if isinstance(v,list):return 1+sum(map(nodes,v))
            return 1
        def encode():return json.dumps(value,separators=(',',':')).encode()
        stop=False
        for p in range(16):
            for flow in value['flows']:
                for step in flow['steps']:
                    key=chr(97+p);step['params'][key]=0
                    if nodes(value)>8192 or len(encode())>32768:
                        del step['params'][key];stop=True;break
                if stop:break
            if stop:break
        raw=encode();raw+=b' '*(32768-len(raw));path=self.work/'dense.json';path.write_bytes(raw)
        for runner in self.runners:
            with self.subTest(runner=runner.name):
                result=subprocess.run([str(runner),str(path)],capture_output=True,text=True,timeout=60,
                    env={**os.environ,'ASAN_OPTIONS':'detect_leaks=1:abort_on_error=1'})
                self.assertEqual(result.returncode,0,result.stdout+result.stderr)
                self.assertIn('typed_b_all_flows',result.stdout)

    def test_current_ctypes_full_integer_range_and_types(self):
        owner=original.Objects(self.work/'objects.so',fixture_only=True);self.addCleanup(owner.close)
        numbers=[-(2**63),-(2**47)-1,-(2**47),-(2**31)-1,-(2**31),-(2**23)-1,-(2**23),-32769,-32768,32767,32768,2**23-1,2**23,2**31-1,2**31,2**47-1,2**47,2**63-1,True,False,None]
        value=original.flows();value['flows'][0]['steps'][0]['params']={f'v{i}':v for i,v in enumerate(numbers)}
        raw=original.encoded(value);source=original.origin(b'fixture',b'{}',raw,1);owner.load(raw,source)
        copied=owner.consume(source)['flows'][0]['steps'][0]['params']
        for i,number in enumerate(numbers):
            self.assertEqual(copied[f'v{i}'],number);self.assertIs(type(copied[f'v{i}']),type(number))

    def test_older_or_missing_local_abi_refuses_before_owner_creation(self):
        for version in (None,1,2,3,4,5,6):
            with self.subTest(version=version):
                source=self.work/('abi-'+str(version)+'.c');library=source.with_suffix('.so')
                source.write_text('#include <stdlib.h>\n'+('' if version is None else f'unsigned eo_view_abi(void){{return {version};}}\n')+'void *eo_new(void){abort();}\n')
                subprocess.run(['gcc','-shared','-fPIC',str(source),'-o',str(library)],capture_output=True,check=True)
                with self.assertRaisesRegex(original.Invalid,'object_abi'):original.Objects(library,fixture_only=True)

if __name__=='__main__':unittest.main()

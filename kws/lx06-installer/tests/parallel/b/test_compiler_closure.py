import importlib.util
import json
import os
from pathlib import Path
import subprocess
import tempfile
import shutil
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[3]
def module(name):
    spec=importlib.util.spec_from_file_location(name,ROOT/'scripts'/f'{name}.py')
    m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
c=module('parallel_compiler');b=module('parallel_build')

class ClosureTest(unittest.TestCase):
    def test_actual_static_helper_compile_link_closure_and_elf(self):
        probe_spec=importlib.util.spec_from_file_location('closure_probe',ROOT/'tests/stat225/build_probe.py')
        probe=importlib.util.module_from_spec(probe_spec);probe_spec.loader.exec_module(probe)
        with tempfile.TemporaryDirectory(prefix='t283-static-',dir='/tmp') as d:
            # Synthetic helper through the original static adapter machinery;
            # final application callers belong to their converged-source build.
            out,result=probe.build_probe(Path(d)/'probe',linkage='static',
                source_text='int main(void){return 0;}\n')
            report=result['compiler']
            self.assertEqual(report['linkage'],'static')
            audit=b.inspect_static(out)
            self.assertEqual(audit['arm_load'],'pending')
            self.assertEqual(audit['abi'],'pass-static-structure-only')
            self.assertTrue(result['stat_bridge_check'].startswith('pass'))
            names={row['name'] for row in report['inputs']}
            self.assertTrue(any(name.endswith('include/sys/stat.h') for name in names))
            self.assertTrue(any(name.endswith('include/bits/struct_stat.h') for name in names))
            self.assertTrue(any(name.endswith('stat225_shim.c') for name in names))
            self.assertTrue(any(row['name'].endswith('libc.a') for row in report['inputs']))
            self.assertTrue(any(row['name'].endswith('cc1') for row in report['inputs']))
            self.assertIn('-nostdinc',report['compile_flags'])
            self.assertFalse(any(row['name'].endswith('elf-init.o') for row in report['inputs']))
    def test_tool_selection_excludes_path_wrapper(self):
        with tempfile.TemporaryDirectory(dir='/tmp') as d:
            wrapper=Path(d)/'arm-linux-gnueabihf-gcc'
            wrapper.write_text('#!/bin/sh\nexit 99\n');wrapper.chmod(0o700)
            with patch.dict(os.environ,{'PATH':d}):
                self.assertNotEqual(b.tool_path('gcc'),wrapper)
            with patch.object(b._compiler,'TOOL_SEARCH',d):
                with self.assertRaisesRegex(ValueError,'ELF'):b.tool_path('arm-linux-gnueabihf-gcc')
    def test_actual_compiler_includes_space_header_and_system_header(self):
        with tempfile.TemporaryDirectory(dir='/tmp') as d:
            root=Path(d);header=root/'header with space.h';header.write_text('#define VALUE 7\n')
            source=root/'unit.c';source.write_text('#include <stdint.h>\n#include "header with space.h"\nint main(void){return VALUE;}\n')
            deps=subprocess.check_output(['gcc','-M','-MT','unit',str(source)],text=True)
            paths=c.make_dependencies(deps,root)
            self.assertIn(header,paths);self.assertGreater(len(paths),3)
            closure=c.Closure(root);closure.observe(paths);closure.verify()
            self.assertTrue(all(not r['name'].startswith('/') for r in closure.report()))
            header.write_text('#define VALUE 8\n')
            with self.assertRaisesRegex(ValueError,'changed'):closure.verify()
    def test_link_trace_archives_and_clean_environment(self):
        with tempfile.TemporaryDirectory(dir='/tmp') as d:
            p=Path(d)/'lib.a';p.write_bytes(b'archive input')
            self.assertEqual(c.traced_inputs(str(p)+'(unit.o)\n'),{p})
            self.assertEqual(c.traced_inputs('lib.a(unit.o)\n',Path(d)),{p})
            with self.assertRaisesRegex(ValueError, 'incomplete linker trace'):
                c.traced_inputs(str(p)+'\nnoise\n')
            with patch.dict(os.environ,{'CPATH':'untrusted','LD_PRELOAD':'untrusted','CC':'other'}):
                env=c.clean_environment(Path(d))
                self.assertFalse({'CPATH','LD_PRELOAD','CC','LIBRARY_PATH','GCC_EXEC_PREFIX'}&env.keys())
    def test_adapters_are_explicit_and_no_network_fetch(self):
        self.assertEqual(c.ADAPTERS['official-router'][1],'static')
        self.assertEqual(c.ADAPTERS['listen-window'][1],'static')
        self.assertEqual(c.ADAPTERS['official-play-gate'][1],'shared')
        self.assertIn('phone-worker',c.ADAPTERS)
        with tempfile.TemporaryDirectory(dir='/tmp') as d:
            with self.assertRaises(ValueError):b.relink('a'*40,Path(d),['unknown'],Path(d)/'attempt','b'*64)
            self.assertFalse((Path(d)/'attempt').exists())
    def test_static_structure_cannot_masquerade_as_oem_dynamic(self):
        with tempfile.TemporaryDirectory(dir='/tmp') as d:
            p=Path(d)/'helper';p.write_bytes(b'synthetic only')
            outputs={'-h':'Class: ELF32\nType: EXEC\nMachine: ARM\nFlags: hard-float ABI\n',
                     '-l':'LOAD', '-d':'There is no dynamic section in this file.', '--undefined-only':''}
            def fake(args,**kw):return outputs[args[1]]
            with patch.object(b, 'audit_output',side_effect=fake):
                self.assertEqual(b.inspect_static(p)['abi'],'pass-static-structure-only')
                for field,value in (('-l','INTERP'),('-d','(NEEDED) [libc.so.6]'),('--undefined-only',' U unknown')):
                    old=outputs[field];outputs[field]=value
                    with self.assertRaises(ValueError):b.inspect_static(p)
                    outputs[field]=old

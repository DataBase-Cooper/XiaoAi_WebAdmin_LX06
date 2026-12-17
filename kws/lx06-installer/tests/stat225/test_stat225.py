import importlib.util
from pathlib import Path
import shutil
import struct
import subprocess
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
    return module
build = load('stat225_build', ROOT/'scripts/parallel_build.py')
probe = load('stat225_probe', Path(__file__).with_name('build_probe.py'))


class Stat225Tests(unittest.TestCase):
    def test_scope(self):
        self.assertEqual({n for n, (_, _, src) in build.ADAPTERS.items()
                          if 'hooks/robust/stat225_shim.c' in src},
                         {'webd', 'processed-mic', 'official-router', 'listen-window'})
        self.assertIn('hooks/robust/shim225.c', build.ADAPTERS['webd'][2])
        self.assertNotIn('hooks/webd/shim225.c', build.ADAPTERS['webd'][2])
        # Missing fixed headers must fail for every actual adapter linkage,
        # including static helpers; no fallback to the compiler's native SDK.
        with tempfile.TemporaryDirectory(dir='/tmp') as d:
            for linkage in {row[1] for row in build.ADAPTERS.values()}:
                with self.subTest(linkage=linkage), self.assertRaisesRegex(ValueError, 'fixed OEM'):
                    build._compiler.fixed_header_flags(linkage, Path(d)/'lib')

    def test_layout_configuration_and_no_64_relocations(self):
        with tempfile.TemporaryDirectory(dir='/tmp') as d:
            root = Path(d); sr = root/'oem'
            shutil.copytree(ROOT/'sysroot/oem-glibc-2.25', sr)
            source = root/'stat225_shim.c'
            source.write_bytes((ROOT/'hooks/robust/stat225_shim.c').read_bytes())
            cc = build.tool_path('arm-linux-gnueabihf-gcc')
            obj = root/'stat.o'
            base = [str(cc), '-std=c11', '-O2', '-Werror', '-D_POSIX_C_SOURCE=200809L',
                    '-nostdinc', '-isystem', str(sr/'include'), '-isystem', str(sr/'gcc-include'),
                    '-c', str(source), '-o', str(obj)]
            subprocess.run(base + ['-D_FILE_OFFSET_BITS=32', '-D_TIME_BITS=32'], check=True)
            syms = subprocess.check_output(['arm-linux-gnueabihf-nm', '-u', str(obj)], text=True)
            self.assertEqual({s.split()[-1] for s in syms.splitlines()},
                             {'__xstat', '__fxstat', '__lxstat', '__fxstatat'})
            visibility = subprocess.check_output(['arm-linux-gnueabihf-readelf', '-Ws', str(obj)], text=True)
            for name in ('stat', 'fstat', 'lstat', 'fstatat'):
                self.assertRegex(visibility, r'GLOBAL HIDDEN\s+\d+ '+name+r'\b')
            for flags in (['-D_FILE_OFFSET_BITS=64'], ['-D_FILE_OFFSET_BITS=64', '-D_TIME_BITS=64']):
                with self.subTest(flags=flags):
                    result = subprocess.run(base + flags, capture_output=True)
                    self.assertNotEqual(result.returncode, 0)
                    self.assertIn(b'stat225 requires native time32/off32', result.stderr)
            subprocess.run(base + ['-D_GNU_SOURCE', '-D_FILE_OFFSET_BITS=32', '-D_TIME_BITS=32'], check=True)
            nonarm = subprocess.run(base + ['-U__arm__', '-D_FILE_OFFSET_BITS=32', '-D_TIME_BITS=32'], capture_output=True)
            self.assertNotEqual(nonarm.returncode, 0)
            self.assertIn(b'stat225 requires ARM hard-float', nonarm.stderr)
            # Emulate the legacy header feature decision only; no claim that
            # an unavailable old SDK was compiled or accepted.
            text=source.read_text()
            source.write_text(text.replace('#include <stddef.h>', '#include <stddef.h>\n#undef __GLIBC_PREREQ\n#define __GLIBC_PREREQ(a,b) 0'))
            legacy=subprocess.run(base + ['-D_FILE_OFFSET_BITS=32', '-D_TIME_BITS=32'], capture_output=True)
            self.assertNotEqual(legacy.returncode, 0)
            self.assertIn(b'legacy headers already provide xstat wrappers', legacy.stderr)
            # Independently ask the actual headers for their layout, then read
            # the emitted ELF data, rather than parsing shim source assertions.
            fields = ('st_dev','st_ino','st_mode','st_nlink','st_uid','st_gid','st_rdev',
                      'st_size','st_blksize','st_blocks','st_atim','st_mtim','st_ctim')
            layout = '#include <sys/stat.h>\n#include <stddef.h>\nconst unsigned layout[] = {'
            layout += 'sizeof(struct stat), _Alignof(struct stat), '
            layout += ','.join('offsetof(struct stat,'+f+'),sizeof(((struct stat*)0)->'+f+')' for f in fields)
            layout += ',sizeof(((struct stat*)0)->st_atim.tv_sec)};\n'
            source.write_text(layout)
            subprocess.run(base + ['-D_FILE_OFFSET_BITS=32', '-D_TIME_BITS=32'], check=True)
            subprocess.run(['arm-linux-gnueabihf-objcopy', '-O', 'binary', '--only-section=.rodata',
                            str(obj), str(root/'layout.bin')], check=True)
            values = struct.unpack('<29I', (root/'layout.bin').read_bytes())
            self.assertEqual(values, (88,8,0,8,12,4,16,4,20,4,24,4,28,4,32,8,44,4,48,4,52,4,56,8,64,8,72,8,4))

    def test_final_disassembly_rejects_wrong_version_64_target_and_recursion(self):
        variants = [
            ('good', {}, 'dynamic', None),
            ('version', {'stat225_shim.c': ('LX06_STAT_VER = 3', 'LX06_STAT_VER = 1')}, 'dynamic', 'target/version'),
            ('stat64', {'stat225_shim.c': ('__xstat(', '__xstat64(')}, 'dynamic', 'target/version'),
            ('self', {'stat225_shim.c': ('return __xstat(LX06_STAT_VER, path, stbuf);', 'return stat(path, stbuf);')}, 'dynamic', 'target/version'),
            ('export', {'stat225_shim.c': ('visibility("hidden")', 'visibility("default")')}, 'shared', 'interpose'),
        ]
        with tempfile.TemporaryDirectory(dir='/tmp') as d:
            for name, edits, linkage, error in variants:
                with self.subTest(variant=name):
                    if error:
                        with self.assertRaisesRegex(ValueError, error):
                            probe.build_probe(Path(d)/name, linkage=linkage, source_edits=edits)
                    else:
                        binary, result = probe.build_probe(Path(d)/name)
                        self.assertTrue(result['stat_bridge_check'].startswith('pass'))
                        self.assertEqual(result['arm_load'], 'pending')
                        imports = subprocess.check_output(['arm-linux-gnueabihf-nm', '-D', '-u', str(binary)], text=True)
                        for target in ('__xstat', '__fxstat', '__lxstat', '__fxstatat'):
                            self.assertIn(target+'@GLIBC_2.4', imports)
                        startup = {Path(row['name']).name for row in result['compiler']['inputs']}
                        self.assertTrue({'Scrt1.o', 'elf-init.o', 'crtbeginS.o'} <= startup)
                        for unit in result['compiler']['translation_units']:
                            if unit['source'].endswith(('stat225_shim.c','shim225.c')):
                                self.assertIn('-D_POSIX_C_SOURCE=200809L',unit['flags'])
                                self.assertNotIn('-D_GNU_SOURCE',unit['flags'])

    def test_func_extents_exclude_real_extra_branch_and_refuse_bad_boundaries(self):
        import contextlib
        import hashlib
        import json
        import os
        evidence = os.environ.get('LX06_STAT_BOUND_EVIDENCE')
        context = contextlib.nullcontext(evidence) if evidence else tempfile.TemporaryDirectory(dir='/tmp')
        with context as directory:
            root = Path(directory); root.mkdir(parents=True, exist_ok=True)
            source = (ROOT/'hooks/robust/stat225_shim.c').read_text()
            prefix = source.split('__attribute__((visibility("hidden")))', 1)[0]
            def assembly(inside=False):
                lines = ['.pushsection .text.stat_bounds,"ax",%progbits', '.thumb']
                for name, target in {'stat':'__xstat', 'fstat':'__fxstat',
                                     'lstat':'__lxstat', 'fstatat':'__fxstatat'}.items():
                    lines += ['.p2align 1', '.global '+name, '.hidden '+name,
                              '.type '+name+',%function', '.thumb_func', name+':',
                              'movs r0, #3', 'b.w '+target]
                    if inside and name == 'fstatat': lines += ['b.w selected_bound_target']
                    lines += ['.size '+name+', .-'+name]
                # Real machine code, deliberately without a display/function
                # symbol, exactly like a linker veneer after the final FUNC.
                lines += ['b.w selected_bound_target', '.popsection']
                return prefix+'\n__asm__('+json.dumps('\n'.join(lines)+'\n')+');\n'
            burst = (Path(__file__).with_name('burst.c')).read_text()
            burst += '\nint selected_bound_target(void) { return 7; }\n'
            binary, _ = probe.build_probe(root/'extra-veneer', source_text=burst,
                source_edits={'stat225_shim.c':(source, assembly())})
            data = binary.read_bytes()
            dis = subprocess.check_output(['arm-linux-gnueabihf-objdump','-d',str(binary)],text=True)
            import re
            block = re.search(r'^[0-9a-f]+ <fstatat>:\n(.*?)(?=^[0-9a-f]+ <|\Z)',dis,re.M|re.S)
            self.assertIsNotNone(block); self.assertIn('selected_bound_target', block[1])
            self.assertTrue(build.inspect_stat_bridge(binary).startswith('pass'))
            # Locate the actual ELF32 .symtab and linked string table. All
            # refusals below use real readelf/objdump over mutated ELF bytes.
            shoff = struct.unpack_from('<I',data,32)[0]
            stride, count = struct.unpack_from('<HH',data,46)
            sections = [struct.unpack_from('<10I',data,shoff+i*stride) for i in range(count)]
            table = next(row for row in sections if row[1] == 2)
            strings = sections[table[6]]
            names = data[strings[4]:strings[4]+strings[5]]
            entries = {}
            for at in range(table[4],table[4]+table[5],table[9]):
                name,value,size,info,other,section = struct.unpack_from('<IIIBBH',data,at)
                label = names[name:names.index(0,name)].decode()
                if label in ('fstatat','selected_bound_target'): entries[label]=(at,name,value,size)
            at,name,value,size = entries['fstatat']
            records = []
            def refused(label,payload):
                path = root/label;path.write_bytes(payload)
                with self.assertRaises(ValueError) as caught: build.inspect_stat_bridge(path)
                records.append(dict(name=label,sha256=hashlib.sha256(payload).hexdigest(),error=str(caught.exception)))
            zero=bytearray(data);struct.pack_into('<I',zero,at+8,0);refused('zero-size',zero)
            missing=bytearray(data);missing[at+12]&=0xf0;refused('missing-FUNC',missing)
            absent=bytearray(data);struct.pack_into('<I',absent,at,0);refused('missing-symbol',absent)
            conflict=bytearray(data);struct.pack_into('<I',conflict,entries['selected_bound_target'][0],name);refused('conflicting-FUNC',conflict)
            truncated=bytearray(data);struct.pack_into('<I',truncated,at+8,size-2);refused('truncated-instruction',truncated)
            outside=bytearray(data);struct.pack_into('<I',outside,at+8,0x10000000);refused('outside-section',outside)
            with self.assertRaisesRegex(ValueError,'target/version'):
                probe.build_probe(root/'inside-bad-branch',source_text=burst,
                    source_edits={'stat225_shim.c':(source,assembly(True))})
            (root/'evidence.json').write_text(json.dumps(dict(extra_real_branch_after_FUNC='pass',
                same_original_target_version3=True,inside_FUNC_bad_branch='refused',negative=records),indent=2))

    def test_transitive_dependency_and_dso_interpreter_are_not_silently_accepted(self):
        with tempfile.TemporaryDirectory(dir='/tmp') as d:
            binary, _ = probe.build_probe(Path(d)/'baseline')
            libraries = Path(d)/'baseline/candidate/kws/lx06-installer/sysroot/oem-glibc-2.25/lib'
            # Actual OEM libc imports ld-linux; removing it must fail the real
            # transitive graph, not a fabricated readelf response.
            loader = libraries/'ld-linux-armhf.so.3'
            saved = loader.read_bytes(); loader.unlink()
            with self.assertRaises(ValueError): build.inspect_elf(binary, libraries)
            loader.write_bytes(saved)
            with self.assertRaisesRegex(ValueError, 'interpreter'):
                build.inspect_elf(binary, libraries, shared=True)
            bad = binary.with_name('new-version')
            data = binary.read_bytes(); self.assertIn(b'GLIBC_2.4', data)
            bad.write_bytes(data.replace(b'GLIBC_2.4', b'GLIBC_9.9'))
            with self.assertRaises(ValueError): build.inspect_elf(bad, libraries)


if __name__ == '__main__': unittest.main()

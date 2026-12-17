"""Target library routing without extending the fixed OEM baseline."""
import importlib.util
from pathlib import Path
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[3]
spec = importlib.util.spec_from_file_location('target_build', ROOT/'scripts/parallel_build.py')
build = importlib.util.module_from_spec(spec)
spec.loader.exec_module(build)
compiler = build._compiler


class TargetDependencies(unittest.TestCase):
    def test_component_requires_separate_prefix_and_preserves_oem_snapshot(self):
        sysroot = ROOT/'sysroot/oem-glibc-2.25/lib'
        before = compiler._sysroot.snapshot(sysroot)
        with tempfile.TemporaryDirectory() as temporary:
            prefix = Path(temporary)/'target'
            for component in ('phone-worker', 'transport-adapter'):
                requirements = compiler.component_inputs(component)
                self.assertTrue(set(requirements['libraries']) <= set(compiler.OEM_BASE_LIBRARIES))
                external = (requirements['headers'] + requirements['archives'] +
                            ['lib/'+name for name in requirements['target_libraries']])
                with self.assertRaisesRegex(ValueError, 'target TLS/Opus prefix'):
                    compiler.require_inputs(component, sysroot, prefix)
                # These are presence-boundary fixtures, never compiled or
                # reported as ELF, header compatibility or link evidence.
                for name in external:
                    path = prefix/name
                    path.parent.mkdir(parents=True, exist_ok=True)
                    path.write_bytes(b'presence fixture only\n')
                self.assertEqual(compiler.require_inputs(component, sysroot, prefix), requirements)
                paths = compiler.target_library_paths(component, prefix)
                self.assertEqual(set(paths), set(requirements['target_libraries']))
                self.assertTrue(all(path.parent == prefix/'lib' for path in paths.values()))
                for name in requirements['target_libraries']:
                    path = paths[name]
                    original = path.read_bytes()
                    path.unlink()
                    with self.assertRaisesRegex(ValueError, 'target TLS/Opus prefix'):
                        compiler.require_inputs(component, sysroot, prefix)
                    path.write_bytes(original)
            self.assertEqual(compiler._sysroot.snapshot(sysroot), before)

    def test_prefix_cannot_inject_linker_search_tokens(self):
        sysroot = ROOT/'sysroot/oem-glibc-2.25/lib'
        with tempfile.TemporaryDirectory() as temporary:
            for name in ('colon:directory', '$ORIGIN', '${LIB}'):
                prefix = Path(temporary)/name
                requirements = compiler.component_inputs('phone-worker')
                for relative in requirements['headers'] + ['lib/'+n for n in requirements['target_libraries']]:
                    path = prefix/relative
                    path.parent.mkdir(parents=True, exist_ok=True)
                    path.write_bytes(b'presence fixture only\n')
                with self.assertRaises(ValueError):
                    compiler.require_inputs('phone-worker', sysroot, prefix)

    def test_audit_mapping_cannot_override_baseline_or_introduce_other_names(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            sysroot = root/'oem'
            sysroot.mkdir()
            binary = root/'candidate'
            binary.write_bytes(b'not executed')
            for name in ('libc.so.6', 'ld-linux-armhf.so.3', 'unexpected.so'):
                library = root/name
                library.write_bytes(b'not an ELF')
                with self.assertRaisesRegex(ValueError, 'invalid explicit target library'):
                    build.inspect_elf(binary, sysroot, target_libraries={name: library})
            library = root/'libssl.so.1.0.0'
            library.write_bytes(b'not an ELF')
            with self.assertRaisesRegex(ValueError, 'invalid explicit target library'):
                build.inspect_elf(binary, sysroot, target_libraries={'libcrypto.so.1.0.0': library})
            (sysroot/library.name).write_bytes(library.read_bytes())
            with self.assertRaisesRegex(ValueError, 'invalid explicit target library'):
                build.inspect_elf(binary, sysroot, target_libraries={library.name: library})


if __name__ == '__main__':
    unittest.main()

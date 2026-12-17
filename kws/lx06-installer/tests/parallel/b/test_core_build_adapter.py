"""Production-core selection and dependency refusals; no core fixture build."""
import importlib.util
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[3]
spec = importlib.util.spec_from_file_location('core_adapter_compiler', ROOT/'scripts/parallel_compiler.py')
c = importlib.util.module_from_spec(spec)
spec.loader.exec_module(c)


class CoreAdapter(unittest.TestCase):
    def authority(self, root):
        core = root/'runtime/dialogue-core'
        (core/'vendor').mkdir(parents=True)
        (core/'main.c').write_text('int main(void){return 0;}\n')
        (core/'vendor/a.c').write_text('int a;\n')
        (core/'build.py').write_text(
            "from pathlib import Path\nHERE=Path(__file__).resolve().parent\n"
            "def sources(): return [HERE/'main.c'] + sorted((HERE/'vendor').rglob('*.c'))\n")
        return core

    def test_authority_bytes_and_added_source_refuse(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            core = self.authority(root)
            snapshot = c.CoreSourceSnapshot(root)
            snapshot.verify()
            extra = core/'vendor/b.c'
            extra.write_text('int b;\n')
            with self.assertRaisesRegex(ValueError, 'selection changed'):
                snapshot.verify()
            extra.unlink()
            snapshot.verify()
            original = (core/'build.py').read_bytes()
            (core/'build.py').write_bytes(original + b'\n')
            with self.assertRaisesRegex(ValueError, 'changed'):
                snapshot.verify()

    def test_same_byte_authority_symlink_retarget_refuses(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            core = self.authority(root)
            path = core/'build.py'
            data = path.read_bytes()
            path.unlink()
            first, second = core/'authority-one.py', core/'authority-two.py'
            first.write_bytes(data)
            second.write_bytes(data)
            path.symlink_to(first.name)
            snapshot = c.CoreSourceSnapshot(root)
            path.unlink()
            path.symlink_to(second.name)
            with self.assertRaisesRegex(ValueError, 'changed'):
                snapshot.verify()

    def test_normal_recipe_raw_selection_and_emitted_source_are_pinned(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            core = self.authority(root)
            path = core/'phone-input.c'
            original = b'int actual_phone;\n'
            path.write_bytes(original)
            with (core/'build.py').open('a') as source:
                source.write(
                    "import shutil\n"
                    "def phone_source_inputs(): return sorted(HERE.glob('phone-*.c'))\n"
                    "def phone_sources(output,runner=None):\n"
                    "    stage=output/'phone-source';stage.mkdir()\n"
                    "    files=phone_source_inputs()\n"
                    "    for path in files: shutil.copyfile(path,stage/path.name)\n"
                    "    return [stage/p.name for p in files],['-DLX06_PHONE_PROFILE_RUNTIME']\n")
            snapshot = c.CoreSourceSnapshot(root)
            snapshot.verify()
            self.assertTrue(snapshot.phone)
            path.write_bytes(b'int changed_phone;\n')
            with self.assertRaisesRegex(ValueError, 'changed'):
                snapshot.verify()
            path.write_bytes(original)
            snapshot.verify()
            extra = core/'phone-extra.c'
            extra.write_text('int extra_phone;\n')
            with self.assertRaisesRegex(ValueError, 'selection changed'):
                snapshot.verify()
            extra.unlink()
            snapshot.verify()
            snapshot.phone[0].write_text('int substituted_product;\n')
            with self.assertRaisesRegex(ValueError, 'changed'):
                snapshot.verify()

    def test_original_production_list_and_explicit_opus_required(self):
        inputs = c.component_inputs('dialogue-core')
        authority = c.core_source_snapshot()
        expected = [str(p.relative_to(ROOT)) for p in authority.selected]
        self.assertEqual(inputs['sources'], expected)
        self.assertEqual(inputs['target_libraries'], ['libopus.so.0'] +
            (['libssl.so.1.0.0', 'libcrypto.so.1.0.0'] if authority.phone else []))
        if authority.phone:
            self.assertIn('-DLX06_PHONE_PROFILE_RUNTIME', authority.phone_flags)
            self.assertTrue(any('phone-source' in name for name in inputs['sources']))
        self.assertIn('libdl.so.2', inputs['libraries'])
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for name in inputs['libraries']:
                (root/name).write_bytes(b'presence-only; link validation is separate')
            with self.assertRaisesRegex(ValueError, 'explicit offline'):
                c.require_inputs('dialogue-core', root)
            target = root/'prefix'
            (target/'include/opus').mkdir(parents=True)
            (target/'lib').mkdir()
            for name in inputs['headers']:
                path = target/name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text('header presence only\n')
            with self.assertRaisesRegex(ValueError, 'explicit offline'):
                c.require_inputs('dialogue-core', root, target)
            for name in inputs['target_libraries']:
                (target/'lib'/name).write_bytes(b'presence only')
            self.assertEqual(c.require_inputs('dialogue-core', root, target), inputs)
            (root/'libdl.so.2').unlink()
            with self.assertRaisesRegex(ValueError, 'OEM libraries missing'):
                c.require_inputs('dialogue-core', root, target)


if __name__ == '__main__':
    unittest.main()

"""Exercise the existing builder's read-only boundary before any compiler runs."""
from contextlib import redirect_stdout
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

SCRIPTS = Path(__file__).resolve().parents[1]/'scripts'
sys.path.insert(0, str(SCRIPTS))
spec = importlib.util.spec_from_file_location('release_input_builder', SCRIPTS/'build_release.py')
builder = importlib.util.module_from_spec(spec)
spec.loader.exec_module(builder)
VERSION = 'V20261103.12-rc25.12'


class ReleaseInputBoundary(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix='lx06-release-inputs-')
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.images = self.root/'images'
        self.baseline = self.root/'baseline'
        self.project = self.root/'project'
        self.project.mkdir()
        self.write(self.images, 'official/root.squashfs', b'official-image')
        self.write(self.images, 'official-hooked/root.squashfs', b'hooked-image')
        image = b'enhanced-image'
        self.write(self.images, 'official-ssh/root.squashfs', image)
        metadata = dict(version=VERSION, feature='mfcc-lifter32', model_version=8,
                        sha256=self.sha(image), include_init_apps=False)
        self.write(self.images, 'official-ssh/firmware.json', json.dumps(metadata).encode())
        for name in ('LX06Installer.exe', 'elevhelper.exe', 'flash-tool/bin/update.exe',
                     'flash-tool/drivers/dpinst64.exe', 'flash-tool/drivers/dpinst32.exe',
                     'flash-tool/drivers/amd64/libusb0.sys', 'flash-tool/drivers/x86/libusb0.sys',
                     'tools/mksquashfs.exe', 'official/root.squashfs', 'official-ssh/root.squashfs'):
            self.write(self.baseline, name, b'fixture-only-never-executed')
        self.image_pin = self.manifest(self.images, 'image-index.json')
        self.baseline_pin = self.manifest(self.baseline, '文件校验.json')
        self.args = ['--images', str(self.images), '--images-sha256', self.image_pin,
                     '--baseline-package', str(self.baseline), '--baseline-sha256', self.baseline_pin,
                     '--version', VERSION, '--preflight-only']

    @staticmethod
    def sha(data):
        return hashlib.sha256(data).hexdigest()

    @staticmethod
    def write(root, name, data):
        path = root/name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)

    def manifest(self, root, name):
        files = {p.relative_to(root).as_posix(): dict(bytes=p.stat().st_size, sha256=self.sha(p.read_bytes()))
                 for p in root.rglob('*') if p.is_file() and p.name != name}
        raw = json.dumps(dict(version=VERSION, files=files)).encode()
        self.write(root, name, raw)
        return self.sha(raw)

    def invoke(self, args=None):
        output = io.StringIO()
        with patch.object(builder, 'ROOT', self.project), patch.object(builder, 'run') as run:
            with redirect_stdout(output):
                builder.main(self.args if args is None else args)
            run.assert_not_called()
        self.assertFalse((self.project/'build').exists())
        return json.loads(output.getvalue())

    def test_nominated_inputs_are_read_only_and_do_not_compile(self):
        before = {p: self.sha(p.read_bytes()) for root in (self.images, self.baseline)
                  for p in root.rglob('*') if p.is_file()}
        report = self.invoke()
        self.assertEqual(report['version'], VERSION)
        self.assertFalse(report['compiler_started'])
        self.assertFalse(report['release_created'])
        self.assertEqual(before, {p: self.sha(p.read_bytes()) for p in before})

    def test_existing_complete_installer_manifest_can_supply_audited_images(self):
        pin = self.manifest(self.images, '文件校验.json')
        args = list(self.args)
        args[args.index('--images-sha256')+1] = pin
        args += ['--images-manifest', '文件校验.json']
        report = self.invoke(args)
        self.assertEqual(report['image_manifest'], '文件校验.json')
        self.assertFalse(report['release_created'])

    def after_compiler(self, mutation):
        # Run the real staging path; stand in only for host build tools, so a
        # post-preflight source replacement reaches copytree before the guard.
        self.write(self.baseline, 'README.txt', b'old readme')
        self.write(self.baseline, 'DATA说明.md', b'data note')
        self.baseline_pin = self.manifest(self.baseline, '文件校验.json')
        self.write(self.project, 'README.txt', b'new source readme')
        args = [arg for arg in self.args if arg != '--preflight-only']
        args[args.index('--baseline-sha256')+1] = self.baseline_pin
        calls = []
        class ReachedHashWriter(Exception):
            pass
        def fake_build(command, **kwargs):
            calls.append(command)
            if len(command) > 1 and command[1] == 'scripts/sha256sums.py':
                raise ReachedHashWriter()
            if len(command) > 1 and command[0] == 'go' and command[1] == 'build':
                destination = Path(command[command.index('-o')+1])
                destination.parent.mkdir(parents=True, exist_ok=True)
                destination.write_bytes(b'newly compiled executable')
                if destination.name == 'LX06Installer.exe' and mutation == 'image':
                    data = b'replacement image accepted by mutable source metadata'
                    self.write(self.images, 'official-ssh/root.squashfs', data)
                    meta = json.loads((self.images/'official-ssh/firmware.json').read_bytes())
                    meta['sha256'] = self.sha(data)
                    self.write(self.images, 'official-ssh/firmware.json', json.dumps(meta).encode())
                if destination.name == 'LX06Installer.exe' and mutation == 'driver':
                    self.write(self.baseline, 'flash-tool/drivers/new-after-preflight.sys', b'unlisted driver')
        expected = ReachedHashWriter if mutation is None else SystemExit
        with (patch.object(builder, 'ROOT', self.project),
              patch.object(builder, 'run', side_effect=fake_build),
              patch.object(builder, 'find_go', return_value='go'),
              patch.object(builder, 'find_rsrc', return_value='rsrc')):
            with self.assertRaises(expected) as raised:
                builder.main(args)
        if mutation is not None:
            self.assertIn('staged audited', str(raised.exception))
            self.assertFalse(any(len(c) > 1 and c[1] == 'scripts/sha256sums.py' for c in calls))
        return self.project/'build/releases'/('LX06Installer-'+VERSION)

    def test_image_and_metadata_replaced_during_compile_cannot_be_rehashed(self):
        self.after_compiler('image')

    def test_unlisted_driver_added_during_compile_cannot_enter_new_manifest(self):
        self.after_compiler('driver')

    def test_new_executable_and_readme_are_not_treated_as_old_payloads(self):
        release = self.after_compiler(None)
        self.assertEqual((release/'LX06Installer.exe').read_bytes(), b'newly compiled executable')
        self.assertEqual((release/'README.txt').read_bytes(), b'new source readme')

    def test_acceptance_notes_ship_without_personal_scripts(self):
        note = b'Local candidate; no device acceptance.'
        self.write(self.project, 'docs/candidate.md', note)
        metadata = json.loads((self.images/'official-ssh/firmware.json').read_bytes())
        metadata['release_notes'] = 'docs/candidate.md'
        self.write(self.images, 'official-ssh/firmware.json', json.dumps(metadata).encode())
        self.args[self.args.index('--images-sha256')+1] = self.manifest(self.images, 'image-index.json')
        release = self.after_compiler(None)
        self.assertEqual((release/'人工验收.md').read_bytes(), note)
        self.assertFalse((release/'用户脚本').exists())

    def test_missing_explicit_acceptance_note_refuses_before_compiler(self):
        metadata = json.loads((self.images/'official-ssh/firmware.json').read_bytes())
        metadata['release_notes'] = 'docs/absent-candidate.md'
        self.write(self.images, 'official-ssh/firmware.json', json.dumps(metadata).encode())
        self.args[self.args.index('--images-sha256')+1] = self.manifest(self.images, 'image-index.json')
        with self.assertRaisesRegex(SystemExit, 'missing release documentation'):
            self.invoke()

    def test_wrong_version_cannot_relabel_the_selected_image(self):
        wrong = list(self.args)
        wrong[wrong.index('--version')+1] = 'V20261103.13-rc25.13'
        with self.assertRaisesRegex(SystemExit, 'version must match'):
            self.invoke(wrong)
        self.assertFalse((self.project/'build').exists())

    def test_tampered_image_and_unlisted_driver_are_rejected(self):
        self.write(self.images, 'official-ssh/root.squashfs', b'tampered-image')
        with self.assertRaisesRegex(SystemExit, 'file mismatch'):
            self.invoke()
        self.write(self.images, 'official-ssh/root.squashfs', b'enhanced-image')
        self.write(self.baseline, 'flash-tool/drivers/unlisted.log', b'extra runtime data')
        with self.assertRaisesRegex(SystemExit, 'unlisted or missing'):
            self.invoke()
        self.assertFalse((self.project/'build').exists())

    def test_manifest_paths_cannot_escape_the_nominated_bundle(self):
        raw = json.loads((self.images/'image-index.json').read_bytes())
        raw['files']['../outside'] = dict(bytes=0, sha256=self.sha(b''))
        data = json.dumps(raw).encode()
        self.write(self.images, 'image-index.json', data)
        args = list(self.args)
        args[args.index('--images-sha256')+1] = self.sha(data)
        with self.assertRaisesRegex(SystemExit, 'invalid input manifest path'):
            self.invoke(args)
        self.assertFalse((self.project/'build').exists())

    def test_legacy_preflight_still_uses_root_firmware_metadata(self):
        import shutil
        for source in (self.images, self.baseline):
            for file in source.rglob('*'):
                name = file.relative_to(source)
                if file.is_file() and name.parts[0] not in ('official', 'official-ssh', 'official-hooked'):
                    self.write(self.project, name, file.read_bytes())
        for flavor in ('official', 'official-ssh', 'official-hooked'):
            shutil.copytree(self.images/flavor, self.project/flavor)
        result = self.invoke(['--preflight-only'])
        self.assertEqual(result['version'], VERSION)
        self.assertIsNone(result['image_manifest_sha256'])


if __name__ == '__main__':
    unittest.main()
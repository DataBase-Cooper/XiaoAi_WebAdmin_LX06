"""Full retained target declarations in ORIGINAL editor/audit/writer paths."""
import ctypes as C
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import unittest

import test_recognition_declaration_review_draft as prior
from test_ctl_helper_draft import SCHEMA
from settings_draft import Invalid

DRAFT = prior.DRAFT


class RecognitionTargetSource(prior.RecognitionDeclarationReviewTest):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        old = cls.lib
        # The current owner is the exact pinned original plus its explicit
        # selected-profile include. Keep that current suffix in the compiled
        # wrapper while the unchanged original preparers validate their prefix.
        current_owner = (DRAFT/'ctl-owner.inc').read_bytes()
        owner_suffix = (b'\n#ifdef LX06_SELECTED_SCRIPT_PROFILE_FIXTURE\n'
                        b'#include "selected-script-profile.inc"\n#endif\n')
        if not current_owner.endswith(owner_suffix):
            raise AssertionError('current owner suffix drift')
        owner_prefix = current_owner[:-len(owner_suffix)]
        if hashlib.sha256(owner_prefix).hexdigest() != '3a0ea40fae76a070daaa67d4baf53d0007ecc531f51b59edebaff64760871162':
            raise AssertionError('current original owner body drift')
        current_helper = (DRAFT/'ctl-helper.inc').read_bytes()
        pinned_helper = (Path(__file__).parent/'shared/original-ctl-projection.inc').read_bytes()
        if hashlib.sha256(pinned_helper).hexdigest() != '02baff6f1b9981bfaffd040765164dd432869af878ea04b3869a9832b391cda8':
            raise AssertionError('original preview helper resource drift')
        start, end = b'static int ctl_edit_record(', b'static int ctl_request_bytes('
        if any(data.count(marker) != 1 for data in (current_helper,pinned_helper) for marker in (start,end)):
            raise AssertionError('current preview helper boundary drift')
        edit = current_helper[current_helper.index(start):current_helper.index(end)]
        if edit != pinned_helper[pinned_helper.index(start):pinned_helper.index(end)]:
            raise AssertionError('current preview helper body drift')
        source_root = cls.work/'current-owner-preparer-source'
        sources = source_root/'docs/plan/parallel-evidence/a/settings-draft'
        sources.mkdir(parents=True)
        (source_root/'kws').symlink_to(DRAFT.parents[4]/'kws', target_is_directory=True)
        for name in ('recognition-owner.inc','recognition-catalog.inc','recognition-selection.inc',
                     'prepare-recognition-declaration-review.py','prepare-uninstall-declaration-review.py',
                     'prepare-recognition-target-source.py','prepare-recognition-target-view.py',
                     'prepare-recognition-target-preview.py'):
            (sources/name).write_bytes((DRAFT/name).read_bytes())
        (sources/'ctl-owner.inc').write_bytes(owner_prefix)
        (sources/'ctl-helper.inc').write_bytes(pinned_helper)
        cls.owner_preparer_sources = sources
        cls.current_owner_relation = dict(current_sha256=hashlib.sha256(current_owner).hexdigest(),
            original_prefix_sha256=hashlib.sha256(owner_prefix).hexdigest(),
            current_suffix_sha256=hashlib.sha256(owner_suffix).hexdigest(),
            current_helper_edit_sha256=hashlib.sha256(edit).hexdigest())
        spec = importlib.util.spec_from_file_location('target_source_prepare',
                                                     sources/'prepare-recognition-target-source.py')
        cls.target_preparer = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cls.target_preparer)
        cls.target_composition = cls.target_preparer.prepare(cls.wrapper, cls.work)
        cls.wrapper = Path(cls.target_composition['wrapper'])
        # Original generated-owner hashes remain untouched. Placing the exact
        # current suffix immediately after its include preserves the complete
        # current owner token stream through every downstream wrapper rewrite.
        wrapper_text = cls.wrapper.read_text()
        owner_include = '#include "target-source-owner.generated.h"'
        if wrapper_text.count(owner_include) != 1:
            raise AssertionError('current owner wrapper seam drift')
        cls.wrapper.write_text(wrapper_text.replace(owner_include,
            owner_include+owner_suffix.decode(),1))
        cls.target_composition['current_owner_relation'] = cls.current_owner_relation
        cls.target_composition['generated_sha256'][cls.wrapper.name] = hashlib.sha256(cls.wrapper.read_bytes()).hexdigest()
        cls.flags += cls.target_composition['flags']
        cls.sources[1] = str(cls.wrapper)
        cls.build('recognition-target-source.so', ['-shared', '-fPIC', '-Wl,-z,defs'])
        cls.library = cls.work/'recognition-target-source.so'
        cls.lib = C.CDLL(str(cls.library))
        for name, fn in old.__dict__.items():
            if isinstance(fn, C._CFuncPtr):
                target = getattr(cls.lib, name)
                target.argtypes, target.restype = fn.argtypes, fn.restype
        # Existing native original-writer driver, same assertions/ABI, with
        # every target declaration past the former prefix boundary.
        raw = (DRAFT/'test-recognition-declaration-review.c').read_bytes()
        if hashlib.sha256(raw).hexdigest() != 'be2d736f66570b40ded2f0f4ea129744fff17c761e9fbdf78f1634a9884d508d':
            raise AssertionError('original native target driver drift')
        text = raw.decode()
        seam = 'rs_write(roots[1].dir,"target.sh","# LX06-LOCAL-CHANNEL:'
        if text.count(seam) != 1:
            raise AssertionError('original target write seam')
        padding = json.dumps('# padding\n'*1000)
        driver = cls.work/'target-source-native.generated.h'
        driver.write_text(text.replace(seam, 'rs_write(roots[1].dir,"target.sh",'+padding+
                                       ' "# LX06-LOCAL-CHANNEL:', 1))
        text = cls.wrapper.read_text()
        seam = '#include "test-recognition-declaration-review.c"'
        if text.count(seam) != 1:
            raise AssertionError('original native driver include seam')
        cls.wrapper.write_text(text.replace(seam, '#include "target-source-native.generated.h"', 1))

    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        report = os.environ.get('LX06_RECOGNITION_DECLARATION_REPORT')
        if report:
            path = Path(report)
            data = json.loads(path.read_text())
            data['target_composition'] = cls.target_composition
            path.write_text(json.dumps(data, indent=2)+'\n')

    def late(self, header=None, body=b'exit 2\n', padding=1000):
        if header is None:
            header = '# LX06-LOCAL-CHANNEL: 播放{query}\n# 小爱通道唤醒词: 暂停\n'.encode()
        raw = b'#!/bin/sh\n'+b'# padding\n'*padding+header+body
        self.script.write_bytes(raw)
        return self.session.load()

    def test_late_target_declaration_is_not_silently_replaced_by_complete_audit(self):
        loaded = self.late()
        self.assertEqual(loaded['ctl']['channel']['local'], '播放{query}')
        self.assertEqual(loaded['effective']['dispatch'], 'listen')
        original = self.script.read_bytes()
        before = self.record.exists()
        preview = self.edit({'local.mode': 'off'}, preview=True)
        self.assertEqual(preview['rc'], 0)
        self.assertEqual(preview['recognition']['effective']['dispatch'], 'direct')
        self.assertEqual(self.record.exists(), before)
        saved = self.edit({'local.mode': 'off'})
        self.assertEqual(saved['rc'], 0)
        self.assertEqual(self.session.load()['effective']['dispatch'], 'direct')
        self.assertEqual(self.script.read_bytes(), original)
        self.assertEqual(self.reports()[0]['sources'][0]['declared_counts'], [1, 1, 0, 0])

    def test_late_ctl_save_and_restore_keep_unrelated_complete_record(self):
        self.late(b'# LX06-PHONE-APPS: demo\n# LX06-DEMO-CTL: pause => pause\n'
                  b'# LX06-LOCAL-CHANNEL: start\n')
        self.policy(name='target.sh', opaque='synthetic_private', retained='yes')
        self.session.load()
        ctl = dict(action='ctl-save', body=dict(version=1, values={'LX06-DEMO-CTL': 'stop => stop'}))
        out = self.edit(ctl=ctl)
        self.assertEqual(out['rc'], 0)
        self.assertEqual(out['ctl']['apps'][0]['rows'], ['stop => stop'])
        self.assertEqual(json.loads(self.record.read_bytes())['retained'], 'yes')
        out = self.edit(ctl=dict(action='ctl-restore', body=dict(version=1, keys=['LX06-DEMO-CTL'])))
        self.assertEqual(out['rc'], 0)
        self.assertEqual(out['ctl']['apps'][0]['rows'], ['pause => pause'])
        self.assertEqual(json.loads(self.record.read_bytes()), dict(opaque='synthetic_private', retained='yes'))

    def test_late_channel_defaults_and_restore_use_same_complete_source(self):
        loaded = self.late('# LX06-LOCAL-CHANNEL: 播放{query}\n'
                           '# 小爱通道唤醒词: 暂停\n'.encode())
        self.assertEqual(loaded['settings']['local']['mode'], 'regex')
        self.assertEqual(self.edit({'local.mode': 'off'})['rc'], 0)
        out = self.session.edit_recognition({}, self.audit, restore=['local'])
        self.assertEqual(out['rc'], 0)
        self.assertEqual(out['recognition']['effective']['dispatch'], 'listen')
        self.assertNotIn('fixture_rec', json.loads(self.record.read_bytes()))

    def test_invalid_late_header_and_non_normalized_final_comment_refuse_load(self):
        for header in (b'# LX06-LOCAL-CHANNEL: bad\xff\n',
                       b'# LX06-LOCAL-CHANNEL: (broken\n',
                       b'# LX06-LOCAL-CHANNEL: unterminated'):
            with self.subTest(header=header):
                with self.assertRaises(Invalid):
                    self.late(header, body=b'')
                self.assertFalse(self.record.exists())
                self.assertFalse(self.inspections)

    def test_elf_is_never_a_script_but_executable_body_remains_opaque(self):
        self.script.write_bytes(b'\x7fELF'+b'opaque\xff')
        with self.assertRaises(Invalid): self.session.load()
        loaded = self.late(body=b'echo opaque\xff\x00\n# LX06-LOCAL-CHANNEL: ignored\n')
        self.assertEqual(loaded['ctl']['channel']['local'], '播放{query}')
        self.assertEqual(self.edit(preview=True)['rc'], 0)

    def test_late_source_reupload_requires_explicit_new_load(self):
        self.late()
        before = self.script.read_bytes()
        self.script.write_bytes(before+b'# opaque body change\n')
        self.refused(self.edit({'local.mode': 'off'}), -2)
        self.session.load()
        self.assertEqual(self.edit({'local.mode': 'off'})['rc'], 0)

    def test_complete_master_target_still_refuses_small_public_buffer_without_write(self):
        self.script.write_bytes(self.snapshots.header.read_bytes()+b'exit 2\n')
        with self.assertRaises(Invalid): self.session.load()
        self.assertFalse(self.record.exists())
        self.assertFalse(self.inspections)

    def test_recognition_projection_allocation_failure_preserves_loaded_revision(self):
        self.late()
        self.assertEqual(self.edit({'local.mode': 'off'})['rc'], 0)
        before = self.record.read_bytes(), self.record.stat().st_ino
        self.lib.rr_config(1, 0, 1)
        try:
            with self.assertRaises(Invalid): self.session.load()
        finally:
            self.lib.rr_config(1, 0, 0)
        self.assertEqual((self.record.read_bytes(), self.record.stat().st_ino), before)
        self.assertEqual(self.edit(preview=True)['rc'], 0)

    def test_exact_complete_header_capacity_and_opaque_script_capture_ceiling(self):
        header = b'# LX06-LOCAL-CHANNEL: start\n'
        shebang = b'#!/bin/sh\n'
        exact = b'#'+b'x'*(65536-len(shebang)-len(header)-2)+b'\n'+header
        self.assertEqual(len(shebang+exact), 65536)
        self.late(exact, padding=0)
        self.assertEqual(self.edit(preview=True)['rc'], 0)
        accepted = header+b'exit 2\n'
        self.script.write_bytes(accepted+b'x'*(1024*1024-len(accepted)))
        self.session.load()
        self.assertEqual(self.edit(preview=True)['rc'], 0)
        for raw in (shebang+b' '+exact+b'exit 2\n', accepted+b'x'*(1024*1024)):
            self.script.write_bytes(raw)
            with self.assertRaises(Invalid): self.session.load()
            self.assertFalse(self.record.exists())

    def test_late_target_full_record_8192_and_8193_remain_hard_limits(self):
        self.late()
        for size in (8192, 8193):
            raw = b'{"opaque":"'+b'x'*(size-13)+b'"}'
            self.assertEqual(len(raw), size)
            self.record.write_bytes(raw)
            self.record.chmod(0o600)
            before = self.record.read_bytes(), self.record.stat().st_ino
            if size == 8192:
                self.session.load()
                self.assertEqual(self.edit(preview=True)['rc'], 0)
                self.refused(self.edit({'local.mode': 'off'}))
            else:
                with self.assertRaises(Invalid): self.session.load()
            self.assertEqual((self.record.read_bytes(), self.record.stat().st_ino), before)
            self.assertFalse(list(self.store.glob('.target.sh.*.new')))

    def test_extension_schema_past_old_16k_prefix_is_not_silently_ignored(self):
        extension = ('# LX06-EXTENSION-BEGIN\n# '+json.dumps(SCHEMA)+
                     '\n# LX06-EXTENSION-END\n').encode()
        self.late(b'# LX06-LOCAL-CHANNEL: start\n'+extension, padding=2000)
        self.assertEqual(self.edit({'local.mode': 'off'})['rc'], 0)
        before = self.record.read_bytes(), self.record.stat().st_ino
        for body in (b'# LX06-EXTENSION-BEGIN\n# invalid\n# LX06-EXTENSION-END\n',
                     extension.replace(b'"model"', b'"lx06_ctl_v1"'),
                     b'# LX06-EXTENSION-BEGIN\n# unfinished\n'):
            with self.subTest(body=body):
                with self.assertRaises(Invalid):
                    self.late(b'# LX06-LOCAL-CHANNEL: start\n'+body, padding=2000)
                self.assertEqual((self.record.read_bytes(), self.record.stat().st_ino), before)
        self.late(body=b'echo body\n# LX06-EXTENSION-BEGIN\n# invalid\n', padding=2000)
        self.assertEqual(self.edit(preview=True)['rc'], 0)

    def test_target_preparer_pins_and_guard_reject(self):
        old = self.target_preparer.PINS
        self.target_preparer.PINS = {name: '0'*64 for name in old}
        try:
            with self.assertRaisesRegex(ValueError, 'dependency drift'):
                self.target_preparer.prepare(self.wrapper, self.work)
        finally:
            self.target_preparer.PINS = old
        with self.assertRaisesRegex(ValueError, 'refuse existing'):
            self.target_preparer.prepare(Path(self.composition['wrapper']), self.work)
        flags = [f for f in self.flags if f != '-DLX06_RECOGNITION_TARGET_SOURCE_FIXTURE']
        command = [*flags, '-fsyntax-only', *self.sources]
        run = subprocess.run(command, capture_output=True, text=True, timeout=60)
        self._compile_commands.append(command)
        self.assertNotEqual(run.returncode, 0)
        self.assertIn('recognition target source is fixture-only', run.stderr)


if __name__ == '__main__': unittest.main()

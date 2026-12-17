"""Bounded full public target read in the ORIGINAL anchored load transaction."""
import ctypes as C
import fcntl
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import unittest

import test_recognition_target_source_draft as prior
from recognition_target_view_draft import RecognitionTargetView, MAX_BYTES
from owner_transaction_draft import Gate
from settings_draft import Invalid

DRAFT = prior.DRAFT


class RecognitionTargetViewTest(prior.RecognitionTargetSource):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        old = cls.lib
        spec = importlib.util.spec_from_file_location('target_view_prepare',
                                                     cls.owner_preparer_sources/'prepare-recognition-target-view.py')
        cls.view_preparer = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cls.view_preparer)
        cls.view_composition = cls.view_preparer.prepare(cls.wrapper, cls.work)
        cls.wrapper = Path(cls.view_composition['wrapper'])
        cls.wrapper.write_text('#include <stddef.h>\nvoid *rtv_test_alloc(size_t);\n'
            'void rtv_test_free(void *,size_t);\n'+cls.wrapper.read_text()+
            '\n#include "test-recognition-target-view.c"\n')
        cls.flags += [*cls.view_composition['flags'], '-DRTV_ALLOC=rtv_test_alloc',
                      '-DRTV_FREE=rtv_test_free']
        cls.sources[1] = str(cls.wrapper)
        cls.build('recognition-target-view.so', ['-shared', '-fPIC', '-Wl,-z,defs'])
        cls.library = cls.work/'recognition-target-view.so'
        cls.lib = C.CDLL(str(cls.library))
        for name, fn in old.__dict__.items():
            if isinstance(fn, C._CFuncPtr):
                target = getattr(cls.lib, name)
                target.argtypes, target.restype = fn.argtypes, fn.restype
        cls.lib.rtv_test_fault.argtypes = [C.c_int]
        cls.lib.rtv_test_bytes.restype = C.c_size_t
        cls.view_runners = []
        for name, extra in [('target-view-normal', []), ('target-view-sanitized',
                ['-O1', '-g', '-fsanitize=address,undefined', '-fno-omit-frame-pointer', '-fno-pie', '-no-pie'])]:
            cls.build(name, ['-DRTV_RUNNER', *extra])
            cls.view_runners.append(cls.work/name)

    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        report = os.environ.get('LX06_RECOGNITION_DECLARATION_REPORT')
        if report:
            path = Path(report)
            data = json.loads(path.read_text())
            data['view_composition'] = cls.view_composition
            data['artifacts'].update({p.name:hashlib.sha256(p.read_bytes()).hexdigest()
                                     for p in cls.view_runners})
            path.write_text(json.dumps(data, indent=2)+'\n')

    def setUp(self):
        super().setUp()
        self.lib.rtv_test_fault(0)

    def full(self):
        self.script.write_bytes(self.snapshots.header.read_bytes()+b'echo opaque_body\n')

    def view(self, **kwargs):
        view = RecognitionTargetView(self.session, gate=kwargs.pop('gate', lambda: True), **kwargs)
        self.addCleanup(view.close)
        return view

    def test_full_target_all_ordered_rows_and_private_record_never_published(self):
        self.full()
        self.policy(name='target.sh', opaque='synthetic_private')
        before = self.script.read_bytes(), self.record.read_bytes(), self.record.stat().st_ino
        with self.view() as view:
            raw, data = view.data, view.public
            self.assertGreater(len(raw), 8192)
            fields = dict(self.snapshots.declaration.fields)
            self.assertEqual(data['channel']['local'], fields['LX06-LOCAL-CHANNEL'])
            self.assertEqual(data['channel']['official'], fields['小爱通道唤醒词'])
            self.assertEqual(data['apps'][0]['rows'], [v for k,v in self.snapshots.declaration.fields
                                                     if k == 'LX06-QISHUI-CTL'])
            self.assertEqual(len(data['apps'][0]['rows']), 287)  # source rows; aliases expand later
            self.assertEqual(data['overridden'], [])
            self.assertEqual(data['status'], 'offline_unverified')
            self.assertNotIn(b'synthetic_private', raw)
            self.assertNotIn(b'opaque_body', raw)
            self.assertEqual(self.lib.rtv_test_bytes(), len(raw)+1)
        self.assertEqual(self.lib.rtv_test_live(), 0)
        self.assertEqual((self.script.read_bytes(), self.record.read_bytes(), self.record.stat().st_ino), before)
        self.assertFalse(self.inspections)  # Read snapshot is not the save audit.

    def test_exact_budget_and_one_byte_short_and_zero_never_truncate(self):
        self.full()
        with self.view() as view: raw = view.data
        with self.view(budget=len(raw)) as view: self.assertEqual(view.data, raw)
        for budget in (0, 8192, len(raw)-1):
            with self.subTest(budget=budget), self.assertRaises(Invalid): self.view(budget=budget)
        self.assertEqual((self.lib.rtv_test_live(), self.lib.rtv_test_bytes()), (0, 0))
        self.assertFalse(self.record.exists())

    def test_complete_source_limits_invalid_headers_and_late_schema_remain_enforced(self):
        header = b'#!/bin/sh\n# LX06-LOCAL-CHANNEL: start\n'
        for raw in (b'\x7fELF'+b'opaque', b'# invalid\xff\nexit 2\n',
                    header+b'x'*(1024*1024), b'#'+b'x'*65535+b'\nexit 2\n',
                    b'# padding\n'*2000+b'# LX06-EXTENSION-BEGIN\n# invalid\n# LX06-EXTENSION-END\nexit 2\n'):
            self.script.write_bytes(raw)
            with self.subTest(size=len(raw)), self.assertRaises(Invalid): self.view()
        self.script.write_bytes(header+b'echo opaque\xff\x00\n# LX06-LOCAL-CHANNEL: ignored\n')
        with self.view() as view: self.assertEqual(view.public['channel']['local'], 'start')
        self.script.write_bytes(header+b'exit 2\n'+b'x'*(1024*1024-len(header)-len(b'exit 2\n')))
        with self.view() as view: self.assertEqual(view.public['channel']['local'], 'start')
        self.assertEqual(self.lib.rtv_test_live(), 0)

    def test_legacy_small_output_identical_including_escaping_and_overrides(self):
        self.late(b'# LX06-PHONE-APPS: first,last\n# LX06-FIRST-CTL: a => pause\n'
                  b'# LX06-LAST-CTL: b => pause\n# LX06-LOCAL-CHANNEL: start\n')
        self.policy(name='target.sh', opaque='synthetic_private', lx06_ctl_v1=json.dumps({
            'LX06-LOCAL-CHANNEL':'', 'LX06-FIRST-BARGEIN':'quote"slash\\tab\t'}))
        legacy = self.session.load()['ctl']
        with self.view() as view: self.assertEqual(view.public, legacy)
        out, revision = C.create_string_buffer(8193), C.c_void_p()
        self.assertEqual(self.lib.ctl_owner_load_rooted(self.session.dir, self.session.parent,
            self.session.entry, self.session.name, C.byref(revision), self.session._script_root, out), 0)
        try:
            with self.view() as view: self.assertEqual(view.data, out.value)
        finally: self.lib.ctl_owner_release(revision)

    def test_current_user_overrides_apply_without_copying_master_into_record(self):
        self.full()
        self.policy(name='target.sh', opaque='synthetic_private', lx06_ctl_v1=json.dumps({
            'LX06-LOCAL-CHANNEL':'', 'LX06-QISHUI-CTL':'new => control op=resume'}))
        before = self.record.read_bytes(), self.record.stat().st_ino
        with self.view() as view:
            data = view.public
            self.assertEqual(data['channel']['local'], '')
            self.assertEqual(data['apps'][0]['rows'], ['new => control op=resume'])
            self.assertEqual(data['overridden'], ['LX06-LOCAL-CHANNEL', 'LX06-QISHUI-CTL'])
        self.assertEqual((self.record.read_bytes(), self.record.stat().st_ino), before)

    def test_record_8192_and_8193_limits_are_independent_of_public_budget(self):
        self.full()
        for size in (8192, 8193):
            raw = b'{"opaque":"'+b'x'*(size-13)+b'"}'
            self.assertEqual(len(raw), size)
            self.record.write_bytes(raw);self.record.chmod(0o600)
            before = self.record.read_bytes(), self.record.stat().st_ino
            if size == 8192:
                with self.view() as view: self.assertGreater(len(view.data), 8192)
            else:
                with self.assertRaises(Invalid): self.view()
            self.assertEqual((self.record.read_bytes(), self.record.stat().st_ino), before)

    def test_gate_runs_under_original_lock_and_final_refusal_discards_allocated_view(self):
        self.full()
        calls = []
        def gate():
            calls.append(len(calls)+1)
            if len(calls) >= 2:
                with (self.store/'.lock').open('rb') as lock:
                    with self.assertRaises(BlockingIOError): fcntl.flock(lock, fcntl.LOCK_EX|fcntl.LOCK_NB)
            return len(calls) != 3
        with self.assertRaises(Invalid): self.view(gate=gate)
        self.assertEqual(len(calls), 3)
        self.assertEqual(self.lib.rtv_test_live(), 0)
        self.assertFalse(self.record.exists())

    def test_final_gate_source_record_and_lock_changes_refuse_without_publication(self):
        for kind in ('source', 'record', 'lock'):
            self.full();self.record.unlink(missing_ok=True)
            calls = []
            def gate():
                calls.append(1)
                if len(calls) == 3:
                    if kind == 'source': self.script.write_bytes(self.script.read_bytes()+b'# changed\n')
                    elif kind == 'record': self.policy(name='target.sh', opaque='changed')
                    else:
                        lock = self.store/'.lock';lock.unlink();lock.touch(mode=0o600)
                return True
            with self.subTest(kind=kind), self.assertRaises(Invalid): self.view(gate=gate)
            self.assertEqual(self.lib.rtv_test_live(), 0)

    def test_allocation_failure_keeps_original_session_revision_and_fds(self):
        self.full()
        old = self.session.revision.value
        baseline = len(os.listdir('/proc/self/fd'))
        self.lib.rtv_test_fault(1)
        with self.assertRaises(Invalid): self.view()
        self.lib.rtv_test_fault(0)
        self.assertEqual(self.session.revision.value, old)
        self.assertEqual(len(os.listdir('/proc/self/fd')), baseline)
        self.assertEqual(self.lib.rtv_test_live(), 0)

    def test_owned_view_outlives_closed_session_and_source_replacement(self):
        self.full()
        with self.view() as view:
            raw = view.data
            self.session.close()
            self.script.write_bytes(b'# LX06-LOCAL-CHANNEL: changed\nexit 2\n')
            self.assertEqual(view.data, raw)
            self.assertEqual(view.public['status'], 'offline_unverified')
        view.close()
        with self.assertRaises(Invalid): _ = view.data
        self.assertEqual(self.lib.rtv_test_live(), 0)

    def test_recognition_projection_uses_same_retained_full_source_and_record(self):
        self.full()
        self.policy(name='target.sh', policy={'channels':{'local':{'mode':'off'}}},
                    opaque='synthetic_private')
        native = self.lib.recognition_target_view_recognition
        native.argtypes = [C.c_void_p, *self.session.lib.rec_owner_loaded_view.argtypes[1:]]
        with self.view() as view:
            self.record.write_bytes(b'{"opaque":"changed"}')
            out = C.create_string_buffer(8193)
            self.assertEqual(native(view.handle, self.session._field, self.session._app,
                self.session._resolve, self.session._ready, None, out), 0)
            data = json.loads(out.value)
            self.assertEqual(data['effective']['dispatch'], 'direct')
            self.assertEqual(data['settings']['local']['mode'], 'off')
            self.assertNotIn(b'synthetic_private', view.data+out.value)
            # Projection observes the retained snapshot; it is not currency.
            self.assertEqual(json.loads(self.record.read_bytes()), {'opaque':'changed'})

    def test_owner_gate_requires_literal_true_and_no_reentrant_session_load(self):
        self.full()
        for result in (1, False, None):
            with self.subTest(result=result), self.assertRaises(Invalid): self.view(gate=lambda: result)
        def gate():
            with self.assertRaises(Invalid): self.session.load()
            return True
        with self.view(gate=gate): pass
        for budget in (True, -1, MAX_BYTES+1, 1.5):
            with self.subTest(budget=budget), self.assertRaises(Invalid): self.view(budget=budget)

    def test_native_output_slot_and_invalid_budget_are_untouched(self):
        self.full()
        with self.view() as view:
            load = self.lib.recognition_target_view_load
            gate = Gate(lambda _: 0)
            args = [self.session.dir, self.session.parent, self.session.entry, self.session.name,
                    self.session._script_root, gate, None]
            sentinel = C.c_void_p(view.handle.value)
            self.assertNotEqual(load(*args, MAX_BYTES, C.byref(sentinel)), 0)
            self.assertEqual(sentinel.value, view.handle.value)
            empty = C.c_void_p()
            self.assertNotEqual(load(*args, MAX_BYTES+1, C.byref(empty)), 0)
            self.assertFalse(empty.value)

    def test_native_full_target_read_stress_normal_and_sanitized(self):
        target = self.work/'native-target-view'
        target.mkdir(mode=0o700, exist_ok=True)
        (target/'target.sh').write_bytes(self.snapshots.header.read_bytes()+b'echo opaque_body\n')
        (target/'target.sh').chmod(0o600)
        self.policy(name='target.sh', opaque='synthetic_private')
        for runner in self.view_runners:
            run = subprocess.run([str(runner), str(target)], capture_output=True, text=True,
                env=dict(os.environ, ASAN_OPTIONS='detect_leaks=1:abort_on_error=1',
                         UBSAN_OPTIONS='halt_on_error=1'), timeout=90)
            self.native_outputs.append(dict(name=runner.name, rc=run.returncode,
                                           stdout=run.stdout, stderr=run.stderr))
            self.assertEqual(run.returncode, 0, run.stdout+run.stderr)
            self.assertEqual(json.loads(run.stdout)['full_reads'], 40)

    def test_view_preparer_pin_guard_and_existing_output_refuse(self):
        old = self.view_preparer.PINS
        self.view_preparer.PINS = {name:'0'*64 for name in old}
        try:
            with self.assertRaisesRegex(ValueError, 'dependency drift'):
                self.view_preparer.prepare(self.wrapper, self.work)
        finally: self.view_preparer.PINS = old
        source = self.work/'target-source-owner.generated.h'
        original = source.read_bytes()
        source.write_bytes(original+b'/* changed */\n')
        try:
            with self.assertRaisesRegex(ValueError, 'materialized dependency drift'):
                self.view_preparer.prepare(self.wrapper, self.work)
        finally: source.write_bytes(original)
        with self.assertRaisesRegex(ValueError, 'refuse existing'):
            self.view_preparer.prepare(Path(self.target_composition['wrapper']), self.work)
        flags = [f for f in self.flags if f != '-DLX06_RECOGNITION_TARGET_VIEW_FIXTURE']
        command = [*flags, '-fsyntax-only', *self.sources]
        run = subprocess.run(command, capture_output=True, text=True, timeout=60)
        self._compile_commands.append(command)
        self.assertNotEqual(run.returncode, 0)
        self.assertIn('recognition target view is fixture-only', run.stderr)


if __name__ == '__main__': unittest.main()

"""Complete original public CTL projection, independent of the 8192B record."""
import ctypes as C
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import unittest

import test_generated_settings_draft as prior

DRAFT = prior.DRAFT


class Json(C.Structure):
    _fields_ = [('data', C.c_void_p), ('bytes', C.c_size_t)]


class GeneratedSettingsView(unittest.TestCase):
    build = prior.GeneratedSettings.__dict__['build']
    run_patch = prior.GeneratedSettings.__dict__['run_patch']
    arguments = staticmethod(prior.GeneratedSettings.arguments)
    encoded = staticmethod(prior.GeneratedSettings.encoded)
    outer = prior.GeneratedSettings.outer

    @classmethod
    def setUpClass(cls):
        prior.GeneratedSettings.setUpClass.__func__(cls)
        cls.base_commands = cls.commands
        spec = importlib.util.spec_from_file_location('generated_view_prepare', cls.preparer.DRAFT/'prepare-generated-settings-view.py')
        cls.view_preparer = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cls.view_preparer)
        cls.view_composition = cls.view_preparer.prepare(cls.work)
        cls.flags += cls.view_composition['flags']
        (cls.work/'test-generated-settings-view.c').write_bytes((DRAFT/'test-generated-settings-view.c').read_bytes())
        cls.sources[1] = str(cls.work/'test-generated-settings-view.c')
        cls.commands, cls.runners, cls.outputs, cls.methods = [], [], [], []
        for name, extra in [('view.so', ['-shared', '-fPIC', '-Wl,-z,defs']),
                ('view-normal', ['-DGENERATED_VIEW_RUNNER']),
                ('view-sanitized', ['-DGENERATED_VIEW_RUNNER', '-O1', '-g',
                    '-fsanitize=address,undefined', '-fno-omit-frame-pointer', '-fno-pie', '-no-pie'])]:
            command = [*cls.flags, *extra, *cls.sources, '-o', str(cls.work/name)]
            run = subprocess.run(command, capture_output=True, text=True)
            if run.returncode:
                raise AssertionError(run.stdout+run.stderr)
            cls.commands.append(command)
            if name.endswith('.so'):
                cls.lib = C.CDLL(str(cls.work/name))
            else:
                cls.runners.append(cls.work/name)
        lib = cls.lib
        lib.gs_test_config.argtypes = [C.c_int, C.c_int, prior.Event]
        lib.gs_test_stat.argtypes = [C.c_int]
        lib.decl_test_fault.argtypes = [C.c_int]
        lib.rr_stat.argtypes = [C.c_int]
        lib.rec_test_calls.argtypes = []
        lib.gsv_test_open.argtypes = [C.c_int, C.c_char_p, C.c_size_t,
            C.POINTER(prior.generator._Field), C.c_size_t,
            C.POINTER(prior.generator._Candidate), C.c_size_t, C.POINTER(C.c_void_p)]
        lib.gsv_test_close.argtypes = [C.c_void_p]
        lib.gsv_test_render.argtypes = [C.c_void_p, C.c_size_t, C.POINTER(Json)]
        lib.gsv_test_json_close.argtypes = [C.POINTER(Json)]
        lib.gsv_test_legacy.argtypes = [C.c_void_p, C.c_void_p]
        lib.gsv_test_fault.argtypes = [C.c_int]
        lib.gsv_test_match.argtypes = [C.c_void_p, C.c_int, C.c_char_p, C.POINTER(prior.prior.Recognition)]

    @classmethod
    def tearDownClass(cls):
        report = os.environ.get('LX06_GENERATED_VIEW_REPORT')
        if report:
            target = Path(report).parent/'generated'
            target.mkdir(exist_ok=True)
            for name in [*cls.composition['generated_sha256'], *cls.view_composition['generated_sha256'],
                    'generated-settings-expected.generated.h', 'script-settings.c']:
                (target/name).write_bytes((cls.work/name).read_bytes())
            gate = target/'gate'
            gate.mkdir(exist_ok=True)
            for p in (cls.work/'gate').iterdir():
                if p.is_file():
                    (gate/p.name).write_bytes(p.read_bytes())
            Path(report).write_text(json.dumps(dict(methods=cls.methods, composition=cls.composition,
                view_composition=cls.view_composition, gate=cls.gate, commands=cls.commands,
                setup_commands=cls.base_commands, native=cls.outputs, fixture_only=True, integrated=False,
                artifacts={p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in [cls.work/'view.so', *cls.runners]}),
                ensure_ascii=False, indent=2)+'\n')

    def setUp(self):
        prior.GeneratedSettings.setUp(self)
        self.lib.gsv_test_fault(0)

    def tearDown(self):
        self.methods.append(self.id())

    def load(self, raw=b'{}', rc=0):
        out = C.c_void_p(1)
        with self.header.open('rb') as f:
            f.seek(7)
            result = self.lib.gsv_test_open(f.fileno(), raw, len(raw), self.fields, len(self.fields),
                self.candidates, len(self.candidates), C.byref(out))
            self.assertEqual(f.tell(), 7)
        self.assertEqual(result, rc)
        if rc:
            self.assertEqual(out.value, 1)
            return
        self.addCleanup(self.lib.gsv_test_close, out)
        return out

    def render(self, obj, budget=512*1024, rc=0):
        out = Json()
        before = bytes(out)
        self.assertEqual(self.lib.gsv_test_render(obj, budget, C.byref(out)), rc)
        if rc:
            self.assertEqual(bytes(out), before)
            return
        self.addCleanup(self.lib.gsv_test_json_close, C.byref(out))
        self.assertEqual(C.string_at(out.data+out.bytes, 1), b'\0')
        raw = C.string_at(out.data, out.bytes)
        self.assertEqual(len(raw), out.bytes)
        return raw

    def test_full_projection_one_parse_exact_original_fields_and_order(self):
        obj = self.load()
        raw = self.render(obj)
        self.assertGreater(len(raw), 8192)
        data = json.loads(raw)
        fields = dict(self.declaration.fields)
        self.assertEqual(data['channel']['local'], fields['LX06-LOCAL-CHANNEL'])
        self.assertEqual(data['channel']['official'], fields['小爱通道唤醒词'])
        rows = [v for k, v in self.declaration.fields if k == 'LX06-QISHUI-CTL']
        self.assertEqual(data['apps'][0]['rows'], rows)
        self.assertEqual(data['overridden'], [])
        self.assertEqual(data['status'], 'offline_unverified')
        self.assertEqual(self.lib.gs_test_stat(0), 1)
        self.assertFalse(self.record.exists())

    def test_actual_legacy_full_projection_fails_8192_buffer(self):
        obj = self.load()
        out = C.create_string_buffer(8193)
        self.assertEqual(self.lib.gsv_test_legacy(obj, out), -1)
        self.assertGreater(len(self.render(obj)), 8192)

    def test_small_projection_byte_identical_to_original_with_escapes_and_order(self):
        overrides = {'LX06-LOCAL-CHANNEL': '', '小爱通道唤醒词': '',
            'LX06-QISHUI-CTL': '测试乙 => play query=乙\n测试甲 => play query=甲',
            'LX06-QISHUI-BARGEIN': '停"一下\\好\t'}
        obj = self.load(self.outer(overrides=overrides))
        raw = self.render(obj)
        out = C.create_string_buffer(8193)
        self.assertEqual(self.lib.gsv_test_legacy(obj, out), 0)
        self.assertEqual(raw, out.value)
        data = json.loads(raw)
        self.assertEqual(data['overridden'], list(overrides))
        self.assertEqual(data['apps'][0]['rows'], overrides['LX06-QISHUI-CTL'].splitlines())
        self.assertEqual(data['apps'][0]['bargein'], overrides['LX06-QISHUI-BARGEIN'])

    def test_exact_budget_minus_one_and_zero_are_atomic_no_allocation_on_capacity(self):
        obj = self.load()
        raw = self.render(obj)
        for budget in (0, 1, 8192, len(raw)-1):
            self.lib.gsv_test_fault(0)
            self.render(obj, budget, -2)
            self.assertEqual(self.lib.gsv_test_allocations(), 0)
        self.assertEqual(self.render(obj, len(raw)), raw)
        self.render(obj, 512*1024+1, -1)
        self.render(obj, C.c_size_t(-1).value, -1)

    def test_new_allocations_fail_without_publishing_object_or_json(self):
        self.lib.gsv_test_fault(1)
        self.load(rc=-2)
        self.assertEqual(self.lib.gs_test_stat(0), 0)
        self.lib.gsv_test_fault(0)
        obj = self.load()
        self.lib.gsv_test_fault(1)
        self.render(obj, rc=-2)
        self.lib.gsv_test_fault(0)
        self.assertGreater(len(self.render(obj)), 8192)

    def test_original_reader_failures_release_the_new_snapshot_without_publication(self):
        for fault in (3, 4, 8, 101, 102, 103):
            self.lib.decl_test_fault(fault)
            self.load(rc=-2 if fault >= 101 else -1)
        self.lib.decl_test_fault(0)

    def test_full_record_8192_limit_independent_of_large_view(self):
        raw = self.outer(opaque='')
        raw = self.outer(opaque='x'*(8192-len(raw)))
        self.assertEqual(len(raw), 8192)
        obj = self.load(raw)
        self.assertGreater(len(self.render(obj)), 8192)
        self.load(raw[:-1]+b' }', rc=-1)

    def test_dormant_overrides_list_only_key_no_private_values_or_record(self):
        obj = self.load(self.outer(overrides={'LX06-ARCHIVED-CTL': '归档 => play query=fixture_hidden'},
            opaque='fixture_hidden', archived='fixture_hidden', token='fixture_hidden'))
        raw = self.render(obj)
        self.assertNotIn(b'fixture_hidden', raw)
        self.assertNotIn(b'LX06-PHONE-TOKEN', raw)
        self.assertNotIn(b'PHONE_HOST_PLACEHOLDER', raw)
        data = json.loads(raw)
        self.assertEqual(data['overridden'], ['LX06-ARCHIVED-CTL'])
        self.assertEqual([a['app'] for a in data['apps']], ['qishui'])

    def test_snapshot_owns_inputs_and_json_outlives_snapshot(self):
        raw = bytearray(self.outer(overrides={'LX06-LOCAL-CHANNEL': ''}))
        # Own this snapshot explicitly so its lifetime can end before JSON.
        obj = C.c_void_p()
        with self.header.open('rb') as f:
            self.assertEqual(self.lib.gsv_test_open(f.fileno(), bytes(raw), len(raw),
                self.fields, len(self.fields), self.candidates, len(self.candidates), C.byref(obj)), 0)
        self.header.unlink()
        raw[:] = b'x'*len(raw)
        self.fields = self.candidates = None
        out = Json()
        try:
            self.assertEqual(json.loads(self.render(obj))['channel']['local'], '')
            self.assertEqual(self.lib.gsv_test_render(obj, 512*1024, C.byref(out)), 0)
        finally:
            self.lib.gsv_test_close(obj)
        self.addCleanup(self.lib.gsv_test_json_close, C.byref(out))
        before = C.string_at(out.data, out.bytes)
        self.assertEqual(json.loads(before)['channel']['local'], '')
        self.lib.gsv_test_json_close(C.byref(out))
        self.assertEqual(bytes(out), bytes(Json()))
        self.assertTrue(before.endswith(b'}'))

    def test_repeated_projection_does_not_parse_call_model_or_change_match(self):
        obj = self.load()
        counts = [self.lib.rr_stat(i) for i in range(2)]
        matches = self.lib.rec_test_calls()
        before = self.render(obj)
        for _ in range(5):
            self.assertEqual(self.render(obj), before)
        self.assertEqual(self.lib.gs_test_stat(0), 1)
        self.assertEqual([self.lib.rr_stat(i) for i in range(2)], counts)
        self.assertEqual(self.lib.rec_test_calls(), matches)
        out = prior.prior.Recognition()
        self.assertEqual(self.lib.gsv_test_match(obj, 3, '来一首晴天'.encode(), C.byref(out)), 0)
        self.assertEqual((out.status, out.match.vars[0].value), (2, '晴天'.encode()))

    def test_editable_phrases_are_not_permission_to_run_disabled_channel(self):
        obj = self.load(self.outer(policy={'channels': {'local': {'mode': 'off'}}}))
        self.assertTrue(json.loads(self.render(obj))['channel']['local'])
        out = prior.prior.Recognition()
        self.assertEqual(self.lib.gsv_test_match(obj, 1, '来一首晴天'.encode(), C.byref(out)), 0)
        self.assertEqual(out.status, 0)

    def test_malformed_whole_records_do_not_create_public_snapshot(self):
        for raw in (b'[]', b'{"x":null}', b'{}\0tail', self.outer(overrides={'LX06-QISHUI-CTL': 'invalid'})):
            self.load(raw, rc=-1)

    def test_output_reuse_null_and_nonempty_targets_are_rejected_unchanged(self):
        obj = self.load()
        self.render(None, rc=-1)
        self.assertEqual(self.lib.gsv_test_render(obj, 10, None), -1)
        out = Json(1, 0)
        before = bytes(out)
        self.assertEqual(self.lib.gsv_test_render(obj, 512*1024, C.byref(out)), -1)
        self.assertEqual(bytes(out), before)
        live = Json()
        self.assertEqual(self.lib.gsv_test_render(obj, 512*1024, C.byref(live)), 0)
        self.addCleanup(self.lib.gsv_test_json_close, C.byref(live))
        before = bytes(live), C.string_at(live.data, live.bytes)
        self.assertEqual(self.lib.gsv_test_render(obj, 512*1024, C.byref(live)), -1)
        self.assertEqual((bytes(live), C.string_at(live.data, live.bytes)), before)
        out = Json(None, 1)
        before = bytes(out)
        self.assertEqual(self.lib.gsv_test_render(obj, 512*1024, C.byref(out)), -1)
        self.assertEqual(bytes(out), before)

    def test_materializer_paths_reuse_pin_drift_and_macro_guard(self):
        with self.assertRaisesRegex(ValueError, 'existing direct private TMP'):
            self.view_preparer.prepare(DRAFT)
        with self.assertRaisesRegex(ValueError, 'refuse existing'):
            self.view_preparer.prepare(self.work)
        pin = self.view_preparer.PIN
        self.view_preparer.PIN = '0'*64
        try:
            with self.assertRaisesRegex(ValueError, 'projection drift'):
                self.view_preparer.prepare(self.work)
        finally:
            self.view_preparer.PIN = pin
        flags = [f for f in self.flags if f != '-DLX06_GENERATED_SETTINGS_VIEW_FIXTURE']
        run = subprocess.run([*flags, '-c', self.sources[1], '-o', str(self.work/'view-must-fail.o')], capture_output=True)
        self.assertNotEqual(run.returncode, 0)
        self.assertIn(b'fixture', run.stderr)

    def test_materializer_refuses_symlink_directory_and_dangling_output(self):
        direct = self.work/'view-fresh'
        direct.mkdir()
        link = self.work/'view-link'
        link.symlink_to(direct, target_is_directory=True)
        with self.assertRaisesRegex(ValueError, 'existing direct private TMP'):
            self.view_preparer.prepare(link)
        output = direct/'generated-settings-view.generated.h'
        absent = direct/'must-stay-absent'
        output.symlink_to(absent)
        with self.assertRaisesRegex(ValueError, 'refuse existing'):
            self.view_preparer.prepare(direct)
        self.assertFalse(absent.exists())

    def test_native_complete_projection_normal_and_sanitized(self):
        for binary in self.runners:
            run = subprocess.run([str(binary), str(self.header)], capture_output=True, text=True, timeout=120,
                env=dict(os.environ, ASAN_OPTIONS='detect_leaks=1:halt_on_error=1', UBSAN_OPTIONS='halt_on_error=1'))
            self.assertEqual(run.returncode, 0, run.stdout+run.stderr)
            self.assertEqual(run.stderr, '')
            self.assertIn('40 full and 40 small snapshots', run.stdout)
            self.outputs.append(dict(binary=binary.name, stdout=run.stdout))

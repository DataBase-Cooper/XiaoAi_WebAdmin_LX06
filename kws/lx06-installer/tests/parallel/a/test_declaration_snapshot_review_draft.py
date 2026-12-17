"""Original native declaration loans -> owned copies -> SAME complete reviewer."""
import ctypes as C
import hashlib
import json
import os
from pathlib import Path
import subprocess

import test_static_branch_review_draft as prior
import declaration_snapshot_review_draft as review
from generated_review_draft import _Source, _Json
from settings_draft import Invalid


class DeclarationSnapshotReview(prior.StaticBranchReview):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        old = cls.lib
        cls.inherited_commands += cls.commands
        cls.flags += ['-DLX06_DECLARATION_SNAPSHOT_REVIEW_FIXTURE']
        for name in ('test-declaration-snapshot-review.c', 'declaration-snapshot-review.inc'):
            (cls.work/name).write_bytes((prior.prior.prior.DRAFT/name).read_bytes())
        cls.sources[1] = str(cls.work/'test-declaration-snapshot-review.c')
        cls.commands, cls.runners, cls.outputs, cls.methods = [], [], [], []
        for name, extra in [('declaration-copy.so', ['-shared', '-fPIC', '-Wl,-z,defs']),
                ('declaration-copy-normal', ['-DDECLARATION_SNAPSHOT_REVIEW_RUNNER']),
                ('declaration-copy-sanitized', ['-DDECLARATION_SNAPSHOT_REVIEW_RUNNER', '-O1', '-g',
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
        for name in ('gs_test_config', 'gs_test_stat', 'decl_test_fault', 'rr_stat', 'rec_test_calls',
                     'gsv_test_open', 'gsv_test_close', 'gsv_test_render', 'gsv_test_json_close',
                     'gsv_test_fault', 'gsv_test_match', 'gsr_test_fault', 'ger_test_fault',
                     'gpr_test_fault', 'gpb_test_fault'):
            a, b = getattr(old, name), getattr(cls.lib, name)
            b.argtypes, b.restype = a.argtypes, a.restype
        cls.owner = prior.review.StaticBranchReviewOwner(cls.work/'declaration-copy.so')
        cls.selected = prior.prior.review.ProtectedExpressionReviewOwner(cls.work/'declaration-copy.so')
        cls.copy_owner = review.DeclarationSnapshotReviewOwner(cls.work/'declaration-copy.so')
        cls.lib.gdr_test_fault.argtypes = [C.c_int]
        cls.lib.gsr_source.argtypes = [C.c_void_p, C.POINTER(_Source)]

    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        report = os.environ.get('LX06_EXPRESSION_REVIEW_REPORT')
        if report:
            path = Path(report)
            data = json.loads(path.read_text())
            data['artifacts'] = {p.name: hashlib.sha256(p.read_bytes()).hexdigest()
                for p in [cls.work/'declaration-copy.so', *cls.runners]}
            data['snapshot_size'] = cls.lib.gdr_size()
            path.write_text(json.dumps(data, indent=2)+'\n')

    def setUp(self):
        super().setUp()
        self.lib.gdr_test_fault(0)

    def add_source(self, batch, obj, script='synthetic', record=b'{}'):
        source = _Source()
        self.assertEqual(self.lib.gsr_source(obj, C.byref(source)), 0)
        batch.add(script, source.cfg, source.table, record)
        return source

    def test_complete_native_copy_keeps_tail_view_and_no_extra_parse_or_model(self):
        obj = self.load()
        before = (self.lib.gs_test_stat(0), tuple(self.lib.rr_stat(i) for i in range(2)))
        with self.copy_owner.batch(lambda: True) as batch:
            self.add_source(batch, obj)
            result = batch.finish(pronunciation_budget=1)
            report = json.loads(result.report)
            self.assertEqual(report['sources'][0]['declared_counts'], [280, 280, 224, 292])
            self.assertFalse(report['sources'][0]['policy_projected'])
            self.assertNotIn('paths', report['sources'][0])
            self.assertNotIn('official_mode', report['sources'][0])
            self.assertFalse(report['runtime_authorized'])
            self.assertGreater(len(result.views[0]), 8192)
            self.assertEqual(result.views[0], self.owner.render_snapshot(obj, 512*1024))
            self.assertGreater(batch.used, 0)
        self.assertEqual((self.lib.gs_test_stat(0), tuple(self.lib.rr_stat(i) for i in range(2))), before)
        self.assertEqual(batch.used, 0)
        self.assertFalse(batch.entries)
        self.assertFalse(self.record.exists())

    def test_saved_overlay_is_the_source_of_both_review_and_original_view(self):
        record = self.outer(overrides={'小爱通道唤醒词': '"小爱同学" OR 测试甲',
            'LX06-LOCAL-CHANNEL': '', 'LX06-QISHUI-CTL': ''}, opaque='synthetic_private_value')
        obj = self.load(record)
        with self.copy_owner.batch(lambda: True) as batch:
            self.add_source(batch, obj, record=record)
            result = batch.finish()
        report = json.loads(result.report)
        self.assertFalse(report['saveable'])
        self.assertIn('protected_name', [i['kind'] for i in report['issues']])
        self.assertEqual(result.views[0], self.owner.render_snapshot(obj, 512*1024))
        self.assertNotIn(b'synthetic_private_value', result.report+b''.join(result.views))
        self.assertNotIn(b'synthetic', result.report)

    def test_aggregate_expression_pronunciation_and_cross_script_ordinals(self):
        with self.copy_owner.batch(lambda: True) as batch:
            self.add_source(batch, self.small('"小明小明" OR 测试甲'), 'a')
            self.add_source(batch, self.small('小智小智'), 'b')
            report = json.loads(batch.finish().report)
        found = [i for i in report['issues'] if i['kind'] == 'expression_pronunciation_near']
        self.assertTrue(found)
        self.assertEqual([i['script'] for i in found[0]['locations']], ['0', '1'])

    def test_native_clone_survives_original_close_and_is_independent(self):
        # Own this original explicitly, so it is not closed again by cleanup.
        obj = C.c_void_p()
        with self.header.open('rb') as source:
            self.assertEqual(self.lib.gsv_test_open(source.fileno(), b'{}', 2,
                self.fields, len(self.fields), self.candidates, len(self.candidates), C.byref(obj)), 0)
        with self.copy_owner.batch(lambda: True) as batch:
            self.add_source(batch, obj)
            expected = self.owner.render_snapshot(obj, 512*1024)
            self.lib.gsv_test_close(obj)
            result = batch.finish(pronunciation_budget=1)
        self.assertEqual(result.views[0], expected)
        self.assertEqual(len(json.loads(result.views[0])['apps'][0]['rows']),
                         sum(k == 'LX06-QISHUI-CTL' for k, _ in self.declaration.fields))
        self.assertIn('sources', json.loads(result.report))

    def test_native_size_budget_exact_and_one_byte_less(self):
        obj = self.small('测试甲')
        size = self.lib.gdr_size()
        self.assertGreater(size, 8192)
        with self.copy_owner.batch(lambda: True, snapshot_budget=size) as batch:
            self.add_source(batch, obj)
            self.assertEqual(batch.used, size)
            batch.finish()
        with self.copy_owner.batch(lambda: True, snapshot_budget=size-1) as batch:
            with self.assertRaisesRegex(Invalid, 'declaration_snapshot_capacity'):
                self.add_source(batch, obj)
            self.assertFalse(batch.entries)
            with self.assertRaisesRegex(Invalid, 'declaration_snapshot_unavailable'):
                batch.finish()

    def test_native_copy_allocation_or_bad_record_refuses_and_poisoned_batch(self):
        obj = self.small('测试甲')
        for fault, record in ((1, b'{}'), (0, b'{'), (0, b'{}\0'), (0, b'x'*8193)):
            with self.subTest(fault=fault, record_length=len(record)):
                self.lib.gdr_test_fault(fault)
                with self.copy_owner.batch(lambda: True) as batch:
                    with self.assertRaises(Invalid):
                        self.add_source(batch, obj, record=record)
                    self.assertFalse(batch.entries)
                    with self.assertRaisesRegex(Invalid, 'declaration_snapshot_unavailable'):
                        batch.finish()
        self.lib.gdr_test_fault(0)

    def test_original_owner_gate_checked_before_and_after_copy_and_analysis(self):
        obj = self.small('测试甲')
        for at in range(1, 5):
            calls = []
            def current():
                calls.append(1)
                return len(calls) != at
            with self.copy_owner.batch(current) as batch:
                with self.assertRaisesRegex(Invalid, 'declaration_snapshot_changed'):
                    self.add_source(batch, obj)
                    batch.finish()
                self.assertEqual(len(calls), at)
                with self.assertRaises(Invalid):
                    batch.finish()

    def test_gate_exceptions_and_truthy_non_bool_do_not_leak_private_text(self):
        obj = self.small('测试甲')
        def private():
            raise RuntimeError('synthetic_private_value')
        for gate in (private, lambda: 1, lambda: None):
            with self.copy_owner.batch(gate) as batch:
                with self.assertRaisesRegex(Invalid, '^declaration_snapshot_changed$'):
                    self.add_source(batch, obj)

    def test_reentrant_gate_cannot_finish_close_or_add_during_active_copy(self):
        obj = self.small('测试甲')
        for method in ('finish', 'close', 'add'):
            calls = []
            def current():
                calls.append(1)
                try:
                    if method == 'add':
                        self.add_source(batch, obj)
                    else:
                        getattr(batch, method)()
                except Invalid:
                    pass  # even a caught reentrant refusal poisons this request
                return True
            with self.copy_owner.batch(current) as batch:
                with self.assertRaisesRegex(Invalid, 'declaration_snapshot_changed'):
                    self.add_source(batch, obj)
            self.assertEqual(calls, [1])

    def test_finish_is_once_empty_catalog_legal_and_close_idempotent(self):
        with self.copy_owner.batch(lambda: True) as batch:
            result = batch.finish()
            self.assertEqual(result.views, ())
            self.assertEqual(json.loads(result.report)['sources'], [])
            with self.assertRaises(Invalid):
                batch.finish()
        batch.close()
        with self.assertRaises(Invalid):
            batch.__enter__()

    def test_aggregate_duplicate_app_and_output_budget_refuse_without_partial_result(self):
        obj = self.small('测试甲')
        with self.copy_owner.batch(lambda: True) as batch:
            self.add_source(batch, obj)
            self.add_source(batch, obj)
            with self.assertRaisesRegex(Invalid, 'duplicate_app_view'):
                batch.finish()
        with self.copy_owner.batch(lambda: True) as batch:
            self.add_source(batch, obj)
            with self.assertRaisesRegex(Invalid, 'analysis_output_capacity'):
                batch.finish(output_budget=0)
            with self.assertRaises(Invalid):
                batch.finish()

    def test_clone_snapshot_budget_arguments_are_strict(self):
        for value in (-1, True, 1.0, review.SNAPSHOT_BYTES+1):
            with self.assertRaisesRegex(Invalid, 'declaration_snapshot_budget'):
                self.copy_owner.batch(lambda: True, snapshot_budget=value)

    def test_native_source_ownership_and_atomic_outputs(self):
        obj = self.small('测试甲')
        source = _Source()
        self.assertEqual(self.lib.gsr_source(obj, C.byref(source)), 0)
        out = C.c_void_p(1)
        self.assertEqual(self.lib.gdr_copy(source.cfg+1, source.table, b'{}', 2, C.byref(out)), -1)
        self.assertEqual(out.value, 1)
        with self.copy_owner.batch(lambda: True) as batch:
            self.add_source(batch, obj)
            snapshot = batch.entries[0][1]
            output = _Json(C.c_void_p(1), 1)
            previous = bytes(output)
            self.assertEqual(self.lib.gdr_render(snapshot, 512*1024, C.byref(output)), -1)
            self.assertEqual(bytes(output), previous)
            output = _Json()
            self.assertEqual(self.lib.gdr_render(snapshot, 0, C.byref(output)), -2)
            self.assertFalse(output.data)
            self.assertEqual(output.bytes, 0)

    def test_complete_output_exact_bytes_minus_one_and_fd_stability(self):
        obj = self.small('"小明小明" OR 测试甲,小智小智')
        fds = len(os.listdir('/proc/self/fd'))
        with self.copy_owner.batch(lambda: True) as batch:
            self.add_source(batch, obj)
            expected = batch.finish()
        total = len(expected.report)+sum(map(len, expected.views))
        with self.copy_owner.batch(lambda: True) as batch:
            self.add_source(batch, obj)
            self.assertEqual(batch.finish(output_budget=total), expected)
        with self.copy_owner.batch(lambda: True) as batch:
            self.add_source(batch, obj)
            with self.assertRaisesRegex(Invalid, 'analysis_output_capacity'):
                batch.finish(output_budget=total-1)
        self.assertEqual(len(os.listdir('/proc/self/fd')), fds)

    def test_native_normal_sanitized_unique_matcher_and_fixture_guard(self):
        symbols = subprocess.run(['nm', '-D', '--defined-only', str(self.work/'declaration-copy.so')],
                                 capture_output=True, check=True).stdout
        for name in ('lx06_template_match', 'lx06_expr_compile', 'lx06_expr_template_match'):
            self.assertEqual(symbols.count((' '+name+'\n').encode()), 1)
        for path in self.runners:
            env = dict(os.environ, ASAN_OPTIONS='detect_leaks=1:halt_on_error=1', UBSAN_OPTIONS='halt_on_error=1')
            run = subprocess.run([str(path), str(self.header)], capture_output=True, text=True, env=env)
            self.assertEqual(run.returncode, 0, run.stdout+run.stderr)
            self.assertIn('40 declaration copy/render cycles', run.stdout)
            self.outputs.append(dict(runner=path.name, stdout=run.stdout, stderr=run.stderr))
        flags = [f for f in self.flags if f != '-DLX06_DECLARATION_SNAPSHOT_REVIEW_FIXTURE']
        run = subprocess.run([*flags, '-fsyntax-only', self.sources[1]], capture_output=True)
        self.assertNotEqual(run.returncode, 0)
        self.assertIn(b'declaration snapshot review is fixture-only', run.stderr)

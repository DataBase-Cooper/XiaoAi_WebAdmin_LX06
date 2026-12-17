"""Same full generated snapshot -> current matcher warnings and original view."""
import ctypes as C
from dataclasses import replace
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import unittest

import test_generated_settings_view_draft as prior
import generated_review_draft as review
from settings_draft import Invalid

DRAFT = prior.DRAFT


class GeneratedSettingsReview(unittest.TestCase):
    build = prior.GeneratedSettingsView.__dict__['build']
    run_patch = prior.GeneratedSettingsView.__dict__['run_patch']
    arguments = staticmethod(prior.GeneratedSettingsView.arguments)
    encoded = staticmethod(prior.GeneratedSettingsView.encoded)
    outer = prior.GeneratedSettingsView.outer
    load = prior.GeneratedSettingsView.load

    @classmethod
    def setUpClass(cls):
        prior.GeneratedSettingsView.setUpClass.__func__(cls)
        old = cls.lib
        cls.inherited_commands = [*cls.base_commands, *cls.commands]
        spec = importlib.util.spec_from_file_location('generated_review_prepare',
            DRAFT/'prepare-generated-settings-review.py')
        cls.review_preparer = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cls.review_preparer)
        cls.review_composition = cls.review_preparer.prepare(cls.work)
        (cls.work/'test-generated-settings-review.c').write_bytes((DRAFT/'test-generated-settings-review.c').read_bytes())
        cls.flags += [*cls.review_composition['flags'], '-Wno-unused-function',
            '-I'+str(prior.prior.prior.ROOT/'kws/lx06-installer/hooks/wakeword')]
        cls.sources[1] = str(cls.work/'test-generated-settings-review.c')
        cls.sources.append(str(prior.prior.prior.ROOT/'kws/lx06-installer/hooks/wakeword/wake_pinyin.c'))
        cls.commands, cls.runners, cls.outputs, cls.methods = [], [], [], []
        cls.measurements = {}
        for name, extra in [('review.so', ['-shared', '-fPIC', '-Wl,-z,defs']),
                ('review-normal', ['-DGENERATED_REVIEW_RUNNER']),
                ('review-sanitized', ['-DGENERATED_REVIEW_RUNNER', '-O1', '-g',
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
                     'gsv_test_fault', 'gsv_test_match'):
            a, b = getattr(old, name), getattr(cls.lib, name)
            b.argtypes, b.restype = a.argtypes, a.restype
        cls.owner = review.GeneratedReviewOwner(cls.work/'review.so')
        cls.lib.gsr_test_fault.argtypes = [C.c_int]

    @classmethod
    def tearDownClass(cls):
        report = os.environ.get('LX06_GENERATED_REVIEW_REPORT')
        if report:
            target = Path(report).parent/'generated'
            target.mkdir(exist_ok=True)
            for name in [*cls.composition['generated_sha256'], *cls.view_composition['generated_sha256'],
                    *cls.review_composition['generated_sha256'], 'generated-settings-expected.generated.h',
                    'script-settings.c']:
                (target/name).write_bytes((cls.work/name).read_bytes())
            gate = target/'gate'
            gate.mkdir(exist_ok=True)
            for p in (cls.work/'gate').iterdir():
                if p.is_file():
                    (gate/p.name).write_bytes(p.read_bytes())
            Path(report).write_text(json.dumps(dict(methods=cls.methods,
                composition=cls.composition, view_composition=cls.view_composition,
                review_composition=cls.review_composition, gate=cls.gate,
                commands=cls.commands, inherited_commands=cls.inherited_commands,
                native=cls.outputs, measurements=cls.measurements, fixture_only=True, integrated=False,
                artifacts={p.name: hashlib.sha256(p.read_bytes()).hexdigest()
                           for p in [cls.work/'review.so', *cls.runners]}), indent=2)+'\n')

    def setUp(self):
        prior.GeneratedSettingsView.setUp(self)
        self.lib.gsr_test_fault(0)

    def tearDown(self):
        self.methods.append(self.id())

    def inspect(self, obj=None, **kwargs):
        result = self.owner.inspect([('fixture_private_script', obj or self.load())], **kwargs)
        return result, json.loads(result.report)

    def small(self, official='测试甲', **overrides):
        return self.load(self.outer(overrides={'小爱通道唤醒词': official,
            'LX06-LOCAL-CHANNEL': '', 'LX06-QISHUI-CTL': '', **overrides}))

    def test_complete_defaults_original_rows_and_tail_analysis_no_reparse(self):
        obj = self.load()
        before = [self.lib.rr_stat(i) for i in range(2)]
        result, report = self.inspect(obj)
        self.assertEqual(self.lib.gs_test_stat(0), 1)
        self.assertEqual([self.lib.rr_stat(i) for i in range(2)], before)
        self.assertEqual(report['sources'][0]['declared_counts'], [280, 280, 224, 292])
        self.assertTrue(report['saveable'])
        self.assertFalse(report['runtime_authorized'])
        self.assertFalse(report['complete'])  # dynamic/unknown pronunciation
        self.assertNotIn('pair_analysis_unchecked', [i['kind'] for i in report['issues']])
        self.assertTrue(any(l['row'] >= 223 for i in report['issues'] for l in i['locations']))
        self.assertGreater(self.lib.rec_test_calls(), 0)  # current matcher witnesses
        public = json.loads(result.views[0])
        rows = [v for k, v in self.declaration.fields if k == 'LX06-QISHUI-CTL']
        self.assertEqual(public['apps'][0]['rows'], rows)
        self.assertGreater(len(result.views[0]), 8192)
        self.measurements.update(full_view_bytes=len(result.views[0]), full_report_bytes=len(result.report),
            full_combined_bytes=len(result.views[0])+len(result.report), full_issue_count=len(report['issues']))
        self.assertFalse(self.record.exists())

    def test_warning_and_view_share_retained_override_not_generated_defaults(self):
        obj = self.small('测试甲,测试甲', **{'LX06-QISHUI-BARGEIN': '小爱同学'})
        result, report = self.inspect(obj)
        self.assertFalse(report['saveable'])
        self.assertIn('duplicate_phrase', [i['kind'] for i in report['issues']])
        self.assertIn('protected_name', [i['kind'] for i in report['issues']])
        self.assertEqual(json.loads(result.views[0])['apps'][0]['bargein'], '小爱同学')
        self.assertEqual(report['sources'][0]['declared_counts'], [2, 0, 224, 0])

    def test_cross_script_tail_duplicates_warn_current_exact_and_template_reject(self):
        full = self.load()
        # Read actual ordered final official candidate, never assume its text.
        p, _ = self.owner.capture_snapshot(full, 'private_left')
        last = p.scopes[0][-1][2]
        other = self.small(last)
        result = self.owner.inspect([('private_left', full), ('private_right', other)])
        report = json.loads(result.report)
        found = [i for i in report['issues'] if i['kind'] == 'cross_script_duplicate']
        self.assertTrue(any(any(l['row'] == 279 for l in i['locations']) for i in found))
        self.assertTrue(all(i['severity'] == 'warning' for i in found))
        self.assertTrue(report['saveable'])
        shape = self.owner.describe(last)
        witness = ''.join(literal if literal is not None else 'x'*minimum
                          for literal, minimum, _ in shape.segments)
        self.assertEqual(self.owner.resolve(witness,
            [('private_left', 279, last), ('private_right', 0, last)])[0], 5)  # exact AMBIGUOUS
        template = p.scopes[0][223][2]
        shape = self.owner.describe(template)
        witness = ''.join(literal if literal is not None else 'x'*minimum
                          for literal, minimum, _ in shape.segments)
        self.assertEqual(self.owner.resolve(witness,
            [('private_left', 223, template), ('private_right', 0, template)])[0], 3)  # template REJECT
        self.assertEqual(len(result.views), 2)

    def test_same_script_overlap_exact_precedence_and_native_witness(self):
        obj = self.small('播放{query},播{query}天,播放晴天')
        _, report = self.inspect(obj)
        kinds = [i['kind'] for i in report['issues']]
        self.assertIn('template_overlap', kinds)
        self.assertIn('exact_precedence', kinds)
        self.assertEqual(self.owner.resolve('播放晴天', [('private', 0, '播放{query}'),
            ('private', 1, '播{query}天'), ('private', 2, '播放晴天')]), (1, 2))

    def test_new_expression_is_explicit_pending_and_later_simple_errors_remain(self):
        obj = self.small('(播放 OR 点播){query},测试甲,测试甲')
        result, report = self.inspect(obj)
        self.assertFalse(report['complete'])
        self.assertFalse(report['saveable'])
        issue = next(i for i in report['issues'] if i['kind'] == 'expression_analysis_unchecked')
        self.assertEqual(issue['locations'][0]['row'], 0)
        self.assertIn('duplicate_phrase', [i['kind'] for i in report['issues']])
        self.assertEqual(report['sources'][0]['declared_counts'], [3, 0, 224, 0])
        self.assertIn('(播放 OR 点播){query}', json.loads(result.views[0])['channel']['official'])
        self.assertEqual(self.owner.resolve('点播晴天', [('p', 0, '(播放 OR 点播){query}')]), (2, 0))

    def test_quotes_and_and_are_pending_not_legacy_normalized_duplicates(self):
        for value in ('"测试甲",测试甲', '(甲{query} AND 乙{song})'):
            obj = self.small(value)
            _, report = self.inspect(obj)
            self.assertFalse(report['complete'])
            self.assertTrue(report['saveable'])
            self.assertIn('expression_analysis_unchecked', [i['kind'] for i in report['issues']])
            self.assertNotIn('duplicate_phrase', [i['kind'] for i in report['issues']])

    def test_closed_channel_is_editable_and_reported_off_never_authorized(self):
        obj = self.load(self.outer(policy={'channels': {'local': {'mode': 'off'}}},
            overrides={'LX06-LOCAL-CHANNEL': '测试甲'}))
        result, report = self.inspect(obj, pair_budget=1)
        self.assertEqual(report['sources'][0]['local_mode'], 0)
        self.assertEqual(report['sources'][0]['paths'][1], 0)
        self.assertEqual(report['sources'][0]['wake_dispatch'], 0)
        self.assertEqual(json.loads(result.views[0])['channel']['local'], '测试甲')
        self.assertFalse(report['runtime_authorized'])
        out = prior.prior.prior.Recognition()
        self.assertEqual(self.lib.gsv_test_match(obj, 1, '测试甲'.encode(), C.byref(out)), 0)
        self.assertEqual(out.status, 0)

    def test_offline_model_stub_no_resolve_or_ready_during_inspection(self):
        obj = self.load(self.outer(policy={'model_understanding': {'enabled': True},
            'channels': {'official': {'mode': 'model', 'connection_id': 'example'}}}))
        before = [self.lib.rr_stat(i) for i in range(2)]
        _, report = self.inspect(obj, pair_budget=1)
        self.assertEqual([self.lib.rr_stat(i) for i in range(2)], before)
        self.assertEqual(report['sources'][0]['official_mode'], 2)
        self.assertEqual(report['sources'][0]['paths'][0], 5)
        self.assertFalse(report['runtime_authorized'])

    def test_pair_and_state_budget_remain_pending_no_disjoint_claim(self):
        _, report = self.inspect(pair_budget=1, state_budget=1)
        pending = next(i for i in report['issues'] if i['kind'] == 'pair_analysis_unchecked')
        self.assertEqual(pending['examined_pairs'], 1)
        self.assertGreater(pending['total_pairs'], 100000)
        self.assertFalse(report['complete'])
        obj = self.small('甲{query},{song}甲')
        _, report = self.inspect(obj, state_budget=1)
        self.assertIn('intersection_unchecked', [i['kind'] for i in report['issues']])

    def test_capacity_checked_before_pending_filter_or_pair_early_exit(self):
        obj = self.load()
        with self.assertRaisesRegex(Invalid, 'candidate_capacity'):
            self.owner.inspect([(str(i), obj) for i in range(4)], pair_budget=1)
        p, _ = self.owner.capture_snapshot(obj, 'p')
        unsupported = tuple((i, 0, '(甲 OR 乙){query}') for i in range(1025))
        with self.assertRaisesRegex(Invalid, 'candidate_capacity'):
            self.owner._capacity([replace(p, scopes=(unsupported, (), (), ()))])

    def test_duplicate_app_and_channel_difference_reject_before_filter(self):
        obj = self.load()
        with self.assertRaisesRegex(Invalid, 'duplicate_app_view'):
            self.owner.inspect([('p', obj), ('p', obj)])
        p, _ = self.owner.capture_snapshot(obj, 'p')
        q = replace(p, app='another', scopes=(((0, 0, '(甲 OR 乙){query}'),), *p.scopes[1:]))
        with self.assertRaisesRegex(Invalid, 'inconsistent_channel_view'):
            self.owner._capacity([p, q])

    def test_report_redacts_identifiers_unknown_record_and_phrases(self):
        obj = self.load(self.outer(opaque='fixture_hidden', token='fixture_hidden',
            overrides={'LX06-ARCHIVED-CTL': 'fixture_hidden => run'}))
        result, _ = self.inspect(obj, pair_budget=1)
        for value in ('fixture_hidden', 'fixture_private_script', 'qishui', 'query', 'artist', 'PHONE_HOST_PLACEHOLDER'):
            self.assertNotIn(value.encode(), result.report)
        for value in (b'fixture_hidden', b'LX06-PHONE-TOKEN'):
            self.assertNotIn(value, result.views[0])

    def test_near_pronunciation_uses_original_scorer_threshold_only_warning(self):
        obj = self.small('小明小明')
        _, report = self.inspect(obj, local_wakes=('小智小智',))
        self.assertAlmostEqual(self.owner.threshold, .6)
        self.assertTrue(report['saveable'])
        self.assertTrue(any(i['kind'] == 'pronunciation_near' and i.get('wake_index') == 0
                            for i in report['issues']))
        self.assertFalse(report['runtime_authorized'])

    def test_valid_legacy_control_outside_analysis_subset_is_explicit_pending(self):
        obj = self.small(**{'LX06-QISHUI-BARGEIN': '停"一下'})
        # Original cfg/view accepts the literal control; do not reinterpret it
        # as a broken expression or silently erase/reindex an alias.
        with self.assertRaisesRegex(Invalid, '^analysis_control_pending$'):
            self.inspect(obj)
        output = review._Json()
        self.assertEqual(self.lib.gsr_render(obj, review.OUTPUT_BYTES, C.byref(output)), 0)
        try:
            self.assertEqual(json.loads(C.string_at(output.data, output.bytes))['apps'][0]['bargein'], '停"一下')
        finally:
            self.lib.gsr_json_close(C.byref(output))

    def test_native_compatibility_allocation_refuses_then_same_snapshot_reusable(self):
        obj = self.load()
        before = self.lib.gs_test_stat(0)
        self.lib.gsr_test_fault(1)
        with self.assertRaisesRegex(Invalid, '^analysis_capacity$'):
            self.inspect(obj, pair_budget=1)
        self.lib.gsr_test_fault(0)
        result, report = self.inspect(obj, pair_budget=1)
        self.assertEqual(self.lib.gs_test_stat(0), before)
        self.assertFalse(report['runtime_authorized'])
        self.assertGreater(len(result.views[0]), 8192)

    def test_native_loan_failure_atomic_and_outputs_survive_close(self):
        source = review._Source()
        C.memset(C.byref(source), 0x5a, C.sizeof(source))
        before = bytes(source)
        self.assertEqual(self.lib.gsr_source(None, C.byref(source)), -1)
        self.assertEqual(bytes(source), before)
        with self.assertRaisesRegex(Invalid, 'analysis_source'):
            self.owner.capture_snapshot(None, 'p')
        obj = C.c_void_p()
        with self.header.open('rb') as f:
            self.assertEqual(self.lib.gsv_test_open(f.fileno(), b'{}', 2, self.fields,
                len(self.fields), self.candidates, len(self.candidates), C.byref(obj)), 0)
        try:
            result, report = self.inspect(obj, pair_budget=1)
        finally:
            self.lib.gsv_test_close(obj)
        self.header.unlink()
        self.assertEqual(json.loads(result.report), report)
        self.assertGreater(len(result.views[0]), 8192)

    def test_combined_payload_exact_minus_one_and_allocation_failure_release(self):
        obj = self.small()
        result, _ = self.inspect(obj)
        total = len(result.report) + sum(map(len, result.views))
        self.assertEqual(self.inspect(obj, output_budget=total)[0], result)
        for budget in (0, len(result.report)-1, total-1):
            with self.assertRaisesRegex(Invalid, 'analysis_output_capacity'):
                self.inspect(obj, output_budget=budget)
        self.lib.gsv_test_fault(1)
        with self.assertRaisesRegex(Invalid, 'analysis_output_capacity'):
            self.inspect(obj)
        self.lib.gsv_test_fault(0)
        self.assertEqual(self.inspect(obj)[0], result)

    def test_later_view_failure_and_repeated_inspection_do_not_leak_fd_or_parse(self):
        a, b = self.small('测试甲'), self.small('测试乙')
        inputs = [('a', a), ('b', b)]
        before = len(os.listdir('/proc/self/fd'))
        result = self.owner.inspect(inputs)
        for _ in range(20):
            self.lib.gsv_test_fault(2)  # first view succeeds; second allocation fails
            with self.assertRaisesRegex(Invalid, 'analysis_output_capacity'):
                self.owner.inspect(inputs)
            self.lib.gsv_test_fault(0)
            self.assertEqual(self.owner.inspect(inputs), result)
            self.assertEqual(len(os.listdir('/proc/self/fd')), before)
        self.assertEqual(self.lib.gs_test_stat(0), 2)

    def test_invalid_budgets_and_view_iterable_limit_refuse(self):
        obj = self.small()
        for field, values in [('output_budget', (-1, True, review.OUTPUT_BYTES+1)),
                              ('pair_budget', (0, True, 1000001)), ('state_budget', (0, True, 100001))]:
            for value in values:
                with self.assertRaises(Invalid):
                    self.inspect(obj, **{field: value})
        with self.assertRaisesRegex(Invalid, 'view_capacity'):
            self.owner.inspect(((str(i), obj) for i in range(1000)))

    def test_materializer_pin_direct_tmp_exclusive_output_and_macro(self):
        with self.assertRaisesRegex(ValueError, 'direct private TMP'):
            self.review_preparer.prepare(DRAFT)
        with self.assertRaisesRegex(ValueError, 'refuse existing'):
            self.review_preparer.prepare(self.work)
        pin = self.review_preparer.PINS['matcher-preflight.c']
        self.review_preparer.PINS['matcher-preflight.c'] = '0'*64
        try:
            with self.assertRaisesRegex(ValueError, 'source drift'):
                self.review_preparer.prepare(self.work)
        finally:
            self.review_preparer.PINS['matcher-preflight.c'] = pin
        flags = [f for f in self.flags if f != '-DLX06_GENERATED_SETTINGS_REVIEW_FIXTURE']
        run = subprocess.run([*flags, '-c', self.sources[1], '-o', str(self.work/'refuse.o')], capture_output=True)
        self.assertNotEqual(run.returncode, 0)
        self.assertIn(b'fixture-only', run.stderr)

    def test_materializer_symlink_directory_and_dangling_output_refuse(self):
        direct = self.work/'review-fresh'
        direct.mkdir()
        link = self.work/'review-link'
        link.symlink_to(direct, target_is_directory=True)
        with self.assertRaisesRegex(ValueError, 'direct private TMP'):
            self.review_preparer.prepare(link)
        target = direct/'must-stay-absent'
        (direct/'generated-settings-review.generated.h').symlink_to(target)
        with self.assertRaisesRegex(ValueError, 'refuse existing'):
            self.review_preparer.prepare(direct)
        self.assertFalse(target.exists())

    def test_normal_and_sanitized_full_native_cycles_one_matcher(self):
        symbols = subprocess.run(['nm', '-D', '--defined-only', str(self.work/'review.so')],
            capture_output=True, check=True).stdout
        self.assertEqual(symbols.count(b' lx06_template_match\n'), 1)
        for binary in self.runners:
            run = subprocess.run([str(binary), str(self.header)], capture_output=True, text=True, timeout=120,
                env=dict(os.environ, ASAN_OPTIONS='detect_leaks=1:halt_on_error=1', UBSAN_OPTIONS='halt_on_error=1'))
            self.assertEqual(run.returncode, 0, run.stdout+run.stderr)
            self.assertEqual(run.stderr, '')
            self.assertIn('40 full snapshot/accessor/compatibility cycles', run.stdout)
            self.outputs.append(dict(binary=binary.name, stdout=run.stdout))

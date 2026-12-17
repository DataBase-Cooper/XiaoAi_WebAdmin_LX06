"""Opt-in original emitter -> full logical declarations -> same native cfg."""
import ctypes as C
from dataclasses import replace
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import test_declaration_reader_draft as reader
from test_declaration_reader_draft import Candidate, Result, ROOT, GEN, DRAFT
import generate_draft as legacy
import generate_rev11_draft as generator
from settings_draft import Invalid, parse_row
import template_table_draft as table


class GeneratedDeclarations(unittest.TestCase):
    # Reuse the committed exact-source build setup. No parallel build framework,
    # no inherited tests counted a second time, no changed historical fixture.
    run_patch = classmethod(reader.DeclarationReader.run_patch.__func__)
    build = classmethod(reader.DeclarationReader.build.__func__)

    @classmethod
    def setUpClass(cls):
        reader.DeclarationReader.setUpClass.__func__(cls)
        if hashlib.sha256((DRAFT / 'bridge-view.c').read_bytes()).hexdigest() != \
                'ff52dad7fb18fe4f21e5fa3bff02ea7330fc00865aa628abbc8d47c0ef05af5e':
            raise AssertionError('unique metadata/typed view input changed')
        for name in ('generator-declaration.h', 'generator-declaration.c', 'test-generator-declaration.c', 'bridge-view.c'):
            (cls.work / name).write_bytes((DRAFT / name).read_bytes())
        cls.sources.extend(str(cls.work / n) for n in ('generator-declaration.c', 'bridge-view.c'))
        cls.build('generator.so', ['-shared', '-fPIC', '-Wl,-z,defs'])
        cls.owner = generator.NativeDeclarationOwner(cls.work / 'generator.so')
        cls.declaration = generator.qishui_declaration(ctl=True)
        cls.header_path = cls.work / 'header.txt'
        cls.header_path.write_bytes(cls.declaration.header().encode())

    def native_arguments(self, declaration=None):
        d = declaration or self.declaration
        fields = (generator._Field * len(d.fields))(*(
            generator._Field(k.encode(), v.encode()) for k, v in d.fields))
        candidates = (generator._Candidate * len(d.candidates))(*(
            generator._Candidate(s, i, p.encode(), None if r is None else r.encode())
            for s, i, p, r in d.candidates))
        return fields, candidates

    def raw_verify(self, fields=None, candidates=None, *, app=b'qishui', fd=None):
        defaults = self.native_arguments()
        fields = defaults[0] if fields is None else fields
        candidates = defaults[1] if candidates is None else candidates
        out = generator._Summary()
        C.memset(C.byref(out), 0x5a, C.sizeof(out))
        before = bytes(out)
        with self.header_path.open('rb') as source:
            source.seek(7)
            rc = self.owner.verify(source.fileno() if fd is None else fd, app,
                                   fields, len(fields), candidates, len(candidates), C.byref(out))
            self.assertEqual(source.tell(), 7)
        if rc:
            self.assertEqual(bytes(out), before)
        return rc, out

    def cli(self, *options):
        return subprocess.run([sys.executable, str(GEN / 'generate_draft.py'), '--fixture-only',
                               '--profile', 'qishui', '--template-revision', '11',
                               '--declaration-library', str(self.work / 'generator.so'), *options],
                              capture_output=True)

    def test_complete_generated_object_native_fields_scopes_and_summary(self):
        report = self.owner.consume(self.declaration)
        self.assertEqual(report['candidate_counts'], [280, 280, 224, 292])
        self.assertEqual(report['phrase_bytes'], 7280)
        self.assertEqual(report['entries'], len(self.declaration.fields))
        self.assertGreater(report['header_utf8_bytes'], 40571)
        self.assertEqual(report['channel_window_ms'], [5000, 10000])
        self.assertEqual(report['control_window_ms'], [5000, 10000])
        self.assertTrue(report['control_enabled'])
        self.assertFalse(report['runtime_authorized'])
        self.assertEqual(report['caps_status'], 'unverified')
        self.assertTrue(report['local_window'] and report['official_channel'])

    def test_ctl_opt_in_no_implicit_rules_or_control_window_keys(self):
        d = generator.qishui_declaration()
        self.assertFalse(any(k.startswith('LX06-QISHUI-CTL') for k, _ in d.fields))
        self.assertFalse(any(s == 3 for s, *_ in d.candidates))
        report = self.owner.consume(d)
        self.assertEqual(report['candidate_counts'], [280, 280, 224, 0])
        self.assertFalse(report['control_enabled'])
        for word in table.qishui().connections:
            self.assertNotIn(' => control', word)

    def test_independent_entry_disable_and_local_empty_direct_remain_empty(self):
        for official in (False, True):
            for local in (False, True):
                d = generator.qishui_declaration(official=official, local=local, ctl=True)
                report = self.owner.consume(d)
                self.assertEqual(report['candidate_counts'], [280*official, 280*local, 224, 292])
                self.assertEqual(report['official_channel'], official)
                self.assertEqual(report['local_window'], local)
                values = dict(d.fields)
                self.assertEqual(bool(values['小爱通道唤醒词']), official)
                self.assertEqual(bool(values['LX06-LOCAL-CHANNEL']), local)

    def test_generated_fields_and_control_mapping_are_exact_authority_targets(self):
        values = table.qishui_targets(table.qishui(), ctl=True)
        for key, value in values.items():
            actual = [v for k, v in self.declaration.fields if k == key]
            self.assertEqual(actual, list(value) if isinstance(value, tuple) else [value])
        fields, candidates = self.native_arguments()
        self.assertEqual(self.raw_verify(fields, candidates)[0], 0)
        # No user settings/overlay argument: complete defaults never become an
        # implicit 8192-byte user record or a migration action.
        with self.assertRaises(TypeError):
            generator.qishui_declaration(overrides={'LX06-LOCAL-CHANNEL': ''})

    def test_full_matcher_roundtrip_uses_generated_header_and_same_ctl_rows(self):
        c = C.create_string_buffer(self.lib.decl_test_cfg_size())
        t = C.create_string_buffer(self.lib.decl_test_table_size())
        with self.header_path.open('rb') as f:
            self.assertEqual(self.lib.decl_read_fd(f.fileno(), c), 0)
        self.assertEqual(self.lib.decl_compile(c, b'qishui', t), 0)
        for row in table.qishui().templates:
            text = row.phrases[0].replace('{artist}', '周杰伦').replace('{song}', '晴天').replace('{query}', '晴天')
            seen = []
            for s in range(4):
                out = Result()
                self.assertEqual(self.lib.decl_match(t, s, b'qishui.sh', text.encode(), C.byref(out)), 0)
                self.assertEqual(out.kind, 2)
                v = Candidate()
                self.assertEqual(self.lib.decl_candidate(t, s, out.index, b'qishui.sh', C.byref(v)), 0)
                seen.append((v.line, [(x.name, x.value) for x in out.vars[:out.count]]))
                if s == 3:
                    source = self.lib.decl_ctl_row(t, out.index).decode()
                    self.assertEqual(parse_row(source).raw, dict((i, raw) for scope, i, _, raw in
                                     self.declaration.candidates if scope == 3)[v.line])
            self.assertEqual(seen, [seen[0]] * 4)

    def test_each_target_mutation_refused_by_complete_native_projection(self):
        for key in table.qishui_targets(table.qishui(), ctl=True):
            fields = list(self.declaration.fields)
            at = next(i for i, (k, v) in enumerate(fields) if k == key and '{artist}' in v)
            fields[at] = (key, fields[at][1].replace('我要听', '改动词', 1))
            with self.subTest(key=key), self.assertRaisesRegex(Invalid, 'declaration_native_refused'):
                self.owner.consume(replace(self.declaration, fields=tuple(fields)))

    def test_ctl_rhs_reorder_and_missing_last_alias_refused(self):
        fields = list(self.declaration.fields)
        indices = [i for i, (k, _) in enumerate(fields) if k == 'LX06-QISHUI-CTL']
        fields[indices[0]], fields[indices[1]] = fields[indices[1]], fields[indices[0]]
        with self.assertRaisesRegex(Invalid, 'declaration_native_refused'):
            self.owner.consume(replace(self.declaration, fields=tuple(fields)))
        fields = list(self.declaration.fields)
        k, raw = fields[indices[-1]]
        fields[indices[-1]] = (k, raw.replace('mode=0', 'mode=1'))
        with self.assertRaisesRegex(Invalid, 'declaration_native_refused'):
            self.owner.consume(replace(self.declaration, fields=tuple(fields)))
        with self.assertRaisesRegex(Invalid, 'declaration_native_refused'):
            self.owner.consume(replace(self.declaration, candidates=self.declaration.candidates[:-1]))

    def test_native_argument_scope_row_and_field_refusals_atomic(self):
        for scope, line, phrase, raw in ((-1, 0, 'x', None), (4, 0, 'x', None),
                                        (0, 99, 'x', None), (0, 0, 'x', 'x => op')):
            fields, candidates = self.native_arguments()
            candidates[0] = generator._Candidate(scope, line, phrase.encode(), None if raw is None else raw.encode())
            self.assertLess(self.raw_verify(fields, candidates)[0], 0)
        fields, candidates = self.native_arguments()
        fields[0].value = b'unknown'
        self.assertLess(self.raw_verify(fields, candidates)[0], 0)
        for app in (b'missing', b'QISHUI', b''):
            self.assertLess(self.raw_verify(app=app)[0], 0)
        self.assertLess(self.raw_verify(fd=-1)[0], 0)
        self.assertLess(self.raw_verify(candidates=(generator._Candidate * 0)())[0], 0)

    def test_native_reader_io_allocation_and_truncated_last_row_are_atomic(self):
        self.owner.lib.decl_test_fault.argtypes = [C.c_int]
        try:
            for mode in (3, 4, 8, 101, 102, 103):
                self.owner.lib.decl_test_fault(mode)
                self.assertLess(self.raw_verify()[0], 0)
        finally:
            self.owner.lib.decl_test_fault(0)
        prior = self.header_path.read_bytes()
        try:
            for raw in (prior[:-1], prior[:8192], prior + b'# LX06-BRIDGE: off\n'):
                self.header_path.write_bytes(raw)
                self.assertLess(self.raw_verify()[0], 0)
        finally:
            self.header_path.write_bytes(prior)

    def test_metadata_failure_not_masked_by_projection_success(self):
        for key, value in (('LX06-BRIDGE-PROTO', '9.0'), ('LX06-PHONE-HOST', 'fixture.invalid'),
                           ('LX06-PHONE-PORT', '443'), ('LX06-PHONE-TOKEN', 'synthetic-private'),
                           ('LX06-AUDIO-MODE', 'account-text'), ('LX06-EXIT-QISHUI', '')):
            fields = tuple((k, value if k == key else v) for k, v in self.declaration.fields)
            with self.subTest(key=key), self.assertRaises(Invalid) as error:
                self.owner.consume(replace(self.declaration, fields=fields))
            self.assertNotIn(value or 'unrelated', str(error.exception))

    def test_cli_explicit_revision_emits_deterministic_inert_lf_script(self):
        p = self.cli('--declare-ctl')
        self.assertEqual(p.returncode, 0, p.stderr.decode())
        self.assertEqual(p.stderr, b'')
        self.assertEqual(p.stdout, generator.render(self.owner, ctl=True).encode())
        self.assertNotIn(b'\r', p.stdout)
        self.assertIn(b'@@TOKEN@@', p.stdout)
        self.assertIn(b'LX06_TEST_FIXTURE_ONLY', p.stdout)
        executed = subprocess.run(['sh'], input=p.stdout, capture_output=True)
        self.assertEqual((executed.returncode, executed.stdout, executed.stderr), (2, b'', b''))
        self.assertEqual(self.cli('--declare-ctl').stdout, p.stdout)

    def test_cli_default_control_disabled_and_metadata_report_redacted(self):
        script = self.cli()
        self.assertEqual(script.returncode, 0, script.stderr.decode())
        self.assertNotIn(b'LX06-QISHUI-CTL', script.stdout)
        p = self.cli('--declare-ctl', '--declaration-report')
        self.assertEqual(p.returncode, 0, p.stderr.decode())
        report = json.loads(p.stdout)
        self.assertEqual(report, generator.render(self.owner, ctl=True, report_only=True))
        for value in ('@@TOKEN@@', '周杰伦', '我要听', 'LX06-PHONE-HOST', str(self.work)):
            self.assertNotIn(value, p.stdout.decode())

    def test_cli_missing_wrong_library_profile_and_legacy_capacity_preflight_refuse(self):
        for args in (('--declaration-library', '/missing/private.so'),
                     ('--profile', 'navigation'), ('--preflight-library', '/missing/private.so'),
                     ('--declaration-library', str(self.work / 'reader.so'))):
            p = self.cli(*args)
            self.assertEqual(p.returncode, 2)
            self.assertEqual(p.stdout, b'')
            self.assertNotIn(b'Traceback', p.stderr)
        p = subprocess.run([sys.executable, str(GEN / 'generate_draft.py'), '--fixture-only',
                            '--profile', 'qishui', '--template-revision', '11'], capture_output=True)
        self.assertEqual(p.returncode, 2)
        self.assertEqual(p.stdout, b'')

    def test_legacy_authority_gate_and_navigation_artifact_unchanged(self):
        self.assertEqual(legacy.AUTHORITY, 'e2cc3dbeb6a36b5228a4150fb8784999046f1d8a8c0ef5b30900e5fc3befbaab')
        with self.assertRaisesRegex(Invalid, 'authority_sha'):
            legacy.canonical()
        example = ROOT / 'kws/lx06-installer/scripts/examples/bridge/navigation.draft.sh'
        self.assertEqual(legacy.render_navigation().encode(), example.read_bytes())
        p = subprocess.run([sys.executable, str(GEN / 'generate_draft.py'), '--fixture-only',
                            '--profile', 'navigation', '--declare-ctl'], capture_output=True)
        self.assertEqual(p.returncode, 2)
        self.assertEqual(p.stdout, b'')

    def test_authority_drift_invalid_booleans_and_nul_never_emit(self):
        path = self.work / 'changed-plan.md'
        path.write_bytes(table.PLAN.read_bytes() + b'\n')
        with self.assertRaisesRegex(Invalid, 'authority_sha'):
            generator.qishui_declaration(plan=path)
        for options in ({'official': 1}, {'local': None}, {'ctl': 'yes'}):
            with self.assertRaises(Invalid):
                generator.qishui_declaration(**options)
        for value in ('synthetic\0private', '\ud800'):
            d = replace(self.declaration, fields=(('LX06-PHONE-TOKEN', value),))
            with self.assertRaisesRegex(Invalid, 'declaration_input'):
                self.owner.consume(d)

    def test_borrowed_descriptor_and_repeated_consumption_release_private_files(self):
        self.assertEqual(self.raw_verify()[0], 0)
        before = len(os.listdir('/proc/self/fd'))
        for _ in range(40):
            self.owner.consume(self.declaration)
            with self.assertRaises(Invalid):
                self.owner.consume(replace(self.declaration, candidates=()))
        self.assertEqual(len(os.listdir('/proc/self/fd')), before)

    def test_new_native_adapter_fixture_macro_required(self):
        for macro in ('LX06_SETTINGS_DRAFT_FIXTURE', 'LX06_REV11_DECLARATION_FIXTURE', 'LX06_REV11_TEMPLATE_FIXTURE'):
            flags = [v for v in self.flags if v != '-D' + macro]
            p = subprocess.run([*flags, '-I', str(self.work), '-c', str(self.work / 'generator-declaration.c'),
                                '-o', str(self.work / 'refused.o')], capture_output=True)
            self.assertNotEqual(p.returncode, 0)
            self.assertIn(b'fixture-only', p.stderr)

    def test_ordinary_and_sanitized_native_generated_object_runner(self):
        # Use the identical committed reader TU (fault mode defaults to zero)
        # as the SO and previous sanitizer runner, rather than a new build path.
        sources = [*self.sources, str(self.work / 'test-generator-declaration.c')]
        for name, extra in (('generator-run', ()),
                            ('generator-san', ('-O1', '-g', '-fsanitize=address,undefined',
                                               '-fno-omit-frame-pointer', '-fno-pie', '-no-pie'))):
            p = subprocess.run([*self.flags, *extra, *sources, '-o', str(self.work / name)], capture_output=True)
            self.assertEqual(p.returncode, 0, p.stderr.decode())
            p = subprocess.run([str(self.work / name), str(self.header_path)], capture_output=True,
                               env={**os.environ, 'ASAN_OPTIONS': 'detect_leaks=1:halt_on_error=1',
                                    'UBSAN_OPTIONS': 'halt_on_error=1'})
            self.assertEqual(p.returncode, 0, p.stderr.decode())
            self.assertEqual(p.stderr, b'')
            self.assertEqual(p.stdout, b'100 full generated-object checks, 500 atomic refusals, borrowed fd preserved\n')


if __name__ == '__main__':
    unittest.main()

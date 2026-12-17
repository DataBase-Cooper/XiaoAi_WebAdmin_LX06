"""Complete upload bytes -> original normalization -> single cfg parser loop."""
import ctypes as C
import hashlib
import importlib.util
import os
import subprocess
import unittest

import test_generator_rev11_draft as generated
from test_declaration_reader_draft import ROOT, DRAFT, Result
import generate_rev11_draft as generator
import template_table_draft as table


class UploadDeclaration(unittest.TestCase):
    run_patch = classmethod(generated.GeneratedDeclarations.run_patch.__func__)
    build = classmethod(generated.GeneratedDeclarations.build.__func__)

    @classmethod
    def setUpClass(cls):
        generated.GeneratedDeclarations.setUpClass.__func__(cls)
        cls.run_patch(DRAFT / 'rev11-upload-parser.patch')
        cls.flags.append('-DLX06_REV11_UPLOAD_FIXTURE')
        spec = importlib.util.spec_from_file_location('normalize_extract', DRAFT / 'extract-upload-normalize.py')
        cls.extractor = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cls.extractor)
        cls.web = ROOT / 'kws/lx06-installer/hooks/webd/webd.c'
        cls.normalizer_sha = cls.extractor.extract(cls.web, cls.work / 'upload-normalize.inc')
        for name in ('upload-declaration.h', 'upload-declaration.c', 'test-upload-declaration.c'):
            (cls.work / name).write_bytes((DRAFT / name).read_bytes())
        cls.sources.append(str(cls.work / 'test-upload-declaration.c'))
        cls.build('upload.so', ['-shared', '-fPIC', '-Wl,-z,defs'])
        cls.upload = C.CDLL(str(cls.work / 'upload.so'))
        lib = cls.upload
        lib.upload_test_size.restype = C.c_size_t
        for name in ('upload_test_extent', 'upload_test_normalized'):
            getattr(lib, name).argtypes = [C.c_void_p]
            getattr(lib, name).restype = C.c_size_t
        for name in ('upload_test_config', 'upload_test_table'):
            getattr(lib, name).argtypes = [C.c_void_p]
            getattr(lib, name).restype = C.c_void_p
        lib.upload_test_owned.argtypes = [C.c_void_p]
        lib.upload_decl_parse.argtypes = [C.c_void_p, C.c_size_t, C.c_char_p, C.c_void_p]
        lib.cfg_parse_script.argtypes = [C.c_void_p, C.c_size_t, C.c_void_p, C.POINTER(C.c_size_t)]
        lib.cfg_parse.argtypes = [C.c_void_p, C.c_size_t, C.c_void_p]
        lib.cfg_value.argtypes = [C.c_void_p, C.c_char_p]
        lib.cfg_value.restype = C.c_char_p
        lib.decl_ctl_row.argtypes = [C.c_void_p, C.c_size_t]
        lib.decl_ctl_row.restype = C.c_char_p
        lib.decl_match.argtypes = [C.c_void_p, C.c_int, C.c_char_p, C.c_char_p, C.POINTER(Result)]
        lib.decl_test_count.argtypes = [C.c_void_p, C.c_int]
        lib.decl_test_count.restype = C.c_size_t
        lib.decl_compile.argtypes = [C.c_void_p, C.c_char_p, C.c_void_p]
        lib.decl_test_override.argtypes = [C.c_void_p, C.c_char_p, C.c_char_p, C.c_void_p]
        cls.script = generator.render(cls.owner, ctl=True).encode()
        cls.script_path = cls.work / 'generated.sh'
        cls.script_path.write_bytes(cls.script)

    def setUp(self):
        self.upload.upload_test_fault(0)
        self.upload.decl_test_fault(0)

    def parse(self, raw=None, app=b'qishui'):
        raw = self.script if raw is None else raw
        out = C.create_string_buffer(self.upload.upload_test_size())
        C.memset(out, 0x5a, C.sizeof(out))
        prior = bytes(out)
        data = C.create_string_buffer(raw)
        rc = self.upload.upload_decl_parse(data, len(raw), app, out)
        self.assertEqual(data.raw[:len(raw)], raw)
        if rc:
            self.assertEqual(bytes(out), prior)
        else:
            self.assertTrue(self.upload.upload_test_owned(out))
        return rc, out

    def cfg(self, out):
        return self.upload.upload_test_config(out)

    def bank(self, out):
        return self.upload.upload_test_table(out)

    def test_full_generated_script_enters_one_object_with_complete_four_scopes(self):
        rc, out = self.parse()
        self.assertEqual(rc, 0)
        self.assertEqual([self.upload.decl_test_count(self.bank(out), s) for s in range(4)], [280,280,224,292])
        self.assertEqual(self.upload.upload_test_extent(out), self.script.index(b'exit 2'))
        self.assertEqual(self.upload.upload_test_normalized(out), len(self.script))
        for key, value in self.declaration.fields:
            if key != 'LX06-QISHUI-CTL':
                self.assertEqual(self.upload.cfg_value(self.cfg(out), key.encode()), value.encode())

    def test_all_templates_and_original_ctl_rows_survive_input_lifetime(self):
        rc, out = self.parse()
        self.assertEqual(rc, 0)
        for source in table.qishui().templates:
            text = source.phrases[0].replace('{artist}', '周杰伦').replace('{song}', '晴天').replace('{query}', '晴天')
            captures = []
            for scope in range(4):
                r = Result()
                self.assertEqual(self.upload.decl_match(self.bank(out), scope, b'fixture.sh', text.encode(), C.byref(r)), 0)
                self.assertEqual(r.kind, 2)
                captures.append([(v.name, v.value) for v in r.vars[:r.count]])
                if scope == 3:
                    self.assertEqual(self.upload.decl_ctl_row(self.bank(out), r.index).decode(),
                                     self.declaration.candidates[280+280+224+r.index][3])
            self.assertTrue(all(c == captures[0] for c in captures))
        for text in table.qishui().connections:
            for scope in (0, 1, 3):
                r = Result()
                self.assertEqual(self.upload.decl_match(self.bank(out), scope, b'fixture.sh', text.encode(), C.byref(r)), 0)
                self.assertEqual(r.kind, 1)

    def test_original_cr_stripping_matches_lf_even_inside_comment_values(self):
        rc, lf = self.parse()
        self.assertEqual(rc, 0)
        for raw in (self.script.replace(b'\n', b'\r\n'), self.script.replace(b'qishui', b'qi\rshui')):
            rc, normalized = self.parse(raw)
            self.assertEqual(rc, 0)
            self.assertEqual(C.string_at(self.cfg(lf), self.lib.decl_test_cfg_size()),
                             C.string_at(self.cfg(normalized), self.lib.decl_test_cfg_size()))
            self.assertEqual(self.upload.upload_test_normalized(normalized), len(self.script))

    def test_body_is_opaque_and_cannot_add_change_or_repair_declarations(self):
        header = self.declaration.header().encode()
        for body in (b'exit 2\n# LX06-QISHUI-CTL: bad => bad\n',
                     b'x' + b'\xff\0' * (1024*1024), b'exit 2'):
            rc, out = self.parse(header + body)
            self.assertEqual(rc, 0)
            self.assertEqual(self.upload.upload_test_extent(out), len(header))
            self.assertEqual(self.upload.decl_test_count(self.bank(out), 3), 292)
        self.assertLess(self.parse(b'exit 2\n' + header)[0], 0)
        self.assertLess(self.parse(header.replace(b'# LX06-PHONE-APPS: qishui\n', b'') + b'exit 2\n# LX06-PHONE-APPS: qishui\n')[0], 0)

    def test_declaration_budget_exact_boundary_and_oversize_header_refuse(self):
        header = self.declaration.header().encode()
        padding = b'#' + b' ' * (65536-len(header)-2) + b'\n'
        for body in (b'', b'exit 2\n', b'x'+b'z'*70000):
            rc, out = self.parse(header + padding + body)
            self.assertEqual(rc, 0)
            self.assertEqual(self.upload.upload_test_extent(out), 65536)
        for raw in (header+padding+b'\nexit 2\n', header+b'#'+b'x'*65536,
                    b'#'+b'x'*65537, b' '*65537):
            self.assertEqual(self.parse(raw)[0], -2)

    def test_cut_known_unknown_and_blank_header_lines_refuse_atomically(self):
        header = self.declaration.header().encode()
        for raw in (header[:-1], header[:8192], header+b'# unknown', header+b'  ',
                    header+b'# LX06-QISHUI-CTL: bad => op'):
            self.assertLess(self.parse(raw)[0], 0)
        self.assertEqual(self.parse(header)[0], 0)

    def test_utf8_nul_and_invalid_metadata_before_body_refuse(self):
        header = self.declaration.header().encode()
        for raw in (b'# \xff\n'+header, header+b'#\0\nexit 2\n',
                    header.replace(b'2.0', b'9.0', 1),
                    header+b'# LX06-QISHUI-CTL: bad => flow:no\nexit 2\n'):
            self.assertLess(self.parse(raw)[0], 0)

    def test_empty_elf_wrong_app_and_invalid_inputs_do_not_become_declarations(self):
        for raw in (b'', b'\x7fELF'+self.script, b'\x7fELF', b'\0', b'\xff'):
            self.assertLess(self.parse(raw)[0], 0)
        for app in (b'absent', b'QISHUI', b'', None):
            self.assertLess(self.parse(app=app)[0], 0)
        out = C.create_string_buffer(self.upload.upload_test_size())
        self.assertLess(self.upload.upload_decl_parse(None, 1, b'qishui', out), 0)
        self.assertLess(self.upload.upload_decl_parse(self.script, len(self.script), b'qishui', None), 0)

    def test_entry_disable_and_ctl_opt_in_preserve_empty_values(self):
        for official, local, ctl in ((False, True, False), (True, False, True), (False, False, False)):
            script = generator.render(self.owner, official=official, local=local, ctl=ctl).encode()
            rc, out = self.parse(script)
            self.assertEqual(rc, 0)
            self.assertEqual([self.upload.decl_test_count(self.bank(out), s) for s in range(4)],
                             [280*official,280*local,224,292*ctl])

    def test_generic_nonmusic_app_and_historical_official_equals_use_same_parser(self):
        raw = ('#!/bin/sh\n# LX06-PHONE-APPS: navigation\n'
               '# 小爱通道唤醒词 = 导航到{query}\n'
               '# LX06-LOCAL-CHANNEL: 导航到{query}\n'
               '# LX06-NAVIGATION-CTL: 导航到{query} => navigate query={query}\n'
               '# LX06-EXIT-NAVIGATION: 退出\nexit 2\n').encode()
        rc, out = self.parse(raw, app=b'navigation')
        self.assertEqual(rc, 0)
        self.assertEqual([self.upload.decl_test_count(self.bank(out), s) for s in range(4)], [1,1,0,1])
        for scope in (0,1,3):
            result = Result()
            self.assertEqual(self.upload.decl_match(self.bank(out), scope, b'fixture.sh',
                             '导航到人民广场'.encode(), C.byref(result)), 0)
            self.assertEqual(result.kind, 2)
            self.assertEqual([(v.name, v.value.decode()) for v in result.vars[:result.count]],
                             [(b'query', '人民广场')])

    def test_same_object_small_user_override_and_restore_complete_defaults(self):
        rc, out = self.parse()
        self.assertEqual(rc, 0)
        effective = C.create_string_buffer(self.lib.decl_test_cfg_size())
        bank = C.create_string_buffer(self.lib.decl_test_table_size())
        rule = '下一首 => control cmd=next'.encode()
        self.assertEqual(self.upload.decl_test_override(self.cfg(out), b'LX06-QISHUI-CTL', rule, effective), 0)
        self.assertEqual(self.upload.decl_compile(effective, b'qishui', bank), 0)
        self.assertEqual(self.upload.decl_test_count(bank, 3), 1)
        self.assertEqual(self.upload.decl_ctl_row(bank, 0), rule)
        self.assertEqual(self.upload.decl_test_count(self.bank(out), 3), 292)
        self.assertEqual(self.upload.decl_compile(self.cfg(out), b'qishui', bank), 0)
        self.assertEqual(self.upload.decl_test_count(bank, 3), 292)

    def test_legacy_header_only_parser_still_matches_original_cfg_for_matrix(self):
        header = self.declaration.header().encode()
        for raw in (header, header[:-1], header[:8192], header+b'\xff',
                    header+b'exit 2\n# ignored\n', b'# unknown', b'', b'#'+b'x'*65537):
            before = C.create_string_buffer(self.lib.decl_test_cfg_size())
            after = C.create_string_buffer(self.lib.decl_test_cfg_size())
            a = self.lib.cfg_parse(raw, len(raw), before)
            b = self.upload.cfg_parse(raw, len(raw), after)
            self.assertEqual(a, b)
            self.assertEqual(bytes(before), bytes(after))

    def test_cfg_and_extent_both_atomic_on_failure(self):
        cfg = C.create_string_buffer(b'Z'*self.lib.decl_test_cfg_size(), self.lib.decl_test_cfg_size())
        saved = bytes(cfg)
        extent = C.c_size_t(987654)
        raw = self.declaration.header().encode()[:-1]
        self.assertLess(self.upload.cfg_parse_script(raw, len(raw), cfg, C.byref(extent)), 0)
        self.assertEqual(bytes(cfg), saved)
        self.assertEqual(extent.value, 987654)
        self.assertLess(self.upload.cfg_parse_script(raw, len(raw), cfg, None), 0)
        self.assertEqual(bytes(cfg), saved)

    def test_normalizer_extraction_drift_and_destination_guards(self):
        bad = self.work / 'changed-webd.c'
        bad.write_bytes(self.web.read_bytes()+b'\n')
        with self.assertRaises(ValueError):
            self.extractor.extract(bad, self.work / 'bad.inc')
        for path in (self.work / 'upload-normalize.inc', ROOT / 'overwrite.inc'):
            with self.assertRaises(ValueError):
                self.extractor.extract(self.web, path)
        self.assertEqual(len(self.normalizer_sha), 64)

    def test_allocation_and_projection_refusals_preserve_output_and_fd_count(self):
        before = len(os.listdir('/proc/self/fd'))
        for _ in range(20):
            self.assertEqual(self.parse()[0], 0)
            for mode in (1, 2):
                self.upload.upload_test_fault(mode)
                self.assertEqual(self.parse()[0], -2)
            self.upload.upload_test_fault(0)
            self.upload.decl_test_fault(103)
            self.assertEqual(self.parse()[0], -2)
            self.upload.decl_test_fault(0)
        self.assertEqual(len(os.listdir('/proc/self/fd')), before)

    def test_fixture_macros_all_required(self):
        for macro in ('LX06_SETTINGS_DRAFT_FIXTURE', 'LX06_REV11_DECLARATION_FIXTURE',
                      'LX06_REV11_TEMPLATE_FIXTURE', 'LX06_REV11_UPLOAD_FIXTURE'):
            flags = [v for v in self.flags if v != '-D'+macro]
            p = subprocess.run([*flags, '-I', str(self.work), '-c', str(self.work/'upload-declaration.c'),
                                '-o', str(self.work/'refused.o')], capture_output=True)
            self.assertNotEqual(p.returncode, 0)
            self.assertIn(b'fixture-only', p.stderr)

    def test_native_resource_runner_ordinary_and_sanitized(self):
        for name, extra in (('upload-run', ()), ('upload-san', ('-O1', '-g', '-fsanitize=address,undefined',
                                        '-fno-omit-frame-pointer', '-fno-pie', '-no-pie'))):
            self.build(name, [*extra, '-DUPLOAD_DECL_RUNNER'])
            p = subprocess.run([str(self.work/name), str(self.script_path)], capture_output=True,
                               env={**os.environ, 'ASAN_OPTIONS':'detect_leaks=1:halt_on_error=1',
                                    'UBSAN_OPTIONS':'halt_on_error=1'})
            self.assertEqual(p.returncode, 0, p.stderr.decode())
            self.assertEqual(p.stderr, b'')
            self.assertEqual(p.stdout, b'50 full uploads, 250 complete-domain matches, 200 atomic refusals\n')


if __name__ == '__main__':
    unittest.main()

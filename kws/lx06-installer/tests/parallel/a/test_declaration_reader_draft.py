"""Actual unique native parser -> interned full scopes -> original matcher."""
from copy import deepcopy
import ctypes as C
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[5]
GEN = ROOT / 'kws/lx06-installer/scripts/bridge-generator'
DRAFT = ROOT / 'docs/plan/parallel-evidence/a/settings-draft'
sys.path.insert(0, str(GEN))
import template_table_draft as table
from settings_draft import parse_row, bind_params


class Candidate(C.Structure):
    _fields_ = [('script', C.c_char_p), ('line', C.c_int), ('phrase', C.c_void_p)]


class Variable(C.Structure):
    _fields_ = [('name', C.c_char * 17), ('value', C.c_char * 257)]


class Result(C.Structure):
    _fields_ = [('kind', C.c_int), ('index', C.c_int), ('fixed', C.c_int),
               ('count', C.c_int), ('vars', Variable * 4), ('prompt', C.c_char * 96)]


class DeclarationReader(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory(prefix='lane-a-declaration-')
        cls.addClassCleanup(cls.tmp.cleanup)
        cls.work = Path(cls.tmp.name)
        pins = {
            'ctl-config.h': '98fdee8ea20dfbbcec0545d51722411113fdec3a6d32357d571c1163540b3d4d',
            'ctl-config.c': '68f5831b7d01da7110b0a5c812ad2b29c70650afbd6f2353dd9b54a1f5169dab',
        }
        for name, sha in pins.items():
            raw = (DRAFT / name).read_bytes()
            if hashlib.sha256(raw).hexdigest() != sha:
                raise AssertionError('unique cfg input changed')
            (cls.work / name).write_bytes(raw)
        matcher = ROOT / 'kws/lx06-installer/hooks/xiaoai'
        for name, sha in {
            'template-matcher.c': '25e847b354bd7c806e39fb66c4b7de00fe5e315b9181507a9e789d9bbf0c059b',
            'template-matcher.h': 'fb2ecb57e1f36b9123fdbdcab2daf9f016fda845aec6ddb604a16d286b7ec3b1',
        }.items():
            raw = (matcher / name).read_bytes()
            if hashlib.sha256(raw).hexdigest() != sha:
                raise AssertionError('unique matcher input changed')
            (cls.work / name).write_bytes(raw)
        wt1_inputs = json.loads((DRAFT.parent / 'wt1-draft/inputs.json').read_text())
        for path, sha in wt1_inputs['source_refs'].items():
            raw = (ROOT / path).read_bytes()
            if hashlib.sha256(raw).hexdigest() != sha:
                raise AssertionError('WT1 owner input changed')
            (cls.work / Path(path).name).write_bytes(raw)
        cls.run_patch(DRAFT.parent / 'wt1-draft/matcher-listen.patch')
        cls.run_patch(DRAFT / 'rev11-matcher-capacity.patch')
        cls.run_patch(DRAFT / 'rev11-declaration-capacity.patch')
        for name in ('declaration-reader.h', 'declaration-reader.c', 'ctl-list-approval.h',
                     'test-declaration-reader.c'):
            (cls.work / name).write_bytes((DRAFT / name).read_bytes())
        cls.flags = ['gcc', '-std=c11', '-O2', '-Wall', '-Wextra', '-Werror',
                     '-DLX06_SETTINGS_DRAFT_FIXTURE', '-DLX06_REV11_DECLARATION_FIXTURE',
                     '-DLX06_REV11_TEMPLATE_FIXTURE']
        cls.sources = [str(cls.work / n) for n in ('ctl-config.c', 'test-declaration-reader.c')]
        cls.build('reader.so', ['-shared', '-fPIC'])
        lib = cls.lib = C.CDLL(str(cls.work / 'reader.so'))
        lib.decl_test_cfg_size.restype = lib.decl_test_table_size.restype = C.c_size_t
        lib.decl_test_count.argtypes = [C.c_void_p, C.c_int]
        lib.decl_test_count.restype = lib.decl_test_used.restype = C.c_size_t
        lib.decl_test_used.argtypes = [C.c_void_p]
        lib.decl_read_fd.argtypes = [C.c_int, C.c_void_p]
        lib.cfg_parse.argtypes = [C.c_char_p, C.c_size_t, C.c_void_p]
        lib.cfg_value.argtypes = [C.c_void_p, C.c_char_p]
        lib.cfg_value.restype = C.c_char_p
        lib.cfg_ctl_row.argtypes = [C.c_void_p, C.c_char_p, C.c_size_t]
        lib.cfg_ctl_row.restype = C.c_char_p
        lib.decl_compile.argtypes = [C.c_void_p, C.c_char_p, C.c_void_p]
        lib.decl_ctl_row.argtypes = [C.c_void_p, C.c_size_t]
        lib.decl_ctl_row.restype = C.c_char_p
        lib.decl_candidate.argtypes = [C.c_void_p, C.c_int, C.c_size_t, C.c_char_p, C.POINTER(Candidate)]
        lib.decl_match.argtypes = [C.c_void_p, C.c_int, C.c_char_p, C.c_char_p, C.POINTER(Result)]
        lib.decl_test_override.argtypes = [C.c_void_p, C.c_char_p, C.c_char_p, C.c_void_p]
        lib.lx06_template_match.argtypes = [C.c_char_p, C.POINTER(Candidate), C.c_int, C.POINTER(Result)]
        cls.master = table.qishui()
        cls.values = table.qishui_targets(cls.master, ctl=True)
        cls.header = ('# LX06-PHONE-APPS: qishui\n' + table.legacy_header(cls.values)).encode()

    @classmethod
    def run_patch(cls, path):
        p = subprocess.run(['patch', '--batch', '--fuzz=0', '-p1', '-i', str(path)],
                           cwd=cls.work, capture_output=True)
        if p.returncode:
            raise AssertionError(p.stdout.decode() + p.stderr.decode())

    @classmethod
    def build(cls, name, extra=()):
        p = subprocess.run([*cls.flags, *extra, *cls.sources, '-o', str(cls.work / name)], capture_output=True)
        if p.returncode:
            raise AssertionError(p.stderr.decode())

    def setUp(self):
        self.lib.decl_test_fault(0)

    def cfg(self):
        return C.create_string_buffer(b'Z' * self.lib.decl_test_cfg_size(), self.lib.decl_test_cfg_size())

    def bank(self):
        return C.create_string_buffer(b'Y' * self.lib.decl_test_table_size(), self.lib.decl_test_table_size())

    def read(self, raw=None, fault=0, out=None):
        raw = self.header if raw is None else raw
        out = self.cfg() if out is None else out
        with tempfile.TemporaryFile(dir=self.work) as f:
            f.write(raw); f.flush(); f.seek(7)
            self.lib.decl_test_fault(fault)
            rc = self.lib.decl_read_fd(f.fileno(), out)
            self.assertEqual(f.tell(), 7)
        self.lib.decl_test_fault(0)
        return rc, out

    def compile(self, raw=None):
        rc, c = self.read(raw)
        self.assertEqual(rc, 0)
        t = self.bank()
        self.assertEqual(self.lib.decl_compile(c, b'qishui', t), 0)
        return c, t

    def candidates(self, t, s):
        values = []
        for i in range(self.lib.decl_test_count(t, s)):
            v = Candidate()
            self.assertEqual(self.lib.decl_candidate(t, s, i, b'qishui.sh', C.byref(v)), 0)
            values.append((v.line, C.string_at(v.phrase).decode(), v.phrase))
        return values

    def match(self, t, s, text):
        r = Result()
        self.assertEqual(self.lib.decl_match(t, s, b'qishui.sh', text.encode(), C.byref(r)), 0)
        return r, {v.name.decode(): v.value.decode() for v in r.vars[:r.count]}

    def test_complete_header_single_cfg_all_four_sequences_and_interning(self):
        original = deepcopy(self.values)
        c, t = self.compile()
        sequences = [self.candidates(t, i) for i in range(4)]
        self.assertEqual([len(s) for s in sequences], [280, 280, 224, 292])
        self.assertEqual([v[1] for v in sequences[0]], self.values['小爱通道唤醒词'].split(','))
        self.assertEqual([v[1] for v in sequences[1]], self.values['LX06-LOCAL-CHANNEL'].split('|'))
        self.assertEqual([v[1] for v in sequences[2]], self.values['LX06-QISHUI-PLAY-TPL'].split('|'))
        controls = [(i, p) for i, raw in enumerate(self.values['LX06-QISHUI-CTL']) for p in parse_row(raw).phrases]
        self.assertEqual([(v[0], v[1]) for v in sequences[3]], controls)
        pointers = {}
        for s in sequences:
            for _, phrase, pointer in s:
                self.assertEqual(pointers.setdefault(phrase, pointer), pointer)
        unique_bytes = sum(len(p.encode())+1 for p in pointers)
        self.assertEqual(self.lib.decl_test_used(t), unique_bytes)
        self.assertLess(unique_bytes, 8000)
        self.assertEqual(self.lib.cfg_value(c, b'LX06-QISHUI-PLAY-TPL').decode(), self.values['LX06-QISHUI-PLAY-TPL'])
        self.assertEqual(original, self.values)

    def test_all_templates_real_reader_cfg_and_matcher_bind_original_row(self):
        c, t = self.compile()
        for source in self.master.templates:
            text = source.phrases[0].replace('{artist}', '周杰伦').replace('{song}', '晴天').replace('{query}', '晴天')
            seen = []
            for s in range(4):
                r, captures = self.match(t, s, text)
                self.assertEqual(r.kind, 2)
                v = Candidate(); self.assertEqual(self.lib.decl_candidate(t, s, r.index, b'qishui.sh', C.byref(v)), 0)
                seen.append((r.kind, v.line, captures))
                if s==3:
                    raw = self.lib.cfg_ctl_row(c, b'qishui', v.line).decode()
                    self.assertEqual(self.lib.decl_ctl_row(t, r.index).decode(), raw)
                    expected = parse_row(self.values['LX06-QISHUI-CTL'][v.line])
                    self.assertEqual(parse_row(raw), expected)
                    declarations = {key: {'type': 'string', 'max': 64} for key, _ in expected.args}
                    self.assertEqual(bind_params(expected, captures, declarations), captures)
            self.assertEqual(seen, [seen[0]] * 4)

    def test_all_exact_connections_and_controls_after_full_templates(self):
        c, t = self.compile()
        for text in self.master.connections:
            for s in (0, 1, 3):
                r, captures = self.match(t, s, text)
                self.assertEqual((r.kind, captures), (1, {}))
                if s==3:
                    line = self.candidates(t, s)[r.index][0]
                    row = parse_row(self.lib.cfg_ctl_row(c, b'qishui', line).decode())
                    self.assertEqual((row.op, bind_params(row, captures, {'op': {'type': 'string'}})),
                                     ('control', {'op': 'resume'}))
        for row in self.master.controls:
            for text in row.phrases:
                r, captures = self.match(t, 3, text)
                v = Candidate(); self.lib.decl_candidate(t, 3, r.index, b'qishui.sh', C.byref(v))
                self.assertEqual((r.kind, parse_row(self.lib.cfg_ctl_row(c, b'qishui', v.line).decode())), (1, row))

    def test_reader_short_reads_eintr_and_crlf_same_values(self):
        for raw, fault in ((self.header, 1), (self.header, 2), (self.header.replace(b'\n', b'\r\n'), 0)):
            rc, c = self.read(raw, fault)
            self.assertEqual(rc, 0)
            self.assertEqual(self.lib.cfg_value(c, '小爱通道唤醒词'.encode()).decode(), self.values['小爱通道唤醒词'])

    def test_reader_errors_metadata_changes_allocations_keep_previous_cfg(self):
        rc, c = self.read(); self.assertEqual(rc, 0)
        prior = bytes(c)
        for mode in (3, 4, 5, 6, 7, 8, 9, 101, 102):
            with self.subTest(mode=mode):
                rc, same = self.read(fault=mode, out=c)
                self.assertLess(rc, 0)
                self.assertEqual(bytes(same), prior)

    def test_size_utf8_nul_and_final_cut_refusals_are_atomic(self):
        for raw in (b'#' * 65537, self.header + b'\0', self.header + b'\xff',
                    self.header.rstrip(b'\n'), self.header + b'# LX06-LOCAL-CHANNEL: \xe7\x82'):
            with self.subTest(length=len(raw)):
                c = self.cfg(); prior = bytes(c)
                rc, c = self.read(raw, out=c)
                self.assertLess(rc, 0)
                self.assertEqual(bytes(c), prior)
        raw = b'#' + b'x' * 65534 + b'\n'
        self.assertEqual(len(raw), 65536)
        self.assertEqual(self.read(raw)[0], 0)

    def test_non_regular_closed_fd_and_null_output_refuse_without_io(self):
        c = self.cfg(); prior = bytes(c)
        self.assertLess(self.lib.decl_read_fd(-1, c), 0)
        self.assertLess(self.lib.decl_read_fd(-1, None), 0)
        read, write = os.pipe()
        try:
            self.assertLess(self.lib.decl_read_fd(read, c), 0)
        finally:
            os.close(read); os.close(write)
        fd = os.open(self.work, os.O_RDONLY | os.O_DIRECTORY)
        try:
            self.assertLess(self.lib.decl_read_fd(fd, c), 0)
        finally:
            os.close(fd)
        self.assertEqual(bytes(c), prior)

    def test_first_executable_line_stops_declarations_and_legacy_equal_spelling(self):
        before = b'# LX06-PHONE-APPS: qishui\n'
        c, t = self.compile(before + b'exit 2\n' + table.legacy_header(self.values).encode())
        self.assertEqual([self.lib.decl_test_count(t, s) for s in range(4)], [0]*4)
        legacy = self.header.replace('# 小爱通道唤醒词: '.encode(), '# 小爱通道唤醒词='.encode())
        _, t = self.compile(legacy)
        self.assertEqual(self.lib.decl_test_count(t, 0), 280)

    def test_disabled_scopes_and_absent_ctl_do_not_acquire_defaults(self):
        for options, counts in ((dict(official=False), [0, 280, 224, 292]),
                                (dict(local=False), [280, 0, 224, 292]),
                                (dict(ctl=False), [280, 280, 224, 0])):
            opts = dict(ctl=True); opts.update(options)
            values = table.qishui_targets(self.master, **opts)
            _, t = self.compile(('# LX06-PHONE-APPS: qishui\n' + table.legacy_header(values)).encode())
            self.assertEqual([self.lib.decl_test_count(t, s) for s in range(4)], counts)

    def test_overrides_keep_old_user_values_restore_full_defaults_and_refuse_oversize(self):
        c, _ = self.compile()
        out = self.cfg()
        self.assertEqual(self.lib.decl_test_override(c, b'LX06-QISHUI-CTL', '暂停 => control op=pause'.encode(), out), 0)
        t = self.bank(); self.assertEqual(self.lib.decl_compile(out, b'qishui', t), 0)
        self.assertEqual(self.lib.decl_test_count(t, 3), 1)
        prior = bytes(out)
        joined = '\n'.join(self.values['LX06-QISHUI-CTL']).encode()
        self.assertGreater(len(joined), 8192)
        self.assertLess(self.lib.decl_test_override(c, b'LX06-QISHUI-CTL', joined, out), 0)
        self.assertEqual(bytes(out), prior)
        # Explicit restore is the original effective owner with no override.
        self.lib.cfg_effective.argtypes = [C.c_void_p, C.c_void_p, C.c_size_t, C.c_void_p]
        self.assertEqual(self.lib.cfg_effective(c, None, 0, out), 0)
        self.assertEqual(self.lib.decl_compile(out, b'qishui', t), 0)
        self.assertEqual(self.lib.decl_test_count(t, 3), 292)

    def test_parser_and_compile_capacity_never_publish_partial_bank(self):
        # 1024 channel aliases accepted, 1025 rejected by projection, not truncated.
        for count in (1024, 1025):
            raw = ('# LX06-PHONE-APPS: qishui\n# LX06-LOCAL-CHANNEL: ' + '|'.join(['甲']*count) + '\n').encode()
            rc, c = self.read(raw); self.assertEqual(rc, 0)
            t = self.bank(); prior = bytes(t)
            rc = self.lib.decl_compile(c, b'qishui', t)
            if count==1024:
                self.assertEqual((rc, self.lib.decl_test_count(t, 1)), (0, 1024))
            else:
                self.assertLess(rc, 0); self.assertEqual(bytes(t), prior)
        # Original entry and CTL candidate ceilings are enforced atomically.
        for count in (512, 513):
            raw = ('# LX06-PHONE-APPS: qishui\n' + '# LX06-QISHUI-CTL: 甲 => control op=pause\n'*(count-1)).encode()
            c = self.cfg(); prior = bytes(c); rc, c = self.read(raw, out=c)
            if count==512: self.assertEqual(rc, 0)
            else: self.assertLess(rc, 0); self.assertEqual(bytes(c), prior)
        raw = ('# LX06-PHONE-APPS: qishui\n# LX06-QISHUI-CTL: ' + '|'.join('甲'+str(i) for i in range(1025)) + ' => control op=pause\n').encode()
        self.assertLess(self.read(raw)[0], 0)

    def test_projection_invalid_phrase_conflicting_scalars_and_bad_last_row_refuse(self):
        bad = [self.header + b'# LX06-QISHUI-CTL: broken\n',
               self.header + b'# LX06-LOCAL-CHANNEL: other\n',
               self.header + b'# LX06-PHONE-APPS: other\n']
        for raw in bad:
            c = self.cfg(); prior = bytes(c)
            rc, c = self.read(raw, out=c)
            self.assertLess(rc, 0); self.assertEqual(bytes(c), prior)
        for value in ('甲||乙', '甲|', '{bad', '甲'*54):
            rc, c = self.read(('# LX06-PHONE-APPS: qishui\n# LX06-LOCAL-CHANNEL: '+value+'\n').encode())
            self.assertEqual(rc, 0)
            t = self.bank(); prior = bytes(t)
            self.assertLess(self.lib.decl_compile(c, b'qishui', t), 0)
            self.assertEqual(bytes(t), prior)

    def test_intern_arena_overflow_keeps_previous_complete_projection(self):
        _, t = self.compile(); prior = bytes(t)
        phrases = ['甲'*40 + str(i) for i in range(300)]
        self.assertGreater(sum(len(p.encode())+1 for p in phrases), 32768)
        raw = ('# LX06-PHONE-APPS: qishui\n# LX06-LOCAL-CHANNEL: '+ '|'.join(phrases)+'\n').encode()
        rc, c = self.read(raw); self.assertEqual(rc, 0)
        self.assertLess(self.lib.decl_compile(c, b'qishui', t), 0)
        self.assertEqual(bytes(t), prior)

    def test_scope_access_errors_alloc_failure_and_unknown_app_preserve_outputs(self):
        c, t = self.compile(); prior = bytes(t)
        for app in (b'absent', None):
            self.assertLess(self.lib.decl_compile(c, app, t), 0)
            self.assertEqual(bytes(t), prior)
        self.lib.decl_test_fault(103)
        self.assertLess(self.lib.decl_compile(c, b'qishui', t), 0)
        self.assertEqual(bytes(t), prior)
        self.lib.decl_test_fault(0)
        v = Candidate(b'original.sh', 92, None); saved = bytes(v)
        for scope, index in ((-1, 0), (4, 0), (0, 280), (3, 292)):
            self.assertLess(self.lib.decl_candidate(t, scope, index, b'qishui.sh', C.byref(v)), 0)
            self.assertEqual(bytes(v), saved)
        self.assertIsNone(self.lib.decl_ctl_row(t, 292))
        self.assertIsNone(self.lib.decl_ctl_row(None, 0))
        r = Result(); C.memset(C.byref(r), 90, C.sizeof(r)); saved = bytes(r)
        for scope, text in ((-1, b'x'), (4, b'x'), (0, None)):
            self.assertLess(self.lib.decl_match(t, scope, b'qishui.sh', text, C.byref(r)), 0)
            self.assertEqual(bytes(r), saved)

    def test_six_revision11_sentences_and_cross_script_conflict_use_same_matcher(self):
        _, t = self.compile()
        sentences = {
            '来一首周杰伦的晴天': {'artist': '周杰伦', 'song': '晴天'},
            '我还想听晴天': {'query': '晴天'},
            '播放周杰伦的歌': {'artist': '周杰伦'},
            '帮我播放一下晴天': {'query': '晴天'},
            '给我听周杰伦的歌曲': {'artist': '周杰伦'},
            '听一下晴天那首歌': {'query': '晴天'},
        }
        for text, expected in sentences.items():
            for s in range(4):
                r, values = self.match(t, s, text)
                self.assertEqual((r.kind, values), (2, expected))
        for text, kind in (('不要播放晴天', 0), ('请问你会播放晴天吗', 0), ('我要听', 4), ('点播', 4)):
            for s in range(4):
                self.assertEqual(self.match(t, s, text)[0].kind, kind)
        all_candidates = []
        for script in (b'qishui.sh', b'other.sh'):
            for i in range(280):
                v = Candidate()
                self.assertEqual(self.lib.decl_candidate(t, 0, i, script, C.byref(v)), 0)
                all_candidates.append(v)
        array = (Candidate * 560)(*all_candidates)
        r = Result()
        for text, kind in (('我想听晴天', 3), ('点播歌曲', 5)):
            self.assertEqual(self.lib.lx06_template_match(text.encode(), array, 560, C.byref(r)), 0)
            self.assertEqual(r.kind, kind)

    def test_generic_fake_navigation_and_phone_are_declarations_only(self):
        for app, prefixes, action, param, text, value in (
                ('navigation', ('导航到', '带我去'), 'go dest={query}', 'dest', '带我去人民广场', '人民广场'),
                ('phone', ('打电话给', '帮我打电话给', '拨打'), 'dial recipient={query}', 'recipient', '拨打张三', '张三')):
            rows = table.expand(prefixes, ((table.Frame('{query}', action),),))
            master = table.Table(prefixes, rows, (), ())
            values = table.targets(master, app, ctl=True)
            self.assertNotIn('LX06-'+app.upper()+'-PLAY-TPL', values)
            raw = ('# LX06-PHONE-APPS: '+app+'\n'+table.legacy_header(values)).encode()
            rc, c = self.read(raw); self.assertEqual(rc, 0)
            t = self.bank(); self.assertEqual(self.lib.decl_compile(c, app.encode(), t), 0)
            self.assertEqual([self.lib.decl_test_count(t, s) for s in range(4)],
                             [len(prefixes), len(prefixes), 0, len(prefixes)])
            for s in (0, 1, 3):
                r, captures = self.match(t, s, text)
                self.assertEqual((r.kind, captures), (2, {'query': value}))
                if s==3:
                    row = parse_row(self.lib.cfg_ctl_row(c, app.encode(), r.index).decode())
                    self.assertEqual(bind_params(row, captures, {param: {'type': 'string', 'max': 64}}),
                                     {param: value})

    def test_original_store_with_expanded_declarations_keeps_8192_whole_record(self):
        # Compile the original store beside the same enlarged declaration cfg.
        # No private directory, JSON format, lock or writer implementation added.
        (self.work / 'ctl-store.c').write_bytes((DRAFT / 'ctl-store.c').read_bytes())
        store = self.work / 'records'; store.mkdir(mode=0o700)
        common = ROOT / 'kws/lx06-installer/runtime/common'
        tokenizer = ROOT / 'kws/lx06-installer/runtime/doubao/src'
        built = subprocess.run([*self.flags, '-shared', '-fPIC', '-I'+str(common), '-I'+str(tokenizer),
                                 '-DLX06_SETTINGS_DIR="'+str(store)+'"',
                                 str(self.work / 'ctl-config.c'), str(self.work / 'ctl-store.c'),
                                 '-o', str(self.work / 'store.so')], capture_output=True)
        self.assertEqual(built.returncode, 0, built.stderr.decode())
        lib = C.CDLL(str(self.work / 'store.so'))
        edit_type = C.CFUNCTYPE(C.c_int, C.c_char_p, C.c_void_p, C.c_void_p)
        lib.cfg_store_transaction.argtypes = [C.c_int, C.c_char_p, edit_type, C.c_void_p]
        fd = os.open(store, os.O_RDONLY | os.O_DIRECTORY)
        path = store / 'sample.sh.json'
        def write(value):
            @edit_type
            def edit(current, next_value, context):
                del current, context
                C.memmove(next_value, value, len(value))
                return 0
            return lib.cfg_store_transaction(fd, b'sample.sh', edit, None)
        try:
            base = b'{"ctl":"old","unrelated":"keep"}'
            self.assertEqual(write(base+b'\0'), 0)
            inode = path.stat().st_ino
            # Missing terminator in the entire original output buffer refuses
            # before rename even with the larger declaration object compiled.
            self.assertLess(write(b'x'*8193), 0)
            self.assertEqual((path.read_bytes(), path.stat().st_ino), (base, inode))
            exact = b'{"value":"'+b'x'*8180+b'"}'
            self.assertEqual(len(exact), 8192)
            self.assertEqual(write(exact+b'\0'), 0)
            self.assertEqual(path.read_bytes(), exact)
            inode = path.stat().st_ino
            self.assertLess(write(b'x'*8193), 0)
            self.assertEqual((path.read_bytes(), path.stat().st_ino), (exact, inode))
            self.assertEqual(sorted(p.name for p in store.iterdir()), ['.lock', 'sample.sh.json'])
        finally:
            os.close(fd)

    def test_repeated_sanitized_reader_and_compiler_no_leaks(self):
        path = self.work / 'header.fixture'; path.write_bytes(self.header)
        for name, extra in (('ordinary', []), ('sanitized', ['-O1', '-g', '-fsanitize=address,undefined',
                                           '-fno-omit-frame-pointer', '-fno-pie', '-no-pie'])):
            self.build(name, ['-DDECL_RUNNER', *extra])
            run = subprocess.run([str(self.work / name), str(path)], capture_output=True,
                                 env={**os.environ, 'ASAN_OPTIONS': 'detect_leaks=1:halt_on_error=1',
                                      'UBSAN_OPTIONS': 'halt_on_error=1'})
            self.assertEqual((run.returncode, run.stderr), (0, b''))
            self.assertIn(b'30 full reads/compiles', run.stdout)

    def test_fixture_macro_required_for_capacity_reader_and_original_record_limit(self):
        for macro in ('-DLX06_SETTINGS_DRAFT_FIXTURE', '-DLX06_REV11_DECLARATION_FIXTURE', '-DLX06_REV11_TEMPLATE_FIXTURE'):
            cmd = [f for f in self.flags if f!=macro]
            run = subprocess.run([*cmd, '-c', str(self.work / 'test-declaration-reader.c'),
                                  '-o', str(self.work / 'refuse.o')], capture_output=True)
            self.assertNotEqual(run.returncode, 0)
            self.assertIn(b'fixture-only', run.stderr)


if __name__=='__main__':
    unittest.main()

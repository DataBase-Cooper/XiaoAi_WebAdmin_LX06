"""One native declaration compiler inside the original matcher; private TMP."""
import ctypes as C
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[5]
DRAFT = ROOT / 'docs/plan/parallel-evidence/a/settings-draft'
WT1 = DRAFT.parent / 'wt1-draft'
GEN = ROOT / 'kws/lx06-installer/scripts/bridge-generator'
sys.path.insert(0, str(GEN))
from expression_draft import NativeCompiler, Program, Branch, Span, mappings
from settings_draft import Invalid, Ref


class ExpressionCompiler(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory(prefix='lane-a-expression-')
        cls.addClassCleanup(cls.tmp.cleanup)
        cls.work = Path(cls.tmp.name)
        pins = json.loads((WT1 / 'inputs.json').read_text())
        for name, sha in pins['source_refs'].items():
            raw = (ROOT / name).read_bytes()
            if hashlib.sha256(raw).hexdigest() != sha:
                raise AssertionError('original matcher source drift')
            (cls.work / Path(name).name).write_bytes(raw)
        for path in (WT1 / 'matcher-listen.patch', DRAFT / 'rev11-matcher-capacity.patch',
                     DRAFT / 'rev12-expression.patch'):
            p = subprocess.run(['patch', '--batch', '--fuzz=0', '-p1', '-i', str(path)],
                               cwd=cls.work, capture_output=True)
            if p.returncode:
                raise AssertionError(p.stdout.decode() + p.stderr.decode())
        for name in ('template-expression.h', 'template-expression.inc', 'test-expression.c'):
            (cls.work / name).write_bytes((DRAFT / name).read_bytes())
        cls.flags = ['gcc', '-std=c11', '-O2', '-Wall', '-Wextra', '-Werror',
                     '-DLX06_REV11_TEMPLATE_FIXTURE', '-DLX06_REV12_EXPRESSION_FIXTURE']
        cls.source = str(cls.work / 'template-matcher.c')
        cls.build('expression.so', ['-shared', '-fPIC', '-Wl,-z,defs'])
        cls.compiler = NativeCompiler(cls.work / 'expression.so')
        cls.build('runner', [str(cls.work / 'test-expression.c')])
        cls.build('sanitized', [str(cls.work / 'test-expression.c'), '-O1', '-g', '-no-pie',
                               '-fsanitize=address,undefined', '-fno-omit-frame-pointer'])

    @classmethod
    def build(cls, name, extra):
        p = subprocess.run([*cls.flags, cls.source, *extra, '-o', str(cls.work / name)], capture_output=True)
        if p.returncode:
            raise AssertionError(p.stderr.decode())

    def compile(self, text):
        return self.compiler.compile(text)

    def invalid(self, *sources):
        for source in sources:
            with self.subTest(source=source):
                with self.assertRaises(Invalid):
                    self.compile(source)

    @staticmethod
    def literal(branch):
        return [''.join(v for k, v in part if k == 'literal') for part in branch.conditions]

    def test_shared_slot_or_and_left_major_branch_order(self):
        c = self.compile('(播放 OR 我要听){query}(歌 OR 音乐)')
        self.assertEqual(c.slots, ('query',))
        self.assertEqual([self.literal(b) for b in c.alternatives],
                         [['播放歌'], ['播放音乐'], ['我要听歌'], ['我要听音乐']])
        self.assertTrue(all(b.slots == {'query'} for b in c.alternatives))

    def test_precedence_and_nested_complete_conditions(self):
        c = self.compile('A OR B AND C')
        self.assertEqual([self.literal(b) for b in c.alternatives], [['A'], ['B', 'C']])
        c = self.compile('(A OR B) AND (C OR (D AND E))')
        self.assertEqual([self.literal(b) for b in c.alternatives],
                         [['A', 'C'], ['A', 'D', 'E'], ['B', 'C'], ['B', 'D', 'E']])

    def test_plan_train_and_example(self):
        c = self.compile('((帮我定一张 OR 给我订一张){from}到{to}的高铁票) AND '
                         '((帮我定一张 OR 给我订一张){route}的(高铁票 OR 机票))')
        self.assertEqual(len(c.alternatives), 8)
        self.assertEqual(c.slots, ('from', 'to', 'route'))
        self.assertTrue(all(b.slots == {'from', 'to', 'route'} for b in c.alternatives))
        self.assertTrue(all(len(b.conditions) == 2 for b in c.alternatives))
        self.assertEqual(self.literal(c.alternatives[0]), ['帮我定一张到的高铁票', '帮我定一张的高铁票'])

    def test_global_unique_names_even_unselected_branches(self):
        self.invalid('播放{query} OR 我要听{query}', '{place}到{place}',
                     '(播放{query}) AND (点播{query})',
                     '((播放 OR 我要听){query}) AND (播放{query} OR 点播{song})',
                     '{names*}和{names*}', '{names} OR {names*}')

    def test_slot_names_and_existing_four_slot_budget(self):
        self.compile('{_}到{a}的{b}或{abcdefghijklmnop}')
        self.invalid('{A}', '{place-1}', '{abcdefghijklmnopq}', '{}', '{a*bad}',
                     '{a}到{b}到{c}到{d}到{e}')

    def test_all_expanded_paths_require_slot_boundary(self):
        self.compile('{from}(到 OR 去){to}')
        self.invalid('{from}{to}', '{from}(到 OR {via})的{to}',
                     '{from}(" " OR "到"){to}', '({a} OR x){b}')

    def test_and_cannot_be_concatenated(self):
        self.invalid('(播放{query} AND 我要听{rest})歌', '前(A AND B)',
                     '(A OR (B AND C))后', '(A AND B)(C OR D)')
        self.compile('(A AND B) OR C')

    def test_operators_lexed_before_whitespace_normalization(self):
        for literal in ('播放OR点播', 'or', 'and', 'XANDY', 'OR字面'):
            c = self.compile(literal)
            self.assertFalse(c.pattern_layer)
            self.assertEqual(self.literal(c.alternatives[0]), [literal])
        c = self.compile('(播放\u3000OR\u00a0我要听){query}')
        self.assertEqual(len(c.alternatives), 2)
        self.assertEqual(len(self.compile('A\nOR\tB').alternatives), 2)

    def test_strict_json_literals_and_unicode_surrogate_pair(self):
        c = self.compile(r'"OR" "(测试)" "A+B" "\uD83D\uDE00" "x\ny"')
        self.assertEqual(self.literal(c.alternatives[0]), ['OR(测试)A+B😀xy'])
        self.assertTrue(c.pattern_layer)
        self.compile(r'"a\\b\"c\/d"')
        self.invalid(r'"\q"', '"unterminated', r'"\uD800"', r'"\uDC00"',
                     r'"\uD800\u0041"', r'"\u0000"', r'"\u12"', '"raw\nnewline"', '""', '"  "')

    def test_invalid_grammar_does_not_fall_back_to_literal(self):
        self.invalid('', ' ', '()', '(播放 OR ){query}', '((播放 OR 我要听){query}',
                     'OR A', 'A AND', 'A OR OR B', 'A)', '.*', '(?P<name>.*)',
                     '^播放$', 'A|B', 'A,B', '[abc]', 'A+B', 'A\\B', 'A&B')

    def test_list_slot_metadata_does_not_claim_selection_or_scalar_mapping(self):
        c = self.compile('(给 OR 帮我给){names*}(都订票 OR 订票)')
        self.assertEqual(len(c.alternatives), 4)
        self.assertTrue(all(b.lists == {'names'} for b in c.alternatives))
        with self.assertRaisesRegex(Invalid, '^expression_list_mapping_pending$'):
            mappings(c, 'reserve passengers={names}')

    def test_bounded_expansion_depth_conditions_nodes_and_source(self):
        c = self.compile('(A OR B)' * 6)
        self.assertEqual(len(c.alternatives), 64)
        self.invalid('(A OR B)' * 7, '(' * 17 + 'A' + ')' * 17,
                     ' AND '.join(['A'] * 9), ' '.join(['A'] * 65), 'A' * 8193)
        self.assertEqual(len(self.compile(' AND '.join(['A'] * 8)).alternatives[0].conditions), 8)

    def test_atomic_output_retained_on_native_rejection(self):
        lib = self.compiler.lib
        p = Program()
        good = '播放{query}'.encode()
        self.assertEqual(lib.lx06_expr_compile(good, len(good), C.byref(p)), 0)
        before = bytes(p)
        for raw in (b'\xff', b'\xe4\xb8', b'\xc0\x80', b'A\0B', b'(A OR )', b'{a}{b}',
                    ('(A OR B)' * 7).encode()):
            self.assertLess(lib.lx06_expr_compile(raw, len(raw), C.byref(p)), 0)
            self.assertEqual(bytes(p), before)
        b = Branch(); C.memset(C.byref(b), 0x5a, C.sizeof(b)); before = bytes(b)
        self.assertEqual(lib.lx06_expr_branch(C.byref(p), 99, C.byref(b)), -1)
        self.assertEqual(bytes(b), before)

    def test_branch_specific_mapping_no_unselected_capture_leak(self):
        c = self.compile('打微信电话给{name} OR 呼叫{who}')
        out = mappings(c, ('call recipient={name} channel=微信电话', 'call recipient={who} channel=微信电话'))
        self.assertEqual(out[0][1][0], ('recipient', Ref('name')))
        self.assertEqual(out[1][1][0], ('recipient', Ref('who')))
        with self.assertRaisesRegex(Invalid, '^expression_mapping_refs$'):
            mappings(c, 'call recipient={name}')
        with self.assertRaisesRegex(Invalid, '^expression_mapping_coverage$'):
            mappings(c, ('call recipient={name}',))

    def test_shared_mapping_explicit_completion_and_condition_only(self):
        c = self.compile('打给{name} OR 呼叫{who}')
        self.assertEqual(len(mappings(c, 'call recipient={name}', completion=('name',), condition_only=('who',))), 2)
        c = self.compile('((播放 OR 我要听){query}) AND ((播放 OR 我要听){content})')
        with self.assertRaisesRegex(Invalid, '^expression_mapping_refs$'):
            mappings(c, 'play query={query}')
        self.assertEqual(len(mappings(c, 'play query={query}', condition_only=('content',))), 4)

    def test_mapping_uses_original_rhs_rejections(self):
        c = self.compile('播放{query}')
        for right in ('play q={missing}', 'play q={query} q={query}', 'play q="x y"',
                      'play q={query}x', 'flow:example q={query}', 'play\nq={query}'):
            with self.subTest(right=right):
                with self.assertRaises(Invalid):
                    mappings(c, right)
        with self.assertRaises(Invalid):
            mappings(c, 'play q={query}', completion=('Bad',))

    def test_list_scanner_respects_quotes_escapes_and_group_depth(self):
        for separator in ('|', ','):
            source = r'"a|b,c"{query}' + separator + r'(播放 OR "x\"|,y"){name}'
            c = self.compiler.compile_list(source, separator)
            self.assertEqual(len(c), 2)
            self.assertEqual(len(c[1].alternatives), 2)
            self.assertEqual(self.literal(c[0].alternatives[0]), ['a|b,c'])
            self.assertEqual(self.literal(c[1].alternatives[1]), ['x"|,y'])

    def test_ctl_arrow_only_outside_quotes_at_top_level(self):
        c, values = self.compiler.compile_row(r'(播放 OR "=>"){query} => play q={query}')
        self.assertEqual(len(values), 2)
        self.assertEqual(self.literal(c.alternatives[1]), ['=>'])
        c, _ = self.compiler.compile_row('播放{query}=>play q={query}')
        self.assertEqual(c.slots, ('query',))
        for source in ('播放{query}', '播放{query} => play q={query} => again',
                       '(播放{query} => play q={query}', '播放{query} =>'):
            with self.subTest(source=source):
                with self.assertRaises(Invalid):
                    self.compiler.compile_row(source)

    def test_invalid_list_never_returns_partial_candidates(self):
        for separator in ('|', ','):
            for source in ('A' + separator, separator + 'A', 'A' + separator + '()',
                           'A' + separator + 'B' + separator + '(C OR )',
                           'A' + separator + r'"bad\q"', 'A' + separator + '(B' + separator + 'C)'):
                with self.subTest(source=source):
                    with self.assertRaises(Invalid):
                        self.compiler.compile_list(source, separator)

    def test_list_scanner_atomic_capacity_and_invalid_utf8(self):
        lib = self.compiler.lib
        spans = (Span * 2)(); C.memset(spans, 0x5a, C.sizeof(spans))
        count = C.c_size_t(123); before = bytes(spans)
        for raw in (b'A|B|C', b'A|"\xff"', b'A|B)', b'"unterminated', b'A\0B'):
            self.assertLess(lib.lx06_expr_split(raw, len(raw), ord('|'), spans, 2, C.byref(count)), 0)
            self.assertEqual(bytes(spans), before)
            self.assertEqual(count.value, 123)
        self.assertEqual(len(self.compiler.compile_list('|'.join(['A'] * 1024), '|')), 1024)
        with self.assertRaisesRegex(Invalid, '^expression_capacity$'):
            self.compiler.compile_list('|'.join(['A'] * 1025), '|')

    def test_legacy_rows_and_finite_authority_compile_without_reordering(self):
        import template_table_draft as table
        master = table.qishui()
        self.assertEqual(len(master.templates), 224)
        for row in master.templates:
            c = self.compile(row.phrases[0])
            self.assertEqual(len(c.alternatives), 1)
            mappings(c, row.raw.split(' => ', 1)[1])
        for phrase in master.connections:
            self.assertFalse(self.compile(phrase).pattern_layer)
        self.assertEqual(len(master.connections), 56)

    def test_fixture_gate_rejects_missing_macro(self):
        flags = [f for f in self.flags if f != '-DLX06_REV12_EXPRESSION_FIXTURE']
        p = subprocess.run([*flags, '-c', self.source, '-o', str(self.work / 'forbidden.o')], capture_output=True)
        self.assertNotEqual(p.returncode, 0)
        self.assertIn(b'fixture-only', p.stderr)

    def test_normal_and_sanitized_native_runner(self):
        for name in ('runner', 'sanitized'):
            p = subprocess.run([str(self.work / name)], capture_output=True, timeout=60)
            self.assertEqual(p.returncode, 0, p.stderr.decode())
            self.assertEqual(p.stderr, b'')
            self.assertIn(b'200 compile/branch/atomic cycles', p.stdout)


if __name__ == '__main__':
    unittest.main()

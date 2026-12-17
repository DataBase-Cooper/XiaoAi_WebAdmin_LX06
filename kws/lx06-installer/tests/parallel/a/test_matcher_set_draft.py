"""A-04: packed immutable programs still use the original matching TU."""
import ctypes as C
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile
import time
import unittest

from test_template_table_draft import Candidate, Result

ROOT = Path(__file__).resolve().parents[5]
DRAFT = ROOT / 'docs/plan/parallel-evidence/a/settings-draft'
WT1 = DRAFT.parent / 'wt1-draft'
VALID = C.CFUNCTYPE(C.c_int, C.c_void_p, C.c_uint64)


class Usage(C.Structure):
    _fields_ = [('reserved', C.c_size_t), ('used', C.c_size_t),
                ('scratch', C.c_size_t), ('rows', C.c_uint),
                ('programs', C.c_uint), ('branches', C.c_uint)]


class MatcherSet(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory(prefix='lane-a-matcher-set-')
        cls.addClassCleanup(cls.tmp.cleanup)
        cls.work = Path(cls.tmp.name)
        for name, sha in json.loads((WT1 / 'inputs.json').read_text())['source_refs'].items():
            raw = (ROOT / name).read_bytes()
            if hashlib.sha256(raw).hexdigest() != sha:
                raise AssertionError('original source drift')
            (cls.work / Path(name).name).write_bytes(raw)
        for name in ('template-expression.h', 'template-expression.inc', 'template-runtime.h',
                     'template-runtime.inc', 'matcher-set.h', 'matcher-set.inc',
                     'test-matcher-set.c', 'test-matcher-set-hooks.h', 'test-matcher-set-hooks.c'):
            (cls.work / name).write_bytes((DRAFT / name).read_bytes())
        for patch in (WT1 / 'matcher-listen.patch', DRAFT / 'rev11-matcher-capacity.patch',
                      DRAFT / 'rev12-expression.patch', DRAFT / 'rev12-runtime.patch',
                      DRAFT / 'rev12-matcher-set.patch'):
            p = subprocess.run(['patch', '--batch', '--fuzz=0', '-p1', '-i', str(patch)],
                               cwd=cls.work, capture_output=True)
            if p.returncode:
                raise AssertionError(p.stdout.decode() + p.stderr.decode())
        # Count actual native compiler invocations, not wrapper calls. This
        # instrumentation is applied only to private TMP, never the candidate.
        path = cls.work / 'template-expression.inc'
        text = path.read_text()
        marker = 'int lx06_expr_compile(const char *source, size_t n, struct expr_program *out) {'
        assert text.count(marker) == 1
        path.write_text(text.replace(marker, marker + '\n    test_compile_calls++;'))
        cls.flags = ['gcc', '-std=c11', '-O2', '-Wall', '-Wextra', '-Werror',
                     '-D_POSIX_C_SOURCE=200809L', '-D_DEFAULT_SOURCE',
                     '-Wno-unused-function', '-DLX06_REV11_TEMPLATE_FIXTURE',
                     '-DLX06_REV12_EXPRESSION_FIXTURE', '-DLX06_REV12_RUNTIME_FIXTURE',
                     '-DLX06_REV12_MATCHER_SET_FIXTURE',
                     '-include', str(cls.work / 'test-matcher-set-hooks.h')]
        cls.source = [str(cls.work / 'template-matcher.c'), str(cls.work / 'test-matcher-set-hooks.c')]
        cls.build('set.so', ['-shared', '-fPIC', '-Wl,-z,defs'])
        cls.build('runner', [str(cls.work / 'test-matcher-set.c'), '-fstack-usage'])
        cls.build('sanitized', [str(cls.work / 'test-matcher-set.c'), '-O1', '-g', '-no-pie',
                                '-fsanitize=address,undefined', '-fno-omit-frame-pointer'])
        cls.lib = C.CDLL(str(cls.work / 'set.so'))
        cls.lib.lx06_expr_set_build.argtypes = [C.POINTER(Candidate), C.c_int, C.c_uint64,
                                               C.c_size_t, C.POINTER(C.c_void_p)]
        cls.lib.lx06_expr_set_match.argtypes = [C.c_void_p, C.c_char_p, C.c_uint64, VALID,
                                               C.c_void_p, C.POINTER(Result), C.POINTER(C.c_int), C.c_uint]
        cls.lib.lx06_expr_set_usage.argtypes = [C.c_void_p, C.POINTER(Usage)]
        cls.lib.lx06_expr_set_free.argtypes = [C.c_void_p]
        cls.lib.lx06_expr_template_match.argtypes = [C.c_char_p, C.POINTER(Candidate), C.c_int,
                                                   C.POINTER(Result), C.POINTER(C.c_int), C.c_uint]
        cls.lib.test_live.restype = C.c_size_t
        cls.lib.test_peak.restype = C.c_size_t
        cls.lib.test_allocations.restype = C.c_size_t
        cls.lib.test_compiles.restype = C.c_ulong
        cls.valid = VALID(lambda _ctx, rev: int(rev == 42))

    @classmethod
    def build(cls, name, extra):
        p = subprocess.run([*cls.flags, *cls.source, *extra, '-o', str(cls.work / name)], capture_output=True)
        if p.returncode:
            raise AssertionError(p.stderr.decode())

    @staticmethod
    def candidates(rows):
        data = [('app', i, p) if isinstance(p, str) else p for i, p in enumerate(rows)]
        return (Candidate * len(data))(*(Candidate(s.encode() if s else None, i, p.encode())
                                        for s, i, p in data))

    def make(self, rows, limit=262144):
        data = self.candidates(rows)
        handle = C.c_void_p()
        self.assertEqual(self.lib.lx06_expr_set_build(data, len(data), 42, limit, C.byref(handle)), 0)
        self.addCleanup(self.lib.lx06_expr_set_free, handle)
        return handle

    def match(self, handle, text, *, budget=1000000, rev=42, valid=None, rc=0):
        out = Result()
        C.memset(C.byref(out), 0x5a, C.sizeof(out))
        before = bytes(out)
        branch = C.c_int(73)
        raw = text.encode() if isinstance(text, str) else text
        actual = self.lib.lx06_expr_set_match(handle, raw, rev, valid or self.valid, None,
                                              C.byref(out), C.byref(branch), budget)
        self.assertEqual(actual, rc)
        if rc:
            self.assertEqual((bytes(out), branch.value), (before, 73))
        return out, branch.value, {v.name.decode(): v.value.decode() for v in out.vars[:out.count]} if not rc else {}

    def test_complete_official_table_and_mapping_branch_identity(self):
        import sys
        sys.path.insert(0, str(ROOT / 'kws/lx06-installer/scripts/bridge-generator'))
        import template_table_draft as table
        master = table.qishui()
        phrases = [r.phrases[0] for r in master.templates] + list(master.connections)
        self.assertEqual((len(master.templates), len(master.connections)), (224, 56))
        self.lib.test_reset_peak()
        handle = self.make(phrases)
        data = self.candidates(phrases)
        for i, phrase in enumerate(phrases):
            text = phrase.replace('{artist}', '甲').replace('{song}', '乙').replace('{query}', '丙')
            out, b, _ = self.match(handle, text)
            prior = Result()
            selected = C.c_int(-1)
            self.assertEqual(self.lib.lx06_expr_template_match(text.encode(), data, len(data),
                                                              C.byref(prior), C.byref(selected), 1000000), 0)
            self.assertEqual((out.kind, out.index, out.fixed, out.count, b),
                             (prior.kind, prior.index, prior.fixed, prior.count, selected.value), i)
            self.assertEqual([(v.name, v.value) for v in out.vars], [(v.name, v.value) for v in prior.vars])
        usage = Usage()
        self.assertEqual(self.lib.lx06_expr_set_usage(handle, C.byref(usage)), 0)
        self.assertEqual((usage.rows, usage.programs), (280, 280))
        self.assertLessEqual(usage.used, usage.reserved)
        self.assertLessEqual(usage.reserved, 262144)
        before_compiles = self.lib.test_compiles()
        samples = []
        for _ in range(30):
            started = time.perf_counter_ns()
            self.match(handle, phrases[223].replace('{query}', '丙'))
            samples.append(time.perf_counter_ns() - started)
        self.assertEqual(self.lib.test_compiles(), before_compiles)
        print('full_table: rows=%d retained=%d scratch=%d host_peak_heap=%d host_max_ns=%d host_p95_ns=%d' %
              (usage.rows, usage.reserved, usage.scratch, self.lib.test_peak(), max(samples), sorted(samples)[28]))

    def test_match_does_not_recompile_or_allocate_per_row(self):
        handle = self.make(['播放{query}', '呼叫{name} OR 打电话给{who}'])
        compiles = self.lib.test_compiles()
        allocations = self.lib.test_allocations()
        for _ in range(20):
            self.assertEqual(self.match(handle, '打电话给甲')[1:], (1, {'who': '甲'}))
        self.assertEqual(self.lib.test_compiles(), compiles)
        self.assertEqual(self.lib.test_allocations() - allocations, 40)

    def test_deep_copy_source_and_script_identity(self):
        phrase = C.create_string_buffer('播放{query}'.encode())
        script = C.create_string_buffer(b'app')
        data = (Candidate * 1)(Candidate(C.cast(script, C.c_char_p), 9, C.cast(phrase, C.c_char_p)))
        handle = C.c_void_p()
        self.assertEqual(self.lib.lx06_expr_set_build(data, 1, 42, 262144, C.byref(handle)), 0)
        self.addCleanup(self.lib.lx06_expr_set_free, handle)
        phrase.value = b'bad'
        script.value = b'xyz'
        self.assertEqual(self.match(handle, '播放原文')[2], {'query': '原文'})

    def test_unicode_limit_accepts_64_han_with_internal_spaces(self):
        handle = self.make(['播放{query}'])
        raw = ' '.join(['甲'] * 64)  # 255 raw bytes; 64 normalized characters.
        out, _, fields = self.match(handle, '播放' + raw)
        self.assertEqual((out.kind, fields), (2, {'query': raw}))
        out, _, fields = self.match(handle, '播放' + '😀' * 64)
        self.assertEqual((out.kind, fields), (2, {'query': '😀' * 64}))
        self.assertEqual(self.match(handle, '播放' + '甲' * 65)[0].kind, 0)

    def test_raw_span_over_256_bytes_never_truncates(self):
        handle = self.make(['播放{query}'])
        # Still 64 normalized chars, but 64 four-byte scalars plus a space.
        self.assertEqual(self.match(handle, '播放' + '😀' * 32 + ' ' + '😀' * 32)[0].kind, 0)

    def test_no_implicit_residual_or_prefix_intent(self):
        handle = self.make(['(播放 OR 我要听){query}'])
        for text in ('播放', '我要听', '前面播放', '不要播放'):
            out, b, fields = self.match(handle, text)
            self.assertEqual((out.kind, out.index, b, fields, out.prompt), (0, -1, -1, {}, b''))
            prior = Result()
            branch = C.c_int(73)
            data = self.candidates(['(播放 OR 我要听){query}'])
            self.assertEqual(self.lib.lx06_expr_template_match(text.encode(), data, 1,
                              C.byref(prior), C.byref(branch), 1000000), 0)
            self.assertEqual((prior.kind, prior.index, prior.prompt), (0, -1, b''))
        explicit = self.make(['(播放 OR 我要听){query}', '我要听'])
        self.assertEqual(self.match(explicit, '我要听')[0].kind, 1)

    def test_and_union_split_and_actual_branch_captures(self):
        handle = self.make(['{a}X{b} AND aX{c}', '呼叫{name} OR 打电话给{who}'])
        out, b, fields = self.match(handle, 'aXbXc')
        self.assertEqual((out.fixed, b, fields), (3, 0, {'a': 'aXb', 'b': 'c', 'c': 'bXc'}))
        self.assertEqual(self.match(handle, '打电话给 A B！')[1:], (1, {'who': 'A B'}))

    def test_exact_priority_and_cross_script_conflict(self):
        for rows, text, kind in [([('a', 0, '播放{query}'), ('b', 9, '播放晴天')], '播放晴天', 1),
                                 ([('a', 9, '播放{query}'), ('b', 0, '播放{song}')], '播放晴天', 3),
                                 ([('a', 0, '甲'), ('b', 9, '甲')], '甲', 5)]:
            self.assertEqual(self.match(self.make(rows), text)[0].kind, kind)

    def test_1024th_candidate_conflict_is_not_dropped(self):
        rows = [('a', i, '甲{query}') for i in range(1023)] + [('b', 1023, '甲{name}')]
        handle = self.make(rows)
        self.assertEqual(self.match(handle, '甲乙')[0].kind, 3)

    def test_build_rejects_whole_object_including_invalid_last_row(self):
        for source, rc in [('A OR )', -1), ('给{names*}', -3), ('{a}{b}', -1),
                           ('甲{a} OR 乙{a}', -1), ('A' * 8193, -2)]:
            data = self.candidates(['exact', source])
            handle = C.c_void_p(0x1234)
            live = self.lib.test_live()
            self.assertEqual(self.lib.lx06_expr_set_build(data, len(data), 42, 262144, C.byref(handle)), rc)
            self.assertEqual(handle.value, 0x1234)
            self.assertEqual(self.lib.test_live(), live)

    def test_arena_budget_does_not_partially_publish(self):
        data = self.candidates(['甲' * 100 + str(i) for i in range(1024)])
        handle = C.c_void_p(0x1234)
        for cap in (1, 262144, 262145):
            live = self.lib.test_live()
            self.assertEqual(self.lib.lx06_expr_set_build(data, len(data), 42, cap, C.byref(handle)), -2)
            self.assertEqual(handle.value, 0x1234)
            self.assertEqual(self.lib.test_live(), live)

    def test_visit_budget_failure_is_atomic_after_an_earlier_hit(self):
        handle = self.make(['a{query}', 'a{other}'])
        for budget in (0, 1, 4, 1000001):
            self.match(handle, 'abc', budget=budget, rc=-1 if budget in (0, 1000001) else -2)

    def test_maximum_branches_conditions_and_adversarial_budget(self):
        handle = self.make(['(A OR B)' * 6, ' AND '.join(['甲'] * 8)])
        self.assertEqual(self.match(handle, 'BBBBBB')[1], 63)
        out, b, _ = self.match(handle, '甲')
        self.assertEqual((out.kind, out.fixed, b), (2, 1, 0))
        handle = self.make(['a{query}', '{a}X{b}X{c}X{d}'])
        self.match(handle, 'aX' * 30 + 'a', budget=500, rc=-2)

    def test_actual_branch_consumes_original_mapping_and_capture(self):
        import sys
        from types import SimpleNamespace
        sys.path.insert(0, str(ROOT / 'kws/lx06-installer/scripts/bridge-generator'))
        from expression_draft import NativeCompiler, mappings
        from settings_draft import bind_params
        source = '呼叫{name} OR 打电话给{who}'
        compiled = NativeCompiler(self.work / 'set.so').compile(source)
        targets = mappings(compiled, ('call recipient={name}', 'call recipient={who}'))
        handle = self.make([source])
        _, b, fields = self.match(handle, '打电话给 A B！')
        self.assertEqual(bind_params(SimpleNamespace(args=targets[b][1]), fields,
                                     {'recipient': {'type': 'string'}}), {'recipient': 'A B'})

    def test_compiler_stack_frame_inventory_is_host_only(self):
        rows = []
        for path in self.work.glob('runner-*.su'):
            for line in path.read_text().splitlines():
                name, size, bound = line.split('\t')
                rows.append((name.rsplit(':', 1)[-1], int(size), bound))
        self.assertTrue(rows)
        # This is a per-frame compiler report, never a full recursive-stack
        # claim. No performance gate or OEM/ARM claim is derived from it.
        largest = max(rows, key=lambda r: r[1])
        print('host_stack_frames: count=%d max_function=%s max_bytes=%d bound=%s' %
              (len(rows), *largest))

    def test_source_revision_and_revoke_at_publication_are_atomic(self):
        for source in ('exact', '甲{query}'):
            handle = self.make([source])
            text = 'exact' if source == 'exact' else '甲乙'
            self.match(handle, text, rev=43, rc=-4)
            for permit in (0, 1, 2) if source != 'exact' else (0, 1):
                checks = []
                callback = VALID(lambda _ctx, rev: checks.append(rev) is None and len(checks) <= permit)
                self.match(handle, text, valid=callback, rc=-4)
                self.assertTrue(all(v == 42 for v in checks))

    def test_reentrant_match_keeps_objects_and_outputs_separate(self):
        handle = self.make(['甲{query}'])
        active = False
        nested = []
        def check(_ctx, rev):
            nonlocal active
            if not active:
                active = True
                nested.append(self.match(handle, '甲内层')[2])
                active = False
            return rev == 42
        self.assertEqual(self.match(handle, '甲外层', valid=VALID(check))[2], {'query': '外层'})
        self.assertTrue(nested)
        self.assertTrue(all(v == {'query': '内层'} for v in nested))

    def test_bad_utf8_and_byte_capacity_leave_output_untouched(self):
        handle = self.make(['甲{query}'])
        for raw in (b'\xff', b'\xe4\xb8', b'\xc0\x80', b'x' * 513):
            self.match(handle, raw, rc=-2 if len(raw) > 512 else -1)

    def test_native_failure_injection_guard_pages_and_sanitizers(self):
        for name in ('runner', 'sanitized'):
            p = subprocess.run([str(self.work / name)], capture_output=True, timeout=60)
            self.assertEqual(p.returncode, 0, p.stderr.decode())
            self.assertEqual(p.stderr, b'')
            self.assertIn(b'100 compiled-object cycles', p.stdout)
            # Numeric resource evidence only, no phrases/parameters in output.
            print(name + ': ' + p.stdout.decode().strip())

    def test_candidate_cannot_compile_without_explicit_guard(self):
        flags = [f for f in self.flags if f != '-DLX06_REV12_MATCHER_SET_FIXTURE']
        p = subprocess.run([*flags, '-c', self.source[0], '-o', str(self.work / 'forbidden.o')], capture_output=True)
        self.assertNotEqual(p.returncode, 0)
        self.assertIn(b'fixture-only', p.stderr)


if __name__ == '__main__':
    unittest.main()

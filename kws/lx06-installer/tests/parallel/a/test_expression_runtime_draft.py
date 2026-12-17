"""rev12 runtime extension of the original matching engine, private TMP only."""
import ctypes as C
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from types import SimpleNamespace
import unittest

ROOT=Path(__file__).resolve().parents[5]
DRAFT=ROOT/'docs/plan/parallel-evidence/a/settings-draft'
WT1=DRAFT.parent/'wt1-draft'
GEN=ROOT/'kws/lx06-installer/scripts/bridge-generator'
sys.path.insert(0,str(GEN))
from test_template_table_draft import Candidate, Result
from expression_draft import NativeCompiler, mappings
from settings_draft import bind_params


class ExpressionRuntime(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory(prefix='lane-a-expr-runtime-')
        cls.addClassCleanup(cls.tmp.cleanup)
        cls.work=Path(cls.tmp.name)
        pins=json.loads((WT1/'inputs.json').read_text())
        for name,sha in pins['source_refs'].items():
            raw=(ROOT/name).read_bytes()
            if hashlib.sha256(raw).hexdigest()!=sha:
                raise AssertionError('original matcher source drift')
            (cls.work/Path(name).name).write_bytes(raw)
        for name in ('template-expression.h','template-expression.inc','template-runtime.h',
                     'template-runtime.inc','test-expression-runtime.c'):
            (cls.work/name).write_bytes((DRAFT/name).read_bytes())
        cls.flags=['gcc','-std=c11','-O2','-Wall','-Wextra','-Werror',
                   '-DLX06_REV11_TEMPLATE_FIXTURE','-DLX06_REV12_EXPRESSION_FIXTURE',
                   '-DLX06_REV12_RUNTIME_FIXTURE']
        # parse_pat remains in the original TU but the compiled path now lowers
        # declarations directly to its same segment representation.
        cls.flags+=['-Wno-unused-function']
        cls.source=str(cls.work/'template-matcher.c')
        for patch in (WT1/'matcher-listen.patch',DRAFT/'rev11-matcher-capacity.patch',
                      DRAFT/'rev12-expression.patch',DRAFT/'rev12-runtime.patch'):
            if patch.name=='rev12-runtime.patch':
                cls.build('prior.so',['-shared','-fPIC','-Wl,-z,defs'])
            p=subprocess.run(['patch','--batch','--fuzz=0','-p1','-i',str(patch)],cwd=cls.work,capture_output=True)
            if p.returncode: raise AssertionError(p.stdout.decode()+p.stderr.decode())
        cls.build('runtime.so',['-shared','-fPIC','-Wl,-z,defs'])
        cls.lib=C.CDLL(str(cls.work/'runtime.so'))
        cls.lib.lx06_expr_template_match.argtypes=[C.c_char_p,C.POINTER(Candidate),C.c_int,
                                                  C.POINTER(Result),C.POINTER(C.c_int),C.c_uint]
        cls.lib.lx06_template_match.argtypes=[C.c_char_p,C.POINTER(Candidate),C.c_int,C.POINTER(Result)]
        cls.compiler=NativeCompiler(cls.work/'runtime.so')
        cls.prior=C.CDLL(str(cls.work/'prior.so'))
        cls.prior.lx06_template_match.argtypes=cls.lib.lx06_template_match.argtypes
        cls.build('runner',[str(cls.work/'test-expression-runtime.c')])
        cls.build('sanitized',[str(cls.work/'test-expression-runtime.c'),'-O1','-g','-no-pie',
                               '-fsanitize=address,undefined','-fno-omit-frame-pointer'])

    @classmethod
    def build(cls,name,extra):
        p=subprocess.run([*cls.flags,cls.source,*extra,'-o',str(cls.work/name)],capture_output=True)
        if p.returncode: raise AssertionError(p.stderr.decode())

    def match(self,text,rows,budget=1000000):
        rows=[('app.sh',i,p) if isinstance(p,str) else p for i,p in enumerate(rows)]
        data=(Candidate*len(rows))(*(Candidate(s.encode() if s else None,i,p.encode()) for s,i,p in rows))
        out=Result(); branch=C.c_int(-7)
        rc=self.lib.lx06_expr_template_match(text.encode(),data,len(data),C.byref(out),C.byref(branch),budget)
        self.assertEqual(rc,0)
        return out,branch.value,{v.name.decode():v.value.decode() for v in out.vars[:out.count]}

    def test_shared_slot_or_uses_actual_branch_and_score(self):
        source='(播放 OR 我要听){query}'
        for text,branch,score in [('播放晴天',0,2),('我要听晴天',1,3)]:
            out,b,values=self.match(text,[source])
            self.assertEqual((out.kind,out.fixed,b,values),(2,score,branch,{'query':'晴天'}))

    def test_train_and_full_sentence_union_not_sum(self):
        source='((帮我定一张 OR 给我订一张){from}到{to}的高铁票) AND '
        source+='((帮我定一张 OR 给我订一张){route}的(高铁票 OR 机票))'
        out,b,values=self.match('帮我定一张成都到贵阳的高铁票',[source])
        self.assertEqual((out.kind,out.fixed,b),(2,10,0))
        self.assertEqual(values,{'from':'成都','to':'贵阳','route':'成都到贵阳'})
        for text in ('帮我定一张成都到贵阳的机票','先说高铁票再说帮我定一张成都到贵阳'):
            self.assertEqual(self.match(text,[source])[0].kind,0)

    def test_and_overlap_and_disjoint_fixed_positions(self):
        out,_,values=self.match('我要听晴天',['((播放 OR 我要听){query}) AND ((播放 OR 我要听){content})'])
        self.assertEqual((out.fixed,values),(3,{'query':'晴天','content':'晴天'}))
        out,_,values=self.match('甲乙丙丁',['甲{a} AND {b}丁'])
        self.assertEqual((out.fixed,values),(2,{'a':'乙丙丁','b':'甲乙丙'}))

    def test_source_condition_order_is_preserved(self):
        out,b,values=self.match('甲乙丙丁',['{a}丁 AND 甲{b}'])
        self.assertEqual(([v.name.decode() for v in out.vars[:out.count]],b),(['a','b'],0))
        self.assertEqual(values,{'a':'甲乙丙','b':'乙丙丁'})

    def test_equal_branch_prefers_left_and_unselected_capture_absent(self):
        out,b,values=self.match('呼叫张三',['呼叫{name} OR 呼叫{who}'])
        self.assertEqual((out.fixed,b,values),(2,0,{'name':'张三'}))
        out,b,values=self.match('打微信电话给张三',['呼叫{name} OR 打微信电话给{who}'])
        self.assertEqual((b,values),(1,{'who':'张三'}))

    def test_higher_branch_score_beats_earlier_branch(self):
        out,b,values=self.match('我要听晴天',['我{query} OR 我要听{song}'])
        self.assertEqual((out.fixed,b,values),(3,1,{'song':'晴天'}))

    def test_same_script_row_precedes_branch_order(self):
        out,b,values=self.match('我要听晴天',[('app',9,'我要听{song}'),('app',2,'播放{name} OR 我要听{query}')])
        self.assertEqual((out.index,b,values),(1,1,{'query':'晴天'}))

    def test_cross_script_tie_before_row_or_branch(self):
        out,b,values=self.match('我要听晴天',[('a',999,'我要听{song}'),('b',0,'播放{name} OR 我要听{query}')])
        self.assertEqual((out.kind,out.index,out.fixed,b,values),(3,-1,3,-1,{}))
        self.assertTrue(out.prompt)

    def test_later_strictly_higher_score_clears_lower_conflict(self):
        out,b,values=self.match('我要听晴天',[('a',0,'我{a}'),('b',0,'我{b}'),('c',9,'我要听{query}')])
        self.assertEqual((out.kind,out.index,out.fixed,b,values),(2,2,3,0,{'query':'晴天'}))

    def test_exact_priority_and_exact_ambiguity(self):
        out,b,_=self.match('我要听晴天',['我要听{query}','我要听晴天'])
        self.assertEqual((out.kind,out.index,b),(1,1,-1))
        out,b,_=self.match('我要听晴天',[('a',8,'我要听晴天'),('b',0,'我要听晴天')])
        self.assertEqual((out.kind,out.index,b),(5,-1,-1))

    def test_no_slot_expression_is_never_promoted_to_exact(self):
        out,b,_=self.match('甲',['甲 OR 乙'])
        self.assertEqual((out.kind,out.fixed,b),(2,1,0))
        out,b,_=self.match('甲',[('a',0,'甲 OR 乙'),('b',9,'甲')])
        self.assertEqual((out.kind,out.index,b),(1,1,-1))
        out,b,_=self.match('甲 OR 乙',['甲 OR 乙'])
        self.assertEqual((out.kind,b),(0,-1))

    def test_capture_original_spaces_case_internal_punctuation(self):
        out,b,values=self.match('  我要听  Ab C，D 的  Song X！  ',['(播放 OR 我要听){artist}的{song}'])
        self.assertEqual((out.kind,b,values),(2,1,{'artist':'Ab C，D','song':'Song X'}))

    def test_split_shortest_normalized_vector_with_internal_spaces(self):
        out,_,values=self.match('播放甲 的 乙的丙',['播放{artist}的{song}'])
        self.assertEqual(values,{'artist':'甲','song':'乙的丙'})
        # Limits are normalized code points, not raw spaces retained inside.
        text='播放'+' '.join(['甲']*32)+'的乙'
        out,_,values=self.match(text,['播放{artist}的{song}'])
        self.assertEqual(out.kind,2)
        self.assertEqual(values['artist'],' '.join(['甲']*32))

    def test_and_maximizes_union_before_capture_tie(self):
        # First condition can place its fixed X at two positions. Its first
        # successful split overlaps condition two; the later split adds a char.
        out,b,values=self.match('aXbXc',['{a}X{b} AND aX{c}'])
        self.assertEqual((out.fixed,b,values),(3,0,{'a':'aXb','b':'c','c':'bXc'}))

    def test_and_equal_union_uses_source_length_vector(self):
        out,b,values=self.match('aXbXc',['{a}X{b} AND {c}'])
        self.assertEqual((out.fixed,b,values),(1,0,{'a':'a','b':'bXc','c':'aXbXc'}))

    def test_four_slots_and_nine_segments(self):
        out,b,values=self.match('甲一乙二丙三丁四戊',['甲{a}乙{b}丙{c}丁{d}戊'])
        self.assertEqual((out.kind,out.fixed,b,values),(2,5,0,{'a':'一','b':'二','c':'三','d':'四'}))

    def test_limits_use_unicode_characters_not_utf8_bytes(self):
        out,_,values=self.match('播放'+'😀'*64,['播放{query}'])
        self.assertEqual((out.kind,values),(2,{'query':'😀'*64}))
        self.assertEqual(self.match('播放'+'😀'*65,['播放{query}'])[0].kind,0)
        self.assertEqual(self.match('播放'+'甲'*33+'的乙',['播放{artist}的{song}'])[0].kind,0)

    def test_only_single_sequence_skeleton_is_incomplete(self):
        for text in ('播放','我要听'):
            out,b,values=self.match(text,['(播放 OR 我要听){query}'])
            self.assertEqual((out.kind,b,values),(4,-1,{}))
        self.assertEqual(self.match('我要听别的',['(播放 OR 我要听){query}'])[0].kind,2)
        self.assertEqual(self.match('订票',['订{from}到{to}的票 AND {route}高铁'])[0].kind,0)

    def test_branch_mapping_consumes_only_actual_capture(self):
        source='打微信电话给{name} OR 呼叫{who}'
        compiled=self.compiler.compile(source)
        right=mappings(compiled,('call recipient={name} channel=微信电话','call recipient={who} channel=微信电话'))
        for text,bwant in [('打微信电话给张三',0),('呼叫李四',1)]:
            _,b,values=self.match(text,[source]); self.assertEqual(b,bwant)
            params=bind_params(SimpleNamespace(args=right[b][1]),values,
                               {'recipient':{'type':'string'},'channel':{'type':'string'}})
            self.assertEqual(params,{'recipient':'张三' if b==0 else '李四','channel':'微信电话'})

    def test_rejection_is_atomic_even_after_exact_and_no_values_leak(self):
        for source,expected in [('(A OR )',-1),('{a}{b}',-1),('给{names*}',-3),('A'*8193,-2)]:
            rows=(Candidate*2)(Candidate(b'a',0,b'exact'),Candidate(b'a',1,source.encode()))
            out=Result(); C.memset(C.byref(out),0x5a,C.sizeof(out)); before=bytes(out); branch=C.c_int(73)
            self.assertEqual(self.lib.lx06_expr_template_match(b'exact',rows,2,C.byref(out),C.byref(branch),1000000),expected)
            self.assertEqual((bytes(out),branch.value),(before,73))

    def test_visit_budget_exhaustion_never_delivers_partial_hit(self):
        rows=(Candidate*2)(Candidate(b'a',0,b'a{a}'),Candidate(b'a',1,b'a{b}'))
        for budget in (0,1,4,1000001):
            out=Result(); C.memset(C.byref(out),0x5a,C.sizeof(out)); before=bytes(out); branch=C.c_int(73)
            self.assertLess(self.lib.lx06_expr_template_match(b'abc',rows,2,C.byref(out),C.byref(branch),budget),0)
            self.assertEqual((bytes(out),branch.value),(before,73))

    def test_existing_entry_uses_same_expression_engine(self):
        rows=(Candidate*1)(Candidate(b'a',0,'播放 OR 点播'.encode()))
        out=Result()
        self.assertEqual(self.lib.lx06_template_match('点播'.encode(),rows,1,C.byref(out)),0)
        self.assertEqual((out.kind,out.fixed),(2,2))

    def test_all_224_templates_56_exact_and_full_table_match_prior(self):
        import template_table_draft as table
        master=table.qishui()
        phrases=[r.phrases[0] for r in master.templates]+list(master.connections)
        self.assertEqual((len(master.templates),len(master.connections)),(224,56))
        full=(Candidate*len(phrases))(*(Candidate(b'qishui.sh',i,p.encode()) for i,p in enumerate(phrases)))
        for index,phrase in enumerate(phrases):
            text=phrase.replace('{artist}','甲').replace('{song}','乙').replace('{query}','丙')
            expected=Result(); actual=Result(); branch=C.c_int(-7)
            self.assertEqual(self.prior.lx06_template_match(text.encode(),full,len(full),C.byref(expected)),0)
            self.assertEqual(self.lib.lx06_expr_template_match(text.encode(),full,len(full),C.byref(actual),C.byref(branch),1000000),0)
            # Historical matcher copies uninitialized unused var slots. Compare
            # every defined field; new runtime must clear ALL unused slots.
            def defined(r):
                return (r.kind,r.index,r.fixed,r.count,
                        tuple((v.name,v.value) for v in r.vars[:r.count]),r.prompt)
            self.assertEqual(defined(actual),defined(expected),index)
            self.assertTrue(all(bytes(v)==bytes(C.sizeof(v)) for v in actual.vars[actual.count:]))
            self.assertEqual(branch.value,0 if expected.kind==2 else -1)
            # Also test each row independently, retaining every declaration.
            out,b,_=self.match(text,[phrase])
            self.assertEqual((out.kind,b),(2,0) if index<224 else (1,-1))

    def test_1024_candidates_and_invalid_tail_are_never_truncated(self):
        rows=[('app',i,'不匹配') for i in range(1023)]+[('app',1023,'呼叫{name} OR 点播{query}')]
        out,b,values=self.match('点播晴天',rows)
        self.assertEqual((out.index,b,values),(1023,1,{'query':'晴天'}))
        data=(Candidate*1025)(*(Candidate(b'app',i,b'exact') for i in range(1025)))
        out=Result(); C.memset(C.byref(out),0x5a,C.sizeof(out)); before=bytes(out); b=C.c_int(73)
        self.assertEqual(self.lib.lx06_expr_template_match(b'exact',data,1025,C.byref(out),C.byref(b),1000000),-1)
        self.assertEqual((bytes(out),b.value),(before,73))
        data[1023].phrase=b'(A OR )'
        self.assertEqual(self.lib.lx06_expr_template_match(b'exact',data,1024,C.byref(out),C.byref(b),1000000),-1)
        self.assertEqual((bytes(out),b.value),(before,73))

    def test_max_branches_conditions_and_quoted_literals(self):
        out,b,_=self.match('AAAAAA',['(A OR B)'*6])
        self.assertEqual((out.kind,out.fixed,b),(2,6,0))
        out,b,_=self.match('甲',[' AND '.join(['甲']*8)])
        self.assertEqual((out.kind,out.fixed,b),(2,1,0))
        out,b,values=self.match('OR(测试)A+B😀你好',['"OR" "(测试)" "A+B" "\\uD83D\\uDE00"{query}'])
        self.assertEqual((out.kind,out.fixed,b,values),(2,10,0,{'query':'你好'}))

    def test_cross_script_tie_is_order_independent_and_null_script_is_empty(self):
        rows=[('a',100,'(播放 OR 我要听){query}'),('b',0,'我要听{song}')]
        for selected in (rows,rows[::-1]):
            self.assertEqual(self.match('我要听晴天',selected)[0].kind,3)
        out,b,values=self.match('我要听晴天',[(None,5,'我要听{query}'),('',0,'我要听{song}')])
        self.assertEqual((out.kind,out.index,b,values),(2,1,0,{'song':'晴天'}))

    def test_native_list_scan_to_runtime_keeps_quoted_separators(self):
        source='"a|b,c"{query}|(播放 OR 点播){name}'
        compiled=self.compiler.compile_list(source,'|')
        self.assertEqual(len(compiled),2)
        spans=self.compiler.lib.lx06_expr_split
        from expression_draft import Span
        data=(Span*2)(); count=C.c_size_t()
        self.assertEqual(spans(source.encode(),len(source.encode()),ord('|'),data,2,C.byref(count)),0)
        raw=source.encode(); rows=[raw[s.offset:s.offset+s.length].decode() for s in data]
        self.assertEqual(self.match('a|b,c你好',rows)[2],{'query':'你好'})
        self.assertEqual(self.match('点播晴天',rows)[2],{'name':'晴天'})

    def test_invalid_input_and_byte_capacity_preserve_output(self):
        rows=(Candidate*1)(Candidate(b'a',0,b'a{query}'))
        for raw in (b'\xff',b'\xe4\xb8',b'\xc0\x80',b'a'*513):
            out=Result(); C.memset(C.byref(out),0x5a,C.sizeof(out)); before=bytes(out); branch=C.c_int(73)
            self.assertLess(self.lib.lx06_expr_template_match(raw,rows,1,C.byref(out),C.byref(branch),1000000),0)
            self.assertEqual((bytes(out),branch.value),(before,73))

    def test_fixture_gate_and_native_sanitizers(self):
        flags=[f for f in self.flags if f!='-DLX06_REV12_RUNTIME_FIXTURE']
        p=subprocess.run([*flags,'-c',self.source,'-o',str(self.work/'forbidden.o')],capture_output=True)
        self.assertNotEqual(p.returncode,0); self.assertIn(b'fixture-only',p.stderr)
        for name in ('runner','sanitized'):
            p=subprocess.run([str(self.work/name)],capture_output=True,timeout=60)
            self.assertEqual(p.returncode,0,p.stderr.decode()); self.assertEqual(p.stderr,b'')
            self.assertIn(b'200 runtime cycles',p.stdout)


if __name__=='__main__': unittest.main()

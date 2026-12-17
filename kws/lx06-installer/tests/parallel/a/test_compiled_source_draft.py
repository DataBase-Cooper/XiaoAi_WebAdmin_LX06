"""A-04/A-05: original retained cfg/rows -> compiled set -> guarded CTL WINDOW.

All changes are explicit patches in TMP. Product code and I0 contracts stay
frozen. No caps/dispatch/ASR service is implemented by this host harness.
"""
import ctypes as C
import os
import subprocess
import unittest

import test_expression_source_draft as prior
from test_matcher_set_draft import Usage, Result

DRAFT = prior.DRAFT


class CompiledSource(prior.ExpressionSource):
    @classmethod
    def setUpClass(cls):
        prior.ExpressionSource.setUpClass.__func__(cls)
        for name in ('matcher-set.h','matcher-set.inc','test-matcher-set-hooks.h',
                     'test-matcher-set-hooks.c','test-compiled-source.c'):
            (cls.work/name).write_bytes((DRAFT/name).read_bytes())
        cls.run_patch(DRAFT/'rev12-matcher-set.patch')
        cls.run_patch(DRAFT/'rev12-compiled-source.patch')
        # Exact, test-only instrumentation of the real compiler/matcher. The
        # set allocator is isolated: do not intercept/free libc or writer data.
        p=cls.work/'template-expression.inc';raw=p.read_text()
        marker='int lx06_expr_compile(const char *source, size_t n, struct expr_program *out) {'
        assert raw.count(marker)==1
        p.write_text('extern unsigned long test_compile_calls;\n'+raw.replace(marker,marker+
            '\n    test_compile_calls++;'))
        p=cls.work/'matcher-set.inc';raw=p.read_text()
        marker='    if(!walk->valid(walk->ctx,walk->set->revision)) return EXPR_SOURCE_STALE;'
        assert raw.count(marker)==1
        raw=raw.replace(marker,'    ecs_step(row);\n'+marker)
        marker='                       int *branch, unsigned budget) {'
        assert raw.count(marker)==1
        raw=raw.replace(marker,marker+'\n    expr_test_note_match();')
        p.write_text('#include "test-matcher-set-hooks.h"\n'
            'extern void ecs_step(unsigned);\nextern void expr_test_note_match(void);\n'+raw+
            '\n#undef calloc\n#undef free\n')
        p=cls.work/'expression-window.inc';raw=p.read_text()
        marker='            w->maps[line]=malloc(map_size);'
        assert raw.count(marker)==1
        p.write_text('extern void *ecs_map_malloc(size_t);\n'+
                     raw.replace(marker,'            w->maps[line]=ecs_map_malloc(map_size);'))
        # Inspect opaque internals only inside their original declaration TU.
        # These functions are test-only, absent from the delivered patch.
        p=cls.work/'declaration-reader.c'
        p.write_text(p.read_text()+'''
int ecs_decl_usage(struct decl_expr_guard *g,struct expr_set_usage *out) {
    return g && g->inner?lx06_expr_set_usage(g->inner->compiled,out):-1;
}
int ecs_decl_probe(struct decl_expr_guard *g,const char *text,struct lx06_match_result *out,
                   int *branch,unsigned budget) {
    if(!g || !g->inner) return -1;
    struct decl_expr_window *w=g->inner;
    return lx06_expr_set_match(w->compiled,text,w->revision,expr_window_current,w,out,branch,budget);
}
size_t ecs_decl_map_bytes(struct decl_expr_guard *g) {
    size_t n=0;
    if(!g || !g->inner) return 0;
    for(size_t i=0;i<CFG_CANDIDATES;i++) if(g->inner->maps[i])
        n+=sizeof(struct expr_window_map)+g->inner->maps[i]->count*sizeof(struct cfg_arg);
    return n;
}
''')
        cls.wrapper.write_text(cls.wrapper.read_text()+'\n#include "test-compiled-source.c"\n')
        # es_fds originally belongs to its runner only. Reuse that original
        # function for this new runner, without compiling the historical main.
        p=cls.work/'test-expression-source.c';raw=p.read_text()
        marker='#ifdef EXPR_SOURCE_RUNNER\nstatic int es_fds(void) {'
        assert raw.count(marker)==1
        raw=raw.replace(marker,'#if defined(EXPR_SOURCE_RUNNER) || defined(COMPILED_SOURCE_RUNNER)\n'
                        'static int es_fds(void) {')
        marker='int main(void) {\n    uh_first_init();int before=es_fds();'
        assert raw.count(marker)==1
        p.write_text(raw.replace(marker,'#endif\n#ifdef EXPR_SOURCE_RUNNER\n'+marker))
        cls.command+=['-DLX06_REV12_MATCHER_SET_FIXTURE','-DLX06_REV12_COMPILED_SOURCE_FIXTURE',
                      str(cls.work/'test-matcher-set-hooks.c')]
        old=cls.lib;cls.expression_runners=[]
        for name,flags in (('compiled-source.so',['-shared','-fPIC','-Wl,-z,defs']),
            ('compiled-source-runner',['-DCOMPILED_SOURCE_RUNNER']),
            ('compiled-source-sanitized',['-DCOMPILED_SOURCE_RUNNER','-O1','-g',
                '-fsanitize=address,undefined','-fno-omit-frame-pointer','-fno-pie','-no-pie'])):
            p=subprocess.run([*cls.command,*flags,'-o',str(cls.work/name)],capture_output=True)
            if p.returncode:raise AssertionError(p.stderr.decode())
            if name.endswith('.so'):cls.lib=C.CDLL(str(cls.work/name))
            else:cls.expression_runners.append(cls.work/name)
        for name,fn in old.__dict__.items():
            if isinstance(fn,C._CFuncPtr):
                getattr(cls.lib,name).argtypes=fn.argtypes;getattr(cls.lib,name).restype=fn.restype
        for name in ('test_live','test_peak','test_allocations','ecs_map_bytes'):
            getattr(cls.lib,name).restype=C.c_size_t
        cls.lib.test_compiles.restype=C.c_ulong
        cls.lib.test_fail_after.argtypes=[C.c_size_t]
        cls.lib.ecs_map_fail_after.argtypes=[C.c_size_t]
        cls.lib.ecs_arm.argtypes=[C.c_int,C.c_int]
        cls.lib.ecs_usage.argtypes=[C.POINTER(Usage)]
        cls.lib.ecs_probe.argtypes=[C.c_char_p,C.POINTER(Result),C.POINTER(C.c_int),C.c_uint]

    def tearDown(self):
        self.lib.test_fail_after(0)
        self.lib.ecs_map_fail_after(0)
        super().tearDown()
        self.assertEqual(self.lib.test_live(),0)

    def test_no_recompile_between_asr_open_hit_mapping_and_once_only_take(self):
        before=self.lib.test_compiles();self.prepare()
        # Metadata validation uses the same compiler too; snapshot only after
        # open to measure the matching/mapper phase independently.
        after_open=self.lib.test_compiles();self.assertGreater(after_open,before)
        usage=Usage();self.assertEqual(self.lib.ecs_usage(C.byref(usage)),0)
        self.assertEqual((usage.rows,usage.programs),(2,2))
        self.assertEqual(self.final()[1].branch,1)
        self.assertEqual(self.lib.es_take(3,4),0)
        self.assertLess(self.lib.es_take(3,4),0)
        self.assertEqual(self.lib.test_compiles(),after_open)
        self.assertEqual(self.saved()[2],{'value':'A B，C'})
        self.assertEqual(self.stats(),(0,1,1,1,1,1))

    def test_unicode_raw_64_han_with_spaces_reaches_original_mapper_intact(self):
        self.prepare();value=' '.join(['甲']*64)
        self.assertEqual(self.final('我要听'+value)[1].status,1)
        self.assertEqual(self.lib.es_take(3,4),0)
        self.assertEqual(self.saved()[2],{'value':value})

    def test_midcandidate_source_record_owner_and_reentrant_cancel_reject(self):
        for mutation in (1,2,3,4):
            with self.subTest(mutation=mutation):
                self.lib.es_reset();self.record.unlink(missing_ok=True)
                self.put(self.script,self.header+b'exit 2\n');self.prepare()
                self.lib.ecs_arm(0,mutation);self.assert_cancelled()
                self.assertGreaterEqual(self.lib.ecs_pattern_checks(),1)
                self.assertEqual(self.stats()[1:4],(1,1,0))

    def test_each_set_build_allocation_failure_refuses_before_reader(self):
        for step in range(1,4):
            self.lib.es_reset();self.lib.test_fail_after(step);self.prepare(-1)
            self.lib.test_fail_after(0)
            self.assertEqual(self.stats()[:4],(0,0,0,0))
            self.assertEqual(self.lib.test_live(),0)

    def test_each_set_match_allocation_failure_is_terminal_without_fallback(self):
        for step in (1,2):
            self.lib.es_reset();self.prepare();compiles=self.lib.test_compiles()
            self.lib.test_fail_after(step);rc,out=self.final()
            self.lib.test_fail_after(0)
            self.assertEqual((rc,out.status),(1,3))
            self.assertLess(self.lib.es_take(3,4),0)
            self.assertEqual(self.stats()[:4],(0,1,1,0))
            self.assertEqual(self.lib.test_compiles(),compiles)

    def test_each_original_rhs_snapshot_allocation_failure_refuses_before_reader(self):
        self.overlay(['播放{query} => play value={query}','点播{query} => queue value={query}'])
        for step in (1,2):
            self.lib.es_reset();self.lib.ecs_map_fail_after(step);self.prepare(-1)
            self.lib.ecs_map_fail_after(0)
            self.assertEqual(self.stats()[:4],(0,0,0,0));self.assertEqual(self.lib.test_live(),0)

    def test_source_change_while_snapshotting_rhs_refuses_before_asr(self):
        for mutation in (1,2,3):
            self.lib.es_reset();self.record.unlink(missing_ok=True)
            self.put(self.script,self.header+b'exit 2\n')
            self.lib.es_config(9,mutation,0,0);self.prepare(-1)
            self.assertEqual(self.stats()[:4],(0,0,0,0));self.assertEqual(self.lib.test_live(),0)

    def test_compact_rhs_total_budget_accepts_bounded_prefix_but_never_truncates(self):
        args=' '.join('arg'+chr(97+i%26)+('a' if i>=26 else '')+'=x' for i in range(32))
        for count,rc in ((50,0),(80,-1)):
            self.lib.es_reset()
            raw=('# LX06-PHONE-APPS: demo\n'+''.join(
                '# LX06-DEMO-CTL: cmd'+str(i)+' => play '+args+'\n' for i in range(count))+'exit 2\n').encode()
            self.put(self.script,raw);self.prepare(rc)
            if not rc:
                self.assertLessEqual(self.lib.ecs_map_bytes(),262144)
                self.assertEqual(self.final('cmd49')[1].status,1)
                self.assertEqual(self.lib.es_take(3,4),0)
                self.assertEqual(len(self.saved()[2]),32)
            else:self.assertEqual(self.stats()[:4],(0,0,0,0))

    def test_bad_tail_expression_and_unsupported_list_refuse_whole_snapshot(self):
        for row in ('(坏 OR){name} => play value={name}',
                    '选{names*} => play value={names}'):
            self.lib.es_reset();self.overlay(['播放{query} => play value={query}',row])
            self.prepare(-1);self.assertEqual(self.stats()[:4],(0,0,0,0))

    def test_complete_official_table_retained_snapshot_and_original_tail_mapping(self):
        import template_table_draft as table
        master=table.qishui();values=table.qishui_targets(master,ctl=True)
        raw=('# LX06-PHONE-APPS: qishui\n'+table.legacy_header(values)+'exit 2\n').encode()
        self.assertGreater(len(raw),40000)
        self.put(self.script,raw);self.prepare(app=b'qishui')
        usage=Usage();self.assertEqual(self.lib.ecs_usage(C.byref(usage)),0)
        self.assertEqual((usage.rows,usage.programs),(292,292))
        compiles=self.lib.test_compiles()
        for phrase in [r.phrases[0] for r in master.templates]+list(master.connections):
            text=phrase.replace('{artist}','甲').replace('{song}','乙').replace('{query}','丙')
            result=Result();branch=C.c_int(-7)
            self.assertEqual(self.lib.ecs_probe(text.encode(),C.byref(result),C.byref(branch),1000000),0)
            self.assertIn(result.kind,(1,2))
        self.assertEqual(self.lib.test_compiles(),compiles)
        self.assertEqual(self.final('帮我播放一下示例',21)[1].status,1)
        self.assertEqual(self.lib.es_take(3,4),0)
        self.assertEqual(self.saved()[2],{'query':'示例'})
        self.assertEqual(self.lib.test_compiles(),compiles)
        print('retained_source_full_table: rows=%d set_bytes=%d match_scratch=%d rhs_maps=%d no_match_compiles=1' %
              (usage.rows,usage.used,usage.scratch,self.lib.ecs_map_bytes()))

    def test_budget_failure_after_prior_hit_preserves_borrowed_probe_outputs(self):
        self.overlay(['a{query} => play value={query}','a{other} => play value={other}'])
        self.prepare();out=Result();C.memset(C.byref(out),0x5a,C.sizeof(out))
        branch=C.c_int(73);before=bytes(out);compiles=self.lib.test_compiles()
        self.assertEqual(self.lib.ecs_probe(b'abc',C.byref(out),C.byref(branch),4),-2)
        self.assertEqual((bytes(out),branch.value),(before,73))
        self.assertEqual(self.lib.test_compiles(),compiles)
        self.lib.ecs_cancel();self.assertLess(self.lib.es_take(3,4),0)
        self.assertEqual(self.stats()[0:4],(0,1,1,0))

    def test_explicit_exact_residual_is_a_hit_without_guessed_reask_or_fields(self):
        self.overlay(['播放{query} => play value={query}','播放 => play'])
        self.prepare();self.assertEqual(self.final('播放')[1].status,1)
        self.assertEqual(self.lib.es_take(3,4),0)
        self.assertEqual(self.saved()[2],{})

    # The new matcher intentionally removes the historical inferred residual
    # behavior. Real once-only field questions belong to A-07's shared object.
    def test_reask_source_change_cannot_remount(self):
        self.prepare();rc,out=self.final('播放')
        self.assertEqual((rc,out.status,out.pending),(1,4,0))
        self.overlay([]);self.assertLess(self.lib.es_prompt(1),0)
        self.assertLess(self.lib.es_take(3,4),0);self.assertEqual(self.stats()[:3],(0,1,1))

    def test_one_reask_then_second_branch_and_exactly_one_sink(self):
        self.prepare();rc,out=self.final('播放')
        self.assertEqual((rc,out.status,out.pending),(1,4,0))
        self.assertLess(self.lib.es_prompt(1),0)
        self.assertEqual(self.final('点播示例',21)[1].status,4)
        self.assertLess(self.lib.es_take(3,4),0);self.assertEqual(self.stats(),(0,1,1,0,1,1))

    def test_normal_and_sanitized_real_source_cycles(self):
        for runner in self.expression_runners:
            p=subprocess.run([str(runner)],capture_output=True,timeout=40,
                env=dict(os.environ,ASAN_OPTIONS='detect_leaks=1:halt_on_error=1',
                         UBSAN_OPTIONS='halt_on_error=1'))
            self.assertEqual(p.returncode,0,p.stderr.decode());self.assertEqual(p.stderr,b'')
            self.assertIn(b'cycles=80 sink=80 midmatch_revoke=80 fd_stable=1',p.stdout)
            self.assertIn(b'set_build_faults=3 set_match_faults=2 rematch=0 retained_heap_final=0',p.stdout)

    def test_compiled_source_fixture_macro_is_required(self):
        command=[v for v in self.command if v!='-DLX06_REV12_COMPILED_SOURCE_FIXTURE']
        p=subprocess.run([*command,'-shared','-fPIC','-o',str(self.work/'must-refuse-compiled-source.so')],
                         capture_output=True)
        self.assertNotEqual(p.returncode,0)
        self.assertIn(b'compiled retained-source WINDOW is fixture-only',p.stderr)


if __name__=='__main__':unittest.main()

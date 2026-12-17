"""Original WINDOW's same expression hit/B -> same native CTL mapper, once."""
import ctypes as C
import os
import subprocess
import unittest

import test_expression_declaration_draft as prior
from test_expression_declaration_draft import DRAFT, Prepared, Result, Candidate


class Outcome(C.Structure):
    _fields_=[('status',C.c_int),('match',Result),('prompt',C.c_char*96),
              ('text',C.c_char*513),('readers',C.c_int),('pending',C.c_int),('branch',C.c_int)]


class Fake(C.Structure):
    _fields_=[(n,C.c_int) for n in ('active','opens','closes','polls','fail_open','fail_poll','extra_readers')]+[
        ('text',C.c_char_p),('speech',C.c_uint64),('speech_set',C.c_int)]


class ExpressionWindow(unittest.TestCase):
    cfg=prior.ExpressionDeclaration.cfg
    bank=prior.ExpressionDeclaration.bank
    read=prior.ExpressionDeclaration.read
    build=prior.ExpressionDeclaration.__dict__['build']
    run_patch=prior.ExpressionDeclaration.__dict__['run_patch']
    header_for=prior.ExpressionDeclaration.header_for
    compile=prior.ExpressionDeclaration.compile
    prepare=prior.ExpressionDeclaration.prepare

    @classmethod
    def setUpClass(cls):
        prior.ExpressionDeclaration.setUpClass.__func__(cls)
        for name in ('expression-window.h','expression-window.inc','test-expression-window.c'):
            (cls.work/name).write_bytes((DRAFT/name).read_bytes())
        cls.run_patch(DRAFT/'rev12-window.patch')
        cls.flags+=['-DLX06_REV12_WINDOW_FIXTURE']
        # Test-only instrumentation at the ONE implementation entry catches
        # internal TU calls as well as external calls (link --wrap cannot).
        p=cls.work/'template-matcher.c'; raw=p.read_text()
        needle='int *branch, unsigned budget) {\n'
        if raw.count(needle)!=1: raise AssertionError('matcher instrumentation drift')
        p.write_text(raw.replace(needle,needle+
            '    extern void expr_test_note_match(void); expr_test_note_match();\n'))
        p=cls.work/'test-declaration-reader.c'; raw=p.read_text()
        for needle in ('static void *test_malloc(size_t n) {\n',
                       'static void *test_calloc(size_t n, size_t m) {\n'):
            if raw.count(needle)!=1: raise AssertionError('allocation instrumentation drift')
            raw=raw.replace(needle,needle+'    if(expr_test_fail_alloc()) return NULL;\n')
        p.write_text(raw)
        cls.sources=[str(cls.work/n) for n in ('ctl-config.c','test-expression-window.c','listen-window.c')]
        cls.build('expression-window.so',['-shared','-fPIC','-Wl,-z,defs'])
        old=cls.lib; lib=cls.lib=C.CDLL(str(cls.work/'expression-window.so'))
        for name in ('decl_test_cfg_size','decl_test_table_size','decl_test_count','decl_test_used',
                     'decl_read_fd','cfg_parse','cfg_value','cfg_ctl_row','decl_compile','decl_ctl_row',
                     'decl_candidate','decl_match','decl_test_override','lx06_template_match',
                     'decl_expr_match','decl_expr_prepare_control'):
            a=getattr(old,name); b=getattr(lib,name); b.argtypes=a.argtypes; b.restype=a.restype
        lib.expr_test_open.argtypes=[C.c_void_p,C.c_char_p,C.c_char_p,C.POINTER(Fake),C.c_uint64]
        lib.expr_test_open.restype=C.c_void_p
        lib.decl_expr_window_poll.argtypes=[C.c_void_p,C.c_uint64,C.POINTER(Outcome)]
        lib.decl_expr_window_take.argtypes=[C.c_void_p,C.POINTER(Prepared)]
        lib.decl_expr_window_feed.argtypes=[C.c_void_p,C.c_void_p,C.c_size_t,C.c_uint64]
        lib.decl_expr_window_prompt_done.argtypes=[C.c_void_p,C.c_int,C.c_uint64]
        lib.decl_expr_window_cancel.argtypes=[C.c_void_p,C.c_uint64]
        lib.decl_expr_window_close.argtypes=[C.c_void_p]
        lib.expr_test_bare_open.argtypes=[C.POINTER(Candidate),C.c_int,C.POINTER(Fake)]
        lib.expr_test_bare_open.restype=C.c_void_p
        lib.lx06_listen_poll.argtypes=[C.c_void_p,C.c_uint64,C.POINTER(Outcome)]
        lib.lx06_listen_close.argtypes=[C.c_void_p]

    def setUp(self):
        self.lib.decl_test_fault(0)

    def open(self,expr='(播放 OR 我要听){query}',rows=None,extra='',raw=None,app=b'demo'):
        c,t=self.compile(raw if raw is not None else self.header_for(expr,rows)+extra.encode())
        f=Fake(); w=self.lib.expr_test_open(c,app,b'demo.sh',C.byref(f),0)
        self.assertTrue(w); self.addCleanup(self.lib.decl_expr_window_close,w)
        return c,f,w

    def poll(self,w,f,text=None,now=10):
        f.text=None if text is None else text.encode()
        out=Outcome(); rc=self.lib.decl_expr_window_poll(w,now,C.byref(out))
        return rc,out

    def take(self,w):
        p=Prepared(); rc=self.lib.decl_expr_window_take(w,C.byref(p))
        return rc,p,{a.key.decode():a.value.decode() for a in p.params[:p.count]}

    def assert_no_take(self,w):
        p=Prepared(); C.memset(C.byref(p),0x5a,C.sizeof(p)); saved=bytes(p)
        self.assertLess(self.lib.decl_expr_window_take(w,C.byref(p)),0)
        self.assertEqual(bytes(p),saved)

    def test_same_window_branch_original_text_and_no_rematch_for_take_or_repeat_poll(self):
        c,f,w=self.open(); before=self.lib.expr_test_matches()
        rc,out=self.poll(w,f,'我要听 A B，C！')
        self.assertEqual((rc,out.status,out.branch,out.text),(1,1,1,'我要听 A B，C！'.encode()))
        self.assertEqual((f.opens,f.closes,f.active,out.readers),(1,1,0,0))
        rc,p,params=self.take(w)
        self.assertEqual((rc,p.branch,p.op,params),(0,1,b'perform',{'value':'A B，C'}))
        for _ in range(3): self.assertEqual(self.poll(w,f)[0],1)
        self.assert_no_take(w)
        self.assertEqual(self.lib.expr_test_matches(),before+1)

    def test_source_can_be_released_after_open_and_original_row_survives_external_change(self):
        c,f,w=self.open()
        replacement=self.header_for('精确',['精确 => other mode=changed'])
        self.assertEqual(self.lib.cfg_parse(replacement,len(replacement),c),0)
        C.memset(c,0,C.sizeof(c))
        self.assertEqual(self.poll(w,f,'我要听示例')[1].status,1)
        self.assertEqual(self.take(w)[1].op,b'perform')

    def test_alias_row_and_branch_choose_same_raw_rhs(self):
        rows=['(播放 OR 我要听){query}|点播{query} => first value={query}',
              '(呼叫 OR 拨打){query} => second recipient={query}']
        for text,index,branch,op,key in [('我要听示例',0,1,b'first','value'),
                                     ('点播示例',1,0,b'first','value'),
                                     ('拨打示例',2,1,b'second','recipient')]:
            with self.subTest(text=text):
                c,f,w=self.open(rows=rows)
                self.assertEqual(self.poll(w,f,text)[1].match.index,index)
                rc,p,params=self.take(w)
                self.assertEqual((p.branch,p.op,params),(branch,op,{key:'示例'}))

    def test_same_cfg_effective_override_snapshot_and_ctl_timing(self):
        c,t=self.compile(self.header_for('(播放 OR 我要听){query}'))
        effective=self.cfg()
        self.assertEqual(self.lib.decl_test_override(c,b'LX06-DEMO-CTL',
            '(呼叫 OR 拨打){query} => dial recipient={query}'.encode(),effective),0)
        f=Fake(); w=self.lib.expr_test_open(effective,b'demo',b'demo.sh',C.byref(f),0)
        self.assertTrue(w); self.addCleanup(self.lib.decl_expr_window_close,w)
        self.assertEqual(self.poll(w,f,'拨打示例')[1].branch,1)
        self.assertEqual(self.take(w)[1].op,b'dial')

    def test_exact_keeps_minus_one_branch_and_same_script_row_priority(self):
        rows=['(播放 OR 我要听){query} => first value={query}',
              '我要听{query} => second value={query}','我要听晴天 => exact mode=demo']
        c,f,w=self.open(rows=rows)
        self.assertEqual(self.poll(w,f,'我要听晴天')[1].branch,-1)
        self.assertEqual(self.take(w)[1].op,b'exact')
        c,f,w=self.open(rows=rows)
        self.poll(w,f,'我要听别的')
        self.assertEqual(self.take(w)[1].op,b'first')

    def test_and_coverage_and_all_original_fields_survive_same_window(self):
        expr='(从{from}到{to}的高铁票) AND (从{route}的高铁票)'
        row=expr+' => search origin={from} destination={to} route={route}'
        c,f,w=self.open(expr,[row]); before=self.lib.expr_test_matches()
        out=self.poll(w,f,'从成都到贵阳的高铁票')[1]
        self.assertEqual((out.branch,out.match.fixed),(0,6))
        self.assertEqual(self.take(w)[2],{'origin':'成都','destination':'贵阳','route':'成都到贵阳'})
        self.assertEqual(self.lib.expr_test_matches(),before+1)

    def test_reask_detaches_until_played_then_uses_second_utterance_branch_once(self):
        c,f,w=self.open(); before=self.lib.expr_test_matches()
        rc,out=self.poll(w,f,'播放')
        self.assertEqual((rc,out.pending,out.branch,f.active),(0,1,-1,0)); self.assert_no_take(w)
        self.assertEqual(self.poll(w,f,now=999999)[0],0)
        self.assertEqual((f.opens,f.closes),(1,1))
        self.assertEqual(self.lib.decl_expr_window_prompt_done(w,1,1000000),0)
        out=self.poll(w,f,'我要听示例',1000001)[1]
        self.assertEqual((out.status,out.branch,f.opens,f.closes),(1,1,2,2))
        self.assertEqual(self.take(w)[2],{'value':'示例'})
        self.assertLess(self.lib.decl_expr_window_prompt_done(w,1,1000002),0)
        self.assertEqual(self.lib.expr_test_matches(),before+2)

    def test_second_incomplete_or_miss_never_maps_or_reopens_third_time(self):
        for answer in ('播放','别的'):
            c,f,w=self.open(); self.poll(w,f,'播放')
            self.assertEqual(self.lib.decl_expr_window_prompt_done(w,1,20),0)
            out=self.poll(w,f,answer,30)[1]
            self.assertEqual((out.status,out.pending,f.opens,f.closes),(4,0,2,2))
            self.assert_no_take(w)

    def test_failed_prompt_cancel_while_prompting_and_cancel_after_hit_revoke_take(self):
        c,f,w=self.open(); self.poll(w,f,'播放')
        self.assertLess(self.lib.decl_expr_window_prompt_done(w,0,20),0)
        self.assertEqual(self.poll(w,f)[1].status,3); self.assert_no_take(w)
        self.assertEqual((f.opens,f.closes),(1,1))
        for text in ('播放','我要听示例'):
            c,f,w=self.open(); self.poll(w,f,text)
            self.lib.decl_expr_window_cancel(w,20); self.lib.decl_expr_window_cancel(w,21)
            out=self.poll(w,f)[1]
            self.assertEqual((out.status,out.branch,out.match.index,out.text),(6,-1,-1,b''))
            self.assert_no_take(w); self.assertEqual((f.opens,f.closes),(1,1))

    def test_control_window_uses_own_start_and_max_not_channel_settings(self):
        extra=('# LX06-CHANNEL-WINDOW-START-MS: 15000\n# LX06-CHANNEL-WINDOW-MAX-MS: 15000\n'
               '# LX06-DEMO-CTL-WINDOW-START-MS: 1000\n# LX06-DEMO-CTL-WINDOW-MAX-MS: 3000\n')
        c,f,w=self.open(extra=extra)
        self.assertEqual(self.poll(w,f,now=999)[0],0)
        self.assertEqual(self.poll(w,f,now=1000)[1].status,2); self.assert_no_take(w)
        c,f,w=self.open(extra=extra)
        self.assertEqual(self.lib.decl_expr_window_feed(w,b'x',1,500),0)
        self.assertEqual(self.poll(w,f,now=3499)[0],0)
        self.assertEqual(self.poll(w,f,now=3500)[1].status,2); self.assert_no_take(w)

    def test_default_5s_start_and_10s_after_speech_boundaries_unchanged(self):
        c,f,w=self.open(); self.assertEqual(self.poll(w,f,now=4999)[0],0)
        self.assertEqual(self.poll(w,f,now=5000)[1].status,2)
        c,f,w=self.open(); self.lib.decl_expr_window_feed(w,b'x',1,2000)
        self.assertEqual(self.poll(w,f,now=11999)[0],0)
        self.assertEqual(self.poll(w,f,now=12000)[1].status,2)

    def test_poll_asr_failure_and_initial_or_reask_open_failure_release_once(self):
        c,f,w=self.open(); f.fail_poll=1
        self.assertEqual(self.poll(w,f)[1].status,3); self.assert_no_take(w)
        self.assertEqual((f.opens,f.closes),(1,1))
        c,t=self.compile(self.header_for('(播放 OR 我要听){query}')); f=Fake(fail_open=1)
        w=self.lib.expr_test_open(c,b'demo',b'demo.sh',C.byref(f),0)
        self.assertTrue(w); self.addCleanup(self.lib.decl_expr_window_close,w)
        self.assertEqual(self.poll(w,f)[1].status,3); self.assert_no_take(w)
        self.assertEqual((f.opens,f.closes),(1,0))
        c,f,w=self.open(); self.poll(w,f,'播放'); f.fail_open=1
        self.assertLess(self.lib.decl_expr_window_prompt_done(w,1,20),0)
        self.assertEqual(self.poll(w,f)[1].status,3); self.assert_no_take(w)
        self.assertEqual((f.opens,f.closes),(2,1))

    def test_pre_asr_failures_disabled_ctl_invalid_app_and_allocation_cleanup(self):
        c,t=self.compile(self.header_for('精确',[])); f=Fake()
        self.assertFalse(self.lib.expr_test_open(c,b'demo',b'demo.sh',C.byref(f),0))
        c,t=self.compile(self.header_for('(播放 OR 我要听){query}'))
        for app,script,fault in [(b'missing',b'demo.sh',0),(b'demo',b'',0),
                                 (b'demo',b'x'*65,0),(b'demo',b'demo.sh',101),
                                 (b'demo',b'demo.sh',103)]:
            self.lib.decl_test_fault(fault)
            try: self.assertFalse(self.lib.expr_test_open(c,app,script,C.byref(f),0))
            finally: self.lib.decl_test_fault(0)
        self.assertEqual((f.opens,f.closes),(0,0))

    def test_mapping_capacity_error_is_terminal_no_partial_output_or_retry(self):
        c,f,w=self.open('精确',['精确 => start value='+'x'*257]); f.text='精确'.encode()
        out=Outcome(); C.memset(C.byref(out),0x5a,C.sizeof(out)); saved=bytes(out)
        before=self.lib.expr_test_matches()
        for _ in range(2):
            self.assertLess(self.lib.decl_expr_window_poll(w,10,C.byref(out)),0)
            self.assertEqual(bytes(out),saved); self.assert_no_take(w)
        self.assertEqual((f.opens,f.closes,self.lib.expr_test_matches()-before),(1,1,1))

    def test_nonzero_window_readers_refuse_preparation_and_original_outcome_stays_private(self):
        c,f,w=self.open(); f.extra_readers=1; f.text='我要听示例'.encode()
        out=Outcome(); C.memset(C.byref(out),0x5a,C.sizeof(out)); saved=bytes(out)
        self.assertLess(self.lib.decl_expr_window_poll(w,10,C.byref(out)),0)
        self.assertEqual(bytes(out),saved); self.assert_no_take(w)
        self.assertEqual((f.active,f.opens,f.closes),(0,1,1))

    def test_matcher_allocation_failure_closes_window_without_prepared_or_branch(self):
        c,f,w=self.open(); self.lib.decl_test_fault(103)
        try: rc,out=self.poll(w,f,'我要听示例')
        finally: self.lib.decl_test_fault(0)
        self.assertEqual((rc,out.status,out.branch,f.active,f.closes),(1,3,-1,0,1))
        self.assert_no_take(w)

    def test_cancel_open_and_close_without_poll_release_exactly_once(self):
        c,f,w=self.open(); self.lib.decl_expr_window_cancel(w,1)
        self.assertEqual((f.opens,f.closes,f.active),(1,1,0))
        self.assert_no_take(w)
        # A separate owned object is closed immediately (no cleanup double close).
        f2=Fake(); w2=self.lib.expr_test_open(c,b'demo',b'demo.sh',C.byref(f2),0)
        self.assertTrue(w2); self.lib.decl_expr_window_close(w2)
        self.assertEqual((f2.opens,f2.closes,f2.active),(1,1,0))

    def test_256byte_capture_and_rhs_like_text_stay_raw_values(self):
        for text,value in [('我要听'+'😀'*64,'😀'*64),('我要听 x=y => z','x=y => z')]:
            c,f,w=self.open(); self.assertEqual(self.poll(w,f,text)[1].status,1)
            self.assertEqual(self.take(w)[2],{'value':value})

    def test_returned_outcome_tampering_cannot_replace_original_match_or_branch(self):
        c,f,w=self.open(); out=self.poll(w,f,'我要听示例')[1]
        C.memset(C.byref(out),0,C.sizeof(out))
        rc,p,params=self.take(w)
        self.assertEqual((rc,p.branch,p.op,params),(0,1,b'perform',{'value':'示例'}))

    def test_bare_original_window_cross_script_equal_score_reject_and_exact_layer(self):
        for reverse in (False,True):
            phrases=[('a.sh','(播放 OR 我要听){query}'),('b.sh','我要听{query}')]
            if reverse: phrases.reverse()
            encoded=[(a.encode(),p.encode()) for a,p in phrases]
            candidates=(Candidate*2)(*[Candidate(a,0,C.cast(C.c_char_p(p),C.c_void_p)) for a,p in encoded])
            f=Fake(text='我要听示例'.encode())
            w=self.lib.expr_test_bare_open(candidates,2,C.byref(f)); self.assertTrue(w)
            try:
                out=Outcome(); self.assertEqual(self.lib.lx06_listen_poll(w,10,C.byref(out)),1)
                self.assertEqual((out.status,out.match.kind,out.branch),(5,3,-1))
            finally: self.lib.lx06_listen_close(w)

    def test_complete_1024_candidates_preserve_final_row_and_no_truncation(self):
        words=['x'+str(i).zfill(4) for i in range(1024)]
        c,f,w=self.open('精确',['|'.join(words)+' => final mode=示例'])
        out=self.poll(w,f,words[-1])[1]
        self.assertEqual((out.status,out.match.index,out.branch),(1,1023,-1))
        self.assertEqual(self.take(w)[1].op,b'final')

    def test_two_apps_and_independent_windows_never_share_results(self):
        raw=('# LX06-PHONE-APPS: demo,other\n'
             '# LX06-DEMO-CTL: (播放 OR 我要听){query} => first value={query}\n'
             '# LX06-OTHER-CTL: (播放 OR 我要听){query} => second other={query}\n').encode()
        c1,f1,w1=self.open(raw=raw); c2,f2,w2=self.open(raw=raw,app=b'other')
        self.poll(w2,f2,'播放乙'); self.poll(w1,f1,'我要听甲')
        self.assertEqual(self.take(w1)[1].op,b'first'); self.assertEqual(self.take(w2)[1].op,b'second')
        self.assert_no_take(w1); self.assert_no_take(w2)

    def test_existing_synchronous_mapper_still_uses_same_factored_helper(self):
        view=prior.ExpressionDeclaration()
        for n in ('lib','work','header','master','values'): setattr(view,n,getattr(self,n))
        view.test_and_union_and_generic_three_named_fields()
        view.test_all_scopes_same_expression_branch_original_capture_and_interning()
        view.test_parameter_capacity_rejects_atomically_without_truncation()

    def test_new_fixture_guard_and_actual_native_sanitizer_cycles(self):
        p=subprocess.run([*[f for f in self.flags if f!='-DLX06_REV12_WINDOW_FIXTURE'],
                          '-c',str(self.work/'listen-window.c'),'-o',str(self.work/'no-window.o')],capture_output=True)
        self.assertNotEqual(p.returncode,0); self.assertIn(b'fixture-only',p.stderr)
        for name,extra in [('window-runner',[]),('window-asan',['-O1','-g','-no-pie',
                          '-fsanitize=address,undefined','-fno-omit-frame-pointer'])]:
            self.build(name,[*extra,'-DEXPR_WINDOW_RUNNER'])
            p=subprocess.run([str(self.work/name)],capture_output=True,env={**os.environ,
                'ASAN_OPTIONS':'detect_leaks=1:halt_on_error=1','UBSAN_OPTIONS':'halt_on_error=1'})
            self.assertEqual((p.returncode,p.stderr),(0,b''),p.stderr.decode())
            self.assertIn(b'100 snapshot/WINDOW/map/once/reask/cancel cycles',p.stdout)


if __name__=='__main__': unittest.main()

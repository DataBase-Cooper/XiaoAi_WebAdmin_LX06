"""Existing bound resolver/guard -> original expression WINDOW -> dispatch sink."""
import ctypes as C
import os
import subprocess
import unittest

import test_expression_window_draft as prior
from test_expression_window_draft import DRAFT, Outcome, Prepared


class Delivery(C.Structure):
    _fields_=[('owner',C.c_uint64),('epoch',C.c_uint64),('consumed',C.c_int),
              ('line',C.c_int),('legacy',C.c_int),('script',C.c_char*65),
              ('source',C.c_char*9),('text',C.c_char*513),('match',prior.Result)]


class ExpressionGuard(unittest.TestCase):
    cfg=prior.ExpressionWindow.cfg
    bank=prior.ExpressionWindow.bank
    read=prior.ExpressionWindow.read
    compile=prior.ExpressionWindow.compile
    header_for=prior.ExpressionWindow.header_for
    build=prior.ExpressionWindow.__dict__['build']
    run_patch=prior.ExpressionWindow.__dict__['run_patch']

    @classmethod
    def setUpClass(cls):
        prior.ExpressionWindow.setUpClass.__func__(cls)
        for name in ('expression-guard.h','expression-guard.inc','test-expression-guard.c'):
            (cls.work/name).write_bytes((DRAFT/name).read_bytes())
        for name in ('bound-channel.h','bound-channel.c','dispatch-draft.h','dispatch-draft.c'):
            (cls.work/name).write_bytes((DRAFT.parent/'wt1-draft'/name).read_bytes())
        cls.run_patch(DRAFT/'rev12-guard.patch')
        cls.flags+=['-DLX06_REV12_GUARD_FIXTURE','-DLX06_BOUND_CHANNEL_FIXTURE',
                    '-DLX06_TEST_FIXTURE_ONLY']
        cls.sources=[str(cls.work/n) for n in ('ctl-config.c','test-expression-guard.c',
                                              'listen-window.c','dispatch-draft.c','bound-channel.c')]
        cls.build('guard.so',['-shared','-fPIC','-Wl,-z,defs'])
        old=cls.lib; lib=cls.lib=C.CDLL(str(cls.work/'guard.so'))
        for name in ('decl_test_cfg_size','decl_test_table_size','decl_test_count','decl_test_used',
                     'decl_read_fd','cfg_parse','cfg_value','cfg_ctl_row','decl_compile','decl_ctl_row',
                     'decl_candidate','decl_match','decl_test_override','lx06_template_match'):
            a=getattr(old,name); b=getattr(lib,name); b.argtypes=a.argtypes;b.restype=a.restype
        lib.eg_new.argtypes=[C.c_void_p];lib.eg_new.restype=C.c_void_p
        lib.eg_free.argtypes=[C.c_void_p]
        lib.eg_open.argtypes=[C.c_void_p,C.c_char_p,C.c_char_p,C.c_char_p,C.c_uint64,C.c_uint64,C.c_int]
        lib.eg_option.argtypes=[C.c_void_p,C.c_int,C.c_int]
        lib.eg_stat.argtypes=[C.c_void_p,C.c_int]
        lib.eg_poll.argtypes=[C.c_void_p,C.c_char_p,C.c_uint64,C.POINTER(Outcome)]
        lib.eg_take.argtypes=[C.c_void_p,C.c_uint64,C.c_uint64,C.c_int]
        lib.eg_feed.argtypes=[C.c_void_p,C.c_uint64]
        lib.eg_prompt.argtypes=[C.c_void_p,C.c_int,C.c_uint64,C.c_uint64,C.c_uint64]
        lib.eg_saved.argtypes=[C.c_void_p,C.POINTER(Delivery),C.POINTER(Prepared)]
        lib.eg_cancel.argtypes=[C.c_void_p,C.c_uint64]

    def setUp(self):
        self.lib.decl_test_fault(0)

    def new(self,expr='(播放 OR 我要听){query}',rows=None,extra='',raw=None):
        if raw is None:
            raw=self.header_for(expr,rows)+(
                '# LX06-LOCALWAKEUP: on\n# LX06-OFFICIALWAKEUP: on\n'+extra).encode()
        c,t=self.compile(raw)
        f=self.lib.eg_new(c);self.assertTrue(f);self.addCleanup(self.lib.eg_free,f)
        return c,f

    def open(self,*args,**kwargs):
        c,f=self.new(*args,**kwargs)
        self.assertEqual(self.lib.eg_open(f,b'demo',b'demo.sh',b'official',3,4,0),0)
        return c,f

    def poll(self,f,text=None,now=10):
        out=Outcome()
        rc=self.lib.eg_poll(f,None if text is None else text.encode(),now,C.byref(out))
        return rc,out

    def stats(self,f):
        return tuple(self.lib.eg_stat(f,i) for i in (0,1,2,4,5))

    def option(self,f,k,v=1): self.lib.eg_option(f,k,v)

    def take(self,f,owner=3,epoch=4,null=False):
        return self.lib.eg_take(f,owner,epoch,int(null))

    def saved(self,f):
        d=Delivery();p=Prepared();self.lib.eg_saved(f,C.byref(d),C.byref(p))
        return d,p,{a.key.decode():a.value.decode() for a in p.params[:p.count]}

    def test_one_original_hit_branch_rhs_and_existing_dispatch_exactly_once(self):
        c,f=self.open();before=self.lib.expr_test_matches()
        rc,o=self.poll(f,'我要听 A B，C！');self.assertEqual((rc,o.status,o.branch),(1,1,1))
        self.assertEqual(self.take(f),0)
        d,p,params=self.saved(f)
        self.assertEqual((d.owner,d.epoch,d.consumed,d.legacy,d.line),(3,4,1,0,0))
        self.assertEqual((d.script,d.source,d.text),(b'demo.sh',b'official','我要听 A B，C！'.encode()))
        self.assertEqual((p.branch,p.op,params),(1,b'perform',{'value':'A B，C'}))
        self.assertEqual(bytes(d.match),bytes(p.match))
        for _ in range(3): self.assertEqual(self.poll(f)[0],1);self.assertLess(self.take(f),0)
        self.assertEqual(self.stats(f),(0,1,1,1,1))
        self.assertEqual(self.lib.expr_test_matches(),before+1)

    def test_snapshot_uses_same_effective_override_without_retaining_cfg(self):
        c,f=self.new();effective=self.cfg()
        self.assertEqual(self.lib.decl_test_override(c,b'LX06-DEMO-CTL',
            '(呼叫 OR 拨打){query} => dial recipient={query}'.encode(),effective),0)
        g=self.lib.eg_new(effective);self.addCleanup(self.lib.eg_free,g)
        self.assertEqual(self.lib.eg_open(g,b'demo',b'demo.sh',b'local',3,4,0),0)
        C.memset(effective,0,C.sizeof(effective));C.memset(c,0,C.sizeof(c))
        self.assertEqual(self.poll(g,'拨打示例')[1].branch,1);self.assertEqual(self.take(g),0)
        self.assertEqual(self.saved(g)[1].op,b'dial')
        self.assertEqual(self.saved(g)[0].source,b'local')

    def test_guard_and_resolve_failure_prevent_any_asr_and_no_fallback(self):
        for key,value in [(0,0),(1,1),(1,2),(1,3),(3,2)]:
            with self.subTest(key=key,value=value):
                c,f=self.new();self.option(f,key,value)
                self.assertLess(self.lib.eg_open(f,b'demo',b'demo.sh',b'official',3,4,0),0)
                self.assertEqual(self.stats(f)[:3],(0,0,0))

    def test_original_identity_validation_before_resolver(self):
        for app,script,source,owner,epoch in [(b'',b'demo.sh',b'local',3,4),
            (b'demo',b'../demo.sh',b'local',3,4),(b'demo',b'demo.sh',b'bad',3,4),
            (b'demo',b'demo.sh',b'local',0,4),(b'demo',b'demo.sh',b'local',3,0)]:
            c,f=self.new()
            self.assertLess(self.lib.eg_open(f,app,script,source,owner,epoch,0),0)
            self.assertEqual(self.stats(f),(0,0,0,0,0))

    def test_missing_app_or_disabled_ctl_never_opens_window(self):
        for app,rows in [(b'other',None),(b'demo',[])]:
            c,f=self.new(rows=rows)
            self.assertLess(self.lib.eg_open(f,app,b'demo.sh',b'local',3,4,0),0)
            self.assertEqual(self.stats(f),(0,0,0,1,0))

    def test_open_callback_revocation_closes_new_reader_and_refuses_object(self):
        c,f=self.new();self.option(f,2,1)
        self.assertLess(self.lib.eg_open(f,b'demo',b'demo.sh',b'local',3,4,0),0)
        self.assertEqual(self.stats(f),(0,1,1,1,0))

    def test_guard_revocation_before_poll_hides_final_and_is_sticky(self):
        c,f=self.open();self.option(f,0,0);before=self.lib.expr_test_matches()
        rc,o=self.poll(f,'我要听示例')
        self.assertEqual((rc,o.status,o.branch,o.match.index,o.text),(1,6,-1,-1,b''))
        self.option(f,0,1);self.assertEqual(self.poll(f)[1].status,6)
        self.assertLess(self.take(f),0);self.assertEqual(self.stats(f),(0,1,1,1,0))
        self.assertEqual(self.lib.expr_test_matches(),before)

    def test_revoke_inside_poll_close_readers_or_speech_hides_hit(self):
        for event in (3,4,5,6):
            with self.subTest(event=event):
                c,f=self.open();self.option(f,2,event)
                o=self.poll(f,'我要听示例')[1]
                self.assertEqual((o.status,o.branch,o.text),(6,-1,b''))
                self.assertLess(self.take(f),0);self.assertEqual(self.stats(f),(0,1,1,1,0))

    def test_feed_callback_revokes_and_closes_reader(self):
        c,f=self.open();self.option(f,2,2)
        self.assertLess(self.lib.eg_feed(f,100),0)
        self.assertEqual(self.poll(f)[1].status,6);self.assertLess(self.take(f),0)
        self.assertEqual(self.stats(f),(0,1,1,1,0))

    def test_config_revoked_after_hit_is_checked_again_before_sink(self):
        c,f=self.open();self.poll(f,'我要听示例');self.option(f,0,0)
        self.assertLess(self.take(f),0);self.option(f,0,1)
        self.assertLess(self.take(f),0);self.assertEqual(self.stats(f)[-1],0)

    def test_wrong_owner_epoch_and_null_sink_refuse_without_consuming_valid_hit(self):
        c,f=self.open();self.poll(f,'我要听示例')
        for owner,epoch,null in [(2,4,False),(3,5,False),(3,4,True)]:
            self.assertLess(self.take(f,owner,epoch,null),0)
        self.assertEqual(self.take(f),0);self.assertEqual(self.stats(f)[-1],1)

    def test_reask_remains_detached_and_rechecks_source_before_remount(self):
        c,f=self.open();o=self.poll(f,'播放')[1]
        self.assertEqual((o.pending,self.stats(f)[:3]),(1,(0,1,1)))
        self.assertEqual(self.poll(f,now=99999)[0],0)
        self.assertLess(self.lib.eg_prompt(f,1,100000,3,5),0)
        self.assertEqual(self.lib.eg_prompt(f,1,100000,3,4),0)
        self.assertEqual(self.poll(f,'我要听示例',100001)[1].branch,1)
        self.assertEqual(self.take(f),0);self.assertEqual(self.stats(f),(0,2,2,1,1))
        c,f=self.open();self.poll(f,'播放');self.option(f,0,0)
        self.assertLess(self.lib.eg_prompt(f,1,20,3,4),0)
        self.assertEqual(self.stats(f),(0,1,1,1,0))

    def test_prompt_open_callback_revocation_prevents_late_delivery(self):
        c,f=self.open();self.poll(f,'播放');self.option(f,2,1)
        self.assertLess(self.lib.eg_prompt(f,1,20,3,4),0)
        self.assertEqual(self.poll(f,'我要听示例',30)[1].status,6)
        self.assertEqual(self.stats(f),(0,2,2,1,0))

    def test_reentrant_guard_and_sink_are_refused_and_sink_failure_is_not_retried(self):
        c,f=self.open();self.option(f,4)
        self.assertEqual(self.poll(f,'我要听示例')[1].status,1)
        self.assertLess(self.lib.eg_stat(f,6),0)
        self.option(f,5);self.option(f,7,-7)
        self.assertEqual(self.take(f),-7);self.assertLess(self.lib.eg_stat(f,6),0)
        self.assertLess(self.take(f),0);self.assertEqual(self.stats(f)[-1],1)

    def test_reentrant_cancel_from_asr_and_sink_preserves_sink_borrow_until_return(self):
        for event in (2,3,4,5,6):
            c,f=self.open();self.option(f,11,event)
            if event==2: self.assertLess(self.lib.eg_feed(f,10),0)
            self.assertEqual(self.poll(f,'我要听示例')[1].status,6)
            self.assertLess(self.take(f),0);self.assertEqual(self.stats(f)[:3],(0,1,1))
        c,f=self.open();self.poll(f,'我要听示例');self.option(f,6)
        self.assertEqual(self.take(f),0);self.assertLess(self.take(f),0)
        self.assertEqual(self.saved(f)[2],{'value':'示例'})

    def test_mapping_error_preserves_output_never_exposes_partial_delivery(self):
        c,f=self.open('精确',['精确 => perform value='+'x'*257])
        out=Outcome();C.memset(C.byref(out),0x5a,C.sizeof(out));saved=bytes(out)
        for _ in range(2):
            self.assertLess(self.lib.eg_poll(f,'精确'.encode(),10,C.byref(out)),0)
            self.assertEqual(bytes(out),saved);self.assertLess(self.take(f),0)
        self.assertEqual(self.stats(f),(0,1,1,1,0))

    def test_extra_reader_failure_and_asr_failure_never_reach_sink(self):
        for key in (9,10):
            c,f=self.open();self.option(f,key)
            rc,o=self.poll(f,'我要听示例')
            if key==10:self.assertLess(rc,0)
            else:self.assertEqual((rc,o.status),(1,3))
            self.assertLess(self.take(f),0);self.assertEqual(self.stats(f)[-1],0)

    def test_original_bound_local_and_official_share_source_and_expression_matcher(self):
        for source in (b'local',b'official'):
            c,f=self.new();before=self.lib.expr_test_matches()
            self.assertEqual(self.lib.eg_open(f,b'demo',b'demo.sh',source,3,4,1),0)
            o=self.poll(f,'我要听示例')[1]
            self.assertEqual((o.status,o.branch,o.match.vars[0].value),(1,1,'示例'.encode()))
            self.assertEqual(self.lib.expr_test_matches(),before+1)
            self.assertEqual(self.stats(f),(0,1,1,1,0))

    def test_exact_layer_alias_original_row_and_and_params_keep_same_result(self):
        cases=[('(播放 OR 我要听){query}',
                ['(播放 OR 我要听){query}|点播{query} => first value={query}',
                 '我要听晴天 => exact mode=demo'],'我要听晴天',-1,b'exact',{'mode':'demo'}),
               ('(播放 OR 我要听){query}',
                ['(播放 OR 我要听){query}|点播{query} => first value={query}'],
                '点播示例',0,b'first',{'value':'示例'}),
               ('(从{from}到{to}的高铁票) AND (从{route}的高铁票)',
                ['(从{from}到{to}的高铁票) AND (从{route}的高铁票) => search origin={from} destination={to} route={route}'],
                '从成都到贵阳的高铁票',0,b'search',{'origin':'成都','destination':'贵阳','route':'成都到贵阳'})]
        for expr,rows,text,branch,op,params in cases:
            c,f=self.open(expr,rows);self.poll(f,text);self.assertEqual(self.take(f),0)
            d,p,actual=self.saved(f);self.assertEqual((p.branch,p.op,actual),(branch,op,params))
            self.assertEqual(bytes(d.match),bytes(p.match))

    def test_original_control_timing_and_prompt_failure_or_second_miss_do_not_dispatch(self):
        c,f=self.open(extra='# LX06-DEMO-CTL-WINDOW-START-MS: 1000\n')
        self.assertEqual(self.poll(f,now=1000)[1].status,2);self.assertLess(self.take(f),0)
        for played,answer in [(0,None),(1,'播放'),(1,'别的')]:
            c,f=self.open();self.poll(f,'播放')
            rc=self.lib.eg_prompt(f,played,20,3,4)
            if played:self.assertEqual(rc,0)
            else:self.assertLess(rc,0)
            self.poll(f,answer,30);self.assertLess(self.take(f),0)
            self.assertEqual(self.stats(f)[-1],0)

    def test_complete_candidate_tail_and_raw_rhs_like_capture_survive_guarded_delivery(self):
        words=['x'+str(i).zfill(4) for i in range(1024)]
        c,f=self.open('精确',['|'.join(words)+' => final mode=demo'])
        out=self.poll(f,words[-1])[1]
        self.assertEqual((out.status,out.match.index,out.branch),(1,1023,-1))
        self.assertEqual(self.take(f),0);d,p,params=self.saved(f)
        self.assertEqual((d.match.index,p.op,params),(1023,b'final',{'mode':'demo'}))
        for value in ('x=y => z','😀'*64):
            c,f=self.open();self.poll(f,'我要听 '+value)
            self.assertEqual(self.take(f),0);self.assertEqual(self.saved(f)[2],{'value':value})

    def test_output_tampering_cancel_idempotence_and_allocation_failure_cleanup(self):
        c,f=self.open();out=self.poll(f,'我要听示例')[1]
        C.memset(C.byref(out),0,C.sizeof(out))
        self.assertEqual(self.take(f),0);self.assertEqual(self.saved(f)[2],{'value':'示例'})
        c,f=self.open();self.lib.eg_cancel(f,1);self.lib.eg_cancel(f,2)
        self.assertLess(self.take(f),0);self.assertEqual(self.stats(f),(0,1,1,1,0))
        refusals=0
        for at in range(1,100):
            c,f=self.new();self.lib.expr_test_alloc_fault(at)
            try: rc=self.lib.eg_open(f,b'demo',b'demo.sh',b'official',3,4,0)
            finally:self.lib.expr_test_alloc_fault(0)
            if rc==0:break
            refusals+=1;self.assertEqual(self.stats(f)[:3],(0,0,0))
        self.assertGreater(refusals,3);self.assertLess(refusals,99)

    def test_initial_open_failure_and_guard_revoked_during_take_callback_never_dispatch(self):
        c,f=self.new();self.option(f,8)
        self.assertEqual(self.lib.eg_open(f,b'demo',b'demo.sh',b'official',3,4,0),0)
        self.assertEqual(self.poll(f)[1].status,3);self.assertLess(self.take(f),0)
        self.assertEqual(self.stats(f),(0,1,0,1,0))
        c,f=self.open();self.poll(f,'我要听示例')
        self.option(f,3,self.lib.eg_stat(f,3)+1)
        self.assertLess(self.take(f),0);self.assertEqual(self.stats(f)[-1],0)

    def test_new_fixture_guard_and_native_sanitizer_cycles(self):
        p=subprocess.run([*[f for f in self.flags if f!='-DLX06_REV12_GUARD_FIXTURE'],
            '-c',str(self.work/'test-expression-guard.c'),'-o',str(self.work/'no-guard.o')],capture_output=True)
        self.assertNotEqual(p.returncode,0);self.assertIn(b'fixture-only',p.stderr)
        for name,extra in [('guard-runner',[]),('guard-asan',['-O1','-g','-no-pie',
            '-fsanitize=address,undefined','-fno-omit-frame-pointer'])]:
            self.build(name,[*extra,'-DEXPR_GUARD_RUNNER'])
            p=subprocess.run([str(self.work/name)],capture_output=True,env={**os.environ,
                'ASAN_OPTIONS':'detect_leaks=1:halt_on_error=1','UBSAN_OPTIONS':'halt_on_error=1'})
            self.assertEqual((p.returncode,p.stderr),(0,b''),p.stderr.decode())
            self.assertIn(b'100 guarded WINDOW/sink/reentry/cancel',p.stdout)


if __name__=='__main__': unittest.main()

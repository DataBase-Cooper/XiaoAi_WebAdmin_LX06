"""One effective cfg -> all expression scopes -> original matcher -> CTL RHS."""
import ctypes as C
import hashlib
import os
import subprocess
import unittest

import test_declaration_reader_draft as legacy
DRAFT, ROOT, Candidate, Result = legacy.DRAFT, legacy.ROOT, legacy.Candidate, legacy.Result


class Param(C.Structure):
    _fields_=[('key',C.c_char*81),('value',C.c_char*257)]


class Prepared(C.Structure):
    _fields_=[('match',Result),('branch',C.c_int),('op',C.c_char*81),
              ('count',C.c_size_t),('params',Param*32)]


class ExpressionDeclaration(unittest.TestCase):
    # Reuse only the original checked fixture setup/helpers, not its test list.
    cfg=legacy.DeclarationReader.cfg
    bank=legacy.DeclarationReader.bank
    read=legacy.DeclarationReader.read
    candidates=legacy.DeclarationReader.candidates
    build=legacy.DeclarationReader.__dict__['build']
    run_patch=legacy.DeclarationReader.__dict__['run_patch']

    @classmethod
    def setUpClass(cls):
        legacy.DeclarationReader.setUpClass.__func__(cls)
        route=(ROOT/'kws/lx06-installer/hooks/xiaoai/channel-route.h').read_bytes()
        if hashlib.sha256(route).hexdigest()!='8920282abe1b4850f845b417f9e1c7311d35086b8f6bd12f04fa2b4552d2e52a':
            raise AssertionError('original window routing source drift')
        (cls.work/'channel-route.h').write_bytes(route)
        for name in ('template-expression.h','template-expression.inc','template-runtime.h',
                     'template-runtime.inc','ctl-expression.inc','declaration-expression.h',
                     'declaration-expression.inc','test-expression-declaration.c'):
            (cls.work/name).write_bytes((DRAFT/name).read_bytes())
        for name in ('rev12-expression.patch','rev12-runtime.patch','rev12-declaration.patch'):
            cls.run_patch(DRAFT/name)
        cls.flags += ['-DLX06_REV12_EXPRESSION_FIXTURE','-DLX06_REV12_RUNTIME_FIXTURE',
                      '-DLX06_REV12_DECLARATION_FIXTURE','-Wno-unused-function']
        cls.build('expression-reader.so',['-shared','-fPIC','-Wl,-z,defs'])
        # Keep the old CDLL alive: inherited function-pointer signatures must
        # be assigned to the new library rather than accidentally reusing it.
        prior=cls.lib
        cls.lib=C.CDLL(str(cls.work/'expression-reader.so'))
        for name in ('decl_test_cfg_size','decl_test_table_size','decl_test_count','decl_test_used',
                     'decl_read_fd','cfg_parse','cfg_value','cfg_ctl_row','decl_compile','decl_ctl_row',
                     'decl_candidate','decl_match','decl_test_override','lx06_template_match'):
            old=getattr(prior,name); new=getattr(cls.lib,name)
            new.argtypes=old.argtypes; new.restype=old.restype
        cls.lib.decl_expr_match.argtypes=[C.c_void_p,C.c_int,C.c_char_p,C.c_char_p,
                                          C.POINTER(Result),C.POINTER(C.c_int)]
        cls.lib.decl_expr_prepare_control.argtypes=[C.c_void_p,C.c_char_p,C.c_char_p,C.POINTER(Prepared)]
        cls.lib.decl_compile_entry_channels.argtypes=[C.c_void_p,C.c_void_p]
        cls.lib.decl_compile_channels.argtypes=[C.c_void_p,C.c_void_p]

    def setUp(self):
        self.lib.decl_test_fault(0)

    def header_for(self,expression,rows=None,app='demo',official=None):
        rows=[expression+' => perform value={query}'] if rows is None else rows
        return ('# LX06-PHONE-APPS: '+app+'\n# 小爱通道唤醒词: '+(expression if official is None else official)+
                '\n# LX06-LOCAL-CHANNEL: '+expression+'\n# LX06-'+app.upper()+'-PLAY-TPL: '+expression+
                '\n'+''.join('# LX06-'+app.upper()+'-CTL: '+r+'\n' for r in rows)).encode()

    def compile(self,raw=None,app='demo'):
        rc,c=self.read(raw)
        self.assertEqual(rc,0)
        t=self.bank()
        self.assertEqual(self.lib.decl_compile(c,app.encode(),t),0)
        return c,t

    def match(self,t,scope,text):
        out=Result(); branch=C.c_int(-7)
        rc=self.lib.decl_expr_match(t,scope,b'demo.sh',text.encode(),C.byref(out),C.byref(branch))
        self.assertEqual(rc,0)
        return out,branch.value,{v.name.decode():v.value.decode() for v in out.vars[:out.count]}

    def prepare(self,t,text):
        out=Prepared()
        self.assertEqual(self.lib.decl_expr_prepare_control(t,b'demo.sh',text.encode(),C.byref(out)),0)
        return out,{p.key.decode():p.value.decode() for p in out.params[:out.count]}

    def test_all_scopes_same_expression_branch_original_capture_and_interning(self):
        expr='(播放 OR 我要听){query}'
        c,t=self.compile(self.header_for(expr))
        addresses=[]
        for s in range(4):
            self.assertEqual(self.lib.decl_test_count(t,s),1)
            self.assertEqual(self.match(t,s,'我要听 A B，C！')[1:],(1,{'query':'A B，C'}))
            v=Candidate(); self.assertEqual(self.lib.decl_candidate(t,s,0,b'demo.sh',C.byref(v)),0)
            addresses.append(v.phrase)
        self.assertEqual(len(set(addresses)),1)
        prepared,params=self.prepare(t,'我要听 A B，C！')
        self.assertEqual((prepared.branch,prepared.op,params),(1,b'perform',{'value':'A B，C'}))
        self.assertEqual(self.lib.cfg_ctl_row(c,b'demo',0).decode(),expr+' => perform value={query}')

    def test_and_union_and_generic_three_named_fields(self):
        expr='(从{from}到{to}的高铁票) AND (从{route}的高铁票)'
        row=expr+' => search origin={from} destination={to} route={route} mode=高铁'
        c,t=self.compile(self.header_for(expr,[row]))
        for s in range(4):
            r,b,values=self.match(t,s,'从成都到贵阳的高铁票')
            self.assertEqual((r.kind,r.fixed,b),(2,len('从到的高铁票'),0))
            self.assertEqual(values,{'from':'成都','to':'贵阳','route':'成都到贵阳'})
        p,params=self.prepare(t,'从成都到贵阳的高铁票')
        self.assertEqual((p.op,params),(b'search',{'origin':'成都','destination':'贵阳',
                                                'route':'成都到贵阳','mode':'高铁'}))

    def test_quoted_outer_delimiters_and_arrow_are_pattern_data(self):
        expr='("A|B,C=>D" OR "E|F,G=>H"){query}'
        c,t=self.compile(self.header_for(expr))
        for s in range(4):
            self.assertEqual(self.match(t,s,'E|F,G=>H值')[1:],(1,{'query':'值'}))
        self.assertEqual(self.prepare(t,'A|B,C=>D值')[1],{'value':'值'})

    def test_outer_aliases_keep_original_row_and_branch(self):
        rows=['(播放 OR 我要听){query}|点播{query} => first value={query}',
              '(拨打 OR 呼叫){query} => second recipient={query} channel=示例']
        c,t=self.compile(self.header_for('(播放 OR 我要听){query}|点播{query}',rows,
                                       official='(播放 OR 我要听){query},点播{query}'))
        self.assertEqual(self.lib.decl_test_count(t,3),3)
        self.assertEqual([v[0] for v in self.candidates(t,3)],[0,0,1])
        for text,index,b,op in [('我要听晴天',0,1,b'first'),('点播晴天',1,0,b'first'),
                                ('呼叫示例甲',2,1,b'second')]:
            p,params=self.prepare(t,text)
            self.assertEqual((p.match.index,p.branch,p.op),(index,b,op))
            self.assertTrue(params)
            self.assertEqual(self.lib.decl_ctl_row(t,index),self.lib.cfg_ctl_row(c,b'demo',0 if index<2 else 1))

    def test_effective_override_replaces_whole_map_and_never_uses_defaults(self):
        c,t=self.compile(self.header_for('(播放 OR 我要听){query}'))
        effective=self.cfg()
        value='(拨打 OR 呼叫){query} => dial recipient={query} channel=示例'
        self.assertEqual(self.lib.decl_test_override(c,b'LX06-DEMO-CTL',value.encode(),effective),0)
        bank=self.bank(); self.assertEqual(self.lib.decl_compile(effective,b'demo',bank),0)
        self.assertEqual(self.prepare(bank,'我要听晴天')[0].op,b'')
        self.assertEqual(self.prepare(bank,'呼叫示例甲')[1],{'recipient':'示例甲','channel':'示例'})
        self.assertEqual(self.prepare(t,'我要听晴天')[1],{'value':'晴天'})

    def test_invalid_override_preserves_whole_effective_object(self):
        c,t=self.compile(self.header_for('(播放 OR 我要听){query}'))
        out=self.cfg(); before=bytes(out)
        for value in ('(呼叫{name} OR 拨打{who}) => dial recipient={name}',
                      '(播放 OR){query} => play query={query}',
                      '播放{query} => play query={missing}',
                      '呼叫{names*} => dial recipient={names}',
                      '呼叫{query} => flow:pending value={query}'):
            with self.subTest(value=value):
                self.assertLess(self.lib.decl_test_override(c,b'LX06-DEMO-CTL',value.encode(),out),0)
                self.assertEqual(bytes(out),before)

    def test_whole_parse_rejects_invalid_or_unsupported_tail_even_after_exact(self):
        for tail in ('(播放 OR){query} => play value={query}',
                     '播放{names*} => play value={names}',
                     '播放{query} => play value={who}',
                     '播放{query} => play value={query} value=x',
                     '播放{query}| 播放{query} => play value={query}',
                     '播放{query} => flow:later value={query}'):
            out=self.cfg(); before=bytes(out)
            self.assertLess(self.read(self.header_for('精确',['精确 => start',tail]),out=out)[0],0)
            self.assertEqual(bytes(out),before)

    def test_invalid_channel_syntax_rejects_in_parse_and_effective(self):
        for key in ('LX06-LOCAL-CHANNEL','小爱通道唤醒词','LX06-DEMO-PLAY-TPL'):
            c,t=self.compile(self.header_for('精确',['精确 => start']))
            out=self.cfg(); before=bytes(out)
            self.assertLess(self.lib.decl_test_override(c,key.encode(),b'(A OR)',out),0)
            self.assertEqual(bytes(out),before)
            self.assertLess(self.read(('# '+key+': (A OR)\n').encode(),out=out)[0],0)
            self.assertEqual(bytes(out),before)

    def test_captured_rhs_like_text_remains_one_raw_value(self):
        c,t=self.compile(self.header_for('(播放 OR 点播){query}'))
        p,params=self.prepare(t,'点播 x=y => z')
        self.assertEqual((p.op,params),(b'perform',{'value':'x=y => z'}))

    def test_incomplete_and_miss_have_no_operation_or_parameters(self):
        c,t=self.compile(self.header_for('(播放 OR 我要听){query}'))
        for text,kind in [('播放',4),('不要播放示例',0),('别的词',0)]:
            p,params=self.prepare(t,text)
            self.assertEqual((p.match.kind,p.op,p.branch,params),(kind,b'',-1,{}))

    def test_exact_and_same_script_row_priority_preserved(self):
        rows=['(播放 OR 我要听){query} => first value={query}',
              '我要听{query} => second value={query}','我要听晴天 => exact mode=demo']
        c,t=self.compile(self.header_for('(播放 OR 我要听){query}',rows))
        p,params=self.prepare(t,'我要听晴天')
        self.assertEqual((p.match.kind,p.branch,p.op,params),(1,-1,b'exact',{'mode':'demo'}))
        self.assertEqual(self.prepare(t,'我要听别的')[0].op,b'first')

    def test_expression_longer_than_old_160_byte_projection(self):
        expr='('+' OR '.join('前缀'+str(i) for i in range(20))+'){query}'
        self.assertGreater(len(expr.encode()),160)
        c,t=self.compile(self.header_for(expr))
        for s in range(4):
            self.assertEqual(self.match(t,s,'前缀19示例')[1:],(19,{'query':'示例'}))

    def test_no_app_and_multi_app_entry_channels_do_not_invent_first_app(self):
        raw='# LX06-LOCAL-CHANNEL: (拨打 OR 呼叫){name}\n'
        for apps in ('','# LX06-PHONE-APPS: first,second\n'):
            rc,c=self.read((apps+raw).encode()); self.assertEqual(rc,0)
            t=self.bank(); self.assertEqual(self.lib.decl_compile_entry_channels(c,t),0)
            self.assertEqual(self.match(t,1,'呼叫示例甲')[1:],(1,{'name':'示例甲'}))
            self.assertEqual(self.lib.decl_test_count(t,3),0)
            if apps: self.assertLess(self.lib.decl_compile_channels(c,t),0)

    def test_empty_channels_and_explicitly_disabled_ctl_keep_original_semantics(self):
        c,t=self.compile(self.header_for('',[]))
        self.assertEqual([self.lib.decl_test_count(t,s) for s in range(4)],[0]*4)
        self.assertEqual(self.prepare(t,'任意')[1],{})
        c,t=self.compile(self.header_for('(播放 OR 我要听){query}'))
        effective=self.cfg(); self.assertEqual(self.lib.decl_test_override(c,b'LX06-DEMO-CTL',b'',effective),0)
        bank=self.bank(); self.assertEqual(self.lib.decl_compile(effective,b'demo',bank),0)
        self.assertEqual(self.lib.decl_test_count(bank,3),0)
        self.assertEqual(self.match(bank,1,'播放示例')[0].kind,2)

    def test_all_legacy_templates_connections_and_controls_same_cfg_projection(self):
        # Run the original behavioral assertions against THIS new native lib.
        view=legacy.DeclarationReader()
        for name in ('lib','work','header','master','values'):
            setattr(view,name,getattr(self,name))
        view.test_complete_header_single_cfg_all_four_sequences_and_interning()
        view.test_all_templates_real_reader_cfg_and_matcher_bind_original_row()
        view.test_all_exact_connections_and_controls_after_full_templates()

    def test_parameter_capacity_rejects_atomically_without_truncation(self):
        c,t=self.compile(self.header_for('精确',['精确 => start value='+'x'*257]))
        out=Prepared(); C.memset(C.byref(out),0x55,C.sizeof(out)); before=bytes(out)
        self.assertEqual(self.lib.decl_expr_prepare_control(t,b'demo.sh','精确'.encode(),C.byref(out)),-2)
        self.assertEqual(bytes(out),before)

    def test_parameter_256_bytes_succeeds_and_four_refs_map_without_reparse(self):
        c,t=self.compile(self.header_for('精确',['精确 => start value='+'x'*256]))
        self.assertEqual(self.prepare(t,'精确')[1],{'value':'x'*256})
        expr='甲{a}乙{b}丙{c}丁{d}戊'
        c,t=self.compile(self.header_for(expr,[expr+' => start one={a} two={b} three={c} four={d}']))
        self.assertEqual(self.prepare(t,'甲一乙二丙三丁四戊')[1],
                         {'one':'一','two':'二','three':'三','four':'四'})
        c,t=self.compile(self.header_for('播放{query}'))
        self.assertEqual(self.prepare(t,'播放'+'😀'*64)[1],{'value':'😀'*64})

    def test_complete_1024_candidates_keep_tail_and_overflow_rejects_atomically(self):
        words=['x'+str(i).zfill(4) for i in range(1024)]
        expr='|'.join(words)
        raw=self.header_for(expr,[expr+' => start'],official=','.join(words))
        c,t=self.compile(raw)
        self.assertEqual([self.lib.decl_test_count(t,s) for s in range(4)],[1024]*4)
        for s in range(4):
            r,b,values=self.match(t,s,words[-1])
            self.assertEqual((r.kind,r.index,b,values),(1,1023,-1,{}))
        self.assertEqual(self.prepare(t,words[-1])[0].op,b'start')
        overflow=expr+'|overflow'
        out=self.cfg(); before=bytes(out)
        self.assertEqual(self.read(self.header_for(overflow,[overflow+' => start'],
                                 official=','.join(words+['overflow'])),out=out)[0],-2)
        self.assertEqual(bytes(out),before)

    def test_multi_app_control_scopes_never_share_mappings(self):
        raw=('# LX06-PHONE-APPS: first,second\n'
             '# LX06-FIRST-CTL: (播放 OR 点播){query} => first value={query}\n'
             '# LX06-SECOND-CTL: (播放 OR 点播){query} => second other={query}\n').encode()
        rc,c=self.read(raw); self.assertEqual(rc,0)
        for app,key in [('first','value'),('second','other')]:
            t=self.bank(); self.assertEqual(self.lib.decl_compile(c,app.encode(),t),0)
            p,params=self.prepare(t,'点播示例')
            self.assertEqual((p.op,params),(app.encode(),{key:'示例'}))

    def test_native_allocation_refusals_preserve_table_and_preparation_outputs(self):
        c,t=self.compile(self.header_for('(播放 OR 点播){query}'))
        bank=self.bank(); before=bytes(bank)
        self.lib.decl_test_fault(103)
        try:
            self.assertEqual(self.lib.decl_compile(c,b'demo',bank),-2)
            self.assertEqual(bytes(bank),before)
            out=Prepared(); C.memset(C.byref(out),0x5a,C.sizeof(out)); saved=bytes(out)
            self.assertEqual(self.lib.decl_expr_prepare_control(t,b'demo.sh','点播示例'.encode(),C.byref(out)),-2)
            self.assertEqual(bytes(out),saved)
        finally: self.lib.decl_test_fault(0)

    def test_closed_invalid_fd_utf8_and_truncated_header_keep_cfg(self):
        out=self.cfg(); before=bytes(out)
        raw=self.header_for('(播放 OR 点播){query}')
        for mode in (3,4,5,6,7,8,9,101,102):
            self.assertLess(self.read(raw,fault=mode,out=out)[0],0)
            self.assertEqual(bytes(out),before)
        for broken in (raw+b'\0',raw+b'\xff',raw.rstrip(b'\n')):
            self.assertLess(self.read(broken,out=out)[0],0)
            self.assertEqual(bytes(out),before)

    def test_shared_rhs_cannot_borrow_unselected_or_drop_condition_capture(self):
        rows=['呼叫{name} OR 拨打{who} => dial recipient={name}',
              '呼叫{name} OR 精确 => dial recipient={name}',
              '(呼叫{name}) AND (呼叫{who}) => dial recipient={name}',
              '呼叫{name}|拨打{who} => dial recipient={name}']
        for row in rows:
            out=self.cfg(); before=bytes(out)
            self.assertLess(self.read(self.header_for('精确',[row]),out=out)[0],0)
            self.assertEqual(bytes(out),before)

    def test_new_fixture_guard_required_and_no_undefined_symbols(self):
        flags=[f for f in self.flags if f!='-DLX06_REV12_DECLARATION_FIXTURE']
        p=subprocess.run([*flags,'-c',str(self.work/'ctl-config.c'),'-o',str(self.work/'no.o')],capture_output=True)
        self.assertNotEqual(p.returncode,0)
        self.assertIn(b'fixture-only',p.stderr)

    def test_repeated_native_cfg_mapping_and_original_window_sanitizers(self):
        sources=[str(self.work/n) for n in ('ctl-config.c','test-expression-declaration.c','listen-window.c')]
        for name,extra in (('expression-runner',[]),('expression-asan',['-O1','-g','-no-pie',
                           '-fsanitize=address,undefined','-fno-omit-frame-pointer'])):
            p=subprocess.run([*self.flags,*extra,*sources,'-o',str(self.work/name)],capture_output=True)
            self.assertEqual(p.returncode,0,p.stderr.decode())
            p=subprocess.run([str(self.work/name)],capture_output=True,
                             env={**os.environ,'ASAN_OPTIONS':'detect_leaks=1:halt_on_error=1',
                                  'UBSAN_OPTIONS':'halt_on_error=1'})
            self.assertEqual((p.returncode,p.stderr),(0,b''),p.stderr.decode())
            self.assertIn(b'100 cfg/override/projection/map/window cycles',p.stdout)


if __name__=='__main__': unittest.main()

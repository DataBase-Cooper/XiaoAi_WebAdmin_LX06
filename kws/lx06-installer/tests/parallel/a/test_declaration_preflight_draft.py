"""Full native projection -> original analysis policy, with real C witnesses."""
import ctypes as C
from dataclasses import replace
import json
import os
import subprocess
import unittest

import test_declaration_reader_draft as reader
import declaration_preflight_draft as analysis
import preflight_draft as legacy
from settings_draft import Invalid


class DeclarationPreflight(unittest.TestCase):
    run_patch = classmethod(reader.DeclarationReader.run_patch.__func__)
    build = classmethod(reader.DeclarationReader.build.__func__)
    cfg = reader.DeclarationReader.cfg
    bank = reader.DeclarationReader.bank
    read = reader.DeclarationReader.read
    compile = reader.DeclarationReader.compile

    @classmethod
    def setUpClass(cls):
        reader.DeclarationReader.setUpClass.__func__(cls)
        for name in ('declaration-analysis.c', 'matcher-preflight.c'):
            (cls.work/name).write_bytes((reader.DRAFT/name).read_bytes())
        # Existing test reader already includes the one matcher TU. Replace
        # that inclusion in a private wrapper, retaining original test helpers.
        wrapper = (cls.work/'test-declaration-reader.c').read_text().replace(
            '#include "declaration-reader.c"', '#include "declaration-analysis.c"')
        (cls.work/'analysis-wrapper.c').write_text(wrapper)
        cls.flags.extend(['-Wno-unused-function', '-DLX06_REV11_ANALYSIS_FIXTURE', '-DLX06_PREFLIGHT_DRAFT_FIXTURE',
                          '-I'+str(reader.ROOT/'kws/lx06-installer/hooks/wakeword')])
        cls.sources = [str(cls.work/'ctl-config.c'), str(cls.work/'analysis-wrapper.c'),
                       str(reader.ROOT/'kws/lx06-installer/hooks/wakeword/wake_pinyin.c')]
        cls.build('analysis.so', ['-shared', '-fPIC', '-Wl,-z,defs'])
        # Bind original parser/reader functions on this very same SO, not the
        # old reader SO that lacks the introspection symbols.
        cls.lib = C.CDLL(str(cls.work/'analysis.so'))
        for name in ('decl_test_cfg_size', 'decl_test_table_size'):
            getattr(cls.lib,name).restype = C.c_size_t
        cls.lib.decl_read_fd.argtypes = [C.c_int,C.c_void_p]
        cls.lib.decl_compile.argtypes = [C.c_void_p,C.c_char_p,C.c_void_p]
        cls.lib.decl_test_override.argtypes = [C.c_void_p,C.c_char_p,C.c_char_p,C.c_void_p]
        cls.owner = analysis.NativeProjectionOwner(cls.work/'analysis.so')

    def setUp(self):
        self.lib.decl_test_fault(0)

    def capture(self, raw=None, script='private-script', override=None):
        c,t = self.compile(raw)
        if override:
            nxt = self.cfg()
            self.assertEqual(self.lib.decl_test_override(c,override[0].encode(),override[1].encode(),nxt),0)
            c=nxt
            self.assertEqual(self.lib.decl_compile(c,b'qishui',t),0)
        return self.owner.capture(t,c,script)

    def report(self, projections, **kwargs):
        return analysis.preflight(projections,(),self.owner,**kwargs)

    def test_all_four_domains_and_native_ctl_rows_survive_input_lifetime(self):
        p=self.capture()
        self.assertEqual([len(s) for s in p.scopes],[280,280,224,292])
        self.assertEqual(p.scopes[3][-1][:2],(286,1))
        # native cfg/table have already been freed by capture's caller.
        self.assertEqual(self.owner.resolve('点播晴天',[(p.script,r,s) for r,a,s in p.scopes[0]]),(2,223))
        self.assertEqual(self.owner.resolve('点播晴天',[(p.script,r,s) for r,a,s in p.scopes[3]])[0],2)

    def test_complete_rev11_analysis_all_domains_no_128_truncation(self):
        p=self.capture()
        report=self.report([p])
        self.assertTrue(report['saveable'])
        self.assertFalse(report['runtime_authorized'])
        self.assertFalse(report['complete'])  # dynamic pronunciation remains unknown
        self.assertNotIn('pair_analysis_unchecked',[i['kind'] for i in report['issues']])
        fields={loc['field'] for i in report['issues'] for loc in i['locations']}
        self.assertEqual(fields,{'official','local','play','ctl_rows'})
        self.assertTrue(any(loc['row']>=223 for i in report['issues'] for loc in i['locations']))
        raw=json.dumps(report,ensure_ascii=False)
        for private in ('private-script','qishui','晴天','artist','query'):
            self.assertNotIn(private,raw)

    def test_last_native_template_cross_script_conflict_uses_original_runtime(self):
        p=self.capture()
        last=p.scopes[0][223]
        q=self.capture(b'# LX06-PHONE-APPS: qishui\n# LX06-EXIT-QISHUI: done\n'
                       +('# 小爱通道唤醒词: '+last[2]+'\n').encode(),script='other')
        report=self.report([p,q])
        found=[i for i in report['issues'] if i['kind']=='cross_script_duplicate'
               and any(l['row']==223 and l['field']=='official' for l in i['locations'])]
        self.assertTrue(found)
        self.assertTrue(all(i['severity']=='warning' for i in found))
        candidates=[(p.script,r,s) for r,a,s in p.scopes[0]]+[(q.script,0,last[2])]
        self.assertEqual(self.owner.resolve('点播晴天',candidates)[0],3)
        q=self.capture(('# LX06-PHONE-APPS: qishui\n# 小爱通道唤醒词: 点{query}天\n').encode(),script='other')
        report=self.report([p,q])
        found=[i for i in report['issues'] if i['kind']=='cross_script_template_overlap'
               and any(l['row']==223 for l in i['locations'])]
        self.assertTrue(found)
        self.assertTrue(all(i['runtime']=='reject' for i in found))
        self.assertEqual(self.owner.resolve('点播天',[(p.script,r,s) for r,a,s in p.scopes[0]]+
                                           [(q.script,0,q.scopes[0][0][2])])[0],3)

    def test_same_script_ctl_collisions_are_errors_and_cross_script_ctl_is_independent(self):
        p=self.capture(override=('LX06-QISHUI-BARGEIN','点播{query}'))
        report=self.report([p])
        bad=[i for i in report['issues'] if i['kind']=='duplicate_phrase']
        self.assertTrue(any(i['severity']=='error' and any(l['field']=='bargein' for l in i['locations']) for i in bad))
        self.assertFalse(report['saveable'])
        small=b'# LX06-PHONE-APPS: qishui\n# LX06-EXIT-QISHUI: done\n# LX06-QISHUI-CTL: next => run\n'
        report=self.report([self.capture(small,'a'),self.capture(small,'b')])
        self.assertTrue(report['saveable'])
        self.assertFalse(any(i['kind'].startswith('cross_script') for i in report['issues']))

    def test_current_empty_channel_override_remains_empty(self):
        p=self.capture(override=('LX06-LOCAL-CHANNEL',''))
        self.assertEqual([len(s) for s in p.scopes],[280,0,224,292])
        report=self.report([p],pair_budget=1)
        self.assertFalse(report['complete'])
        self.assertIn('pair_analysis_unchecked',[i['kind'] for i in report['issues']])

    def test_budget_refusal_and_pending_do_not_claim_complete_analysis(self):
        p=self.capture()
        for budget in (0,-1,True,1000001):
            with self.assertRaisesRegex(Invalid,'analysis_pair_budget'):
                self.report([p],pair_budget=budget)
        report=self.report([p],pair_budget=1,state_budget=1)
        self.assertFalse(report['complete'])
        self.assertFalse(report['runtime_authorized'])
        self.assertTrue(report['saveable'])  # warnings/pending are not authorization
        partial=next(i for i in report['issues'] if i['kind']=='pair_analysis_unchecked')
        self.assertEqual(partial['examined_pairs'],1)
        self.assertGreater(partial['total_pairs'],100000)
        with self.assertRaisesRegex(Invalid,'analysis_budget'):
            self.report([p],state_budget=0)

    def test_aggregate_capacity_duplicate_app_and_inconsistent_channels_refuse(self):
        p=self.capture()
        with self.assertRaisesRegex(Invalid,'duplicate_app_view'):
            self.report([p,p])
        q=replace(p,app='another',scopes=((),*p.scopes[1:]))
        with self.assertRaisesRegex(Invalid,'inconsistent_channel_view'):
            self.report([p,q])
        with self.assertRaisesRegex(Invalid,'candidate_capacity'):
            self.report([replace(p,script=str(i)) for i in range(4)])
        with self.assertRaisesRegex(Invalid,'candidate_capacity'):
            self.owner.resolve('x',[('a',i,'x') for i in range(1025)])

    def test_capture_requires_exact_effective_owner_and_original_order(self):
        c,t=self.compile()
        other=self.cfg()
        with self.assertRaisesRegex(Invalid,'analysis_source'):
            self.owner.capture(t,other,'fixture')
        self.assertEqual(self.owner.lib.da_owned(None,c),0)
        self.assertEqual(self.owner.lib.da_control(t,3),None)
        self.assertEqual(self.owner.lib.da_count(t,4),C.c_size_t(-1).value)
        p=self.owner.capture(t,c,'fixture')
        self.assertEqual([x[2] for x in p.scopes[0]],self.values['小爱通道唤醒词'].split(','))
        aliases=[x for x in p.scopes[3] if x[0]==0]
        self.assertEqual([x[1] for x in aliases],list(range(len(aliases))))

    def test_complete_native_protected_wake_and_intersection_budget_at_tail(self):
        raw=self.header+('# LX06-QISHUI-BARGEIN: 小爱同学\n').encode()
        p=self.capture(raw)
        report=self.report([p])
        self.assertFalse(report['saveable'])
        self.assertTrue(any(i['kind']=='protected_name' and
                            i['locations'][0]['field']=='bargein' for i in report['issues']))
        p=self.capture(('# LX06-PHONE-APPS: qishui\n# LX06-LOCAL-CHANNEL: a{query}|{query}a\n').encode())
        report=self.report([p],state_budget=1)
        self.assertIn('intersection_unchecked',[i['kind'] for i in report['issues']])
        self.assertFalse(report['complete'])

    def test_legacy_capacity_stays_128_and_ffi_owner_is_single_matcher(self):
        old=legacy.NativeOwner(self.work/'analysis.so')
        with self.assertRaisesRegex(Invalid,'candidate_capacity'):
            old.resolve('x',[('a',i,'x') for i in range(129)])
        p=self.capture()
        self.assertEqual(self.owner.resolve('点播晴天',[(p.script,r,s) for r,a,s in p.scopes[2]]),(2,223))
        symbols=subprocess.run(['nm','-D','--defined-only',str(self.work/'analysis.so')],capture_output=True,check=True).stdout
        self.assertEqual(symbols.count(b' lx06_template_match\n'),1)

    def test_fixture_macro_required(self):
        for macro in ('LX06_REV11_ANALYSIS_FIXTURE','LX06_PREFLIGHT_DRAFT_FIXTURE'):
            flags=[f for f in self.flags if f!='-D'+macro]
            p=subprocess.run([*flags,*self.sources,'-shared','-fPIC','-o',str(self.work/'refuse.so')],capture_output=True)
            self.assertNotEqual(p.returncode,0)
            self.assertIn(b'fixture-only',p.stderr)

    def test_native_normal_and_sanitized_accessor_full_matcher_boundaries(self):
        path=self.work/'complete-header.txt'
        path.write_bytes(self.header)
        runner=self.work/'test-declaration-analysis.c'
        runner.write_bytes((reader.DRAFT/runner.name).read_bytes())
        for target,flags in (('analysis-runner',[]),('analysis-sanitized',
              ['-O1','-g','-fsanitize=address,undefined','-fno-omit-frame-pointer','-fno-pie','-no-pie'])):
            self.build(target,[*flags,str(runner),'-I'+str(self.work)])
            env=dict(os.environ,ASAN_OPTIONS='detect_leaks=1:halt_on_error=1',UBSAN_OPTIONS='halt_on_error=1')
            p=subprocess.run([str(self.work/target),str(path)],capture_output=True,env=env)
            self.assertEqual(p.returncode,0,p.stderr.decode())
            self.assertEqual(p.stderr,b'')
            self.assertIn(b'240 full-list matcher calls',p.stdout)


if __name__=='__main__':
    unittest.main()

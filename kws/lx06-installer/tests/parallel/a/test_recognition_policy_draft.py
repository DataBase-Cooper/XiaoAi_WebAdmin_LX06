"""rev12 typed policy -> SAME effective declarations -> original C matcher."""
import ctypes as C
import os
import subprocess
import unittest

import test_expression_declaration_draft as prior
DRAFT, Result = prior.DRAFT, prior.Result


class Channel(C.Structure):
    _fields_=[('mode',C.c_int),('dispatch',C.c_int),('connection',C.c_char_p),('prompt',C.c_char_p)]


class Settings(C.Structure):
    _fields_=[('fixed',C.c_int),('regex',C.c_int),('model',C.c_int),('present',C.c_int),
              ('official',Channel),('local',Channel)]


class Effective(C.Structure):
    _fields_=[('paths',C.c_uint*4),('official',C.c_int),('local',C.c_int),('dispatch',C.c_int)]


class Recognition(C.Structure):
    _fields_=[('status',C.c_int),('branch',C.c_int),('match',Result)]


Ready=C.CFUNCTYPE(C.c_int,C.c_void_p,C.c_int,C.POINTER(Channel))


class RecognitionPolicy(unittest.TestCase):
    cfg=prior.ExpressionDeclaration.cfg
    bank=prior.ExpressionDeclaration.bank
    read=prior.ExpressionDeclaration.read
    build=prior.ExpressionDeclaration.__dict__['build']
    run_patch=prior.ExpressionDeclaration.__dict__['run_patch']

    @classmethod
    def setUpClass(cls):
        prior.ExpressionDeclaration.setUpClass.__func__(cls)
        for name in ('recognition-policy.h','recognition-policy.inc','test-recognition-policy.c'):
            (cls.work/name).write_bytes((DRAFT/name).read_bytes())
        cls.flags+=['-DLX06_REV12_RECOGNITION_FIXTURE']
        cls.sources=[str(cls.work/n) for n in ('ctl-config.c','test-recognition-policy.c')]
        cls.build('recognition.so',['-shared','-fPIC','-Wl,-z,defs'])
        old=cls.lib; cls.lib=C.CDLL(str(cls.work/'recognition.so'))
        for name in ('decl_test_cfg_size','decl_test_table_size','decl_test_count','decl_test_used',
                     'decl_read_fd','cfg_parse','cfg_value','cfg_ctl_row','decl_compile','decl_ctl_row',
                     'decl_candidate','decl_match','decl_test_override','lx06_template_match'):
            a=getattr(old,name);b=getattr(cls.lib,name);b.argtypes=a.argtypes;b.restype=a.restype
        cls.lib.rec_defaults.argtypes=[C.POINTER(Settings)]
        cls.lib.rec_validate.argtypes=[C.c_void_p,C.POINTER(Settings),Ready,C.c_void_p,C.POINTER(Effective)]
        cls.lib.rec_match.argtypes=[C.c_void_p,C.POINTER(Settings),Ready,C.c_void_p,C.c_int,
                                    C.c_char_p,C.c_char_p,C.POINTER(Recognition)]
        cls.lib.rec_test_reset.argtypes=[C.c_int]

    def setUp(self):
        self.lib.decl_test_fault(0);self.lib.rec_test_reset(0)
        self.checks=[];self.models={-1:1,0:1,1:1,2:1,3:1}
        def ready(ctx,scope,channel):
            self.checks.append((scope,None if not channel else (channel.contents.connection,channel.contents.prompt)))
            return self.models.get(scope,0)
        self.ready=Ready(ready)

    def settings(self,mask=3,present=0):
        s=Settings();self.lib.rec_defaults(C.byref(s))
        s.fixed=bool(mask&1);s.regex=bool(mask&2);s.model=bool(mask&4);s.present=present
        return s

    def table(self,phrases='暂停|(播放 OR 我要听){query}',rows=None):
        rows=rows if rows is not None else ['暂停 => pause','(播放 OR 我要听){query} => play value={query}']
        raw=('# LX06-PHONE-APPS: demo\n# 小爱通道唤醒词: '+phrases.replace('|',',')+
             '\n# LX06-LOCAL-CHANNEL: '+phrases+'\n# LX06-DEMO-PLAY-TPL: '+phrases+'\n'+
             ''.join('# LX06-DEMO-CTL: '+r+'\n' for r in rows)).encode()
        rc,c=self.read(raw);self.assertEqual(rc,0)
        t=self.bank();self.assertEqual(self.lib.decl_compile(c,b'demo',t),0)
        return c,t

    def validate(self,t,s,expected=0):
        e=Effective();C.memset(C.byref(e),0x5a,C.sizeof(e));before=bytes(e)
        rc=self.lib.rec_validate(t,C.byref(s),self.ready,None,C.byref(e))
        self.assertEqual(rc,expected)
        if rc:self.assertEqual(bytes(e),before)
        return e

    def match(self,t,s,text,scope=3,expected=0):
        r=Recognition();C.memset(C.byref(r),0x5a,C.sizeof(r));before=bytes(r)
        rc=self.lib.rec_match(t,C.byref(s),self.ready,None,scope,b'demo.sh',
                              text if isinstance(text,bytes) else text.encode(),C.byref(r))
        self.assertEqual(rc,expected)
        if rc:self.assertEqual(bytes(r),before)
        return r

    def model_channel(self,s,local=False):
        ch=s.local if local else s.official
        ch.mode=2;ch.connection=b'example';ch.prompt=b'Example prompt'

    def test_defaults_and_legacy_migration_do_not_mutate_cfg(self):
        c,t=self.table();s=self.settings();before=(bytes(c),bytes(t),bytes(s))
        e=self.validate(t,s)
        self.assertEqual((list(e.paths),e.official,e.local,e.dispatch),([3,3,3,3],1,1,1))
        self.assertEqual((bytes(c),bytes(t),bytes(s)),before);self.assertEqual(self.checks,[])

    def test_empty_legacy_local_is_direct_and_off(self):
        c,t=self.table('',[]);e=self.validate(t,self.settings())
        self.assertEqual((list(e.paths),e.dispatch),([0,0,0,0],0))

    def test_all_seven_nonempty_global_combinations(self):
        c,t=self.table()
        for mask in range(1,8):
            with self.subTest(mask=mask):
                s=self.settings(mask,1)
                e=self.validate(t,s);self.assertEqual(list(e.paths),[0,0,mask&3,mask])

    def test_all_disabled_rejects_and_retains_outputs(self):
        c,t=self.table();self.validate(t,self.settings(0),-1)

    def test_flags_are_strict_booleans(self):
        c,t=self.table()
        for key in ('fixed','regex','model','present'):
            s=self.settings();setattr(s,key,2);self.validate(t,s,-1)

    def test_both_channels_off_are_allowed(self):
        c,t=self.table();s=self.settings(1,1);e=self.validate(t,s)
        self.assertEqual(list(e.paths),[0,0,1,1])
        self.assertEqual(self.match(t,s,'暂停',0).status,0)

    def test_off_retains_archived_contents_but_derives_direct(self):
        c,t=self.table();s=self.settings(3,1);s.local.dispatch=1
        s.local.connection=b'old';s.local.prompt=b'\xff'
        saved=bytes(s);e=self.validate(t,s)
        self.assertEqual((e.local,e.dispatch,e.paths[1]),(0,0,0));self.assertEqual(bytes(s),saved)

    def test_independent_modes_and_model_excludes_regex(self):
        c,t=self.table();s=self.settings(7,1);s.local.mode=1;self.model_channel(s)
        e=self.validate(t,s);self.assertEqual(list(e.paths),[5,3,3,7])
        self.assertEqual(self.match(t,s,'我要听示例',0).status,4)
        self.assertEqual(self.match(t,s,'我要听示例',1).status,2)

    def test_model_without_regex_content_is_valid(self):
        c,t=self.table('',[]);s=self.settings(7,1);self.model_channel(s,True)
        e=self.validate(t,s);self.assertEqual((e.local,e.dispatch,e.paths[1]),(2,1,4))

    def test_empty_model_is_off_and_direct(self):
        c,t=self.table();s=self.settings(3,1);s.local.mode=2;s.local.dispatch=1
        s.local.connection=b' \t';s.local.prompt=b'\r\n'
        e=self.validate(t,s);self.assertEqual((e.local,e.dispatch),(0,0))

    def test_unicode_whitespace_model_content_is_empty(self):
        c,t=self.table();s=self.settings(7,1);self.model_channel(s,True)
        s.local.connection='\u3000\u00a0\u2009'.encode();s.local.prompt='\u2028\u202f'.encode()
        e=self.validate(t,s);self.assertEqual((e.local,e.paths[1]),(0,0))

    def test_partial_model_contents_reject_whole_proposal(self):
        c,t=self.table()
        for conn,prompt in [(b'example',None),(None,b'prompt'),(b'example',b'  ')]:
            s=self.settings(7,1);self.model_channel(s);s.official.connection=conn;s.official.prompt=prompt
            self.validate(t,s,-1)

    def test_enabled_model_requires_global_switch_and_owner_chain(self):
        c,t=self.table();s=self.settings(3,1);self.model_channel(s);self.validate(t,s,-1)
        s.model=1;self.models[0]=0;self.validate(t,s,-1)
        self.models[0]=-1;self.validate(t,s,-1)
        self.models[0]=2;self.validate(t,s,-1)

    def test_model_only_requires_complete_global_chain(self):
        c,t=self.table();s=self.settings(4,1);self.models[-1]=0
        self.validate(t,s,-1);self.models[-1]=1;self.validate(t,s)

    def test_disable_last_connection_rechecks_all_entries(self):
        c,t=self.table();s=self.settings(7,1);self.model_channel(s,True);self.validate(t,s)
        self.models[1]=0;self.validate(t,s,-1)
        s.local.mode=0;e=self.validate(t,s);self.assertEqual(e.paths[1],0)

    def test_only_fixed_regex_channel_requires_actual_fixed_rows(self):
        c,t=self.table('(播放 OR 我要听){query}',['(播放 OR 我要听){query} => play value={query}'])
        self.validate(t,self.settings(1),-1)
        c,t=self.table('暂停',['暂停 => pause']);e=self.validate(t,self.settings(1))
        self.assertEqual(list(e.paths),[1,1,1,1])

    def test_auxiliary_play_templates_do_not_disable_fixed_connections(self):
        raw=('# LX06-PHONE-APPS: demo\n# 小爱通道唤醒词: 放歌,播放{query}\n'
             '# LX06-LOCAL-CHANNEL: 放歌|播放{query}\n# LX06-DEMO-PLAY-TPL: 播放{query}\n'
             '# LX06-DEMO-CTL: 放歌 => resume\n').encode()
        rc,c=self.read(raw);self.assertEqual(rc,0);t=self.bank()
        self.assertEqual(self.lib.decl_compile(c,b'demo',t),0)
        e=self.validate(t,self.settings(1));self.assertEqual(list(e.paths),[1,1,0,1])
        self.assertEqual(self.match(t,self.settings(1),'放歌',1).status,2)
        self.assertEqual(self.match(t,self.settings(1),'播放示例',2).status,0)

    def test_owner_checks_only_relevant_scopes_with_resolved_prompt(self):
        c,t=self.table();s=self.settings(7,1);self.model_channel(s,True)
        self.validate(t,s)
        self.assertEqual(self.checks,[(1,(b'example',b'Example prompt')),(3,None)])

    def test_regex_disabled_never_treats_slotless_expression_as_fixed(self):
        c,t=self.table('暂停|(开始 OR 继续)',['暂停 => pause','(开始 OR 继续) => resume'])
        s=self.settings(1);self.assertEqual(self.match(t,s,'开始').status,1)
        self.assertEqual(self.match(t,s,'暂停').status,2)

    def test_filtered_indices_branch_and_original_capture_are_preserved(self):
        c,t=self.table();s=self.settings(2)
        self.lib.rec_test_reset(0);r=self.match(t,s,'我要听 A B，C！')
        self.assertEqual((r.status,r.match.index,r.branch),(2,1,1))
        self.assertEqual(r.match.vars[0].value.decode(),'A B，C');self.assertEqual(self.lib.rec_test_calls(),1)

    def test_fixed_stops_before_regex_or_model_pending(self):
        c,t=self.table();s=self.settings(7,1);self.model_channel(s)
        r=self.match(t,s,'暂停',0);self.assertEqual((r.status,r.match.kind,r.branch),(2,1,-1))
        self.assertEqual(self.lib.rec_test_calls(),1)

    def test_disabled_fixed_is_preserved_and_restored(self):
        c,t=self.table();saved=(bytes(c),bytes(t));s=self.settings(2)
        self.assertEqual(self.match(t,s,'暂停').status,1);s.fixed=1
        self.assertEqual(self.match(t,s,'暂停').status,2);self.assertEqual((bytes(c),bytes(t)),saved)

    def test_only_model_never_runs_deterministic_matcher(self):
        c,t=self.table();s=self.settings(4,1)
        r=self.match(t,s,'暂停');self.assertEqual((r.status,r.match.kind,r.branch),(4,0,-1))
        self.assertEqual(self.lib.rec_test_calls(),0)

    def test_incomplete_stops_without_model_fallback(self):
        c,t=self.table();s=self.settings(7,1)
        r=self.match(t,s,'播放');self.assertEqual((r.status,r.match.kind),(3,4))

    def test_unavailable_model_never_enables_disabled_regex(self):
        c,t=self.table();s=self.settings(5,1);self.models[3]=0
        self.assertEqual(self.match(t,s,'我要听示例').status,1)
        self.assertEqual(self.match(t,s,'暂停').status,2)

    def test_invalid_scope_and_allocation_failures_keep_output(self):
        c,t=self.table();s=self.settings();self.match(t,s,'暂停',-1,-1)
        for at in range(1,7):
            self.lib.rec_test_reset(at);self.match(t,s,'暂停',expected=-2)
        self.lib.rec_test_reset(0)

    def test_invalid_model_content_and_unknown_mode_reject(self):
        c,t=self.table()
        for content in (b'\xff',b'x'*8193):
            s=self.settings(7,1);self.model_channel(s);s.official.prompt=content;self.validate(t,s,-1)
        for mode in (-1,3):
            s=self.settings(3,1);s.official.mode=mode;self.validate(t,s,-1)

    def test_model_only_rejects_invalid_utf8_and_original_text_overflow(self):
        c,t=self.table();s=self.settings(4,1)
        self.match(t,s,b'\xff',expected=-1);self.match(t,s,b'a'*513,expected=-2)
        self.assertEqual(self.lib.rec_test_calls(),0)

    def test_full_1024_candidates_keep_last_original_index(self):
        fixed=['item'+str(i) for i in range(1023)]
        phrases='|'.join([*fixed,'(播放 OR 我要听){query}'])
        c,t=self.table(phrases,['|'.join(fixed)+' => perform',
                               '(播放 OR 我要听){query} => play value={query}'])
        self.assertEqual(self.lib.decl_test_count(t,3),1024)
        r=self.match(t,self.settings(2),'我要听示例')
        self.assertEqual((r.status,r.match.index,r.branch),(2,1023,1))
        r=self.match(t,self.settings(1),'item999')
        self.assertEqual((r.status,r.match.index,r.branch),(2,999,-1))

    def test_normal_and_sanitizer_policy_cycles(self):
        for name,flags in [('recognition-run',[]),('recognition-san',['-O1','-g','-no-pie',
                   '-fsanitize=address,undefined','-fno-omit-frame-pointer'])]:
            self.build(name,['-DREC_RUNNER',*flags])
            p=subprocess.run([str(self.work/name)],capture_output=True,
                 env={**os.environ,'ASAN_OPTIONS':'detect_leaks=1:halt_on_error=1','UBSAN_OPTIONS':'halt_on_error=1'})
            self.assertEqual((p.returncode,p.stderr),(0,b''),p.stderr.decode())
            self.assertIn(b'700 nonempty combinations',p.stdout)

    def test_fixture_macro_required(self):
        source=self.work/'recognition-macro.c';source.write_text('#include "recognition-policy.h"\n')
        p=subprocess.run(['gcc','-fsyntax-only','-I',str(self.work),str(source)],capture_output=True)
        self.assertNotEqual(p.returncode,0);self.assertIn(b'recognition policy is fixture-only',p.stderr)


if __name__=='__main__':unittest.main()

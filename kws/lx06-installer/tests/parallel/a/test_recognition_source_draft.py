"""Same retained record recognition switches in original guarded CTL WINDOW."""
import ctypes as C
import fcntl
import json
import os
import subprocess
import unittest

import test_expression_source_draft as prior
DRAFT=prior.DRAFT


class RecognitionSource(prior.ExpressionSource):
    @classmethod
    def setUpClass(cls):
        prior.ExpressionSource.setUpClass.__func__(cls)
        for name in ('recognition-policy.h','recognition-policy.inc','recognition-record.inc',
                     'recognition-window.h','recognition-source.inc','test-recognition-source.c'):
            (cls.work/name).write_bytes((DRAFT/name).read_bytes())
        cls.run_patch(DRAFT/'rev12-recognition-window.patch')
        cls.wrapper.write_text(cls.wrapper.read_text()+'\n#include "test-recognition-source.c"\n')
        cls.command+=['-DLX06_REV12_RECOGNITION_FIXTURE','-DLX06_RECOGNITION_RECORD_FIXTURE',
                      '-DLX06_RECOGNITION_WINDOW_FIXTURE','-DLX06_RECOGNITION_SOURCE_FIXTURE']
        old=cls.lib;cls.expression_runners=[]
        for name,flags in (('recognition-source.so',['-shared','-fPIC','-Wl,-z,defs']),
            ('recognition-source-runner',['-DREC_SOURCE_RUNNER']),
            ('recognition-source-sanitized',['-DREC_SOURCE_RUNNER','-O1','-g',
                '-fsanitize=address,undefined','-fno-omit-frame-pointer','-fno-pie','-no-pie'])):
            p=subprocess.run([*cls.command,*flags,'-o',str(cls.work/name)],capture_output=True)
            if p.returncode:raise AssertionError(p.stderr.decode())
            if name.endswith('.so'):cls.lib=C.CDLL(str(cls.work/name))
            else:cls.expression_runners.append(cls.work/name)
        for name,fn in old.__dict__.items():
            if isinstance(fn,C._CFuncPtr):
                getattr(cls.lib,name).argtypes=fn.argtypes;getattr(cls.lib,name).restype=fn.restype
        # Reuse historical source assertions on the NEW real recognition path.
        for name in ('prepare','release','reset','fault','poll','feed','prompt','take'):
            original=getattr(old,'es_'+name);new=getattr(cls.lib,'rw_'+name)
            new.argtypes=original.argtypes;new.restype=original.restype
            setattr(cls.lib,'es_'+name,new)
        cls.lib.rw_policy.argtypes=[C.c_int,C.c_int]
        cls.lib.rw_stat.argtypes=[C.c_int]

    def setUp(self):
        super().setUp()
        self.header=('# LX06-PHONE-APPS: demo\n# LX06-OFFICIALWAKEUP: on\n'
            '# LX06-DEMO-CTL: 暂停 => pause\n'
            '# LX06-DEMO-CTL: (播放 OR 我要听){query}|点播{query} => play value={query}\n').encode()
        self.put(self.script,self.header+b'exit 2\n')

    def policy(self,obj,ctl=None):
        record={'opaque':'fixture_private','fixture_rec':json.dumps(obj,ensure_ascii=False)}
        if ctl is not None:record['lx06_ctl_v1']=json.dumps({'LX06-DEMO-CTL':ctl},ensure_ascii=False)
        self.put(self.record,json.dumps(record,ensure_ascii=False).encode())

    def test_disabled_fixed_cannot_hit_and_regex_keeps_original_candidate_index(self):
        self.policy({'recognition':{'fixed_enabled':False}})
        self.prepare();self.assertEqual(self.final('暂停')[1].status,4)
        self.assertEqual(self.lib.rw_stat(0),1);self.assertLess(self.lib.es_take(3,4),0)
        self.lib.es_reset();self.prepare();out=self.final()[1]
        self.assertEqual((out.status,out.match.index,out.branch),(1,1,1))
        self.assertEqual(self.lib.es_take(3,4),0)
        self.assertEqual(self.saved()[2],{'value':'A B，C'})
        self.assertEqual(self.stats()[-1],1)

    def test_disabled_regex_cannot_match_but_fixed_still_executes(self):
        self.policy({'recognition':{'regex_enabled':False}})
        self.prepare();out=self.final()[1];self.assertEqual(out.status,4)
        self.assertEqual(self.stats()[:4],(0,1,1,0))
        self.lib.es_reset();self.prepare();self.assertEqual(self.final('暂停')[1].status,1)
        self.assertEqual(self.lib.es_take(3,4),0);self.assertEqual(self.saved()[1].op,b'pause')

    def test_policy_and_ctl_overlay_come_from_one_record_and_preserve_raw_values(self):
        self.policy({'recognition':{'fixed_enabled':False}},
            '(呼叫 OR 拨打){query} => dial recipient={query}')
        raw=self.record.read_bytes();ino=self.record.stat().st_ino
        self.prepare(source=b'local');out=self.final('拨打 A => B，C！')[1]
        self.assertEqual((out.status,out.match.index,out.branch),(1,0,1))
        self.assertEqual(self.lib.es_take(3,4),0)
        self.assertEqual(self.saved()[2],{'recipient':'A => B，C'})
        self.assertEqual((self.record.read_bytes(),self.record.stat().st_ino),(raw,ino))

    def test_one_reply_inherits_policy_and_original_rows_without_rematch(self):
        self.policy({'recognition':{'fixed_enabled':False}})
        self.prepare();self.assertEqual(self.final('播放')[1].pending,1)
        self.assertEqual(self.lib.es_prompt(1),0)
        self.assertEqual(self.final('点播示例',21)[1].match.index,2)
        self.assertEqual(self.lib.es_take(3,4),0)
        self.assertEqual(self.stats(),(0,2,2,1,1,2))

    def test_reply_cannot_reenable_disabled_fixed_path(self):
        self.policy({'recognition':{'fixed_enabled':False}})
        self.prepare();self.assertEqual(self.final('播放')[1].pending,1)
        self.assertEqual(self.lib.es_prompt(1),0)
        self.assertEqual(self.final('暂停',21)[1].status,4)
        self.assertEqual(self.stats()[:4],(0,2,2,0));self.assertLess(self.lib.es_take(3,4),0)

    def test_prompt_failure_never_remounts_or_dispatches(self):
        self.policy({'recognition':{'fixed_enabled':False}})
        self.prepare();self.assertEqual(self.final('播放')[1].pending,1)
        self.assertLess(self.lib.es_prompt(0),0)
        self.assertEqual(self.final('播放示例',21)[1].status,3)
        self.assertEqual(self.stats()[:4],(0,1,1,0));self.assertEqual(self.stats()[-1],1)

    def test_model_owner_source_mutation_during_decode_refuses_before_attachment(self):
        self.policy({'model_understanding':{'enabled':True}})
        self.lib.es_config(0,2,0,0);self.lib.rw_policy(1,1)
        self.prepare(-1);self.assertEqual(self.stats()[:4],(0,0,0,0))

    def test_model_chain_revoked_between_open_and_final_fails_without_match(self):
        self.policy({'recognition':{'fixed_enabled':False,'regex_enabled':False},
                     'model_understanding':{'enabled':True}})
        self.prepare();self.lib.rw_policy(0,0)
        self.assertEqual(self.final('播放示例')[1].status,3)
        self.assertEqual(self.stats()[:4],(0,1,1,0));self.assertEqual(self.stats()[-1],0)
        self.assertLess(self.lib.es_take(3,4),0)

    def test_second_incomplete_reply_ends_and_never_falls_through_to_model(self):
        self.policy({'model_understanding':{'enabled':True}})
        self.prepare();self.assertEqual(self.final('播放')[1].pending,1)
        self.assertEqual(self.lib.es_prompt(1),0)
        self.assertEqual(self.final('我要听',21)[1].status,4)
        self.assertEqual(self.lib.rw_stat(0),3);self.assertEqual(self.stats()[:4],(0,2,2,0))

    def test_model_pending_releases_reader_and_never_fabricates_mapping(self):
        self.policy({'recognition':{'fixed_enabled':False,'regex_enabled':False},
                     'model_understanding':{'enabled':True}})
        self.prepare();out=self.final('播放示例')[1]
        self.assertEqual(out.status,3);self.assertEqual(self.lib.rw_stat(0),4)
        self.assertEqual(self.stats()[:4],(0,1,1,0));self.assertEqual(self.stats()[-1],0)
        self.assertLess(self.lib.es_take(3,4),0)

    def test_invalid_or_unavailable_policy_refuses_before_asr_and_unlocks(self):
        for policy in ({'recognition':{'fixed_enabled':False,'regex_enabled':False}},
                       {'recognition':{'fixed_enabled':'false'}},
                       {'recognition':{'unknown':True}}):
            self.lib.es_reset();self.policy(policy);self.prepare(-1)
            self.assertEqual(self.stats()[:4],(0,0,0,0))
            with (self.store/'.lock').open('rb') as fd:fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
        self.lib.es_reset();self.policy({'recognition':{'fixed_enabled':False,'regex_enabled':False},
                                      'model_understanding':{'enabled':True}})
        self.lib.rw_policy(0,0);self.prepare(-1);self.assertEqual(self.stats()[1],0)

    def test_independent_channels_off_do_not_disable_declared_ctl(self):
        self.policy({'channels':{'official':{'mode':'off'},
                                'local':{'mode':'off','wake_dispatch':'direct'}}})
        self.prepare();self.assertEqual(self.final('暂停')[1].status,1)
        self.assertEqual(self.lib.es_take(3,4),0)

    def test_change_only_policy_revokes_hit_and_the_detached_reply(self):
        self.policy({});self.prepare();self.assertEqual(self.final()[1].status,1)
        self.policy({'recognition':{'regex_enabled':False}})
        self.assertLess(self.lib.es_take(3,4),0);self.assertEqual(self.stats()[3],0)
        self.lib.es_reset();self.policy({});self.prepare()
        self.assertEqual(self.final('播放')[1].pending,1)
        self.policy({'recognition':{'regex_enabled':False}})
        self.assertLess(self.lib.es_prompt(1),0);self.assertEqual(self.stats()[:3],(0,1,1))

    def test_model_owner_mutating_source_cannot_deliver_a_deterministic_hit(self):
        self.policy({'model_understanding':{'enabled':True}})
        self.prepare();self.lib.es_config(0,2,0,0);self.lib.rw_policy(1,1)
        self.assert_cancelled();self.assertEqual(self.stats()[3],0)

    def test_new_fixture_macros_are_required(self):
        for macro,message in [('LX06_RECOGNITION_WINDOW_FIXTURE','recognition WINDOW'),
                              ('LX06_RECOGNITION_SOURCE_FIXTURE','recognition retained source')]:
            command=[v for v in self.command if v!='-D'+macro]
            p=subprocess.run([*command,'-shared','-fPIC','-o',str(self.work/'must-refuse.so')],
                             capture_output=True)
            self.assertNotEqual(p.returncode,0);self.assertIn(message.encode(),p.stderr)


if __name__=='__main__':unittest.main()

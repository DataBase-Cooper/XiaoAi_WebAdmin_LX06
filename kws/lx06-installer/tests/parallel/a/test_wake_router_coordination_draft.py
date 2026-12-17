"""Original OR_TEST instruction consumes the existing wake mutation scope."""
import ctypes as C
import fcntl
import importlib.util
import json
import os
import subprocess
import unittest

import test_wake_caller_coordination_draft as previous

wake = previous.wake
writers = previous.writers


class WakeRouter(unittest.TestCase):
    HEADER_STAGE = True
    CANDIDATE_SCOPE = False
    for _name in ('run_patch', 'multipart', 'wire', 'receive_all', 'values', 'attempt',
                  'attach', 'decode', 'peer', 'record_for', 'bind', 'send', 'done', 'unchanged',
                  'hook', 'put', 'source_acquire', 'source_release', 'source_send',
                  'snapshot_files', 'assert_free'):
        locals()[_name] = previous.WakeCallers.__dict__[_name]

    @classmethod
    def setUpClass(cls):
        previous.WakeCallers.setUpClass.__func__(cls)
        spec = importlib.util.spec_from_file_location('wake_router_extract', writers.DRAFT/'extract-wake-router.py')
        cls.router_extractor = importlib.util.module_from_spec(spec);spec.loader.exec_module(cls.router_extractor)
        cls.router = wake.K/'hooks/xiaoai/official-router.c'
        cls.session = wake.K/'hooks/xiaoai/session-owner.h'
        cls.router_header = cls.work/'wake-router.generated.h'
        cls.marker,cls.gate_file,cls.canceled = [cls.work/n for n in ('router-marker','router-gate','router-canceled')]
        cls.router_pins = cls.router_extractor.extract(cls.router,cls.session,cls.router_header,
            cls.marker,cls.gate_file,cls.canceled,scoped=cls.CANDIDATE_SCOPE)
        cls.wrapper.write_text(cls.wrapper.read_text()+'\n#include "test-wake-router.c"\n')
        cls.command += ['-DLX06_WAKE_ROUTER_FIXTURE']
        if cls.CANDIDATE_SCOPE:
            cls.command += ['-DLX06_WAKE_ROUTER_SCOPE_FIXTURE']
        cls.router_runners=[];old=cls.lib
        for name,flags in (('wake-router.so',['-shared','-fPIC','-Wl,-z,defs']),
            ('wake-router-runner',['-DWAKE_ROUTER_RUNNER']),
            ('wake-router-sanitized',['-DWAKE_ROUTER_RUNNER','-O1','-g',
                '-fsanitize=address,undefined','-fno-omit-frame-pointer','-fno-pie','-no-pie'])):
            p=subprocess.run([*cls.command,*flags,'-o',str(cls.work/name)],capture_output=True)
            if p.returncode:raise AssertionError(p.stderr.decode())
            if name.endswith('.so'):cls.lib=C.CDLL(str(cls.work/name))
            else:cls.router_runners.append(cls.work/name)
        for name,function in old.__dict__.items():
            if isinstance(function,C._CFuncPtr):
                getattr(cls.lib,name).argtypes=function.argtypes;getattr(cls.lib,name).restype=function.restype
        cls.lib.rr_run.argtypes=[C.c_char_p,C.c_size_t,writers.GATE,C.c_void_p,
                                writers.GATE,C.c_void_p,C.POINTER(previous.previous.Call)]
        cls.lib.rr_config.argtypes=[C.c_int,C.c_int64]
        cls.lib.rr_dialog_state.argtypes=[C.c_char_p]
        cls.lib.rr_text.argtypes=[C.c_int];cls.lib.rr_text.restype=C.c_char_p
        cls.lib.uh_first_init()

    def setUp(self):
        previous.WakeCallers.setUp(self)
        self.lib.rr_reset()
        for p in (self.marker,self.gate_file,self.canceled,self.canceled.with_name('router-canceled.new')):
            if p.is_dir():p.rmdir()
            else:p.unlink(missing_ok=True)
        self.put(self.marker,b'official 1 0\n')
        self.assertEqual(self.lib.rr_gate_file(),0)
        self.script('demo.sh','hello')

    def script(self,name,aliases,*,channel='hello',marker=True):
        self.put(self.persistent/name,('#!/bin/sh\n# LX06-LOCALWAKEUP: on\n'+
            ('# LX06-OFFICIALWAKEUP: on\n' if marker else '')+
            '# LX06-LOCAL-CHANNEL: '+channel+'\n# 小爱通道唤醒词='+aliases+'\nexit 2\n').encode())

    @staticmethod
    def event(id='one',text='hello',final=True):
        return json.dumps({'header':{'namespace':'SpeechRecognizer','name':'RecognizeResult',
            'dialog_id':id},'payload':{'is_final':final,'results':[{'text':text}]}},ensure_ascii=False).encode()

    def run_router(self,id='one',text='hello',final=True,*,raw=None,gate=None,inside=None):
        errors=[]
        def wrap(fn):
            def callback(ctx):
                try:return fn()
                except BaseException as error:errors.append(error);return -1
            return writers.GATE(callback) if fn else writers.GATE()
        data=self.event(id,text,final) if raw is None else raw
        out=previous.previous.Call(77,77,77)
        rc=self.lib.rr_run(data,len(data),wrap(gate),None,wrap(inside),None,C.byref(out))
        if errors:raise errors[0]
        self.assertEqual((self.lib.wm_value(2),self.lib.wm_value(4)),(0,0))
        return rc,(out.entered,out.result,out.release_failed)

    def counts(self):return tuple(self.lib.rr_value(i) for i in range(5))

    def test_original_bound_channel_accepts_once_and_persists_cancel_for_reload(self):
        prior=self.binding.read_bytes(),self.binding.stat().st_ino
        self.assertEqual(self.run_router(),(0,(1,0,0)))
        self.assertEqual(self.counts(),(1,1,1,0,1))
        self.assertEqual(self.lib.rr_text(0),b'matched');self.assertEqual(self.lib.rr_text(2),b'demo.sh')
        self.assertEqual(self.lib.rr_dialog_state(b'one'),3)
        receipt=self.canceled.read_bytes(),self.canceled.stat().st_ino
        self.assertEqual(len(receipt[0]),8+96)
        self.assertEqual(self.run_router(),(0,(1,0,0)))
        self.assertEqual(self.counts(),(2,1,1,0,1))
        self.assertEqual((self.canceled.read_bytes(),self.canceled.stat().st_ino),receipt)
        self.lib.rr_reload_canceled();self.assertEqual(self.lib.rr_dialog_state(b'one'),3)
        self.assertEqual((self.binding.read_bytes(),self.binding.stat().st_ino),prior);self.assert_free()

    def test_bound_passthrough_and_other_script_do_not_cancel_or_match(self):
        for mode in ('empty-channel','other-script'):
            self.setUp()
            if mode=='empty-channel':self.script('demo.sh','hello',channel='')
            else:self.script('demo.sh','different');self.script('peer.sh','hello')
            self.assertEqual(self.run_router(),(0,(1,0,0)))
            self.assertEqual(self.counts(),(1,0,0,0,0));self.assertFalse(self.canceled.exists())

    def test_unbound_routes_exact_and_template_through_original_matcher(self):
        for phrase,text in (('hello','h e l l o!'),('播放{query}','播放歌曲')):
            self.setUp();self.put(self.binding,b'');self.script('demo.sh',phrase)
            self.assertEqual(self.run_router(text=text),(0,(1,0,0)))
            self.assertEqual(self.counts(),(1,1,1,0,1));self.assertEqual(self.lib.rr_text(2),b'demo.sh')

    def test_partial_unmatched_final_duplicate_and_auxiliary_keep_original_dedup(self):
        self.run_router(final=False);self.assertEqual(self.counts(),(1,0,0,0,0))
        self.run_router(text='unmatched');self.run_router(text='hello')
        self.run_router(id='lx06-ctrl-fixture-1')
        self.assertEqual(self.counts(),(4,0,0,0,0));self.assertFalse(self.canceled.exists())
        self.run_router(id='new');self.assertEqual(self.counts(),(5,1,1,0,1))

    def test_new_wake_and_expired_partial_never_cancel_late_final(self):
        for mode in ('marker','clock'):
            self.setUp();self.run_router(final=False)
            if mode=='marker':self.put(self.marker,b'official 2 0\n')
            else:self.lib.rr_config(0,31001)
            self.run_router();self.assertEqual(self.counts(),(2,0,0,0,0))
            self.assertFalse(self.canceled.exists())

    def test_dead_recycled_malformed_gate_busy_and_disabled_keep_no_cancel(self):
        for mode in ('missing','dead','ticks','malformed','busy','disabled'):
            self.setUp()
            if mode=='missing':self.gate_file.unlink()
            elif mode=='dead':self.put(self.gate_file,b'2147483647 1')
            elif mode=='ticks':self.put(self.gate_file,f'{os.getpid()} 1'.encode())
            elif mode=='malformed':self.put(self.gate_file,b'bad')
            elif mode=='busy':self.lib.rr_config(1,1000)
            else:self.lib.wm_config(0,0,0,0)
            self.run_router();self.assertEqual(self.counts(),(1,0,0,0,1))
            self.assertEqual(self.lib.rr_text(0),b'scripts-disabled' if mode=='disabled' else b'unavailable')
            self.assertFalse(self.canceled.exists())

    def test_cross_template_conflict_retains_original_prompt_and_cancel_gate(self):
        for ready in (False,True):
            self.setUp();self.put(self.binding,b'')
            self.script('demo.sh','播放{query}');self.script('peer.sh','播放{query}')
            if not ready:self.gate_file.unlink()
            self.run_router(text='播放歌曲')
            self.assertEqual(self.counts(),(1,int(ready),0,1,1))
            self.assertEqual(self.lib.rr_text(3),b'reject')
            self.assertEqual(self.canceled.exists(),ready)
            # This OR_TEST prompt is only an observation; no TTS request ran.

    def test_original_conflict_precedes_binding_scope_and_is_a_recorded_gap(self):
        self.script('demo.sh','different')
        self.script('peer.sh','播放{query}');self.script('other.sh','播放{query}')
        self.run_router(text='播放歌曲')
        self.assertEqual(self.counts(),(1,1,0,1,1))
        self.assertEqual(self.lib.rr_dialog_state(b'one'),3)
        # Original conflict handling occurs before binding filtering. This is
        # evidence of a production gap, not acceptance of bound WT1 semantics.

    def test_original_registry_consumes_settings_override_empty_and_corrupt(self):
        record=self.hcls.store/'demo.sh.json'
        self.addCleanup(record.unlink,missing_ok=True)
        self.put(self.persistent/'demo.sh',
            (self.persistent/'demo.sh').read_bytes()+b'# LX06-SETTINGS: official_wake\n')
        for raw,text,accepted in ((b'{"official_wake":"different"}','hello',False),
                                 (b'{"official_wake":"different"}','different',True),
                                 (b'{"official_wake":""}','hello',False),
                                 (b'invalid','hello',False)):
            self.lib.rr_reset();self.canceled.unlink(missing_ok=True);self.put(record,raw)
            self.run_router(text=text)
            self.assertEqual(self.lib.rr_value(2),int(accepted))
            self.assertEqual(self.canceled.exists(),accepted)

    def test_same_http_review_blocks_router_in_process_and_independent_child(self):
        prior=self.binding.read_bytes(),self.binding.stat().st_ino
        def finish(*args):
            self.assertEqual(self.run_router(),(-1,(0,-1,0)))
            child=subprocess.run([str(self.router_runners[0]),'--blocked'],capture_output=True,timeout=10)
            self.assertEqual(child.returncode,0,child.stderr.decode())
            self.assertIn(b'effects=0 fd_stable=1',child.stdout)
            self.assertEqual(self.counts(),(0,0,0,0,0));self.assertFalse(self.canceled.exists())
            self.assertEqual((self.binding.read_bytes(),self.binding.stat().st_ino),prior);return 0
        self.actions['finish']=finish
        self.decode(self.source_send(),200);self.done(accepted=1,managed=0)
        self.assertEqual(self.run_router(),(0,(1,0,0)));self.assertEqual(self.lib.rr_value(2),1)

    def test_missing_and_busy_lock_do_not_consume_final_then_explicit_retry_succeeds(self):
        with self.lock.open('rb') as fd:
            fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
            self.assertEqual(self.run_router(),(-1,(0,-1,0)))
        self.lock.unlink();self.assertEqual(self.run_router(),(-1,(0,-1,0)))
        self.assertFalse(self.lock.exists());self.assertEqual(self.counts(),(0,0,0,0,0))
        self.put(self.lock,b'');self.assertEqual(self.run_router(),(0,(1,0,0)))
        self.assertEqual(self.lib.rr_value(2),1)

    def test_entry_owner_revocation_lock_replacement_and_inside_refusal_preserve_final(self):
        for mode in ('before','after','replace','inside'):
            self.setUp();calls=[]
            def gate():
                calls.append(1)
                if mode=='replace':self.lock.unlink();self.put(self.lock,b'');return 0
                return mode=='before' or (mode=='after' and len(calls)>1)
            result=self.run_router(gate=None if mode=='inside' else gate,
                inside=(lambda:1) if mode=='inside' else None)
            self.assertEqual(result,(-1,(0,-1,0)) if mode in ('before','replace') else (0,(1,-91,0)))
            self.assertEqual(self.counts(),(0,0,0,0,0));self.assertFalse(self.canceled.exists());self.assert_free()

    def test_cancel_commit_owner_and_lock_guard_refusal_retains_original_final_semantics(self):
        for mode in ('owner','lock'):
            self.setUp()
            def gate():
                if not self.lib.wm_value(3):return 0
                if mode=='owner':return 1
                self.lock.unlink();self.put(self.lock,b'');return 0
            self.assertEqual(self.run_router(gate=gate),(0,(1,0,0)))
            self.assertEqual(self.counts(),(1,1,0,0,1));self.assertEqual(self.lib.rr_text(0),b'gate-state-failed')
            self.assertEqual(self.lib.rr_dialog_state(b'one'),1);self.assertFalse(self.canceled.exists())
            self.assertTrue(self.canceled.with_name('router-canceled.new').exists())
            # Original failed save keeps final=1: no automatic retry or dispatch.
            self.run_router();self.assertEqual(self.lib.rr_value(2),0);self.assertFalse(self.canceled.exists())

    def test_original_cancel_save_open_and_rename_failures_are_not_success(self):
        for mode in ('open','rename'):
            self.setUp()
            if mode=='open':self.canceled.with_name('router-canceled.new').mkdir()
            else:self.lib.wm_config(0,1,1,0)
            self.assertEqual(self.run_router(),(0,(1,0,0)))
            self.assertEqual(self.lib.rr_text(0),b'gate-state-failed')
            self.assertEqual(self.lib.rr_dialog_state(b'one'),1);self.assertEqual(self.lib.rr_value(2),0)
            self.assertFalse(self.canceled.exists())

    def test_stale_binding_cleanup_consumes_original_decision_and_preserves_failures(self):
        for fail in (False,True):
            self.setUp();self.script('demo.sh','hello',marker=False)
            prior=self.binding.read_bytes(),self.binding.stat().st_ino
            if fail:self.lib.wm_config(0,1,1,0)
            self.assertEqual(self.run_router(),(0,(1,0,0)))
            self.assertEqual(self.lib.rr_value(2),1)
            if fail:self.assertEqual((self.binding.read_bytes(),self.binding.stat().st_ino),prior)
            else:self.assertEqual(self.binding.read_bytes(),b'')
            # decide ignores clear failure. Following unbound routing is original.
            self.assertEqual(self.lib.rr_dialog_state(b'one'),3)
            self.assertFalse(list(self.wake.glob('official_bind.tmp*')))

    def test_cleanup_boundary_owner_revocation_prevents_both_original_renames(self):
        self.script('demo.sh','hello',marker=False)
        prior=self.binding.read_bytes(),self.binding.stat().st_ino
        self.assertEqual(self.run_router(gate=lambda:self.lib.wm_value(3)>0),(0,(1,0,0)))
        self.assertEqual((self.binding.read_bytes(),self.binding.stat().st_ino),prior)
        self.assertEqual(self.lib.wm_value(3),2);self.assertEqual(self.lib.rr_value(2),0)
        self.assertEqual(self.lib.rr_dialog_state(b'one'),1);self.assertFalse(self.canceled.exists())

    def test_reentry_is_rejected_without_losing_outer_borrow(self):
        def nested():
            data=self.event(id='nested');out=previous.previous.Call(77,77,77)
            rc=self.lib.rr_run(data,len(data),writers.GATE(),None,writers.GATE(),None,C.byref(out))
            self.assertEqual((rc,out.entered,out.result,out.release_failed),(-1,0,-1,0));return 0
        self.assertEqual(self.run_router(inside=nested),(0,(1,0,0)))
        self.assertEqual(self.counts(),(1,1,1,0,1));self.assertEqual(self.lib.rr_dialog_state(b'nested'),0)

    def test_post_success_release_error_never_replays_cancel_or_match(self):
        self.lib.wm_config(0,1,0,1)
        self.assertEqual(self.run_router(),(0,(1,0,1)))
        prior=self.canceled.read_bytes(),self.canceled.stat().st_ino
        self.assertEqual(self.lib.rr_value(2),1)
        self.assertEqual(self.run_router(),(0,(1,0,0)))
        self.assertEqual(self.lib.rr_value(2),1)
        self.assertEqual((self.canceled.read_bytes(),self.canceled.stat().st_ino),prior);self.assert_free()

    def test_malformed_and_wrong_source_inputs_never_cancel(self):
        for raw in (b'{',b'{}',b'[]',self.event().replace(b'SpeechRecognizer',b'Other'),
                    self.event().replace(b'RecognizeResult',b'Other')):
            self.run_router(raw=raw)
        self.assertEqual(self.counts(),(5,0,0,0,0));self.assertFalse(self.canceled.exists())

    def test_normal_and_sanitized_original_router_cycles_release_descriptors(self):
        env={**os.environ,'ASAN_OPTIONS':'detect_leaks=1:halt_on_error=1','UBSAN_OPTIONS':'halt_on_error=1'}
        for runner in self.router_runners:
            p=subprocess.run([str(runner)],capture_output=True,env=env,timeout=30)
            self.assertEqual(p.returncode,0,p.stderr.decode())
            self.assertIn(b'instruction_calls=60 accepted=30 duplicates=30 reload=30 fd_stable=1',p.stdout)
            self.assertEqual(p.stderr,b'')

    def test_pinned_sources_new_tmp_output_and_fixture_guard(self):
        with self.assertRaises(ValueError):self.router_extractor.extract(self.router,self.session,
            self.router_header,self.marker,self.gate_file,self.canceled)
        for index,source in enumerate((self.router,self.session)):
            drift=self.work/('router-drift-'+str(index));drift.write_bytes(source.read_bytes()+b'\n')
            inputs=[self.router,self.session];inputs[index]=drift
            with self.assertRaises(ValueError):self.router_extractor.extract(*inputs,
                self.work/'refused-router.h',self.marker,self.gate_file,self.canceled)
        with self.assertRaises(ValueError):self.router_extractor.extract(self.router,self.session,
            '/data/refused-router.h',self.marker,self.gate_file,self.canceled)
        self.assertFalse((self.work/'refused-router.h').exists())
        p=subprocess.run(['gcc','-x','c','-fsyntax-only',str(writers.DRAFT/'test-wake-router.c')],capture_output=True)
        self.assertNotEqual(p.returncode,0);self.assertIn(b'fixture-only',p.stderr)


if __name__=='__main__':unittest.main()

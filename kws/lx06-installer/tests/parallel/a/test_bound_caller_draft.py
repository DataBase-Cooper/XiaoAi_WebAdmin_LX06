"""Actual original native/poll target -> one borrowed effective cfg -> WINDOW.

Explicit private poll variant. Provider/ASR/sink are synthetic host owners;
original event/selection/lock/error semantics remain independently asserted.
"""
import ctypes as C
import os
import subprocess
import unittest

import test_bound_channel_draft as bound
import test_declaration_reader_draft as reader
import test_wake_caller_coordination_draft as callers

RESOLVE = C.CFUNCTYPE(C.c_int, C.c_void_p, C.c_char_p, C.c_uint64,
                     C.c_uint64, C.POINTER(C.c_void_p))


class BoundCaller(unittest.TestCase):
    # Borrow fixture setup/helpers, not all ancestor test methods/runners.
    for _name in ('run_patch', 'multipart', 'wire', 'receive_all', 'values', 'attempt',
                  'attach', 'decode', 'peer', 'record_for', 'bind', 'send', 'done', 'unchanged',
                  'hook', 'put', 'source_acquire', 'source_release', 'source_send',
                  'snapshot_files', 'assert_free', 'effects', 'run_caller'):
        locals()[_name] = callers.WakeCallers.__dict__[_name]
    for _name in ('fixture', 'poll', 'take'):
        locals()[_name] = bound.BoundChannel.__dict__[_name]
    HEADER_STAGE = True

    @classmethod
    def setUpClass(cls):
        callers.WakeCallers.setUpClass.__func__(cls)
        cls.original_pins = cls.caller_pins
        cls.caller_header.unlink()
        cls.variant_pins = cls.caller_extractor.extract(cls.webd, cls.native,
            callers.wake.K/'hooks/xiaoai/official-bind.h', cls.caller_header, cls.signal, bound=True)
        wt1 = bound.WT1
        for name in ('bound-channel.h', 'bound-channel.c', 'dispatch-draft.h', 'dispatch-draft.c',
                     'test-bound-channel.c', 'test-bound-caller.c'):
            (cls.work/name).write_bytes((wt1/name).read_bytes())
        # SAME pinned WT1/listen patch and matcher capacity used by the reader.
        for name in ('listen-window.h', 'listen-window.c'):
            (cls.work/name).write_bytes((reader.DeclarationReader.work/name).read_bytes())
        cls.wrapper.write_text(cls.wrapper.read_text()+'\n#include "test-bound-caller.c"\n')
        cls.command += ['-DLX06_TEST_FIXTURE_ONLY', '-DLX06_BOUND_CHANNEL_FIXTURE',
                        '-DLX06_BOUND_CALLER_FIXTURE', '-Wl,--wrap=lx06_template_match',
                        *[str(cls.work/n) for n in ('bound-channel.c','dispatch-draft.c','listen-window.c')]]
        old = cls.lib
        cls.bound_runners = []
        for name, flags in (('bound-caller.so',['-shared','-fPIC','-Wl,-z,defs']),
            ('bound-caller-runner',['-DBOUND_CALLER_RUNNER']),
            ('bound-caller-sanitized',['-DBOUND_CALLER_RUNNER','-O1','-g',
                '-fsanitize=address,undefined','-fno-omit-frame-pointer','-fno-pie','-no-pie'])):
            p = subprocess.run([*cls.command,*flags,'-o',str(cls.work/name)],capture_output=True)
            if p.returncode: raise AssertionError(p.stderr.decode())
            if name.endswith('.so'): cls.lib = C.CDLL(str(cls.work/name))
            else: cls.bound_runners.append(cls.work/name)
        for name, f in old.__dict__.items():
            if isinstance(f,C._CFuncPtr):
                getattr(cls.lib,name).argtypes=f.argtypes
                getattr(cls.lib,name).restype=f.restype
        lib = cls.lib
        lib.bc_fixture_new.restype = C.c_void_p
        for name in ('bc_fixture_free','bc_retire','be_attach'):
            getattr(lib,name).argtypes = [C.c_void_p]
        lib.be_attach.argtypes = [C.c_void_p,RESOLVE,C.c_void_p,C.c_uint64,C.c_uint64]
        lib.bc_final.argtypes = [C.c_void_p,C.c_char_p]
        lib.bc_option.argtypes = [C.c_void_p,C.c_int,C.c_int]
        lib.bc_stat.argtypes = [C.c_void_p,C.c_int]
        lib.bc_poll.argtypes = [C.c_void_p,C.c_uint64,C.POINTER(bound.Outcome)]
        lib.bc_take.argtypes = [C.c_void_p,C.c_uint64,C.c_uint64,C.POINTER(bound.Delivery)]
        lib.bc_prompt_done.argtypes = [C.c_void_p,C.c_int,C.c_uint64,C.c_uint64,C.c_uint64]
        lib.bc_channel_size.restype = C.c_size_t
        lib.decl_read_fd.argtypes = [C.c_int,C.c_void_p]
        lib.cfg_effective.argtypes = [C.c_void_p,C.c_void_p,C.c_size_t,C.c_void_p]
        cls.master = reader.DeclarationReader.master
        cls.full_header = b'# LX06-OFFICIALWAKEUP: on\n'+reader.DeclarationReader.header

    def setUp(self):
        callers.WakeCallers.setUp(self)
        self.resolved=[];self.callback_errors=[];self.objects={}
        self.f=None;self.lib.be_detach()

    def tearDown(self):
        self.lib.be_detach()
        if self.callback_errors: raise self.callback_errors[0]

    def cfg(self, raw=None):
        raw = self.full_header if raw is None else raw.encode() if isinstance(raw,str) else raw
        c=C.create_string_buffer(self.lib.bc_channel_size())
        path=self.work/'effective-header.fixture';self.put(path,raw)
        with path.open('rb') as f:self.assertEqual(self.lib.decl_read_fd(f.fileno(),c),0)
        return c

    def override(self, defaults, value):
        class Edit(C.Structure):
            _fields_=[('key',C.c_char_p),('value',C.c_char_p)]
        out=C.create_string_buffer(len(defaults))
        e=Edit(b'LX06-LOCAL-CHANNEL',value.encode())
        self.assertEqual(self.lib.cfg_effective(defaults,C.byref(e),1,out),0)
        return out

    def configure(self, c=None, *, script=b'demo.sh', resolver=None, owner=3, epoch=4):
        self.objects[script]=self.cfg() if c is None else c
        self.f=self.fixture()
        def resolve(ctx, selected, own, ep, out):
            try:
                self.resolved.append((selected,own,ep))
                if resolver:return resolver(selected,out)
                value=self.objects.get(selected)
                if value is None:return -1
                out[0]=C.addressof(value);return 0
            except BaseException as e:self.callback_errors.append(e);return -1
        self.resolve=RESOLVE(resolve)
        self.assertEqual(self.lib.be_attach(self.f,self.resolve,None,owner,epoch),0)
        return self.f

    def event(self, name=b'demo.sh\n'):
        self.put(self.signal,name)
        return self.run_caller()

    def test_native_signal_then_poll_rereads_actual_target_not_mailbox_name(self):
        f=self.configure(script=b'new.sh')
        self.put(self.persistent/'new.sh',b'# LX06-OFFICIALWAKEUP: on\nexit 2\n')
        self.assertEqual(self.run_caller(2),(0,(1,1,0)))
        self.assertEqual(self.signal.read_bytes(),b'demo.sh\n')
        self.put(self.binding,b'new.sh\n')
        self.assertEqual(self.run_caller(),(0,(1,0,0)))
        self.assertEqual(self.resolved,[(b'new.sh',3,4)])
        self.assertEqual(self.poll(f,'播放晴天')[1].status,1)
        rc,d=self.take(f);self.assertEqual((rc,d.script,d.source),(0,b'new.sh',b'official'))
        self.assertEqual((d.match.vars[0].name,d.match.vars[0].value),(b'query','晴天'.encode()))
        self.assertEqual(self.take(f)[0],-1)
        self.assertEqual(self.effects()[:4],(0,0,1,0))
        self.assertFalse(self.signal.exists());self.assert_free()

    def test_effective_override_controls_window_instead_of_raw_empty_header(self):
        defaults=self.cfg(b'# LX06-OFFICIALWAKEUP: on\n# LX06-LOCAL-CHANNEL:\n')
        effective=self.override(defaults,'用户{query}')
        f=self.configure(effective);self.assertEqual(self.event(),(0,(1,0,0)))
        self.assertEqual(self.lib.bc_stat(f,0),1)
        # Provider may retire the full cfg after the synchronous snapshot.
        C.memset(effective,0,len(effective))
        self.assertEqual(self.poll(f,'用户 a, b！')[1].status,1)
        rc,d=self.take(f);self.assertEqual((rc,d.legacy,d.match.vars[0].value),(0,0,b'a, b'))
        self.assertEqual(len(self.resolved),1)

    def test_effective_empty_override_is_legacy_even_when_raw_header_requests_window(self):
        defaults=self.cfg('# LX06-OFFICIALWAKEUP: on\n# LX06-LOCAL-CHANNEL: 默认{song}\n')
        self.put(self.persistent/'demo.sh',b'# LX06-OFFICIALWAKEUP: on\n# LX06-LOCAL-CHANNEL: raw\nexit 2\n')
        f=self.configure(self.override(defaults,''));self.assertEqual(self.event(),(0,(1,0,0)))
        rc,d=self.take(f);self.assertEqual((rc,d.legacy,d.match.count),(0,1,0))
        self.assertEqual(d.text,'小爱同学'.encode());self.assertEqual(self.lib.bc_stat(f,0),0)

    def test_complete_280_candidates_have_same_order_and_structured_result(self):
        f=self.configure();self.assertEqual(self.event(),(0,(1,0,0)))
        self.assertEqual(self.poll(f,'来一首周杰伦的晴天')[1].status,1)
        rc,d=self.take(f);self.assertEqual(rc,0)
        self.assertEqual({v.name:v.value for v in d.match.vars[:d.match.count]},
                         {b'artist':'周杰伦'.encode(),b'song':'晴天'.encode()})
        self.lib.bc_retire(f);self.lib.be_detach()
        f=self.configure();self.event()
        self.assertEqual(self.poll(f,'点播歌曲')[1].match.kind,1)
        rc,d=self.take(f);self.assertEqual((rc,d.match.count),(0,0));self.assertGreaterEqual(d.line,224)

    def test_provider_refusal_null_and_missing_target_never_fall_back_or_retry(self):
        for mode in ('refuse','null','missing'):
            with self.subTest(mode=mode):
                self.setUp()
                def resolve(id,out):
                    out[0]=None;return -1 if mode=='refuse' else 0
                f=self.configure(resolver=resolve if mode!='missing' else None)
                if mode=='missing':self.objects.clear()
                self.assertEqual(self.event(),(0,(1,0,0)))
                self.assertEqual(len(self.resolved),1)
                self.assertEqual(self.lib.bc_stat(f,0),0);self.assertEqual(self.take(f)[0],-1)
                self.assertEqual(self.effects()[:2],(0,0));self.assertFalse(self.signal.exists())
                self.assertEqual(self.run_caller(),(0,(1,0,0)));self.assertEqual(len(self.resolved),1)

    def test_null_resolver_refuses_before_reader_and_never_calls_raw_launch(self):
        f=self.fixture()
        self.assertEqual(self.lib.be_attach(f,RESOLVE(),None,3,4),0)
        self.assertEqual(self.event(),(0,(1,0,0)))
        self.assertEqual(self.lib.bc_stat(f,0),0)
        self.assertEqual(self.effects()[:2],(0,0));self.assertEqual(self.take(f)[0],-1)

    def test_owner_revoke_during_lookup_or_attach_never_delivers(self):
        for at in ('lookup','attach'):
            self.setUp();c=self.cfg()
            def resolve(id,out):
                out[0]=C.addressof(c)
                if at=='lookup':self.lib.bc_option(self.f,0,0)
                return 0
            f=self.configure(c,resolver=resolve)
            if at=='attach':self.lib.bc_option(f,5,1)
            self.event();self.assertEqual(self.take(f)[0],-1)
            self.assertEqual(self.lib.bc_stat(f,2),0)
            self.assertEqual(self.lib.bc_stat(f,0),int(at=='attach'))
            self.assertEqual(self.lib.bc_stat(f,1),int(at=='attach'))

    def test_off_paused_empty_stale_and_no_event_do_not_consult_provider(self):
        for mode in ('off','paused','empty','stale','no-event'):
            self.setUp();f=self.configure()
            if mode=='off':self.put(self.switch,b'0\n')
            if mode=='paused':self.lib.wm_config(0,0,0,0)
            if mode=='empty':self.put(self.binding,b'')
            if mode=='stale':(self.persistent/'demo.sh').unlink()
            self.assertEqual(self.run_caller() if mode=='no-event' else self.event(),(0,(1,0,0)))
            self.assertFalse(self.resolved);self.assertEqual(self.lib.bc_stat(f,0),0)
            self.assertEqual(self.lib.be_handoffs(),0)

    def test_binding_or_switch_change_after_hit_suppresses_late_take(self):
        for mode in ('binding','switch','owner','scripts','marker','deleted-script'):
            self.setUp();f=self.configure();self.event()
            self.assertEqual(self.poll(f,'播放晴天')[1].status,1)
            if mode=='binding':self.put(self.binding,b'other.sh\n')
            if mode=='switch':self.put(self.switch,b'0\n')
            if mode=='owner':self.lib.bc_option(f,0,0)
            if mode=='scripts':self.lib.wm_config(0,0,0,0)
            if mode=='marker':self.put(self.persistent/'demo.sh',b'exit 2\n')
            if mode=='deleted-script':(self.persistent/'demo.sh').unlink()
            self.assertEqual(self.take(f)[0],-1);self.assertEqual(self.lib.bc_stat(f,5),0)

    def test_binding_revoked_during_lookup_closes_without_attach(self):
        c=self.cfg()
        def resolve(id,out):out[0]=C.addressof(c);self.put(self.binding,b'other.sh\n');return 0
        f=self.configure(c,resolver=resolve);self.event()
        self.assertEqual(self.lib.bc_stat(f,0),0);self.assertEqual(self.take(f)[0],-1)

    def test_mutation_lock_replaced_during_lookup_refuses_before_attach(self):
        c=self.cfg()
        def resolve(id,out):
            out[0]=C.addressof(c);self.lock.unlink();self.put(self.lock,b'');return 0
        f=self.configure(c,resolver=resolve);self.event()
        self.assertEqual(self.lib.bc_stat(f,0),0);self.assertEqual(self.take(f)[0],-1)
        self.assertEqual(self.effects()[:2],(0,0));self.assert_free()

    def test_pending_window_revoke_closes_only_own_reader_and_never_reopens(self):
        f=self.configure();self.event();self.assertEqual(self.lib.bc_stat(f,2),1)
        self.put(self.switch,b'0\n')
        self.assertEqual(self.poll(f,'播放晴天')[1].status,6)
        self.assertEqual((self.lib.bc_stat(f,1),self.lib.bc_stat(f,2)),(1,0))
        self.put(self.switch,b'1\n');self.assertEqual(self.take(f)[0],-1)

    def test_busy_mutation_scope_does_not_consume_mailbox_or_resolve(self):
        import fcntl
        f=self.configure();self.put(self.signal,b'demo.sh\n')
        with self.lock.open('rb') as fd:
            fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
            self.assertEqual(self.run_caller(),(-1,(0,-1,0)))
        self.assertTrue(self.signal.exists());self.assertFalse(self.resolved)
        self.assertEqual(self.lib.bc_stat(f,0),0)

    def test_resolution_holds_original_scope_and_reentry_cannot_consume_again(self):
        c=self.cfg()
        def resolve(id,out):
            receipt=callers.previous.Call(77,77,77)
            gate=callers.writers.GATE()
            rc=self.lib.cr_run(1,1,gate,None,gate,None,C.byref(receipt))
            self.assertEqual((rc,receipt.entered,receipt.result,receipt.release_failed),(-1,0,-1,0))
            out[0]=C.addressof(c);return 0
        f=self.configure(c,resolver=resolve);self.event()
        self.assertEqual(self.poll(f,'播放晴天')[1].status,1)
        self.assertEqual(self.take(f)[0],0);self.assertEqual(len(self.resolved),1)
        self.assertEqual(self.lib.wm_value(2),0)

    def test_invalid_identity_refuses_lookup_and_marker_refuses_attach(self):
        for mode in ('owner','epoch','marker'):
            self.setUp()
            c=self.cfg('# LX06-LOCAL-CHANNEL: 播放{song}\n' if mode=='marker' else None)
            f=self.configure(c,owner=0 if mode=='owner' else 3,epoch=0 if mode=='epoch' else 4)
            self.event();self.assertEqual(len(self.resolved),int(mode=='marker'))
            self.assertEqual(self.lib.bc_stat(f,0),0);self.assertEqual(self.take(f)[0],-1)

    def test_release_failure_is_separate_and_does_not_replay_handoff(self):
        f=self.configure();self.lib.wm_config(0,1,0,1)
        self.assertEqual(self.event(),(0,(1,0,1)))
        self.assertEqual(self.poll(f,'播放晴天')[1].status,1);self.assertEqual(self.take(f)[0],0)
        self.assertEqual(self.run_caller(),(0,(1,0,0)));self.assertEqual(len(self.resolved),1)

    def test_variant_is_explicit_original_extractor_default_unchanged(self):
        self.assertNotEqual(self.original_pins['lx06_bind_poll'],self.variant_pins['lx06_bind_poll'])
        for name in self.original_pins:
            if name!='lx06_bind_poll':self.assertEqual(self.original_pins[name],self.variant_pins[name])
        command=[v for v in self.command if v!='-DLX06_BOUND_CALLER_FIXTURE']
        p=subprocess.run([*command,'-shared','-fPIC','-o',str(self.work/'must-refuse.so')],capture_output=True)
        self.assertNotEqual(p.returncode,0);self.assertIn(b'bound caller is fixture-only',p.stderr)

    def test_normal_and_sanitized_complete_native_poll_window_cycles(self):
        raw='# LX06-OFFICIALWAKEUP: on\n# LX06-LOCAL-CHANNEL: 播放{query}\n'.encode()
        self.put(self.work/'runner-effective.fixture',raw)
        for runner in self.bound_runners:
            p=subprocess.run([str(runner),str(self.work/'runner-effective.fixture')],capture_output=True,
                timeout=30,env=dict(os.environ,ASAN_OPTIONS='detect_leaks=1:halt_on_error=1',
                                  UBSAN_OPTIONS='halt_on_error=1'))
            self.assertEqual(p.returncode,0,p.stderr.decode())
            self.assertIn(b'resolve=30 sink=30 fd_stable=1',p.stdout)


if __name__=='__main__': unittest.main()

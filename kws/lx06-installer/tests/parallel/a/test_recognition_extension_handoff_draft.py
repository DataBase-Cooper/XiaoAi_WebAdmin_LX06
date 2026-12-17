"""Synchronous action consumer lifetime under the original joint owner."""
import ctypes as C
import hashlib
import json
import os
from pathlib import Path
import subprocess
import unittest

import test_recognition_extension_request_draft as prior
from owner_transaction_draft import Gate, ScopedAudit
from selection_catalog_draft import Root

DRAFT, ROOT = prior.DRAFT, prior.ROOT


class Receipt(C.Structure):
    _fields_ = [(n, C.c_int) for n in ('entered', 'consumer_result', 'current_failed', 'release_failed')]


class View(C.Structure):
    _fields_ = [(n, C.c_void_p) for n in ('name', 'action', 'raw')] + [
        ('length', C.c_size_t), ('schema', C.c_void_p), ('scripts', C.c_int), ('current', C.c_void_p)]


Consume = C.CFUNCTYPE(C.c_int, C.POINTER(View), C.c_void_p)


class RecognitionExtensionHandoff(unittest.TestCase):
    for _name in ('build', 'run_patch', 'peer', 'policy', 'audit', 'meta_write', 'new_session',
                  'declare', 'visible', 'invoke', 'assert_free', 'cache_bytes', 'write_cache', 'request'):
        locals()[_name] = prior.RecognitionExtensionRequest.__dict__[_name]

    @classmethod
    def setUpClass(cls):
        prior.RecognitionExtensionRequest.setUpClass.__func__(cls)
        # Reuse the exact preceding native harness for source/cache/refusal
        # scenarios. Adapt ONLY the call, post-entry reload assertion and label.
        native = (DRAFT/'test-recognition-extension-request.c').read_text()
        native = native[native.index('#ifdef REC_EXTENSION_REQUEST_RUNNER'):]
        replacements = {
            'REC_EXTENSION_REQUEST_RUNNER': 'REC_EXTENSION_HANDOFF_RUNNER',
            'int rc=ra_fixture(': 'int rc=rah_native_invoke(',
            'assert(r->record_ready);ctl_owner_release(r);':
                'assert(r->record_ready==(ra_mode!=0));ctl_owner_release(r);',
            '20 action request cycles': '20 locked action handoff cycles',
        }
        for old, new in replacements.items():
            if native.count(old) != 1: raise AssertionError('native harness drift: '+old)
            native = native.replace(old, new)
        (cls.work/'handoff-native.generated.h').write_text(native)
        with cls.wrapper.open('a') as out:
            out.write('#define calloc ro_calloc\n#define free ro_free\n'
                '#include "recognition-extension-handoff.inc"\n#undef calloc\n#undef free\n'
                '#include "test-recognition-extension-handoff.c"\n')
        cls.flags += ['-DLX06_RECOGNITION_EXTENSION_HANDOFF_FIXTURE', '-Wl,--wrap=close']
        cls.build('extension-handoff.so', ['-shared', '-fPIC', '-Wl,-z,defs'])
        cls.library=cls.work/'extension-handoff.so';cls.lib=C.CDLL(str(cls.library))
        cls.lib.rr_config.argtypes=[C.c_int]*3
        cls.lib.rc_io_fault.argtypes=[C.c_char_p,C.c_int]
        cls.lib.ru_io_config.argtypes=[C.c_char_p,C.c_int]
        cls.lib.rah_fixture.argtypes=[C.c_int,C.c_int,C.c_char_p,C.c_char_p,C.c_void_p,
            C.c_void_p,C.c_size_t,C.c_int,ScopedAudit,Gate,C.c_char_p,C.c_char_p,
            C.POINTER(Root),C.POINTER(C.c_void_p),Consume,C.c_void_p,C.POINTER(Receipt),C.c_int]
        cls.lib.rah_current.argtypes=[C.POINTER(View)]
        cls.lib.rah_check_view.argtypes=[C.POINTER(View)]
        cls.handoff_runners=[];cls.handoff_outputs=[]
        for name, flags in [('handoff-runner', []), ('handoff-sanitized',
                ['-O1','-g','-fsanitize=address,undefined','-fno-omit-frame-pointer','-fno-pie','-no-pie'])]:
            cls.build(name,['-DREC_EXTENSION_HANDOFF_RUNNER',*flags]);cls.handoff_runners.append(cls.work/name)
        if os.environ.get('LX06_EXTENSION_HANDOFF_REPORT'):
            def report():
                paths=[cls.wrapper,cls.work/'extension-request.generated.h',cls.work/'handoff-native.generated.h',
                       cls.library,*cls.handoff_runners]
                Path(os.environ['LX06_EXTENSION_HANDOFF_REPORT']).write_text(json.dumps(dict(
                    extraction=cls.pins,actually_executed_runners=cls.handoff_outputs,
                    compile_flags=cls.flags,compile_sources=cls.sources,
                    build_sha256={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}),indent=2)+'\n')
            cls.addClassCleanup(report)

    def setUp(self):
        prior.RecognitionExtensionRequest.setUp(self)

    def handoff(self, raw=None, *, consume=None, audit=None, gate=None, dynamic=1,
                preview=False, nested=False, source=None):
        errors=[];observed=[]
        @ScopedAudit
        def review(data,scope,ctx):
            try:
                self.assertEqual(self.lib.rh_buffers_clear(),1)
                self.assertNotIn(b'fixture_private',data)
                return 0 if (audit or self.audit)(json.loads(data)) is True else -1
            except BaseException as e:errors.append(e);return -1
        @Gate
        def check(ctx):
            try:return 0 if gate is None or gate() is True else -1
            except BaseException as e:errors.append(e);return -1
        @Consume
        def accept(pointer,ctx):
            try:
                self.assertEqual(self.lib.rah_check_view(pointer),0)
                v=pointer.contents
                observed.append((C.string_at(v.name),C.string_at(v.action),C.string_at(v.raw,v.length)))
                return 0 if consume is None else consume(pointer)
            except BaseException as e:errors.append(e);return -1
        raw=self.request() if raw is None else raw
        source=source if source is not None else (C.c_char*len(raw)).from_buffer_copy(raw)
        s=self.session;receipt=Receipt(*([77]*4))
        rc=self.lib.rah_fixture(s.dir,s.parent,s.entry,s.name,s.revision,source,len(raw),preview,
            review,check,os.fsencode(self.wake),os.fsencode(self.locks),s.roots,s.ancestors,
            accept,None,C.byref(receipt),dynamic)
        if errors:raise errors[0]
        if rc<0:self.assertEqual(list(getattr(receipt,n) for n,_ in receipt._fields_),[77]*4)
        if not nested:
            self.assertEqual(self.lib.rh_private_clear(),1)
            self.assertEqual((self.lib.ro_memory(1),self.lib.ro_memory(2)),(0,0))
        self.assertEqual(self.lib.rec_test_calls(),0)
        return rc,receipt,observed

    def test_consumes_exact_private_request_once_under_both_locks_without_settings_write(self):
        before=(self.visible(),(self.cache/'dynamic.json').read_bytes())
        rc,r,seen=self.handoff();self.assertEqual(rc,0)
        self.assertEqual((r.entered,r.consumer_result,r.current_failed,r.release_failed),(1,0,0,0))
        self.assertEqual(seen,[(b'target.sh',b'connect',self.request())])
        self.assertEqual((self.visible(),(self.cache/'dynamic.json').read_bytes()),before);self.assert_free()
        self.assertLess(self.handoff()[0],0) # explicit reload after ANY entry
        self.session.load();self.assertEqual(self.handoff()[0],0)

    def test_preview_performs_same_validation_without_consumer_or_editor_invalidation(self):
        before=self.visible()
        for _ in range(2):
            rc,r,seen=self.handoff(preview=True)
            self.assertEqual((rc,r.entered,r.consumer_result,r.current_failed,r.release_failed),(0,0,-1,0,0))
            self.assertEqual(seen,[])
        self.assertEqual(self.visible(),before);self.assertEqual(self.handoff()[0],0)

    def test_every_consumer_error_is_reported_as_entered_uncertain_without_retry(self):
        for result in (-1,1,2,-2147483648,2147483647):
            self.session.load();rc,r,seen=self.handoff(consume=lambda p:result)
            self.assertEqual((rc,r.entered,r.consumer_result),(1,1,result));self.assertEqual(len(seen),1)
            self.assertLess(self.handoff()[0],0)

    def test_callback_borrow_expires_and_guard_is_unavailable_in_audit_and_after_return(self):
        held=[]
        def consume(p):held.append(C.cast(p,C.c_void_p).value);return 0
        def audit(obj):
            self.assertLess(self.lib.rah_current(C.cast(1,C.POINTER(View))),0);return self.audit(obj)
        self.assertEqual(self.handoff(consume=consume,audit=audit)[0],0)
        self.assertLess(self.lib.rah_current(C.cast(held[0],C.POINTER(View))),0)

    def test_caller_buffer_is_copied_before_external_gate_and_not_retained(self):
        raw=self.request();source=(C.c_char*len(raw)).from_buffer_copy(raw)
        def gate():source[0]=b'!';return True
        rc,_,seen=self.handoff(raw,source=source,gate=gate)
        self.assertEqual(rc,0);self.assertEqual(seen[0][2],raw);self.assertEqual(source[0],b'!')

    def test_original_parameter_or_target_rejection_never_enters_consumer(self):
        for raw in (self.request(name='peer.sh'),self.request(action='unknown'),
                    self.request(values={'model':'unlisted','credential':''}),self.request()+b'\0',b'\xff',b'x'*8193):
            rc,_,seen=self.handoff(raw);self.assertLess(rc,0);self.assertEqual(seen,[])

    def test_audit_refusal_or_revocation_never_enters_consumer(self):
        self.assertLess(self.handoff(audit=lambda obj:False)[0],0)
        audited=False
        def audit(obj):
            nonlocal audited
            audited=True;return self.audit(obj)
        rc,_,seen=self.handoff(audit=audit,gate=lambda:not audited)
        self.assertLess(rc,0);self.assertEqual(seen,[])

    def test_stale_record_peer_and_cache_changes_before_entry_withhold_consumer(self):
        self.policy(name='target.sh',label='newer');self.assertLess(self.handoff()[0],0);self.session.load()
        def audit(obj):self.peer(self.uploads);return self.audit(obj)
        self.assertLess(self.handoff(audit=audit)[0],0)
        (self.uploads/'peer.sh').unlink();self.session.load()
        def cache_audit(obj):self.audit(obj);(self.cache/'dynamic.json').unlink();return True
        rc,_,seen=self.handoff(audit=cache_audit);self.assertLess(rc,0);self.assertEqual(seen,[])

    def test_late_gate_revocation_is_not_reclassified_as_preentry_rejection(self):
        allowed=True
        def consume(p):
            nonlocal allowed
            allowed=False;self.assertLess(self.lib.rah_current(p),0);return 0
        rc,r,seen=self.handoff(consume=consume,gate=lambda:allowed)
        self.assertEqual((rc,r.entered,r.consumer_result,r.current_failed),(1,1,0,1));self.assertEqual(len(seen),1)

    def test_a_failed_current_check_stays_uncertain_even_when_permission_returns(self):
        allowed=True
        def consume(p):
            nonlocal allowed
            allowed=False;self.assertLess(self.lib.rah_current(p),0)
            allowed=True;self.assertLess(self.lib.rah_current(p),0);return 0
        rc,r,_=self.handoff(consume=consume,gate=lambda:allowed)
        self.assertEqual((rc,r.entered,r.consumer_result,r.current_failed),(1,1,0,1))

    def test_static_handoff_does_not_revive_after_a_failed_guard(self):
        self.schema['fields'][-1]['dynamic']=False;self.declare();allowed=True
        def consume(p):
            nonlocal allowed
            allowed=False;self.assertLess(self.lib.rah_current(p),0)
            allowed=True;self.assertLess(self.lib.rah_current(p),0);return 0
        raw=self.request(values=dict(model='seed',credential=''))
        rc,r,_=self.handoff(raw,consume=consume,gate=lambda:allowed,dynamic=0)
        self.assertEqual((rc,r.entered,r.consumer_result,r.current_failed),(1,1,0,1))

    def test_guard_recursion_from_external_gate_is_refused_without_recursing(self):
        borrowed=[];refused=[]
        def consume(p):borrowed.append(p);self.assertEqual(self.lib.rah_current(p),0);return 0
        def gate():
            if borrowed:refused.append(self.lib.rah_current(borrowed[0]))
            return True
        self.assertEqual(self.handoff(consume=consume,gate=gate)[0],0)
        self.assertTrue(refused);self.assertTrue(all(rc<0 for rc in refused))

    def test_release_error_keeps_entered_result_and_releases_actual_fd_and_locks(self):
        before=self.visible();baseline=len(os.listdir('/proc/self/fd'))
        def consume(p):self.lib.rah_release_fault();return 0
        rc,r,seen=self.handoff(consume=consume)
        self.assertEqual((rc,r.entered,r.consumer_result,r.current_failed,r.release_failed),(1,1,0,0,1))
        self.assertEqual(len(seen),1);self.assertEqual(self.visible(),before)
        self.assertEqual(len(os.listdir('/proc/self/fd')),baseline);self.assert_free()
        self.assertLess(self.handoff()[0],0)

    def test_source_or_cache_change_during_callback_is_uncertain_without_repair(self):
        for kind in ('script','record','peer','cache','binding'):
            with self.subTest(kind=kind):
                self.declare();self.write_cache();self.session.load()
                def consume(p):
                    if kind=='script':self.script.write_bytes(b'# replaced\nexit 2\n')
                    elif kind=='record':self.policy(name='target.sh',label='late')
                    elif kind=='peer':self.peer(self.uploads)
                    elif kind=='cache':(self.cache/'dynamic.json').unlink()
                    else:self.binding.write_bytes(b'peer.sh\n')
                    self.assertLess(self.lib.rah_current(p),0);return 0
                rc,r,seen=self.handoff(consume=consume)
                self.assertEqual((rc,r.entered,r.current_failed),(1,1,1));self.assertEqual(len(seen),1)
                if (self.uploads/'peer.sh').exists():(self.uploads/'peer.sh').unlink()

    def test_nested_handoff_is_refused_without_invalidating_outer_borrow(self):
        def consume(p):
            self.assertLess(self.handoff(nested=True)[0],0)
            self.assertEqual(self.lib.rah_current(p),0);return 0
        rc,r,seen=self.handoff(consume=consume);self.assertEqual((rc,r.entered,len(seen)),(0,1,1))

    def test_static_schema_can_handoff_without_dynamic_cache(self):
        self.schema['fields'][-1]['dynamic']=False;self.declare()
        self.assertEqual(self.handoff(self.request(values=dict(model='seed',credential='')),dynamic=0)[0],0)

    def test_full_request_capacity_and_maximum_empty_action_use_original_registry(self):
        identifier='a'*32
        self.schema['actions'].append(dict(id=identifier,label='Empty',fields=[]))
        self.declare();self.write_cache()
        raw=self.request(action=identifier,values={});raw+=b' '*(8192-len(raw))
        rc,r,seen=self.handoff(raw)
        self.assertEqual((rc,r.entered,len(seen[0][2])),(0,1,8192))
        self.assertEqual(seen[0][1],identifier.encode())

    def test_dynamic_schema_requires_borrower_and_corrupt_or_reset_cache_never_enters(self):
        self.assertLess(self.handoff(dynamic=0)[0],0)
        (self.cache/'dynamic.json').write_bytes(b'bad');self.assertLess(self.handoff()[0],0)
        self.write_cache();p=self.cache/'dynamic.reset';p.write_bytes(b'');p.chmod(0o600)
        self.assertLess(self.handoff()[0],0)

    def test_all_observed_allocation_failures_are_before_consumer_and_scrub_private_memory(self):
        self.lib.ro_fault(0);self.assertEqual(self.handoff(preview=True)[0],0)
        count=self.lib.ro_memory(0);self.assertGreater(count,0)
        baseline=len(os.listdir('/proc/self/fd'));before=self.visible()
        for at in range(1,count+1):
            self.lib.ro_fault(at);rc,_,seen=self.handoff()
            self.assertLess(rc,0);self.assertEqual(seen,[]);self.assertEqual(self.visible(),before)
            self.assertEqual(len(os.listdir('/proc/self/fd')),baseline)
        self.lib.ro_fault(0)

    def test_native_and_sanitized_handoffs(self):
        for runner in self.handoff_runners:
            env=dict(os.environ,ASAN_OPTIONS='detect_leaks=1:abort_on_error=1',UBSAN_OPTIONS='halt_on_error=1')
            p=subprocess.run([str(runner),str(self.work)],capture_output=True,env=env,timeout=30)
            self.assertEqual((p.returncode,p.stderr),(0,b''),p.stdout);self.assertIn(b'cases=160',p.stdout)
            self.handoff_outputs.append(dict(name=runner.name,stdout=p.stdout.decode(),stderr_empty=True))


if __name__=='__main__':unittest.main()

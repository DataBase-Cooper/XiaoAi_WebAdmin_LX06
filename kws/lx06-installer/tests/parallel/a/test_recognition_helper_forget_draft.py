"""Original whole-record forget participates in the existing joint owner."""
import ctypes as C
import fcntl
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import unittest

import test_recognition_helper_save_draft as prior
from owner_transaction_draft import Gate, ScopedAudit
from selection_catalog_draft import Root

DRAFT, ROOT = prior.DRAFT, prior.ROOT


class Receipt(C.Structure):
    _fields_ = [('joint', prior.prior.Receipt)] + [(n, C.c_int) for n in
        ('helper_result', 'unlinked', 'sync_failed')]


class RecognitionHelperForget(unittest.TestCase):
    for _name in ('build','run_patch','peer','policy','audit','meta_write','new_session',
                  'declare','visible'):
        locals()[_name] = prior.RecognitionHelperSave.__dict__[_name]
    assert_free = prior.prior.RecognitionUnbind.__dict__['assert_free']

    @classmethod
    def setUpClass(cls):
        prior.RecognitionHelperSave.setUpClass.__func__(cls)
        spec=importlib.util.spec_from_file_location('helper_forget_extract',DRAFT/'extract-helper-forget.py')
        cls.forget_extractor=importlib.util.module_from_spec(spec);spec.loader.exec_module(cls.forget_extractor)
        body,pin=cls.forget_extractor.forget_body(cls.helper,name='rh_original_forget',
            unlink='rh_forget_unlink',sync='rh_forget_sync')
        cls.forget_pins=dict(original_forget_block=pin,adapted_forget=hashlib.sha256(body.encode()).hexdigest())
        (cls.work/'helper-forget.generated.h').write_text(body)
        with cls.wrapper.open('a') as out:
            out.write('#define calloc ro_calloc\n#define free ro_free\n'
                '#include "recognition-helper-forget.inc"\n#undef calloc\n#undef free\n'
                '#include "test-recognition-helper-forget.c"\n')
        cls.flags += ['-DLX06_RECOGNITION_HELPER_FORGET_FIXTURE','-Wl,--wrap=unlinkat']
        cls.sources += [str(DRAFT/'test-recognition-helper-forget-io.c')]
        cls.build('helper-forget.so',['-shared','-fPIC','-Wl,-z,defs'])
        cls.library=cls.work/'helper-forget.so';cls.lib=C.CDLL(str(cls.library))
        cls.lib.rr_config.argtypes=[C.c_int]*3
        cls.lib.rc_io_fault.argtypes=[C.c_char_p,C.c_int]
        cls.lib.ru_io_config.argtypes=[C.c_char_p,C.c_int]
        cls.lib.rfh_fixture.argtypes=[C.c_int,C.c_int,C.c_char_p,C.c_char_p,C.c_void_p,
            C.c_int,ScopedAudit,Gate,C.c_char_p,C.c_char_p,C.POINTER(Root),C.POINTER(C.c_void_p),
            C.c_void_p,C.c_void_p,C.POINTER(Receipt)]
        cls.forget_runners=[];cls.forget_outputs=[]
        for name,flags in [('helper-forget-runner',[]),('helper-forget-sanitized',
                ['-O1','-g','-fsanitize=address,undefined','-fno-omit-frame-pointer','-fno-pie','-no-pie'])]:
            cls.build(name,['-DREC_HELPER_FORGET_RUNNER',*flags]);cls.forget_runners.append(cls.work/name)
        cls.build('helper-forget-original',['-DREC_HELPER_FORGET_ORIGINAL'])
        if os.environ.get('LX06_HELPER_FORGET_REPORT'):
            def report():
                paths=[cls.wrapper,cls.work/'helper-forget.generated.h',cls.library,
                       *cls.forget_runners,cls.work/'helper-forget-original']
                Path(os.environ['LX06_HELPER_FORGET_REPORT']).write_text(json.dumps(dict(
                    extraction=cls.forget_pins,actually_executed_runners=cls.forget_outputs,
                    build_sha256={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}),indent=2)+'\n')
            cls.addClassCleanup(report)

    def setUp(self):
        prior.RecognitionHelperSave.setUp(self);self.lib.rfh_io_fault(0)

    def defaults_off(self):
        self.script.write_bytes(self.script.read_bytes().replace('小爱通道唤醒词: 暂停'.encode(),
            '小爱通道唤醒词: '.encode()))
        self.policy(name='target.sh',credential='fixture_private',count='99',removed='keep',
            lx06_ctl_v1=json.dumps({'小爱通道唤醒词':'暂停'},ensure_ascii=False))
        self.session.load()

    def forget(self,*,preview=False,audit=None,gate=None,nested=False):
        errors=[]
        @ScopedAudit
        def review(raw,scope,ctx):
            try:
                for path in (self.lock,self.store/'.lock'):
                    with path.open('rb') as fd:
                        with self.assertRaises(BlockingIOError):fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
                self.assertEqual(self.lib.rh_buffers_clear(),1)
                return 0 if (audit or self.audit)(json.loads(raw)) is True else -1
            except BaseException as e:errors.append(e);return -1
        @Gate
        def check(ctx):
            try:return 0 if gate is None or gate() is True else -1
            except BaseException as e:errors.append(e);return -1
        s=self.session;r=Receipt(prior.prior.Receipt(*([77]*5)),77,77,77)
        a,b=[C.create_string_buffer(b'Z'*8193,8193) for _ in range(2)]
        rc=self.lib.rfh_fixture(s.dir,s.parent,s.entry,s.name,s.revision,int(preview),review,check,
            os.fsencode(self.wake),os.fsencode(self.locks),s.roots,s.ancestors,a,b,C.byref(r))
        if errors:raise errors[0]
        if rc:self.assertEqual((a.raw,b.raw),(b'Z'*8193,b'Z'*8193))
        if not nested:
            self.assertEqual(self.lib.rh_private_clear(),1)
            self.assertEqual((self.lib.ro_memory(1),self.lib.ro_memory(2)),(0,0))
        self.assertEqual(self.lib.rec_test_calls(),0)
        return rc,r,(a.value,b.value)

    def test_forget_uses_absent_defaults_and_clears_only_invalid_target_binding(self):
        self.defaults_off();seen=[]
        def audit(candidate):
            self.audit(candidate);seen.append(candidate);return True
        rc,r,views=self.forget(audit=audit)
        self.assertEqual((rc,r.helper_result,r.unlinked,r.sync_failed),(0,0,1,0))
        self.assertEqual((r.joint.settings_result,r.joint.required,r.joint.attempted,r.joint.binding_result),(0,1,1,0))
        self.assertFalse(self.record.exists());self.assertEqual(self.binding.read_bytes(),b'')
        self.assertEqual(seen[0]['channel']['official'],'');self.assertEqual(seen[0]['overridden'],[])
        self.assertEqual(json.loads(views[1])['effective']['official'],'off');self.assert_free()

    def test_enabled_default_preserves_binding_and_whole_record_is_deleted(self):
        self.policy(name='target.sh',credential='fixture_private',count='99',removed='keep');self.session.load()
        rc,r,_=self.forget()
        self.assertEqual((rc,r.unlinked,r.joint.required),(0,1,0))
        self.assertFalse(self.record.exists());self.assertEqual(self.binding.read_bytes(),b'target.sh\n')

    def test_preview_does_not_delete_clear_or_advance_loaded_revision(self):
        self.defaults_off();before=self.visible();inode=self.record.stat().st_ino
        rc,r,_=self.forget(preview=True)
        self.assertEqual((rc,r.helper_result,r.unlinked,r.joint.required,r.joint.attempted),(0,-1,0,1,0))
        self.assertEqual((self.visible(),self.record.stat().st_ino),(before,inode))
        self.assertEqual(self.forget()[0],0)

    def test_missing_record_does_not_materialize_defaults_and_invalidates_editor(self):
        rc,r,_=self.forget();self.assertEqual((rc,r.unlinked,r.helper_result),(0,0,0))
        self.assertFalse(self.record.exists());self.assertLess(self.forget()[0],0)
        self.session.load();self.assertEqual(self.forget()[0],0)

    def test_success_requires_explicit_reload_before_another_action(self):
        self.defaults_off();self.assertEqual(self.forget()[0],0)
        r=self.forget()[1];self.assertEqual(r.unlinked,77)
        self.session.load();self.assertEqual(self.forget()[0],0)

    def test_stale_loaded_record_refuses_and_keeps_receipt_sentinel(self):
        self.policy(name='target.sh',label='changed');before=self.visible()
        rc,r,_=self.forget();self.assertLess(rc,0);self.assertEqual(r.unlinked,77)
        self.assertEqual(self.visible(),before);self.assertEqual(self.audits,0)

    def test_bad_default_candidate_or_peer_refuses_before_delete(self):
        self.defaults_off();self.peer(self.persistent,raw=b'# LX06-LOCAL-CHANNEL: play{query}\nexit 2\n')
        self.policy(policy={'recognition':{'regex_enabled':False}})
        before=self.visible();self.assertLess(self.forget()[0],0)
        self.assertEqual(self.visible(),before);self.assertEqual(self.audits,0)

    def test_selection_shadow_and_original_metadata_are_preserved(self):
        self.defaults_off();self.peer(self.uploads,raw=b'bad\xff\n');p=self.peer(self.persistent)
        self.meta_write(b'ghost.sh|1\npeer.sh|2\ntarget.sh|3\n');before=(p.read_bytes(),self.meta.read_bytes())
        self.assertEqual(self.forget()[0],0);self.assertEqual((p.read_bytes(),self.meta.read_bytes()),before)

    def test_change_or_revocation_during_audit_never_deletes(self):
        for kind in ('record','script','binding','peer','gate'):
            with self.subTest(kind=kind):
                self.setUp();self.defaults_off();allowed=[True]
                def audit(candidate):
                    self.audit(candidate)
                    if kind=='record':self.policy(name='target.sh',label='changed')
                    elif kind=='script':self.script.write_bytes(self.script.read_bytes()+b'# changed\n')
                    elif kind=='binding':self.binding.write_bytes(b'other.sh\n')
                    elif kind=='peer':self.peer(self.persistent)
                    else:allowed[0]=False
                    return True
                self.assertLess(self.forget(audit=audit,gate=lambda:allowed[0])[0],0)
                self.assertTrue(self.record.exists())

    def test_nested_call_refuses_without_disturbing_outer_owner(self):
        self.defaults_off()
        def audit(candidate):
            self.assertLess(self.forget(nested=True)[0],0);return self.audit(candidate)
        self.assertEqual(self.forget(audit=audit)[0],0)

    def test_unlink_failure_is_precommit_and_original_errno_is_preserved(self):
        self.defaults_off();before=self.visible();self.lib.rfh_io_fault(1)
        rc,r,_=self.forget();self.assertLess(rc,0);self.assertEqual((r.helper_result,r.unlinked),(77,77))
        self.assertEqual(self.visible(),before);self.lib.rfh_io_fault(0)
        self.assertEqual(self.forget()[0],0)

    def test_settings_sync_uncertainty_reports_deleted_without_clearing_binding(self):
        self.defaults_off();self.lib.wo_fault(2)
        rc,r,_=self.forget();self.assertEqual((rc,r.helper_result,r.unlinked,r.sync_failed),(1,0,1,1))
        self.assertEqual((r.joint.settings_result,r.joint.attempted),(1,0))
        self.assertFalse(self.record.exists());self.assertEqual(self.binding.read_bytes(),b'target.sh\n')
        self.assertLess(self.forget()[0],0)

    def test_binding_failure_is_partial_and_does_not_restore_deleted_record(self):
        self.defaults_off();self.lib.ru_io_config(os.fsencode(self.wake),1)
        rc,r,_=self.forget();self.assertEqual((rc,r.unlinked,r.joint.required,r.joint.attempted),(2,1,1,1))
        self.assertNotEqual(r.joint.binding_result,0);self.assertFalse(self.record.exists())
        self.assertEqual(self.binding.read_bytes(),b'target.sh\n');self.assertLess(self.forget()[0],0)

    def test_binding_sync_uncertainty_is_postcommit(self):
        self.defaults_off();self.lib.ru_io_config(os.fsencode(self.wake),2)
        rc,r,_=self.forget();self.assertEqual((rc,r.unlinked,r.joint.binding_result),(1,1,1))
        self.assertFalse(self.record.exists());self.assertEqual(self.binding.read_bytes(),b'')

    def test_other_missing_empty_binding_and_official_kws_are_independent(self):
        switch=self.wake/'official_xiaoai';switch.write_bytes(b'0');switch.chmod(0o600)
        for raw in (b'other.sh\n',b'',None):
            with self.subTest(raw=raw):
                self.defaults_off()
                if raw is None:self.binding.unlink(missing_ok=True)
                else:self.binding.write_bytes(raw)
                rc,r,_=self.forget();self.assertEqual((rc,r.joint.required,r.joint.attempted),(0,0,0))
                self.assertEqual(self.binding.read_bytes() if self.binding.exists() else None,raw)
                self.assertEqual(switch.read_bytes(),b'0')

    def test_dynamic_fields_need_no_cache_and_invalid_ordinary_defaults_are_not_applied(self):
        self.schema['fields'][0].update(type='select',dynamic=True,options=['seed'],default='seed')
        self.schema['fields'][2]['env']='LX06_FIXTURE_FORGET_COUNT';self.declare();self.defaults_off()
        try:
            os.environ['LX06_FIXTURE_FORGET_COUNT']='999'
            self.assertEqual(self.forget()[0],0)
        finally:os.environ.pop('LX06_FIXTURE_FORGET_COUNT',None)

    def test_reserved_helper_declaration_and_missing_extension_are_refused(self):
        for name in ('fixture_rec','lx06_ctl_v1',None):
            with self.subTest(name=name):
                if name is None:self.script.write_bytes(b'# LX06-LOCAL-CHANNEL: play{query}\nexit 2\n');self.session.load()
                else:
                    old=self.schema['fields'][0]['name'];self.schema['fields'][0]['name']=name
                    for action in self.schema['actions']:
                        action['fields']=[name if n==old else n for n in action['fields']]
                    with self.assertRaises(ValueError):self.declare()
                before=self.visible();self.assertLess(self.forget()[0],0);self.assertEqual(self.visible(),before)

    def test_pinned_original_helper_forget_comparator_never_executes_script(self):
        self.defaults_off()
        p=subprocess.run([str(self.work/'helper-forget-original'),'forget',str(self.script)],capture_output=True)
        self.assertEqual((p.returncode,p.stdout,p.stderr),(0,b'',b''));self.assertFalse(self.record.exists())
        self.assertEqual(self.binding.read_bytes(),b'target.sh\n') # original helper has no wake owner
        altered=self.work/'forget-drift.c';altered.write_bytes(self.helper.read_bytes()+b'\n/* drift */\n')
        with self.assertRaises(ValueError):self.forget_extractor.forget_body(altered,name='unused')

    def test_exact_record_capacity_is_not_a_larger_forget_carrier(self):
        values={f'removed{i}':'x'*2000 for i in range(4)}
        raw=json.dumps(values,separators=(',',':')).encode()
        # Leave each unknown scalar below the retained helper's 2048B limit.
        for key in values:
            take=min(2048-len(values[key]),8192-len(raw))
            values[key]+='x'*take;raw=json.dumps(values,separators=(',',':')).encode()
        self.assertEqual(len(raw),8192);self.record.write_bytes(raw);self.record.chmod(0o600);self.session.load()
        self.assertEqual(self.forget()[0],0);self.assertFalse(self.record.exists())
        self.session.load();self.record.write_bytes(raw+b' ')
        self.assertLess(self.forget()[0],0);self.assertEqual(self.record.read_bytes(),raw+b' ')

    def test_initial_allocation_or_busy_existing_locks_never_mutates(self):
        self.defaults_off();before=self.visible();self.lib.ro_fault(1)
        self.assertLess(self.forget()[0],0);self.assertEqual(self.visible(),before);self.lib.ro_fault(0)
        for path in (self.store/'.lock',self.lock):
            with path.open('rb') as fd:
                fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
                self.assertLess(self.forget()[0],0);self.assertEqual(self.visible(),before)

    def test_plain_and_sanitizer_execute_joint_forget_failure_and_release_cycles(self):
        for binary in self.forget_runners:
            p=subprocess.run([str(binary),str(self.work)],capture_output=True,text=True,
                env={**os.environ,'ASAN_OPTIONS':'detect_leaks=1:halt_on_error=1'},timeout=90)
            self.assertEqual(p.returncode,0,p.stdout+p.stderr);self.assertEqual(p.stderr,'')
            self.assertIn('20 helper-forget cycles; cases=160',p.stdout)
            self.forget_outputs.append(dict(binary=binary.name,stdout=p.stdout.strip()))


if __name__=='__main__':unittest.main()

"""Original helper value validation, one retained joint owner; host fixtures only."""
import ctypes as C
import fcntl
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import unittest

import test_recognition_unbind_draft as prior
from owner_transaction_draft import Gate, ScopedAudit
from selection_catalog_draft import Root
from settings_draft import Invalid

DRAFT, ROOT = prior.DRAFT, prior.ROOT


class RecognitionHelperSave(unittest.TestCase):
    for _name in ('build', 'run_patch', 'peer', 'policy', 'audit', 'meta_write', 'new_session'):
        locals()[_name] = prior.RecognitionUnbind.__dict__[_name]

    @classmethod
    def setUpClass(cls):
        prior.RecognitionUnbind.setUpClass.__func__(cls)
        spec = importlib.util.spec_from_file_location('helper_extract', DRAFT/'extract-helper-save.py')
        cls.extractor = importlib.util.module_from_spec(spec);spec.loader.exec_module(cls.extractor)
        cls.helper = ROOT/'kws/lx06-installer/runtime/model-adapter/script-settings.c'
        cls.save_pins = cls.extractor.extract(cls.helper, cls.work/'helper-save.generated.h')
        with cls.wrapper.open('a') as out:
            out.write('#define calloc ro_calloc\n#define free ro_free\n'
                '#include "recognition-helper-save.inc"\n#undef calloc\n#undef free\n'
                '#include "test-recognition-helper-save.c"\n')
        cls.flags += ['-DLX06_RECOGNITION_HELPER_SAVE_FIXTURE']
        cls.build('helper-save.so', ['-shared', '-fPIC', '-Wl,-z,defs'])
        cls.library = cls.work/'helper-save.so';cls.lib = C.CDLL(str(cls.library))
        cls.lib.rr_config.argtypes = [C.c_int]*3
        cls.lib.rc_io_fault.argtypes = [C.c_char_p, C.c_int]
        cls.lib.ru_io_config.argtypes = [C.c_char_p, C.c_int]
        cls.lib.rh_fixture_apply.argtypes = [C.c_int, C.c_int, C.c_char_p, C.c_char_p,
            C.c_void_p, C.c_void_p, C.c_size_t, C.c_char_p, C.c_char_p, C.c_int, C.c_int,
            ScopedAudit, Gate, C.c_char_p, C.c_char_p, C.POINTER(Root), C.POINTER(C.c_void_p),
            C.c_void_p, C.c_void_p, C.POINTER(prior.Receipt)]
        cls.helper_runners = [];cls.outputs = []
        for name, flags in [('helper-runner', []), ('helper-sanitized',
                ['-O1', '-g', '-fsanitize=address,undefined', '-fno-omit-frame-pointer', '-fno-pie', '-no-pie'])]:
            cls.build(name, ['-DREC_HELPER_RUNNER', *flags]);cls.helper_runners.append(cls.work/name)
        if os.environ.get('LX06_HELPER_SAVE_REPORT'):
            def report():
                paths = [cls.wrapper, cls.work/'helper-save.generated.h', cls.library, *cls.helper_runners]
                Path(os.environ['LX06_HELPER_SAVE_REPORT']).write_text(json.dumps(dict(
                    extraction=cls.save_pins, actually_executed_runners=cls.outputs,
                    build_sha256={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}), indent=2)+'\n')
            cls.addClassCleanup(report)

    def setUp(self):
        prior.RecognitionUnbind.setUp(self)
        self.schema = dict(version=1, title='Fixture settings', fields=[
            dict(name='label', label='Label', type='text', default='fixture default'),
            dict(name='credential', label='Credential', type='password'),
            dict(name='count', label='Count', type='number', format='integer', min=1, max=10, default='2')],
            actions=[dict(id='save', label='Save', fields=['label','credential','count']),
                     dict(id='other', label='Unavailable', fields=['label','credential','count'])])
        self.declare()

    def declare(self):
        header = ('# LX06-OFFICIALWAKEUP: on\n# LX06-LOCAL-CHANNEL: 播放{query}\n'
                  '# 小爱通道唤醒词: 暂停\n# LX06-EXTENSION-BEGIN\n# ')
        self.script.write_bytes(header.encode()+json.dumps(self.schema).encode()+b'\n# LX06-EXTENSION-END\nexit 2\n')
        self.session.load()

    def apply(self, values=None, *, raw=None, changes=None, ctl=None, preview=False, audit=None, gate=None, nested=False):
        raw = raw if raw is not None else json.dumps(dict(action='save', values=values or dict(
            label='fixture edited', credential='', count='3'))).encode()
        errors = []
        @ScopedAudit
        def review(data, scope, ctx):
            try:
                with self.lock.open('rb') as f:
                    with self.assertRaises(BlockingIOError):fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
                return 0 if (audit or self.audit)(json.loads(data)) is True else -1
            except BaseException as e:errors.append(e);return -1
        @Gate
        def check(ctx):
            try:return 0 if gate is None or gate() is True else -1
            except BaseException as e:errors.append(e);return -1
        s = self.session;receipt = prior.Receipt(*([77]*5))
        a, b = [C.create_string_buffer(b'Z'*8193,8193) for _ in range(2)]
        # Deliberately supply no trailing NUL: native adapter must bound/copy.
        source = (C.c_char*len(raw)).from_buffer_copy(raw)
        patch = json.dumps(changes or {}).encode()
        control = json.dumps(ctl,ensure_ascii=False).encode() if ctl is not None else None
        rc = self.lib.rh_fixture_apply(s.dir,s.parent,s.entry,s.name,s.revision,source,len(raw),
            patch,control,0,preview,review,check,os.fsencode(self.wake),os.fsencode(self.locks),
            s.roots,s.ancestors,a,b,C.byref(receipt))
        if errors:raise errors[0]
        if rc:self.assertEqual((a.raw,b.raw),(b'Z'*8193,b'Z'*8193))
        if not nested:
            self.assertEqual(self.lib.rh_private_clear(),1)
            self.assertEqual((self.lib.ro_memory(1),self.lib.ro_memory(2)),(0,0))
        self.assertEqual(self.lib.rec_test_calls(),0)
        return rc,receipt

    def visible(self):
        return (self.record.read_bytes() if self.record.exists() else None,self.binding.read_bytes())

    def test_save_merges_unknown_password_ctl_and_recognition_then_unbinds(self):
        self.policy(name='target.sh',policy={},credential='fixture_private',removed='keep',
            lx06_ctl_v1=json.dumps({'LX06-LOCAL-CHANNEL':'播放{query}'}))
        self.session.load()
        rc,receipt=self.apply(changes={'official.mode':'off'})
        self.assertEqual(rc,0);self.assertEqual((receipt.required,receipt.attempted,receipt.binding_result),(1,1,0))
        record=json.loads(self.record.read_bytes())
        self.assertEqual([record[k] for k in ('label','credential','count','removed')],
            ['fixture edited','fixture_private','3','keep'])
        self.assertEqual(json.loads(record['fixture_rec'])['channels']['official']['mode'],'off')
        self.assertEqual(self.binding.read_bytes(),b'');self.assertEqual(self.audits,1)

    def test_preview_audits_full_candidate_without_disk_or_revision_advance(self):
        before=self.visible()
        self.assertEqual(self.apply(changes={'official.mode':'off'},preview=True)[0],0)
        self.assertEqual(self.visible(),before)
        self.assertEqual(self.apply(changes={'official.mode':'off'})[0],0)

    def test_helper_ctl_and_recognition_are_one_candidate_and_private_buffers_clear_before_audit(self):
        seen=[]
        def audit(candidate):
            self.audit(candidate);self.assertEqual(self.lib.rh_buffers_clear(),1)
            seen.append(candidate['channel']['local']);return True
        rc,receipt=self.apply(ctl=dict(version=1,values={'LX06-LOCAL-CHANNEL':'','小爱通道唤醒词':''}),
            changes={'local.mode':'off','official.mode':'off'},audit=audit)
        self.assertEqual(rc,0);self.assertEqual(seen,[''])
        self.assertEqual((receipt.required,receipt.attempted),(1,1))
        record=json.loads(self.record.read_bytes())
        self.assertEqual(record['label'],'fixture edited')
        self.assertEqual(json.loads(record['lx06_ctl_v1']),{'LX06-LOCAL-CHANNEL':'','小爱通道唤醒词':''})
        self.assertEqual(self.binding.read_bytes(),b'')

    def test_invalid_recognition_after_valid_helper_request_preserves_everything(self):
        self.policy(name='target.sh',label='old',credential='fixture_private');self.session.load()
        before=self.visible()
        self.assertLess(self.apply(changes={'local.mode':'unknown'})[0],0)
        self.assertEqual(self.visible(),before);self.assertEqual(self.audits,0)

    def test_original_schema_and_action_validation_refuse_before_any_commit(self):
        valid=dict(action='save',values=dict(label='x',credential='',count='3'))
        cases=[b'',b'{}',b'\xff',json.dumps(dict(valid,action='other')).encode(),
            json.dumps(dict(valid,values=dict(label='x',credential='',count='11'))).encode(),
            json.dumps(dict(valid,values=dict(label='x',credential='',count=True))).encode(),
            json.dumps(dict(valid,values=dict(label='x',count='3'))).encode(),
            json.dumps(dict(valid,values=dict(**valid['values'],extra='x'))).encode(),
            b'{"action":"save","values":{"label":"a","label":"b","credential":"","count":"3"}}',
            json.dumps(valid).encode()+b'\x00',b'x'*8193]
        before=self.visible()
        for raw in cases:
            with self.subTest(raw=raw[:32]):
                self.assertLess(self.apply(raw=raw)[0],0);self.assertEqual(self.visible(),before)
        self.assertEqual(self.audits,0)

    def test_field_byte_limit_and_explicit_empty_remain_original(self):
        self.assertEqual(self.apply(dict(label='',credential='',count='3'))[0],0)
        self.assertEqual(json.loads(self.record.read_bytes())['label'],'')
        self.assertLess(self.apply(dict(label='x'*2049,credential='',count='3'))[0],0)
        self.assertEqual(self.apply(dict(label='x'*2048,credential='',count='3'))[0],0)

    def test_saved_invalid_retained_field_refuses_without_overwrite(self):
        self.policy(name='target.sh',count='99');self.session.load();before=self.visible()
        self.assertLess(self.apply()[0],0);self.assertEqual(self.visible(),before)

    def test_environment_default_is_validated_by_original_defaults(self):
        self.schema['fields'][2]['env']='LX06_FIXTURE_HELPER_COUNT';self.declare()
        try:
            os.environ['LX06_FIXTURE_HELPER_COUNT']='99'
            self.assertLess(self.apply()[0],0);self.assertFalse(self.record.exists())
            os.environ['LX06_FIXTURE_HELPER_COUNT']='4'
            self.assertEqual(self.apply()[0],0)
        finally:os.environ.pop('LX06_FIXTURE_HELPER_COUNT',None)

    def test_reserved_recognition_declaration_refuses_even_when_not_in_action(self):
        self.schema['fields'].append(dict(name='fixture_rec',label='Forbidden',type='text',default='{}'))
        with self.assertRaises(Invalid):self.declare()
        before=self.visible()
        self.assertLess(self.apply()[0],0);self.assertEqual(self.visible(),before)

    def test_absent_declaration_cannot_reuse_prior_targets_helper_schema(self):
        self.script.write_bytes(b'# LX06-OFFICIALWAKEUP: on\n# local target without extension\nexit 2\n')
        self.session.load();before=self.visible()
        self.assertLess(self.apply()[0],0);self.assertEqual(self.visible(),before)

    def test_dynamic_schema_refuses_until_original_cache_owner_is_composed(self):
        self.schema['fields'].append(dict(name='model',label='Model',type='select',dynamic=True,options=['fixture']))
        self.declare();before=self.visible()
        self.assertLess(self.apply()[0],0);self.assertEqual(self.visible(),before)

    def test_peer_policy_rejection_preserves_all_fields_and_binding(self):
        self.peer(self.persistent,raw=b'# LX06-PHONE-APPS: last\n# LX06-LAST-CTL: play{query} => play q={query}\nexit 2\n')
        self.policy(policy={'recognition':{'regex_enabled':False}})
        before=self.visible();self.assertLess(self.apply()[0],0)
        self.assertEqual(self.visible(),before);self.assertEqual(self.audits,0)

    def test_loaded_record_or_target_selection_stale_refuses(self):
        self.policy(name='target.sh',label='newer')
        before=self.visible();self.assertLess(self.apply()[0],0);self.assertEqual(self.visible(),before)
        self.session.load();self.peer(self.persistent,'target.sh',raw=self.script.read_bytes())
        self.assertLess(self.apply()[0],0);self.assertEqual(self.visible(),before)

    def test_callback_mutation_and_permission_revocation_refuse_before_commit(self):
        for target in ('script','peer','record','permission'):
            with self.subTest(target=target):
                self.setUp();p=self.peer(self.persistent);before=self.visible();allowed=True
                def audit(candidate):
                    nonlocal allowed
                    self.audit(candidate)
                    if target=='script':self.script.write_bytes(self.script.read_bytes()+b'# change\n')
                    elif target=='peer':p.write_bytes(p.read_bytes()+b'# change\n')
                    elif target=='record':self.policy(name='target.sh',label='other writer')
                    else:allowed=False
                    return True
                self.assertLess(self.apply(audit=audit,gate=lambda:allowed)[0],0)
                self.assertEqual(self.binding.read_bytes(),before[1])
                if target!='record':self.assertEqual(self.visible(),before)
                else:self.assertEqual(json.loads(self.record.read_bytes()),dict(label='other writer'))

    def test_nested_save_rejected_while_same_original_locks_are_held(self):
        def audit(candidate):
            self.audit(candidate);self.assertLess(self.apply(nested=True)[0],0);return True
        self.assertEqual(self.apply(audit=audit)[0],0)

    def test_settings_failure_and_fsync_uncertainty_are_not_success(self):
        for mode,expected in ((1,-1),(3,-1),(2,1)):
            self.setUp();before=self.visible();self.lib.wo_fault(mode)
            rc,receipt=self.apply(changes={'official.mode':'off'})
            if expected<0:self.assertLess(rc,0);self.assertEqual(self.visible(),before)
            else:
                self.assertEqual(rc,1);self.assertEqual(receipt.settings_result,1)
                self.assertEqual(receipt.attempted,0);self.assertTrue(self.record.exists())
                self.assertEqual(self.binding.read_bytes(),before[1])
                self.assertLess(self.apply()[0],0)
            self.lib.wo_fault(0)

    def test_unbind_partial_commit_keeps_all_saved_fields_and_invalidates_editor(self):
        self.lib.ru_io_config(os.fsencode(self.wake),1)
        rc,receipt=self.apply(changes={'official.mode':'off'})
        self.assertEqual(rc,2);self.assertEqual(receipt.settings_result,0)
        self.assertEqual(json.loads(self.record.read_bytes())['label'],'fixture edited')
        self.assertEqual(self.binding.read_bytes(),b'target.sh\n')
        before=self.visible();self.lib.ru_io_config(os.fsencode(self.wake),0)
        self.assertLess(self.apply()[0],0);self.assertEqual(self.visible(),before)
        self.session.load();self.assertEqual(self.apply()[0],0)

    def test_complete_record_8192_boundary_includes_preserved_unknown_bytes(self):
        self.assertEqual(self.apply()[0],0)
        raw=self.record.read_bytes();fixed=len(raw)+len(b',"opaque":""')
        # Exactly 8192B after original known-field merge; no second store.
        self.record.write_bytes(raw[:-1]+b',"opaque":"'+b'x'*(8192-fixed)+b'"}')
        self.assertEqual(len(self.record.read_bytes()),8192);self.session.load()
        self.assertEqual(self.apply()[0],0)
        before=self.visible()
        self.assertLess(self.apply(dict(label='fixture edited!',credential='',count='3'))[0],0)
        self.assertEqual(self.visible(),before)

    def test_observed_allocation_failures_preserve_record_and_clear_private_buffers(self):
        self.lib.ro_fault(0);self.assertEqual(self.apply()[0],0);count=self.lib.ro_memory(0)
        for at in range(1,count+1):
            self.lib.ro_fault(0);self.session.load();self.lib.ro_fault(at)
            before=self.visible();self.assertLess(self.apply(dict(label='changed',credential='',count='3'))[0],0)
            self.assertEqual(self.visible(),before)
        self.lib.ro_fault(0)

    def test_extractor_drift_private_output_and_fixture_guard(self):
        changed=self.work/'changed-helper.c';changed.write_bytes(self.helper.read_bytes()+b'\n')
        with self.assertRaises(ValueError):self.extractor.extract(changed,self.work/'bad.generated.h')
        with self.assertRaises(ValueError):self.extractor.extract(self.helper,self.helper)
        source=self.work/'forbidden-helper.c';source.write_text('#include "'+str(DRAFT/'recognition-helper-save.inc')+'"\n')
        result=subprocess.run(['gcc','-fsyntax-only',str(source)],capture_output=True,text=True)
        self.assertNotEqual(result.returncode,0);self.assertIn('recognition helper save is fixture-only',result.stderr)

    def test_native_normal_and_sanitizer_real_owner_cycles(self):
        for binary in self.helper_runners:
            result=subprocess.run([str(binary),str(self.work)],capture_output=True,text=True,
                env={**os.environ,'ASAN_OPTIONS':'detect_leaks=1:halt_on_error=1'},timeout=90)
            self.assertEqual(result.returncode,0,result.stdout+result.stderr)
            self.assertIn('20 helper cycles',result.stdout);self.assertEqual(result.stderr,'')
            self.outputs.append(dict(binary=binary.name,stdout=result.stdout.strip()))


if __name__=='__main__':unittest.main()

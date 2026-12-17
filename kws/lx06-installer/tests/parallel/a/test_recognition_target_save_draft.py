"""Complete target save/restore in the original locked transaction."""
import ctypes as C
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import unittest

import test_recognition_target_preview_draft as prior
from recognition_target_save_draft import RecognitionTargetSave
from owner_transaction_draft import ScopedAudit, Gate
from settings_draft import Invalid

DRAFT = prior.DRAFT


class RecognitionTargetSaveTest(prior.RecognitionTargetPreviewTest):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        old = cls.lib
        spec = importlib.util.spec_from_file_location('target_save_prepare',
                                                     DRAFT/'prepare-recognition-target-save.py')
        cls.save_preparer = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cls.save_preparer)
        cls.save_composition = cls.save_preparer.prepare(cls.wrapper, cls.work)
        cls.wrapper = Path(cls.save_composition['wrapper'])
        marker = '#include "test-recognition-target-preview.c"'
        text = cls.wrapper.read_text()
        if text.count(marker) != 1:
            raise AssertionError('original native preview driver drift')
        text = text.replace(marker, '#ifdef RTS_RUNNER\n#define RTP_RUNNER\n'
            '#define main rts_prior_preview_main\n#endif\n'+marker+
            '\n#ifdef RTS_RUNNER\n#undef main\n#endif', 1)
        cls.wrapper.write_text(text+'\n#include "test-recognition-target-save.c"\n')
        cls.sources[1] = str(cls.wrapper)
        cls.build('recognition-target-save.so', ['-shared', '-fPIC', '-Wl,-z,defs'])
        cls.library = cls.work/'recognition-target-save.so'
        cls.lib = C.CDLL(str(cls.library))
        for name, fn in old.__dict__.items():
            if isinstance(fn, C._CFuncPtr):
                target = getattr(cls.lib, name)
                target.argtypes, target.restype = fn.argtypes, fn.restype
        cls.save_runners = []
        for name, extra in [('target-save-normal', []), ('target-save-sanitized',
                ['-O1','-g','-fsanitize=address,undefined','-fno-omit-frame-pointer','-fno-pie','-no-pie'])]:
            cls.build(name, ['-DRTS_RUNNER', *extra])
            cls.save_runners.append(cls.work/name)

    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        report = os.environ.get('LX06_RECOGNITION_DECLARATION_REPORT')
        if report:
            path = Path(report)
            data = json.loads(path.read_text())
            data['save_composition'] = cls.save_composition
            data['artifacts'].update({p.name:hashlib.sha256(p.read_bytes()).hexdigest()
                                      for p in cls.save_runners})
            path.write_text(json.dumps(data, indent=2)+'\n')

    def writer(self, **kwargs):
        editor = RecognitionTargetSave(self.session, gate=lambda: True, **kwargs)
        self.addCleanup(editor.close)
        return editor

    def save(self, editor, changes=None, **kwargs):
        return editor.save(changes or {}, kwargs.pop('audit', self.audit),
                           gate=kwargs.pop('gate', lambda: True), **kwargs)

    def assert_spent(self, editor):
        self.assertTrue(editor.spent)
        self.assertFalse(editor.snapshot.handle)
        with self.assertRaises(Invalid): self.save(editor)
        self.assertEqual(self.lib.rtv_test_live(), 0)

    def test_full_save_patch_keeps_complete_master_and_unrelated_record(self):
        self.full();self.policy(name='target.sh', opaque='synthetic_private')
        editor = self.writer();before = self.script.read_bytes(), self.session.revision.value
        result = self.save(editor, {'local.mode':'off'})
        self.assertEqual((result['rc'],result['outcome'],result['needs_readback']), (0,'confirmed',True))
        self.assertEqual(len(result['ctl']['apps'][0]['rows']),287)
        self.assertEqual(result['ctl']['apps'][0]['rows'],[v for k,v in self.snapshots.declaration.fields
                         if k=='LX06-QISHUI-CTL'])
        self.assertEqual(result['ctl']['channel']['local'],
                         dict(self.snapshots.declaration.fields)['LX06-LOCAL-CHANNEL'])
        self.assertEqual(result['recognition']['effective']['dispatch'],'direct')
        record = json.loads(self.record.read_bytes())
        self.assertEqual(record['opaque'],'synthetic_private')
        self.assertEqual(json.loads(record['fixture_rec'])['channels']['local']['mode'],'off')
        self.assertLess(len(self.record.read_bytes()),8192)
        self.assertNotIn(b'LX06-QISHUI-CTL',self.record.read_bytes())
        self.assertNotIn('synthetic_private',json.dumps(result))
        self.assertEqual((self.script.read_bytes(),self.session.revision.value),before)
        self.assert_spent(editor)
        with self.view() as reread: self.assertEqual(reread.public,result['ctl'])

    def test_full_save_selected_recognition_and_ctl_restore_same_candidate(self):
        self.full();self.policy(name='target.sh', opaque='synthetic_private',
            policy=dict(channels=dict(local=dict(mode='off'))),
            lx06_ctl_v1=json.dumps({'LX06-LOCAL-CHANNEL':''}))
        editor=self.writer()
        result=self.save(editor,restore=['local'],ctl=dict(action='ctl-restore',
            body=dict(version=1,keys=['LX06-LOCAL-CHANNEL'])))
        self.assertEqual(result['rc'],0)
        self.assertEqual(result['recognition']['effective']['dispatch'],'listen')
        self.assertEqual(result['ctl']['channel']['local'],
                         dict(self.snapshots.declaration.fields)['LX06-LOCAL-CHANNEL'])
        self.assertEqual(json.loads(self.record.read_bytes()),{'opaque':'synthetic_private'})
        self.assert_spent(editor)

    def test_full_save_explicit_empty_preserved_until_selected_restore(self):
        self.full();editor=self.writer()
        result=self.save(editor,ctl=dict(action='ctl-save',body=dict(version=1,
            values={'LX06-LOCAL-CHANNEL':''})))
        self.assertEqual(result['rc'],0)
        self.assertEqual(result['ctl']['channel']['local'],'')
        self.assertEqual(result['recognition']['effective']['dispatch'],'direct')
        self.assert_spent(editor)
        restored=self.save(self.writer(),ctl=dict(action='ctl-restore',body=dict(version=1,
            keys=['LX06-LOCAL-CHANNEL'])))
        self.assertEqual(restored['rc'],0)
        self.assertEqual(restored['recognition']['effective']['dispatch'],'listen')

    def test_full_save_noop_keeps_missing_record_absent(self):
        self.full();editor=self.writer()
        self.assertEqual(self.save(editor)['rc'],0)
        self.assertFalse(self.record.exists());self.assert_spent(editor)

    def test_full_save_record_capacity_exact_and_overflow_preserve_old(self):
        self.full()
        raw=b'{"opaque":"'+b'x'*(8192-13)+b'"}'
        self.record.write_bytes(raw);self.record.chmod(0o600)
        before=self.record.read_bytes(),self.record.stat().st_ino
        self.assertEqual(self.save(self.writer())['rc'],0)
        editor=self.writer();out=self.save(editor,{'local.mode':'off'})
        self.assertNotEqual(out['rc'],0);self.assertIsNone(out['ctl'])
        self.assertEqual((self.record.read_bytes(),self.record.stat().st_ino),before)
        self.assert_spent(editor)

    def test_full_save_new_record_exact_8192_then_restore_only_selected_unit(self):
        self.full()
        policy=json.dumps({'channels':{'local':{'mode':'off'}}},separators=(',',':'))
        empty=json.dumps({'opaque':'','fixture_rec':policy},separators=(',',':')).encode()
        opaque='x'*(8192-len(empty))
        self.policy(name='target.sh',opaque=opaque)
        out=self.save(self.writer(),{'local.mode':'off'})
        self.assertEqual(out['rc'],0)
        self.assertEqual(len(self.record.read_bytes()),8192)
        self.assertEqual(json.loads(self.record.read_bytes()),dict(opaque=opaque,fixture_rec=policy))
        restored=self.save(self.writer(),restore=['local'])
        self.assertEqual(restored['rc'],0)
        self.assertEqual(json.loads(self.record.read_bytes()),dict(opaque=opaque))
        self.assertEqual(len(restored['ctl']['apps'][0]['rows']),287)

    def test_full_save_budget_and_allocation_refusal_before_commit(self):
        for kind in ('budget','allocation'):
            with self.subTest(kind=kind):
                self.full();editor=self.writer()
                if kind=='budget': editor.budget=len(editor.snapshot.data)-1
                else: self.lib.rtv_test_fault(1)
                out=self.save(editor,{'local.mode':'off'})
                self.refused(out,rc=-1);self.assertFalse(self.record.exists())
                self.lib.rtv_test_fault(0);self.assert_spent(editor)
        editor=self.writer();editor.budget=len(editor.snapshot.data)
        self.assertEqual(self.save(editor,{'local.mode':'off'})['rc'],0)
        self.assertTrue(self.record.exists());self.assert_spent(editor)

    def test_full_save_rejected_or_missing_full_review_never_writes(self):
        self.full()
        for audit in (lambda _:False,lambda _:True):
            editor=self.writer();self.refused(self.save(editor,{'local.mode':'off'},audit=audit))
            self.assertFalse(self.record.exists());self.assert_spent(editor)

    def test_full_save_source_record_lock_and_cancel_revoke_attempt(self):
        for kind in ('source','record','lock','gate'):
            with self.subTest(kind=kind):
                self.record.unlink(missing_ok=True);self.full();editor=self.writer()
                if kind=='source':self.script.write_bytes(self.script.read_bytes()+b'# changed\n')
                if kind=='record':self.policy(name='target.sh',opaque='changed')
                before=self.record.read_bytes() if self.record.exists() else None
                def gate():
                    if kind=='lock':
                        path=self.store/'.lock';path.unlink();path.touch(mode=0o600)
                    return kind!='gate'
                out=self.save(editor,{'local.mode':'off'},gate=gate)
                self.assertNotEqual(out['rc'],0);self.assertIsNone(out['ctl'])
                self.assertEqual(self.record.read_bytes() if self.record.exists() else None,before)
                self.assert_spent(editor)

    def test_full_save_peer_mutation_after_temp_fsync_refuses_before_rename(self):
        self.full();peer=self.peer(self.persistent);editor=self.writer()
        self.lib.rc_io_fault(os.fsencode(peer),2)
        out=self.save(editor,{'local.mode':'off'})
        self.assertNotEqual(out['rc'],0);self.assertIsNone(out['ctl'])
        self.assertFalse(self.record.exists());self.assert_spent(editor)

    def test_full_save_io_failure_uncertainty_and_explicit_readback_without_retry(self):
        self.full()
        for mode in (1,3):
            editor=self.writer();self.lib.wo_fault(mode)
            self.refused(self.save(editor,{'local.mode':'off'}),rc=-1)
            self.lib.wo_fault(0);self.assertFalse(self.record.exists());self.assert_spent(editor)
        editor=self.writer();self.lib.wo_fault(2)
        out=self.save(editor,{'local.mode':'off'})
        self.assertEqual((out['rc'],out['outcome'],out['needs_readback']),(1,'uncertain',True))
        self.assertIsNone(out['ctl']);self.assertIsNone(out['recognition'])
        self.lib.wo_fault(0);before=self.record.read_bytes(),self.record.stat().st_ino
        self.assert_spent(editor)
        fresh=self.writer()
        self.assertEqual(fresh.snapshot.public['channel']['local'],
                         dict(self.snapshots.declaration.fields)['LX06-LOCAL-CHANNEL'])
        self.assertEqual(json.loads(self.record.read_bytes())['fixture_rec'],
                         '{"channels":{"local":{"mode":"off"}}}')
        self.assertEqual((self.record.read_bytes(),self.record.stat().st_ino),before)

    def test_full_save_lost_response_consumes_editor_and_requires_reread(self):
        self.full();editor=self.writer();native=editor._native_edit
        def lost(*args):
            self.assertEqual(native(*args),0)
            raise OSError('synthetic response loss')
        editor._native_edit=lost
        with self.assertRaises(OSError):self.save(editor,{'local.mode':'off'})
        before=self.record.read_bytes(),self.record.stat().st_ino
        self.assert_spent(editor)
        fresh=self.writer();self.assertTrue(fresh.snapshot.handle)
        self.assertEqual((self.record.read_bytes(),self.record.stat().st_ino),before)

    def test_full_save_busy_entry_gate_and_invalid_request(self):
        self.full();editor=self.writer()
        with self.assertRaises(Invalid):self.save(editor,gate=None)
        with self.assertRaises(Invalid):editor.preview({},self.audit,gate=lambda:True)
        with self.assertRaises(Invalid):editor.edit_recognition({},self.audit)
        with self.assertRaises(Invalid):editor.save([],self.audit,gate=lambda:True)
        self.assertFalse(editor.spent)
        def audit(candidate):
            with self.assertRaises(Invalid):editor.close()
            with self.assertRaises(Invalid):self.save(editor)
            return self.audit(candidate)
        self.assertEqual(self.save(editor,audit=audit)['rc'],0);self.assert_spent(editor)

    def test_full_save_native_boundary_and_one_attempt_readiness(self):
        self.full();editor=self.writer()
        native=self.lib.recognition_target_save
        def call(preview,gate,out):
            a,b=C.create_string_buffer(b'unchanged',8193),C.create_string_buffer(b'unchanged',8193)
            rc=native(self.session.dir,self.session.parent,self.session.entry,self.session.name,
                editor.snapshot.handle,self.session._field,self.session._app,b'{}',2,None,0,0,preview,
                self.session._resolve,self.session._ready,None,ScopedAudit(),None,gate,None,a,b,
                self.session.roots,self.session.ancestors,524288,C.byref(out))
            self.assertEqual((a.value,b.value),(b'unchanged',b'unchanged'))
            return rc
        for preview,gate,sentinel in ((1,Gate(lambda _:0),0),(0,Gate(),0),
                                      (0,Gate(lambda _:0),0x5a)):
            out=C.c_void_p(sentinel)
            self.assertEqual(call(preview,gate,out),-1);self.assertEqual(out.value,sentinel or None)
        # Valid boundary + missing reviewer consumes native readiness after refusal.
        out=C.c_void_p();self.assertNotEqual(call(0,Gate(lambda _:0),out),0)
        self.assertEqual(call(0,Gate(lambda _:0),out),-1)
        self.assertFalse(self.record.exists())

    def test_full_save_native_normal_and_sanitizers(self):
        self.full();self.policy(name='target.sh',opaque='synthetic_private')
        before=self.record.read_bytes(),self.script.read_bytes()
        for runner in self.save_runners:
            env=dict(os.environ,ASAN_OPTIONS='detect_leaks=1:abort_on_error=1',UBSAN_OPTIONS='halt_on_error=1')
            # 120 full-audit operations under instrumentation. This is a host
            # stress watchdog, not the product's per-request time budget.
            result=subprocess.run([str(runner),str(self.base)],capture_output=True,text=True,env=env,timeout=180)
            self.assertEqual(result.returncode,0,result.stderr+result.stdout)
            data=json.loads(result.stdout)
            self.assertEqual((data['loops'],data['saves'],data['restores'],data['refusals']),(20,20,20,80))
            self.assertTrue(data['fd_stable'] and data['wiped'] and data['explicit_reread'])
            self.native_outputs.append(dict(name=runner.name,command=[str(runner),str(self.base)],result=data))
        self.assertEqual((self.record.read_bytes(),self.script.read_bytes()),before)

    def test_full_save_preparer_pin_existing_output_and_materialized_drift(self):
        pin=self.save_preparer.PINS['prepare-recognition-target-preview.py']
        try:
            self.save_preparer.PINS['prepare-recognition-target-preview.py']='0'*64
            with self.assertRaisesRegex(ValueError,'dependency drift'):
                self.save_preparer.prepare(self.work/'target-preview-wrapper.generated.c',self.work)
        finally:self.save_preparer.PINS['prepare-recognition-target-preview.py']=pin
        with self.assertRaisesRegex(ValueError,'existing target save output'):
            self.save_preparer.prepare(self.work/'target-preview-wrapper.generated.c',self.work)
        generated=self.work/'target-preview.generated.h';before=generated.read_bytes()
        try:
            generated.write_bytes(before+b'\n')
            with self.assertRaisesRegex(ValueError,'materialized dependency drift'):
                self.save_preparer.prepare(self.work/'target-preview-wrapper.generated.c',self.work)
        finally:generated.write_bytes(before)

    def test_full_save_missing_native_entry_refuses_before_snapshot_allocation(self):
        self.full();library=self.session.lib
        class OldHelper:
            def __getattr__(self,name):
                if name=='recognition_target_save':raise AttributeError(name)
                return getattr(library,name)
        self.session.lib=OldHelper()
        try:
            with self.assertRaisesRegex(Invalid,'target_save_entry_unavailable'):
                self.writer()
        finally:self.session.lib=library
        self.assertEqual(self.lib.rtv_test_live(),0)
        self.assertFalse(self.record.exists())


if __name__ == '__main__':
    unittest.main()

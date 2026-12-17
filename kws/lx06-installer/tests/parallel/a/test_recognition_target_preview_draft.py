"""Full public preview in the original selected recognition transaction."""
import ctypes as C
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import unittest

import test_recognition_target_view_draft as prior
from recognition_target_preview_draft import RecognitionTargetPreview
from owner_transaction_draft import ScopedAudit, Gate
from settings_draft import Invalid

DRAFT = prior.DRAFT


class RecognitionTargetPreviewTest(prior.RecognitionTargetViewTest):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        old = cls.lib
        spec = importlib.util.spec_from_file_location('target_preview_prepare',
                                                     cls.owner_preparer_sources/'prepare-recognition-target-preview.py')
        cls.preview_preparer = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cls.preview_preparer)
        cls.preview_composition = cls.preview_preparer.prepare(cls.wrapper, cls.work)
        cls.wrapper = Path(cls.preview_composition['wrapper'])
        cls.wrapper.write_text(cls.wrapper.read_text()+'\n#include "test-recognition-target-preview.c"\n')
        cls.sources[1] = str(cls.wrapper)
        cls.build('recognition-target-preview.so', ['-shared', '-fPIC', '-Wl,-z,defs'])
        cls.library = cls.work/'recognition-target-preview.so'
        cls.lib = C.CDLL(str(cls.library))
        for name, fn in old.__dict__.items():
            if isinstance(fn, C._CFuncPtr):
                target = getattr(cls.lib, name)
                target.argtypes, target.restype = fn.argtypes, fn.restype
        cls.preview_runners=[]
        for name,extra in [('target-preview-normal',[]),('target-preview-sanitized',
                ['-O1','-g','-fsanitize=address,undefined','-fno-omit-frame-pointer','-fno-pie','-no-pie'])]:
            cls.build(name,['-DRTP_RUNNER',*extra])
            cls.preview_runners.append(cls.work/name)

    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        report = os.environ.get('LX06_RECOGNITION_DECLARATION_REPORT')
        if report:
            path = Path(report)
            data = json.loads(path.read_text())
            data['preview_composition'] = cls.preview_composition
            data['artifacts'].update({p.name:hashlib.sha256(p.read_bytes()).hexdigest()
                                      for p in cls.preview_runners})
            path.write_text(json.dumps(data, indent=2)+'\n')

    def editor(self, **kwargs):
        editor = RecognitionTargetPreview(self.session, gate=lambda: True, **kwargs)
        self.addCleanup(editor.close)
        return editor

    def candidate(self, editor, changes=None, **kwargs):
        return editor.preview(changes or {}, kwargs.pop('audit', self.audit),
                              gate=kwargs.pop('gate', lambda: True), **kwargs)

    def test_full_preview_recognition_patch_preserves_all_ordered_ctl_and_disk(self):
        self.full()
        self.policy(name='target.sh', opaque='synthetic_private')
        editor = self.editor()
        before = self.record.read_bytes(), self.record.stat().st_ino, editor.snapshot.data
        old = self.session.revision.value
        out = self.candidate(editor, {'local.mode':'off'})
        self.assertEqual(out['rc'], 0)
        self.assertEqual(out['ctl'], editor.snapshot.public)
        self.assertEqual(len(out['ctl']['apps'][0]['rows']), 287)
        self.assertEqual(out['recognition']['effective']['dispatch'], 'direct')
        self.assertEqual((self.record.read_bytes(),self.record.stat().st_ino,editor.snapshot.data), before)
        self.assertEqual(self.session.revision.value, old)
        self.assertTrue(self.inspections)
        self.assertNotIn('synthetic_private',json.dumps(out))
        self.assertEqual(self.lib.rtv_test_live(), 1)  # only the loaded snapshot remains

    def test_full_preview_ctl_selected_restore_and_explicit_empty_without_save(self):
        self.full()
        self.policy(name='target.sh', opaque='synthetic_private',
                    lx06_ctl_v1=json.dumps({'LX06-QISHUI-CTL':'new => control op=resume'}))
        editor = self.editor()
        before = self.record.read_bytes(), self.record.stat().st_ino
        restored = self.candidate(editor, ctl=dict(action='ctl-restore',
            body=dict(version=1, keys=['LX06-QISHUI-CTL'])))
        self.assertEqual(restored['rc'],0)
        self.assertEqual(len(restored['ctl']['apps'][0]['rows']),287)
        self.assertEqual(editor.snapshot.public['apps'][0]['rows'],['new => control op=resume'])
        cleared = self.candidate(editor, ctl=dict(action='ctl-save',
            body=dict(version=1, values={'LX06-LOCAL-CHANNEL':''})))
        self.assertEqual(cleared['rc'],0)
        self.assertEqual(cleared['ctl']['channel']['local'],'')
        self.assertEqual(cleared['recognition']['effective']['dispatch'],'direct')
        self.assertEqual((self.record.read_bytes(),self.record.stat().st_ino),before)

    def test_full_preview_missing_record_never_materializes_or_advances_revision(self):
        self.full();editor=self.editor()
        for _ in range(2):
            out=self.candidate(editor,{'local.mode':'off'})
            self.assertEqual(out['rc'],0)
            self.assertFalse(self.record.exists())
        self.assertEqual(editor.snapshot.public['channel']['local'],
                         dict(self.snapshots.declaration.fields)['LX06-LOCAL-CHANNEL'])

    def test_full_preview_exact_budget_minus_one_and_allocation_fault(self):
        self.full();editor=self.editor()
        size=len(editor.snapshot.data)
        editor.budget=size
        self.assertEqual(self.candidate(editor)['rc'],0)
        editor.budget=size-1
        self.refused(self.candidate(editor),rc=-1)
        editor.budget=size
        self.lib.rtv_test_fault(1)
        self.refused(self.candidate(editor),rc=-1)
        self.lib.rtv_test_fault(0)
        self.assertEqual(self.candidate(editor)['rc'],0)
        self.assertEqual(self.lib.rtv_test_live(),1)
        self.assertFalse(self.record.exists())

    def test_full_preview_audit_reject_omit_review_and_changed_peers_fail_closed(self):
        self.full();editor=self.editor()
        for audit in (lambda _:False, lambda _:True):
            self.refused(self.candidate(editor,audit=audit))
        peer=self.peer(self.persistent)
        # A fresh editor observes the new directory. Change its captured peer
        # DURING audit, while the original writer lock remains held.
        editor.close();editor=self.editor()
        def change(candidate):
            accepted=self.audit(candidate)
            peer.write_bytes(peer.read_bytes()+b'# changed\n')
            return accepted
        self.refused(self.candidate(editor,audit=change))
        self.assertFalse(self.record.exists())
        self.assertEqual(self.lib.rtv_test_live(),1)

    def test_full_preview_stale_record_source_lock_and_gate_no_output(self):
        for kind in ('record','source','gate','lock'):
            with self.subTest(kind=kind):
                self.record.unlink(missing_ok=True);self.full()
                editor=self.editor()
                if kind=='record':self.policy(name='target.sh',opaque='changed')
                if kind=='source':self.script.write_bytes(self.script.read_bytes()+b'# changed\n')
                def cancel():
                    if kind=='lock':
                        lock=self.store/'.lock';lock.unlink();lock.touch(mode=0o600)
                    return kind!='gate'
                result=self.candidate(editor,gate=cancel)
                self.assertNotEqual(result['rc'],0)
                self.assertIsNone(result['ctl']);self.assertIsNone(result['recognition'])
                editor.close()
        self.assertEqual(self.lib.rtv_test_live(),0)

    def test_full_preview_invalid_policy_and_request_remain_rejected(self):
        self.full();editor=self.editor()
        self.refused(self.candidate(editor,{'fixed_enabled':False,'regex_enabled':False,
                                          'model_enabled':False}))
        self.refused(self.candidate(editor,{'local.mode':'model','local.connection_id':'example'}))
        self.refused(self.candidate(editor,ctl=dict(action='ctl-save',
            body=dict(version=1,values={'LX06-LOCAL-CHANNEL':'(broken'}))),rc=-1)
        self.assertFalse(self.record.exists())

    def test_full_preview_large_candidate_record_still_rejects_8193(self):
        self.full()
        raw=b'{"opaque":"'+b'x'*(8192-13)+b'"}'
        self.record.write_bytes(raw);self.record.chmod(0o600)
        editor=self.editor();before=self.record.read_bytes(),self.record.stat().st_ino
        self.assertEqual(self.candidate(editor)['rc'],0)  # unchanged 8192B record
        self.refused(self.candidate(editor,{'local.mode':'off'}))
        self.assertEqual((self.record.read_bytes(),self.record.stat().st_ino),before)

    def test_full_preview_reentry_close_and_save_attempts_refuse(self):
        self.full();editor=self.editor()
        def audit(candidate):
            with self.assertRaises(Invalid):editor.close()
            with self.assertRaises(Invalid):self.candidate(editor)
            return self.audit(candidate)
        self.assertEqual(self.candidate(editor,audit=audit)['rc'],0)
        with self.assertRaises(Invalid):editor.edit_recognition({},self.audit)
        with self.assertRaises(Invalid):editor.edit_recognition({},self.audit,preview=True,gate=lambda:True)
        with self.assertRaises(Invalid):editor.preview({},self.audit,gate=None)
        editor.close()
        with self.assertRaises(Invalid):self.candidate(editor)

    def test_full_preview_native_boundary_refuses_save_missing_gate_and_nonempty_out(self):
        self.full();editor=self.editor()
        for preview,gate,budget,sentinel in ((0,Gate(lambda _:0),524288,0),
                (1,Gate(),524288,0),(1,Gate(lambda _:0),524289,0),
                (1,Gate(lambda _:0),524288,0x5a)):
            out=C.c_void_p(sentinel)
            a,b=C.create_string_buffer(b'unchanged',8193),C.create_string_buffer(b'unchanged',8193)
            rc=self.lib.recognition_target_preview(self.session.dir,self.session.parent,self.session.entry,
                self.session.name,editor.snapshot.handle,self.session._field,self.session._app,
                b'{}',2,None,0,0,preview,self.session._resolve,self.session._ready,None,
                ScopedAudit(),None,gate,None,a,b,self.session.roots,self.session.ancestors,
                budget,C.byref(out))
            self.assertEqual(rc,-1)
            self.assertEqual(out.value,sentinel or None)
            self.assertEqual((a.value,b.value),(b'unchanged',b'unchanged'))
        self.assertFalse(self.inspections)
        self.assertFalse(self.record.exists())

    def test_full_preview_recognition_and_ctl_restore_are_one_candidate(self):
        self.full()
        self.policy(name='target.sh',opaque='synthetic_private',
            policy=dict(channels=dict(local=dict(mode='off'))),
            lx06_ctl_v1=json.dumps({'LX06-LOCAL-CHANNEL':''}))
        editor=self.editor();before=self.record.read_bytes(),self.record.stat().st_ino
        result=self.candidate(editor,restore=['local'],ctl=dict(action='ctl-restore',
            body=dict(version=1,keys=['LX06-LOCAL-CHANNEL'])))
        self.assertEqual(result['rc'],0)
        self.assertEqual(result['recognition']['effective']['dispatch'],'listen')
        self.assertEqual(result['ctl']['channel']['local'],
                         dict(self.snapshots.declaration.fields)['LX06-LOCAL-CHANNEL'])
        self.assertEqual((self.record.read_bytes(),self.record.stat().st_ino),before)

    def test_full_preview_native_normal_and_sanitizers(self):
        self.full();self.policy(name='target.sh',opaque='synthetic_private')
        before=self.record.read_bytes(),self.record.stat().st_ino,self.script.read_bytes()
        for runner in self.preview_runners:
            env=dict(os.environ,ASAN_OPTIONS='detect_leaks=1:abort_on_error=1',
                     UBSAN_OPTIONS='halt_on_error=1')
            result=subprocess.run([str(runner),str(self.base)],capture_output=True,text=True,env=env,timeout=60)
            self.assertEqual(result.returncode,0,result.stderr+result.stdout)
            data=json.loads(result.stdout)
            self.assertEqual((data['loops'],data['full_previews'],data['refusals']),(20,20,80))
            self.assertTrue(data['fd_stable'] and data['wiped'] and data['loaded_record_unchanged'])
            self.native_outputs.append(dict(name=runner.name,command=[str(runner),str(self.base)],result=data))
        self.assertEqual((self.record.read_bytes(),self.record.stat().st_ino,self.script.read_bytes()),before)

    def test_full_preview_close_after_original_session_is_closed(self):
        self.full();editor=self.editor()
        self.session.close()
        with self.assertRaises(Invalid):self.candidate(editor)
        editor.close();editor.close()
        self.assertEqual(self.lib.rtv_test_live(),0)

    def test_full_preview_preparer_pins_and_existing_output_refuse(self):
        pin=self.preview_preparer.PINS['ctl-helper.inc']
        try:
            self.preview_preparer.PINS['ctl-helper.inc']='0'*64
            with self.assertRaisesRegex(ValueError,'dependency drift'):
                self.preview_preparer.prepare(self.work/'target-view-wrapper.generated.c',self.work)
        finally:
            self.preview_preparer.PINS['ctl-helper.inc']=pin
        with self.assertRaisesRegex(ValueError,'existing target preview output'):
            self.preview_preparer.prepare(self.work/'target-view-wrapper.generated.c',self.work)


if __name__ == '__main__':
    unittest.main()

"""Complete target approval -> original guarded device-level binding writer."""
import ctypes as C
import fcntl
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import unittest

import test_target_settings_joint_draft as prior
from target_official_binding_draft import TargetOfficialBinding
from settings_draft import Invalid

DRAFT = prior.DRAFT


class TargetOfficialBindingTest(prior.TargetSettingsJointTest):
    @classmethod
    def build(cls, name, extra=()):
        # Ancestor setup needs its shared libraries/materialized seams only.
        # Do not rebuild old standalone runners that this slice never executes.
        if not name.endswith('.so') and not name.startswith('official-binding-'):
            return
        super().build(name, extra)

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        old = cls.lib
        spec = importlib.util.spec_from_file_location('target_official_prepare', DRAFT/'prepare-target-official-binding.py')
        cls.binding_preparer = importlib.util.module_from_spec(spec);spec.loader.exec_module(cls.binding_preparer)
        cls.binding_composition = cls.binding_preparer.prepare(cls.wrapper, cls.work,
            cls.webd.parent.parent/'xiaoai/official-bind.h')
        cls.wrapper = Path(cls.binding_composition['wrapper'])
        text = cls.wrapper.read_text()
        marker = '#include "test-recognition-target-preview.c"'
        cls.wrapper.write_text(cls.joint_preparer.once(text, marker,
            '#ifdef TOB_RUNNER\n#define RTP_RUNNER\n#define main tob_prior_main\n#endif\n'+marker+
            '\n#ifdef TOB_RUNNER\n#undef main\n#endif')+'\n#include "test-target-official-binding.c"\n')
        cls.flags += cls.binding_composition['flags'];cls.sources[1] = str(cls.wrapper)
        cls.build('target-official-binding.so', ['-shared', '-fPIC', '-Wl,-z,defs'])
        cls.library = cls.work/'target-official-binding.so';cls.lib = C.CDLL(str(cls.library))
        for name, fn in old.__dict__.items():
            if isinstance(fn, C._CFuncPtr):
                target = getattr(cls.lib, name);target.argtypes, target.restype = fn.argtypes, fn.restype
        cls.binding_runners = []
        for name, extra in [('official-binding-normal', []), ('official-binding-sanitized',
                ['-O1','-g','-fsanitize=address,undefined','-fno-omit-frame-pointer','-fno-pie','-no-pie'])]:
            cls.build(name, ['-DTOB_RUNNER', *extra]);cls.binding_runners.append(cls.work/name)
        cls.binding_outputs = []

    @classmethod
    def tearDownClass(cls):
        report = os.environ.get('LX06_OFFICIAL_BINDING_REPORT')
        if report:
            names = ['official-binding-writer.generated.h', cls.wrapper.name,
                'target-official-binding.so', *[p.name for p in cls.binding_runners]]
            sources={}
            for label,root in [('owner',cls.work),('snapshot',cls.snapshots.work)]:
                for path in root.rglob('*'):
                    if path.is_file() and path.suffix in ('.c','.h','.inc','.patch'):
                        name=str(Path(label)/path.relative_to(root))
                        destination=Path(report).parent/'materialized'/name
                        destination.parent.mkdir(parents=True,exist_ok=True)
                        destination.write_bytes(path.read_bytes())
                        sources[name]=hashlib.sha256(path.read_bytes()).hexdigest()
            Path(report).write_text(json.dumps(dict(composition=cls.binding_composition,
                artifacts={n:hashlib.sha256((cls.work/n).read_bytes()).hexdigest() for n in names},
                materialized_sha256=sources,commands=cls._compile_commands,
                executed=cls.binding_outputs), indent=2)+'\n')
        super().tearDownClass()

    def setUp(self):
        super().setUp()
        self.full()

    def manager(self):
        self.assertEqual(self.attempt(0)[0],200)
        owner = TargetOfficialBinding(self.service.form._editor, fixture_only=True)
        self.addCleanup(owner.close)
        return owner

    def reviewed(self):
        owner = self.manager()
        self.assertEqual(owner.review(self.audit, gate=lambda:True)['rc'], 0)
        return owner

    def commit_binding(self, owner, **kwargs):
        return owner.confirm(self.audit, confirmed=True, gate=kwargs.pop('gate',lambda:True), **kwargs)

    def test_create_replace_and_existing_target_explicit_review_without_settings_write(self):
        self.policy(name='target.sh',opaque='synthetic_private')
        for raw,kind in [(None,0),(b' \r\n',1),(b'other.sh\n',3),(b'target.sh\n',2)]:
            if raw is None:self.binding.unlink(missing_ok=True)
            else:self.binding.write_bytes(raw)
            self.service.dispose();self.set_service()
            owner = self.manager();before = self.visible()
            review = owner.review(self.audit,gate=lambda:True)
            self.assertEqual((review['rc'],review['observation']['binding']),(0,kind))
            self.assertEqual(self.visible(),before)
            self.assertNotIn('other.sh',json.dumps(review));self.assertNotIn('synthetic_private',json.dumps(review))
            result = self.commit_binding(owner)
            self.assertEqual((result['rc'],result['receipt']),(0,dict(attempted=1,renamed=1,uncertain=0)))
            self.assertEqual(self.binding.read_bytes(),b'target.sh\n')
            self.assertEqual((self.visible()[0],self.visible()[2]),(before[0],before[2]))
            self.assertEqual(self.lib.rtv_test_live(),0)
            with self.assertRaises(Invalid):self.commit_binding(owner)

    def set_service(self):
        self.service = prior.JointTargetSettingsHttpService(self.session,self.audit_observer,
            lambda:self.h.jh_gate()==0,fixture_only=True)
        self.addCleanup(self.service.dispose);self.h.jh_begin(self.cookie,self.service.callback)

    def test_missing_explicit_confirmation_never_enters_writer_or_consumes_approval(self):
        owner = self.reviewed();before = self.visible()
        for value in (False,1,'1',None):
            with self.assertRaises(Invalid):owner.confirm(self.audit,confirmed=value,gate=lambda:True)
        self.assertEqual(self.visible(),before);self.assertFalse(owner.spent)
        self.assertEqual(self.commit_binding(owner)['rc'],0)

    def test_effective_off_empty_or_missing_marker_cannot_be_bound(self):
        cases = ('off','empty','marker')
        for case in cases:
            self.service.dispose();self.full();self.record.unlink(missing_ok=True)
            if case=='off':self.policy(name='target.sh',policy=dict(channels=dict(official=dict(mode='off'))))
            if case=='empty':self.policy(name='target.sh',lx06_ctl_v1=json.dumps({'小爱通道唤醒词':''}))
            if case=='marker':self.script.write_bytes(self.script.read_bytes().replace(b'# LX06-OFFICIALWAKEUP: on\n',b''))
            self.set_service();before=self.visible()
            status=self.attempt(0)[0]
            # The original whole-record reviewer may already reject an empty
            # effective declaration. That refusal must never become a binding.
            self.assertIn(status,(200,503),case)
            if status==200:
                owner=TargetOfficialBinding(self.service.form._editor,fixture_only=True)
                self.addCleanup(owner.close)
                self.assertLess(owner.review(self.audit,gate=lambda:True)['rc'],0,case)
                self.assertFalse(owner.handle)
            self.assertEqual(self.visible(),before)

    def test_preview_time_binding_kws_and_conf_changes_refuse_confirmation(self):
        for name,data in [('official_bind',b'changed.sh\n'),('official_xiaoai',b'0'),('wakeword.conf',b'')]:
            self.service.dispose();self.set_service();owner=self.reviewed()
            path=self.wake/name;path.write_bytes(data);path.chmod(0o600);before=self.visible()
            out=self.commit_binding(owner)
            self.assertLess(out['rc'],0);self.assertEqual(out['receipt']['attempted'],0)
            self.assertEqual(self.visible(),before)
            path.unlink();self.binding.write_bytes(b'target.sh\n')

    def test_record_script_peer_or_gate_revocation_refuses_and_spends_attempt(self):
        for kind in ('record','script','peer','gate'):
            self.service.dispose();self.full();self.record.unlink(missing_ok=True);self.set_service()
            peer=self.peer(self.persistent,raw='# LX06-LOCAL-CHANNEL: 独立测试词\nexit 2\n'.encode()) if kind=='peer' else None
            owner=self.reviewed()
            if kind=='record':self.policy(name='target.sh',opaque='changed')
            if kind=='script':self.script.write_bytes(self.script.read_bytes()+b'# changed\n')
            if kind=='peer':self.after=lambda:peer.write_bytes(peer.read_bytes()+b'# changed within audit\n')
            before=self.visible()
            result=self.commit_binding(owner,gate=lambda:kind!='gate')
            self.assertLess(result['rc'],0,kind);self.assertEqual(self.visible(),before)
            with self.assertRaises(Invalid):self.commit_binding(owner)
            if peer:peer.unlink()
            self.after=None

    def test_both_original_locks_audit_cancel_and_reentry_are_guarded(self):
        owner=self.manager();calls=[]
        def audit(candidate):
            for lock in (self.store/'.lock',self.wake_lock):
                with lock.open('rb') as fd:
                    with self.assertRaises(BlockingIOError):fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
            with self.assertRaises(Invalid):owner.review(self.audit,gate=lambda:True)
            calls.append(1);return self.audit(candidate)
        self.assertEqual(owner.review(audit,gate=lambda:True)['rc'],0)
        before=self.visible()
        def cancel(candidate):
            self.assertTrue(audit(candidate));return False
        self.assertLess(owner.confirm(cancel,confirmed=True,gate=lambda:True)['rc'],0)
        self.assertEqual(self.visible(),before);self.assertEqual(len(calls),2)

    def test_original_writer_faults_do_not_retry_and_post_rename_is_uncertain(self):
        for mode in (1,2,3,4,5,6,7):
            self.service.dispose();self.binding.write_bytes(b'other.sh\n');self.set_service()
            owner=self.reviewed();before=self.visible();self.lib.ru_io_config(os.fsencode(self.wake),mode)
            out=self.commit_binding(owner);self.lib.ru_io_config(os.fsencode(self.wake),0)
            if mode in (2,5,6,7):
                self.assertEqual((out['rc'],out['receipt']['renamed'],out['receipt']['uncertain']),(1,1,1))
            else:
                self.assertLess(out['rc'],0);self.assertEqual(self.binding.read_bytes(),b'other.sh\n')
            self.assertEqual((self.visible()[0],self.visible()[2]),(before[0],before[2]))
            if mode==4:
                self.assertEqual((self.wake/'official_bind.tmp').read_bytes(),b'foreign')
                (self.wake/'official_bind.tmp').unlink();(self.wake/'displaced.tmp').unlink()
            with self.assertRaises(Invalid):self.commit_binding(owner)
            observed=self.adopt_both();self.assertIn('effective',observed)

    def test_busy_lock_refuses_commit_without_late_binding_or_settings_write(self):
        owner=self.reviewed();before=self.visible()
        with self.wake_lock.open('rb') as fd:
            fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
            self.assertLess(self.commit_binding(owner)['rc'],0)
        self.assertEqual(self.visible(),before)

    def test_kws_off_is_configuration_observation_not_runtime_permission(self):
        switch=self.wake/'official_xiaoai';switch.write_bytes(b'0');switch.chmod(0o600)
        owner=self.manager();result=owner.review(self.audit,gate=lambda:True)
        self.assertEqual(result['observation']['official_kws_enabled'],0)
        self.assertFalse(result['runtime_authorized']);self.assertEqual(self.commit_binding(owner)['rc'],0)
        self.assertEqual(switch.read_bytes(),b'0')

    def test_foreign_regular_or_symlink_temp_is_never_truncated_or_removed(self):
        temporary=self.wake/'official_bind.tmp'
        foreign=self.base/'foreign';foreign.write_bytes(b'foreign');foreign.chmod(0o600)
        for symlink in (False,True):
            self.service.dispose();self.set_service();owner=self.reviewed()
            if symlink:temporary.symlink_to(foreign)
            else:temporary.write_bytes(b'foreign')
            before=self.visible();identity=temporary.lstat().st_ino
            self.assertLess(self.commit_binding(owner)['rc'],0)
            self.assertEqual((temporary.read_bytes(),temporary.lstat().st_ino),(b'foreign',identity))
            self.assertEqual(self.visible(),before);self.assertEqual(foreign.read_bytes(),b'foreign')
            temporary.unlink()

    def test_gate_editing_held_payload_after_fsync_is_rechecked_before_rename(self):
        owner=self.reviewed();before=self.visible();edited=[]
        def gate():
            temporary=self.wake/'official_bind.tmp'
            if temporary.exists() and not edited:
                edited.append(1);temporary.write_bytes(b'foreign.sh\n')
            return True
        result=self.commit_binding(owner,gate=gate)
        self.assertLess(result['rc'],0);self.assertEqual(edited,[1])
        self.assertEqual(self.visible(),before);self.assertFalse((self.wake/'official_bind.tmp').exists())

    def test_complete_public_capacity_and_allocation_fail_before_binding_write(self):
        for fault in ('budget','allocation'):
            self.service.dispose();self.set_service();owner=self.manager();before=self.visible()
            if fault=='budget':owner.editor.budget=8192
            else:self.lib.rtv_test_fault(1)
            try:result=owner.review(self.audit,gate=lambda:True)
            finally:self.lib.rtv_test_fault(0)
            self.assertLess(result['rc'],0);self.assertFalse(owner.handle)
            self.assertEqual(self.visible(),before)

    def test_original_dependency_pin_and_fixture_only_build_fail_closed(self):
        original=self.binding_preparer.PINS
        self.binding_preparer.PINS=dict(original,**{'target-settings-joint-api.inc':'0'*64})
        try:
            with self.assertRaisesRegex(ValueError,'dependency drift'):
                self.binding_preparer.prepare(self.wrapper,self.work,self.webd.parent.parent/'xiaoai/official-bind.h')
        finally:self.binding_preparer.PINS=original
        command=[s for s in self.flags if s!='-DLX06_TARGET_OFFICIAL_BINDING_FIXTURE']
        result=subprocess.run([*command,'-shared','-fPIC',*self.sources,'-o',str(self.work/'forbidden-binding.so')],
            text=True,capture_output=True,timeout=60)
        self.assertNotEqual(result.returncode,0)
        self.assertIn('official binding management is fixture-only',result.stderr)

    def test_native_complete_lifecycle_plain_and_sanitized(self):
        for runner in self.binding_runners:
            result=subprocess.run([str(runner),str(self.base),str(self.wake),str(self.locks)],
                text=True,capture_output=True,timeout=600,
                env=dict(os.environ,ASAN_OPTIONS='detect_leaks=1:halt_on_error=1',UBSAN_OPTIONS='halt_on_error=1'))
            self.assertEqual(result.returncode,0,result.stdout+result.stderr)
            report=json.loads(result.stdout);self.assertEqual(report['loops'],20)
            self.assertEqual(result.stderr.count(' complete\n'),20)
            self.binding_outputs.append(dict(runner=runner.name,result=report))


def load_tests(loader, tests, pattern):
    # The ancestor setup supplies its pinned materialized sources. Only this
    # slice's methods execute; setup compilation is not a rerun of old tests.
    return unittest.TestSuite(TargetOfficialBindingTest(name) for name,value in
        TargetOfficialBindingTest.__dict__.items() if name.startswith('test_') and callable(value))

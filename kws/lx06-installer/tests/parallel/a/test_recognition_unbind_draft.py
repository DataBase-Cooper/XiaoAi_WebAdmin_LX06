"""One original save and conditional binding clear, with honest partial outcomes."""
import ctypes as C
import fcntl
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import unittest

import test_recognition_selection_draft as prior
from owner_transaction_draft import Gate, ScopedAudit
from selection_catalog_draft import Root

DRAFT = prior.DRAFT
ROOT = Path(__file__).resolve().parents[5]


class Receipt(C.Structure):
    _fields_ = [(n, C.c_int) for n in ('settings_result', 'required', 'attempted',
                                    'binding_result', 'release_failed')]


class RecognitionUnbind(unittest.TestCase):
    build = prior.RecognitionSelection.__dict__['build']
    run_patch = prior.RecognitionSelection.__dict__['run_patch']
    for _name in ('peer', 'policy', 'audit', 'meta_write', 'new_session'):
        locals()[_name] = prior.RecognitionSelection.__dict__[_name]

    @classmethod
    def setUpClass(cls):
        cls.direct_inputs=[DRAFT/n for n in ('recognition-unbind.inc','test-recognition-unbind.c',
            'test-recognition-unbind-io.c','extract-recognition-unbind.py','ctl-wake-review.inc')]+[Path(__file__)]
        cls.inputs_before={str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in cls.direct_inputs}
        prior.RecognitionSelection.setUpClass.__func__(cls)
        cls.webd = ROOT/'kws/lx06-installer/hooks/webd/webd.c'
        cls.official = ROOT/'kws/lx06-installer/hooks/xiaoai/official-bind.h'
        spec = importlib.util.spec_from_file_location('unbind_extract', DRAFT/'extract-recognition-unbind.py')
        cls.extractor = importlib.util.module_from_spec(spec);spec.loader.exec_module(cls.extractor)
        cls.pins = cls.extractor.extract(cls.webd, cls.official, cls.work/'unbind-original.generated.h', owned_temp=True)
        cls.reader_pins = cls.extractor.readers.extract(cls.webd, cls.official, cls.work/'wake-readers.generated.h')
        # These sources must actually compile from the current bytes, rather
        # than a previous batch's private copied wrapper.
        for name in ('recognition-owner.inc', 'recognition-unbind.inc', 'test-recognition-unbind.c'):
            (cls.work/name).write_bytes((DRAFT/name).read_bytes())
        with cls.wrapper.open('a') as out:
            out.write('#include "ctl-writer.inc"\n#include "wake-readers.generated.h"\n'
                '#include "unbind-original.generated.h"\n#include "ctl-wake-review.inc"\n'
                '#include "recognition-unbind.inc"\n#include "test-recognition-unbind.c"\n')
        cls.flags += ['-DLX06_RECOGNITION_UNBIND_FIXTURE', '-DLX06_WAKE_REVIEW_FIXTURE',
                      '-DLX06_WEB_DECLARATION_CATALOG_FIXTURE', '-Wl,--wrap=rename']
        original_io = (DRAFT/'test-recognition-catalog-io.c').read_text()
        if original_io.count('int __wrap_fsync(int fd)')!=1:raise AssertionError('base I/O wrapper drift')
        (cls.work/'recognition-unbind-base-io.generated.h').write_text(
            original_io.replace('int __wrap_fsync(int fd)','int ru_prior_fsync(int fd)'))
        cls.sources[-1] = str(DRAFT/'test-recognition-unbind-io.c')
        cls.build('recognition-unbind.so', ['-shared', '-fPIC', '-Wl,-z,defs'])
        cls.library = cls.work/'recognition-unbind.so';cls.lib = C.CDLL(str(cls.library))
        cls.lib.rr_config.argtypes = [C.c_int]*3
        cls.lib.rc_io_fault.argtypes = [C.c_char_p, C.c_int]
        cls.lib.ru_io_config.argtypes = [C.c_char_p, C.c_int]
        cls.lib.ru_fixture_apply.argtypes = [C.c_int, C.c_int, C.c_char_p, C.c_char_p,
            C.c_void_p, C.c_char_p, C.c_char_p, C.c_int, C.c_int, ScopedAudit, Gate,
            C.c_char_p, C.c_char_p, C.POINTER(Root), C.POINTER(C.c_void_p),
            C.c_void_p, C.c_void_p, C.POINTER(Receipt)]
        cls.unbind_runners=[];cls.runner_outputs=[]
        for name,flags in [('unbind-runner',[]),('unbind-sanitized',
                ['-O1','-g','-fsanitize=address,undefined','-fno-omit-frame-pointer','-fno-pie','-no-pie'])]:
            cls.build(name,['-DREC_UNBIND_RUNNER',*flags]);cls.unbind_runners.append(cls.work/name)
        if os.environ.get('LX06_UNBIND_REPORT'):
            def report():
                names=('recognition-owner.inc','recognition-unbind.inc','test-recognition-unbind.c',
                       'unbind-original.generated.h','wake-readers.generated.h','recognition-unbind-base-io.generated.h',
                       cls.wrapper.name,'recognition-unbind.so','unbind-runner','unbind-sanitized')
                Path(os.environ['LX06_UNBIND_REPORT']).write_text(json.dumps(dict(
                    extracted_original_sha256=cls.pins,reader_sha256=cls.reader_pins,
                    inputs_before_sha256=cls.inputs_before,
                    inputs_after_sha256={str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in cls.direct_inputs},
                    private_build_sha256={n:hashlib.sha256((cls.work/n).read_bytes()).hexdigest() for n in names},
                    actually_executed_runners=cls.runner_outputs),indent=2)+'\n')
            cls.addClassCleanup(report)

    def setUp(self):
        prior.RecognitionSelection.setUp(self)
        self.wake = self.base/'wake';self.locks = self.base/'locks'
        self.wake.mkdir(mode=0o700);self.locks.mkdir(mode=0o700)
        self.lock = self.locks/'lx06-ww-mutate.lock';self.lock.write_bytes(b'');self.lock.chmod(0o600)
        self.binding = self.wake/'official_bind';self.binding.write_bytes(b'target.sh\n');self.binding.chmod(0o600)
        self.script.write_bytes(('# LX06-OFFICIALWAKEUP: on\n# LX06-LOCAL-CHANNEL: 播放{query}\n'
                                 '# 小爱通道唤醒词: 暂停\nexit 2\n').encode())
        self.session.load();self.lib.ru_io_config(os.fsencode(self.wake), 0)

    def apply(self, changes=None, *, ctl=None, restore=False, preview=False, audit=None, gate=None):
        errors = []
        @ScopedAudit
        def review(raw, scope, ctx):
            try:
                with self.lock.open('rb') as fd:
                    with self.assertRaises(BlockingIOError):fcntl.flock(fd, fcntl.LOCK_EX|fcntl.LOCK_NB)
                return 0 if (audit or self.audit)(json.loads(raw)) is True else -1
            except BaseException as e:errors.append(e);return -1
        @Gate
        def check(ctx):
            try:return 0 if gate is None or gate() is True else -1
            except BaseException as e:errors.append(e);return -1
        raw = json.dumps(changes or {}, ensure_ascii=False).encode()
        ctl_raw = None if ctl is None else json.dumps(ctl, ensure_ascii=False).encode()
        a = C.create_string_buffer(b'Z'*8193,8193);b = C.create_string_buffer(b'Z'*8193,8193)
        receipt = Receipt(*([77]*5));s = self.session
        rc = self.lib.ru_fixture_apply(s.dir,s.parent,s.entry,s.name,s.revision,raw,ctl_raw,
            restore,preview,review,check,os.fsencode(self.wake),os.fsencode(self.locks),
            s.roots,s.ancestors,a,b,C.byref(receipt))
        if errors:raise errors[0]
        if rc:self.assertEqual((a.raw,b.raw),(b'Z'*8193,b'Z'*8193))
        return rc, dict((n,getattr(receipt,n)) for n,_ in Receipt._fields_), (a.value,b.value)

    def reload(self):self.session.load()

    def assert_free(self):
        for path in (self.lock,self.store/'.lock'):
            with path.open('rb') as fd:fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)

    def test_off_save_clears_only_target_with_original_empty_binding_bytes(self):
        self.policy(name='target.sh', policy={}, opaque='fixture_private');self.reload()
        protected=[self.wake/'official_xiaoai',self.wake/'wakeword.conf']
        for p,raw in zip(protected,(b'1\n','word=测试词语|threshold=0.18|enabled=1\n'.encode())):
            p.write_bytes(raw);p.chmod(0o600)
        before=[(p.read_bytes(),p.stat().st_ino) for p in protected]
        rc,r,views=self.apply({'official.mode':'off'})
        self.assertEqual((rc,r),(0,dict(settings_result=0,required=1,attempted=1,binding_result=0,release_failed=0)))
        self.assertEqual(self.binding.read_bytes(),b'');self.assertEqual(self.binding.stat().st_mode&0o777,0o600)
        self.assertEqual(json.loads(self.record.read_bytes())['opaque'],'fixture_private')
        self.assertEqual(json.loads(views[1])['effective']['official'],'off')
        self.assertEqual(tuple(self.lib.ru_io_stat(i) for i in range(3)),(1,1,1))
        self.assertEqual([(p.read_bytes(),p.stat().st_ino) for p in protected],before)
        self.assertEqual(self.lib.rec_test_calls(),0);self.assert_free()

    def test_preview_reports_unbind_without_changing_either_file_or_loaded_revision(self):
        before=self.binding.read_bytes(),self.binding.stat().st_ino
        rc,r,_=self.apply({'official.mode':'off'},preview=True)
        self.assertEqual((rc,r['required'],r['attempted']),(0,1,0))
        self.assertFalse(self.record.exists());self.assertEqual((self.binding.read_bytes(),self.binding.stat().st_ino),before)
        self.assertEqual(self.apply({'official.mode':'off'})[0],0)

    def test_existing_save_path_leaves_binding_then_coordinated_noop_reconciles(self):
        # Real previous entry, rather than a model of its behavior.
        out=self.session.edit_recognition({'official.mode':'off'},self.audit)
        self.assertEqual(out['rc'],0);self.assertEqual(self.binding.read_bytes(),b'target.sh\n')
        rc,r,_=self.apply()
        self.assertEqual((rc,r['required'],r['attempted']),(0,1,1));self.assertEqual(self.binding.read_bytes(),b'')

    def test_ctl_clear_and_restore_derive_unbind_from_the_final_same_record(self):
        rc,r,_=self.apply(ctl={'version':1,'values':{'小爱通道唤醒词':''}})
        self.assertEqual((rc,r['required'],self.binding.read_bytes()),(0,1,b''))
        # Restoring the channel re-enables recognition but NEVER rebinds it.
        rc,r,v=self.apply(ctl={'version':1,'keys':['小爱通道唤醒词']},restore=True)
        self.assertEqual((rc,r['required'],self.binding.read_bytes()),(0,0,b''))
        self.assertEqual(json.loads(v[1])['effective']['official'],'regex')

    def test_other_missing_and_empty_binding_do_not_write_or_create_binding(self):
        for raw in (b'other.sh\n',b'',None):
            with self.subTest(raw=raw):
                if raw is None:self.binding.unlink(missing_ok=True)
                else:self.binding.write_bytes(raw)
                before=None if raw is None else self.binding.stat().st_ino
                rc,r,_=self.apply({'official.mode':'off'})
                self.assertEqual((rc,r['required'],r['attempted']),(0,0,0))
                if raw is None:self.assertFalse(self.binding.exists())
                else:self.assertEqual((self.binding.read_bytes(),self.binding.stat().st_ino),(raw,before))

    def test_local_off_and_official_kws_off_are_independent_of_binding_clear(self):
        rc,r,_=self.apply({'local.mode':'off'});self.assertEqual((rc,r['required']),(0,0))
        self.assertEqual(self.binding.read_bytes(),b'target.sh\n')
        switch=self.wake/'official_xiaoai';switch.write_bytes(b'0');switch.chmod(0o600)
        self.assertEqual(self.apply({'official.mode':'off'})[0],0)
        self.assertEqual((switch.read_bytes(),self.binding.read_bytes()),(b'0',b''))

    def test_validation_or_stale_loaded_record_leaves_both_original_files(self):
        before=self.binding.read_bytes(),self.binding.stat().st_ino
        self.assertLess(self.apply({'official.mode':'bad'})[0],0)
        self.assertFalse(self.record.exists())
        self.policy(name='target.sh',policy={},opaque='changed')
        raw=self.record.read_bytes()
        self.assertEqual(self.apply({'official.mode':'off'})[0],-2)
        self.assertEqual(self.record.read_bytes(),raw)
        self.assertEqual((self.binding.read_bytes(),self.binding.stat().st_ino),before)

    def test_invalid_last_peer_blocks_save_and_clear(self):
        self.peer(self.persistent,raw=b'# LX06-LOCAL-CHANNEL: play{query}\nexit 2\n')
        self.policy(policy={'recognition':{'regex_enabled':False}})
        self.assertLess(self.apply({'official.mode':'off'})[0],0)
        self.assertFalse(self.record.exists());self.assertEqual(self.binding.read_bytes(),b'target.sh\n')

    def test_complete_encoded_record_overflow_refuses_save_and_unbind(self):
        self.policy(name='target.sh',policy={},opaque='')
        padding=8192-len(self.record.read_bytes())
        self.policy(name='target.sh',policy={},opaque='x'*padding);self.reload()
        before=self.record.read_bytes();self.assertEqual(len(before),8192)
        self.assertLess(self.apply({'official.mode':'off'})[0],0)
        self.assertEqual(self.record.read_bytes(),before);self.assertEqual(self.binding.read_bytes(),b'target.sh\n')

    def test_binding_change_after_settings_temp_fsync_refuses_before_commit(self):
        self.lib.rc_io_fault(os.fsencode(self.binding),2)
        self.assertLess(self.apply({'official.mode':'off'})[0],0)
        self.assertFalse(self.record.exists());self.assertEqual(self.binding.read_bytes(),b'{}')
        self.lib.rc_io_fault(b'',0);self.assert_free()

    def test_binding_or_lock_change_during_audit_refuses_settings_commit(self):
        for node in ('binding','lock'):
            with self.subTest(node=node):
                self.setUp()
                def review(raw):
                    path=self.binding if node=='binding' else self.lock
                    replacement=path.with_name(path.name+'.replacement');replacement.write_bytes(b'other.sh\n' if node=='binding' else b'')
                    replacement.chmod(0o600);replacement.replace(path);return True
                self.assertLess(self.apply({'official.mode':'off'},audit=review)[0],0)
                self.assertFalse(self.record.exists());self.assert_free()

    def test_busy_either_original_lock_preserves_values_and_other_lock_owner(self):
        for path in (self.lock,self.store/'.lock'):
            with self.subTest(path=path),path.open('rb') as fd:
                fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
                self.assertLess(self.apply({'official.mode':'off'})[0],0)
                self.assertFalse(self.record.exists());self.assertEqual(self.binding.read_bytes(),b'target.sh\n')
                with path.open('rb') as second:
                    with self.assertRaises(BlockingIOError):fcntl.flock(second,fcntl.LOCK_EX|fcntl.LOCK_NB)
        self.assert_free()

    def test_settings_io_refusal_and_uncertainty_never_attempt_clear(self):
        for mode,expected in ((1,-1),(3,-1),(2,1)):
            with self.subTest(mode=mode):
                self.setUp();self.lib.wo_fault(mode)
                rc,r,_=self.apply({'official.mode':'off'})
                self.assertEqual(rc,expected);self.assertEqual(r['attempted'],0)
                self.assertEqual(self.binding.read_bytes(),b'target.sh\n')
                self.lib.wo_fault(0)
                if rc==1:
                    self.assertTrue(self.record.exists());self.assertLess(self.apply()[0],0)
                    self.reload();self.assertEqual(self.apply()[0],0)
                    self.assertEqual(self.binding.read_bytes(),b'')

    def test_binding_failure_is_partial_commit_then_explicit_reload_can_reconcile(self):
        for mode in (1,3):
            with self.subTest(mode=mode):
                self.setUp();self.lib.ru_io_config(os.fsencode(self.wake),mode)
                rc,r,_=self.apply({'official.mode':'off'})
                self.assertEqual((rc,r['settings_result'],r['attempted'],r['binding_result']),(2,0,1,-1))
                self.assertEqual(self.binding.read_bytes(),b'target.sh\n')
                self.assertEqual(json.loads(json.loads(self.record.read_bytes())['fixture_rec'])['channels']['official']['mode'],'off')
                self.assertFalse((self.wake/'official_bind.tmp').exists());self.assertLess(self.apply()[0],0)
                committed=self.record.read_bytes(),self.record.stat().st_ino
                self.lib.ru_io_config(os.fsencode(self.wake),0);self.reload()
                self.assertEqual(self.apply()[0],0);self.assertEqual(self.binding.read_bytes(),b'');self.assert_free()
                self.assertEqual((self.record.read_bytes(),self.record.stat().st_ino),committed)

    def test_binding_directory_sync_failure_retains_commit_and_requires_reload(self):
        self.lib.ru_io_config(os.fsencode(self.wake),2)
        rc,r,_=self.apply({'official.mode':'off'})
        self.assertEqual((rc,r['settings_result'],r['binding_result']),(1,0,1))
        self.assertEqual(self.binding.read_bytes(),b'');self.assertLess(self.apply()[0],0)
        self.lib.ru_io_config(os.fsencode(self.wake),0);self.reload()
        self.assertEqual(self.apply()[0],0)

    def test_gate_revoked_after_settings_commit_is_partial_without_rollback(self):
        # Missing record until rename: the first post-commit guard revokes.
        rc,r,_=self.apply({'official.mode':'off'},gate=lambda:not self.record.exists())
        self.assertEqual((rc,r['settings_result'],r['attempted'],r['binding_result']),(2,0,1,-1))
        self.assertTrue(self.record.exists());self.assertEqual(self.binding.read_bytes(),b'target.sh\n')
        self.assertFalse((self.wake/'official_bind.tmp').exists())
        self.assertLess(self.apply()[0],0);self.reload();self.assertEqual(self.apply()[0],0)

    def test_selected_target_and_peer_change_in_review_refuse_both_commits(self):
        for target in (True,False):
            with self.subTest(target=target):
                self.setUp();peer=self.peer(self.persistent)
                def review(raw):
                    if target:self.peer(self.persistent,'target.sh')
                    else:peer.write_bytes(peer.read_bytes()+b'# changed\n')
                    return True
                self.assertLess(self.apply({'official.mode':'off'},audit=review)[0],0)
                self.assertFalse(self.record.exists());self.assertEqual(self.binding.read_bytes(),b'target.sh\n')

    def test_exclusive_writer_refuses_temp_symlink_hardlink_directory_and_fifo(self):
        for kind in ('symlink','hardlink','directory','fifo'):
            with self.subTest(kind=kind):
                self.setUp();temp=self.wake/'official_bind.tmp';before=self.script.read_bytes()
                if kind=='symlink':temp.symlink_to(self.script)
                elif kind=='hardlink':os.link(self.script,temp)
                elif kind=='directory':temp.mkdir(mode=0o700)
                else:os.mkfifo(temp,0o600)
                # A hardlink to the target script also makes its native source
                # invalid; either pre-commit refusal or partial is honest.
                rc=self.apply({'official.mode':'off'})[0]
                self.assertTrue(rc<0 if kind=='hardlink' else rc==2)
                self.assertEqual(self.script.read_bytes(),before);self.assertTrue(temp.exists())
                self.assertEqual(self.binding.read_bytes(),b'target.sh\n')

    def test_preexisting_temp_and_unsafe_binding_nodes_are_never_truncated(self):
        temp=self.wake/'official_bind.tmp';temp.write_bytes(b'retained');temp.chmod(0o600)
        self.assertEqual(self.apply({'official.mode':'off'})[0],2)
        self.assertEqual(temp.read_bytes(),b'retained');temp.unlink();self.reload()
        self.binding.unlink();self.binding.symlink_to(self.script)
        original=self.script.read_bytes();self.assertLess(self.apply()[0],0)
        self.assertEqual(self.script.read_bytes(),original);self.assertTrue(self.binding.is_symlink())

    def test_nested_call_and_gate_cancellation_do_not_write(self):
        def reject(raw):
            self.assertLess(self.apply({'official.mode':'off'})[0],0);return False
        self.assertLess(self.apply({'official.mode':'off'},audit=reject)[0],0)
        self.assertFalse(self.record.exists());self.assertEqual(self.binding.read_bytes(),b'target.sh\n')
        self.assertLess(self.apply({'official.mode':'off'},gate=lambda:False)[0],0);self.assert_free()

    def test_replaced_empty_temp_cannot_be_committed_or_cleaned_as_ours(self):
        temp=self.wake/'official_bind.tmp';held=self.wake/'held-original-temp'
        replacement=[]
        def replace():
            if temp.exists() and not replacement:
                temp.rename(held)  # keep the original inode alive; no reuse
                temp.write_bytes(b'');temp.chmod(0o600)
                replacement.append(temp.stat().st_ino)
            return True
        rc,r,_=self.apply({'official.mode':'off'},gate=replace)
        self.assertEqual(rc,2)
        self.assertEqual((r['settings_result'],r['attempted'],r['binding_result']),(0,1,-1))
        self.assertEqual(self.binding.read_bytes(),b'target.sh\n')
        self.assertEqual((temp.read_bytes(),temp.stat().st_ino),(b'',replacement[0]))
        self.assertTrue(held.exists());self.assert_free()

    def test_gate_temp_replacements_are_refused_and_foreign_nodes_survive(self):
        for kind in ('text','symlink','hardlink','fifo','directory'):
            with self.subTest(kind=kind):
                self.setUp();temp=self.wake/'official_bind.tmp';held=self.wake/'held-temp'
                changed=[]
                def change():
                    if temp.exists() and not changed:
                        temp.rename(held)
                        if kind=='text':temp.write_bytes(b'other.sh\n');temp.chmod(0o600)
                        elif kind=='symlink':temp.symlink_to(self.script)
                        elif kind=='hardlink':os.link(self.binding,temp)
                        elif kind=='fifo':os.mkfifo(temp,0o600)
                        else:temp.mkdir(mode=0o700)
                        changed.append(temp.lstat())
                    return True
                before=self.script.read_bytes(),self.binding.read_bytes()
                rc,r,_=self.apply({'official.mode':'off'},gate=change)
                self.assertEqual((rc,r['settings_result'],r['binding_result']),(2,0,-1))
                self.assertEqual(temp.lstat(),changed[0]);self.assertTrue(held.exists())
                self.assertEqual((self.script.read_bytes(),self.binding.read_bytes()),before)
                self.assert_free()

    def test_rewrite_of_held_temp_is_rejected_and_only_our_inode_is_cleaned(self):
        temp=self.wake/'official_bind.tmp';changed=[]
        def change():
            if temp.exists() and not changed:
                temp.write_bytes(b'other.sh\n');changed.append(True)
            return True
        rc,r,_=self.apply({'official.mode':'off'},gate=change)
        self.assertEqual((rc,r['settings_result'],r['binding_result']),(2,0,-1))
        self.assertFalse(temp.exists());self.assertEqual(self.binding.read_bytes(),b'target.sh\n')
        self.assertTrue(changed);self.assert_free()

    def test_cancellation_cleans_only_the_held_inode_and_preserves_foreign_temp(self):
        temp=self.wake/'official_bind.tmp';held=self.wake/'held-temp';changed=[]
        def cancel():
            if temp.exists() and not changed:
                temp.rename(held);temp.write_bytes(b'foreign');temp.chmod(0o600)
                changed.append(temp.stat())
            return not changed
        rc,r,_=self.apply({'official.mode':'off'},gate=cancel)
        self.assertEqual((rc,r['settings_result'],r['binding_result']),(2,0,-1))
        self.assertEqual(temp.stat(),changed[0]);self.assertEqual(temp.read_bytes(),b'foreign')
        self.assertTrue(held.exists());self.assert_free()

    def test_failed_temp_sync_cannot_remove_a_substituted_inode(self):
        self.lib.ru_io_config(os.fsencode(self.wake),4)
        rc,r,_=self.apply({'official.mode':'off'})
        self.assertEqual((rc,r['settings_result'],r['binding_result']),(2,0,-1))
        self.assertEqual((self.wake/'official_bind.tmp').read_bytes(),b'foreign')
        self.assertTrue((self.wake/'displaced.tmp').exists())
        self.assertEqual(self.binding.read_bytes(),b'target.sh\n');self.assert_free()

    def test_post_rename_observation_failure_is_uncertain_and_still_syncs(self):
        for mode,expected in ((5,b''),(6,b'other.sh\n'),(7,b'')):
            with self.subTest(mode=mode):
                self.setUp();self.lib.ru_io_config(os.fsencode(self.wake),mode)
                rc,r,_=self.apply({'official.mode':'off'})
                self.assertEqual((rc,r['settings_result'],r['binding_result']),(1,0,1))
                self.assertEqual(self.binding.read_bytes(),expected)
                self.assertEqual(tuple(self.lib.ru_io_stat(i) for i in range(3)),(1,1,1))
                self.assertFalse((self.wake/'official_bind.tmp').exists());self.assertLess(self.apply()[0],0)
                committed=self.record.read_bytes(),self.record.stat().st_ino
                self.lib.ru_io_config(os.fsencode(self.wake),0);self.reload()
                self.assertEqual(self.apply()[0],0)
                self.assertEqual((self.record.read_bytes(),self.record.stat().st_ino),committed)
                self.assertEqual(self.binding.read_bytes(),expected);self.assert_free()

    def test_source_extraction_and_fixture_guard(self):
        copied=(self.work/'recognition-unbind.inc').read_bytes()
        self.assertEqual(copied,(DRAFT/'recognition-unbind.inc').read_bytes())
        for source in (self.webd,self.official):
            changed=self.work/(source.name+'.changed');changed.write_bytes(source.read_bytes()+b'\n')
            with self.assertRaisesRegex(ValueError,'source drift'):
                self.extractor.extract(changed if source==self.webd else self.webd,
                    changed if source==self.official else self.official,self.work/'bad.generated.h')
        p=subprocess.run(['gcc','-E','-x','c',str(DRAFT/'recognition-unbind.inc')],capture_output=True)
        self.assertNotEqual(p.returncode,0);self.assertIn(b'fixture-only',p.stderr)

    def test_plain_and_sanitized_native_cycles(self):
        for runner in self.unbind_runners:
            p=subprocess.run([str(runner),str(self.work)],capture_output=True,timeout=60,
                env=dict(os.environ,ASAN_OPTIONS='detect_leaks=1:halt_on_error=1',UBSAN_OPTIONS='halt_on_error=1'))
            self.assertEqual((p.returncode,p.stderr),(0,b''),p.stdout.decode(errors='replace'))
            self.assertIn(b'complete=20 partial=40 uncertain=20 explicit_reloads=80',p.stdout)
            self.assertIn(b'owned_temp_cases=240 held_inode=1 foreign_cleanup_refused=1 post_commit_sync=1 fd_stable=1',p.stdout)
            self.runner_outputs.append(dict(runner=runner.name,stdout=p.stdout.decode(),stderr='',returncode=0))


if __name__=='__main__':unittest.main()

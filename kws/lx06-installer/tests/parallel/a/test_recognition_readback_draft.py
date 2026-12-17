"""Explicit fresh joint observation, with no replay of an uncertain save."""
import ctypes as C
import fcntl
import hashlib
import json
import os
from pathlib import Path
import subprocess
import unittest

import test_recognition_unbind_draft as prior
from owner_transaction_draft import Gate, ScopedAudit

DRAFT = prior.DRAFT


class Observation(C.Structure):
    _fields_ = [(n, C.c_int) for n in ('binding', 'official_mode', 'official_kws_enabled', 'unbind_required')]


class RecognitionReadback(unittest.TestCase):
    for _name in ('build', 'run_patch', 'peer', 'policy', 'audit', 'meta_write', 'new_session',
                  'setUp', 'apply', 'reload', 'assert_free'):
        locals()[_name] = prior.RecognitionUnbind.__dict__[_name]

    @classmethod
    def setUpClass(cls):
        prior.RecognitionUnbind.setUpClass.__func__(cls)
        for name in ('recognition-readback.inc', 'test-recognition-readback.c'):
            (cls.work/name).write_bytes((DRAFT/name).read_bytes())
        with cls.wrapper.open('a') as out:
            out.write('#include "recognition-readback.inc"\n#include "test-recognition-readback.c"\n')
        cls.flags += ['-DLX06_RECOGNITION_READBACK_FIXTURE']
        cls.build('recognition-readback.so', ['-shared', '-fPIC', '-Wl,-z,defs'])
        cls.library = cls.work/'recognition-readback.so';cls.lib = C.CDLL(str(cls.library))
        cls.lib.rr_config.argtypes = [C.c_int]*3
        cls.lib.rc_io_fault.argtypes = [C.c_char_p, C.c_int]
        cls.lib.ru_io_config.argtypes = [C.c_char_p, C.c_int]
        cls.lib.ru_fixture_apply.argtypes = [C.c_int, C.c_int, C.c_char_p, C.c_char_p,
            C.c_void_p, C.c_char_p, C.c_char_p, C.c_int, C.c_int, ScopedAudit, Gate,
            C.c_char_p, C.c_char_p, C.POINTER(prior.Root), C.POINTER(C.c_void_p),
            C.c_void_p, C.c_void_p, C.POINTER(prior.Receipt)]
        cls.lib.rb_fixture_read.argtypes = [C.c_int, C.c_int, C.c_char_p, C.c_char_p,
            C.POINTER(prior.Root), C.POINTER(C.c_void_p), ScopedAudit, Gate, C.c_char_p, C.c_char_p,
            C.POINTER(C.c_void_p), C.c_void_p, C.c_void_p, C.POINTER(Observation)]
        cls.lib.ctl_owner_release.argtypes = [C.c_void_p]
        cls.runners=[];cls.readback_outputs=[]
        for name,flags in [('readback-runner',[]),('readback-sanitized',
                ['-O1','-g','-fsanitize=address,undefined','-fno-omit-frame-pointer','-fno-pie','-no-pie'])]:
            cls.build(name,['-DREC_READBACK_RUNNER',*flags]);cls.runners.append(cls.work/name)
        if os.environ.get('LX06_READBACK_REPORT'):
            def report():
                names=('recognition-unbind.inc','recognition-readback.inc','test-recognition-readback.c',
                       'unbind-original.generated.h','wake-readers.generated.h',cls.wrapper.name,
                       'recognition-readback.so','readback-runner','readback-sanitized')
                Path(os.environ['LX06_READBACK_REPORT']).write_text(json.dumps(dict(
                    extracted_original_sha256=cls.pins,reader_sha256=cls.reader_pins,
                    private_build_sha256={n:hashlib.sha256((cls.work/n).read_bytes()).hexdigest() for n in names},
                    actually_executed_runners=cls.readback_outputs),indent=2)+'\n')
            cls.addClassCleanup(report)

    def observe(self, *, audit=None, gate=None, occupied=False):
        errors=[];calls=[]
        @ScopedAudit
        def review(raw,scope,ctx):
            try:
                calls.append(json.loads(raw))
                with self.lock.open('rb') as fd:
                    with self.assertRaises(BlockingIOError):fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
                return 0 if (audit or self.audit)(json.loads(raw)) is True else -1
            except BaseException as e:errors.append(e);return -1
        @Gate
        def check(ctx):
            try:return 0 if gate is None or gate() is True else -1
            except BaseException as e:errors.append(e);return -1
        a=C.create_string_buffer(b'Z'*8193,8193);b=C.create_string_buffer(b'Z'*8193,8193)
        o=Observation(77,77,77,77);r=C.c_void_p(1 if occupied else None);s=self.session
        rc=self.lib.rb_fixture_read(s.dir,s.parent,s.entry,s.name,s.roots,s.ancestors,
            review,check,os.fsencode(self.wake),os.fsencode(self.locks),C.byref(r),a,b,C.byref(o))
        if errors:raise errors[0]
        if rc:
            self.assertEqual((a.raw,b.raw),(b'Z'*8193,b'Z'*8193))
            self.assertEqual([getattr(o,n) for n,_ in o._fields_],[77]*4)
            self.assertEqual(r.value,1 if occupied else None)
            return rc,None,None,calls
        self.assertTrue(r.value);self.addCleanup(self.lib.ctl_owner_release,r)
        self.observed_revision=r
        return rc,{n:getattr(o,n) for n,_ in o._fields_},(json.loads(a.value),json.loads(b.value)),calls

    def unchanged(self):
        # Content, inode, timestamps and mode: no hidden save/clear/repair.
        paths=[self.record,self.binding,self.script]
        return [(p.read_bytes(),p.stat().st_ino,p.stat().st_mtime_ns,p.stat().st_mode)
                if p.exists() else None for p in paths]

    def test_fresh_read_after_partial_save_reports_residual_without_repair(self):
        self.lib.ru_io_config(os.fsencode(self.wake),1)
        self.assertEqual(self.apply({'official.mode':'off'})[0],2)
        self.lib.ru_io_config(os.fsencode(self.wake),0);before=self.unchanged()
        rc,o,views,calls=self.observe()
        self.assertEqual((rc,o['binding'],o['official_mode'],o['unbind_required']),(0,2,0,1))
        self.assertEqual(views[1]['effective']['official'],'off');self.assertEqual(len(calls),1)
        self.assertEqual(self.unchanged(),before)
        self.assertLess(self.apply()[0],0)  # observation did not rehabilitate old invalid revision
        self.assert_free()

    def test_uncertain_directory_sync_is_observed_without_claiming_durability(self):
        self.lib.ru_io_config(os.fsencode(self.wake),2)
        self.assertEqual(self.apply({'official.mode':'off'})[0],1)
        self.lib.ru_io_config(os.fsencode(self.wake),0);before=self.unchanged()
        rc,o,_,_=self.observe()
        self.assertEqual((rc,o['binding'],o['unbind_required']),(0,1,0));self.assertEqual(self.unchanged(),before)

    def test_replaced_post_commit_binding_is_only_a_fresh_observation(self):
        self.lib.ru_io_config(os.fsencode(self.wake),5)
        self.assertEqual(self.apply({'official.mode':'off'})[0],1)
        self.lib.ru_io_config(os.fsencode(self.wake),0);before=self.unchanged()
        rc,o,_,_=self.observe()
        self.assertEqual((rc,o['binding'],o['unbind_required']),(0,1,0))
        self.assertEqual(self.unchanged(),before)
        self.assertLess(self.apply()[0],0)  # a fresh read did not revive the old editor
        self.assert_free()

    def test_lost_response_observation_uses_current_record_not_request_guess(self):
        self.assertEqual(self.apply({'official.mode':'off'})[0],0)
        self.policy(name='target.sh',policy={})  # another explicit user edit after response was lost
        before=self.unchanged();rc,o,v,_=self.observe()
        self.assertEqual((rc,o['official_mode'],o['binding'],o['unbind_required']),(0,1,1,0))
        self.assertEqual(v[1]['effective']['official'],'regex');self.assertEqual(self.unchanged(),before)

    def test_missing_empty_other_and_target_binding_are_distinct_without_exposing_id(self):
        for raw,kind in ((None,0),(b'',1),(b' \r\n',1),(b'other.sh\n',3),(b'target.sh\n',2)):
            with self.subTest(raw=raw):
                if raw is None:self.binding.unlink(missing_ok=True)
                else:self.binding.write_bytes(raw)
                before=self.unchanged();rc,o,v,_=self.observe()
                self.assertEqual((rc,o['binding'],o['unbind_required']),(0,kind,0))
                self.assertNotIn('other.sh',json.dumps((o,v)));self.assertEqual(self.unchanged(),before)

    def test_kws_switch_independent_and_local_direct_does_not_disable_official(self):
        self.assertEqual(self.apply({'local.mode':'off'})[0],0)
        switch=self.wake/'official_xiaoai';switch.write_bytes(b'0');switch.chmod(0o600)
        rc,o,v,_=self.observe()
        self.assertEqual((rc,o['official_kws_enabled'],o['official_mode'],o['unbind_required']),(0,0,1,0))
        self.assertEqual(v[1]['effective']['dispatch'],'direct');self.assertEqual(self.lib.rec_test_calls(),0)

    def test_two_busy_locks_refuse_and_publish_nothing(self):
        for path in (self.store/'.lock',self.lock):
            with self.subTest(path=path),path.open('rb') as fd:
                fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB);before=self.unchanged()
                self.assertLess(self.observe()[0],0);self.assertEqual(self.unchanged(),before)
        self.assert_free();self.assertEqual(self.observe()[0],0)

    def test_corrupt_settings_and_binding_rejected_without_repair(self):
        for node in ('record','binding'):
            with self.subTest(node=node):
                p=self.record if node=='record' else self.binding
                old=p.read_bytes() if p.exists() else None;p.write_bytes(b'{corrupt\x00');p.chmod(0o600)
                before=self.unchanged();self.assertLess(self.observe()[0],0);self.assertEqual(self.unchanged(),before)
                if old is None:p.unlink()
                else:p.write_bytes(old)

    def test_fifo_symlink_and_hardlink_binding_refused_without_touch(self):
        for mode in ('fifo','symlink','hardlink'):
            with self.subTest(mode=mode):
                self.binding.unlink(missing_ok=True);saved=self.wake/'saved';saved.write_bytes(b'target.sh\n')
                if mode=='fifo':os.mkfifo(self.binding,0o600)
                elif mode=='symlink':self.binding.symlink_to(saved)
                else:os.link(saved,self.binding)
                ino=self.binding.lstat().st_ino;self.assertLess(self.observe()[0],0)
                self.assertEqual(self.binding.lstat().st_ino,ino);self.assertEqual(saved.read_bytes(),b'target.sh\n')
                self.binding.unlink();saved.unlink()

    def test_audit_peer_record_target_selector_and_wake_revocation_refuse(self):
        for changed in ('peer','record','target','selector','binding','switch'):
            with self.subTest(changed=changed):
                self.setUp();peer=self.peer(self.persistent)
                def review(raw):
                    if changed=='peer':peer.write_bytes(peer.read_bytes()+b'# revoked\n')
                    elif changed=='record':self.policy(name='target.sh',policy={})
                    elif changed=='target':self.script.write_bytes(self.script.read_bytes()+b'# revoked\n')
                    elif changed=='selector':self.peer(self.persistent,'target.sh')
                    elif changed=='binding':self.binding.write_bytes(b'other.sh\n')
                    else:
                        p=self.wake/'official_xiaoai';p.write_bytes(b'0');p.chmod(0o600)
                    return True
                rc,_,_,calls=self.observe(audit=review)
                self.assertLess(rc,0);self.assertEqual(len(calls),1);self.assert_free()

    def test_cancel_and_reentrant_read_are_refused_without_replay(self):
        before=self.unchanged();self.assertLess(self.observe(gate=lambda:False)[0],0)
        def review(raw):
            self.assertLess(self.observe()[0],0)
            self.assertLess(self.apply({'official.mode':'off'})[0],0)
            return True
        self.assertEqual(self.observe(audit=review)[0],0);self.assertEqual(self.unchanged(),before)

    def test_gate_change_after_audit_refuses_even_if_audit_accepted(self):
        audited=[False]
        def review(raw):audited[0]=True;return True
        self.assertLess(self.observe(audit=review,gate=lambda:not audited[0])[0],0)
        self.assertTrue(audited[0]);self.assert_free()

    def test_existing_output_revision_is_never_overwritten(self):
        self.assertLess(self.observe(occupied=True)[0],0);self.assertEqual(self.observe()[0],0)

    def test_explicitly_adopted_revision_can_save_but_never_restores_stale_editor(self):
        self.lib.ru_io_config(os.fsencode(self.wake),1)
        self.assertEqual(self.apply({'official.mode':'off'})[0],2)
        self.lib.ru_io_config(os.fsencode(self.wake),0)
        self.assertEqual(self.observe()[0],0);before=self.record.read_bytes(),self.record.stat().st_ino
        old=self.session.revision
        try:
            self.session.revision=self.observed_revision
            self.assertEqual(self.apply()[0],0)  # separate, explicitly requested reconciliation
        finally:self.session.revision=old
        self.assertEqual(self.binding.read_bytes(),b'')
        self.assertEqual((self.record.read_bytes(),self.record.stat().st_ino),before)
        self.assertLess(self.apply()[0],0)

    def test_intervening_edit_between_load_and_preview_refuses_without_retry(self):
        seen_locked=[False];changed=[False]
        def check():
            with (self.store/'.lock').open('rb') as fd:
                try:fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
                except BlockingIOError:seen_locked[0]=True;return True
            if seen_locked[0] and not changed[0]:
                changed[0]=True;self.policy(name='target.sh',policy={})
            return True
        rc,_,_,calls=self.observe(gate=check)
        self.assertTrue(changed[0]);self.assertLess(rc,0);self.assertEqual(calls,[])
        self.assertEqual(self.binding.read_bytes(),b'target.sh\n');self.assert_free()

    def test_whole_record_limit_and_private_value_are_preserved(self):
        overhead=len(json.dumps({'opaque':''},separators=(',',':')).encode())
        for size in (8192,8193):
            with self.subTest(size=size):
                raw=json.dumps({'opaque':'x'*(size-overhead)},separators=(',',':')).encode()
                self.assertEqual(len(raw),size);self.record.write_bytes(raw);self.record.chmod(0o600)
                before=self.unchanged();rc,_,views,_=self.observe()
                if size==8192:
                    self.assertEqual(rc,0);self.assertNotIn('opaque',json.dumps(views))
                else:self.assertLess(rc,0)
                self.assertEqual(self.unchanged(),before)
                self.assertFalse(list(self.store.glob('.target.sh.*.new')))

    def test_real_drivers_execute_with_and_without_sanitizers(self):
        for runner in self.runners:
            env={**os.environ,'ASAN_OPTIONS':'detect_leaks=1:abort_on_error=1',
                 'UBSAN_OPTIONS':'halt_on_error=1:print_stacktrace=1'}
            done=subprocess.run([str(runner),str(self.work)],capture_output=True,text=True,env=env,timeout=90)
            self.assertEqual(done.returncode,0,done.stderr);self.assertEqual(done.stderr,'')
            self.assertIn('observed=80 refused=80',done.stdout)
            type(self).readback_outputs.append(dict(name=runner.name,stdout=done.stdout,stderr=done.stderr,exit_code=done.returncode))

    def test_fixture_guard_and_copied_sources_match(self):
        for name in ('recognition-unbind.inc','recognition-readback.inc','test-recognition-readback.c'):
            self.assertEqual((self.work/name).read_bytes(),(DRAFT/name).read_bytes())
        src=self.work/'guard-readback.c';src.write_text('#include "recognition-readback.inc"\n')
        result=subprocess.run(['gcc','-E','-I'+str(DRAFT),str(src)],capture_output=True,text=True)
        self.assertNotEqual(result.returncode,0);self.assertIn('fixture-only',result.stderr)


if __name__=='__main__':unittest.main()

"""Original web managed stages consume helper admission and exact record handoff."""
import ctypes as C
import fcntl
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import unittest

import test_web_writer_draft as prior

DRAFT = prior.DRAFT
EVENT = C.CFUNCTYPE(None, C.c_int)


class SaveReceipt(C.Structure):
    _fields_ = [(n, C.c_int) for n in ('attempted', 'writer_result', 'advanced')]


class ExtensionWebMutation(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        prior.WebWriter.setUpClass.__func__(cls)
        cls.original_library = cls.library
        spec = importlib.util.spec_from_file_location('web_mutation_prepare',
            DRAFT/'prepare-extension-web-mutation.py')
        cls.preparer = importlib.util.module_from_spec(spec);spec.loader.exec_module(cls.preparer)
        cls.composition = cls.preparer.prepare(cls.work)
        samples = []
        for name, symbol, pin in [
            ('test-extension-intent-store.c', 'rki_test_sample',
             '885292bb48d201ed5766bf959e382595dbc33c939d0ac4cbf683a52639d797ef'),
            ('test-extension-job-store.c', 'rkj_test_sample_job',
             'a8bbbdf75affb47609d2c0a0437f3d26cd67f9d4f134582597fe275d0ba0797d')]:
            raw = (DRAFT/name).read_bytes()
            if hashlib.sha256(raw).hexdigest() != pin:raise AssertionError('sample drift: '+name)
            text = raw.decode();start = text.index('void '+symbol+'(')
            samples.append(text[start:text.index('\n}', start)+2])
        (cls.work/'web-mutation-samples.generated.h').write_text('\n'.join(samples)+'\n')
        text = cls.wrapper.read_text().replace('#include "ctl-web-writer.inc"',
            '#include "web-mutation.generated.h"')
        text = text.replace('#include "test-web-writer.c"',
            '#define __wrap_fsync rkw_previous_fsync\n#include "test-web-writer.c"\n'
            '#undef __wrap_fsync\n#include "test-extension-web-mutation.c"')
        cls.wrapper = cls.work/'web-mutation-wrapper.c';cls.wrapper.write_text(text)
        cls.sources = [str(cls.wrapper), *cls.sources[1:]]
        cls.flags = [*cls.hcls.flags, *cls.composition['flags'], '-I'+str(cls.work), '-DWEB_WRITER_NO_MAIN',
                     '-Wl,--wrap=fsync']
        cls.commands=[];cls.native=[];cls.runners=[]
        cls.library = cls.work/'web-mutation.so'
        for path, extra in [(cls.library, ['-fPIC','-shared','-Wl,-z,defs']),
                (cls.work/'web-mutation-normal', ['-DRKW_NATIVE']),
                (cls.work/'web-mutation-sanitized', ['-DRKW_NATIVE','-O1','-g',
                    '-fsanitize=address,undefined','-fno-omit-frame-pointer','-fno-pie','-no-pie'])]:
            command=[*cls.flags, *extra, *cls.sources, '-o', str(path)]
            run=subprocess.run(command,capture_output=True,text=True)
            if run.returncode:raise AssertionError(run.stderr)
            cls.commands.append(command)
            if path!=cls.library:cls.runners.append(path)

    @classmethod
    def tearDownClass(cls):
        report = os.environ.get('LX06_EXTENSION_WEB_MUTATION_REPORT')
        if report:
            dest=Path(report).parent/'generated';dest.mkdir(exist_ok=True)
            paths=[cls.library,*cls.runners,cls.wrapper,cls.work/'web-mutation.generated.h',
                   cls.work/'web-mutation-samples.generated.h',cls.work/'web-writers.generated.h',
                   cls.work/'script-settings.c']
            for p in paths:(dest/p.name).write_bytes(p.read_bytes())
            Path(report).write_text(json.dumps(dict(composition=cls.composition,
                compile_commands=cls.commands, native=cls.native,
                artifacts={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in paths},
                fixture_only=True, production_integrated=False, complete_http_owner=False),indent=2)+'\n')

    def setUp(self):
        prior.WebWriter.setUp(self)
        self.store=self.hcls.store
        for p in self.store.iterdir():
            if p.name!='.lock':p.unlink()  # this class's private TemporaryDirectory
        self.record=self.store/(self.name+'.json')
        self.old=b'{"model":"old","opaque":"kept"}'
        self.new=b'{"model":"new","opaque":"kept"}'
        self.put(self.record,self.old)
        self.lib.rkw_test_save.argtypes=[C.c_char_p,C.c_size_t,C.c_int,C.POINTER(SaveReceipt)]
        self.lib.rkw_test_pending.argtypes=[C.c_int,C.c_void_p]
        self.lib.rkw_test_event.argtypes=[EVENT]
        self.lib.rkw_test_event(EVENT())

    def tearDown(self):
        self.lib.rkw_test_event(EVENT())
        self.assertEqual(self.lib.rkw_test_active(),0)
        self.assertFalse((self.metadata/'.deploy.lock').exists())
        with (self.store/'.lock').open('rb') as fd:
            fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)

    @staticmethod
    def put(path,raw):
        path.write_bytes(raw);path.chmod(0o600)

    def pending(self,version):
        out=C.create_string_buffer(8193)
        self.assertEqual(self.lib.rkw_test_pending(version,out),0)
        return b'{"lx06_extension_intent_v1":"'+out.value+b'"}'

    def run_writer(self,operation=1,**kwargs):
        kwargs.setdefault('gate',lambda:0)
        return prior.WebWriter.run_writer(self,operation,**kwargs)

    def save(self,raw=None,fault=0):
        raw=self.new if raw is None else raw;r=SaveReceipt(77,77,77)
        rc=self.lib.rkw_test_save(raw,len(raw),fault,C.byref(r))
        return rc,(r.attempted,r.writer_result,r.advanced)

    def seed_scripts(self):
        (self.uploads/self.name).write_bytes(b'temporary old')
        (self.persistent/self.name).write_bytes(b'persistent old')
        self.meta.write_bytes((self.name+'|1\npeer.sh|2\n').encode())

    def snapshot(self):
        return {str(p):(p.read_bytes(),p.stat().st_ino) for root in
            (self.uploads,self.persistent,self.metadata) for p in root.iterdir()}

    def test_clean_upload_and_remove_advance_two_records_then_original_managed_stages(self):
        for op in (1,2):
            self.seed_scripts();self.put(self.record,self.old)
            def review(scope):
                for raw in (self.new,b'{"model":"third","opaque":"kept"}'):
                    self.assertEqual(self.save(raw),(0,(1,0,1)))
                    self.assertEqual(self.record.read_bytes(),raw)
                    self.assertEqual(self.lib.rkw_test_current(),0)
                return 0
            self.assertEqual(self.run_writer(op,review=review)[:2],(0,0))
            self.assertEqual(self.lib.web_test_lock_errors(),0)
            self.assertFalse((self.uploads/self.name).exists())
            self.assertEqual((self.persistent/self.name).exists(),op==1)

    def test_pending_target_and_orphan_v1_v2_and_bad_records_deny_both_managed_operations(self):
        for op in (1,2):
            for name in (self.name,'orphan'):
                for raw in (self.pending(1),self.pending(2),b'{"lx06_extension_intent_v1":"bad"}'):
                    self.seed_scripts();before=self.snapshot()
                    path=self.store/(name+'.json');self.put(path,raw)
                    rc,result,seen=self.run_writer(op)
                    self.assertEqual((rc,result,seen),(0,-1,[]))
                    self.assertEqual(self.snapshot(),before)
                    self.assertEqual(path.read_bytes(),raw)
                    path.unlink()
            self.put(self.record,self.old)

    def test_previous_web_path_accepts_orphan_pending_new_path_refuses(self):
        self.put(self.store/'orphan.json',self.pending(2))
        latest=self.library
        try:
            self.library=self.original_library;prior.WebWriter.setUp(self)
            self.assertEqual(self.run_writer()[:2],(0,0))
        finally:
            self.library=latest;prior.WebWriter.setUp(self)
        self.assertEqual(self.run_writer()[:2],(0,-1))

    def test_required_external_owner_is_not_replaced_by_absent_records(self):
        self.record.unlink()
        self.assertEqual(self.run_writer(gate=None),(0,-1,[]))
        self.assertEqual(self.run_writer(gate=lambda:1),(-2,777,[]))
        self.assertEqual(self.run_writer()[:2],(0,0))

    def test_changes_after_save_never_permit_first_original_rename(self):
        for change in ('target','orphan','new_pending','remove_orphan','inode'):
            self.setUp();self.seed_scripts();before=self.snapshot()
            peer=self.store/'orphan.json';self.put(peer,b'{}')
            def review(scope):
                self.assertEqual(self.save(),(0,(1,0,1)))
                if change=='target':self.put(self.record,b'{"model":"external"}')
                elif change=='new_pending':self.put(self.store/'new.json',self.pending(1))
                elif change=='remove_orphan':peer.unlink()
                elif change=='inode':
                    other=self.store/'replace';self.put(other,b'{}');other.replace(peer)
                else:self.put(peer,b'{"model":"external"}')
                return 0
            self.assertEqual(self.run_writer(review=review)[:2],(0,-1))
            self.assertEqual(self.snapshot(),before)

    def test_postcommit_owner_cancellation_keeps_settings_fact_stops_scripts(self):
        self.seed_scripts();before=self.snapshot()
        def review(scope):
            self.assertEqual(self.save(),(-1,(1,0,0)))
            return 0
        self.assertEqual(self.run_writer(review=review,
            gate=lambda:self.record.read_bytes()==self.new)[:2],(0,-1))
        self.assertEqual(self.record.read_bytes(),self.new)
        self.assertEqual(self.snapshot(),before)

    def test_original_save_fsync_failures_stop_stages_even_if_review_ignores_failure(self):
        for fault in (1,2):
            self.setUp();self.seed_scripts();before=self.snapshot()
            def review(scope):
                self.assertEqual(self.save(fault=fault),(-1,(1,1 if fault==2 else -1,0)))
                self.assertEqual(self.save(),(-1,(77,77,77)))
                return 0
            self.assertEqual(self.run_writer(review=review)[:2],(0,-1))
            self.assertEqual(self.record.read_bytes(),self.new if fault==2 else self.old)
            self.assertEqual(self.snapshot(),before)

    def test_invalid_or_pending_postimage_poison_borrow_before_managed_writes(self):
        for raw in (b'[]',b'{"x":1}',b'{}\0junk',b'x'*8193,self.pending(1),self.pending(2)):
            self.setUp();self.seed_scripts();before=self.snapshot()
            def review(scope):
                self.assertEqual(self.save(raw),(-1,(77,77,77)));return 0
            self.assertEqual(self.run_writer(review=review)[:2],(0,-1))
            self.assertEqual(self.record.read_bytes(),self.old)
            self.assertEqual(self.snapshot(),before)

    def test_absent_empty_noop_and_full_record_boundary_keep_original_semantics(self):
        for raw,exists in ((b'{}',False),(b'{}',True),
                (b'{"opaque":"'+b'x'*(8192-13)+b'"}',True)):
            self.setUp()
            if exists:self.put(self.record,raw)
            else:self.record.unlink()
            inode=self.record.stat().st_ino if exists else None
            def review(scope):
                self.assertEqual(self.save(raw),(0,(1,0,1)));return 0
            self.assertEqual(self.run_writer(review=review)[:2],(0,0))
            self.assertEqual(self.record.exists(),exists)
            if exists:self.assertEqual((self.record.read_bytes(),self.record.stat().st_ino),(raw,inode))

    def test_orphan_slot_limit_and_host_scan_bound_fail_closed(self):
        for i in range(31):self.put(self.store/('peer'+str(i)+'.json'),b'{}')
        self.assertEqual(self.run_writer()[:2],(0,0))
        self.put(self.store/'overflow.json',b'{}')
        self.assertEqual(self.run_writer()[:2],(0,-1))
        for p in self.store.glob('peer*.json'):p.unlink()
        (self.store/'overflow.json').unlink()
        for i in range(1024):self.put(self.store/('ignored-'+str(i)),b'')
        self.assertEqual(self.run_writer()[:2],(0,-1))

    def test_pending_arriving_after_original_file_fsync_refuses_rename(self):
        self.seed_scripts();before=self.snapshot();fired=[]
        def event(fd):
            if self.lib.rkw_test_active() and not fired:
                fired.append(1);self.put(self.store/'orphan.json',self.pending(2))
        callback=EVENT(event);self.lib.rkw_test_event(callback)
        self.assertEqual(self.run_writer()[:2],(0,-1))
        self.assertTrue(fired);self.assertEqual(self.snapshot(),before)

    def test_original_managed_fsync_results_match_previous_path_at_every_boundary(self):
        # No post-result checks may promote failure/partial commit or undo it.
        def series(library):
            selected=self.library;self.library=library;out=[]
            try:
                for fault in range(1,16):
                    prior.WebWriter.setUp(self);self.lib.web_test_fault(fault)
                    rc,value,seen=self.run_writer()
                    out.append((rc,value,bool(seen),
                        (self.persistent/self.name).read_bytes() if (self.persistent/self.name).exists() else None,
                        self.meta.read_bytes() if self.meta.exists() else None))
            finally:self.library=selected
            return out
        self.assertEqual(series(self.library),series(self.original_library))
        self.setUp()

    def test_returned_borrow_is_not_a_save_credential(self):
        self.assertEqual(self.run_writer()[:2],(0,0))
        self.assertEqual(self.save(),(-1,(77,77,77)))
        self.assertLess(self.lib.rkw_test_current(),0)

    def test_peer_partial_capture_failure_releases_scope_for_next_explicit_call(self):
        self.put(self.store/'first.json',b'{}')
        bad=self.store/'last.json';bad.symlink_to(self.record)
        self.assertEqual(self.run_writer(),(0,-1,[]))
        self.assertEqual(self.lib.rkw_test_active(),0)
        bad.unlink()
        self.assertEqual(self.run_writer()[:2],(0,0))

    def test_guard_failure_cannot_be_restored_and_reused_in_same_review(self):
        blocked=[]
        def review(scope):
            blocked.append(1)
            self.assertLess(self.lib.rkw_test_current(),0)
            blocked.clear()
            self.assertLess(self.lib.rkw_test_current(),0)
            self.assertEqual(self.save(),(-1,(77,77,77)))
            return 0
        self.assertEqual(self.run_writer(review=review,gate=lambda:bool(blocked))[:2],(0,-1))
        self.assertEqual(self.record.read_bytes(),self.old)
        self.assertFalse((self.persistent/self.name).exists())

    def test_guard_save_reentry_latches_even_if_owner_ignores_it(self):
        armed=[];errors=[]
        def owner():
            if armed:
                rc,r=self.save(b'{"model":"nested"}')
                if (rc,r)!=(-1,(77,77,77)):errors.append((rc,r))
            return 0
        def review(scope):
            armed.append(1)
            self.assertEqual(self.save(),(-1,(77,77,77)))
            armed.clear();return 0
        self.assertEqual(self.run_writer(review=review,gate=owner)[:2],(0,-1))
        self.assertFalse(errors)
        self.assertEqual(self.record.read_bytes(),self.old)

    def test_new_full_8192_record_retains_raw_escapes_through_actual_upload(self):
        base=b' {"opaque":"\\u0061","model":"kept"} \n'
        raw=base.replace(b'kept',b'x'*(8192-len(base)+4))
        self.assertEqual(len(raw),8192)
        def review(scope):
            self.assertEqual(self.save(raw),(0,(1,0,1)));return 0
        self.assertEqual(self.run_writer(review=review)[:2],(0,0))
        self.assertEqual(self.record.read_bytes(),raw)

    def test_fsync_failure_after_setting_commit_preserves_settings_and_partial_scripts(self):
        self.seed_scripts();seen=[]
        def review(scope):
            self.assertEqual(self.save(),(0,(1,0,1)))
            # Reset fault counter after settings handoff; fail the first
            # original managed script file fsync, before its rename.
            self.lib.web_test_fault(1);seen.append(1);return 0
        self.assertEqual(self.run_writer(review=review)[:2],(0,-1))
        self.assertTrue(seen)
        self.assertEqual(self.record.read_bytes(),self.new)
        self.assertEqual((self.persistent/self.name).read_bytes(),b'persistent old')

    def test_native_same_process_cycles_and_sanitizers(self):
        for runner in self.runners:
            run=subprocess.run([str(runner)],capture_output=True,text=True,timeout=30,
                env=dict(os.environ,ASAN_OPTIONS='detect_leaks=1:halt_on_error=1',UBSAN_OPTIONS='halt_on_error=1'))
            self.assertEqual((run.returncode,run.stderr),(0,''),run.stdout+run.stderr)
            self.assertEqual(run.stdout,'web_mutation_native cycles=300 same_lock=1 exact_advance=1 pending_refused=1 fd_stable=1\n')
            self.native.append(dict(binary=runner.name,stdout=run.stdout,stderr=run.stderr))

    def test_fixture_macro_and_materializer_output_boundary(self):
        with self.assertRaisesRegex(ValueError,'existing generated'):
            self.preparer.prepare(self.work)
        with self.assertRaisesRegex(ValueError,'private TMP'):
            self.preparer.prepare(DRAFT)
        run=subprocess.run([*self.flags,'-ULX06_EXTENSION_WEB_MUTATION_FIXTURE',
            '-fsyntax-only',*self.sources],capture_output=True,text=True)
        self.assertNotEqual(run.returncode,0)
        self.assertIn('web mutation composition is fixture-only',run.stderr)


if __name__=='__main__':
    unittest.main()

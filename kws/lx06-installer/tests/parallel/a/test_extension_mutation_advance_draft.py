"""Exact postimage handoff; original writer/lock/codecs, synthetic Linux files."""
import ctypes as C
import hashlib
import json
import os
from pathlib import Path
import subprocess

import test_extension_mutation_gate_draft as prior

PINS = {
    'docs/plan/parallel-evidence/a/settings-draft/extension-mutation-gate.inc':
        'e3394e03327eab9b0f29bf6fa13ed815568805c28f5627186b8f02ba5295897a',
    'docs/plan/parallel-evidence/a/settings-draft/ctl-store.c':
        '2eeb4aa2aea143b51d370337f1aecc49cbe2167f3f9e08798e4f19c2371484f4',
    'docs/plan/parallel-evidence/a/settings-draft/test-extension-mutation-gate.c':
        'bba2f86ad32303bac14b833b99fa325a6df1cec34c71481eba7ee4544e9bbee2',
    'kws/lx06-installer/tests/parallel/a/test_extension_mutation_gate_draft.py':
        'cebe7cb033764bf364e942da37e2e9b6467b871d6d76cb45581520d2d29d006a',
}


class AdvanceReceipt(C.Structure):
    _fields_ = [(n, C.c_int) for n in ('attempted', 'writer_result', 'advanced')]


class ExtensionMutationAdvance(prior.ExtensionMutationGate):
    @classmethod
    def setUpClass(cls):
        for path, pin in PINS.items():
            if hashlib.sha256((prior.prior.parent.helper.ROOT/path).read_bytes()).hexdigest() != pin:
                raise AssertionError('advance dependency drift: '+path)
        super().setUpClass()
        cls.advance_flags = [*cls.gate_flags, '-DLX06_EXTENSION_MUTATION_ADVANCE_FIXTURE']
        cls.advance_sources = [str(prior.prior.parent.helper.DRAFT/'test-extension-mutation-advance.c'), *cls.sources[1:]]
        old = cls.lib
        cls.advance_library = cls.h.work/'mutation-advance.so'
        cls.compile([*cls.advance_flags, '-shared', '-fPIC', *cls.advance_sources, '-o', str(cls.advance_library)])
        cls.lib = C.CDLL(str(cls.advance_library), use_errno=True)
        for name, value in vars(old).items():
            if isinstance(value, C._CFuncPtr):
                getattr(cls.lib, name).argtypes = value.argtypes
                getattr(cls.lib, name).restype = value.restype
        cls.lib.rka_test_save.argtypes = [C.POINTER(prior.View), C.c_char_p, C.c_size_t,
                                         C.c_int, C.POINTER(AdvanceReceipt)]
        cls.advance_runners = []
        for name, extra in [('normal', []), ('sanitized',
                ['-fsanitize=address,undefined', '-fno-omit-frame-pointer', '-g', '-no-pie'])]:
            runner = cls.h.work/('mutation-advance-'+name)
            cls.compile([*cls.advance_flags, *extra, '-DRKA_NATIVE', *cls.advance_sources, '-o', str(runner)])
            cls.advance_runners.append(runner)
        cls.advance_native = []

    @classmethod
    def tearDownClass(cls):
        report = os.environ.get('LX06_MUTATION_ADVANCE_REPORT')
        if report:
            dest = Path(report).parent/'generated';dest.mkdir(exist_ok=True)
            artifacts = [cls.advance_library, *cls.advance_runners, cls.library,
                         cls.original_library, cls.old_library, *cls.runners,
                         *cls.job_runners, *cls.gate_runners,
                         cls.h.work/'intent-original-helper.generated.h', cls.h.work/'intent-types.generated.h']
            for p in artifacts:
                (dest/p.name).write_bytes(p.read_bytes())
            Path(report).write_text(json.dumps(dict(compile_commands=cls.commands,
                artifacts={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in artifacts},
                native=cls.advance_native, inherited_gate_native=cls.native_results,
                fixture_only=True, production_integrated=False,
                record_only=True, retirement=False), indent=2)+'\n')

    def advance(self, view, raw, fault=0, length=None):
        receipt = AdvanceReceipt(77, 77, 77)
        rc = self.lib.rka_test_save(view, raw, len(raw) if length is None else length,
                                    fault, C.byref(receipt))
        self.assertEqual(self.lib.rka_test_active(), 0)
        return rc, receipt

    def test_advance_two_saves_and_next_stage_use_exact_new_record(self):
        old = b'{"model":"old","opaque":"kept"}'
        self.put(old)
        def mutate(view):
            for raw in (b'{"model":"new","opaque":"kept"}', b'{"model":"third","opaque":"kept"}'):
                rc, r = self.advance(view, raw)
                self.assertEqual((rc, r.attempted, r.writer_result, r.advanced), (0, 1, 0, 1))
                self.assertEqual(self.path.read_bytes(), raw)
                self.assertEqual(self.lib.rkm_test_current(view), 0)
            return 19
        self.assertEqual(self.gate(operation=2, mutate=mutate)[1].result, 19)

    def test_advance_missing_empty_noop_and_inclusive_8192_bytes(self):
        for present, raw in ((False, b'{}'), (False, b'{"model":"created"}'), (True, b'{}'),
                (True, b'{"opaque":"'+b'x'*(8192-13)+b'"}')):
            if self.path.exists():self.path.unlink()
            if present:self.put(raw)
            def mutate(view):
                inode = self.path.stat().st_ino if present else None
                rc, r = self.advance(view, raw)
                self.assertEqual((rc, r.writer_result, r.advanced), (0, 0, 1))
                if present or raw != b'{}':self.assertEqual(self.path.read_bytes(), raw)
                else:self.assertFalse(self.path.exists())
                if present:self.assertEqual(self.path.stat().st_ino, inode)
                return 0
            self.assertEqual(self.gate(mutate=mutate)[0], 0)

    def test_advance_original_io_failures_stop_without_retry(self):
        for injected in (1, 2, 3, 4, 6):
            old, new = b'{"model":"old"}', b'{"model":"new"}'
            self.put(old)
            def mutate(view):
                rc, r = self.advance(view, new, injected)
                self.assertEqual((rc, r.attempted, r.writer_result, r.advanced),
                                 (-1, 1, 1 if injected == 2 else -1, 0))
                self.assertEqual(self.path.read_bytes(), new if injected == 2 else old)
                self.assertLess(self.lib.rkm_test_current(view), 0)
                rc, blocked = self.advance(view, new)
                self.assertEqual((rc, blocked.attempted), (-1, 77))
                return r.writer_result
            self.assertEqual(self.gate(mutate=mutate)[1].result, 1 if injected == 2 else -1)

    def test_advance_rejects_bad_pending_and_oversize_postimages_before_write(self):
        pending = b'{"lx06_extension_intent_v1":"'+self.encode()+b'"}'
        for raw in (b'', b'[]', b'{"x":1}', b'{"x":"a","x":"b"}',
                    b'{"x":"\xff"}', b'{}\x00junk', b'x'*8193, pending,
                    b'{"lx06_extension_intent_v1":"bad"}'):
            self.put(b'{}')
            def mutate(view):
                rc, r = self.advance(view, raw)
                self.assertEqual((rc, r.attempted, r.writer_result, r.advanced), (-1, 77, 77, 77))
                self.assertEqual(self.path.read_bytes(), b'{}')
                self.assertLess(self.lib.rkm_test_current(view), 0)
                return -31
            self.assertEqual(self.gate(mutate=mutate)[1].result, -31)

    def test_advance_external_write_before_stage_is_not_adopted(self):
        self.put(b'{}')
        def mutate(view):
            self.put(b'{"model":"external"}')
            rc, r = self.advance(view, b'{"model":"requested"}')
            self.assertEqual((rc, r.attempted), (-1, 77))
            self.assertEqual(self.path.read_bytes(), b'{"model":"external"}')
            return -11
        self.assertEqual(self.gate(mutate=mutate)[1].result, -11)

    def test_advance_never_inserts_pending_v2_as_clean_postimage(self):
        self.put(b'{}')
        raw = b'{"lx06_extension_intent_v1":"'+self.job_encode()+b'"}'
        def mutate(view):
            rc, r = self.advance(view, raw)
            self.assertEqual((rc, r.attempted), (-1, 77))
            self.assertEqual(self.path.read_bytes(), b'{}')
            self.assertLess(self.lib.rkm_test_current(view), 0)
            return -2
        self.assertEqual(self.gate(mutate=mutate)[1].result, -2)

    def test_advance_entire_8192_new_record_keeps_raw_escapes(self):
        self.put(b'{}')
        base = b' {"opaque":"\\u0061","model":"kept"} \n'
        raw = base.replace(b'kept', b'x'*(8192-len(base)+4))
        self.assertEqual(len(raw), 8192)
        def mutate(view):
            rc, r = self.advance(view, raw)
            self.assertEqual((rc, r.writer_result, r.advanced), (0, 0, 1))
            self.assertEqual(self.path.read_bytes(), raw)
            self.assertEqual(self.lib.rkm_test_current(view), 0)
            return 0
        self.assertEqual(self.gate(mutate=mutate)[0], 0)

    def test_advance_stale_source_at_final_writer_guard_preserves_external_bytes(self):
        self.put(b'{}');checks = []
        external = b'{"model":"external"}'
        def guard():
            if self.lib.rka_test_active():
                checks.append(1)
                if len(checks) == 2:self.put(external)
            return 0
        def mutate(view):
            rc, r = self.advance(view, b'{"model":"new"}')
            self.assertEqual((rc, r.attempted, r.writer_result, r.advanced), (-1, 1, -1, 0))
            self.assertEqual(self.path.read_bytes(), external)
            return -17
        self.assertEqual(self.gate(guard=guard, mutate=mutate)[1].result, -17)

    def test_advance_preexisting_original_temp_is_not_removed_or_overwritten(self):
        self.put(b'{}')
        temp = self.h.store/('.'+self.name.decode()+'.'+str(os.getpid())+'.new')
        temp.write_bytes(b'preexisting');temp.chmod(0o600);self.addCleanup(temp.unlink)
        def mutate(view):
            rc, r = self.advance(view, b'{"model":"new"}')
            self.assertEqual((rc, r.writer_result, r.advanced), (-1, -1, 0))
            self.assertEqual(self.path.read_bytes(), b'{}')
            self.assertEqual(temp.read_bytes(), b'preexisting')
            return -9
        self.assertEqual(self.gate(mutate=mutate)[1].result, -9)

    def test_advance_invalid_length_and_missing_output_poison_active_borrow(self):
        for raw, length, output in ((None, 2, True), (b'{}', 0, True),
                                     (b'{}', 2, False)):
            self.put(b'{}')
            def mutate(view):
                r = AdvanceReceipt(77, 77, 77)
                self.assertLess(self.lib.rka_test_save(view, raw, length, 0,
                    C.byref(r) if output else None), 0)
                self.assertEqual((r.attempted, r.writer_result, r.advanced), (77, 77, 77))
                self.assertLess(self.lib.rkm_test_current(view), 0)
                self.assertEqual(self.path.read_bytes(), b'{}')
                return -5
            self.assertEqual(self.gate(mutate=mutate)[1].result, -5)

    def test_advance_postcommit_cancellation_preserves_writer_success(self):
        self.put(b'{}');new = b'{"model":"new"}'
        def guard():
            return -1 if self.path.read_bytes() == new else 0
        def mutate(view):
            rc, r = self.advance(view, new)
            self.assertEqual((rc, r.attempted, r.writer_result, r.advanced), (-1, 1, 0, 0))
            self.assertEqual(self.path.read_bytes(), new)
            self.assertLess(self.lib.rkm_test_current(view), 0)
            return 0  # original writer fact stays success, continuation refused
        self.assertEqual(self.gate(guard=guard, mutate=mutate)[1].result, 0)

    def test_advance_postcommit_record_change_never_becomes_new_source(self):
        self.put(b'{}');new = b'{"model":"new"}';external = b'{"model":"external"}'
        def guard():
            if self.path.read_bytes() == new:self.put(external)
            return 0
        def mutate(view):
            rc, r = self.advance(view, new)
            self.assertEqual((rc, r.writer_result, r.advanced), (-1, 0, 0))
            self.assertEqual(self.path.read_bytes(), external)
            self.assertLess(self.lib.rkm_test_current(view), 0)
            return 0
        self.assertEqual(self.gate(guard=guard, mutate=mutate)[1].result, 0)

    def test_advance_guard_reentry_poison_cannot_be_ignored(self):
        self.put(b'{}');saved = []
        def guard():
            if saved and self.lib.rka_test_active():
                r = AdvanceReceipt(77, 77, 77)
                raw = b'{"model":"nested"}'
                rc = self.lib.rka_test_save(saved[0], raw, len(raw), 0, C.byref(r))
                self.assertEqual((rc, r.attempted), (-1, 77))
            return 0
        def mutate(view):
            saved.append(view)
            r = AdvanceReceipt()
            self.assertLess(self.lib.rka_test_save(view, b'{"model":"new"}', 15, 0, C.byref(r)), 0)
            saved.clear()
            self.assertEqual(self.path.read_bytes(), b'{}')
            self.assertLess(self.lib.rkm_test_current(view), 0)
            return -7
        self.assertEqual(self.gate(guard=guard, mutate=mutate)[1].result, -7)

    def test_advance_expired_and_forged_views_do_not_touch_receipt(self):
        saved = []
        self.assertEqual(self.gate(mutate=lambda view: saved.append(C.cast(view, C.c_void_p).value) or 0)[0], 0)
        for view in (None, C.cast(1, C.POINTER(prior.View)), C.cast(saved[0], C.POINTER(prior.View))):
            rc, r = self.advance(view, b'{}')
            self.assertEqual((rc, r.attempted, r.writer_result, r.advanced), (-1, 77, 77, 77))

    def test_advance_fixture_macro_is_mandatory(self):
        command = [*self.advance_flags, '-ULX06_EXTENSION_MUTATION_ADVANCE_FIXTURE',
                   '-fsyntax-only', *self.advance_sources]
        run = subprocess.run(command, capture_output=True, text=True)
        self.assertNotEqual(run.returncode, 0)
        self.assertIn('mutation advancement is fixture-only', run.stderr)

    def test_advance_native_original_writer_and_sanitizers(self):
        for runner in self.advance_runners:
            env = dict(os.environ, ASAN_OPTIONS='detect_leaks=1:halt_on_error=1', UBSAN_OPTIONS='halt_on_error=1')
            run = subprocess.run([str(runner)], env=env, capture_output=True, text=True, timeout=30)
            self.assertEqual((run.returncode, run.stderr), (0, ''), run.stderr+run.stdout)
            self.assertEqual(run.stdout, 'advance_native cycles=560 exact_success=1 uncertain_stops=1 retries=0\n')
            self.advance_native.append(dict(binary=runner.name, stdout=run.stdout, stderr=run.stderr))


if __name__ == '__main__':
    import unittest
    unittest.main()

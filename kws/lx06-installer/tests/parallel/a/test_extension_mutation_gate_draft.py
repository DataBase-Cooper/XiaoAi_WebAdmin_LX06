"""Original-lock participant only; synthetic Linux files, no production handlers."""
import ctypes as C
import hashlib
import json
import os
from pathlib import Path
import subprocess
import unittest

import test_extension_job_store_draft as prior

PINS = {
    'docs/plan/parallel-evidence/a/settings-draft/extension-job-store.inc':
        '28f6d3bda3f7cdce3af52ead9cbe720d11917191b8ee5a9e6f267daa7a4b7322',
    'docs/plan/parallel-evidence/a/settings-draft/test-extension-job-store.c':
        'a8bbbdf75affb47609d2c0a0437f3d26cd67f9d4f134582597fe275d0ba0797d',
    'kws/lx06-installer/tests/parallel/a/test_extension_job_store_draft.py':
        'd6f0ebc70fedcb8b57c2ce6cb131b72406ef335e7eb6efc8f93b220623ce96a6',
}


class View(C.Structure):
    _fields_ = [('operation', C.c_int), ('script', C.c_void_p), ('current', C.c_void_p)]


class Receipt(C.Structure):
    _fields_ = [(n, C.c_int) for n in ('entered', 'result', 'pending_version', 'refused')]


Guard = C.CFUNCTYPE(C.c_int, C.c_void_p)
Mutate = C.CFUNCTYPE(C.c_int, C.POINTER(View), C.c_void_p)


class ExtensionMutationGate(prior.ExtensionJobStore):
    @classmethod
    def setUpClass(cls):
        for path, expected in PINS.items():
            if hashlib.sha256((prior.parent.helper.ROOT/path).read_bytes()).hexdigest() != expected:
                raise AssertionError('review mutation gate input drift: '+path)
        super().setUpClass()
        cls.original_library = cls.library
        cls.gate_flags = [*cls.job_flags, '-DLX06_EXTENSION_MUTATION_GATE_FIXTURE']
        cls.gate_sources = [str(prior.parent.helper.DRAFT/'test-extension-mutation-gate.c'), *cls.sources[1:]]
        cls.library = cls.h.work/'mutation-gate.so'
        cls.compile([*cls.gate_flags, '-shared', '-fPIC', *cls.gate_sources, '-o', str(cls.library)])
        cls.lib = C.CDLL(str(cls.library), use_errno=True)
        # Exact inherited bindings, without rebuilding or altering the parent.
        old = C.CDLL(str(cls.original_library), use_errno=True)
        bindings = {
            'rki_test_sample': [C.POINTER(prior.parent.Intent)],
            'rki_test_encode': [C.POINTER(prior.parent.Intent), C.c_void_p],
            'rki_test_decode': [C.c_char_p, C.POINTER(prior.parent.Intent)],
            'rki_test_save': [C.c_int, C.c_int, C.c_char_p, C.POINTER(prior.parent.Intent), C.c_int, C.c_int],
            'rki_test_read': [C.c_int, C.c_int, C.c_char_p, C.POINTER(prior.parent.Intent), C.c_int],
            'rkj_test_sample_job': [C.POINTER(prior.parent.Intent), C.POINTER(prior.Job)],
            'rkj_test_encode': [C.POINTER(prior.parent.Intent), C.POINTER(prior.Job), C.c_void_p],
            'rkj_test_decode': [C.c_char_p, C.POINTER(prior.parent.Intent), C.POINTER(prior.Job)],
            'rkj_test_read': [C.c_int, C.c_int, C.c_char_p, C.POINTER(prior.parent.Intent), C.POINTER(prior.Job), C.c_int],
            'rkj_test_save': [C.c_int, C.c_int, C.c_char_p, C.c_char_p,
                             C.POINTER(prior.parent.Intent), C.POINTER(prior.Job), C.c_int, C.c_int],
        }
        for name, args in bindings.items():
            getattr(cls.lib, name).argtypes = args
            # Symbol availability is checked in both the inherited and new TU.
            getattr(old, name)
        cls.lib.rkm_test_run.argtypes = [C.c_int, C.c_int, C.c_char_p, C.c_char_p, C.c_int,
                                        C.c_int, Guard, C.c_void_p, Mutate, C.c_void_p, C.POINTER(Receipt)]
        cls.lib.rkm_test_current.argtypes = [C.POINTER(View)]
        cls.lib.rkm_test_size.restype = C.c_size_t
        cls.gate_runners = []
        for name, extra in [('normal', []), ('sanitized', ['-fsanitize=address,undefined', '-fno-omit-frame-pointer', '-g', '-no-pie'])]:
            runner = cls.h.work/('mutation-gate-'+name)
            cls.compile([*cls.gate_flags, *extra, '-DRKM_NATIVE', *cls.gate_sources, '-o', str(runner)])
            cls.gate_runners.append(runner)
        cls.native_results = []

    @classmethod
    def tearDownClass(cls):
        report = os.environ.get('LX06_MUTATION_GATE_REPORT')
        if report:
            paths = [cls.library, cls.original_library, cls.old_library, *cls.gate_runners,
                     *cls.job_runners, *cls.runners, cls.h.work/'intent-original-helper.generated.h',
                     cls.h.work/'intent-types.generated.h']
            Path(report).write_text(json.dumps(dict(methods=cls.results, compile_commands=cls.commands,
                artifacts={p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in paths},
                native=cls.native_results, sizeof_work=cls.lib.rkm_test_size(),
                fixture_only=True, production_handlers_integrated=False,
                recovery_or_retirement=False), indent=2)+'\n')

    def gate(self, *, operation=1, guard=None, mutate=None, expected=None, present=None):
        if expected is None:
            expected = self.path.read_bytes() if self.path.exists() else b'{}'
        if present is None:
            present = int(self.path.exists())
        errors, calls, checks = [], [], []
        @Guard
        def check(ctx):
            try:
                checks.append(1)
                return 0 if guard is None else guard()
            except BaseException as error:
                errors.append(error)
                return -1
        @Mutate
        def invoke(p, ctx):
            try:
                self.assertEqual(self.lib.rkm_test_current(p), 0)
                calls.append((p.contents.operation, C.string_at(p.contents.script)))
                return 0 if mutate is None else mutate(p)
            except BaseException as error:
                errors.append(error)
                return -1
        receipt = Receipt(*([77]*4))
        rc = self.lib.rkm_test_run(self.dir, self.lock, self.name, expected, present, operation,
                                   check, None, invoke, None, C.byref(receipt))
        if errors:
            raise errors[0]
        self.assertEqual(self.lib.rkm_test_active(), 0)
        return rc, receipt, calls, checks

    def pending(self, version):
        self.assertEqual(self.save(), 0)
        if version == 2:
            self.assertEqual(self.associate(self.path.read_bytes()), 0)

    def test_mutation_all_operations_refuse_v1_v2_without_owner_or_mutator_callback(self):
        for version in (1, 2):
            if self.path.exists():
                self.path.unlink()
            self.pending(version)
            before = self.path.read_bytes()
            for operation in (1, 2, 3):
                rc, receipt, calls, checks = self.gate(operation=operation)
                self.assertEqual((rc, receipt.entered, receipt.refused, receipt.pending_version, calls, checks),
                                 (-2, 0, 1, version, [], []))
                self.assertEqual(self.path.read_bytes(), before)

    def test_mutation_expired_deadline_is_still_pending_never_completion(self):
        self.v.deadline = 1
        self.pending(2)
        before = self.path.read_bytes()
        self.assertEqual(self.gate()[0], -2)
        self.assertEqual(self.path.read_bytes(), before)

    def test_mutation_bad_crc_unknown_version_empty_or_escaped_hex_never_clear(self):
        for encoded in [b'', b'bad', self.encode()[:-2], self.encode().upper(), b'\\u0061'+self.encode()[1:],
                        self.job_encode()[:-2]]:
            self.put(b'{"'+prior.parent.KEY.encode()+b'":"'+encoded+b'"}')
            before = self.path.read_bytes()
            rc, r, calls, checks = self.gate()
            self.assertEqual((rc, r.entered, r.refused, r.pending_version, calls, checks), (-1, 0, 1, -1, [], []))
            self.assertEqual(self.path.read_bytes(), before)

    def test_mutation_malformed_duplicate_nested_embedded_nul_and_oversize_refuse(self):
        for raw in [b'{bad}', b'[]', b'null', b'{"x":"a","x":"b"}', b'{"x":{}}',
                    b'{"x":"a"}\0junk', b'{"x":"'+b'x'*8192+b'"}',
                    b'{"lx06_extension_intent_v1":"bad","lx06_extension_intent_v1":"bad"}']:
            self.put(raw)
            rc, r, calls, _ = self.gate(expected=b'{}' if len(raw)>8192 else raw)
            self.assertEqual((rc, r.entered, r.refused, calls), (-1, 0, 1, []))
            self.assertEqual(self.path.read_bytes(), raw)

    def test_mutation_clean_missing_and_explicit_empty_remain_distinct(self):
        for raw, present in [(None, 0), (b'{}', 1), (b' { "model":"kept", "opaque":"\\u0061" } \n', 1)]:
            if raw is not None:
                self.put(raw)
            rc, r, calls, _ = self.gate()
            self.assertEqual((rc, r.entered, r.result, r.refused, calls), (0, 1, 0, 0, [(1, self.name)]))
            self.assertEqual(self.path.exists(), bool(present))
            if raw is not None:
                self.assertEqual(self.path.read_bytes(), raw)

    def test_mutation_owner_failure_partial_uncertain_results_are_preserved_without_retry(self):
        for operation in (1, 2, 3):
            for result in (-17, 0, 1, 2):
                rc, r, calls, _ = self.gate(operation=operation, mutate=lambda p: result)
                self.assertEqual((rc, r.entered, r.result, len(calls)), (0, 1, result, 1))

    def test_mutation_full_8192_record_remains_whole_and_unchanged(self):
        raw = b'{"opaque":"'+b'x'*(8192-13)+b'"}'
        self.assertEqual(len(raw), 8192)
        self.put(raw)
        self.assertEqual(self.gate()[0], 0)
        self.assertEqual(self.path.read_bytes(), raw)

    def test_mutation_wrong_loaded_bytes_or_presence_refuse_before_owner_guard(self):
        self.put(b'{}')
        for expected, present in [(b'{}', 0), (b'{ }', 1)]:
            rc, r, calls, checks = self.gate(expected=expected, present=present)
            self.assertEqual((rc, r.entered, calls, checks), (-1, 0, [], []))

    def test_mutation_live_unrecorded_responsibility_or_source_refusal_blocks_missing_record(self):
        for denied in (1, -1):
            rc, r, calls, checks = self.gate(guard=lambda: denied)
            self.assertEqual((rc, r.entered, r.refused, calls, len(checks)), (-1, 0, 1, [], 1))
            self.assertFalse(self.path.exists())

    def test_mutation_owner_guard_inserts_pending_or_changes_other_value_then_refuses(self):
        for raw in [b'{"lx06_extension_intent_v1":"bad"}', b'{"model":"changed"}']:
            self.put(b'{}')
            rc, r, calls, _ = self.gate(guard=lambda: self.put(raw) or 0)
            self.assertEqual((rc, r.entered, calls), (-1, 0, []))
            self.assertEqual(self.path.read_bytes(), raw)

    def test_mutation_record_mode_symlink_hardlink_fifo_directory_refuse(self):
        target = self.h.work/'synthetic-target'
        target.write_bytes(b'{}');target.chmod(0o600)
        for kind in ('mode', 'symlink', 'hardlink', 'fifo', 'directory'):
            if kind == 'mode':
                self.put(b'{}');self.path.chmod(0o644)
            elif kind == 'symlink':
                self.path.symlink_to(target)
            elif kind == 'hardlink':
                os.link(target, self.path)
            elif kind == 'fifo':
                os.mkfifo(self.path, 0o600)
            else:
                self.path.mkdir(mode=0o700)
            # Do not read a FIFO in Python: only the original NONBLOCK reader.
            rc, r, calls, _ = self.gate(expected=b'{}', present=1)
            self.assertEqual((rc, r.entered, calls), (-1, 0, []))
            if kind == 'directory':
                self.path.rmdir()
            else:
                self.path.unlink()
        self.assertEqual(target.read_bytes(), b'{}')

    def test_mutation_guard_lock_path_replacement_cannot_cross_into_callback(self):
        def replace():
            (self.h.store/'.lock').rename(self.h.store/'.saved-lock')
            (self.h.store/'.lock').write_bytes(b'')
            (self.h.store/'.lock').chmod(0o600)
            return 0
        rc, r, calls, _ = self.gate(guard=replace)
        self.assertEqual((rc, r.entered, calls), (-1, 0, []))
        (self.h.store/'.lock').unlink()
        (self.h.store/'.saved-lock').rename(self.h.store/'.lock')

    def test_mutation_other_process_cannot_use_own_fd_while_original_lock_is_held(self):
        child = os.fork()
        if child == 0:
            try:
                # Close inherited description; open an independent contender.
                os.close(self.lock)
                contender = os.open(self.h.store/'.lock', os.O_RDWR)
                @Guard
                def allowed(ctx):
                    return 0
                @Mutate
                def forbidden(p, ctx):
                    os._exit(8)
                r = Receipt()
                rc = self.lib.rkm_test_run(self.dir, contender, self.name, b'{}', 0, 1,
                    allowed, None, forbidden, None, C.byref(r))
                os.close(contender)
                os._exit(0 if rc == -1 and not r.entered else 9)
            except BaseException:
                os._exit(10)
        self.assertEqual(os.waitpid(child, 0)[1], 0)
        self.assertEqual(self.gate()[0], 0)

    def test_mutation_invalid_inputs_do_not_enter_or_touch_receipt(self):
        @Guard
        def allowed(ctx):
            return 0
        @Mutate
        def forbidden(p, ctx):
            raise AssertionError('invalid callback')
        for name, expected, present, operation, guard, mutate in [
            (None, b'{}', 0, 1, allowed, forbidden), (b'../x', b'{}', 0, 1, allowed, forbidden),
            (b'x'*65, b'{}', 0, 1, allowed, forbidden), (self.name, None, 0, 1, allowed, forbidden),
            (self.name, b'x'*8193, 0, 1, allowed, forbidden), (self.name, b'{}', 2, 1, allowed, forbidden),
            (self.name, b'{}', 0, 0, allowed, forbidden), (self.name, b'{}', 0, 4, allowed, forbidden),
            (self.name, b'{}', 0, 1, Guard(), forbidden), (self.name, b'{}', 0, 1, allowed, Mutate())]:
            r = Receipt(*([77]*4))
            self.assertLess(self.lib.rkm_test_run(self.dir, self.lock, name, expected, present, operation,
                guard, None, mutate, None, C.byref(r)), 0)
            self.assertEqual([getattr(r, n) for n, _ in r._fields_], [77]*4)
        self.assertLess(self.lib.rkm_test_run(self.dir, self.lock, self.name, b'{}', 0, 1,
            allowed, None, forbidden, None, None), 0)
        for p in (None, C.cast(1, C.POINTER(View))):
            self.assertLess(self.lib.rkm_test_current(p), 0)

    def test_mutation_nested_run_is_inert_and_expired_pointer_is_rejected(self):
        saved = []
        def mutate(p):
            saved.append(C.cast(p, C.c_void_p).value)
            @Guard
            def allowed(ctx):
                return 0
            @Mutate
            def forbidden(v, ctx):
                raise AssertionError('nested callback')
            r = Receipt(*([77]*4))
            self.assertLess(self.lib.rkm_test_run(self.dir, self.lock, self.name, b'{}', 0, 1,
                allowed, None, forbidden, None, C.byref(r)), 0)
            self.assertEqual(r.entered, 77)
            self.assertEqual(self.lib.rkm_test_current(p), 0)
            return 2
        self.assertEqual(self.gate(mutate=mutate)[1].result, 2)
        self.assertLess(self.lib.rkm_test_current(C.cast(saved[0], C.POINTER(View))), 0)

    def test_mutation_modified_view_or_name_latches_current_refusal(self):
        for member in ('operation', 'script', 'current', 'name', 'name_tail'):
            def mutate(p):
                view = p.contents
                if member in ('name', 'name_tail'):
                    at = view.script+(0 if member == 'name' else 64)
                    byte = C.c_ubyte.from_address(at)
                    old = byte.value;byte.value ^= 1
                    self.assertLess(self.lib.rkm_test_current(p), 0)
                    byte.value = old
                else:
                    old = getattr(view, member)
                    setattr(view, member, 0 if member != 'operation' else 3)
                    self.assertLess(self.lib.rkm_test_current(p), 0)
                    setattr(view, member, old)
                self.assertLess(self.lib.rkm_test_current(p), 0)
                return -17
            self.assertEqual(self.gate(mutate=mutate)[1].result, -17)

    def test_mutation_current_rechecks_before_each_synthetic_filesystem_change(self):
        self.put(b'{}')
        def mutate(p):
            self.put(b'{"model":"external"}')
            self.assertLess(self.lib.rkm_test_current(p), 0)
            # Caller returns its own refusal; adapter never rewrites result.
            return -23
        rc, r, calls, _ = self.gate(mutate=mutate)
        self.assertEqual((rc, r.result, len(calls)), (0, -23, 1))
        self.assertEqual(self.path.read_bytes(), b'{"model":"external"}')

    def test_mutation_current_guard_reentry_is_sticky_even_if_guard_returns_clear(self):
        saved = []
        def guard():
            if saved:
                self.assertLess(self.lib.rkm_test_current(saved[0]), 0)
            return 0
        def mutate(p):
            saved.append(p)
            self.assertLess(self.lib.rkm_test_current(p), 0)
            saved.clear()
            self.assertLess(self.lib.rkm_test_current(p), 0)
            return -29
        self.assertEqual(self.gate(guard=guard, mutate=mutate)[1].result, -29)

    def test_mutation_repeated_checks_keep_original_fds_and_lock_owned(self):
        before = len(list(Path('/proc/self/fd').iterdir()))
        identity = tuple((os.fstat(fd).st_dev, os.fstat(fd).st_ino) for fd in (self.dir, self.lock))
        for i in range(60):
            self.assertEqual(self.gate(operation=i%3+1)[0], 0)
        self.assertEqual(len(list(Path('/proc/self/fd').iterdir())), before)
        self.assertEqual(tuple((os.fstat(fd).st_dev, os.fstat(fd).st_ino) for fd in (self.dir, self.lock)), identity)
        child = os.fork()
        if child == 0:
            import fcntl
            try:
                os.close(self.lock)
                fd = os.open(self.h.store/'.lock', os.O_RDWR)
                try:
                    fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
                except BlockingIOError:
                    os._exit(0)
                os._exit(4)
            except BaseException:
                os._exit(5)
        self.assertEqual(os.waitpid(child, 0)[1], 0)

    def test_mutation_native_all_operations_with_original_codecs_and_sanitizers(self):
        for runner in self.gate_runners:
            env = dict(os.environ, ASAN_OPTIONS='detect_leaks=1:halt_on_error=1', UBSAN_OPTIONS='halt_on_error=1')
            result = subprocess.run([str(runner)], capture_output=True, text=True, env=env, timeout=30)
            self.assertEqual(result.returncode, 0, result.stderr+result.stdout)
            self.assertEqual(result.stderr, '')
            self.assertIn('pending=120 corrupt=60 clear=60 retries=0', result.stdout)
            self.native_results.append(dict(binary=runner.name, stdout=result.stdout, stderr=result.stderr,
                                             exit_code=result.returncode, environment={k: env[k] for k in ('ASAN_OPTIONS', 'UBSAN_OPTIONS')}))


if __name__ == '__main__':
    unittest.main()

"""Read new output without acquiring an inode, execution or retirement right."""
import ctypes as C
import errno
import json
import os
import subprocess
import unittest

import test_extension_input_consumption_draft as prior
import test_recognition_extension_exchange_draft as exchange


class View(C.Structure):
    _fields_ = [('running', C.c_void_p), ('event', C.c_void_p), ('length', C.c_size_t),
               ('reported_running', C.c_int), ('exitcode', C.c_int),
               ('values_updated', C.c_int), ('current', C.c_void_p)]


class Receipt(C.Structure):
    _fields_ = [(name, C.c_int) for name in
        ('attempted', 'opened', 'read', 'valid', 'entered', 'observer_result', 'current_failed', 'close_failed')]


Observe = C.CFUNCTYPE(C.c_int, C.POINTER(View), C.c_void_p)


class ExtensionStateSnapshot(prior.ExtensionInputConsumption):
    prepare_file = 'prepare-extension-state-snapshot.py'

    def id(self):
        case = getattr(self, '_snapshot_case', 0)
        return super().id()+(f'.case{case}' if case else '')

    @classmethod
    def compile(cls, command):
        super().compile([*command[:1], '-DLX06_EXTENSION_STATE_SNAPSHOT_FIXTURE', *command[1:]])

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.lib.rkzt_consume.argtypes = [cls.lib.rxrt_current.argtypes[0], Observe, C.c_void_p, C.POINTER(Receipt)]
        cls.lib.rkzt_current.argtypes = [C.POINTER(View)]
        cls.snapshot_runners = []
        for suffix, flags in [('normal', []), ('sanitized', exchange.SANITIZE)]:
            runner = cls.work/('state-snapshot-'+suffix)
            cls.compile([*cls.flags, *flags, '-DRKP_NATIVE', '-DRKU_NATIVE', '-DRKV_NATIVE',
                '-DRKW_NATIVE', '-DRKX_NATIVE', '-DRKY_NATIVE', '-DRKZ_NATIVE', *cls.sources, '-o', str(runner)])
            cls.snapshot_runners.append(runner)

    def setUp(self):
        super().setUp()
        self.lib.rkzt_config(0)

    def output(self, raw=None):
        self.write()
        path = self.cache/'state.json'
        if raw is not None:
            path.write_bytes(raw)
        uid = self.lib.rkp_test_identity(5)
        os.chown(path, uid, uid)
        return path

    def snapshot_stage(self, *, raw=None, before=None, observe=None, after=None, gate=None, fault=0):
        if self.retained()[0]:
            # Independent synthetic cases: all peers/source scopes have ended.
            # Use the complete parent fixture teardown, never a runtime release.
            self.tearDown()
            self.doCleanups()
            self._snapshot_case = getattr(self, '_snapshot_case', 0)+1
            self.setUp()
        receipt = Receipt(*([77]*8))
        errors, seen = [], []
        @Observe
        def observer(v, ctx):
            try:
                self.assertEqual(self.lib.rkzt_current(v), 0)
                seen.append(C.cast(v, C.c_void_p).value)
                return 0 if observe is None else observe(v)
            except BaseException as error:
                errors.append(error)
                return -1
        def consume(p, control, value):
            self.assertEqual(value, 0)
            self.remove_input()
            self.output(raw)
            if before:
                before(p, control)
            self.lib.rkzt_config(fault)
            rc = self.lib.rkzt_consume(p, observer, None, C.byref(receipt))
            if after:
                after(p, control, rc, receipt)
            # consumption_stage's outer callback result is kept separate;
            # snapshot failures must latch the original running phase.
            return rc
        result, granted = self.consumption_stage(after=consume, gate=gate)
        if errors:
            raise errors[0]
        self.assertEqual(self.lib.rkzt_active(), 0)
        self.executed.append(dict(method=self.id(), snapshot_receipt={n: getattr(receipt, n) for n, _ in receipt._fields_},
            observed=len(seen), output_ownership=False, terminal_authority=False))
        return result, receipt, seen

    def rejected(self, **kwargs):
        result, receipt, seen = self.snapshot_stage(**kwargs)
        self.assertEqual((result[0][0][0], receipt.current_failed, receipt.entered, seen), (1, 1, 0, []))
        self.assertEqual(self.lib.rkzt_attempted(), 1)
        self.assert_consumed()
        return receipt

    def test_snapshot_same_owner_original_decoder_temporary_fd(self):
        saved = []
        def observe(p):
            v = p.contents
            self.assertEqual((v.reported_running, v.exitcode, v.values_updated), (0, 0, 0))
            self.assertEqual(json.loads(C.string_at(v.event, v.length)), {'message': 'synthetic output'})
            self.assertEqual(self.outcome()[:4], [1, 1, 0, 0])
            self.assertEqual(self.retained()[:6], [1, 1, 3, 1, 0, 0])
            self.assertEqual(self.lib.rkp_test_audit(), 0)
            saved.append(self.lib.rkp_test_identity(0))
            self.assertEqual(os.fstat(self.retained()[7]).st_nlink, 0)
            return 0
        result, r, seen = self.snapshot_stage(observe=observe)
        self.assertEqual((result[0][0][0], [getattr(r, n) for n, _ in r._fields_]),
                         (0, [1, 1, 1, 1, 1, 0, 0, 0]))
        self.assert_consumed()
        self.assertEqual(self.lib.rkp_test_identity(0), saved[0])
        self.assertNotEqual(os.fstat(self.retained()[7]).st_ino, (self.cache/'state.json').stat().st_ino)
        self.assertLess(self.lib.rkzt_current(C.cast(seen[0], C.POINTER(View))), 0)

    def test_snapshot_reported_values_never_authorize_exit_or_settings(self):
        raw = b'{"running":false,"exit":0,"values_updated":true,"event":{"message":"reported"}}'
        def observe(p):
            self.assertEqual((p.contents.reported_running, p.contents.exitcode, p.contents.values_updated), (0, 0, 1))
            self.assertEqual(self.outcome()[:4], [1, 1, 0, 0])
            self.assertEqual(self.stored_version(), '0002')
            return 0
        self.assertEqual(self.snapshot_stage(raw=raw, observe=observe)[0][0][0][0], 0)
        self.assert_consumed()

    def test_snapshot_requires_consumption_grant_without_attempt(self):
        @Observe
        def forbidden(p, ctx):
            raise AssertionError('not granted')
        def after(p, control, value):
            r = Receipt(*([77]*8))
            self.assertLess(self.lib.rkzt_consume(p, forbidden, None, C.byref(r)), 0)
            self.assertEqual((r.attempted, self.lib.rkzt_attempted()), (77, 0))
        self.assertEqual(self.namespace_stage(after=after)[0][0][0], 0)

    def test_snapshot_forged_reentrant_repeated_expired_views_are_inert(self):
        @Observe
        def forbidden(p, ctx):
            raise AssertionError('unexpected observer')
        def attempt(p):
            r = Receipt(*([77]*8))
            self.assertLess(self.lib.rkzt_consume(p, forbidden, None, C.byref(r)), 0)
            self.assertEqual(r.attempted, 77)
        def before(p, control):
            attempt(C.cast(1, self.lib.rxrt_current.argtypes[0]))
        def observe(p):
            attempt(C.cast(p.contents.running, self.lib.rxrt_current.argtypes[0]))
            self.assertLess(self.lib.rkzt_current(C.cast(1, C.POINTER(View))), 0)
            return 0
        def after(p, control, rc, r):
            attempt(p)
        result, r, seen = self.snapshot_stage(before=before, observe=observe, after=after)
        self.assertEqual((result[0][0][0], r.current_failed), (0, 0))
        self.assertLess(self.lib.rkzt_current(C.cast(seen[0], C.POINTER(View))), 0)

    def test_snapshot_original_initial_state_is_not_new_output(self):
        @Observe
        def forbidden(p, ctx):
            raise AssertionError('initial output')
        def after(p, control, value):
            r = Receipt()
            self.assertLess(self.lib.rkzt_consume(p, forbidden, None, C.byref(r)), 0)
            self.assertEqual((r.attempted, r.opened, r.current_failed), (1, 0, 1))
        self.assertEqual(self.consumption_stage(after=after)[0][0][0][0], 1)
        self.assert_consumed(removed=False)

    def test_snapshot_symlink_fifo_directory_hardlink_rejected_before_open(self):
        for kind in ('symlink', 'fifo', 'directory', 'hardlink'):
            def before(p, control):
                path = self.cache/'state.json'
                if kind == 'hardlink':
                    os.link(path, self.cache/'snapshot-link')
                else:
                    path.unlink()
                    if kind == 'symlink':
                        path.symlink_to('absent')
                    elif kind == 'fifo':
                        os.mkfifo(path, 0o600)
                    else:
                        path.mkdir(mode=0o700)
            try:
                self.assertEqual(self.rejected(before=before).opened, 0)
            finally:
                path = self.cache/'state.json'
                if path.is_dir():
                    path.rmdir()
                (self.cache/'snapshot-link').unlink(missing_ok=True)

    def test_snapshot_exact_uid_gid_mode_required(self):
        for kind in ('uid', 'gid', 'mode', 'setid'):
            def before(p, control):
                path = self.cache/'state.json'
                uid = self.lib.rkp_test_identity(5)
                if kind in ('mode', 'setid'):
                    path.chmod(0o640 if kind == 'mode' else 0o4600)
                else:
                    os.chown(path, 61001 if kind == 'uid' else uid, 61001 if kind == 'gid' else uid)
            self.assertEqual(self.rejected(before=before).opened, 0)

    def test_snapshot_missing_or_incomplete_state_is_no_receipt(self):
        for kind in ('missing', 'state.new'):
            def before(p, control):
                if kind == 'missing':
                    (self.cache/'state.json').unlink()
                else:
                    (self.cache/'state.new').write_bytes(b'foreign')
            try:
                self.assertEqual(self.rejected(before=before).opened, 0)
            finally:
                (self.cache/'state.new').unlink(missing_ok=True)

    def test_snapshot_empty_oversize_or_invalid_whole_document_rejected(self):
        for raw in (b'', b' '*8447, b'{', b'{"running":false,"exit":0,"event":{}}\0',
                    b'{"running":false,"exit":0,"event":{}}{}'):
            self.rejected(raw=raw)

    def test_snapshot_original_decoder_typed_duplicate_unknown_private_checks(self):
        for raw in (b'{"running":"false","exit":0,"event":{}}',
                    b'{"running":false,"running":true,"exit":0,"event":{}}',
                    b'{"running":false,"exit":0,"event":{"private":"synthetic"}}',
                    b'{"running":false,"exit":0,"event":{},"other":1}',
                    b'{"running":false,"exit":0,"event":{},"values_updated":1}'):
            r = self.rejected(raw=raw)
            self.assertEqual((r.read, r.valid), (1, 0))

    def test_snapshot_complete_max_document_and_public_event_bound(self):
        raw = b'{"running":true,"exit":65,"event":{"message":"'+b'a'*2048+b'"}}'
        raw += b' '*(8446-len(raw))
        def observe(p):
            self.assertEqual((p.contents.reported_running, p.contents.exitcode), (1, 65))
            self.assertEqual(json.loads(C.string_at(p.contents.event, p.contents.length))['message'], 'a'*2048)
            self.executed.append(dict(snapshot_owner_host_bytes=self.lib.rkzt_size(), full_arm_budget=False))
            return 0
        result, r, _ = self.snapshot_stage(raw=raw, observe=observe)
        self.assertEqual((result[0][0][0], r.valid), (0, 1))
        self.rejected(raw=raw+b' ')
        self.rejected(raw=b'{"running":true,"exit":0,"event":{"message":"'+b'a'*2049+b'"}}')

    def test_snapshot_read_error_corruption_and_deadline_fail_closed(self):
        for fault in (1, 2, 3):
            r = self.rejected(fault=fault)
            self.assertEqual((r.opened, r.valid), (1, 0 if fault != 3 else 1))
            self.assertEqual(r.read, int(fault == 3))

    def test_snapshot_original_retained_schema_validates_public_values(self):
        raw = b'{"running":false,"exit":0,"event":{"values":{"model":"fresh"}}}'
        result, r, _ = self.snapshot_stage(raw=raw)
        self.assertEqual((result[0][0][0], r.valid), (0, 1))
        for values in (b'{"unknown":"x"}', b'{"credential":"synthetic"}', b'{"model":true}'):
            self.rejected(raw=b'{"running":false,"exit":0,"event":{"values":'+values+b'}}')
        # Existing public-schema validation permits a new dynamic value to be
        # reported; applying it requires the separate original cache transaction.
        result, r, _ = self.snapshot_stage(raw=b'{"running":false,"exit":0,"event":{"values":{"model":"unlisted"}}}')
        self.assertEqual((result[0][0][0], r.valid), (0, 1))
        self.assertEqual(self.stored_version(), '0002')
        self.assertEqual(self.outcome()[:4], [1, 1, 0, 0])

    def test_snapshot_source_revocation_during_original_check_prevents_observation(self):
        def gate():
            if self.lib.rkzt_active():
                self.state('autostart', b'off')
            return True
        try:
            self.rejected(gate=gate)
        finally:
            (self.runtime_policy/'autostart').unlink(missing_ok=True)

    def test_snapshot_original_status_callback_reentry_is_inert(self):
        active, attempts = [], []
        @Observe
        def forbidden(p, ctx):
            raise AssertionError('recursive observation')
        def before(p, control):
            active.append(p)
        def gate():
            if active and self.lib.rkzt_active():
                r = Receipt(*([77]*8))
                attempts.append(self.lib.rkzt_consume(active[0], forbidden, None, C.byref(r)))
                self.assertEqual(r.attempted, 77)
            return True
        self.assertEqual(self.snapshot_stage(before=before, gate=gate)[0][0][0][0], 0)
        self.assertTrue(attempts)
        self.assertTrue(all(rc < 0 for rc in attempts))

    def test_snapshot_output_replacement_during_borrow_latches_closed(self):
        def observe(p):
            self.output()
            self.assertLess(self.lib.rkzt_current(p), 0)
            return 0
        result, r, _ = self.snapshot_stage(observe=observe)
        self.assertEqual((result[0][0][0], r.entered, r.current_failed), (1, 1, 1))
        self.assert_consumed()

    def test_snapshot_inplace_change_and_restore_cannot_reopen_failed_view(self):
        def observe(p):
            path = self.cache/'state.json'
            raw = path.read_bytes()
            path.write_bytes(raw.replace(b'synthetic', b'Synthetic'))
            self.assertLess(self.lib.rkzt_current(p), 0)
            path.write_bytes(raw)
            self.assertLess(self.lib.rkzt_current(p), 0)
            return 0
        result, r, _ = self.snapshot_stage(observe=observe)
        self.assertEqual((result[0][0][0], r.current_failed), (1, 1))

    def test_snapshot_view_and_event_mutation_latches_failure(self):
        for field in ('running', 'event', 'length', 'reported_running', 'exitcode', 'values_updated', 'current', 'bytes'):
            def observe(p):
                v = p.contents
                if field == 'bytes':
                    old = C.string_at(v.event, 1)
                    C.memmove(v.event, b'!', 1)
                else:
                    old = getattr(v, field)
                    setattr(v, field, 1)
                self.assertLess(self.lib.rkzt_current(p), 0)
                if field == 'bytes':
                    C.memmove(v.event, old, 1)
                else:
                    setattr(v, field, old)
                self.assertLess(self.lib.rkzt_current(p), 0)
                return 0
            result, r, _ = self.snapshot_stage(observe=observe)
            self.assertEqual((result[0][0][0], r.current_failed), (1, 1))

    def test_snapshot_source_deadline_and_rpc_remain_shared(self):
        for kind in ('source', 'deadline', 'rpc'):
            def observe(p):
                if kind == 'source':
                    self.state('autostart', b'off')
                elif kind == 'deadline':
                    self.lib.rxb_fault(1, 10000)
                else:
                    for _ in range(512):
                        if self.lib.rkzt_current(p) < 0:
                            break
                    else:
                        self.fail('RPC budget reset')
                self.assertLess(self.lib.rkzt_current(p), 0)
                return 0
            try:
                result, r, _ = self.snapshot_stage(observe=observe)
                self.assertEqual((result[0][0][0], r.current_failed), (1, 1))
                self.assert_consumed()
            finally:
                (self.runtime_policy/'autostart').unlink(missing_ok=True)

    def test_snapshot_observer_failure_and_close_failure_preserve_responsibility(self):
        for fault in (0, 4):
            result, r, _ = self.snapshot_stage(fault=fault, observe=lambda p: -9 if not fault else 0)
            self.assertEqual((result[0][0][0], r.entered, r.current_failed), (1, 1, 1))
            self.assertEqual(r.close_failed, int(fault == 4))
            self.assert_consumed()

    def test_snapshot_root_job_still_requires_complete_source(self):
        self.script.write_bytes(b'# LX06-RUN: root\n'+self.script.read_bytes())
        self.session.load()
        result, r, _ = self.snapshot_stage()
        self.assertEqual((result[0][0][0], r.valid), (0, 1))
        self.assert_consumed()

    def test_snapshot_original_128_rpc_budget_still_closes_and_retains(self):
        self.assertEqual(self.lib.rxb_config(2000, 128), 0)
        def exhaust(p):
            for _ in range(129):
                if self.lib.rkzt_current(p) < 0:
                    return 0
            self.fail('original 128 RPC cap was reset')
        result, r, _ = self.snapshot_stage(observe=exhaust)
        self.assertEqual(result[0][0][0], 1)
        self.assertEqual((self.lib.rxb_value(1), self.lib.rxb_value(2)), (errno.E2BIG, 128))
        self.assertEqual(self.outcome()[:4], [1, 1, 0, 0])
        self.assert_consumed()

    def test_snapshot_native_same_uid_output_original_decoder(self):
        for runner, server in zip(self.snapshot_runners, self.servers):
            with self.session_peer(server=server) as control:
                result = subprocess.run([str(runner), str(self.work)], capture_output=True,
                    text=True, timeout=60, pass_fds=(control.fileno(),), env=dict(os.environ,
                    LX06_SESSION_CONTROL_FD=str(control.fileno()),
                    ASAN_OPTIONS='detect_leaks=1:abort_on_error=1', UBSAN_OPTIONS='halt_on_error=1'))
                self.assertEqual((result.returncode, result.stderr), (0, ''), result.stdout+result.stderr)
                self.assertEqual(result.stdout.count('state_snapshot_cycles=1'), 20)
                self.executed.append(dict(method=self.id(), runner=runner.name, stdout=result.stdout,
                    stderr=result.stderr, exit_code=result.returncode, actual_job_execution=False))


def load_tests(loader, tests, pattern):
    return unittest.TestSuite(ExtensionStateSnapshot(name) for name in
        loader.getTestCaseNames(ExtensionStateSnapshot) if name.startswith('test_snapshot_'))


if __name__ == '__main__':
    unittest.main()

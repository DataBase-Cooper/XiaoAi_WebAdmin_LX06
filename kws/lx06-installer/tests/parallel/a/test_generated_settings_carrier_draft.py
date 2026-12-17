"""Full carrier uses the existing upload parser and SAME named save path."""
import ctypes as C
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import unittest

import test_generated_settings_named_draft as named

DRAFT, Event = named.DRAFT, named.Event
CAP = 1024*1024


class GeneratedSettingsCarrier(unittest.TestCase):
    arguments = staticmethod(named.GeneratedSettingsNamed.arguments)
    encoded = staticmethod(named.GeneratedSettingsNamed.encoded)
    outer = named.GeneratedSettingsNamed.outer
    put = staticmethod(named.GeneratedSettingsNamed.put)
    paths = named.GeneratedSettingsNamed.paths
    save = named.GeneratedSettingsNamed.save
    on_owner = named.GeneratedSettingsNamed.on_owner
    tearDown = named.GeneratedSettingsNamed.tearDown

    # Existing assertions run again THROUGH the new entry with a long carrier.
    test_long_record_budget = named.GeneratedSettingsNamed.test_complete_record_8192_exact_and_overflow_preserves_old_bytes
    test_long_model_context = named.GeneratedSettingsNamed.test_policy_model_callbacks_keep_containing_owner_context
    test_long_reentry = named.GeneratedSettingsNamed.test_reentry_revokes_outer_transaction
    test_long_pending_before_owner = named.GeneratedSettingsNamed.test_pending_v1_v2_and_bad_envelopes_before_owner_and_parse
    test_long_noop_reupload = named.GeneratedSettingsNamed.test_original_noop_reupload_retains_inode_and_user_bytes
    test_long_file_fsync_guard = named.GeneratedSettingsNamed.test_source_changes_after_file_fsync_block_original_rename
    test_long_postcommit_result = named.GeneratedSettingsNamed.test_postcommit_source_change_preserves_original_result
    test_long_original_io_results = named.GeneratedSettingsNamed.test_original_file_fsync_and_rename_failures_preserve_old_record
    test_long_priority_fallback = named.GeneratedSettingsNamed.test_persistent_priority_and_temp_fallback
    test_long_existing_locks = named.GeneratedSettingsNamed.test_missing_owner_lock_and_wake_lock_competition_refuse
    test_long_original_readback = named.GeneratedSettingsNamed.test_named_save_readback_uses_full_generated_defaults_and_original_matcher

    def setUp(self):
        named.GeneratedSettingsNamed.setUp(self)
        self.long_body(128*1024)

    @classmethod
    def setUpClass(cls):
        # Reuse setup and its checked source chain, not its test list.
        for name in ('build', 'run_patch'):
            setattr(cls, name, named.GeneratedSettingsNamed.__dict__[name])
        named.GeneratedSettingsNamed.setUpClass.__func__(cls)
        old = cls.lib
        cls.prior_commands = [*cls.inherited_commands, *cls.commands]
        spec = importlib.util.spec_from_file_location('full_carrier_prepare',
            DRAFT/'prepare-generated-settings-carrier.py')
        cls.preparer = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cls.preparer)
        cls.carrier_dir = cls.work/'carrier'
        cls.carrier = cls.preparer.prepare(cls.carrier_dir)
        cls.run_patch(cls.carrier_dir/cls.carrier['parser_patch'])
        (cls.work/'test-generated-settings-carrier.c').write_bytes(
            (DRAFT/'test-generated-settings-carrier.c').read_bytes())
        cls.flags += [*cls.carrier['flags'], '-I'+str(cls.carrier_dir),
                      '-Wl,--wrap=cfg_parse_script']
        # Generated drivers live below work; quoted includes must still pick
        # the patched private fixture TUs before the original draft sources.
        cls.flags[1:1] = ['-iquote', str(cls.work)]
        cls.sources[1] = str(cls.work/'test-generated-settings-carrier.c')
        cls.commands, cls.runners, cls.outputs, cls.methods = [], [], [], []
        for name, extra in [('carrier.so', ['-shared', '-fPIC', '-Wl,-z,defs']),
                ('carrier-normal', ['-DGENERATED_NAMED_RUNNER']),
                ('carrier-sanitized', ['-DGENERATED_NAMED_RUNNER', '-O1', '-g',
                    '-fsanitize=address,undefined', '-fno-omit-frame-pointer', '-fno-pie', '-no-pie'])]:
            command = [*cls.flags, *extra, *cls.sources, '-o', str(cls.work/name)]
            run = subprocess.run(command, capture_output=True, text=True)
            if run.returncode:
                raise AssertionError(run.stdout+run.stderr)
            cls.commands.append(command)
            if name.endswith('.so'):
                cls.lib = C.CDLL(str(cls.work/name))
            else:
                cls.runners.append(cls.work/name)
        cls.legacy = old
        for name in ('gs_test_config', 'gs_test_stat', 'gs_test_pending', 'gs_test_open',
                     'gs_test_close', 'gs_test_match', 'gs_test_view', 'gs_test_counts',
                     'gs_test_save', 'rr_stat', 'gsn_test_save', 'gsn_test_after'):
            a, b = getattr(old, name), getattr(cls.lib, name)
            b.argtypes, b.restype = a.argtypes, a.restype
        cls.lib.gsc_test_read.argtypes = [C.c_int, C.c_void_p]
        cls.lib.gsc_test_compare.argtypes = [C.c_int]
        cls.lib.decl_test_cfg_size.restype = C.c_size_t
        cls.lib.cfg_parse_script.argtypes = [C.c_void_p, C.c_size_t, C.c_void_p, C.POINTER(C.c_size_t)]

    @classmethod
    def tearDownClass(cls):
        report = os.environ.get('LX06_GENERATED_CARRIER_REPORT')
        if not report:
            return
        dest = Path(report).parent/'generated'
        dest.mkdir(exist_ok=True)
        for parent in (cls.work/'gate', cls.named_dir, cls.carrier_dir):
            target = dest/parent.name
            target.mkdir(exist_ok=True)
            for p in parent.iterdir():
                if p.is_file():
                    (target/p.name).write_bytes(p.read_bytes())
        for name in [*cls.composition['generated_sha256'], 'generated-settings-expected.generated.h',
                     'script-settings.c', 'ctl-config.c', 'ctl-config.h']:
            (dest/name).write_bytes((cls.work/name).read_bytes())
        Path(report).write_text(json.dumps(dict(methods=cls.methods, native=cls.outputs,
            composition=cls.composition, named_composition=cls.named_composition,
            carrier=cls.carrier, commands=cls.commands, inherited_commands=cls.prior_commands,
            artifacts={p.name: hashlib.sha256(p.read_bytes()).hexdigest()
                       for p in [cls.work/'carrier.so', *cls.runners]},
            fixture_only=True, integrated=False), indent=2)+'\n')

    def long_body(self, size=CAP):
        header = self.declaration.header().encode()
        self.body = header+b'exit 0\n'+b'x'*(size-len(header)-7)
        self.assertEqual(len(self.body), size)
        self.put(self.script, self.body)

    def direct(self, data, rc=0, fault=0):
        path = self.case/'direct-input'
        self.put(path, data)
        out = C.create_string_buffer(self.lib.decl_test_cfg_size())
        C.memset(out, 0x5a, C.sizeof(out))
        before = out.raw
        self.lib.decl_test_fault(fault)
        fds = len(os.listdir('/proc/self/fd'))
        with path.open('r+b') as source:
            source.seek(7)
            self.assertEqual(self.lib.gsc_test_read(source.fileno(), out), rc)
            self.assertEqual(source.tell(), 7)
            if rc:
                self.assertEqual(out.raw, before)
        self.assertEqual(len(os.listdir('/proc/self/fd')), fds)
        self.lib.decl_test_fault(0)
        return out

    def test_complete_one_mib_script_four_original_transactions(self):
        self.long_body()
        original = self.script.read_bytes()
        for op in range(4):
            self.lib.gs_test_config(0, 0, Event())
            self.save(op)
            self.assertEqual(self.lib.gs_test_stat(0), 1)
            self.assertEqual(self.lib.gs_test_stat(1), 4)
            self.assertEqual(self.script.read_bytes(), original)
            self.assertEqual(json.loads(self.record.read_bytes())['opaque'], 'kept')

    def test_old_full_file_limit_fails_new_preserves_same_record_and_matcher(self):
        self.long_body(65537)
        raw = self.record.read_bytes()
        out = C.c_void_p(1)
        with self.script.open('rb') as source:
            self.assertEqual(self.legacy.gs_test_open(source.fileno(), raw, len(raw),
                self.fields, len(self.fields), self.candidates, len(self.candidates), C.byref(out)), -2)
            self.assertEqual(out.value, 1)
            self.assertEqual(self.lib.gs_test_open(source.fileno(), raw, len(raw),
                self.fields, len(self.fields), self.candidates, len(self.candidates), C.byref(out)), 0)
        try:
            counts, used = (C.c_size_t*4)(), C.c_size_t()
            self.assertEqual(self.lib.gs_test_counts(out, counts, C.byref(used)), 0)
            self.assertEqual(list(counts), [280, 280, 224, 292])
            for scope in range(4):
                result = named.prior.prior.Recognition()
                self.assertEqual(self.lib.gs_test_match(out, scope, '点播晴天'.encode(), C.byref(result)), 0)
                self.assertEqual(result.status, 2)
                self.assertEqual(result.match.vars[0].value, '晴天'.encode())
        finally:
            self.lib.gs_test_close(out)
        self.assertEqual(self.record.read_bytes(), raw)

    def test_total_script_limit_exact_and_plus_one_atomic(self):
        self.long_body()
        self.save(3)
        raw = self.record.read_bytes()
        self.script.write_bytes(self.body+b'x')
        self.lib.gs_test_config(0, 0, Event())
        self.save(1, rc=-1)
        self.assertEqual(self.lib.gs_test_stat(0), 0)
        self.assertEqual(self.record.read_bytes(), raw)
        self.direct(b'exit 0\n'+b'x'*(CAP-7))
        self.direct(b'exit 0\n'+b'x'*(CAP-6), rc=-2)

    def test_declaration_64k_exact_plus_one_and_body_separation(self):
        header = self.declaration.header().encode()
        header += b'#'+b'x'*(65536-len(header)-2)+b'\n'
        self.assertEqual(len(header), 65536)
        self.put(self.script, header+b'exit 0\n'+b'x'*80000)
        self.save(3)
        self.put(self.script, header+b'\nexit 0\n'+b'x'*80000)
        raw = self.record.read_bytes()
        self.lib.gs_test_config(0, 0, Event())
        self.save(1, rc=-1)
        self.assertEqual(self.record.read_bytes(), raw)

    def test_opaque_body_does_not_become_declarations_or_utf8_header(self):
        header = self.declaration.header().encode()
        body = b'exit 0\n\x00\xff\xfe\r\n# LX06-LOCAL-CHANNEL: wrong\n'
        self.put(self.script, header+body+b'x'*80000)
        self.save(3)
        self.direct(header+b'# invalid \xff\nexit 0\n', rc=-1)
        self.direct(header+b'# missing newline', rc=-1)

    def test_long_header_verifier_and_pending_flow_still_refuse_atomically(self):
        original, before = self.body, self.record.read_bytes()
        for changed in (original.replace(b'# LX06-LOCAL-CHANNEL:', b'# LX06-LOCAL-CHANNEL: wrong|', 1),
                        '# LX06-QISHUI-CTL: 流程测试 => flow:fixture\n'.encode()+original):
            self.put(self.script, changed)
            self.lib.gs_test_config(0, 0, Event())
            self.save(1, rc=-1)
            self.assertEqual(self.record.read_bytes(), before)

    def test_full_carrier_same_upload_parser_cfg_bytes_and_extent(self):
        for raw in (b'', b'exit 0\n\xff', self.body,
                    self.declaration.header().encode()+b'exit 0\n'+b'x'*80000,
                    b'# comment\r\nexit 0\r\n', b'# missing newline', b'# bad \xff\nexit 0\n'):
            path = self.case/'differential'
            self.put(path, raw)
            with path.open('rb') as source:
                self.assertEqual(self.lib.gsc_test_compare(source.fileno()), 0)

    def test_original_io_short_eintr_and_read_failure_atomicity(self):
        raw = self.declaration.header().encode()+b'exit 0\n'+b'x'*80000
        for mode in (1, 2):
            self.direct(raw, fault=mode)
        for mode in (3, 4, 5, 6, 7, 8, 9):
            self.direct(raw, rc=-1, fault=mode)

    def test_reader_allocation_failures_preserve_output(self):
        raw = self.declaration.header().encode()+b'exit 0\n'+b'x'*80000
        for mode in (101, 102):
            self.direct(raw, rc=-2, fault=mode)

    def test_reader_rejects_nonregular_and_bad_fd_without_output(self):
        out = C.create_string_buffer(self.lib.decl_test_cfg_size())
        C.memset(out, 0x5a, C.sizeof(out))
        before = out.raw
        for fd in (-1, os.open(self.case, os.O_RDONLY|os.O_DIRECTORY)):
            try:
                self.assertEqual(self.lib.gsc_test_read(fd, out), -1)
                self.assertEqual(out.raw, before)
            finally:
                if fd >= 0:
                    os.close(fd)

    def test_long_tail_mutation_on_each_original_guard_refuses(self):
        self.long_body()
        for at in range(1, 5):
            self.put(self.script, self.body)
            before = self.record.read_bytes()
            def mutate():
                with self.script.open('r+b') as source:
                    source.seek(-1, 2)
                    source.write(b'y')
            self.on_owner(mutate, at)
            self.save(1, rc=-1)
            self.assertEqual(self.record.read_bytes(), before)

    def test_named_catalog_combined_two_mib_budget_not_raised(self):
        self.long_body()
        peer = self.persistent/'peer.sh'
        self.put(peer, b'exit 0\n'+b'x'*(CAP-7))
        before = self.record.read_bytes()
        self.save(1, rc=-1)  # target + peer + temporary copies exceed 2MiB
        self.assertEqual(self.record.read_bytes(), before)
        for p in self.temporary.iterdir():
            p.unlink()
        self.lib.gs_test_config(0, 0, Event())
        self.save(3)  # exactly 2MiB complete scripts, records are separately bounded

    def test_native_long_carrier_transactions_and_io_sanitized(self):
        self.long_body()
        for binary in self.runners:
            run = subprocess.run([str(binary), *self.paths()], capture_output=True, timeout=60,
                env=dict(os.environ, ASAN_OPTIONS='detect_leaks=1:halt_on_error=1', UBSAN_OPTIONS='halt_on_error=1'))
            self.assertEqual(run.returncode, 0, run.stdout+run.stderr)
            self.assertEqual(run.stderr, b'')
            self.outputs.append(dict(binary=binary.name, stdout=run.stdout.decode()))

    def test_materializer_rejects_drift_existing_and_symlink_destinations(self):
        for destination in (self.carrier_dir, Path('/var/tmp/forbidden-carrier')):
            with self.assertRaises(ValueError):
                self.preparer.prepare(destination)
        link = self.work/'carrier-link'
        link.symlink_to(self.carrier_dir, target_is_directory=True)
        with self.assertRaises(ValueError):
            self.preparer.prepare(link/'new')
        name = next(iter(self.preparer.PINS))
        pin = self.preparer.PINS[name]
        destination = self.work/'refused-carrier'
        try:
            self.preparer.PINS[name] = '0'*64
            with self.assertRaises(ValueError):
                self.preparer.prepare(destination)
        finally:
            self.preparer.PINS[name] = pin
        self.assertFalse(destination.exists())

    def test_missing_fixture_guard_refuses_compilation(self):
        flags = [f for f in self.flags if f != '-DLX06_GENERATED_SETTINGS_CARRIER_FIXTURE']
        run = subprocess.run([*flags, '-fsyntax-only', *self.sources], capture_output=True)
        self.assertNotEqual(run.returncode, 0)
        self.assertIn(b'full carrier is fixture-only', run.stderr)


if __name__ == '__main__':
    unittest.main()

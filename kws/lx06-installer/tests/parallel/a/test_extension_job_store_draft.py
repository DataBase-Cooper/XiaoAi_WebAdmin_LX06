"""Offline storage half only: original record transition, no same-call gate proof."""
import ctypes as C
import hashlib
import json
import os
from pathlib import Path
import struct
import subprocess
import zlib

import test_extension_intent_store_draft as parent

PINS = {
    'docs/plan/parallel-evidence/a/settings-draft/extension-intent-store.inc':
        '70feb726a8beebc52afbd78e1ae74289a4d77fb45cac10c850c3ba5362c30b35',
    'docs/plan/parallel-evidence/a/settings-draft/test-extension-intent-store.c':
        '885292bb48d201ed5766bf959e382595dbc33c939d0ac4cbf683a52639d797ef',
    'kws/lx06-installer/tests/parallel/a/test_extension_intent_store_draft.py':
        '127b5216ca44f3f03bc4936a3ebb04b8efcf0480ee1348e82a3dc0ba44931452',
}


class Job(C.Structure):
    _fields_ = [('pid', C.c_int64), ('ticks', C.c_uint64), ('rss', C.c_uint64),
                ('uid', C.c_uint32), ('members', C.c_uint32), ('name', C.c_char*65)]


class ExtensionJobStore(parent.ExtensionIntentStore):
    @classmethod
    def setUpClass(cls):
        for path, expected in PINS.items():
            assert hashlib.sha256((parent.helper.ROOT/path).read_bytes()).hexdigest() == expected, 'review job-store input drift: '+path
        super().setUpClass()
        cls.old_library = cls.library
        cls.job_sources = [str(parent.helper.DRAFT/'test-extension-job-store.c'), *cls.sources[1:]]
        cls.job_flags = [*cls.flags, '-DLX06_EXTENSION_JOB_STORE_FIXTURE']
        cls.library = cls.h.work/'job-store.so'
        cls.compile([*cls.job_flags, '-shared', '-fPIC', *cls.job_sources, '-o', str(cls.library)])
        cls.lib = C.CDLL(str(cls.library), use_errno=True)
        cls.lib.rki_test_sample.argtypes = [C.POINTER(parent.Intent)]
        cls.lib.rki_test_encode.argtypes = [C.POINTER(parent.Intent), C.c_void_p]
        cls.lib.rki_test_decode.argtypes = [C.c_char_p, C.POINTER(parent.Intent)]
        cls.lib.rki_test_save.argtypes = [C.c_int, C.c_int, C.c_char_p, C.POINTER(parent.Intent), C.c_int, C.c_int]
        cls.lib.rki_test_read.argtypes = [C.c_int, C.c_int, C.c_char_p, C.POINTER(parent.Intent), C.c_int]
        cls.lib.rkj_test_sample_job.argtypes = [C.POINTER(parent.Intent), C.POINTER(Job)]
        cls.lib.rkj_test_encode.argtypes = [C.POINTER(parent.Intent), C.POINTER(Job), C.c_void_p]
        cls.lib.rkj_test_decode.argtypes = [C.c_char_p, C.POINTER(parent.Intent), C.POINTER(Job)]
        cls.lib.rkj_test_read.argtypes = [C.c_int, C.c_int, C.c_char_p, C.POINTER(parent.Intent), C.POINTER(Job), C.c_int]
        cls.lib.rkj_test_save.argtypes = [C.c_int, C.c_int, C.c_char_p, C.c_char_p,
                                         C.POINTER(parent.Intent), C.POINTER(Job), C.c_int, C.c_int]
        cls.job_runners = []
        for name, extra in [('normal', []), ('sanitized', ['-fsanitize=address,undefined', '-fno-omit-frame-pointer', '-g', '-no-pie'])]:
            runner = cls.h.work/('job-store-'+name)
            cls.compile([*cls.job_flags, *extra, '-DRKJ_NATIVE', *cls.job_sources, '-o', str(runner)])
            cls.job_runners.append(runner)

    @classmethod
    def tearDownClass(cls):
        report = os.environ.get('LX06_JOB_STORE_REPORT')
        if report:
            Path(report).write_text(json.dumps(dict(methods=cls.results, compile_commands=cls.commands,
                artifacts={p.name: hashlib.sha256(p.read_bytes()).hexdigest()
                           for p in [cls.library, cls.old_library, *cls.job_runners, *cls.runners]},
                fixture_only=True, original_same_call_gate_integrated=False), indent=2)+'\n')

    def setUp(self):
        super().setUp()
        self.job = Job();self.lib.rkj_test_sample_job(C.byref(self.v), C.byref(self.job))

    def intent_record(self):
        self.assertEqual(self.save(), 0)
        return self.path.read_bytes()

    def associate(self, expected, limit=0, fault=0):
        return self.lib.rkj_test_save(self.dir, self.lock, self.name, expected,
                                      C.byref(self.v), C.byref(self.job), limit, fault)

    def job_encode(self):
        out = C.create_string_buffer(8193)
        self.assertEqual(self.lib.rkj_test_encode(C.byref(self.v), C.byref(self.job), out), 0)
        return out.value

    def job_read(self, limit=0):
        v = parent.Intent();job = Job()
        C.memset(C.byref(v), 0xa5, C.sizeof(v));C.memset(C.byref(job), 0xa5, C.sizeof(job))
        before = (bytes(v), bytes(job))
        rc = self.lib.rkj_test_read(self.dir, self.lock, self.name, C.byref(v), C.byref(job), limit)
        if rc != 1:
            self.assertEqual((bytes(v), bytes(job)), before)
        return rc, v, job

    def bad_job_decode(self, encoded):
        v = parent.Intent();job = Job()
        C.memset(C.byref(v), 0xa5, C.sizeof(v));C.memset(C.byref(job), 0xa5, C.sizeof(job))
        before = (bytes(v), bytes(job))
        self.assertLess(self.lib.rkj_test_decode(encoded, C.byref(v), C.byref(job)), 0)
        self.assertEqual((bytes(v), bytes(job)), before)

    def test_job_association_preserves_all_original_bytes_outside_value(self):
        self.put(b' { "model" : "custom", "opaque":"synthetic_\\u0061" } \n')
        before = self.intent_record()
        self.assertEqual(self.associate(before), 0)
        after = self.path.read_bytes()
        self.assertEqual(after.replace(self.job_encode(), self.encode()), before)
        rc, v, job = self.job_read()
        self.assertEqual((rc, bytes(v), bytes(job)), (1, bytes(self.v), bytes(self.job)))
        self.assertEqual(self.read()[0], -1)  # old reader fails closed on v2
        self.assertEqual(self.save(), 1)
        self.assertEqual(self.associate(before), 1)
        self.assertEqual(self.associate(after), 1)  # even exact same job is not a no-op
        self.assertEqual(self.path.read_bytes(), after)

    def test_job_version2_reuses_exact_v1_binary_with_full_ticks_and_crc(self):
        raw = bytes.fromhex(self.job_encode().decode())
        inner = bytes.fromhex(self.encode().decode())
        self.assertEqual(raw[:8], b'LXEI\0\2\0\0')
        self.assertEqual(struct.unpack('>IH', raw[8:14]), (len(raw), len(inner)))
        self.assertEqual(raw[14:14+len(inner)], inner)
        self.assertEqual(struct.unpack('>IQI', raw[-20:-4]), (2**31-1, 2**64-1, 61031))
        self.assertEqual(struct.unpack('>I', raw[-4:])[0], zlib.crc32(raw[:-4]))

    def test_job_codec_rejects_all_truncations_versions_lengths_crc_and_inner_damage(self):
        encoded = self.job_encode()
        for i in range(len(encoded)):
            self.bad_job_decode(encoded[:i])
        raw = bytearray.fromhex(encoded.decode())
        for offset, value in [(5, 3), (7, 1), (11, 1), (13, 0), (19, 2), (14, 0),
                              (len(raw)-20, 255), (len(raw)-5, 255)]:
            bad = raw.copy();bad[offset] = value
            bad[-4:] = struct.pack('>I', zlib.crc32(bad[:-4]))
            self.bad_job_decode(bad.hex().encode())
        for bad in [encoded.upper(), encoded+b'00', b' '+encoded, b'x'+encoded[1:]]:
            self.bad_job_decode(bad)

    def test_job_invalid_or_untrimmed_identity_never_changes_output_or_record(self):
        before = self.intent_record();original = bytes(self.job)
        for mutate in [lambda j: setattr(j, 'pid', 1), lambda j: setattr(j, 'pid', 2**31),
                       lambda j: setattr(j, 'ticks', 0), lambda j: setattr(j, 'uid', 0),
                       lambda j: setattr(j, 'uid', 61032), lambda j: setattr(j, 'rss', 1),
                       lambda j: setattr(j, 'members', 1), lambda j: setattr(j, 'name', b'other'),
                       lambda j: setattr(C.c_ubyte.from_address(C.addressof(j)+Job.name.offset+64), 'value', 1)]:
            self.job = Job.from_buffer_copy(original);mutate(self.job)
            out = C.create_string_buffer(b'untouched', 8193);prior = out.raw
            self.assertLess(self.lib.rkj_test_encode(C.byref(self.v), C.byref(self.job), out), 0)
            self.assertEqual(out.raw, prior)
            self.assertEqual(self.associate(before), 1)
            self.assertEqual(self.path.read_bytes(), before)

    def test_job_explicit_root_uid_policy_matches_original_selector(self):
        self.v.start.flags |= 8;self.job.uid = 0
        before = self.intent_record()
        self.assertEqual(self.associate(before), 0)
        self.assertEqual(self.job_read()[2].uid, 0)
        self.job.uid = 61000
        out = C.create_string_buffer(8193)
        self.assertLess(self.lib.rkj_test_encode(C.byref(self.v), C.byref(self.job), out), 0)

    def test_job_transition_requires_exact_original_record_and_canonical_intent(self):
        before = self.intent_record()
        self.v.keeper.ticks -= 1
        self.assertEqual(self.associate(before), 1)
        self.v.keeper.ticks += 1
        changed = before.replace(b'{', b'{ ', 1);self.put(changed)
        self.assertEqual(self.associate(before), 1)
        self.assertEqual(self.path.read_bytes(), changed)
        self.put(b'{}');self.assertEqual(self.associate(b'{}'), 1)
        self.assertEqual(self.path.read_bytes(), b'{}')

    def test_job_entire_record_boundary_includes_new_envelope_and_keeps_user_values(self):
        initial = self.intent_record()
        added = len(self.job_encode())-len(self.encode())
        self.path.unlink()
        for over, result in [(0, 0), (1, 1)]:
            base = b'{"opaque":"'+b'x'*(8192-added-len(initial)-12+over)+b'",'+initial[1:]
            self.assertEqual(len(base)+added, 8192+over)
            self.put(base);self.assertEqual(self.associate(base), result)
            if result:
                self.assertEqual(self.path.read_bytes(), base)
            else:
                self.assertEqual(self.path.stat().st_size, 8192)

    def test_job_precommit_write_fsync_rename_guard_faults_keep_pending_v1(self):
        before = self.intent_record()
        for limit, fault in [(0, 1), (0, 3), (0, 4), (0, 6), (1, 0), (2, 0)]:
            self.assertEqual(self.associate(before, limit, fault), 1)
            self.assertEqual(self.path.read_bytes(), before)
            self.assertEqual(self.read()[0], 1)
        self.assertEqual(self.associate(before, fault=5), 0)

    def test_job_directory_fsync_uncertain_readback_does_not_grant_replay(self):
        before = self.intent_record()
        self.assertEqual(self.associate(before, fault=2), 2)
        after = self.path.read_bytes()
        self.assertEqual(self.job_read()[0], 1)
        self.assertEqual(self.associate(before), 1)
        self.assertEqual(self.associate(after), 1)
        self.assertEqual(self.save(), 1)
        self.assertEqual(self.path.read_bytes(), after)

    def test_job_guard_record_and_lock_replacement_are_rechecked(self):
        before = self.intent_record()
        self.assertEqual(self.associate(before, limit=-2), 1)
        self.assertEqual(self.path.read_bytes(), b'{"model":"external"}')
        self.put(before)
        try:
            self.assertEqual(self.associate(before, limit=-3), 1)
            self.assertEqual(self.path.read_bytes(), before)
        finally:
            (self.h.store/'.lock').unlink();(self.h.store/'.saved-lock').rename(self.h.store/'.lock')

    def test_job_reopen_guard_change_and_lock_replacement_preserve_outputs(self):
        before = self.intent_record();self.assertEqual(self.associate(before), 0)
        after = self.path.read_bytes()
        self.assertEqual(self.job_read(-2)[0], -1)
        self.put(after)
        try:
            self.assertEqual(self.job_read(-3)[0], -1)
        finally:
            (self.h.store/'.lock').unlink();(self.h.store/'.saved-lock').rename(self.h.store/'.lock')

    def test_job_wrong_or_escaped_carrier_is_corrupt_never_absent(self):
        self.assertEqual(self.job_read()[0], 0)
        for raw in [b'[]', b'null', b'{bad}', b'{"'+parent.KEY.encode()+b'":"bad"}',
                    b'{"'+parent.KEY.encode()+b'":"\\u0034'+self.job_encode()[1:]+b'"}']:
            self.put(raw);self.assertEqual(self.job_read()[0], -1)
            self.assertEqual(self.associate(raw), 1)
            self.assertEqual(self.path.read_bytes(), raw)
        # A valid v1 is not a v2 observation, but it IS the permitted forward
        # transition input when the caller supplies original same-call proof.
        raw = b'{"'+parent.KEY.encode()+b'":"'+self.encode()+b'"}'
        self.put(raw);self.assertEqual(self.job_read()[0], -1)
        self.assertEqual(self.associate(raw), 0)

    def test_job_lost_caller_result_reopens_in_separate_process_without_authority(self):
        before = self.intent_record()
        writer = ('import ctypes as C,os,sys;sys.path.insert(0,sys.argv[1]);'
                  'from test_extension_job_store_draft import Job;'
                  'from test_extension_intent_store_draft import Intent;'
                  'lib=C.CDLL(sys.argv[2]);v=Intent();j=Job();lib.rki_test_sample(C.byref(v));'
                  'lib.rkj_test_sample_job(C.byref(v),C.byref(j));'
                  'assert lib.rkj_test_save(int(sys.argv[3]),int(sys.argv[4]),sys.argv[5].encode(),'
                  'bytes.fromhex(sys.argv[6]),C.byref(v),C.byref(j),0,0)==0;os._exit(77)')
        args = [str(Path(__file__).parent), str(self.library), str(self.dir), str(self.lock),
                self.name.decode(), before.hex()]
        lost = subprocess.run(['python3', '-c', writer, *args], pass_fds=(self.dir, self.lock),
                               capture_output=True, text=True, timeout=10)
        self.assertEqual((lost.returncode, lost.stdout, lost.stderr), (77, '', ''))
        reader = ('import ctypes as C,sys;sys.path.insert(0,sys.argv[1]);'
                  'from test_extension_job_store_draft import Job;'
                  'from test_extension_intent_store_draft import Intent;'
                  'lib=C.CDLL(sys.argv[2]);v=Intent();j=Job();'
                  'assert lib.rkj_test_read(int(sys.argv[3]),int(sys.argv[4]),sys.argv[5].encode(),'
                  'C.byref(v),C.byref(j),0)==1;assert j.pid==2**31-1 and j.ticks==2**64-1')
        read = subprocess.run(['python3', '-c', reader, *args], pass_fds=(self.dir, self.lock),
                               capture_output=True, text=True, timeout=10)
        self.assertEqual((read.returncode, read.stdout, read.stderr), (0, '', ''))
        self.assertEqual(self.associate(before), 1)

    def test_job_native_original_store_with_sanitizers(self):
        for runner in self.job_runners:
            run = subprocess.run([str(runner)], capture_output=True, text=True, timeout=30,
                env=dict(os.environ, ASAN_OPTIONS='detect_leaks=1:abort_on_error=1', UBSAN_OPTIONS='halt_on_error=1'))
            self.assertEqual((run.returncode, run.stderr), (0, ''), run.stdout+run.stderr)
            self.assertIn('cycles=24 durable=8 uncertain=8 rejected=8 replay=0', run.stdout)
            self.results.append(dict(runner=runner.name, stdout=run.stdout, stderr=run.stderr, exit_code=run.returncode))

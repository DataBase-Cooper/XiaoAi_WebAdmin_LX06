"""Real original settings transaction, private synthetic Linux filesystem only."""
import ctypes as C
import fcntl
import hashlib
import json
import os
from pathlib import Path
import struct
import subprocess
import unittest
import zlib

import test_ctl_helper_draft as helper

KEY = 'lx06_extension_intent_v1'


class Keeper(C.Structure):
    _fields_ = [('pid', C.c_int64), ('ticks', C.c_uint64), ('uid', C.c_uint32)]


class Request(C.Structure):
    _fields_ = [(n, C.c_uint32) for n in ('magic', 'action', 'flags', 'argc', 'timeout', 'reserved')]
    _fields_ += [('name', C.c_char * 65), ('argv', (C.c_char * 512) * 16)]


class Intent(C.Structure):
    _fields_ = [('version', C.c_uint32), ('deadline', C.c_int64), ('keeper', Keeper), ('start', Request)]


class ExtensionIntentStore(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.commands = []
        helper.CtlHelper.setUpClass()
        cls.addClassCleanup(helper.CtlHelper.tearDownClass)
        cls.h = helper.CtlHelper
        (cls.h.work/'intent-original-helper.generated.h').write_bytes((cls.h.work/'script-settings.c').read_bytes())
        # Extract existing type definitions byte for byte, rather than define a
        # second snapshot ABI or serialize a native structure layout.
        pins = {
            'extension-intent.inc': 'f92c581e3160bf0a0ccff7a66254e1852e5306ed54bb4b9ecfecd00f77454566',
            'keeper-instance.inc': 'abf8eb1ff42cccb292c1a94f0af2d9e5cfa8421c73c4c522f8e7234614792d9f',
        }
        pieces = []
        for name, symbol in (('keeper-instance.inc', 'lk_instance'), ('extension-intent.inc', 'rkd_intent')):
            raw = (helper.DRAFT/name).read_bytes()
            if pins[name]:
                assert hashlib.sha256(raw).hexdigest() == pins[name], 'review intent snapshot drift'
            text = raw.decode().replace('\r\n', '\n')
            start = text.index('struct '+symbol+' {')
            pieces.append(text[start:text.index('};', start)+2])
        (cls.h.work/'intent-types.generated.h').write_text('\n'.join(pieces)+'\n')
        cls.source = helper.DRAFT/'test-extension-intent-store.c'
        cls.flags = [*cls.h.flags, '-DLX06_EXTENSION_INTENT_STORE_FIXTURE',
                     '-I'+str(cls.h.work), '-I'+str(helper.ROOT/'kws/lx06-installer/hooks/robust'),
                     '-Wl,--wrap=fsync', '-Wl,--wrap=write', '-Wl,--wrap=renameat']
        cls.sources = [str(cls.source), *cls.h.sources[1:]]
        cls.library = cls.h.work/'intent-store.so'
        cls.compile([*cls.flags, '-shared', '-fPIC', *cls.sources, '-o', str(cls.library)])
        cls.lib = C.CDLL(str(cls.library), use_errno=True)
        cls.lib.rki_test_sample.argtypes = [C.POINTER(Intent)]
        cls.lib.rki_test_encode.argtypes = [C.POINTER(Intent), C.c_void_p]
        cls.lib.rki_test_decode.argtypes = [C.c_char_p, C.POINTER(Intent)]
        cls.lib.rki_test_save.argtypes = [C.c_int, C.c_int, C.c_char_p, C.POINTER(Intent), C.c_int, C.c_int]
        cls.lib.rki_test_read.argtypes = [C.c_int, C.c_int, C.c_char_p, C.POINTER(Intent), C.c_int]
        cls.runners = []
        for name, extra in [('normal', []), ('sanitized', ['-fsanitize=address,undefined', '-fno-omit-frame-pointer', '-g', '-no-pie'])]:
            runner = cls.h.work/('intent-store-'+name)
            cls.compile([*cls.flags, *extra, '-DRKI_NATIVE', *cls.sources, '-o', str(runner)])
            cls.runners.append(runner)
        cls.results = []

    @classmethod
    def compile(cls, command):
        result = subprocess.run(command, capture_output=True, text=True)
        if result.returncode:
            raise AssertionError(result.stderr)
        cls.commands.append(command)

    @classmethod
    def tearDownClass(cls):
        report = os.environ.get('LX06_INTENT_STORE_REPORT')
        if report:
            Path(report).write_text(json.dumps(dict(methods=cls.results, compile_commands=cls.commands,
                artifacts={p.name: hashlib.sha256(p.read_bytes()).hexdigest()
                           for p in [cls.library, *cls.runners, cls.h.work/'intent-types.generated.h',
                                     cls.h.work/'intent-original-helper.generated.h']},
                fixture_only=True, production_phase_integrated=False), indent=2)+'\n')

    def setUp(self):
        self.v = Intent();self.lib.rki_test_sample(C.byref(self.v))
        self.name = (hashlib.sha256(self.id().encode()).hexdigest()[:20]+'.sh').encode()
        self.path = self.h.store/(self.name.decode()+'.json')
        self.dir = os.open(self.h.store, os.O_RDONLY | os.O_DIRECTORY)
        self.lock = os.open(self.h.store/'.lock', os.O_WRONLY | os.O_CREAT, 0o600)
        fcntl.flock(self.lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        self.addCleanup(os.close, self.dir)
        self.addCleanup(os.close, self.lock)

    def tearDown(self):
        self.results.append(dict(method=self.id()))

    def put(self, raw):
        self.path.write_bytes(raw);self.path.chmod(0o600)

    def save(self, limit=0, fault=0):
        return self.lib.rki_test_save(self.dir, self.lock, self.name, C.byref(self.v), limit, fault)

    def read(self, limit=0):
        out = Intent();C.memset(C.byref(out), 0xa5, C.sizeof(out));before = bytes(out)
        rc = self.lib.rki_test_read(self.dir, self.lock, self.name, C.byref(out), limit)
        if rc != 1:
            self.assertEqual(bytes(out), before)
        return rc, out

    def encode(self, v=None):
        out = C.create_string_buffer(8193)
        self.assertEqual(self.lib.rki_test_encode(C.byref(v or self.v), out), 0)
        return out.value

    def decode_bad(self, raw):
        out = Intent();C.memset(C.byref(out), 0xa5, C.sizeof(out));before = bytes(out)
        self.assertLess(self.lib.rki_test_decode(raw, C.byref(out)), 0)
        self.assertEqual(bytes(out), before)

    def test_codec_is_big_endian_versioned_exact_full_u64_and_not_host_padding(self):
        raw = bytes.fromhex(self.encode().decode())
        self.assertEqual(raw[:8], b'LXEI\0\1\0\0')
        self.assertEqual(struct.unpack('>I', raw[8:12])[0], len(raw))
        self.assertEqual(struct.unpack('>QIQI', raw[12:36]), (2**63-1, 2**31-1, 2**64-1, 0))
        self.assertEqual(struct.unpack('>I', raw[-4:])[0], zlib.crc32(raw[:-4]))
        out = Intent()
        self.assertEqual(self.lib.rki_test_decode(self.encode(), C.byref(out)), 0)
        self.assertEqual(bytes(out), bytes(self.v))
        # Changes to native padding do not leak into the encoded record.
        padded = Intent.from_buffer_copy(bytes(self.v))
        C.cast(C.byref(padded), C.POINTER(C.c_ubyte))[4] = 0x7f
        self.assertEqual(self.encode(padded), self.encode())

    def test_codec_corruption_truncation_extra_bytes_noncanonical_hex_are_atomic(self):
        encoded = self.encode()
        for raw in [b'', encoded[:-1], encoded[:-2], encoded+b'00', b'f'+encoded[1:],
                    encoded.upper(), b' '+encoded, encoded[:24]+b'xx'+encoded[26:]]:
            with self.subTest(raw_length=len(raw)):
                self.decode_bad(raw)
        body = bytearray.fromhex(encoded.decode())
        # CRC-correct malformed version/reserved/length/deadline/argc/string length.
        for offset, value in [(5, 2), (7, 1), (11, 1), (12, 255), (51, 17), (60, 255)]:
            bad = body.copy();bad[offset] = value
            bad[-4:] = struct.pack('>I', zlib.crc32(bad[:-4]))
            self.decode_bad(bad.hex().encode())

    def test_codec_rejects_bad_identity_flags_tail_utf8_and_oversize_without_output(self):
        for mutate in [lambda v: setattr(v, 'version', 2), lambda v: setattr(v, 'deadline', 0),
                       lambda v: setattr(v.keeper, 'pid', 0), lambda v: setattr(v.keeper, 'uid', 1),
                       lambda v: setattr(v.keeper, 'ticks', 0), lambda v: setattr(v.start, 'flags', 32),
                       lambda v: setattr(v.start, 'reserved', 1), lambda v: setattr(v.start, 'argc', 17),
                       lambda v: setattr(v.start, 'name', b'-'),
                       lambda v: setattr(C.c_ubyte.from_address(C.addressof(v)+Intent.start.offset+Request.name.offset+64), 'value', 1),
                       lambda v: setattr(C.c_ubyte.from_address(C.addressof(v)+Intent.start.offset+Request.argv.offset+511), 'value', 1),
                       lambda v: setattr(v.start.argv[0], 'value', b'\xff'),
                       lambda v: setattr(v.start.argv[5], 'value', b'hidden')]:
            v = Intent.from_buffer_copy(bytes(self.v));mutate(v)
            out = C.create_string_buffer(b'untouched', 8193);before = out.raw
            self.assertLess(self.lib.rki_test_encode(C.byref(v), out), 0)
            self.assertEqual(out.raw, before)
        self.v.start.argc = 16
        for row in self.v.start.argv:
            row.value = b'x'*511
        out = C.create_string_buffer(8193)
        self.assertLess(self.lib.rki_test_encode(C.byref(self.v), out), 0)

    def test_real_store_preserves_raw_escaped_existing_fields_and_reopens(self):
        raw = b' { "model" : "custom", "opaque":"synthetic_\\u0061", "lx06_ctl_v1":"{}" } \n'
        self.put(raw)
        self.assertEqual(self.save(), 0)
        stored = self.path.read_bytes()
        self.assertTrue(stored.startswith(raw[:raw.rindex(b'}')]))
        self.assertTrue(stored.endswith(b'} \n'))
        self.assertEqual(json.loads(stored)[KEY], self.encode().decode())
        self.assertEqual(self.read()[0], 1)
        self.assertEqual(bytes(self.read()[1]), bytes(self.v))
        before = self.path.read_bytes()
        self.assertEqual(self.save(), 1)  # even identical pending intent
        self.v.keeper.ticks -= 1
        self.assertEqual(self.save(), 1)
        self.assertEqual(self.path.read_bytes(), before)

    def test_missing_is_distinct_from_corrupt_and_no_decode_resets_responsibility(self):
        self.assertEqual(self.read()[0], 0)
        for raw in [b'{bad}', b'[]', b'null', b'1', b'"text"', b'{"'+KEY.encode()+b'":"bad"}',
                    b'{"'+KEY.encode()+b'":"","'+KEY.encode()+b'":""}']:
            self.put(raw);before = self.path.read_bytes()
            self.assertEqual(self.read()[0], -1)
            self.assertEqual(self.save(), 1)
            self.assertEqual(self.path.read_bytes(), before)

    def test_entire_record_8192_limit_keeps_old_values_and_never_splits(self):
        overhead = len(json.dumps({KEY: self.encode().decode()}, separators=(',', ':')))-1
        for size, result in [(8192-overhead, 0), (8193-overhead, 1)]:
            raw = b'{"opaque":"'+b'x'*(size-13)+b'"}'
            self.assertEqual(len(raw), size)
            self.put(raw)
            self.assertEqual(self.save(), result)
            if result:
                self.assertEqual(self.path.read_bytes(), raw)
            else:
                self.assertEqual(self.path.stat().st_size, 8192)

    def test_write_file_fsync_rename_and_guard_failures_keep_old_record(self):
        for limit, fault in [(0, 1), (0, 3), (0, 4), (0, 6), (1, 0), (2, 0)]:
            self.put(b'{"model":"old"}')
            self.assertEqual(self.save(limit, fault), 1)
            self.assertEqual(self.path.read_bytes(), b'{"model":"old"}')
            self.assertFalse(list(self.h.store.glob('.'+self.name.decode()+'.*.new')))

    def test_original_writer_handles_eintr_without_a_second_transaction(self):
        self.assertEqual(self.save(fault=5), 0)
        self.assertEqual(bytes(self.read()[1]), bytes(self.v))

    def test_reopen_detects_record_replaced_during_guard_and_keeps_output_atomic(self):
        self.assertEqual(self.save(), 0)
        self.assertEqual(self.read(-2)[0], -1)
        self.assertEqual(self.path.read_bytes(), b'{"model":"external"}')

    def test_writer_and_reopen_recheck_lock_after_the_guard_returns(self):
        lock = self.h.store/'.lock';saved = self.h.store/'.saved-lock'
        self.put(b'{"model":"old"}')
        try:
            self.assertEqual(self.save(limit=-3), 1)
            self.assertEqual(self.path.read_bytes(), b'{"model":"old"}')
        finally:
            lock.unlink();saved.rename(lock)
        self.assertEqual(self.save(), 0)
        try:
            self.assertEqual(self.read(-3)[0], -1)
        finally:
            lock.unlink();saved.rename(lock)

    def test_escaped_envelope_and_unknown_version_are_corrupt_not_absent(self):
        encoded = self.encode().decode()
        for value in ['\\u0034'+encoded[1:], encoded.upper()]:
            self.put(('{"'+KEY+'":"'+value+'"}').encode())
            self.assertEqual(self.read()[0], -1)
            self.assertEqual(self.save(), 1)

    def test_directory_fsync_uncertain_reopen_presence_does_not_authorize_retry(self):
        self.put(b'{"model":"old"}')
        self.assertEqual(self.save(fault=2), 2)
        before = self.path.read_bytes()
        self.assertEqual(self.read()[0], 1)
        self.assertEqual(self.save(), 1)
        self.assertEqual(self.path.read_bytes(), before)

    def test_lost_caller_result_separate_process_reopens_without_replay(self):
        writer = ('import ctypes as C,os,sys; '
                  'sys.path.insert(0,sys.argv[1]); '
                  'from test_extension_intent_store_draft import Intent; '
                  'lib=C.CDLL(sys.argv[2]);v=Intent();lib.rki_test_sample(C.byref(v)); '
                  'assert lib.rki_test_save(int(sys.argv[3]),int(sys.argv[4]),'
                  'sys.argv[5].encode(),C.byref(v),0,0)==0;os._exit(77)')
        args = [str(Path(__file__).parent), str(self.library), str(self.dir), str(self.lock), self.name.decode()]
        lost = subprocess.run(['python3', '-c', writer, *args],
            pass_fds=(self.dir, self.lock), capture_output=True, text=True, timeout=10)
        self.assertEqual((lost.returncode, lost.stdout, lost.stderr), (77, '', ''))
        script = ('import ctypes as C,sys; '
                  'sys.path.insert(0,sys.argv[1]); '
                  'from test_extension_intent_store_draft import Intent; '
                  'lib=C.CDLL(sys.argv[2]);out=Intent(); '
                  'assert lib.rki_test_read(int(sys.argv[3]),int(sys.argv[4]),'
                  'sys.argv[5].encode(),C.byref(out),0)==1')
        result = subprocess.run(['python3', '-c', script, *args],
            pass_fds=(self.dir, self.lock), capture_output=True, text=True, timeout=10)
        self.assertEqual((result.returncode, result.stdout, result.stderr), (0, '', ''))
        self.assertEqual(self.save(), 1)

    def test_read_guard_recheck_and_original_lock_identity_reject(self):
        self.assertEqual(self.save(), 0)
        self.assertEqual(self.read(2)[0], -1)
        lock_path = self.h.store/'.lock';old = self.h.store/'.held-lock'
        lock_path.rename(old)
        try:
            fd = os.open(lock_path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600);os.close(fd)
            self.assertEqual(self.read()[0], -1)
            self.assertEqual(self.save(), 1)
        finally:
            lock_path.unlink();old.rename(lock_path)

    def test_store_symlink_hardlink_modes_and_preexisting_temp_are_preserved(self):
        other = self.h.work/'foreign-synthetic'
        other.write_bytes(b'{"model":"foreign"}');other.chmod(0o600)
        self.path.symlink_to(other)
        self.assertEqual(self.save(), 1);self.assertEqual(self.read()[0], -1)
        self.path.unlink();os.link(other, self.path)
        self.assertEqual(self.save(), 1);self.assertEqual(self.read()[0], -1)
        self.path.unlink();self.put(b'{"model":"old"}');self.path.chmod(0o644)
        self.assertEqual(self.save(), 1);self.assertEqual(self.read()[0], -1)
        self.path.chmod(0o600)
        temp = self.h.store/('.'+self.name.decode()+'.'+str(os.getpid())+'.new')
        temp.write_bytes(b'foreign temp');temp.chmod(0o600)
        self.assertEqual(self.save(), 1)
        self.assertEqual(temp.read_bytes(), b'foreign temp')
        self.assertEqual(other.read_bytes(), b'{"model":"foreign"}')

    def test_original_lock_blocks_competing_process(self):
        code = ('import os,fcntl,sys;f=os.open(sys.argv[1],os.O_WRONLY);'
                'fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)')
        result = subprocess.run(['python3', '-c', code, str(self.h.store/'.lock')], capture_output=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(self.save(), 0)

    def test_native_real_store_normal_and_sanitizers(self):
        for runner in self.runners:
            result = subprocess.run([str(runner)], capture_output=True, text=True, timeout=15,
                env=dict(os.environ, ASAN_OPTIONS='detect_leaks=1:abort_on_error=1', UBSAN_OPTIONS='halt_on_error=1'))
            self.assertEqual((result.returncode, result.stderr), (0, ''), result.stdout+result.stderr)
            self.assertIn('cycles=16 durable=8 uncertain=8 replay=0', result.stdout)
            self.results.append(dict(runner=runner.name, stdout=result.stdout, stderr=result.stderr,
                                     exit_code=result.returncode))


if __name__ == '__main__':
    unittest.main()

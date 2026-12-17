"""Offline pure-C signature arithmetic versus real official SDK fixture vectors.

No network/registration/account/browser data or SDK init method is used. Run
under an isolated network namespace when auditing the complete subprocess tree.
"""
import ctypes as c
import json
from pathlib import Path
import subprocess
import tempfile
import unittest

HERE = Path(__file__).resolve().parent


class Bytes(c.Structure):
    _fields_ = [('data', c.c_void_p), ('bytes', c.c_size_t)]


class Input(c.Structure):
    _fields_ = [(name, Bytes) for name in ('device', 'version', 'kp', 'values', 'sacsft', 'timestamp', 'body')]


class Output(c.Structure):
    _fields_ = [('sign', c.c_char * 45), ('body_sign', c.c_char * 45)]


class SecurityArithmetic(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temporary = tempfile.TemporaryDirectory(prefix='qw-sign-contract-')
        cls.library = Path(cls.temporary.name) / 'sign.so'
        subprocess.run(['gcc', '-std=c11', '-O1', '-g', '-fPIC', '-shared',
            '-fsanitize=undefined', '-fno-sanitize-recover=all', '-Wall', '-Wextra', '-Werror',
            str(HERE / 'qianwen-security-sign.c'), '-lcrypto', '-o', str(cls.library)], check=True)
        cls.lib = c.CDLL(str(cls.library))
        cls.sign = cls.lib.qw_security_sign
        cls.sign.argtypes = [c.POINTER(Input), c.POINTER(Output)]
        cls.sign.restype = c.c_int
        cls.vectors = json.loads((HERE / 'official-arithmetic-vectors.json').read_text())
        assert cls.vectors['kind'] == 'official-sdk-arithmetic-only' and not cls.vectors['network']
        assert cls.vectors['sdk_sha256'] == 'ca861f0343fa9692b7824afd37bbcb11383b843655b3ddc4427693aae2da1825'

    @classmethod
    def tearDownClass(cls):
        cls.temporary.cleanup()

    def input(self, record):
        buffers = {key: c.create_string_buffer(record[key].encode('utf8')) for key, _ in Input._fields_}
        item = Input(*(Bytes(c.cast(buffers[key], c.c_void_p), len(record[key].encode('utf8')))
                       for key, _ in Input._fields_))
        return item, buffers

    def test_official_get_auth_data_vectors(self):
        for vector in self.vectors['cases']:
            with self.subTest(case=vector['name']):
                item, retain = self.input(vector); out = Output()
                self.assertEqual(self.sign(c.byref(item), c.byref(out)), 0)
                self.assertEqual(out.sign.decode(), vector['sign'])
                self.assertEqual(out.body_sign.decode(), vector['body_sign'])

    def test_absent_optional_user_hash_and_data(self):
        import base64, hashlib, hmac
        vector = dict(self.vectors['cases'][0], kp='', values='', body='')
        item, retain = self.input(vector); item.kp.data = None; item.values.data = None; item.body.data = None
        out = Output()
        self.assertEqual(self.sign(c.byref(item), c.byref(out)), 0)
        expected = hmac.new((vector['sacsft'] + ':' + vector['timestamp']).encode(),
                            (vector['device'] + vector['version']).encode(), hashlib.sha256).digest()
        self.assertEqual(out.sign.decode(), base64.b64encode(expected).decode())
        self.assertEqual(out.body_sign, b'')

    def test_bounds_null_and_timestamp_reject_without_outputs(self):
        vector = self.vectors['cases'][0]
        limits = dict(device=256, version=32, kp=1024, values=8192, sacsft=1024, timestamp=20, body=65536)
        for key, maximum in limits.items():
            with self.subTest(field=key):
                item, retain = self.input(vector); getattr(item, key).bytes = maximum + 1
                out = Output(); c.memset(c.byref(out), 65, c.sizeof(out))
                self.assertEqual(self.sign(c.byref(item), c.byref(out)), -1)
                self.assertEqual(bytes(out), bytes(c.sizeof(out)))
                item, retain = self.input(vector); getattr(item, key).data = None
                self.assertEqual(self.sign(c.byref(item), c.byref(out)), -1)
        for key in ('device', 'version', 'sacsft', 'timestamp'):
            item, retain = self.input(vector); getattr(item, key).bytes = 0; out = Output()
            self.assertEqual(self.sign(c.byref(item), c.byref(out)), -1)
        for timestamp in ('1900000000x', '-1', '1\n', ' 1'):
            item, retain = self.input(dict(vector, timestamp=timestamp)); out = Output()
            self.assertEqual(self.sign(c.byref(item), c.byref(out)), -1)
        self.assertEqual(self.sign(None, c.byref(Output())), -1)
        item, retain = self.input(vector)
        self.assertEqual(self.sign(c.byref(item), None), -1)

    def test_body_exact_bytes_and_parameter_order_are_not_normalized(self):
        vector = self.vectors['cases'][0]
        results = []
        for change in ({}, {'body':vector['body'] + ' '}, {'values':'other-order' + vector['values']}):
            item, retain = self.input(dict(vector, **change)); out = Output()
            self.assertEqual(self.sign(c.byref(item), c.byref(out)), 0); results.append(out.sign)
        self.assertEqual(len(set(results)), 3)

    def test_all_bounds_accepted_together_with_independent_digest(self):
        import base64, hashlib, hmac
        vector = dict(device='d'*256, version='v'*32, kp='k'*1024,
                      values='a'*8192, sacsft='s'*1024, timestamp='1'*20,
                      body='b'*65536)
        item, retain = self.input(vector); out = Output()
        self.assertEqual(self.sign(c.byref(item), c.byref(out)), 0)
        key = (vector['sacsft'] + ':' + vector['timestamp']).encode()
        digest = lambda data: base64.b64encode(hmac.new(key, data, hashlib.sha256).digest()).decode()
        body_sign = digest(vector['body'].encode())
        canonical = ''.join(vector[key] for key in ('device', 'version', 'kp', 'values')) + body_sign
        self.assertEqual(out.body_sign.decode(), body_sign)
        self.assertEqual(out.sign.decode(), digest(canonical.encode()))


if __name__ == '__main__':
    unittest.main()

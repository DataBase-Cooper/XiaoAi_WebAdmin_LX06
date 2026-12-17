import base64
import copy
import json
import os
from pathlib import Path
import subprocess
import struct
import tempfile
import unittest
import zlib


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'runtime/model-adapter/experiments/mijia-home-inventory/mijia-home-inventory.c'
JSON = ROOT / 'runtime/doubao/src'


def snapshot():
    page = lambda cursor, rows, more, **fields: {
        'home_id': 11, 'start_did': cursor,
        'reply': {'code': 0, 'result': {'device_info': rows, 'has_more': more, **fields}},
    }
    return {
        'home_id': '11',
        'homes': {'code': 0, 'result': {
            'homelist': [{'id': 11, 'roomlist': [{'name': '客厅', 'dids': ['device-a']},
                                                {'name': '卧室', 'dids': ['device-b']}]}],
            'share_home_list': [{'id': 12, 'roomlist': [{'name': '另一家庭', 'dids': ['device-c']}]}],
        }},
        'pages': [
            page('', [{'did': 'device-a', 'name': '灯', 'isOnline': True,
                       'token': 'fixture-secret-a'}], True, max_did='device-a'),
            page('device-a', [{'did': 'device-b', 'name': '卧室灯', 'isOnline': False},
                              {'did': 'device-c', 'name': '温度计'}], False),
        ],
    }


class MijiaInventory(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        arm = os.environ.get('LX06_MI_HOME_ARM')
        if arm:
            cls.command = ['qemu-arm', arm]
            return
        tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        exe = Path(tmp.name) / 'inventory'
        subprocess.run(['gcc', '-O2', '-Wall', '-Wextra', '-Werror', '-DXZ_JSON_MAX_TOKENS=8192',
                        '-I', str(JSON), SOURCE, JSON / 'json.c', '-o', exe], check=True)
        cls.command = [exe]

    def run_snapshot(self, data, mode='normalize'):
        if not isinstance(data, bytes):
            data = json.dumps(data, ensure_ascii=False).encode()
        return subprocess.run([*self.command, mode], input=data, capture_output=True, timeout=4)

    def test_homophone_lookup_requires_a_unique_capable_full_name(self):
        names = 'LX06-HOME-1\n书房台灯\ton,off\t-\t-\tonline\n客厅洞灯\ton,off\t-\t-\tonline\n'
        def lookup(rows, name, action):
            return subprocess.run([*self.command, 'resolve-name', name, action],
                                  input=rows.encode(), capture_output=True, timeout=4)
        match = lookup(names, '书房抬灯', 'on')
        self.assertEqual(match.returncode, 0)
        self.assertTrue(match.stdout.decode().startswith('书房台灯\t'))
        self.assertEqual(lookup(names, '书房抬灯', 'temperature').returncode, 1)
        self.assertEqual(lookup(names + '书房苔灯\ton\t-\t-\tonline\n', '书房抬灯', 'on').returncode, 3)

    def test_merges_only_the_selected_home_and_emits_no_credentials(self):
        result = self.run_snapshot(snapshot())
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.decode().splitlines(), [
            'LX06-HOME-1', '客厅灯	none	-	-	online',
            '卧室灯\tnone\t-\t-\toffline', '温度计\tnone\t-\t-\tunknown',
        ])

    def test_incomplete_or_mixed_home_never_returns_partial_catalog(self):
        bad_cases = []
        base = snapshot()
        bad_cases.append({**base, 'pages': base['pages'][:1]})
        for key, value in [('home_id', 12), ('start_did', 'wrong'), ('reply', {'code': 401})]:
            candidate = copy.deepcopy(base)
            candidate['pages'][1][key] = value
            bad_cases.append(candidate)
        cycle = copy.deepcopy(base)
        cycle['pages'][1]['reply']['result'].update(has_more=True, max_did='device-a')
        bad_cases.append(cycle)
        for data in bad_cases:
            with self.subTest(data=data):
                result = self.run_snapshot(data)
                self.assertNotEqual(result.returncode, 0)
                self.assertEqual(result.stdout, b'')

    def test_rejects_control_characters_and_does_not_truncate(self):
        for invalid in ('温度\t计', '温度' + chr(0) + '计', '计' * 33):
            data = snapshot()
            data['pages'][1]['reply']['result']['device_info'][1]['name'] = invalid
            result = self.run_snapshot(data)
            self.assertNotEqual(result.returncode, 0)
            self.assertEqual(result.stdout, b'')
        result = self.run_snapshot(b' ' * (192 * 1024 + 1))
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(result.stdout, b'')

    def test_qr_uses_provider_image_and_rejects_non_provider_urls(self):
        start = b'&&&START&&&{"location":"https://account.xiaomi.com/fe/service/login?sid=mijia"}'
        result = self.run_snapshot(start, 'qr-location')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn(b'/longPolling/loginUrl?sid=mijia&', result.stdout)
        image = 'https://account.xiaomi.com/pass/qr/login?image=example'
        r = {'code': 0, 'qr': image, 'lp': 'https://c3.lp.account.xiaomi.com/lp/s?poll=internal'}
        result = self.run_snapshot(r, 'qr-session')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.decode().strip(), image)
        for bad in (image.replace('xiaomi.com', 'xiaomi.com.example.org'), image + '\"\nverbose'):
            result = self.run_snapshot({**r, 'qr': bad}, 'qr-session')
            self.assertNotEqual(result.returncode, 0)
            self.assertEqual(result.stdout, b'')

    def test_qr_png_is_bounded_and_truncated_image_is_rejected(self):
        def chunk(name, data):
            return struct.pack('>I', len(data)) + name + data + struct.pack('>I', zlib.crc32(name + data))

        sig = bytes([137, 80, 78, 71, 13, 10, 26, 10])
        image = sig + chunk(b'IHDR', struct.pack('>IIBBBBB', 160, 160, 8, 0, 0, 0, 0))
        image += chunk(b'IDAT', zlib.compress(bytes(160 * 161))) + chunk(b'IEND', b'')
        result = self.run_snapshot(image, 'qr-png')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(base64.b64decode(json.loads(result.stdout)['qr'], validate=True), image)
        for bad in (image[:-5], image + b'junk', image + b'x' * 4608):
            result = self.run_snapshot(bad, 'qr-png')
            self.assertNotEqual(result.returncode, 0)
            self.assertEqual(result.stdout, b'')


if __name__ == '__main__':
    unittest.main()

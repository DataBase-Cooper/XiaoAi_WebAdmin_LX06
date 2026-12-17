"""Compressed clients are inspected as data: no deployment shell is executed."""
import gzip
import hashlib
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'scripts'))
from sanitize_script_payloads import sanitize_payloads, payload_groups, decode
from replace_script_payload import replace_payload


def script(raw):
    packed = gzip.compress(raw, mtime=0)
    lines = []
    for i in range(0, len(packed), 11):
        octal = ''.join('\\%03o' % v for v in packed[i:i+11])
        lines.append("printf '" + octal + "' >> \"$WORK/xz_client.gz\"")
    digest = hashlib.sha256(raw).hexdigest()
    return ('#!/bin/sh\nXZ_CLIENT_SHA256=' + digest + '\n' + '\n'.join(lines) +
            '\n# checksum reference: ' + digest + '\n').encode()


class EmbeddedPayloadTest(unittest.TestCase):
    def test_url_redaction_preserves_offsets_updates_all_hashes_and_is_idempotent(self):
        endpoint = b'wss://private.example.invalid/long-private-connection/default'
        raw = b'ELF-header\0' + endpoint + b'\0code-after-url'
        source = script(raw)
        result, count = sanitize_payloads(source, {endpoint})
        self.assertEqual(count, 1)
        client = decode(payload_groups(result)[b'$WORK/xz_client.gz'])
        self.assertEqual(len(client), len(raw))
        self.assertTrue(client.endswith(b'\0code-after-url'))
        self.assertNotIn(endpoint, client)
        self.assertIn(b'wss://invalid.invalid/\0', client)
        self.assertNotIn(hashlib.sha256(raw).hexdigest().encode(), result)
        self.assertEqual(result.count(hashlib.sha256(client).hexdigest().encode()), 2)
        self.assertEqual(sanitize_payloads(result, {endpoint}), (result, 0))

    def test_non_url_secret_is_rejected_without_executing_upload(self):
        with tempfile.TemporaryDirectory() as td:
            marker = Path(td)/'must-not-exist'
            source = script(b'client\0secret-test-value-123\0') + ('\ntouch "' + str(marker) + '"\n').encode()
            with self.assertRaises(ValueError):
                sanitize_payloads(source, {b'secret-test-value-123'})
            self.assertFalse(marker.exists())

    def test_replacing_client_retains_outer_settings_and_matches_payload_hash(self):
        source = script(b'old-client') + b"\nexport XZ_BARGE_ANY='0'\n"
        new = b'new-client\0XZ_INPUT_GAIN_DB\0'
        result = replace_payload(source, b'$WORK/xz_client.gz', new)
        self.assertEqual(decode(payload_groups(result)[b'$WORK/xz_client.gz']), new)
        self.assertEqual(result.count(hashlib.sha256(new).hexdigest().encode()), 2)
        self.assertIn(b"export XZ_BARGE_ANY='0'", result)
        self.assertEqual(replace_payload(result, b'$WORK/xz_client.gz', new), result)


if __name__ == '__main__':
    unittest.main()

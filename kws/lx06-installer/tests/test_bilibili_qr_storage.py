"""Exercise first-login storage using simulated Bilibili QR responses."""

import json
import os
from pathlib import Path
import stat
import subprocess
import tempfile
import unittest


SCRIPT = (Path(__file__).resolve().parents[1] /
          'runtime/music-provider/qr-lite/bilibili-qr.sh')
NEW_LOGIN = b'DedeUserID=42; SESSDATA=fixture-session'


class BilibiliQrStorage(unittest.TestCase):
    def setUp(self):
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.root = Path(scratch.name)
        self.data = self.root / 'data'
        self.data.mkdir(mode=0o755)
        self.app = self.data / 'lx06'
        self.app.mkdir(mode=0o755)
        self.accounts = self.app / 'music-accounts'
        self.account = self.accounts / 'bilibili'
        self.command('curl', '''#!/bin/sh
while [ "$#" -gt 0 ]; do
    if [ "$1" = -D ]; then headers=$2; shift; fi
    shift
done
IFS= read -r url
case "$url" in
    */generate*) printf '%s\\n' '{"code":0,"data":{"url":"https://account.bilibili.com/h5/account-h5/auth/scan-web?qrcode_key=fixture","qrcode_key":"fixture"}}';;
    */poll*)
        printf 'Set-Cookie: SESSDATA=fixture-session; Domain=.bilibili.com\\r\\nSet-Cookie: DedeUserID=42; Domain=.bilibili.com\\r\\n' >"$headers"
        printf '{"code":0,"data":{"code":%s}}\\n' "$QR_STATE";;
    *) exit 1;;
esac
''')
        self.command('jsonfilter', '''#!/usr/bin/env python3
import json, sys
value = json.load(sys.stdin)
for key in sys.argv[2].split('.')[1:]:
    value = value[key]
print(value)
''')
        self.command('qr-png', '#!/bin/sh\nIFS= read -r url\nprintf "iVBORw0KGgoAAAAAAAAAAAA=\\n"\n')
        self.command('sleep', '#!/bin/sh\nexit 0\n')
        self.runner = self.root / 'login.sh'
        source = SCRIPT.read_text(encoding='utf-8').replace('/data', str(self.data))
        self.runner.write_text(source.replace('/usr/bin/curl', str(self.root / 'curl')), encoding='utf-8')

    def command(self, name, contents):
        path = self.root / name
        path.write_text(contents, encoding='utf-8')
        path.chmod(0o755)

    def run_login(self, state='0', *, events=False):
        env = dict(os.environ, PATH=f'{self.root}:{os.environ["PATH"]}', QR_STATE=state)
        result = subprocess.run(['sh', str(self.runner), str(self.root / 'qr-png')],
                                env=env, capture_output=True, text=True, timeout=10)
        rows = [json.loads(line) for line in result.stdout.splitlines()]
        return result.returncode, rows if events else [row['message'] for row in rows]

    def assert_saved(self):
        self.assertEqual(stat.S_IMODE(self.accounts.stat().st_mode), 0o700)
        self.assertEqual(stat.S_IMODE(self.account.stat().st_mode), 0o600)
        self.assertEqual(self.account.read_bytes(), NEW_LOGIN)
        self.assertEqual(list(self.accounts.iterdir()), [self.account])

    def test_missing_directory_is_created_and_first_scan_saves(self):
        code, messages = self.run_login()
        self.assertEqual(code, 0, messages)
        self.assertEqual(messages[-1], '哔哩哔哩登录成功。')
        self.assert_saved()

    def test_oversized_and_malformed_qr_keep_one_valid_link_event(self):
        for payload in ('iVBORw0KGgo' + 'A' * 9000 + '=', 'iVBORw0KGgoAA!AAAAAA='):
            with self.subTest(length=len(payload)):
                self.command('qr-png', '#!/bin/sh\nprintf "%s\\n" ' + payload + '\n')
                code, events = self.run_login(events=True)
                self.assertEqual(code, 0)
                self.assertEqual(len(events), 2)
                self.assertNotIn('qr', events[0])
                self.assertTrue(events[0]['link'].startswith('https://account.bilibili.com/'))
        self.assert_saved()

    def test_legacy_directory_is_repaired_and_refresh_remains_private(self):
        self.accounts.mkdir(mode=0o755)
        self.account.write_text('previous-session')
        self.account.chmod(0o600)
        code, messages = self.run_login()
        self.assertEqual(code, 0, messages)
        self.assert_saved()

    def test_expired_qr_preserves_existing_account(self):
        self.accounts.mkdir(mode=0o700)
        self.account.write_text('previous-session')
        self.account.chmod(0o600)
        code, messages = self.run_login('86038')
        self.assertEqual(code, 1)
        self.assertEqual(messages[-1], '二维码已过期，请重新登录。')
        self.assertEqual(self.account.read_text(), 'previous-session')

    def test_symlink_account_directory_is_refused_before_showing_qr(self):
        outside = self.root / 'outside'
        outside.mkdir(mode=0o755)
        self.accounts.symlink_to(outside)
        self.assertEqual(self.run_login(), (1, ['账号存储权限不正确。']))
        self.assertEqual(list(outside.iterdir()), [])
        self.assertEqual(stat.S_IMODE(outside.stat().st_mode), 0o755)

    def test_symlink_credential_does_not_modify_other_files(self):
        outside = self.root / 'other-credential'
        outside.write_text('keep')
        self.accounts.mkdir(mode=0o700)
        self.account.symlink_to(outside)
        self.assertEqual(self.run_login(), (1, ['账号存储权限不正确。']))
        self.assertEqual(outside.read_text(), 'keep')

    def test_writable_parent_is_refused_before_creation(self):
        self.app.chmod(0o777)
        self.assertEqual(self.run_login(), (1, ['账号存储权限不正确。']))
        self.assertFalse(self.accounts.exists())


if __name__ == '__main__':
    unittest.main()

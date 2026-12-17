"""Run the real first-bind publishing function against controlled OTA replies."""
from pathlib import Path
import os
import subprocess
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]
class BindingLogTest(unittest.TestCase):
    def test_first_binding_bound_and_network_error_messages(self):
        source=(ROOT.parent/'webdeploy166/xz_watch.sh.tpl').read_text()
        begin=source.index('publish_bind_code() {')
        function=source[begin:source.index('\n}\n',begin)+3]
        with tempfile.TemporaryDirectory() as td:
            folder=Path(td);(folder/'mac').write_text('00:11:22:33:44:55\n')
            (folder/'client_id').write_text('11111111-2222-3333-4444-555555555555\n')
            curl=folder/'curl';curl.write_text('#!/bin/sh\ncat "$FIXTURE_OTA"\n');curl.chmod(0o755)
            function=function.replace('/sys/class/net/wlan0/address',str(folder/'mac'))
            script=folder/'probe.sh'
            script.write_text('BASE='+td+'\nlog(){ printf "%s\\n" "$*" >> "$BASE/linked.log"; }\n'
                              'say(){ printf "%s\\n" "$*"; }\n'+function+'\npublish_bind_code\n')
            for body,expected in [('{"activation":{"code":"123456"}}','绑定码 123456'),
                                  ('{"websocket":{"url":"wss://example.invalid"}}','已绑定，无需验证码'),
                                  ('','获取失败')]:
                (folder/'ota.json').write_text(body)
                out=subprocess.run(['sh',str(script)],env=dict(os.environ,PATH=td+':'+os.environ['PATH'],
                    FIXTURE_OTA=str(folder/'ota.json')),capture_output=True,text=True,check=True)
                self.assertIn(expected,out.stdout)
                self.assertIn(expected,(folder/'linked.log').read_text())
            self.assertEqual((folder/'client_id').read_text(),'11111111-2222-3333-4444-555555555555\n')

if __name__=='__main__':unittest.main()

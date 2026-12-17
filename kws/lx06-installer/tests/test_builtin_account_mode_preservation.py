"""Offline generated account/HTTP/settings regression; use isolated POSIX TMPDIR."""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'runtime/model-adapter'))
from build_accounts import build
import test_extension_mode_http as http_fixture


class BuiltinSaveIntegration(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        cls.p = Path(cls.temp.name)
        cls.store = cls.p / 'store'
        cls.helper = cls.p / 'settings'
        cls.tool = cls.p / 'tool'
        subprocess.run(['gcc', '-O2', f'-DLX06_SETTINGS_DIR="{cls.store}"',
                        str(ROOT/'runtime/model-adapter/script-settings.c'), '-o', str(cls.helper)], check=True)
        subprocess.run(['gcc', '-O2', str(ROOT/'runtime/model-adapter/model-tool.c'),
                        '-lcrypto', '-o', str(cls.tool)], check=True)
        build(cls.p/'scripts')
        http_fixture.ExtensionModeHttpTest.setUpClass()

    @classmethod
    def tearDownClass(cls):
        http_fixture.ExtensionModeHttpTest.tearDownClass()
        cls.temp.cleanup()

    def test_generated_saves_preserve_stored_mode_and_reject_client_mode(self):
        harness = http_fixture.ExtensionModeHttpTest()
        for provider in ('chatgpt', 'grok'):
            script = self.p/'scripts'/f'{provider}_account.sh'
            text = script.read_text(encoding='utf-8')
            schema = json.loads(text.split('# LX06-EXTENSION-BEGIN\n# ', 1)[1].split('\n', 1)[0])
            action = next(a for a in schema['actions'] if a['id'] == 'save')
            fields = {f['name']: f for f in schema['fields']}
            self.assertIn('MODEL_BARGE_ANY', fields)
            self.assertNotIn('MODEL_BARGE_ANY', action['fields'])
            text = text.replace('SETTINGS=/usr/lib/lx06/script-settings', 'SETTINGS='+str(self.helper))
            text = text.replace('TOOL=/usr/bin/lx06-model-tool', 'TOOL='+str(self.tool))
            script.write_text(text, encoding='utf-8')
            script.chmod(0o600)
            values = {name: fields[name]['default'] for name in action['fields']}
            values['MODEL_GREETING'] = 'synthetic change'
            self.assertEqual(harness.invoke(schema['fields'], schema['actions'], 'save', values), (503, 1))
            injected = dict(values, MODEL_BARGE_ANY='1')
            self.assertEqual(harness.invoke(schema['fields'], schema['actions'], 'save', injected), (400, 0))
            self.store.mkdir(mode=0o700, exist_ok=True)
            state = self.store/(script.name+'.json')
            for mode in ('0', '1'):
                with self.subTest(provider=provider, mode=mode):
                    state.write_text(json.dumps({'MODEL_BARGE_ANY': mode, 'MODEL_GREETING':'old'}))
                    state.chmod(0o600)
                    request = json.dumps(dict(name=script.name, action='save', values=values))
                    forged = json.dumps(dict(name=script.name, action='save', values=dict(values, MODEL_BARGE_ANY=('1' if mode == '0' else '0'))))
                    rejected = subprocess.run(['sh', str(script), '--web-action', 'save'], input=forged,
                                              text=True, capture_output=True, timeout=10)
                    self.assertNotEqual(rejected.returncode, 0)
                    self.assertEqual(json.loads(state.read_text())['MODEL_BARGE_ANY'], mode)
                    result = subprocess.run(['sh', str(script), '--web-action', 'save'], input=request,
                                            text=True, capture_output=True, timeout=10)
                    self.assertEqual(result.returncode, 0, result.stdout+result.stderr)
                    saved = json.loads(state.read_text())
                    self.assertEqual(saved['MODEL_BARGE_ANY'], mode)
                    self.assertEqual(saved['MODEL_GREETING'], 'synthetic change')
                    self.assertEqual(json.loads(result.stdout.splitlines()[0])['values']['MODEL_BARGE_ANY'], mode)
                    worker = subprocess.run([str(self.helper), 'run', str(script), '/usr/bin/printenv', 'MODEL_BARGE_ANY'],
                                            text=True, capture_output=True, timeout=10)
                    self.assertEqual(worker.returncode, 0, worker.stderr)
                    self.assertEqual(worker.stdout, mode+'\n')


if __name__ == '__main__':
    unittest.main()

"""Offline reproduction: generated schemas, HTTP validator, stored settings and core.

Run under Linux using an isolated, executable POSIX TMPDIR; no device access.
"""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'runtime/model-adapter'))
from build_accounts import build
import test_extension_mode_http as fixture

class WordLimitBlocker(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.p = Path(cls.tmp.name)
        cls.store = cls.p / 'store'
        cls.settings = cls.p / 'settings'
        subprocess.run(['gcc', '-O2', f'-DLX06_SETTINGS_DIR="{cls.store}"', str(ROOT/'runtime/model-adapter/script-settings.c'), '-o', str(cls.settings)], check=True)
        build(cls.p/'scripts')
        fixture.ExtensionModeHttpTest.setUpClass()
        core = cls.p/'core.c'
        core.write_text('#define main unused_main\n#include "' + str(ROOT/'runtime/dialogue-core/main.c') + '"\n#undef main\nint main(void){dc_config c;return configure(&c,"MODEL")||!dc_config_valid(&c)?1:0;}\n')
        cls.core = cls.p/'core'
        subprocess.run(['gcc','-O0','-ffunction-sections','-fdata-sections',str(core),str(ROOT/'runtime/dialogue-core/control.c'),'-Wl,--gc-sections','-o',str(cls.core)],check=True)

    @classmethod
    def tearDownClass(cls):
        fixture.ExtensionModeHttpTest.tearDownClass()
        cls.tmp.cleanup()

    def test_generated_http_core_and_existing_state(self):
        # Lists use short UTF-8 items: the core also limits individual words.
        a = ('等,' * 127) + '等'  # 511 UTF-8 bytes
        b = a + 'a'              # 512 UTF-8 bytes
        self.assertEqual((len(a.encode()),len(b.encode())), (511,512))
        self.store.mkdir(mode=0o700)
        harness = fixture.ExtensionModeHttpTest()
        for provider in ('chatgpt','grok'):
            script = self.p/'scripts'/f'{provider}_account.sh'
            script.chmod(0o600)
            original = script.read_text(encoding='utf-8')
            schema = json.loads(original.split('# LX06-EXTENSION-BEGIN\n# ',1)[1].split('\n',1)[0])
            action = next(x for x in schema['actions'] if x['id']=='save')
            fields = {x['name']:x for x in schema['fields']}
            values = {name: fields[name]['default'] for name in action['fields']}
            for field in ('MODEL_INTERRUPT','MODEL_GOODBYE'):
                for text, expected in ((a,0),(b,1)):
                    with self.subTest(provider=provider,field=field,size=len(text.encode())):
                        env = os.environ.copy();env['MODEL_INTERRUPT']='等';env['MODEL_GOODBYE']='拜';env[field]=text
                        self.assertEqual(subprocess.run([str(self.core)],env=env).returncode,expected)
                        request = dict(values);request[field] = text
                        self.assertEqual(harness.invoke(schema['fields'],schema['actions'],'save',request),(503,1))
                # A hypothetical maxBytes-only change rejects stored data before show.
                state=self.store/(script.name+'.json')
                state.write_text(json.dumps({field:b},ensure_ascii=False),encoding='utf-8');state.chmod(0o600)
                shown=subprocess.run([str(self.settings),'show',str(script)],capture_output=True,text=True)
                self.assertEqual(shown.returncode,0,shown.stdout+shown.stderr)
                self.assertEqual(json.loads(shown.stdout)['values'][field],b)
                tightened=json.loads(json.dumps(schema,ensure_ascii=False))
                next(x for x in tightened['fields'] if x['name']==field)['maxBytes']=511
                script.write_text(original.replace(json.dumps(schema,ensure_ascii=False,separators=(',',':')),json.dumps(tightened,ensure_ascii=False,separators=(',',':'))),encoding='utf-8')
                shown=subprocess.run([str(self.settings),'show',str(script)],capture_output=True,text=True)
                self.assertNotEqual(shown.returncode,0,shown.stdout)
                self.assertEqual(json.loads(state.read_text(encoding='utf-8'))[field],b)
                script.write_text(original,encoding='utf-8')

if __name__=='__main__':unittest.main()

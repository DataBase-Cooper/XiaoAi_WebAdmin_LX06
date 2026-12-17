"""Real generated Tencent session scripts with isolated fake official HTTP.

These tests prove local lifecycle/transport mapping, not a real SMS login or
long-lived platform compatibility. No fixture can reach an outside server.
Run under root on Linux/WSL, matching the managed root execution contract.
"""
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('tencent_builder', HERE/'build_login_tests.py')
builder = importlib.util.module_from_spec(spec)
spec.loader.exec_module(builder)

FAKE_CURL = r'''#!/usr/bin/env python3
import json,os,re,sys
from pathlib import Path
a=sys.argv[1:];root=Path(os.environ['FIXTURE']);url=a[-1]
def arg(k): return a[a.index(k)+1] if k in a else ''
f=json.loads((root/'fixture.json').read_text());conf=Path(arg('--config')).read_text()
def setting(k): return re.search(r'^'+k+r' = "([^"\n]*)"$',conf,re.M).group(1)
jar=Path(setting('cookie'));nextjar=Path(setting('cookie-jar'))
provider='hunyuan' if 'api.hunyuan.tencent.com/' in url else 'yuanbao'
host='api.hunyuan.tencent.com' if provider=='hunyuan' else 'yuanbao.tencent.com'
prefix='/api/new-portal' if provider=='hunyuan' else '/api'
assert url in ['https://'+host+prefix+'/login/phonelogin','https://'+host+prefix+'/getuserinfo'], 'no outside HTTP is permitted'
body=json.loads(Path(arg('--data-binary')[1:]).read_text()) if arg('--data-binary') else None
with (root/'calls').open('a') as out:out.write(json.dumps({'url':url,'body':body,'config':conf})+'\n')
status=200
def cookie(value):
 domain=f.get('cookie_domain',host);expires=f.get('cookie_expiry','2147483647')
 return '# Netscape HTTP Cookie File\n'+('#HttpOnly_' if f.get('httponly') else '')+domain+'\tTRUE\t/\tTRUE\t'+expires+'\tlogin\t'+value+'\n'
if url.endswith('/login/phonelogin'):
 assert body=={'phoneNumber':'13800138000','verificationCode':'654321'}
 result={'code':0};status=f.get('login_http',200)
 if f.get('login_rejected'):result={'code':1001,'message':'fixture-private-rejection'}
 if f.get('contradictory_result'):result={'code':1001,'error':{'code':0}}
 if f.get('nested_code'):result={'error':{'code':0}}
 if not f.get('no_cookie'):nextjar.write_text(cookie(f.get('cookie','fixture-auth-cookie')))
 else:nextjar.write_text('# Netscape HTTP Cookie File\n')
else:
 valid='fixture-' in jar.read_text() if jar.exists() else False
 if valid and not f.get('identity_rejected'):
  result={'code':0,'data':{'uid':f.get('subject','fixture-subject')}}
  if f.get('flat_identity'):result={'error':{'code':0},'uid':f.get('subject','fixture-subject')}
 else:result={'code':401,'message':'fixture-private-identity-error'}
 status=f.get('identity_http',200)
 if f.get('rotate'):nextjar.write_text(cookie(f['rotate']))
 else:nextjar.write_text(jar.read_text())
Path(arg('--output')).write_text(json.dumps(result));sys.stdout.write(str(status))
'''


class TencentTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.build = Path(cls.tmp.name)
        cls.tool = cls.build/'tool'
        cls.codec = cls.build/'codec'
        cls.settings = cls.build/'settings'
        adapter = HERE.parents[1]
        subprocess.run(['gcc', '-O1', str(adapter/'model-tool.c'), '-lcrypto', '-o', str(cls.tool)], check=True, stderr=subprocess.DEVNULL)
        subprocess.run(['gcc', '-O1', str(HERE.parent/'provider-codec.c'), '-o', str(cls.codec)], check=True)
        subprocess.run(['gcc', '-O1', '-DLX06_SETTINGS_DIR="'+str(cls.build/'store')+'"', str(adapter/'script-settings.c'), '-o', str(cls.settings)], check=True)
        cls.generated = builder.build(cls.build/'scripts', cls.codec)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def setUp(self):
        self.tmpcase = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmpcase.cleanup)
        self.p = Path(self.tmpcase.name)
        self.root = self.p/'accounts'
        self.scripts = {}
        for provider in ('hunyuan', 'yuanbao'):
            script = self.p/(provider+'_login_test.sh')
            text = (self.generated/script.name).read_text()
            text = text.replace('TOOL=/usr/bin/lx06-model-tool', 'TOOL='+str(self.tool))
            text = text.replace('ROOT=/data/lx06/model-accounts', 'ROOT='+str(self.root))
            text = text.replace('/tmp/lx06-account.XXXXXX', str(self.p/'work.XXXXXX'))
            script.write_text(text)
            self.scripts[provider] = script
        bindir = self.p/'bin'
        bindir.mkdir()
        (bindir/'curl').write_text(FAKE_CURL)
        (bindir/'curl').chmod(0o755)
        self.env = {**os.environ, 'FIXTURE':str(self.p), 'PATH':str(bindir)+':'+os.environ['PATH']}
        self.fixture = {}
        self.write_fixture()

    def write_fixture(self):
        (self.p/'fixture.json').write_text(json.dumps(self.fixture))

    def call(self, action, provider='hunyuan', values=None, entry='--web-action'):
        args = ['sh', str(self.scripts[provider]), entry]+([action] if entry=='--web-action' else [])
        request = {'values':values or {}}
        r = subprocess.run(args, input=json.dumps(request).encode(), capture_output=True, env=self.env, timeout=5)
        for private in (b'fixture-auth-cookie', b'fixture-subject', b'13800138000', b'654321', b'fixture-private-'):
            self.assertNotIn(private, r.stdout+r.stderr)
        self.assertEqual(list(self.p.glob('work.*')), [], r.stdout+r.stderr)
        if self.root.exists():
            self.assertEqual(list(self.root.glob('*/.cookies.*')), [])
            self.assertEqual(list(self.root.glob('*/.credentials.*')), [])
        return r

    def event(self, action, provider='hunyuan', values=None):
        r = self.call(action, provider, values)
        self.assertEqual(r.returncode, 0, r.stdout+r.stderr)
        return json.loads(r.stdout)

    def login(self, provider='hunyuan'):
        return self.event('sms-login', provider, {'account':'13800138000','sms_code':'654321'})

    def saved(self, provider='hunyuan'):
        account = self.root/provider
        return {p.name:p.read_bytes() for p in (account/'credentials.json',account/'session.cookies')}

    def calls(self):
        p = self.p/'calls'
        return [json.loads(line) for line in p.read_text().splitlines()] if p.exists() else []

    def test_schema_steps_and_no_voice_entry(self):
        for provider, script in self.scripts.items():
            with self.subTest(provider=provider):
                r = subprocess.run([str(self.settings),'show',str(script)],capture_output=True,timeout=3)
                self.assertEqual(r.returncode,0,r.stdout+r.stderr)
                text = script.read_text()
                for marker in ('# LX06-LOCALWAKEUP: on','# LX06-RESIDENT: on','# LX06-SESSION-MANAGED: on'):
                    self.assertNotIn(marker,text)
                r = self.call('',provider,entry='--model-request')
                self.assertIn('尚不支持语音调用'.encode(),r.stdout)
        self.assertEqual(self.calls(),[])

    def test_initial_load_and_official_links_need_no_http(self):
        for provider, site in [('hunyuan','https://aistudio.tencent.com/'),('yuanbao','https://yuanbao.tencent.com/')]:
            with self.subTest(provider=provider):
                self.assertEqual(self.event('load',provider)['step'],'login')
                e = self.event('login',provider)
                self.assertEqual(e['step'],'authorize')
                self.assertEqual(e['link'],site)
                self.assertNotIn('code',e)
        self.assertEqual(self.calls(),[])

    def test_login_uses_actual_api_host_and_private_persistence(self):
        for provider, host, prefix, origin in [('hunyuan','api.hunyuan.tencent.com','/api/new-portal','https://aistudio.tencent.com'),('yuanbao','yuanbao.tencent.com','/api','https://yuanbao.tencent.com')]:
            with self.subTest(provider=provider):
                self.assertEqual(self.login(provider)['step'],'configure')
                calls = self.calls()[-2:]
                self.assertEqual([c['url'] for c in calls],['https://'+host+prefix+'/login/phonelogin','https://'+host+prefix+'/getuserinfo'])
                self.assertIn('Origin: '+origin,calls[0]['config'])
                self.assertIn('X-Requested-With: XMLHttpRequest',calls[0]['config'])
                self.assertEqual(calls[0]['body'],{'phoneNumber':'13800138000','verificationCode':'654321'})
                self.assertIsNone(calls[1]['body'])
                account = self.root/provider
                self.assertEqual(account.stat().st_mode&0o777,0o700)
                for p in (account/'credentials.json',account/'session.cookies'):
                    self.assertEqual(p.stat().st_mode&0o777,0o600)
                    self.assertNotIn(b'13800138000',p.read_bytes())
                    self.assertNotIn(b'654321',p.read_bytes())
                self.assertEqual(self.event('status',provider)['step'],'configure')

    def test_input_validation_sends_no_sms_or_http(self):
        for values in ({'account':'bad','sms_code':'654321'},{'account':'13800138000','sms_code':'12345x'},{'account':'13800138000','sms_code':'12345'}):
            with self.subTest(values=values):
                self.assertNotEqual(self.call('sms-login',values=values).returncode,0)
        self.assertEqual(self.calls(),[])

    def test_rejection_or_http_failure_preserves_original_without_retry(self):
        self.login()
        old = self.saved()
        for setting in ('login_rejected','contradictory_result','login_http'):
            with self.subTest(setting=setting):
                self.fixture = {setting:403 if setting=='login_http' else True,'cookie':'fixture-replacement-cookie'}
                self.write_fixture()
                before = len(self.calls())
                r = self.call('sms-login',values={'account':'13800138000','sms_code':'654321'})
                self.assertNotEqual(r.returncode,0)
                self.assertEqual(self.saved(),old)
                self.assertEqual(len(self.calls())-before,1)

    def test_success_without_cookie_cannot_be_speaker_login(self):
        self.fixture['no_cookie'] = True
        self.write_fixture()
        r = self.call('sms-login',values={'account':'13800138000','sms_code':'654321'})
        self.assertNotEqual(r.returncode,0)
        self.assertFalse((self.root/'hunyuan/credentials.json').exists())
        self.assertFalse((self.root/'hunyuan/session.cookies').exists())
        self.assertEqual(len(self.calls()),1)

    def test_irrelevant_expired_and_empty_cookie_are_rejected(self):
        for setting, value in [('cookie_domain','unrelated.invalid'),('cookie_domain','evilhunyuan.tencent.com'),('cookie_expiry','1'),('cookie_expiry','2147483647bad'),('cookie','')]:
            with self.subTest(setting=setting):
                self.fixture = {setting:value}
                self.write_fixture()
                r = self.call('sms-login',values={'account':'13800138000','sms_code':'654321'})
                self.assertNotEqual(r.returncode,0)
                self.assertFalse((self.root/'hunyuan/session.cookies').exists())

    def test_valid_parent_domain_session_cookie_and_nested_identity(self):
        self.fixture = {'cookie_domain':'.HUNYUAN.TENCENT.COM','cookie_expiry':'0','httponly':True,'nested_code':True,'flat_identity':True}
        self.write_fixture()
        self.assertEqual(self.login()['step'],'configure')
        self.assertEqual(self.event('status')['step'],'configure')

    def test_failed_identity_and_other_subject_preserve_previous_account(self):
        self.login()
        old = self.saved()
        for fixture in ({'identity_rejected':True},{'identity_http':503},{'subject':'different-subject'},{'subject':'invalid.subject'}):
            with self.subTest(fixture=fixture):
                self.fixture = {**fixture,'cookie':'fixture-replacement-cookie'}
                self.write_fixture()
                r = self.call('sms-login',values={'account':'13800138000','sms_code':'654321'})
                self.assertNotEqual(r.returncode,0)
                self.assertEqual(self.saved(),old)

    def test_same_account_relogin_rotates_only_cookie(self):
        self.login()
        old = self.saved()
        self.fixture['cookie'] = 'fixture-replacement-cookie'
        self.write_fixture()
        self.assertEqual(self.login()['step'],'configure')
        new = self.saved()
        self.assertEqual(new['credentials.json'],old['credentials.json'])
        self.assertNotEqual(new['session.cookies'],old['session.cookies'])

    def test_status_rotation_requires_unchanged_verified_identity(self):
        self.login()
        self.fixture['rotate'] = 'fixture-rotated-cookie'
        self.write_fixture()
        self.assertEqual(self.event('status')['step'],'configure')
        self.assertIn(b'fixture-rotated-cookie',self.saved()['session.cookies'])
        old = self.saved()
        for extra in ({'subject':'different-subject'},{'identity_rejected':True},{'identity_http':500}):
            with self.subTest(extra=extra):
                self.fixture = {'rotate':'fixture-rejected-cookie',**extra}
                self.write_fixture()
                self.assertEqual(self.event('status')['step'],'login')
                self.assertEqual(self.saved(),old)

    def test_uninstall_is_local_does_not_read_stdin_and_keeps_other_provider(self):
        self.login('hunyuan')
        self.login('yuanbao')
        other = self.saved('yuanbao')
        count = len(self.calls())
        # Keep PIPE open; prepare/cat on stdin would hang and fail this test.
        process = subprocess.Popen(['sh',str(self.scripts['hunyuan']),'--uninstall'],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,env=self.env)
        try:
            self.assertEqual(process.wait(timeout=3),0)
        finally:
            if process.poll() is None:process.kill()
            process.communicate(timeout=3)
        self.assertFalse((self.root/'hunyuan').exists())
        self.assertEqual(self.saved('yuanbao'),other)
        self.assertEqual(len(self.calls()),count)
        self.assertEqual(self.call('',entry='--uninstall').returncode,0)

    def test_uninstall_does_not_delete_unknown_file_or_follow_symlink(self):
        self.login()
        unknown = self.root/'hunyuan/other-owner'
        unknown.write_text('keep')
        self.assertEqual(self.call('',entry='--uninstall').returncode,0)
        self.assertEqual(unknown.read_text(),'keep')
        target = self.p/'unrelated-secret'
        target.write_text('keep')
        (self.root/'hunyuan/session.cookies').symlink_to(target)
        self.assertNotEqual(self.call('',entry='--uninstall').returncode,0)
        self.assertEqual(target.read_text(),'keep')

    def test_uninstall_rejects_linked_account_root(self):
        target = self.p/'other-accounts'
        account = target/'hunyuan'
        account.mkdir(parents=True)
        (account/'credentials.json').write_text('keep')
        self.root.symlink_to(target,target_is_directory=True)
        self.assertNotEqual(self.call('',entry='--uninstall').returncode,0)
        self.assertEqual((account/'credentials.json').read_text(),'keep')


if __name__ == '__main__':
    unittest.main()

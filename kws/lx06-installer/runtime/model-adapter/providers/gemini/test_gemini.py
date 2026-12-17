"""Execute the real generated Gemini shell and C codec with fake HTTPS only.

No user credentials, account/SMS/inference requests or speaker operations.
Run under Linux/WSL with Python 3, gcc, libcrypto and ordinary POSIX tools.
"""
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from urllib.parse import parse_qs, urlsplit

HERE = Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('gemini_builder', HERE/'build_gemini.py')
builder=importlib.util.module_from_spec(spec); spec.loader.exec_module(builder)

FAKE_CURL=r'''#!/usr/bin/env python3
import json,os,sys,urllib.parse,time
from pathlib import Path
a=sys.argv[1:];root=Path(os.environ['FIXTURE']);url=a[-1]
def arg(k):return a[a.index(k)+1] if k in a else ''
form=arg('--data-binary');body=Path(form[1:]).read_text() if form else ''
fixture=json.loads((root/'fixture.json').read_text());status=200
with (root/'calls').open('a') as f:f.write(json.dumps({'url':url,'body':body})+'\n')
if url=='https://oauth2.googleapis.com/token':
 result=fixture['token']
 if fixture.get('deny'):status=400;result={'error':'invalid_grant','private':'fake-secret-code'}
elif url=='https://www.googleapis.com/oauth2/v2/userinfo':result={'id':fixture.get('subject','123456789012345678901')}
elif url.endswith(':loadCodeAssist'):
 result=fixture.get('load',{'currentTier':{'id':'free-tier'},'cloudaicompanionProject':'fixture-managed-project'})
elif url.endswith(':onboardUser'):result={'name':'operations/fixture-operation'}
elif url.endswith('/operations/fixture-operation'):result={'done':True,'response':{'cloudaicompanionProject':{'id':'fixture-managed-project'}}}
elif url.endswith(':retrieveUserQuota'):result=fixture.get('quota',{'buckets':[{'modelId':'gemini-test','remainingFraction':.9},{'modelId':'gemini-test'},{'modelId':'gemini-another'}]})
elif url.endswith(':streamGenerateContent?alt=sse'):
 out=Path(arg('--output'))
 with out.open('w') as f:
  f.write('data: '+json.dumps({'response':{'candidates':[{'content':{'role':'model','parts':[{'text':'内部思考','thought':True},{'text':'故宫位于北京。'}]}}]}})+'\n\n');f.flush()
  time.sleep(.15)
  if not fixture.get('incomplete'):f.write('data: '+json.dumps({'response':{'candidates':[{'finishReason':fixture.get('finish','STOP'),'content':{'parts':[{'text':'它是明清皇宫。'}]}}]}})+'\n\n');f.flush()
  if fixture.get('stream_status'):status=fixture['stream_status']
 sys.stdout.write(str(status));raise SystemExit()
else:raise SystemExit('unexpected fixture URL')
Path(arg('--output')).write_text(json.dumps(result));sys.stdout.write(str(status))
'''


class GeminiTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory();cls.work=Path(cls.tmp.name)
        cls.tool=cls.work/'tool';cls.codec=cls.work/'codec';cls.settings=cls.work/'real-settings'
        subprocess.run(['gcc','-O1',str(builder.ADAPTER/'model-tool.c'),'-lcrypto','-o',str(cls.tool)],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        subprocess.run(['gcc','-O1',str(HERE.parent/'provider-codec.c'),'-o',str(cls.codec)],check=True)
        subprocess.run(['gcc','-O1','-DLX06_SETTINGS_DIR="'+str(cls.work/'settings-store')+'"',str(builder.ADAPTER/'script-settings.c'),'-o',str(cls.settings)],check=True)
        cls.codec.chmod(0o700)
    @classmethod
    def tearDownClass(cls):cls.tmp.cleanup()
    def setUp(self):
        self.tmpcase=tempfile.TemporaryDirectory();self.addCleanup(self.tmpcase.cleanup)
        self.p=Path(self.tmpcase.name);self.accounts=self.p/'accounts';self.accounts.mkdir()
        self.pending=self.p/'pending';self.script=self.p/'gemini_account.sh'
        # Login/HTTP ownership fixtures only; no audio process is executed.
        # The production CLI always requires --voice-source from a frozen pack.
        builder.build(self.script,self.codec,builder.ADAPTER/'account-voice.sh')
        text=self.script.read_text().replace('TOOL=/usr/bin/lx06-model-tool','TOOL='+str(self.tool)).replace('ROOT=/data/lx06/model-accounts','ROOT='+str(self.accounts)).replace('LOGIN_PENDING=/tmp/lx06-gemini-login','LOGIN_PENDING='+str(self.pending))
        text=text.replace('SETTINGS=/usr/lib/lx06/script-settings','SETTINGS='+str(self.p/'settings'))
        self.script.write_text(text)
        self.bin=self.p/'bin';self.bin.mkdir();curl=self.bin/'curl';curl.write_text(FAKE_CURL);curl.chmod(0o755)
        (self.bin/'sleep').write_text('#!/bin/sh\nexit 0\n');(self.bin/'sleep').chmod(0o755)
        (self.p/'settings').write_text('#!/bin/sh\nexit 0\n');(self.p/'settings').chmod(0o755)
        self.env={**os.environ,'FIXTURE':str(self.p),'LX06_PROVIDER_CODEC':str(self.codec),'PATH':str(self.bin)+':'+os.environ['PATH']}
        self.fixture={'token':{'access_token':'fake-access','refresh_token':'fake-refresh','token_type':'Bearer','expires_in':3600,'scope':'https://www.googleapis.com/auth/cloud-platform https://www.googleapis.com/auth/userinfo.email https://www.googleapis.com/auth/userinfo.profile'}}
        self.write_fixture()
    def write_fixture(self):(self.p/'fixture.json').write_text(json.dumps(self.fixture))
    def action(self,action,values=None,entry='--web-action'):
        argv=['sh',str(self.script),entry]+([action] if entry=='--web-action' else [])
        request={'values':values or {}}
        if entry=='--model-request':request['input']=[{'role':'user','content':'请介绍故宫'}]
        r=subprocess.run(argv,input=json.dumps(request).encode(),capture_output=True,env=self.env,timeout=8)
        for secret in (b'fake-access',b'fake-refresh',b'fake-secret-code'):
            self.assertNotIn(secret,r.stdout+r.stderr)
        return r
    def login(self):
        result=self.action('login');self.assertEqual(result.returncode,0,result.stdout+result.stderr)
        self.link=json.loads(result.stdout)['link']
        return parse_qs(urlsplit(self.link).query)
    def complete(self):
        result=self.action('complete-login',{'auth_code':'fake-secret-code'})
        return result
    def record(self):return self.accounts/'gemini'/'credentials.json'
    def calls(self):return [json.loads(line) for line in (self.p/'calls').read_text().splitlines()]
    def logged_in(self):
        self.login();result=self.complete();self.assertEqual(result.returncode,0,result.stdout+result.stderr)
    def test_schema_steps_and_initial_pkce_have_no_loopback(self):
        defaults,schema=builder.schema()
        self.assertEqual([s['id'] for s in schema['flow']['steps']],['login','authorize','configure'])
        self.assertNotIn('auth_code',next(a for a in schema['actions'] if a['id']=='save')['fields'])
        query=self.login()
        self.assertEqual(query['redirect_uri'],['https://codeassist.google.com/authcode'])
        self.assertEqual(query['code_challenge_method'],['S256'])
        verifier=(self.pending/'verifier').read_bytes()
        import base64
        self.assertEqual(query['code_challenge'][0],base64.urlsafe_b64encode(hashlib.sha256(verifier).digest()).rstrip(b'=').decode())
        self.assertEqual(self.pending.stat().st_mode&0o777,0o700)
        self.assertTrue(all(p.stat().st_mode&0o777==0o600 for p in self.pending.iterdir()))
        self.assertFalse((self.p/'calls').exists())
    def test_generated_extension_is_accepted_by_real_firmware_settings_parser(self):
        r=subprocess.run([str(self.settings),'show',str(self.script)],capture_output=True,timeout=3)
        self.assertEqual(r.returncode,0,r.stdout+r.stderr)
        values=json.loads(r.stdout)['values']
        self.assertNotIn('auth_code',values)
        self.assertEqual(values['official_wake'],'召唤双子')
        self.assertEqual(values['model'],'gemini-2.5-pro')
    def test_login_checks_identity_saves_private_project_and_consumes_code(self):
        self.logged_in()
        record=json.loads(self.record().read_text())
        self.assertEqual(record['subject'],'123456789012345678901')
        self.assertEqual(self.record().stat().st_mode&0o777,0o600)
        self.assertFalse(self.pending.exists())
        profile=json.loads((self.record().parent/'profile.json').read_text())
        self.assertEqual(profile['project'],'fixture-managed-project')
        requests=self.calls()
        token=parse_qs(requests[0]['body']);self.assertIn('code_verifier',token)
        self.assertEqual(token['redirect_uri'],['https://codeassist.google.com/authcode'])
        r=self.complete();self.assertNotEqual(r.returncode,0)
    def test_relogin_same_subject_preserves_refresh_and_rejects_other_account(self):
        self.logged_in();old=self.record().read_bytes()
        self.fixture['token'].pop('refresh_token');self.write_fixture();self.login()
        result=self.complete();self.assertEqual(result.returncode,0,result.stdout)
        self.assertEqual(json.loads(self.record().read_text())['refresh_token'],'fake-refresh')
        old=self.record().read_bytes();self.fixture['subject']='987654321';self.write_fixture();self.login()
        result=self.complete();self.assertNotEqual(result.returncode,0);self.assertEqual(self.record().read_bytes(),old)
    def test_free_onboarding_omits_project_and_completes_operation(self):
        self.fixture['load']={'allowedTiers':[{'id':'free-tier','isDefault':True}]};self.write_fixture()
        self.logged_in()
        onboard=next(c for c in self.calls() if c['url'].endswith(':onboardUser'))
        self.assertNotIn('cloudaicompanionProject',json.loads(onboard['body']))
        self.assertTrue(any(c['url'].endswith('/operations/fixture-operation') for c in self.calls()))
    def test_failed_exchange_or_expired_state_keeps_previous_account(self):
        self.logged_in();old=self.record().read_bytes();self.fixture['deny']=True;self.write_fixture();self.login()
        r=self.complete();self.assertNotEqual(r.returncode,0);self.assertEqual(self.record().read_bytes(),old)
        self.login();(self.pending/'created').write_text('0');r=self.complete()
        self.assertNotEqual(r.returncode,0);self.assertEqual(self.record().read_bytes(),old)
    def test_quota_real_model_ids_and_stream_visible_parts_only(self):
        self.logged_in()
        r=self.action('models');self.assertEqual(r.returncode,0,r.stdout+r.stderr)
        event=json.loads(r.stdout);self.assertEqual([m['value'] for m in event['options']['model']],['gemini-test','gemini-another'])
        r=self.action('',{'model':'gemini-test'},entry='--model-request')
        self.assertEqual(r.returncode,0,r.stdout+r.stderr)
        events=[json.loads(l) for l in r.stdout.splitlines()]
        self.assertEqual(''.join(e.get('delta','') for e in events),'故宫位于北京。它是明清皇宫。')
        self.assertEqual(events[-1],{'done':True});self.assertNotIn('内部思考'.encode(),r.stdout)
        body=json.loads(self.calls()[-1]['body'])
        self.assertEqual(body['project'],'fixture-managed-project')
        self.assertEqual(body['request']['contents'][0]['parts'][0]['text'],'请介绍故宫')
    def test_incomplete_and_http_failure_never_emit_done(self):
        self.logged_in()
        for overrides in ({'incomplete':True},{'stream_status':503},{'finish':'SAFETY'}):
            self.fixture.update(overrides);self.write_fixture()
            r=self.action('',{'model':'gemini-test'},entry='--model-request')
            self.assertNotEqual(r.returncode,0,r.stdout+r.stderr)
            self.assertNotIn(b'"done":true',r.stdout)
            for key in overrides:self.fixture.pop(key)
    def test_web_test_returns_allowed_message_event(self):
        self.logged_in()
        r=self.action('test',{'model':'gemini-test','question':'请介绍故宫'})
        self.assertEqual(r.returncode,0,r.stdout+r.stderr)
        self.assertEqual(json.loads(r.stdout),{'message':'故宫位于北京。它是明清皇宫。'})
    def test_uninstall_removes_only_this_provider_and_pending(self):
        self.logged_in();self.login()
        other=self.accounts/'grok';other.mkdir();(other/'credentials.json').write_text('preserve')
        r=self.action('',entry='--uninstall');self.assertEqual(r.returncode,0,r.stdout+r.stderr)
        self.assertFalse(self.record().parent.exists());self.assertFalse(self.pending.exists())
        self.assertEqual((other/'credentials.json').read_text(),'preserve')
    def test_regular_refresh_uses_refresh_grant_and_preserves_profile(self):
        self.logged_in()
        record=json.loads(self.record().read_text());record['expires_at']='0'
        self.record().write_text(json.dumps(record));self.fixture['token'].pop('refresh_token');self.write_fixture()
        profile=(self.record().parent/'profile.json').read_bytes()
        r=self.action('models');self.assertEqual(r.returncode,0,r.stdout+r.stderr)
        token_requests=[c for c in self.calls() if c['url']=='https://oauth2.googleapis.com/token']
        form=parse_qs(token_requests[-1]['body'])
        self.assertEqual(form['grant_type'],['refresh_token'])
        self.assertNotIn('code',form)
        self.assertEqual(json.loads(self.record().read_text())['refresh_token'],'fake-refresh')
        self.assertEqual((self.record().parent/'profile.json').read_bytes(),profile)
    def test_real_embedded_payload_extracts_to_operation_tmp_and_is_cleaned(self):
        self.env.pop('LX06_PROVIDER_CODEC')
        text=self.script.read_text().replace('/tmp/lx06-account.XXXXXX',str(self.p/'account-work.XXXXXX'))
        text=text.replace('CODEC=$WORK/provider-codec', 'CODEC=$WORK/provider-codec\n    sha256sum "$CODEC" > "$FIXTURE/codec-hash"\n    LC_ALL=C ls -ldn "$WORK" "$CODEC" > "$FIXTURE/codec-modes"')
        self.script.write_text(text)
        self.logged_in()
        self.assertEqual((self.p/'codec-hash').read_text().split()[0],hashlib.sha256(self.codec.read_bytes()).hexdigest())
        modes=(self.p/'codec-modes').read_text()
        self.assertIn('drwx------',modes);self.assertIn('-rwx------',modes)
        self.assertEqual(list(self.p.glob('account-work.*')),[])


if __name__=='__main__':unittest.main()

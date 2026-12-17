"""Real generated session shell with fake official endpoints; never cloud calls.

Fixtures validate lifecycle only; they do NOT prove a real domestic Qianwen
server accepts this independent client or releases cookies after APP approval.
"""
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('qianwen_builder',HERE/'build_qianwen.py')
builder=importlib.util.module_from_spec(spec);spec.loader.exec_module(builder)

FAKE_CURL=r'''#!/usr/bin/env python3
import json,os,sys,re
from pathlib import Path
a=sys.argv[1:];root=Path(os.environ['FIXTURE']);url=a[-1]
def arg(k):return a[a.index(k)+1] if k in a else ''
fixture=json.loads((root/'fixture.json').read_text());body=Path(arg('--data-binary')[1:]).read_text();jar=Path(arg('--cookie-jar'));status=200
config=Path(arg('--config')).read_text();device=re.search(r'qw-utdid: ([^"\n]+)',config)
with (root/'calls').open('a') as f:f.write(json.dumps({'url':url,'body':body,'deviceid':device[1] if device else None})+'\n')
if url.endswith('/qrcode/generate'):
 jar.write_text('# Netscape HTTP Cookie File\n.qianwen.com\tTRUE\t/\tTRUE\t2147483647\tprelogin\tfixture-pending-cookie\n')
 result={'success':True,'failed':False,'data':{'requestId':fixture.get('requestid','fixture-request-id'),'expiresAt':2000000000000}}
 if fixture.get('risk'):result={'rgv587_flag':True,'url':'https://verification.invalid/private-challenge'}
elif url.endswith('/qrcode/status'):
 count=root/'polls';n=int(count.read_text()) if count.exists() else 0;count.write_text(str(n+1));states=fixture.get('states',['SUCCESS']);s=states[min(n,len(states)-1)]
 result={'data':{'status':s}}
 if s.upper()=='SUCCESS' and not fixture.get('no_cookie'):
  if fixture.get('comment_cookie'):jar.write_text('# Netscape HTTP Cookie File\n# fixture-auth-cookie\n')
  else:jar.write_text('# Netscape HTTP Cookie File\n'+fixture.get('cookie_domain','.qianwen.com')+'\t'+fixture.get('cookie_subdomains','TRUE')+'\t/\tTRUE\t'+str(fixture.get('cookie_expiry',2147483647))+'\tlogin\tfixture-auth-cookie\n')
elif url.endswith('/qrcode/cancel'):result={'success':True,'failed':False}
elif url.endswith('/growth/user/benefit/user/member/info'):
 if 'fixture-auth-cookie' in jar.read_text() and not fixture.get('identity_rejected'):
  result={'success':True,'failed':False,'data':{'userId':fixture.get('subject','fixture-subject')}}
 else:result={'success':False,'failed':True,'errorCode':'LOGIN_EXPIRED'}
else:raise SystemExit('unexpected fixture URL; no real transport available')
Path(arg('--output')).write_text(json.dumps(result));sys.stdout.write(str(status))
'''


class QianwenTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory();cls.p=Path(cls.tmp.name)
        cls.tool=cls.p/'tool';cls.codec=cls.p/'codec';cls.settings=cls.p/'settings'
        adapter=HERE.parents[1]
        subprocess.run(['gcc','-O1',str(adapter/'model-tool.c'),'-lcrypto','-o',str(cls.tool)],check=True,stderr=subprocess.DEVNULL)
        subprocess.run(['gcc','-O1',str(HERE.parent/'provider-codec.c'),'-o',str(cls.codec)],check=True)
        subprocess.run(['gcc','-O1','-DLX06_SETTINGS_DIR="'+str(cls.p/'store')+'"',str(adapter/'script-settings.c'),'-o',str(cls.settings)],check=True)
        cls.codec.chmod(0o700)
    @classmethod
    def tearDownClass(cls):cls.tmp.cleanup()
    def setUp(self):
        self.tmpcase=tempfile.TemporaryDirectory();self.addCleanup(self.tmpcase.cleanup);self.p=Path(self.tmpcase.name)
        self.root=self.p/'qianwen';self.pending=self.p/'pending';self.script=self.p/'qianwen_account.sh'
        builder.build(self.script,self.codec)
        text=self.script.read_text().replace('TOOL=/usr/bin/lx06-model-tool','TOOL='+str(self.tool)).replace('ROOT=/data/lx06/model-accounts/qianwen','ROOT='+str(self.root)).replace('PENDING=/tmp/lx06-qianwen-login','PENDING='+str(self.pending)).replace('/tmp/lx06-qianwen.XXXXXX',str(self.p/'work.XXXXXX'))
        self.script.write_text(text)
        bin=self.p/'bin';bin.mkdir();(bin/'curl').write_text(FAKE_CURL);(bin/'curl').chmod(0o755)
        self.env={**os.environ,'FIXTURE':str(self.p),'LX06_PROVIDER_CODEC':str(self.codec),'PATH':str(bin)+':'+os.environ['PATH']}
        self.fixture={};self.write_fixture()
    def write_fixture(self):(self.p/'fixture.json').write_text(json.dumps(self.fixture))
    def call(self,action,entry='--web-action'):
        args=['sh',str(self.script),entry]+([action] if entry=='--web-action' else [])
        r=subprocess.run(args,input=b'{"values":{}}',capture_output=True,env=self.env,timeout=5)
        for private in (b'fixture-auth-cookie',b'fixture-pending-cookie',b'fixture-subject',b'private-challenge'):
            self.assertNotIn(private,r.stdout+r.stderr)
        self.assertEqual(list(self.p.glob('work.*')),[])
        return r
    def event(self,action):
        r=self.call(action);self.assertEqual(r.returncode,0,r.stdout+r.stderr);return json.loads(r.stdout)
    def logged_in(self):
        self.assertEqual(self.event('login')['step'],'authorize');self.assertEqual(self.event('status')['step'],'configure')
    def test_real_schema_accepts_steps_and_does_not_advertise_voice(self):
        r=subprocess.run([str(self.settings),'show',str(self.script)],capture_output=True,timeout=3)
        self.assertEqual(r.returncode,0,r.stdout+r.stderr)
        text=self.script.read_text();self.assertNotIn('# LX06-LOCALWAKEUP: on',text);self.assertNotIn('# LX06-RESIDENT: on',text)
        r=self.call('',entry='--model-request');self.assertNotEqual(r.returncode,0)
        self.assertIn('尚未接入语音对话'.encode(),r.stdout)
        self.assertFalse((self.p/'calls').exists())
    def test_official_link_and_ajax_states(self):
        self.fixture['states']=['INIT','SCANNED','SUCCESS'];self.write_fixture()
        event=self.event('login')
        self.assertEqual(event['link'],'https://m.qianwen.com/app/tongyi/tongyi-hybrid/qr-login?id=fixture-request-id&pha=true')
        self.assertNotIn('code',event)
        self.assertEqual([self.event('status')['step'] for _ in range(3)],['authorize','authorize','configure'])
        self.assertEqual((self.root/'session.json').stat().st_mode&0o777,0o600)
        self.assertEqual(self.root.stat().st_mode&0o777,0o700)
        self.assertFalse(self.pending.exists())
    def test_success_without_speaker_cookie_is_not_login(self):
        self.fixture['no_cookie']=True;self.write_fixture();self.event('login')
        r=self.call('status');self.assertNotEqual(r.returncode,0)
        self.assertFalse((self.root/'session.json').exists())
    def test_risk_gate_is_not_followed_or_saved(self):
        self.fixture['risk']=True;self.write_fixture()
        r=self.call('login');self.assertNotEqual(r.returncode,0)
        self.assertFalse(self.pending.exists())
        calls=(self.p/'calls').read_text().splitlines();self.assertEqual(len(calls),1)
    def test_late_failure_and_other_account_do_not_replace_original(self):
        self.logged_in();old=(self.root/'session.json').read_bytes()
        self.fixture['subject']='other-subject';self.write_fixture();self.event('login')
        r=self.call('status');self.assertNotEqual(r.returncode,0);self.assertEqual((self.root/'session.json').read_bytes(),old)
        self.fixture['identity_rejected']=True;self.write_fixture()
        r=self.call('status');self.assertNotEqual(r.returncode,0);self.assertEqual((self.root/'session.json').read_bytes(),old)
    def test_expiry_preserves_existing_session(self):
        self.logged_in();old=(self.root/'session.json').read_bytes();self.event('login');(self.pending/'created').write_text('0')
        e=self.event('status');self.assertEqual(e['step'],'login');self.assertEqual((self.root/'session.json').read_bytes(),old)
    def test_cancel_targets_only_pending_request(self):
        self.logged_in();old=(self.root/'session.json').read_bytes();self.event('login');self.event('cancel')
        self.assertFalse(self.pending.exists());self.assertEqual((self.root/'session.json').read_bytes(),old)
        self.assertIn('/qrcode/cancel',(self.p/'calls').read_text())
    def test_recheck_and_local_uninstall(self):
        self.logged_in();self.assertEqual(self.event('status')['step'],'configure')
        r=self.call('',entry='--uninstall');self.assertEqual(r.returncode,0,r.stdout+r.stderr);self.assertFalse(self.root.exists())
    def test_device_binding_survives_separate_operations(self):
        self.logged_in();self.event('status')
        session=json.loads((self.root/'session.json').read_text())
        calls=[json.loads(line) for line in (self.p/'calls').read_text().splitlines()]
        self.assertTrue(session['deviceid']);self.assertEqual({item['deviceid'] for item in calls},{session['deviceid']})
        self.assertEqual(session['subject'],'fixture-subject');self.assertIn('fixture-auth-cookie',session['cookies'])
        self.assertFalse((self.root/'cookies.txt').exists());self.assertFalse((self.root/'identity.json').exists())
    def test_official_case_normalization_and_opaque_request_id(self):
        self.fixture.update(states=['scanned','success'],requestid='fixture/request+id=ok:123');self.write_fixture()
        self.assertIn('id=fixture%2Frequest%2Bid%3Dok%3A123&',self.event('login')['link'])
        self.assertEqual(self.event('status')['step'],'authorize');self.assertEqual(self.event('status')['step'],'configure')
        request=json.loads((self.p/'calls').read_text().splitlines()[1]);self.assertEqual(json.loads(request['body'])['requestId'],self.fixture['requestid'])
    def test_invalid_cookie_evidence_never_becomes_session(self):
        for fixture in ({'comment_cookie':True},{'cookie_domain':'.unrelated.invalid'},{'cookie_expiry':1},{'cookie_subdomains':'FALSE'}):
            with self.subTest(fixture=fixture):
                self.fixture=fixture;self.write_fixture();self.event('login')
                result=self.call('status');self.assertNotEqual(result.returncode,0,result.stdout)
                self.assertFalse((self.root/'session.json').exists());self.assertFalse(self.pending.exists())
    def test_legacy_unbound_session_is_preserved_without_network(self):
        self.root.mkdir(mode=0o700)
        (self.root/'cookies.txt').write_text('legacy-local-cookie-record');(self.root/'cookies.txt').chmod(0o600)
        (self.root/'identity.json').write_text('{"subject":"legacy-subject"}');(self.root/'identity.json').chmod(0o600)
        self.assertEqual(self.event('status')['step'],'login');self.assertFalse((self.p/'calls').exists())
        self.assertTrue((self.root/'cookies.txt').exists());self.assertTrue((self.root/'identity.json').exists())


if __name__=='__main__':unittest.main()

"""Actual generated shell/C fixtures with no real transport or speaker access.

All token/profile/model/stream responses below are conspicuous synthetic data.
Run inside unshare --net. This cannot prove official account acceptance.
"""
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import select
import signal
import subprocess
import tempfile
import time
import unittest
import urllib.parse

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[3]
spec=importlib.util.spec_from_file_location('claude_builder',HERE/'build_claude.py')
builder=importlib.util.module_from_spec(spec);spec.loader.exec_module(builder)
SUBJECT='11111111-2222-3333-4444-555555555555'
ORG='aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee'


def stream(text='故宫位于北京。',finish='end_turn'):
    pairs=[('message_start',{'message':{'type':'message','role':'assistant','content':[]}}),
           ('content_block_start',{'index':0,'content_block':{'type':'text','text':''}}),
           ('content_block_delta',{'index':0,'delta':{'type':'text_delta','text':text}}),
           ('content_block_stop',{'index':0}),
           ('message_delta',{'delta':{'stop_reason':finish}}),('message_stop',{})]
    return ''.join('event: '+kind+'\ndata: '+json.dumps(dict(type=kind,**body),ensure_ascii=False)+'\n\n' for kind,body in pairs)


FAKE_CURL=r'''#!/usr/bin/env python3
import json,os,sys,time
from pathlib import Path
a=sys.argv[1:];root=Path(os.environ['FIXTURE']);fixture=json.loads((root/'fixture.json').read_text());url=a[-1]
def arg(key):return a[a.index(key)+1] if key in a else ''
config=Path(arg('--config')).read_text();body=json.loads(Path(arg('--data-binary')[1:]).read_text()) if '--data-binary' in a else None
with (root/'calls').open('a') as f:f.write(json.dumps({'url':url,'body':body,'config':config})+'\n')
status=fixture.get('http_status',{}).get(url,200)
if url=='https://platform.claude.com/v1/oauth/token':result=fixture['token']
elif url=='https://api.anthropic.com/api/oauth/profile':result=fixture.get('profile',{'account':{'uuid':'11111111-2222-3333-4444-555555555555'},'organization':{'uuid':'aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee','organization_type':'claude_pro'}})
elif url=='https://api.anthropic.com/v1/models?limit=100':result=fixture.get('models',{'data':[{'id':'fixture-model-one','display_name':'Fixture One'},{'id':'fixture-model-two','display_name':'Fixture Two'}],'has_more':False})
elif url=='https://api.anthropic.com/v1/messages':
 if status!=200 and '--fail' in a:sys.stdout.write(str(status));raise SystemExit(22)
 with Path(arg('--output')).open('w') as out:
  pieces=fixture['stream'].split('event: content_block_stop',1)
  out.write(pieces[0]);out.flush()
  if fixture.get('delay'):time.sleep(fixture['delay'])
  if len(pieces)>1:out.write('event: content_block_stop'+pieces[1]);out.flush()
 sys.stdout.write(str(status));raise SystemExit(0)
else:raise SystemExit('unexpected URL; no real HTTP implementation is available')
Path(arg('--output')).write_text(json.dumps(result));sys.stdout.write(str(status))
'''


class ClaudeTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp=tempfile.TemporaryDirectory();cls.p=Path(cls.temp.name)
        cls.codec=Path(os.environ['CLAUDE_CODEC_TEST_BINARY']) if os.environ.get('CLAUDE_CODEC_TEST_BINARY') else cls.p/'codec'
        cls.tool=cls.p/'tool';cls.settings=cls.p/'settings'
        if not os.environ.get('CLAUDE_CODEC_TEST_BINARY'):
            subprocess.run(['gcc','-O1','-fsanitize=undefined','-fno-sanitize-recover=all','-Wall','-Wextra',str(HERE/'claude-codec.c'),'-o',str(cls.codec)],check=True)
        subprocess.run(['gcc','-O1',str(ROOT/'runtime/model-adapter/model-tool.c'),'-lcrypto','-o',str(cls.tool)],check=True,stderr=subprocess.DEVNULL)
        subprocess.run(['gcc','-O1','-DLX06_SETTINGS_DIR="'+str(cls.p/'settings-data')+'"',str(ROOT/'runtime/model-adapter/script-settings.c'),'-o',str(cls.settings)],check=True)
    @classmethod
    def tearDownClass(cls):cls.temp.cleanup()
    def setUp(self):
        self.temp_case=tempfile.TemporaryDirectory();self.addCleanup(self.temp_case.cleanup);self.p=Path(self.temp_case.name)
        self.accounts=self.p/'accounts';self.pending=self.p/'pending';self.script=self.p/'claude_account.sh'
        builder.build(self.script,self.codec,ROOT/'scripts/examples/user-scripts/V20261031.1-rc23/grok_account.sh')
        text=self.script.read_text().replace('TOOL=/usr/bin/lx06-model-tool','TOOL='+str(self.tool)).replace('SETTINGS=/usr/lib/lx06/script-settings','SETTINGS='+str(self.settings)).replace('ROOT=/data/lx06/model-accounts','ROOT='+str(self.accounts)).replace('LOGIN_PENDING=/tmp/lx06-claude-login','LOGIN_PENDING='+str(self.pending)).replace('/tmp/lx06-account.XXXXXX',str(self.p/'work.XXXXXX'))
        self.script.write_text(text)
        bin_dir=self.p/'bin';bin_dir.mkdir();(bin_dir/'curl').write_text(FAKE_CURL);(bin_dir/'curl').chmod(0o755)
        self.env={**os.environ,'FIXTURE':str(self.p),'LX06_PROVIDER_CODEC':str(self.codec),'PATH':str(bin_dir)+':'+os.environ['PATH']}
        self.fixture={'token':{'access_token':'fixture-claude-access','refresh_token':'fixture-claude-refresh','token_type':'Bearer','expires_in':3600,'scope':'user:profile user:inference'},'stream':stream()}
        self.write_fixture()
    def write_fixture(self):(self.p/'fixture.json').write_text(json.dumps(self.fixture))
    def record(self):return self.accounts/'claude/credentials.json'
    def calls(self):return [json.loads(s) for s in (self.p/'calls').read_text().splitlines()] if (self.p/'calls').exists() else []
    def call(self,action,values=None,entry='--web-action',history=None):
        body={'values':values or {}}
        if history is not None:body['input']=history
        args=['sh',str(self.script),entry]+([action] if entry=='--web-action' else [])
        r=subprocess.run(args,input=json.dumps(body).encode(),capture_output=True,env=self.env,timeout=12)
        for private in (b'fixture-claude-access',b'fixture-claude-refresh',SUBJECT.encode(),ORG.encode()):self.assertNotIn(private,r.stdout+r.stderr)
        self.assertEqual(list(self.p.glob('work.*')),[])
        return r
    def login(self):
        r=self.call('login');self.assertEqual(r.returncode,0,r.stdout+r.stderr)
        event=json.loads(r.stdout);self.assertEqual(event['step'],'authorize');return event
    def complete(self):
        code='fixture-code#'+(self.pending/'state').read_text()
        return self.call('complete-login',{'auth_code':code})
    def logged_in(self):
        self.login();r=self.complete();self.assertEqual(r.returncode,0,r.stdout+r.stderr)
    def codec_call(self,action,body,args=()):return subprocess.run([str(self.codec),action,*map(str,args)],input=body.encode(),capture_output=True,timeout=5)

    def test_schema_steps_no_key_no_transient_save(self):
        _,schema=builder.schema();self.assertEqual([s['id'] for s in schema['flow']['steps']],['login','authorize','configure'])
        fields=next(a['fields'] for a in schema['actions'] if a['id']=='save')
        self.assertNotIn('auth_code',fields);self.assertNotIn('question',fields)
        self.assertNotIn('api_key',json.dumps(schema));self.assertEqual(next(f for f in schema['fields'] if f['name']=='model')['options'],[])

    def test_manual_pkce_and_private_pending_without_requests(self):
        event=self.login();u=urllib.parse.urlsplit(event['link']);q=urllib.parse.parse_qs(u.query)
        self.assertEqual(u.scheme+'://'+u.netloc+u.path,'https://claude.com/cai/oauth/authorize')
        self.assertEqual(q['redirect_uri'],['https://platform.claude.com/oauth/code/callback']);self.assertEqual(q['code'],['true'])
        self.assertEqual(q['scope'],['user:profile user:inference']);self.assertNotIn('client_secret',q)
        verifier=(self.pending/'verifier').read_bytes();expected=__import__('base64').urlsafe_b64encode(hashlib.sha256(verifier).digest()).rstrip(b'=').decode()
        self.assertEqual(q['code_challenge'],[expected]);self.assertEqual(q['code_challenge_method'],['S256'])
        self.assertEqual(self.pending.stat().st_mode&0o777,0o700)
        for f in self.pending.iterdir():self.assertEqual(f.stat().st_mode&0o777,0o600)
        self.assertEqual(self.calls(),[])

    def test_state_mismatch_and_missing_fragment_never_exchange(self):
        self.login()
        for code in ('fixture-code#wrong-state','fixture-code','bad\ncode#state','x#y#z'):
            self.assertNotEqual(self.call('complete-login',{'auth_code':code}).returncode,0)
        self.assertEqual(self.calls(),[]);self.assertTrue(self.pending.exists())

    def test_identity_checked_atomic_save_and_one_use(self):
        self.login();state=(self.pending/'state').read_text();verifier=(self.pending/'verifier').read_text()
        r=self.complete();self.assertEqual(r.returncode,0,r.stdout+r.stderr);self.assertFalse(self.pending.exists())
        record=json.loads(self.record().read_text());self.assertEqual(record['subject'],SUBJECT);self.assertEqual(record['organization'],ORG)
        self.assertEqual(self.record().stat().st_mode&0o777,0o600);self.assertNotIn('auth_code',record)
        request=self.calls()[0]['body'];self.assertEqual(request['state'],state);self.assertEqual(request['code_verifier'],verifier);self.assertNotIn('client_secret',request)
        self.assertNotEqual(self.call('complete-login',{'auth_code':'fixture-code#'+state}).returncode,0);self.assertEqual(len(self.calls()),2)

    def test_expired_pending_preserves_existing_account(self):
        self.logged_in();before=self.record().read_bytes();self.login();(self.pending/'created').write_text('0')
        r=self.complete();self.assertNotEqual(r.returncode,0);self.assertFalse(self.pending.exists());self.assertEqual(self.record().read_bytes(),before)

    def test_different_account_bad_scope_and_bad_token_identity_preserve_record(self):
        self.logged_in();before=self.record().read_bytes()
        for kind in ('different','scope','claim'):
            self.fixture['token']={'access_token':'fixture-claude-access','refresh_token':'fixture-claude-refresh','token_type':'Bearer','expires_in':3600,'scope':'user:profile user:inference'}
            self.fixture.pop('profile',None)
            if kind=='different':self.fixture['profile']={'account':{'uuid':'22222222-2222-3333-4444-555555555555'},'organization':{'uuid':ORG}}
            if kind=='scope':self.fixture['token']['scope']='user:inference'
            if kind=='claim':self.fixture['token']['account']={'uuid':'22222222-2222-3333-4444-555555555555'}
            self.write_fixture();self.login();self.assertNotEqual(self.complete().returncode,0);self.assertEqual(self.record().read_bytes(),before)

    def test_refresh_rechecks_identity_and_keeps_old_refresh_if_omitted(self):
        self.logged_in();record=json.loads(self.record().read_text());record['expires_at']='1';self.record().write_text(json.dumps(record))
        del self.fixture['token']['refresh_token'];self.fixture['token']['access_token']='fixture-rotated-access';self.write_fixture()
        r=self.call('models');self.assertEqual(r.returncode,0,r.stdout+r.stderr)
        saved=json.loads(self.record().read_text());self.assertEqual(saved['refresh_token'],'fixture-claude-refresh');self.assertEqual(saved['access_token'],'fixture-rotated-access')
        refresh=[x for x in self.calls() if x['body'] and x['body'].get('grant_type')=='refresh_token'][0]
        self.assertEqual(refresh['body']['scope'],'user:profile user:inference');self.assertNotIn('client_secret',refresh['body'])

    def test_failed_refresh_identity_never_overwrites(self):
        self.logged_in();record=json.loads(self.record().read_text());record['expires_at']='1';self.record().write_text(json.dumps(record));before=self.record().read_bytes()
        self.fixture['profile']={'account':{'uuid':'22222222-2222-3333-4444-555555555555'},'organization':{'uuid':ORG}};self.write_fixture()
        self.assertNotEqual(self.call('models').returncode,0);self.assertEqual(self.record().read_bytes(),before)

    def test_real_multiple_model_ids_and_complete_catalog_guard(self):
        self.logged_in();r=self.call('models');self.assertEqual(r.returncode,0,r.stdout+r.stderr)
        values=json.loads(r.stdout)['options']['model'];self.assertEqual([x['value'] for x in values],['fixture-model-one','fixture-model-two'])
        self.fixture['models']={'data':[{'id':'fixture-model-one','display_name':'Fixture'}],'has_more':True};self.write_fixture()
        r=self.call('models');self.assertNotEqual(r.returncode,0);self.assertNotIn(b'options',r.stdout)

    def test_complete_history_and_messages_stream(self):
        self.logged_in();history=[{'role':'user','content':'请用两句话介绍北京故宫。'},{'role':'assistant','content':'故宫位于北京。'},{'role':'user','content':'继续说第二句话。'}]
        r=self.call('',{'model':'fixture-model-two'},entry='--model-request',history=history)
        self.assertEqual(r.returncode,0,r.stdout+r.stderr);events=[json.loads(x) for x in r.stdout.splitlines()]
        self.assertEqual(events,[{'delta':'故宫位于北京。'},{'done':True}])
        request=self.calls()[-1];self.assertEqual(request['url'],'https://api.anthropic.com/v1/messages');self.assertEqual(request['body']['messages'],history)
        self.assertTrue(request['body']['stream']);self.assertNotIn('system',request['body']);self.assertNotIn('x-api-key',request['config'].lower())
        self.assertIn('LX06-XiaoAI-WebAdmin/claude-research',request['config']);self.assertNotIn('claude-code/2',request['config'])

    def test_first_text_is_forwarded_before_transport_eof(self):
        self.logged_in();self.fixture['delay']=1.5;self.write_fixture()
        body={'values':{'model':'fixture-model-one'},'input':[{'role':'user','content':'请介绍故宫。'}]}
        p=subprocess.Popen(['sh',str(self.script),'--model-request'],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,env=self.env,start_new_session=True)
        self.addCleanup(lambda: p.poll() is None and os.killpg(p.pid,signal.SIGKILL))
        p.stdin.write(json.dumps(body).encode());p.stdin.close();started=time.monotonic()
        ready,_,_=select.select([p.stdout],[],[],1.2);self.assertTrue(ready,'first text waited for the whole transport')
        event=json.loads(p.stdout.readline());self.assertEqual(event,{'delta':'故宫位于北京。'});self.assertLess(time.monotonic()-started,1.2);self.assertIsNone(p.poll())
        rest=p.stdout.read();err=p.stderr.read();p.stdout.close();p.stderr.close()
        self.assertEqual(p.wait(timeout=5),0,err);self.assertIn(b'"done":true',rest)
        self.assertEqual(list(self.p.glob('work.*')),[])

    def test_http_or_incomplete_stream_never_emits_done(self):
        self.logged_in()
        for mode in ('truncated','http','max_tokens','tool'):
            self.fixture['stream']=stream();self.fixture['http_status']={}
            if mode=='truncated':self.fixture['stream']=stream().split('event: message_delta')[0]
            if mode=='http':self.fixture['http_status']={'https://api.anthropic.com/v1/messages':403}
            if mode=='max_tokens':self.fixture['stream']=stream(finish='max_tokens')
            if mode=='tool':self.fixture['stream']=stream(finish='tool_use')
            self.write_fixture();r=self.call('',{'model':'fixture-model-one'},entry='--model-request',history=[{'role':'user','content':'问题'}])
            self.assertNotEqual(r.returncode,0);self.assertNotIn(b'"done":true',r.stdout)

    def test_text_test_collects_real_visible_delta(self):
        self.logged_in();r=self.call('test',{'model':'fixture-model-one','question':'请介绍故宫。'})
        self.assertEqual(r.returncode,0,r.stdout+r.stderr);self.assertEqual(json.loads(r.stdout)['message'],'故宫位于北京。')

    def test_codec_rejects_bad_history_unicode_models_and_sequence(self):
        model=self.p/'model';model.write_text('fixture-model-one')
        for body in ({'input':[]},{'input':[{'role':'system','content':'bad'}]},{'input':[{'role':'assistant','content':'bad'}]},{'input':[{'role':'user','content':''}]}):
            self.assertNotEqual(self.codec_call('claude-request',json.dumps(body),[model]).returncode,0)
        for raw in ('{"input":[],"input":[]}', '{"data":[{"id":"m","display_name":"\\ud800"}]}'):
            self.assertNotEqual(self.codec_call('claude-models',raw).returncode,0)
        self.assertNotEqual(self.codec_call('claude-stream',stream().replace('"index": 0','"index": 1')).returncode,0)
        self.assertNotEqual(self.codec_call('claude-stream',stream().rstrip()).returncode,0)

    def test_reasoning_signature_are_not_spoken(self):
        head=stream().split('event: content_block_start')[0]
        pairs=[('content_block_start',{'index':0,'content_block':{'type':'thinking','thinking':''}}),('content_block_delta',{'index':0,'delta':{'type':'thinking_delta','thinking':'fixture-secret-thinking'}}),('content_block_delta',{'index':0,'delta':{'type':'signature_delta','signature':'fixture-private-signature'}}),('content_block_stop',{'index':0})]
        middle=''.join('event: '+kind+'\ndata: '+json.dumps(dict(type=kind,**body))+'\n\n' for kind,body in pairs)
        tail='event: content_block_start'+stream().split('event: content_block_start',1)[1]
        tail=tail.replace('"index": 0','"index": 1')
        r=self.codec_call('claude-stream',head+middle+tail);self.assertEqual(r.returncode,0,r.stderr)
        self.assertNotIn(b'fixture-secret',r.stdout);self.assertNotIn(b'fixture-private',r.stdout);self.assertEqual(json.loads(r.stdout)['delta'],'故宫位于北京。')

    def test_uninstall_is_provider_isolated_and_clears_pending(self):
        self.logged_in();other=self.accounts/'grok';other.mkdir(mode=0o700);(other/'credentials.json').write_text('other-account-must-stay')
        self.login();before=len(self.calls());r=self.call('',entry='--uninstall')
        self.assertEqual(r.returncode,0,r.stdout+r.stderr);self.assertFalse(self.pending.exists());self.assertFalse((self.accounts/'claude').exists())
        self.assertEqual((other/'credentials.json').read_text(),'other-account-must-stay');self.assertEqual(len(self.calls()),before)

    def test_symlink_record_is_refused_without_touching_target(self):
        self.logged_in();outside=self.p/'outside';outside.write_text('preserve');self.record().unlink();self.record().symlink_to(outside)
        count=len(self.calls());self.assertNotEqual(self.call('status').returncode,0);self.assertEqual(outside.read_text(),'preserve');self.assertEqual(len(self.calls()),count)


if __name__=='__main__':unittest.main()

"""Hunyuan voice protocol/lifecycle fixtures; no real account, ASR or audio.

Real generated shell and native C run against fake curl only. This does not
qualify the candidate as tested on an actual speaker or accepted by Tencent.
"""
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

HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('hunyuan_voice_builder',HERE/'build_voice_candidate.py')
builder=importlib.util.module_from_spec(spec);spec.loader.exec_module(builder)

FAKE_CURL=r'''#!/usr/bin/env python3
import json,os,re,sys,time
from pathlib import Path
a=sys.argv[1:];root=Path(os.environ['FIXTURE']);url=a[-1]
# curl options end in the URL; all sites outside this finite local fixture fail.
assert url.startswith('https://api.hunyuan.tencent.com/'), 'outside HTTP forbidden'
path=url[len('https://api.hunyuan.tencent.com'):]
def arg(k):return a[a.index(k)+1] if k in a else ''
f=json.loads((root/'fixture.json').read_text());conf=Path(arg('--config')).read_text()
def setting(k):return re.search(r'^'+k+r' = "([^"\n]*)"$',conf,re.M).group(1)
jar=Path(setting('cookie'));nextjar=Path(setting('cookie-jar'))
body=json.loads(Path(arg('--data-binary')[1:]).read_text()) if arg('--data-binary') else None
with (root/'calls').open('a') as out:out.write(json.dumps({'path':path,'body':body,'config':conf})+'\n')
status=200
cookie='# Netscape HTTP Cookie File\napi.hunyuan.tencent.com\tTRUE\t/\tTRUE\t2147483647\tlogin\tfixture-auth-cookie\n'
if path=='/api/new-portal/login/phonelogin':
 assert body=={'phoneNumber':'13800138000','verificationCode':'654321'}
 result={'code':0};nextjar.write_text(cookie)
elif path=='/api/new-portal/getuserinfo':
 result={'code':0,'data':{'uid':f.get('subject','fixture-subject')}}
 if f.get('identity_rejected'):result={'code':401}
 nextjar.write_text(jar.read_text())
elif path=='/api/agent/model/list':
 assert body=={'agentId':'HunyuanDefault'}
 result={'modelList':[{'chatModelId':'server-model','modelName':'混元真实模型'},
                      {'chatModelId':'server-model-two','modelName':'混元第二模型'}]}
 if f.get('models_rejected'):result={'code':403,'modelList':[]}
 nextjar.write_text(jar.read_text())
elif path=='/api/new-portal/generate/id':
 assert body=={'agentId':'HunyuanDefault','forceNew':True}
 count=root/'generate-count';n=int(count.read_text())+1 if count.exists() else 1;count.write_text(str(n))
 result={'id':'fixture-chat-'+str(n)};nextjar.write_text(jar.read_text())
elif path.startswith('/api/new-portal/stop/chat/'):result={'code':0}
elif path.startswith('/api/new-portal/chat/'):
 assert body['agentId']=='HunyuanDefault' and body['model']=='gpt_175B_0404'
 assert body['prompt']==body['displayPrompt'] and body['plugin']=='Adaptive' and body['version']=='v2'
 assert body['chatModelId'] in ['server-model','server-model-two']
 assert 'chat_version: v1' in conf and 'X-AgentID: HunyuanDefault' in conf
 status=f.get('chat_http',200)
 with Path(arg('--output')).open('w') as out:
  wire=f.get('wire','event: speech_type\ndata: text\n\ndata: {"type":"text","msg":"北京故宫"}\n\ndata: {"type":"text","msg":"位于北京市中心。"}\n\ndata: [DONE]\n\n')
  for part in wire.split('\n\n'):
   if not part:continue
   out.write(part+'\n\n');out.flush()
   if '北京故宫' in part:
    (root/'first-delta').write_text('yes')
    deadline=time.monotonic()+5
    while f.get('hold') and not (root/'release').exists() and time.monotonic()<deadline:time.sleep(.03)
 nextjar.write_text(jar.read_text());sys.stdout.write(str(status));sys.exit(22 if status>=400 and '--fail' in a else 0)
else:raise SystemExit('unexpected fixture API, outside network disabled')
Path(arg('--output')).write_text(json.dumps(result));sys.stdout.write(str(status))
'''


class HunyuanVoiceTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory();cls.b=Path(cls.tmp.name)
        cls.tool=cls.b/'tool';cls.codec=cls.b/'codec';cls.settings=cls.b/'settings'
        adapter=HERE.parents[1]
        subprocess.run(['gcc','-O1',str(adapter/'model-tool.c'),'-lcrypto','-o',str(cls.tool)],check=True,stderr=subprocess.DEVNULL)
        subprocess.run(['gcc','-O1',str(HERE.parent/'provider-codec.c'),'-o',str(cls.codec)],check=True)
        subprocess.run(['gcc','-O1','-DLX06_SETTINGS_DIR="'+str(cls.b/'store')+'"',str(adapter/'script-settings.c'),'-o',str(cls.settings)],check=True)
        cls.generated=builder.build(cls.b/'hunyuan_account.sh',cls.codec,adapter.parents[1]/'build/rc23-scripts/grok_account.sh')

    @classmethod
    def tearDownClass(cls):cls.tmp.cleanup()

    def setUp(self):
        self.tmpcase=tempfile.TemporaryDirectory();self.addCleanup(self.tmpcase.cleanup);self.p=Path(self.tmpcase.name)
        self.root=self.p/'accounts';self.script=self.p/'hunyuan_account.sh'
        text=self.generated.read_text().replace('TOOL=/usr/bin/lx06-model-tool','TOOL='+str(self.tool))
        text=text.replace('SETTINGS=/usr/lib/lx06/script-settings','SETTINGS='+str(self.settings))
        text=text.replace('ROOT=/data/lx06/model-accounts','ROOT='+str(self.root)).replace('/tmp/lx06-account.XXXXXX',str(self.p/'work.XXXXXX'))
        self.script.write_text(text)
        bindir=self.p/'bin';bindir.mkdir();(bindir/'curl').write_text(FAKE_CURL);(bindir/'curl').chmod(0o755)
        self.env={**os.environ,'FIXTURE':str(self.p),'PATH':str(bindir)+':'+os.environ['PATH']}
        self.fixture={};self.write_fixture()
        self.sessions=[]
        self.addCleanup(self.clear_sessions)

    def clear_sessions(self):
        for d in self.sessions:d.cleanup()

    def session(self):
        d=tempfile.TemporaryDirectory(prefix='lx06-account-mic.');self.sessions.append(d)
        return str(Path(d.name)/'tencent-chat')

    def write_fixture(self):(self.p/'fixture.json').write_text(json.dumps(self.fixture))

    def request(self,question='请用两句话介绍北京故宫。',history=None):
        return {'values':{'model':'server-model'},'input':history or [{'role':'user','content':question}]}

    def args(self,action=None):
        return ['sh',str(self.script),'--model-request'] if action is None else ['sh',str(self.script),'--web-action',action]

    def call(self,action=None,request=None,state=None):
        env={**self.env,**({'LX06_TENCENT_CHAT_STATE':state} if state else {})}
        r=subprocess.run(self.args(action),input=json.dumps(request or {'values':{}}).encode(),capture_output=True,env=env,timeout=7)
        self.assert_clean(r)
        return r

    def assert_clean(self,r):
        for private in [b'fixture-auth-cookie',b'fixture-subject',b'13800138000',b'654321']:
            self.assertNotIn(private,r.stdout+r.stderr)
        self.assertEqual(list(self.p.glob('work.*')),[],r.stdout+r.stderr)

    def login(self):
        r=self.call('sms-login',{'values':{'account':'13800138000','sms_code':'654321'}})
        self.assertEqual(r.returncode,0,r.stdout+r.stderr)

    def calls(self):
        p=self.p/'calls';return [json.loads(x) for x in p.read_text().splitlines()] if p.exists() else []

    def events(self,r):return [json.loads(x) for x in r.stdout.splitlines()]

    def test_actual_schema_has_no_guessed_model_and_frozen_tail_diffs_only(self):
        r=subprocess.run([str(self.settings),'show',str(self.script)],capture_output=True,timeout=3)
        self.assertEqual(r.returncode,0,r.stdout+r.stderr)
        schema=builder.schema()[1];model=next(f for f in schema['fields'] if f['name']=='model')
        self.assertEqual(model['options'],[]);self.assertNotIn('default',model)
        adapter=HERE.parents[1];source=(adapter.parents[1]/'build/rc23-scripts/grok_account.sh').read_text()
        marker='# Included independently in each upload.';source=source[source.index(marker):]
        actual=self.generated.read_text();actual=actual[actual.index(marker):]
        actual=actual.replace('    export LX06_TENCENT_CHAT_STATE="$SESSION/tencent-chat"\n','')
        actual=actual.replace('        rm -f "$SESSION/tencent-chat"\n','')
        self.assertEqual(actual,source)

    def test_unconfigured_load_has_no_model_and_starts_no_network(self):
        r=self.call('load')
        self.assertEqual(r.returncode,0,r.stdout+r.stderr)
        event=self.events(r)[0]
        self.assertEqual(event['step'],'login')
        self.assertNotIn('model',event['values'])
        self.assertEqual(self.calls(),[])
        r=subprocess.run(['sh',str(self.script),'--configured','--session-worker'],
                         input=b'',capture_output=True,env={k:v for k,v in self.env.items() if k!='MODEL_ID'},timeout=3)
        self.assertNotEqual(r.returncode,0)
        self.assertIn('请先在扩展中登录'.encode(),r.stdout)
        self.assertEqual(self.calls(),[])

    def test_one_shot_stream_has_complete_question_and_done_only_after_success(self):
        self.login();r=self.call(request=self.request())
        self.assertEqual(r.returncode,0,r.stdout+r.stderr)
        self.assertEqual(self.events(r),[{'delta':'北京故宫'},{'delta':'位于北京市中心。'},{'done':True}])
        call=next(c for c in self.calls() if c['path'].startswith('/api/new-portal/chat/'))
        self.assertEqual(call['body']['prompt'],'请用两句话介绍北京故宫。')

    def test_real_model_list_and_text_test_share_protocol(self):
        self.login();r=self.call('models')
        self.assertEqual(r.returncode,0,r.stdout+r.stderr)
        self.assertEqual([e['value'] for e in self.events(r)[0]['options']['model']],['server-model','server-model-two'])
        r=self.call('test',{'values':{'model':'server-model','question':'介绍故宫'}})
        self.assertEqual(r.returncode,0,r.stdout+r.stderr)
        self.assertEqual(self.events(r),[{'message':'北京故宫位于北京市中心。'}])

    def test_each_voice_session_owns_its_server_context(self):
        self.login();state=self.session()
        self.assertEqual(self.call(request=self.request(),state=state).returncode,0)
        history=[{'role':'user','content':'问题一'},{'role':'assistant','content':'回答一'},{'role':'user','content':'第二轮完整问题'}]
        self.assertEqual(self.call(request=self.request(history=history),state=state).returncode,0)
        self.assertEqual(self.call(request=self.request(),state=self.session()).returncode,0)
        chats=[c for c in self.calls() if c['path'].startswith('/api/new-portal/chat/')]
        self.assertEqual([c['path'] for c in chats],['/api/new-portal/chat/fixture-chat-1','/api/new-portal/chat/fixture-chat-1','/api/new-portal/chat/fixture-chat-2'])
        self.assertEqual(chats[1]['body']['prompt'],'第二轮完整问题')
        self.assertEqual(Path(state).stat().st_mode&0o777,0o600)

    def test_missing_history_state_or_changed_account_model_never_sends(self):
        self.login();state=self.session()
        history=[{'role':'user','content':'旧问题'},{'role':'assistant','content':'旧回答'},{'role':'user','content':'新问题'}]
        before=len(self.calls())
        self.assertNotEqual(self.call(request=self.request(history=history),state=state).returncode,0)
        self.assertEqual(len(self.calls()),before)
        self.assertEqual(self.call(request=self.request(),state=state).returncode,0)
        old=Path(state).read_bytes();body=self.request();body['values']['model']='server-model-two';before=len(self.calls())
        self.assertNotEqual(self.call(request=body,state=state).returncode,0)
        self.assertEqual(len(self.calls()),before);self.assertEqual(Path(state).read_bytes(),old)

    def test_partial_http_rejection_and_post_identity_failure_never_done(self):
        self.login()
        for f in [{'wire':'event: speech_type\ndata: text\n\ndata: {"type":"text","msg":"半句"}\n\n'},
                  {'chat_http':403},{'identity_rejected':True}]:
            with self.subTest(f=f):
                self.fixture=f;self.write_fixture();r=self.call(request=self.request())
                self.assertNotEqual(r.returncode,0)
                self.assertNotIn({'done':True},self.events(r))

    def test_first_delta_arrives_before_network_finish(self):
        self.login();self.fixture={'hold':True};self.write_fixture()
        p=subprocess.Popen(self.args(),stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,env=self.env,start_new_session=True)
        try:
            p.stdin.write(json.dumps(self.request()).encode());p.stdin.close();p.stdin=None
            ready,_,_=select.select([p.stdout],[],[],3);self.assertTrue(ready)
            self.assertEqual(json.loads(p.stdout.readline()),{'delta':'北京故宫'})
            self.assertIsNone(p.poll());(self.p/'release').write_text('yes')
            stdout,stderr=p.communicate(timeout=5);r=subprocess.CompletedProcess(p.args,p.returncode,stdout,stderr)
            self.assertEqual(r.returncode,0,r.stdout+r.stderr);self.assert_clean(r)
            self.assertIn({'done':True},self.events(r))
        finally:
            if p.poll() is None:os.killpg(p.pid,signal.SIGKILL);p.communicate(timeout=3)

    def test_cancel_stops_transport_and_parser_then_next_turn_can_continue(self):
        self.login();self.fixture={'hold':True};self.write_fixture();state=self.session()
        env={**self.env,'LX06_TENCENT_CHAT_STATE':state}
        p=subprocess.Popen(self.args(),stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,env=env,start_new_session=True)
        try:
            p.stdin.write(json.dumps(self.request()).encode());p.stdin.close();p.stdin=None
            ready,_,_=select.select([p.stdout],[],[],3);self.assertTrue(ready);p.stdout.readline()
            os.killpg(p.pid,signal.SIGTERM)
            stdout,stderr=p.communicate(timeout=5);r=subprocess.CompletedProcess(p.args,p.returncode,stdout,stderr)
            self.assertNotEqual(r.returncode,0);self.assertNotIn({'done':True},self.events(r));self.assert_clean(r)
            self.assertEqual(len([c for c in self.calls() if c['path'].startswith('/api/new-portal/stop/chat/')]),1)
        finally:
            if p.poll() is None:os.killpg(p.pid,signal.SIGKILL);p.communicate(timeout=3)
        self.fixture={};self.write_fixture()
        history=[{'role':'user','content':'旧问题'},{'role':'assistant','content':'已打断回答'},{'role':'user','content':'接下来继续'}]
        r=self.call(request=self.request(history=history),state=state)
        self.assertEqual(r.returncode,0,r.stdout+r.stderr)
        self.assertIn({'done':True},self.events(r))


if __name__=='__main__':unittest.main()

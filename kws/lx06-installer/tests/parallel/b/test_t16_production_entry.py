"""Normal executable + original owned session-run + real local TLS, no devices.

Run as a script: the existing namespace pattern gives private /tmp ownership,
PID and loopback. No fixture permission macro is added to the tested core.
"""
import fcntl,hashlib,json,os,queue,socket,subprocess,sys,tempfile,time,unittest
from pathlib import Path
import test_t267_bridge_profile as tls

INSTALLER=Path(__file__).resolve().parents[3]
CORE=INSTALLER/'runtime/dialogue-core'

class ProductionEntry(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        assert os.environ.get('LX06_T16_INSIDE')=='1'
        cls.binary=Path(os.environ['LX06_T16_BINARY']).resolve()
        cls.work=Path(tempfile.mkdtemp(prefix='t16-normal-',dir='/var/tmp'))
        cls.commands=[]
        cls.cert,cls.key=cls.work/'cert.pem',cls.work/'key.pem'
        cls.command(['openssl','req','-x509','-newkey','rsa:2048','-nodes','-days','1','-subj','/CN=T16 local test',
                     '-addext','subjectAltName=IP:127.0.0.1','-keyout',cls.key,'-out',cls.cert])
        pub=subprocess.run(['openssl','x509','-in',cls.cert,'-pubkey','-noout'],check=True,capture_output=True).stdout
        der=subprocess.run(['openssl','pkey','-pubin','-outform','DER'],input=pub,check=True,capture_output=True).stdout
        cls.pin=hashlib.sha256(der).hexdigest()
        cls.runner=cls.work/'session-run'
        cls.command(['gcc','-std=c11','-O2','-Wall','-Wextra','-Werror','-Wno-unused-function','-Wno-misleading-indentation',
            '-I'+str(INSTALLER/'hooks/xiaoai'),INSTALLER/'hooks/xiaoai/session-run.c','-o',cls.runner])
        reader=cls.work/'reader.c'
        reader.write_text(r"""#define _GNU_SOURCE
#include "result_inbox.h"
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
static int no(void *c,const br_result *r){(void)c;(void)r;return 0;}
static int original(void *c,const br_result *r){return r->origin==1&&!strcmp(r->command_id,c);}
int main(int argc,char **argv){
 if(argc!=4)return 2;br_store store;int d=open(argv[1],O_RDONLY|O_DIRECTORY|O_CLOEXEC);
 br_inbox *q=calloc(1,sizeof(*q));if(d<0||!q||br_store_open(&store,d))return 3;close(d);
 if(br_inbox_open_sync(q,&store,no,original,argv[2]))return 4;
 int valid=q->count==1&&q->rows[0].result.origin==1&&
  !strcmp(q->rows[0].result.command_id,argv[2])&&!strcmp(q->rows[0].result.local.script,"fixture.sh")&&
  !strcmp(q->rows[0].result.local.revision,argv[3])&&!q->rows[0].result.code[0]&&q->rows[0].state==BR_SILENT;
 printf("{\"rows\":%u,\"exact_command\":%s,\"origin\":%u,\"state\":%u}\n",q->count,valid?"true":"false",q->count?q->rows[0].result.origin:0,q->count?q->rows[0].state:0);
 br_store_close(&store);free(q);return valid?0:5;
}
""")
        cls.reader=cls.work/'reader'
        cls.command(['gcc','-std=c11','-O2','-Wall','-Wextra','-Werror','-Wno-misleading-indentation',
            '-I'+str(CORE/'bridge'),reader,CORE/'bridge/inbox_store.c',CORE/'bridge/result_inbox.c','-o',cls.reader])
        manifest=json.loads((cls.binary.parent/'manifest.json').read_text())
        assert manifest['fixture'] is False and manifest['normal_phone_profile']
        assert manifest['test_permission_macros']==[]

    @classmethod
    def command(cls,command):
        command=list(map(str,command));r=subprocess.run(command,capture_output=True,text=True,timeout=120)
        cls.commands.append(dict(command=command,exit_code=r.returncode,stdout=r.stdout,stderr=r.stderr))
        (cls.work/'commands.json').write_text(json.dumps(cls.commands,indent=2))
        if r.returncode:raise AssertionError(r.stdout+r.stderr)
        return r

    def setUp(self):
        self.case=self.work/(self.id().split('.')[-1]+'-'+str(time.time_ns()));self.case.mkdir(mode=0o700)
        self.root=self.case/'data';self.root.mkdir(mode=0o700)
        for name in ('apps','script-settings','bridge-flows','bridge-results'):(self.root/name).mkdir(mode=0o700)
        (self.root/'script-settings/.lock').touch(mode=0o600)
        flow=self.root/'bridge-flows/bridge_flows.json';flow.write_text('{"version":1,"flows":[]}');flow.chmod(0o600)
        self.peer=None;self.received=[]

    def seed(self,token=tls.TOKEN,wake='synthetic selection'):
        self.peer=tls.Peer(self,handler=self.serve)
        fields=[dict(name=n,label=n,type='password' if n=='token' else 'text',maxBytes=2048) for n in ('host','port','ca_file','token','spki')]
        schema=dict(version=1,title='T16',fields=fields,actions=[dict(id='save',label='save',fields=[x['name'] for x in fields])])
        script=self.root/'apps/fixture.sh'
        script.write_text('#!/bin/sh\n# LX06-AUDIO-MODE: phone-bridge\n# LX06-BRIDGE-PROTO: 2.0\n# LX06-PHONE-APPS: doubao\n# LX06-LOCALWAKEUP: on\n# LX06-OFFICIALWAKEUP: on\n# 小爱通道唤醒词: select example\n# LX06-LOCAL-CHANNEL: '+wake+'\n# LX06-DOUBAO-AUDIO: mic=close,speaker=close,ring=close\n# LX06-EXTENSION-BEGIN\n# '+json.dumps(schema)+'\n# LX06-EXTENSION-END\nexit 2\n')
        script.chmod(0o600)
        values=dict(host='127.0.0.1',port=str(self.peer.port),ca_file=str(self.cert),token=token,spki=self.pin)
        record=self.root/'script-settings/fixture.sh.json';record.write_text(json.dumps(values));record.chmod(0o600)
        self.revision=hashlib.sha256(record.read_bytes()).hexdigest();self.original={p:p.read_bytes() for p in (script,record,self.cert)}

    def serve(self,peer,connection):
        opcode,raw=tls.read_ws(connection);self.assertEqual(opcode,2)
        epoch=int.from_bytes(raw[16:24],'little');body=json.loads(raw[48:]);self.received.append(body)
        self.assertEqual(body['action'],'caps.request');self.assertEqual(body['v'],2);self.assertIn('wake_text',body);self.assertEqual(raw[24:32],bytes(8))
        caps=json.loads((INSTALLER/'runtime/common/bridge-contract/caps.fixture.json').read_text())
        caps['features']=[] # Current frozen peer has no provisional session.command_id.
        caps['apps']=[dict(app='doubao',audio=dict(mic='input',speaker='output',ring='ringtone'),
            hook_protocol=dict(min='1.0',max='1.0'),ops=[dict(name='call.start',params={},session='keep',timeout_ms=30000)])]
        connection.sendall(tls.ws(tls.wire(32,caps,epoch=epoch)))
        opcode,raw=tls.read_ws(connection);body=json.loads(raw[48:]);self.received.append(body)
        self.assertEqual(body['action'],'doubao.call.start');self.assertEqual(body['v'],2);self.assertEqual(body['wake_text'],self.received[0]['wake_text']);self.assertEqual(raw[24:32],bytes(8))
        command=body['command_id'];self.assertEqual(len(command),36);self.assertEqual(command[14],'7')
        connection.sendall(tls.ws(tls.wire(6,dict(command_id=command,task_id='original-task',state='started'),epoch=epoch)))
        if getattr(self,'disconnect_after_ack',False):
            connection.shutdown(socket.SHUT_RDWR);connection.close();peer.socket.settimeout(1)
            try:
                extra,_=peer.socket.accept();extra.close();self.reconnects=1
            except socket.timeout:self.reconnects=0
            return
        connection.sendall(tls.ws(tls.wire(32,dict(kind='result',command_id=command,task_id='original-task',text='synthetic ready',json=dict(connected=True)),epoch=epoch)))
        connection.settimeout(2)
        try:
            while connection.recv(1024):pass
        except (ConnectionError,OSError):pass

    def invoke(self,owned=True,**updates):
        a,b=socket.socketpair(socket.AF_UNIX,socket.SOCK_SEQPACKET)
        q=dict(v=1,script_id='fixture.sh',wake_source='local_wake',wake_text='synthetic selection',action='call.start',target='doubao');q.update(updates)
        a.send(tls.encoded(q));env={**os.environ,'LX06_PHONE_DATA_ROOT':str(self.root),'DC_TRACE_STARTUP':'1'}
        command=[str(self.binary),'--phone-fd',str(b.fileno())]
        if owned:command=[str(self.runner),'run','t16-normal',*command]
        p=subprocess.Popen(command,pass_fds=(b.fileno(),),env=env,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
        b.close();a.close();stdout,stderr=p.communicate(timeout=12)
        (self.case/'stdout').write_bytes(stdout);(self.case/'stderr').write_bytes(stderr)
        self.assertNotIn(b'DC_HOST_FIXTURE',stderr)
        return p.returncode

    def tearDown(self):
        if self.peer:self.peer.close()
        for p,data in getattr(self,'original',{}).items():self.assertEqual(p.read_bytes(),data)

    def test_normal_owned_local_source_tls_one_command_k6_and_release(self):
        self.seed();rc=self.invoke();self.assertEqual(rc,0,((self.case/'stderr').read_text(), self.received, len(self.peer.requests)))
        self.assertEqual([r['action'] for r in self.received],['caps.request','doubao.call.start'])
        result=self.command([self.reader,self.root/'bridge-results',self.received[1]['command_id'],self.revision])
        self.assertTrue(json.loads(result.stdout)['exact_command'])
        with (self.root/'script-settings/.lock').open('rb') as f:fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
        with Path('/tmp/lx06-session.owner').open('rb') as f:fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
        self.assertEqual(Path('/tmp/lx06-session.owner').stat().st_size,0)

    def test_normal_unicode_carrier_and_original_wake_metadata(self):
        self.seed(wake='合成选择')
        carrier=self.root/'bridge-flows/bridge_flows.json'
        carrier.write_text(json.dumps(dict(version=1,flows=[dict(name='中文流程',steps=[dict(id='s0',action='doubao.call.status',params={})])]),ensure_ascii=False))
        self.assertEqual(self.invoke(wake_text='合成选择'),0,(self.case/'stderr').read_text())
        self.assertEqual([r['wake_text'] for r in self.received],['合成选择','合成选择'])

    def test_sent_disconnect_is_unknown_with_zero_automatic_redial(self):
        self.disconnect_after_ack=True;self.reconnects=None;self.seed()
        self.assertNotEqual(self.invoke(),0)
        self.peer.thread.join(2);self.assertFalse(self.peer.thread.is_alive());self.assertEqual(self.reconnects,0)
        self.assertEqual([r['action'] for r in self.received],['caps.request','doubao.call.start'])
        r=subprocess.run([str(self.reader),str(self.root/'bridge-results'),self.received[1]['command_id'],self.revision],capture_output=True,text=True)
        self.assertEqual(r.returncode,5);self.assertEqual(json.loads(r.stdout)['rows'],0)
        # OS closes resources on this failed process exit. This is NOT durable
        # UNKNOWN recovery: no restarted process or new UUID is sent here.

    def test_unowned_normal_binary_refuses_before_source_or_tls(self):
        self.seed();self.assertEqual(self.invoke(owned=False),77);self.assertEqual(self.peer.requests,[]);self.assertEqual(self.received,[])

    def test_native_no_match_refuses_before_tls(self):
        self.seed();self.assertNotEqual(self.invoke(wake_text='unmatched original text'),0);self.assertEqual(self.peer.requests,[]);self.assertEqual(self.received,[])

    def test_real_authentication_failure_has_no_business_command(self):
        self.seed(token='wrong_token_'+'z'*40);self.assertNotEqual(self.invoke(),0);self.assertEqual(self.received,[])
        self.assertEqual(len(self.peer.requests),1)

if __name__=='__main__':
    if '--inside' not in sys.argv:
        env={**os.environ,'LX06_T16_INSIDE':'1','PYTHONDONTWRITEBYTECODE':'1'}
        raise SystemExit(subprocess.run(['unshare','--mount','--pid','--net','--fork','--mount-proc',sys.executable,str(Path(__file__).resolve()),'--inside',*sys.argv[1:]],env=env).returncode)
    sys.argv.remove('--inside')
    subprocess.run(['mount','--make-rprivate','/'],check=True)
    subprocess.run(['mount','-t','tmpfs','-o','mode=1777','tmpfs','/tmp'],check=True)
    subprocess.run(['ip','link','set','lo','up'],check=True)
    unittest.main()

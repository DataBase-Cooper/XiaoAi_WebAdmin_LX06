"""Test-only original settings save/run-script -> normal main -> dc_session.

The link wrapper observes the actual session configuration after calling the
original dc_session_open. Its extra decision check uses the original pure
dc_control on a copy; it performs no second business operation or audio I/O.
"""
import argparse, hashlib, importlib.util, json, os, signal, socket, subprocess, sys, time
from pathlib import Path

WRAPPER = r'''#define _GNU_SOURCE
#include "session.h"
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <unistd.h>
int __real_dc_session_open(dc_session *,uint64_t,const dc_config *,const dc_session_ops *,const char *,uint64_t);
int __wrap_dc_session_open(dc_session *s,uint64_t epoch,const dc_config *config,const dc_session_ops *ops,const char *wake,uint64_t now){
 int rc=__real_dc_session_open(s,epoch,config,ops,wake,now);if(rc)return rc;
 const char *path=getenv("T15_OBSERVATION"),*trigger=getenv("T15_TRIGGER");
 if(!path||!trigger)return rc;
 int fd=open(path,O_WRONLY|O_CREAT|O_EXCL|O_CLOEXEC,0600);if(fd<0)return -1;
 dc_control probe=s->control;dc_tag tag=dc_control_reply(&probe,7,now+10);dc_decision decision;
 int checked=dc_control_text(&probe,tag,trigger,0,0,now+11,&decision);
 dprintf(fd,"%u %u %u %.3f %u %u %d\n%s\n%s\n",s->control.config.barge_any,s->control.config.idle_ms,
  s->control.config.tail_ms,s->control.config.gain_db,decision.actions,decision.interrupt_matched,checked,
  s->control.config.interrupt,s->control.config.goodbye);fsync(fd);close(fd);return rc;
}
'''

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--base', type=Path, required=True)
    ap.add_argument('--build', required=True)
    ap.add_argument('--phase', required=True)
    ap.add_argument('--inside', action='store_true')
    args = ap.parse_args()
    if not args.inside:
        command = ['unshare', '--mount', '--pid', '--net', '--fork', '--mount-proc', sys.executable, str(Path(__file__).resolve()), '--inside', *sys.argv[1:]]
        return subprocess.run(command).returncode
    subprocess.run(['mount', '--make-rprivate', '/'], check=True)
    subprocess.run(['mount', '-t', 'tmpfs', '-o', 'mode=1777', 'tmpfs', '/tmp'], check=True)
    subprocess.run(['ip', 'link', 'set', 'lo', 'up'], check=True)
    base = args.base.resolve(); inst = base/'repo/kws/lx06-installer'; core = inst/'runtime/dialogue-core'
    out = base/('consumer-'+args.phase); out.mkdir()
    commands = []
    def run(command, **kwargs):
        p = subprocess.run(list(map(str, command)), capture_output=True, text=True, timeout=120, **kwargs)
        commands.append(dict(command=list(map(str, command)), exit_code=p.returncode, stdout=p.stdout, stderr=p.stderr))
        (out/'commands.json').write_text(json.dumps(commands, indent=2)+'\n')
        if p.returncode: raise RuntimeError(p.stderr[-3000:]+p.stdout[-1000:])
        return p
    wrapper = out/'observer.c'; wrapper.write_text(WRAPPER)
    binary = out/'observed-normal-core'
    run(['gcc', '-std=c11', '-O2', '-Wall', '-Wextra', '-Werror', '-I'+str(core), wrapper,
         *sorted((inst/'build'/args.build/'objects').glob('*.o')), '-Wl,--wrap=dc_session_open',
         '-pthread', '-ldl', '-lopus', '-lm', '-lssl', '-lcrypto', '-o', binary])
    runner = out/'session-run'
    run(['gcc', '-std=c11', '-O2', '-Wno-unused-function', '-Wno-misleading-indentation',
         '-I'+str(inst/'hooks/xiaoai'), inst/'hooks/xiaoai/session-run.c', '-o', runner])
    sys.path.insert(0, str(inst/'tests/parallel/b'))
    import test_t267_bridge_profile as tls
    cert, key = out/'cert.pem', out/'key.pem'
    run(['openssl', 'req', '-x509', '-newkey', 'rsa:2048', '-nodes', '-days', '1', '-subj', '/CN=T15 inheritance',
         '-addext', 'subjectAltName=IP:127.0.0.1', '-keyout', key, '-out', cert])
    pub = subprocess.check_output(['openssl','x509','-in',str(cert),'-pubkey','-noout'])
    der = subprocess.run(['openssl','pkey','-pubin','-outform','DER'], input=pub, capture_output=True, check=True).stdout
    pin = hashlib.sha256(der).hexdigest()
    cases = [
        dict(name='blank_saved_keyword', ctl=True, declared='', saved_mode='0', expected='saved first,saved second', trigger='saved second'),
        dict(name='blank_saved_voice', ctl=True, declared='', saved_mode='1', expected='saved first,saved second', trigger='saved first'),
        dict(name='declared_pipe_override', ctl=True, declared='declared first|declared second', saved_mode='0', expected='declared first,declared second', trigger='declared second'),
        dict(name='saved_ctl_override', ctl=True, declared='declared first|declared second', stored_ctl='stored first|stored second', saved_mode='1', expected='stored first,stored second', trigger='stored second'),
        dict(name='no_ctl_preserves_saved', ctl=False, declared='declared first|declared second', saved_mode='0', expected='saved first,saved second', trigger='saved first'),
        dict(name='oversize_token_refuses', ctl=True, declared='x'*128, saved_mode='0', expected=None, trigger='xx'),
    ]
    results = []
    for case in cases:
        path = out/case['name']; path.mkdir(mode=0o700)
        root = path/'data'; root.mkdir(mode=0o700)
        apps = root/'apps'; apps.mkdir(mode=0o755)
        settings = root/'script-settings'; settings.mkdir(mode=0o700)
        (settings/'.lock').touch(mode=0o600)
        observation = path/'actual-session.txt'
        class Owner:
            def __init__(self): self.raw=[]
            def fail(self, message): raise AssertionError(message)
            def assertFalse(self, value):
                if value: raise AssertionError(value)
            def assertEqual(self, left, right, message=''):
                if left != right: raise AssertionError((message,left,right))
        owner = Owner(); owner.cert=cert; owner.key=key
        def serve(peer, connection):
            try:
                opcode, raw = tls.read_ws(connection); owner.raw.append(raw.hex())
                if opcode != 2 or json.loads(raw[48:])['action'] != 'caps.request': raise AssertionError('original caps')
                epoch = int.from_bytes(raw[16:24], 'little')
                caps=json.loads((inst/'runtime/common/bridge-contract/caps.fixture.json').read_text());caps['features']=[]
                caps['apps']=[dict(app='doubao',audio=dict(mic='input',speaker='output',ring='ringtone'),hook_protocol=dict(min='1.0',max='1.0'),ops=[dict(name='call.start',params={},session='keep',timeout_ms=30000)])]
                connection.sendall(tls.ws(tls.wire(32,caps,epoch=epoch)))
                opcode, raw = tls.read_ws(connection); owner.raw.append(raw.hex())
                body=json.loads(raw[48:])
                connection.sendall(tls.ws(tls.wire(40,dict(command_id=body['command_id'],code='unsupported'),epoch=epoch)))
                connection.settimeout(2)
                try:
                    while connection.recv(1024): pass
                except (OSError,ConnectionError): pass
            except (EOFError,ConnectionError,OSError): pass
        test_token='synthetic_token_'+'x'*32
        peer = tls.Peer(owner, handler=serve, token=test_token)
        fields=[dict(name=n,label=n,type='password' if n=='token' else 'text',maxBytes=2048) for n in ('host','port','ca_file','token','spki')]
        mapping={'interrupt':'PHONE_INTERRUPT','goodbye':'PHONE_GOODBYE','barge':'PHONE_BARGE_ANY','idle':'PHONE_IDLE_SECONDS','tail':'PHONE_TAIL_MS','gain':'PHONE_MIC_GAIN_DB'}
        fields += [dict(name=n,label=n,type='text',maxBytes=512,env=v,default='script default' if n in ('interrupt','goodbye') else '0') for n,v in mapping.items()]
        schema=dict(version=1,title='T15 inheritance',fields=fields,actions=[dict(id='save',label='save',fields=[x['name'] for x in fields])])
        script=apps/'fixture.sh'
        header='#!/bin/sh\n# LX06-EXEC: shell-fd-v1\n# LX06-AUDIO-MODE: phone-bridge\n# LX06-BRIDGE-PROTO: 2.0\n# LX06-PHONE-APPS: doubao\n# LX06-LOCALWAKEUP: on\n# LX06-OFFICIALWAKEUP: on\n# LX06-LOCAL-CHANNEL: synthetic selection\n# LX06-DOUBAO-AUDIO: mic=close,speaker=close,ring=close\n'
        if case['ctl']: header += '# LX06-DOUBAO-CTL: synthetic control => doubao.call.status\n'
        header += '# LX06-DOUBAO-BARGEIN: '+case['declared']+'\n# LX06-EXTENSION-BEGIN\n# '+json.dumps(schema)+'\n# LX06-EXTENSION-END\nexec 9<&-\nexec "$T15_BINARY" "$@"\n'
        script.write_text(header); script.chmod(0o755)
        record=settings/'fixture.sh.json'
        if case.get('stored_ctl'):
            record.write_text(json.dumps({'lx06_ctl_v1':json.dumps({'LX06-DOUBAO-BARGEIN':case['stored_ctl']})}));record.chmod(0o600)
        helper=path/'script-settings'
        run(['gcc','-std=c11','-O2','-D'+'LX06_SETTINGS_DIR='+json.dumps(str(settings)),inst/'runtime/model-adapter/script-settings.c','-o',helper])
        values=dict(host='127.0.0.1',port=str(peer.port),ca_file=str(cert),token=test_token,spki=pin,
                    interrupt='saved first,saved second',goodbye='saved goodbye',barge=case['saved_mode'],idle='123',tail='456',gain='1.25')
        env={**os.environ,**{v:'ambient conflict' if n in ('interrupt','goodbye') else '0' for n,v in mapping.items()}}
        run([helper,'save',script],input=json.dumps(dict(action='save',values=values)),env=env)
        before_record=record.read_bytes()
        a,b=socket.socketpair(socket.AF_UNIX,socket.SOCK_SEQPACKET)
        a.send(tls.encoded(dict(v=1,script_id='fixture.sh',wake_source='local_wake',wake_text='synthetic selection',action='call.start',target='doubao')))
        env.update(LX06_PHONE_DATA_ROOT=str(root),T15_BINARY=str(binary),T15_OBSERVATION=str(observation),T15_TRIGGER=case['trigger'],DC_MAX_SECONDS='3')
        process=subprocess.Popen([str(runner),'run','t15-inheritance',str(helper),'run-script',str(script),'--phone-fd',str(b.fileno())],pass_fds=(b.fileno(),),env=env,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
        a.close();b.close()
        try: stdout,stderr=process.communicate(timeout=8)
        except subprocess.TimeoutExpired:
            process.terminate();stdout,stderr=process.communicate(timeout=3)
        peer.close();(path/'stdout').write_bytes(stdout);(path/'stderr').write_bytes(stderr)
        observed=None
        if observation.exists():
            lines=observation.read_text().splitlines();nums=lines[0].split()
            observed=dict(barge_any=int(nums[0]),idle_ms=int(nums[1]),tail_ms=int(nums[2]),gain_db=float(nums[3]),actions=int(nums[4]),matched=int(nums[5]),decision_rc=int(nums[6]),interrupt=lines[1],goodbye=lines[2])
        if case['expected'] is None: passed=observed is None and process.returncode!=0
        else:
            passed=observed is not None and observed['interrupt']==case['expected'] and observed['goodbye']=='saved goodbye' and observed['barge_any']==int(case['saved_mode']) and observed['idle_ms']==123000 and observed['tail_ms']==456 and observed['gain_db']==1.25 and observed['matched']==1 and observed['actions']&3==3 and observed['decision_rc']==1
        passed=passed and record.read_bytes()==before_record
        result=dict(case=case,passed=passed,observed=observed,exit_code=process.returncode,settings_record_unchanged=record.read_bytes()==before_record,wire_frames=owner.raw,binary_sha256=digest(binary),helper_sha256=digest(helper),scope='actual original save/run-script + normal main + actual original dc_session config; TLS peer controlled and intentionally refuses business')
        (path/'result.json').write_text(json.dumps(result,indent=2)+'\n');results.append(result)
    summary=dict(phase=args.phase,passed=all(x['passed'] for x in results),results=results,normal_manifest_sha256=digest(inst/'build'/args.build/'manifest.json'),test_only_observer=True,device=False)
    (out/'result.json').write_text(json.dumps(summary,indent=2)+'\n');print(json.dumps(dict(phase=args.phase,passed=summary['passed'],cases=[dict(name=x['case']['name'],passed=x['passed'],observed=x['observed']) for x in results]),indent=2))
    return 0 if summary['passed'] else 1

if __name__=='__main__': raise SystemExit(main())

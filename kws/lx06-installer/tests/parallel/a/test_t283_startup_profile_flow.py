"""Actual A recognition delivery -> original selected profile -> durable FLOW.

Linux loopback peer/resources only. No device/runtime or closure authorization.
"""
from dataclasses import replace
import hashlib
import json
import os
from pathlib import Path
import shutil
import shlex
import subprocess
import sys
import tempfile
import unittest
import test_t283_generated_entry as entry
from test_t283_generated_consumer import declaration

ROOT=entry.ROOT
sys.path.insert(0,str(Path(__file__).parent.parent/'b'))
import test_t267_bridge_profile as tls

class StartupProfileFlow(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.work=Path(tempfile.mkdtemp(prefix='startup-profile-flow-',dir='/var/tmp'))
        print('STARTUP_PROFILE_WORK='+str(cls.work),flush=True)
        entry.load('generated_consumer_draft').stage(cls,ROOT)
        entry.load('generated_entry_draft').stage_entry(cls,ROOT)
        fixture=Path(__file__).parent/'shared/t283_startup_profile_flow_fixture.c'
        scalar_fixture=Path(__file__).parent/'shared/t283_startup_association_fixture.c'
        (cls.work/scalar_fixture.name).write_bytes(scalar_fixture.read_bytes())
        (cls.work/fixture.name).write_bytes(fixture.read_bytes())
        cls.wrapper.write_text(cls.wrapper.read_text()+'\n#include "'+fixture.name+'"\n')
        bridge=ROOT/'kws/lx06-installer/runtime/dialogue-core/bridge'
        cls.command += ['-DLX06_RECOGNITION_STARTUP_FIXTURE','-DLX06_SELECTED_SCRIPT_PROFILE_FIXTURE','-DLX06_SELECTED_FLOW_PROFILE_FIXTURE','-Wno-deprecated-declarations']
        cls.command += [str(bridge/n) for n in ('session.c','profile.c','profile_owner.c','flow_session.c','inbox_store.c',
            'flow_session_log.c','flow_owner_store.c','flow_owner_handoff.c','flow_session_ledger.c','result_inbox.c')]
        cls.command += [str(bridge/'../adapters/support/xiaozhi/ws_frame.c'),str(bridge/'../protocol.c'),'-lssl','-lcrypto']
        cls.report=Path(os.environ['LX06_A13_REPORT']) if os.environ.get('LX06_A13_REPORT') else None
        deps=subprocess.run([*cls.command,'-DRPF_RUNNER','-M','-MT','a13-profile-flow'],capture_output=True,text=True,timeout=60)
        if deps.returncode:raise AssertionError(deps.stdout+deps.stderr)
        paths=set()
        for line in deps.stdout.replace('\\\n',' ').splitlines():
            if line.strip():paths.update(Path(x).resolve() for x in shlex.split(line.partition(':')[2]))
        evidence=dict(candidate=str(ROOT),dependencies=[dict(path=str(x),sha256=hashlib.sha256(x.read_bytes()).hexdigest()) for x in sorted(paths)])
        (cls.work/'compiled-inputs.json').write_text(json.dumps(evidence,indent=2)+'\n')
        cls.runners=[]
        for name,flags in [('native',[]),('sanitized',['-O1','-g','-fsanitize=address,undefined','-fno-omit-frame-pointer','-fno-pie','-no-pie'])]:
            target=cls.work/name;cmd=[*cls.command,'-DRPF_RUNNER',*flags,'-o',str(target)]
            r=subprocess.run(cmd,capture_output=True,text=True,timeout=180)
            print('A13 compile='+json.dumps(dict(command=cmd,exit_code=r.returncode,stdout=r.stdout,stderr=r.stderr)),flush=True)
            if r.returncode:raise AssertionError(r.stdout+r.stderr)
            cls.runners.append(target)
            if cls.report:shutil.copyfile(target,cls.report/(name+'.elf'))
        for name in ('scripts','settings','flows'):(cls.work/name).mkdir(mode=0o700,exist_ok=True)
        cls.cert,cls.key=cls.work/'cert.pem',cls.work/'key.pem'
        subprocess.run(['openssl','req','-x509','-newkey','rsa:2048','-nodes','-days','1','-subj','/CN=SYNTHETIC A13',
            '-addext','subjectAltName=IP:127.0.0.1','-keyout',str(cls.key),'-out',str(cls.cert)],check=True,capture_output=True)
        cls.cert.chmod(0o600)
        pub=subprocess.run(['openssl','x509','-in',str(cls.cert),'-pubkey','-noout'],check=True,capture_output=True).stdout
        der=subprocess.run(['openssl','pkey','-pubin','-outform','DER'],input=pub,check=True,capture_output=True).stdout
        cls.pin=hashlib.sha256(der).hexdigest()

    def consume(self,mode):
        for runner in self.runners:
            frames=[]
            caps=dict(kind='caps',bridge=True,bridge_version='2.0',features=['session.command_id'],apps=[dict(app='demo',
                hook_protocol=dict(min='1.0',max='1.0'),audio=dict(mic='none',speaker='output',ring='none'),
                ops=[dict(name='perform',params=dict(detail=dict(type='string',min=1,max=64)),timeout_ms=5000,session='keep')])])
            def exchange(peer,conn):
                _,first=tls.read_ws(conn);frames.append(json.loads(first[48:]));conn.sendall(tls.ws(tls.wire(32,caps,epoch=4)))
                for i in range(2):
                    while True:
                        _,frame=tls.read_ws(conn)
                        if frame[6]==42:conn.sendall(tls.ws(tls.wire(43,frame[48:],epoch=4)));continue
                        if frame[6]==1:break
                    body=json.loads(frame[48:]);frames.append(body);cmd=body['command_id'];task='native-'+str(i)
                    conn.sendall(tls.ws(tls.wire(6,dict(command_id=cmd,task_id=task,state='started'),epoch=4,generation=5)))
                    if mode==1:peer.stop.wait(2);return
                    text=('step-one:' if i==0 else 'done:')+body['params']['detail']
                    conn.sendall(tls.ws(tls.wire(32,dict(kind='result',command_id=cmd,task_id='foreign' if mode==2 else task,text=text),epoch=4,generation=5)))
                    if mode==2:peer.stop.wait(2);return
                peer.stop.wait(2)
            peer=tls.Peer(self,handler=exchange)
            try:
                schema=json.loads(entry.extension(True))
                schema['model_intents'][0]['allow_model']=False
                schema['startup_bindings']=[dict(scope='local',row=0,branch=-1,intent='demo.perform',slots={})]
                schema['fields'] += [dict(name=n,label=n,type='password' if n=='token' else 'text',maxBytes=2048) for n in ('host','port','ca_file','token','spki')]
                d=declaration('fixed => perform detail=declared','fixed')
                d=replace(d,fields=tuple((k,('mic=close,speaker=close,ring=close' if k=='LX06-DEMO-AUDIO' else v)) for k,v in d.fields if k!='LX06-DEMO-CTL'),
                    candidates=tuple(c for c in d.candidates if c[0]!=3),extension=json.dumps(schema,separators=(',',':')))
                script=self.work/'scripts/demo.sh';script.write_text('#!/bin/sh\n'+d.header()+'\nexit 2\n');script.chmod(0o700)
                record={'detail':'spoken','fixture_rec':json.dumps({'recognition':{'fixed_enabled':True,'regex_enabled':False},'model_understanding':{'enabled':False},'channels':{'local':{'mode':'regex'},'official':{'mode':'off'}}},separators=(',',':'))};record.update(host='127.0.0.1',port=str(peer.port),ca_file=str(self.cert),token=tls.TOKEN,spki=self.pin,
                    lx06_ctl_v1=json.dumps({'LX06-LOCAL-CHANNEL':'saved fixed'},separators=(',',':')))
                record_path=self.work/'settings/demo.sh.json';record_path.write_text(json.dumps(record,separators=(',',':')));record_path.chmod(0o600)
                flow=dict(version=1,flows=[dict(name='sample',inputs=dict(TEXT=dict(type='string',min=1,max=64)),steps=[
                    dict(id='step0',action='demo.perform',params=dict(detail={'$ref':'input.TEXT'})),
                    dict(id='step1',action='demo.perform',params=dict(detail={'$ref':'steps.step0.text'}))],output={'$ref':'steps.step1.text'})])
                path=self.work/'flows/saved.json';path.write_text(json.dumps(flow,separators=(',',':')));path.chmod(0o600)
                state=self.work/'state'
                if state.exists():shutil.rmtree(state)
                state.mkdir(mode=0o700)
                source_hashes={str(p.relative_to(self.work)):hashlib.sha256(p.read_bytes()).hexdigest() for p in (script,record_path,path)}
                run=subprocess.run([str(runner),str(mode)],capture_output=True,text=True,timeout=30,
                    env={**os.environ,'ASAN_OPTIONS':'detect_leaks=1:halt_on_error=1','UBSAN_OPTIONS':'halt_on_error=1:print_stacktrace=1'})
                print('A13 consumer='+json.dumps(dict(binary=runner.name,mode=mode,sources=source_hashes,exit_code=run.returncode,
                    stdout=run.stdout,stderr=run.stderr,frames=frames)),flush=True)
                self.assertEqual(run.returncode,0,run.stdout+run.stderr)
                if mode==0:
                    self.assertEqual([x['action'] for x in frames],['caps.request','demo.perform','demo.perform'])
                    self.assertEqual(frames[1]['params']['detail'],'spoken');self.assertEqual(frames[2]['params']['detail'],'step-one:spoken')
                elif mode in (1,2,6):self.assertEqual(len(frames),2)
                elif mode==3:self.assertEqual(frames,[])
                elif mode in (4,5,7):self.assertEqual(len(frames),1)
            finally:peer.close()

    def test_actual_deterministic_startup_tls_two_results_k6_closed_retirement(self):self.consume(0)

if __name__=='__main__':unittest.main()

"""Actual TLS resource closure; original ticket authority remains separate."""
import ctypes as C
import hashlib
import json
import os
from pathlib import Path
import shlex
import ssl
import subprocess
import tempfile
import unittest
import test_t267_bridge_profile as original
import test_t283_accepted_profile as selected

ROOT=Path(__file__).resolve().parents[5]
INSTALLER=ROOT/'kws/lx06-installer'
BRIDGE=INSTALLER/'runtime/dialogue-core/bridge'
COMMON=INSTALLER/'runtime/common/bridge-contract'
HERE=Path(__file__).parent

class ProfileTransportClosed(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp=tempfile.TemporaryDirectory(prefix='profile-closed-',dir='/var/tmp')
        cls.addClassCleanup(cls.temp.cleanup);cls.work=Path(cls.temp.name)
        cls.cert=cls.work/'cert.pem';cls.key=cls.work/'key.pem'
        subprocess.run(['openssl','req','-x509','-newkey','rsa:2048','-nodes','-days','1',
            '-subj','/CN=SYNTHETIC TRANSPORT CLOSED','-addext','subjectAltName=IP:127.0.0.1',
            '-keyout',str(cls.key),'-out',str(cls.cert)],capture_output=True,check=True)
        public=subprocess.run(['openssl','x509','-in',str(cls.cert),'-pubkey','-noout'],capture_output=True,check=True).stdout
        der=subprocess.run(['openssl','pkey','-pubin','-outform','DER'],input=public,capture_output=True,check=True).stdout
        cls.pin=hashlib.sha256(der).hexdigest()
        sources=[COMMON/n for n in ('caps.c','caps_json.c','describe.c')]
        sources += [BRIDGE/n for n in ('wire.c','discovery.c','operation.c','session.c','profile.c')]
        sources += [HERE/'shared/profile_transport_closed_fixture.c',BRIDGE/'../adapters/support/xiaozhi/ws_frame.c']
        flags=['-std=c11','-Wall','-Wextra','-Werror','-Wno-deprecated-declarations','-O2','-fstack-usage']
        evidence=Path(os.environ.get('LX06_PROFILE_CLOSED_EVIDENCE',cls.work/'evidence'))
        evidence.mkdir(parents=True,exist_ok=True);cls.binaries=[]
        for name,extra in [('native',[]),('sanitized',['-O1','-g','-fsanitize=address,undefined',
                    '-fno-omit-frame-pointer','-fno-pie','-no-pie'])]:
            out=evidence/name;out.mkdir();objects=[];dependencies=[]
            for i,source in enumerate(sources):
                obj=out/(str(i)+'.o');dep=obj.with_suffix('.d')
                command=['gcc',*flags,*extra,'-MD','-MF',str(dep),'-c',str(source),'-o',str(obj)]
                result=subprocess.run(command,capture_output=True,text=True,timeout=120)
                (out/(str(i)+'-command.json')).write_text(json.dumps(command,indent=2)+'\n')
                (out/(str(i)+'-build.log')).write_text(result.stdout+result.stderr)
                if result.returncode:raise AssertionError(result.stdout+result.stderr)
                objects.append(obj)
                for text in shlex.split(dep.read_text().replace('\\\n',' ').partition(':')[2]):
                    p=Path(text).resolve();raw=p.read_bytes();digest=hashlib.sha256(raw).hexdigest()
                    target=out/'inputs'/digest;target.parent.mkdir(exist_ok=True)
                    if not target.exists():target.write_bytes(raw)
                    dependencies.append(dict(path=str(p),sha256=digest,object=str(obj)))
            binary=out/'consumer';command=['gcc',*extra,*map(str,objects),'-lssl','-lcrypto','-o',str(binary)]
            result=subprocess.run(command,capture_output=True,text=True,timeout=120)
            (out/'link-command.json').write_text(json.dumps(command,indent=2)+'\n')
            (out/'link.log').write_text(result.stdout+result.stderr)
            if result.returncode:raise AssertionError(result.stdout+result.stderr)
            (out/'dependencies.json').write_text(json.dumps(dependencies,indent=2)+'\n')
            (out/'binary.json').write_text(json.dumps(dict(sha256=hashlib.sha256(binary.read_bytes()).hexdigest()))+'\n')
            cls.binaries.append((name,binary,out))

    def exercise(self,mode):
        for name,binary,out in self.binaries:
            with self.subTest(mode=mode,build=name):
                def exchange(peer,connection):
                    _,request=original.read_ws(connection);peer.frames.put((2,request))
                    epoch=json.loads(request[48:])['epoch']
                    caps=json.loads((COMMON/'caps.fixture.json').read_text())
                    caps['features'].append('session.command_id')
                    connection.sendall(original.ws(original.wire(32,caps,epoch=epoch)))
                    if mode in ('replace','badpin'):
                        peer.stop.wait(2);return
                    _,request=original.read_ws(connection);peer.frames.put((2,request))
                    command=json.loads(request[48:])['command_id']
                    connection.sendall(original.ws(original.wire(6,dict(command_id=command,task_id='resource-task',state='started'),generation=5)))
                    if mode=='disconnect':return
                    connection.sendall(original.ws(original.wire(32,dict(kind='result',command_id=command,task_id='resource-task',text='done'),generation=5)))
                    peer.stop.wait(2)
                peer=original.Peer(self,handler=exchange)
                second=original.Peer(self,handler=exchange) if mode=='replace' else None
                try:
                    command=[str(binary),mode,str(peer.port),str(self.cert),'00'*32 if mode=='badpin' else self.pin,str(second.port if second else 0)]
                    result=subprocess.run(command,capture_output=True,text=True,timeout=15,
                        env={**os.environ,'ASAN_OPTIONS':'detect_leaks=1:abort_on_error=1','UBSAN_OPTIONS':'halt_on_error=1'})
                    (out/(mode+'-result.json')).write_text(json.dumps(dict(command=command,exit_code=result.returncode,
                        stdout=result.stdout,stderr=result.stderr),indent=2)+'\n')
                    self.assertEqual(result.returncode,0,result.stdout+result.stderr)
                    report=json.loads(result.stdout);self.assertTrue(report['transport_closed'])
                    self.assertFalse(report['ticket_auto_released'])
                    if mode not in ('replace','badpin'):self.assertTrue(report['ack_busy_close_refused'])
                finally:
                    peer.close()
                    if second:second.close()

    def test_ready_and_busy_close_are_not_resource_release(self):self.exercise('ready')
    def test_disconnect_closes_transport_but_retains_unknown_ticket(self):self.exercise('disconnect')
    def test_replacement_refuses_old_run_and_epoch(self):self.exercise('replace')
    def test_failed_tls_releases_actual_partial_transport(self):self.exercise('badpin')

class SelectedTransportClosed(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        selected.SelectedSource.setUpClass.__func__(cls)
        cls.lib.t15_transport_closed.argtypes=[C.c_void_p,C.c_uint64,C.c_uint64]

    def test_original_selected_owner_transport_close_keeps_unknown_source_held(self):
        def exchange(peer,connection):
            _,request=original.read_ws(connection);peer.frames.put((2,request))
            command=json.loads(request[48:])['command_id']
            connection.sendall(original.ws(original.wire(6,dict(command_id=command,task_id='selected-resource',state='started'),generation=5)))
            peer.stop.wait(2)
        peer=self.live(exchange)
        self.assertEqual(self.lib.t15_transport_closed(self.f,1,7),0)
        self.assertEqual(self.lib.t15_transport_closed(self.f,2,8),-1)
        raw=original.encoded(original.envelope('doubao.search',command=original.UUID[:-1]+'2',params={'query':'fixture'}))
        self.assertEqual(self.lib.t15_send(self.f,1,7,raw,len(raw)),1)
        peer.frames.get(timeout=1);self.wait(lambda value:value==2)
        self.lib.t15_close(self.f,1,7)
        self.assertEqual(self.lib.t15_transport_closed(self.f,1,7),1)
        self.assertEqual(self.lib.t15_get(self.f,2),1)
        self.assertEqual(self.lib.t15_get(self.f,4),1)
        self.assertEqual(self.lib.t15_release(self.f,1,7,0),0)
        self.assertEqual(self.lib.t15_source_close(self.f),-1)

# Reuse the original real source/owner/TLS setup without registering its
# unrelated existing test methods a second time.
for _name in ('setUp','cleanup_native','peer','seed','select','request','start','wait','control','live'):
    setattr(SelectedTransportClosed,_name,getattr(selected.SelectedSource,_name))
def selected_closed_compile(cls,command,**kw):
    # Keep the original SelectedSource and all original flags/assertions.
    # This NEW consumer alone captures actual dependencies for each C TU.
    folder=Path(os.environ.get('LX06_T15_NATIVE_REPORT', cls.work/'transport-closed-evidence'));folder.mkdir(parents=True,exist_ok=True)
    count=getattr(cls,'closed_compile_count',0);cls.closed_compile_count=count+1
    def observe(cmd):
        result=subprocess.run(cmd,capture_output=True,text=True,timeout=120,**kw)
        cls.commands.append(dict(command=cmd,exit_code=result.returncode,stdout=result.stdout,stderr=result.stderr))
        (folder/'compilations.json').write_text(json.dumps(cls.commands,indent=2)+'\n')
        if result.returncode:raise AssertionError(result.stdout+result.stderr)
    def compile_one(cmd,obj,dep):
        observe(cmd);rows=[]
        for token in shlex.split(dep.read_text().replace('\\\n',' ').partition(':')[2]):
            source=Path(token).resolve();data=source.read_bytes();digest=hashlib.sha256(data).hexdigest()
            target=folder/'inputs'/digest;target.parent.mkdir(exist_ok=True)
            if not target.exists():target.write_bytes(data)
            rows.append(dict(path=str(source),sha256=digest))
        (folder/(dep.stem+'-inputs.json')).write_text(json.dumps(dict(object=str(obj),object_sha256=hashlib.sha256(obj.read_bytes()).hexdigest(),dependencies=rows),indent=2)+'\n')
    sources=[(i,token) for i,token in enumerate(command) if str(token).endswith('.c')]
    if command[0]!='gcc' or not sources:observe(command);return
    if '-c' in command:
        obj=Path(command[command.index('-o')+1]);dep=folder/(str(count)+'-single.d')
        compile_one([*command[:command.index('-c')],'-MD','-MF',str(dep),*command[command.index('-c'):]],obj,dep)
        return
    first=sources[0][0];flags=[x for x in command[1:first] if x!='-shared'];replacement={}
    for order,(position,source) in enumerate(sources):
        obj=folder/(str(count)+'-'+str(order)+'.o');dep=obj.with_suffix('.d')
        compile_one(['gcc',*flags,'-MD','-MF',str(dep),'-c',source,'-o',str(obj)],obj,dep);replacement[position]=str(obj)
    observe([replacement.get(i,token) for i,token in enumerate(command)])
    binary=Path(command[command.index('-o')+1]);(folder/(str(count)+'-binary.json')).write_text(json.dumps(dict(path=str(binary),sha256=hashlib.sha256(binary.read_bytes()).hexdigest()))+'\n')
SelectedTransportClosed.run_compile=classmethod(selected_closed_compile)

if __name__=='__main__':unittest.main()

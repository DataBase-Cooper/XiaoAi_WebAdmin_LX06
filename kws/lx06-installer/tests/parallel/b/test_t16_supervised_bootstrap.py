"""Normal non-phone main borrows the exact ROM supervised NTTS broker.

Exact versioned supervised broker source on the real host kernel; original
owner/session-run/TTS/ALSA. Optional ARM/QEMU mode retains original checks and
currently rejects QEMU synthetic self-stat starttime0. ROM binary hash pinned.
Only lifecycle snapshot, SDK worker and URL decoder edges use synthetic local
helpers. No cloud, credentials, device or physical acoustic acceptance.
"""
import fcntl,hashlib,json,os,signal,socket,struct,subprocess,sys,time,tempfile,unittest
from pathlib import Path
import test_t16_production_entry as original
sys.path.insert(0,str(original.INSTALLER/"runtime/common/tests"))
from fake_asr import SpeakerASR

ROM_BROKER_SHA='03d1ab2a99938c96dbb47ec800022881e9f9182c93a011ba9b36d66bfa3ee28e'
ENDPOINT=Path('/tmp/run/lx06-native-audio-state/tts.sock')
WORKER=r"""#!/usr/bin/python3
import json,os,socket,struct,sys
from pathlib import Path
assert sys.argv[1]=='--session-worker' and sys.argv[3:]==['--control-fd','3']
snapshot=sys.stdin.buffer.read();assert snapshot==b'{"synthetic":true}\n'
channel=socket.socket(fileno=3);header=struct.Struct('<IHHQQII')
def send(kind,rid=0,generation=1,payload=b''):
 channel.send(header.pack(0x31544e4c,1,kind,rid,generation,len(payload),0)+payload)
send(16)
while True:
 data=channel.recv(8192)
 if not data:break
 magic,v,kind,rid,generation,n,code=header.unpack(data[:32]);assert (magic,v,n,code)==(0x31544e4c,1,len(data)-32,0)
 if kind==4:break
 if kind==2:
  with Path(os.environ['T16_NTTS_CASE']).joinpath('worker-requests.jsonl').open('a') as out:out.write(json.dumps(dict(kind=kind,rid=rid,generation=generation,text=data[32:].decode()),ensure_ascii=False)+'\n')
  send(19,rid,generation);send(17,rid,generation,b'https://fixture.invalid/synthetic')
"""
DECODER=r"""#!/usr/bin/python3
import struct,sys
assert sys.stdin.buffer.read()==b'https://fixture.invalid/synthetic'
pcm=struct.pack('<320h',*[i-160 for i in range(320)])
sys.stdout.buffer.write(struct.pack('<4sI4s4sIHHIIHH4sI',b'RIFF',len(pcm)+36,b'WAVE',b'fmt ',16,1,1,16000,32000,2,16,b'data',len(pcm))+pcm)
"""
SNAPSHOT=r"""#!/usr/bin/python3
import sys
assert len(sys.argv)==7 and sys.argv[1]=='--expect-pid' and sys.argv[3]=='--expect-birth' and sys.argv[5]=='--export-dir'
sys.stdout.buffer.write(b'{"synthetic":true}\n')
"""

def birth(pid):return int(Path('/proc/'+str(pid)+'/stat').read_text().rsplit(')',1)[1].split()[19])
class SupervisedBootstrap(original.ProductionEntry):
 @classmethod
 def setUpClass(cls):
  super().setUpClass()
  cls.broker_source=original.INSTALLER/'runtime/model-adapter/releases/V20261101.1-rc24/native-audio/src/runtime/model-adapter/experiments/native-tts-supervised-broker.c'
  cls.host_broker=cls.work/'original-supervised-broker'
  cls.command(['gcc','-std=c11','-O2','-Wall','-Wextra','-Werror','-Wno-misleading-indentation','-Wno-unused-function',cls.broker_source,'-o',cls.host_broker])
 def setUp(self):
  super().setUp();self.owned=[];self.channels=[];self.supervision=[]
  self.asr=SpeakerASR().__enter__();self.capture_directory=Path(tempfile.mkdtemp(prefix='t16bootmic-',dir='/tmp'));self.capture_directory.chmod(0o700)
  self.decoder=self.case/'decoder';self.decoder.write_text(DECODER);self.decoder.chmod(0o700)
  self.played=self.case/'played.raw';self.alsa=self.case/'alsa.conf';self.alsa.write_text('pcm.null { type null }\npcm.t16 { type file slave.pcm "null" file "'+str(self.played)+'" format "raw" }\n')
 def invoke_action(self):
  a,b=socket.socketpair(socket.AF_UNIX,socket.SOCK_SEQPACKET);a.send(json.dumps(dict(v=1,script_id='fixture.sh',wake_source='local_wake',wake_text='synthetic action',action='fixture.run',status='success')).encode())
  env={k:v for k,v in os.environ.items() if k not in ('LX06_NATIVE_TTS_SOCKET','LX06_NATIVE_TTS_SDK')};env.update(LX06_CONTROL_ASR_SOCKET=self.asr.path,DC_MIC_DIRECTORY=str(self.capture_directory),DC_PCM_DEVICE='t16',ALSA_CONFIG_PATH=str(self.alsa),LX06_NATIVE_TTS_DECODER=str(self.decoder),DC_TTS_BROKER='/does-not-exist/unused-managed-broker',DC_TTS_WORKER='/does-not-exist/unused-managed-worker',DC_TTS_SNAPSHOT_CLIENT='/does-not-exist/unused-snapshot-client',DC_MAX_SECONDS='8',DC_TRACE_STARTUP='1')
  command=[str(self.runner),'run','t16-normal-action-tts',str(self.binary),'--action-result-fd',str(b.fileno())];p=subprocess.Popen(command,pass_fds=(b.fileno(),),env=env,stdout=subprocess.PIPE,stderr=subprocess.PIPE);a.close();b.close()
  try:out,err=p.communicate(timeout=12)
  except BaseException:p.terminate();out,err=p.communicate(timeout=4);raise
  finally:
   (self.case/'stdout').write_bytes(out);(self.case/'stderr').write_bytes(err)
  self.assertFalse(list(Path('/tmp').glob('lx06-dialogue.*')),'normal caller must not create a competing private broker')
  return p.returncode
 def service(self):
  rom=Path(os.environ['LX06_ROM_ROOT']);broker=rom/'usr/lib/lx06/native-tts-broker';self.assertEqual(hashlib.sha256(broker.read_bytes()).hexdigest(),ROM_BROKER_SHA)
  ENDPOINT.parent.mkdir(parents=True,mode=0o700);ENDPOINT.parent.chmod(0o700)
  worker=self.case/'worker';worker.write_text(WORKER);worker.chmod(0o700);snapshot=self.case/'snapshot';snapshot.write_text(SNAPSHOT);snapshot.chmod(0o700);sdk=self.case/'sdk';sdk.write_bytes(b'synthetic SDK boundary, never loaded')
  self.export=Path(tempfile.mkdtemp(prefix='t16tts-',dir='/tmp'));self.export.chmod(0o700)
  mico=subprocess.Popen(['/bin/sleep','60']);self.owned.append(mico)
  parent,child=socket.socketpair(socket.AF_UNIX,socket.SOCK_SEQPACKET);parent.settimeout(.1);self.channels.append(parent)
  prefix=['/usr/bin/qemu-arm','-L',str(rom),str(broker)] if os.environ.get('LX06_T16_ARM_SUPERVISED_BROKER')=='1' else [str(self.host_broker)]
  command=[*prefix,'--serve','--socket',str(ENDPOINT),'--worker',str(worker),'--snapshot-client',str(snapshot),'--sdk',str(sdk),'--mico-pid',str(mico.pid),'--supervisor-status-fd',str(child.fileno()),'--mico-birth',str(birth(mico.pid)),'--factory-generation','1','--snapshot-export-dir',str(self.export)]
  self.broker_stderr=open(self.case/'broker.stderr','wb');server=subprocess.Popen(command,pass_fds=(child.fileno(),),env={**os.environ,'T16_NTTS_CASE':str(self.case)},stdout=subprocess.DEVNULL,stderr=self.broker_stderr);child.close();self.owned.append(server);self.server=server
  end=time.monotonic()+3
  while not ENDPOINT.exists() and server.poll() is None and time.monotonic()<end:time.sleep(.005)
  self.assertTrue(ENDPOINT.is_socket(),(server.poll(),(self.case/'broker.stderr').read_text()));self.socket_identity=(ENDPOINT.stat().st_dev,ENDPOINT.stat().st_ino)
 def test_default_normal_action_uses_versioned_supervised_broker_and_preserves_service(self):
  self.service();self.assertEqual(self.invoke_action(),0,(self.case/'stderr').read_text());self.assertEqual(self.played.read_bytes(),struct.pack('<320h',*[i-160 for i in range(320)]));requests=[json.loads(x) for x in (self.case/'worker-requests.jsonl').read_text().splitlines()];self.assertEqual([x['text'] for x in requests],['操作已完成。']);self.assertIsNone(self.server.poll());self.assertEqual((ENDPOINT.stat().st_dev,ENDPOINT.stat().st_ino),self.socket_identity)
  end=time.monotonic()+2
  while time.monotonic()<end:
   try:data=self.channels[0].recv(1024)
   except socket.timeout:continue
   if not data:break
   self.assertEqual(len(data),64);self.assertEqual(data[:4],b'NBS1');self.supervision.append(dict(kind=int.from_bytes(data[4:8],'little'),broker=int.from_bytes(data[12:16],'little'),worker=int.from_bytes(data[48:52],'little')))
   if self.supervision[-1]['kind']==2:break
  self.assertEqual([x['kind'] for x in self.supervision],[1,2]);self.assertTrue(all(x['broker']==self.server.pid for x in self.supervision));self.assertEqual(self.supervision[0]['worker'],self.supervision[1]['worker']);self.assertIsNone(self.server.poll(),'borrower close must not kill existing service')
  with Path('/tmp/lx06-session.owner').open('rb') as owner:fcntl.flock(owner,fcntl.LOCK_EX|fcntl.LOCK_NB);self.assertEqual(os.fstat(owner.fileno()).st_size,0)
  (self.case/'result.json').write_text(json.dumps(dict(normal_entry=True,fixture_permissions=False,default_socket=str(ENDPOINT),pinned_rom_arm_broker_sha256=ROM_BROKER_SHA,host_broker_source_sha256=hashlib.sha256(self.broker_source.read_bytes()).hexdigest(),arm_broker_executed=os.environ.get('LX06_T16_ARM_SUPERVISED_BROKER')=='1',exact_pcm=True,original_ntts_warm_request=True,managed_client_unused=True,broker_socket_preserved=True,actual_supervised_ready_withdraw=self.supervision,credentials=False,device=False,sdk_cloud=False),indent=2))
 def test_missing_default_service_fails_closed_without_legacy_spawn(self):
  self.assertFalse(ENDPOINT.exists());self.expected_refusal=True;self.assertNotEqual(self.invoke_action(),0);self.assertFalse(self.played.exists());self.assertFalse(ENDPOINT.exists());self.assertIn('event=bootstrap_error value=2',(self.case/'stderr').read_text())
 def test_unsafe_default_socket_fails_original_peer_gate_without_spawn(self):
  ENDPOINT.parent.mkdir(parents=True,mode=0o700);ENDPOINT.parent.chmod(0o700)
  listener=socket.socket(socket.AF_UNIX,socket.SOCK_SEQPACKET);listener.bind(str(ENDPOINT));listener.listen(1);self.channels.append(listener);ENDPOINT.chmod(0o666)
  self.expected_refusal=True;self.assertNotEqual(self.invoke_action(),0);self.assertFalse(self.played.exists());self.assertIn('event=bootstrap_error value=2',(self.case/'stderr').read_text())
 def tearDown(self):
  for p in reversed(self.owned):
   if p.poll() is None:p.terminate()
   try:p.wait(timeout=2)
   except subprocess.TimeoutExpired:p.kill();p.wait(timeout=2)
  for c in self.channels:c.close()
  if hasattr(self,'broker_stderr'):self.broker_stderr.close()
  if ENDPOINT.exists():ENDPOINT.unlink()
  if ENDPOINT.parent.exists():ENDPOINT.parent.rmdir()
  if getattr(self,'expected_refusal',False):
   self.assertIn(self.asr.errors,([],['unexpected socket failure']),'only intentional bootstrap-refusal ASR EOF/reset is expected')
   self.asr.__exit__(RuntimeError,None,None)
  else:self.asr.__exit__(None,None,None)
  super().tearDown()
def load_tests(loader,tests,pattern):return unittest.TestSuite(SupervisedBootstrap(name) for name in sorted(SupervisedBootstrap.__dict__) if name.startswith('test_'))
if __name__=='__main__':
 if '--inside' not in sys.argv:
  env={**os.environ,'LX06_T16_INSIDE':'1','PYTHONDONTWRITEBYTECODE':'1'};raise SystemExit(subprocess.run(['unshare','--mount','--pid','--net','--fork','--mount-proc',sys.executable,str(Path(__file__).resolve()),'--inside',*sys.argv[1:]],env=env).returncode)
 sys.argv.remove('--inside');subprocess.run(['mount','--make-rprivate','/'],check=True);subprocess.run(['mount','-t','tmpfs','-o','mode=1777','tmpfs','/tmp'],check=True);subprocess.run(['ip','link','set','lo','up'],check=True);unittest.main(verbosity=2)

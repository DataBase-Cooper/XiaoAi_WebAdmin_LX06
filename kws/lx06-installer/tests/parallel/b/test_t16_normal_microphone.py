"""Normal main/original passive capture -> same source/profile/Wire MIC.

Local TLS hardware-boundary tests only. Real phone-C combination is separate;
these controlled ACK/READY responses never certify a real phone call.
"""
import fcntl,json,os,signal,socket,struct,subprocess,sys,time,tempfile,unittest
from pathlib import Path
import test_t16_normal_keep as prior
import test_t267_bridge_profile as tls

class NormalMicrophone(prior.NormalMedia):
    def seed_microphone(self,scenario):
        self.scenario=scenario;self.session_kind='keep';self.mic_frames=[];self.setup_frames=[];self.after_ready_frames=[];self.control_frames=[];self.failed_peer=False
        self.first=struct.pack('<320h',*[i-160 for i in range(320)]);self.second=struct.pack('<320h',*[300-i for i in range(320)]);self.third=struct.pack('<320h',*[((i*31)%1024)-512 for i in range(320)])
        self.mic_directory=Path(tempfile.mkdtemp(prefix='t16mic-',dir='/tmp'));self.mic_path=self.mic_directory/'account.a2'
        self.seed_media('mic=open,speaker=open,ring=close')
        script=self.root/'apps/fixture.sh';script.chmod(0o755)
        carrier=self.root/'bridge-flows/bridge_flows.json';carrier.unlink();carrier.parent.rmdir();(self.root/'bridge-results').rmdir()
        self.done=False;self.expected=b'';self.ready=False;self.ack_sent=False
    def send_pcm(self,sequence,pcm):
        birth=int(Path('/proc/self/stat').read_text().split(')',1)[1].split()[19]);available=max(1,int(time.monotonic()*1000))
        head=struct.pack('<IHHIIIIIIQQQ',0x3241584c,2,56,56+len(pcm),16000,len(pcm)//2,1,os.getpid(),0,birth,sequence,available)
        with socket.socket(socket.AF_UNIX,socket.SOCK_DGRAM) as producer:producer.sendto(head+pcm,str(self.mic_path))
    def next_wire(self,connection,epoch):
        while True:
            opcode,raw=tls.read_ws(connection);self.assertEqual(opcode,2);kind=int.from_bytes(raw[6:8],'little')
            self.assertEqual(int.from_bytes(raw[16:24],'little'),epoch)
            if kind==42:
                pong=bytearray(raw);pong[6:8]=(43).to_bytes(2,'little');connection.sendall(tls.ws(bytes(pong)));continue
            return kind,raw
    def serve(self,peer,connection):
        opcode,raw=tls.read_ws(connection);self.assertEqual(opcode,2);epoch=int.from_bytes(raw[16:24],'little');self.received.append(json.loads(raw[48:]));self.assertEqual(self.received[0]['action'],'caps.request')
        caps=json.loads((prior.normal.INSTALLER/'runtime/common/bridge-contract/caps.fixture.json').read_text());caps['features']=[];caps['apps']=[dict(app='doubao',audio=dict(mic='input',speaker='output',ring='ringtone'),hook_protocol=dict(min='1.0',max='1.0'),ops=[dict(name='call.start',params={},session='keep',timeout_ms=30000)])]
        connection.sendall(tls.ws(tls.wire(32,caps,epoch=epoch)));opcode,raw=tls.read_ws(connection);self.assertEqual(opcode,2);body=json.loads(raw[48:]);self.received.append(body);command=body['command_id']
        self.assertEqual(body['action'],'doubao.call.start');self.assertEqual(body['audio'],dict(mic='open',speaker='open',ring='close'));self.assertEqual(raw[24:32],bytes(8))
        # Authentication/caps/request alone cannot subscribe to the microphone.
        time.sleep(.12);self.assertFalse(self.mic_path.exists());self.before_ack_no_capture=True
        if self.scenario=='refused':
            connection.sendall(tls.ws(tls.wire(40,dict(command_id=command,code='unsupported'),epoch=epoch)));return self.read_until_end(connection,epoch)
        connection.sendall(tls.ws(tls.wire(6,dict(command_id=command,task_id='original-task',state='started'),epoch=epoch)));self.ack_sent=True
        deadline=time.monotonic()+3
        while not self.mic_path.exists() and time.monotonic()<deadline:time.sleep(.003)
        self.assertTrue(self.mic_path.exists(),'real original capture must bind after started GRANT')
        if self.scenario=='mismatch':
            connection.sendall(tls.ws(tls.wire(32,dict(kind='state',command_id=command,task_id='original-task',audio=dict(mic='close',speaker='open',ring='close')),epoch=epoch)));return self.read_until_end(connection,epoch)
        self.send_pcm(1,self.first);kind,raw=self.next_wire(connection,epoch);self.assertEqual(kind,2);self.check_pcm(raw,1,self.first);self.setup_frames.append(raw)
        if self.scenario=='disconnect':connection.shutdown(socket.SHUT_RDWR);return
        # Duplicate/older real producer sequences contain different bytes and
        # must not reach the original WSS transport or displace the next frame.
        self.send_pcm(1,b'\x7f\x7f'*320);self.send_pcm(2,self.second)
        kind,raw=self.next_wire(connection,epoch);self.assertEqual(kind,2);self.check_pcm(raw,2,self.second);self.setup_frames.append(raw)
        # The controlled peer confirms only AFTER real setup PCM was received.
        # This proves B's phases, not actual phone-C media readiness.
        connection.sendall(tls.ws(tls.wire(32,dict(kind='state',command_id=command,task_id='original-task',audio=dict(mic='open',speaker='open',ring='close')),epoch=epoch)))
        self.ready=True;connection.sendall(tls.ws(self.pcm(epoch,1,self.first)));self.expected=self.first
        self.send_pcm(1,b'\x55\x55'*320);self.send_pcm(3,self.third)
        kind,raw=self.next_wire(connection,epoch);self.assertEqual(kind,2);self.check_pcm(raw,3,self.third);self.after_ready_frames.append(raw);self.done=True
        return self.read_until_end(connection,epoch)
    def check_pcm(self,raw,sequence,pcm):
        magic,version,kind,length,flags,epoch,generation,seq,rate,channels,reserved=struct.unpack('<IHHIIQQQIHH',raw[:48]);self.assertEqual((kind,length,flags,generation,seq,rate,channels,reserved),(2,len(pcm),2,0,sequence,16000,1,0));self.assertEqual(raw[48:],pcm);self.mic_frames.append(raw)
    def read_until_end(self,connection,epoch):
        connection.settimeout(.1)
        while not self.peer.stop.is_set():
            try:kind,raw=self.next_wire(connection,epoch)
            except socket.timeout:continue
            except (EOFError,ConnectionError,OSError):return
            self.control_frames.append(kind);self.assertNotIn(kind,(1,2),'no additional OPEN or unexpected microphone bytes')
    def invoke_microphone(self,close_when_done=False):
        a,b=socket.socketpair(socket.AF_UNIX,socket.SOCK_SEQPACKET);a.send(tls.encoded(dict(v=1,script_id='fixture.sh',wake_source='local_wake',wake_text='synthetic selection',action='call.start',target='doubao')))
        env={**os.environ,'LX06_PHONE_DATA_ROOT':str(self.root),'DC_PCM_DEVICE':'t16','ALSA_CONFIG_PATH':str(self.alsa),'DC_MAX_SECONDS':'10','DC_TRACE_STARTUP':'1','DC_MIC_DIRECTORY':str(self.mic_directory),'DC_MIC_FORMAT':'LXA2'}
        process=subprocess.Popen([str(self.runner),'run','t16-normal-mic',str(self.binary),'--phone-fd',str(b.fileno())],pass_fds=(b.fileno(),),env=env,stdout=subprocess.PIPE,stderr=subprocess.PIPE);a.close();b.close()
        if close_when_done:
            deadline=time.monotonic()+7
            while not self.done and process.poll() is None and time.monotonic()<deadline:time.sleep(.005)
            if self.done:
                time.sleep(.1);children=Path('/proc/'+str(process.pid)+'/task/'+str(process.pid)+'/children').read_text().split();self.assertEqual(len(children),1);os.kill(int(children[0]),signal.SIGTERM)
            else:
                process.terminate();stdout,stderr=process.communicate(timeout=4);(self.case/'stdout').write_bytes(stdout);(self.case/'stderr').write_bytes(stderr);self.fail('normal microphone did not reach expected PCM: '+stderr.decode(errors='replace')+' '+repr(self.peer.errors))
        stdout,stderr=process.communicate(timeout=6);(self.case/'stdout').write_bytes(stdout);(self.case/'stderr').write_bytes(stderr)
        self.assertFalse(self.mic_path.exists(),'capture subscription must be physically closed/unlinked')
        if (self.mic_directory/'account.a2.lock').exists():
            with (self.mic_directory/'account.a2.lock').open('rb') as lock:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        else:self.assertEqual(self.scenario,'refused')
        return process.returncode
    def evidence(self,**extra):
        result=dict(case=self.id(),scenario=self.scenario,before_ack_no_capture=self.before_ack_no_capture,setup_frames=len(self.setup_frames),after_ready_frames=len(self.after_ready_frames),mic_sequences=[int.from_bytes(x[32:40],'little') for x in self.mic_frames],single_caps_and_business_open=[x['action'] for x in self.received],capture_unlinked=not self.mic_path.exists(),actual_phone=False,actual_hardware=False,**extra);(self.case/'result.json').write_text(json.dumps(result,indent=2))
    def test_setup_pcm_then_confirmed_duplex_same_profile_exact_data_and_close(self):
        self.seed_microphone('duplex');self.assertEqual(self.invoke_microphone(True),0,(self.case/'stderr').read_text());self.assertEqual(len(self.peer.requests),1);self.assertEqual(self.played.read_bytes(),self.expected);self.assertEqual([int.from_bytes(x[32:40],'little') for x in self.mic_frames],[1,2,3]);self.assertEqual([x['action'] for x in self.received],['caps.request','doubao.call.start']);log=(self.case/'stderr').read_text();self.assertLess(log.index('event=phone_mic_revoked'),log.index('event=stop_requested'));self.assertIn('event=player_dropped',log);self.command([self.reader,self.root/'bridge-results',self.received[1]['command_id'],self.revision]);self.released();self.evidence(exact_pcm=True,original_k6_reap=True)
    def test_refusal_before_started_never_subscribes_or_sends_microphone(self):
        self.seed_microphone('refused');self.assertNotEqual(self.invoke_microphone(),0);self.assertFalse(self.mic_frames);self.assertNotIn('event=phone_mic_opened',(self.case/'stderr').read_text());self.evidence(refused_before_capture=True)
    def test_mismatched_ready_vector_revokes_setup_capture_without_pcm(self):
        self.seed_microphone('mismatch');self.assertNotEqual(self.invoke_microphone(),0);self.assertFalse(self.mic_frames);self.no_pcm();self.evidence(mismatched_ready_closed=True)
    def test_disconnect_after_setup_revokes_capture_without_forged_terminal(self):
        self.seed_microphone('disconnect');self.assertNotEqual(self.invoke_microphone(),0);self.assertEqual(len(self.setup_frames),1);self.assertEqual(len(self.peer.requests),1);result=subprocess.run([str(self.reader),str(self.root/'bridge-results'),self.received[1]['command_id'],self.revision],capture_output=True,text=True);self.assertEqual(result.returncode,5);self.assertEqual(json.loads(result.stdout)['rows'],0);self.evidence(unknown_not_terminal=True)

def load_tests(loader,tests,pattern):return unittest.TestSuite(NormalMicrophone(name) for name in sorted(NormalMicrophone.__dict__) if name.startswith('test_'))
if __name__=='__main__':
    if '--inside' not in sys.argv:
        env={**os.environ,'LX06_T16_INSIDE':'1','PYTHONDONTWRITEBYTECODE':'1'};raise SystemExit(subprocess.run(['unshare','--mount','--pid','--net','--fork','--mount-proc',sys.executable,str(Path(__file__).resolve()),'--inside',*sys.argv[1:]],env=env).returncode)
    sys.argv.remove('--inside');subprocess.run(['mount','--make-rprivate','/'],check=True);subprocess.run(['mount','-t','tmpfs','-o','mode=1777','tmpfs','/tmp'],check=True);subprocess.run(['ip','link','set','lo','up'],check=True);unittest.main(verbosity=2)

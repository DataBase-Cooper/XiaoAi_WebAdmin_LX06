"""Normal source -> authenticated profile -> original ALSA player, no devices.

Only this media increment's cases run; earlier command-only tests stay frozen.
"""
import fcntl,json,os,signal,socket,struct,subprocess,sys,time,unittest
from pathlib import Path
import test_t16_production_entry as normal
import test_t267_bridge_profile as tls

class NormalMedia(normal.ProductionEntry):
    def seed_media(self, audio='mic=close,speaker=open,ring=close'):
        super().seed()
        script=self.root/'apps/fixture.sh'
        script.write_text(script.read_text().replace('mic=close,speaker=close,ring=close',audio))
        self.original[script]=script.read_bytes()
        self.played=self.case/'played.raw'
        self.alsa=self.case/'alsa.conf'
        self.alsa.write_text('pcm.null { type null }\npcm.t16 { type file slave.pcm "null" file "'+str(self.played)+'" format "raw" }\n')
        self.expected=b'';self.ready=False;self.late=False;self.heartbeats=0

    def pcm(self,epoch,seq,data,generation=0):
        return struct.pack('<IHHIIQQQIHH',0x31474344,1,37,len(data),2,epoch,generation,seq,16000,1,0)+data

    def serve(self,peer,connection):
        opcode,raw=tls.read_ws(connection);self.assertEqual(opcode,2)
        epoch=int.from_bytes(raw[16:24],'little');body=json.loads(raw[48:]);self.received.append(body)
        self.assertEqual(body['action'],'caps.request')
        caps=json.loads((normal.INSTALLER/'runtime/common/bridge-contract/caps.fixture.json').read_text());caps['features']=[]
        caps['apps']=[dict(app='doubao',audio=dict(mic='input',speaker='output',ring='ringtone'),hook_protocol=dict(min='1.0',max='1.0'),ops=[dict(name='call.start',params={},session=getattr(self,'session_kind','keep'),timeout_ms=30000)])]
        connection.sendall(tls.ws(tls.wire(32,caps,epoch=epoch)))
        opcode,raw=tls.read_ws(connection);self.assertEqual(opcode,2)
        body=json.loads(raw[48:]);self.received.append(body)
        self.assertEqual(body['action'],'doubao.call.start');self.assertEqual(raw[24:32],bytes(8))
        self.assertEqual(body['audio'],dict(mic='close',speaker='close' if self.session_kind=='end' else 'open',ring='close'))
        command=body['command_id']
        connection.sendall(tls.ws(tls.wire(6,dict(command_id=command,task_id='original-task',state='started'),epoch=epoch)))
        first=struct.pack('<320h',*[i-160 for i in range(320)])
        second=struct.pack('<320h',*[300-i for i in range(320)])
        late=struct.pack('<320h',*[((i*31)%1024)-512 for i in range(320)])
        if getattr(self,'early_audio',False):
            connection.sendall(tls.ws(self.pcm(epoch,1,first)));return self.read_until_closed(connection,epoch)
        audio=dict(mic='close',speaker='open',ring='close') if self.session_kind!='end' else dict(mic='close',speaker='close',ring='close')
        if getattr(self,'unconfirmed',False):audio['speaker']='close'
        connection.sendall(tls.ws(tls.wire(32,dict(kind='result',command_id=command,task_id='original-task',text='synthetic ready',audio=audio),epoch=epoch)))
        self.ready=True
        if self.session_kind=='end' or getattr(self,'unconfirmed',False):return self.read_until_closed(connection,epoch)
        generation=getattr(self,'remote_generation',0)
        connection.sendall(tls.ws(self.pcm(epoch,1,first,generation)))
        if generation:return self.read_until_closed(connection,epoch)
        # Same sequence, different bytes: this must never reach the ALSA sink.
        connection.sendall(tls.ws(self.pcm(epoch,1,b'\x7f\x7f'*320)))
        connection.sendall(tls.ws(self.pcm(epoch,2,second)))
        self.expected=first+second
        return self.read_until_closed(connection,epoch,late)

    def read_until_closed(self,connection,epoch,late=None):
        began=time.monotonic();connection.settimeout(.1)
        while not self.peer.stop.is_set():
            if late is not None and not self.late and time.monotonic()-began>float(os.environ.get('LX06_T16_KEEP_SECONDS','45.5')):
                connection.sendall(tls.ws(self.pcm(epoch,3,late)));self.expected+=late;self.late=True
            try: opcode,raw=tls.read_ws(connection)
            except socket.timeout:continue
            except (EOFError,ConnectionError,OSError):return
            self.assertEqual(opcode,2)
            kind=int.from_bytes(raw[6:8],'little')
            if kind==42: # Exact original Wire heartbeat, not a fabricated READY.
                self.heartbeats+=1
                response=bytearray(raw);response[6:8]=(43).to_bytes(2,'little')
                connection.sendall(tls.ws(bytes(response)))
            else:self.fail('unexpected additional command/frame '+str(kind))

    def invoke_media(self, explicit_close=False, expect_held=False):
        a,b=socket.socketpair(socket.AF_UNIX,socket.SOCK_SEQPACKET)
        a.send(tls.encoded(dict(v=1,script_id='fixture.sh',wake_source='local_wake',wake_text='synthetic selection',action='call.start',target='doubao')))
        env={**os.environ,'LX06_PHONE_DATA_ROOT':str(self.root),'DC_PCM_DEVICE':'t16','ALSA_CONFIG_PATH':str(self.alsa),'DC_MAX_SECONDS':'60','DC_TRACE_STARTUP':'1'}
        command=[str(self.runner),'run','t16-normal-media',str(self.binary),'--phone-fd',str(b.fileno())]
        p=subprocess.Popen(command,pass_fds=(b.fileno(),),env=env,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
        a.close();b.close()
        if explicit_close:
            deadline=time.monotonic()+52
            while not self.late and p.poll() is None and time.monotonic()<deadline:time.sleep(.02)
            if p.poll() is not None:
                stdout,stderr=p.communicate(timeout=2)
                (self.case/'stdout').write_bytes(stdout);(self.case/'stderr').write_bytes(stderr)
                self.fail('core exited before kept late PCM: '+str(p.returncode)+' '+stderr.decode(errors='replace'))
            self.assertTrue(self.late)
            if expect_held:
                with (self.root/'script-settings/.lock').open('rb') as lock:
                    with self.assertRaises(BlockingIOError):fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
            # Let the real worker consume the final chunk before explicit close.
            time.sleep(.2)
            child=Path('/proc/'+str(p.pid)+'/task/'+str(p.pid)+'/children').read_text().split()
            self.assertEqual(len(child),1);os.kill(int(child[0]),signal.SIGTERM)
        stdout,stderr=p.communicate(timeout=10)
        (self.case/'stdout').write_bytes(stdout);(self.case/'stderr').write_bytes(stderr)
        return p.returncode

    def released(self):
        with (self.root/'script-settings/.lock').open('rb') as lock:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        with Path('/tmp/lx06-session.owner').open('rb') as lock:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        self.assertEqual(Path('/tmp/lx06-session.owner').stat().st_size,0)

    def no_pcm(self):
        self.assertFalse(self.played.exists() and self.played.stat().st_size)
        self.assertNotIn('event=first_pcm',(self.case/'stderr').read_text())

    def test_normal_ready_keeps_one_connection_plays_exact_pcm_then_stops(self):
        self.session_kind='keep';self.seed_media()
        self.assertEqual(self.invoke_media(explicit_close=True,expect_held=True),0,(self.case/'stderr').read_text())
        self.assertEqual(self.played.read_bytes(),self.expected);self.assertEqual(len(self.expected),1920)
        self.assertGreater(self.heartbeats,20 if float(os.environ.get('LX06_T16_KEEP_SECONDS','45.5'))>45 else 0)
        self.assertEqual([r['action'] for r in self.received],['caps.request','doubao.call.start'])
        log=(self.case/'stderr').read_text();self.assertIn('event=player_dropped',log)
        self.assertLess(log.index('event=stop_requested'),log.index('event=player_dropped'))
        result=self.command([self.reader,self.root/'bridge-results',self.received[1]['command_id'],self.revision]);self.assertTrue(json.loads(result.stdout)['exact_command'])
        self.released()

    def test_audio_before_real_ready_never_opens_player(self):
        self.session_kind='keep';self.early_audio=True;self.seed_media()
        self.assertNotEqual(self.invoke_media(),0);self.no_pcm()

    def test_nonzero_remote_generation_never_opens_player(self):
        self.session_kind='keep';self.remote_generation=1;self.seed_media()
        self.assertNotEqual(self.invoke_media(),0);self.no_pcm();self.released()

    def test_mic_open_declaration_refuses_before_business_send(self):
        self.session_kind='keep';self.seed_media('mic=open,speaker=open,ring=close')
        self.assertNotEqual(self.invoke_media(),0);self.no_pcm()
        self.assertEqual([r['action'] for r in self.received],['caps.request'])

    def test_missing_speaker_confirmation_never_opens_player(self):
        self.session_kind='keep';self.unconfirmed=True;self.seed_media()
        self.assertNotEqual(self.invoke_media(),0);self.no_pcm();self.released()

    def test_normal_end_command_commits_k6_without_opening_player(self):
        self.session_kind='end';self.seed_media('mic=close,speaker=close,ring=close')
        self.assertEqual(self.invoke_media(),0,(self.case/'stderr').read_text());self.no_pcm()
        result=self.command([self.reader,self.root/'bridge-results',self.received[1]['command_id'],self.revision]);self.assertTrue(json.loads(result.stdout)['exact_command'])
        self.released()

    def test_first_result_creates_private_store_without_preseed(self):
        result=self.root/'bridge-results';result.rmdir()
        carrier=self.root/'bridge-flows/bridge_flows.json';carrier.unlink();carrier.parent.rmdir()
        self.session_kind='end';self.seed_media('mic=close,speaker=close,ring=close')
        (self.root/'apps/fixture.sh').chmod(0o755) # Actual deployed-script permissions.
        self.assertEqual(self.invoke_media(),0,(self.case/'stderr').read_text());self.no_pcm()
        self.assertFalse(carrier.parent.exists())
        self.assertEqual(result.stat().st_mode&0o7777,0o700)
        self.command([self.reader,result,self.received[1]['command_id'],self.revision]);self.released()

    def test_result_symlink_refuses_without_replacing_target(self):
        result=self.root/'bridge-results';result.rmdir()
        target=self.case/'outside-result';target.mkdir(mode=0o700)
        marker=target/'keep';marker.write_bytes(b'original output target')
        result.symlink_to(target,target_is_directory=True)
        self.session_kind='end';self.seed_media('mic=close,speaker=close,ring=close')
        self.assertNotEqual(self.invoke_media(),0)
        self.assertTrue(result.is_symlink());self.assertEqual(marker.read_bytes(),b'original output target')
        self.assertEqual(sorted(p.name for p in target.iterdir()),['keep'])
        self.assertEqual(self.peer.requests,[]);self.assertEqual(self.received,[])

    def test_result_unsafe_permissions_refuse_without_chmod(self):
        result=self.root/'bridge-results';result.chmod(0o755)
        self.session_kind='end';self.seed_media('mic=close,speaker=close,ring=close')
        self.assertNotEqual(self.invoke_media(),0)
        self.assertEqual(result.stat().st_mode&0o7777,0o755)
        self.assertEqual(list(result.iterdir()),[]);self.assertEqual(self.peer.requests,[])


def load_tests(loader,tests,pattern):
    return unittest.TestSuite(NormalMedia(name) for name in sorted(NormalMedia.__dict__) if name.startswith('test_'))

if __name__=='__main__':
    if '--inside' not in sys.argv:
        env={**os.environ,'LX06_T16_INSIDE':'1','PYTHONDONTWRITEBYTECODE':'1'}
        raise SystemExit(subprocess.run(['unshare','--mount','--pid','--net','--fork','--mount-proc',sys.executable,str(Path(__file__).resolve()),'--inside',*sys.argv[1:]],env=env).returncode)
    sys.argv.remove('--inside')
    subprocess.run(['mount','--make-rprivate','/'],check=True)
    subprocess.run(['mount','-t','tmpfs','-o','mode=1777','tmpfs','/tmp'],check=True)
    subprocess.run(['ip','link','set','lo','up'],check=True)
    unittest.main()

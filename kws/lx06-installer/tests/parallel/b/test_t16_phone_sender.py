"""Actual upload -> original session-run -> normal phone receiver -> TLS/K6/PCM.

Full official-router and Webd translation units execute. Only keeper execution,
private /data path mapping and microphone/ASR acquisition are host boundaries.
No device, fixture-permission macro, alternate parser, or injected request FD.
"""
import ctypes as C
import fcntl,fnmatch,json,os,signal,subprocess,sys,threading,time,unittest
from pathlib import Path
import test_t16_normal_keep as media
import test_t16_production_entry as normal

class PhoneSender(media.NormalMedia):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.command(['gcc','-std=gnu11','-O2','-Wall','-Wextra','-Werror','-Wno-unused-function','-Wno-misleading-indentation',
            '-DLX06_SESSION_PHONE_RUNTIME',normal.INSTALLER/'hooks/xiaoai/session-run.c',normal.CORE/'mode_gate.c','-o',cls.runner])
        cls.waiter=cls.work/'account-wait'
        cls.command(['gcc','-std=gnu11','-O2',normal.INSTALLER/'runtime/model-adapter/account-wait.c','-o',cls.waiter])
        cls.asr=cls.work/'listen-window'
        cls.asr.write_text('#!/bin/sh\nprintf "status=hit script=%s source=%s text=%s\\n" "$1" "$2" "$LX06_SENDER_WAKE" > /tmp/lx06-listen-result\n')
        cls.asr.chmod(0o700)
        ubus=cls.work/'ubus';ubus.write_text('#!/bin/sh\nexit 0\n');ubus.chmod(0o700)
        fixture=normal.INSTALLER/'tests/parallel/b/shared/phone_sender_router_fixture.c'
        common=['gcc','-std=gnu11','-O1','-ffunction-sections','-fdata-sections','-Wl,--gc-sections',
            '-Wl,--wrap=open,--wrap=opendir','-I'+str(normal.INSTALLER/'hooks/robust')]
        cls.official=cls.work/'official-sender';cls.local=cls.work/'local-sender'
        cls.command(common+['-DSENDER_OFFICIAL',fixture,normal.INSTALLER/'runtime/doubao/src/json.c','-o',cls.official])
        cls.command(common+['-DLX06_LISTEN_HELPER="'+str(cls.asr)+'"',fixture,'-lm','-o',cls.local])
        cls.probe=cls.work/'receiver-probe';cls.proof=cls.work/'proof-reader.so'
        cls.command(['gcc','-std=gnu11','-O2',normal.INSTALLER/'tests/parallel/b/shared/phone_sender_receiver_probe.c',
                     normal.CORE/'mode_gate.c','-o',cls.probe])
        cls.command(['gcc','-std=gnu11','-O2','-shared','-fPIC',normal.INSTALLER/'hooks/xiaoai/session-resource-proof.c','-o',cls.proof])
        # Also compile the complete product TU without wrappers/substitute paths.
        cls.command(['gcc','-std=gnu11','-O2','-I'+str(normal.INSTALLER/'hooks/robust'),'-DLX06_WEBD_STANDALONE',
                     '-c',normal.INSTALLER/'hooks/webd/webd.c','-o',cls.work/'webd-product.o'])

    def setUp(self):
        super().setUp()
        self.vfs=self.case/'vfs';(self.vfs/'data').mkdir(parents=True,mode=0o755)
        moved=self.vfs/'data/lx06';self.root.rename(moved);self.root=moved
        # Real trusted launcher expects its existing 0755 apps directory.
        (self.root/'apps').chmod(0o755)
        self.argv_record=self.case/'keeper-argv'

    def seed_sender(self,source='local',wake='synthetic selection',speaker=False):
        self.session_kind='keep' if speaker else 'end'
        super().seed_media('mic=close,speaker='+('open' if speaker else 'close')+',ring=close')
        script=self.root/'apps/fixture.sh'
        self.command([sys.executable,normal.INSTALLER/'runtime/model-adapter/build_phone.py',script])
        # Quote an exact literal using the ORIGINAL expression grammar; the wake
        # argv itself remains raw. The retained first RED used an unescaped
        # declaration and was correctly rejected by the native selector.
        declaration=json.dumps(wake,ensure_ascii=False) if any(c in wake for c in ('\"','\\')) else wake
        body=script.read_text().replace('连接豆包',declaration)
        if not speaker:body=body.replace('mic=close,speaker=open,ring=close','mic=close,speaker=close,ring=close')
        script.write_text(body);script.chmod(0o700);self.original[script]=script.read_bytes()
        self.settings=self.case/'script-settings'
        self.command(['gcc','-std=gnu11','-O2','-DLX06_SETTINGS_DIR="'+str(self.root/'script-settings')+'"',
            normal.INSTALLER/'runtime/model-adapter/script-settings.c','-lcrypto','-o',self.settings])
        self.source=source;self.wake=wake
        self.sender_env={**os.environ,'PATH':str(self.work)+':'+os.environ['PATH'],
            'LX06_PHONE_DATA_ROOT':str(self.root),'LX06_SENDER_VFS':str(self.vfs),
            'LX06_SENDER_ARGV':str(self.argv_record),'LX06_SENDER_WAKE':wake,
            'LX06_SCRIPT_SETTINGS':str(self.settings),'LX06_XIAOAI_DIR':str(self.work),
            'LX06_ACCOUNT_WAIT':str(self.waiter),'LX06_DIALOGUED':str(self.binary),
            'DC_PCM_DEVICE':'t16','ALSA_CONFIG_PATH':str(self.alsa),'DC_TRACE_STARTUP':'1'}

    def run_sender(self,mode=None,expected_command=True):
        mode=mode or self.source
        command=[str(self.official if mode=='official' else self.local),mode,self.wake]
        stdout=self.case/'stdout';stderr=self.case/'stderr'
        with stdout.open('wb') as out,stderr.open('wb') as err:
            p=subprocess.Popen(command,env=self.sender_env,stdout=out,stderr=err)
            deadline=time.monotonic()+10
            if expected_command:
                while time.monotonic()<deadline and p.poll() is None:
                    lease=Path('/tmp/lx06-session.owner')
                    closed=lease.exists() and lease.stat().st_size==0
                    pcm=not self.expected or self.played.exists() and self.played.stat().st_size==len(self.expected)
                    if len(self.received)==2 and ((self.session_kind=='end' and closed) or (self.session_kind=='keep' and pcm)):
                        time.sleep(.2);break
                    time.sleep(.01)
                if getattr(self,'exercise_mailbox',False) and p.poll() is None:self.mailbox_roundtrip(p)
                if p.poll() is None:p.send_signal(signal.SIGTERM)
            try:rc=p.wait(timeout=3)
            except subprocess.TimeoutExpired:p.kill();p.wait();self.fail('sender did not release its original session')
        self.assertNotIn('DC_HOST_FIXTURE',stderr.read_text())
        return rc

    def assert_source(self,wire_source):
        self.assertEqual([r['action'] for r in self.received],['caps.request','doubao.call.start'])
        self.assertEqual([r['wake_source'] for r in self.received],[wire_source,wire_source])
        self.assertEqual([r['wake_text'] for r in self.received],[self.wake,self.wake])
        result=self.command([self.reader,self.root/'bridge-results',self.received[1]['command_id'],self.revision])
        self.assertTrue(json.loads(result.stdout)['exact_command']);self.released()
        argv=self.argv_record.read_text().splitlines();self.assertIn('--phone-wakeup',argv)
        self.assertIn('official_asr' if wire_source=='official' else 'local_wake',argv)

    def mailbox_roundtrip(self,p):
        # One finished normal command leaves the REAL resident/waiter idle.
        self.assertEqual(len(self.received),2)
        result=self.command([self.reader,self.root/'bridge-results',self.received[1]['command_id'],self.revision])
        self.assertTrue(json.loads(result.stdout)['exact_command'])
        self.peer.thread.join(1);self.assertFalse(self.peer.thread.is_alive())
        event=Path('/tmp/lx06-wake-fixture.sh.event')
        stamp=Path('/proc/uptime').read_text().split()[0]
        for raw in (self.wake+' 0 '+stamp+'\n',self.wake+'\t0\t'+stamp+'\tunknown\n'):
            event.write_text(raw);time.sleep(.15)
            self.assertEqual(len(self.received),2);self.assertEqual(len(self.peer.requests),1)
        # The same original listener accepts a SECOND, explicitly sourced event.
        self.peer.thread=threading.Thread(target=self.peer.run,daemon=True);self.peer.thread.start()
        event.write_text(self.wake+'\t0\t'+stamp+'\tlocal_wake\n')
        deadline=time.monotonic()+5
        while time.monotonic()<deadline and p.poll() is None:
            if len(self.received)==4 and Path('/tmp/lx06-session.owner').stat().st_size==0:break
            time.sleep(.01)
        self.assertEqual(len(self.received),4,(self.case/'stderr').read_text())
        self.assertEqual([r['wake_source'] for r in self.received],['local']*4)
        self.assertEqual([r['wake_text'] for r in self.received],[self.wake]*4)
        self.assertNotEqual(self.received[1]['command_id'],self.received[3]['command_id'])

    def test_resident_consumes_only_explicit_four_field_phone_mailbox(self):
        self.seed_sender(wake='resident selection');self.exercise_mailbox=True
        self.assertEqual(self.run_sender(),0,(self.case/'stderr').read_text());self.released()

    def test_sender_retains_fd9_and_original_resource_proof(self):
        lib=C.CDLL(str(self.proof));lib.lx06_session_resource_channel.argtypes=[C.POINTER(C.c_int)]
        lib.lx06_session_resource_open.argtypes=[C.c_int,C.c_int,C.c_char_p];lib.lx06_session_resource_open.restype=C.c_void_p
        lib.lx06_session_resource_poll.argtypes=[C.c_void_p];lib.lx06_session_resource_free.argtypes=[C.c_void_p]
        pair=(C.c_int*2)();self.assertEqual(lib.lx06_session_resource_channel(pair),0)
        nine=self.case/'nine';nine.write_text('fd9')
        started=self.case/'probe-started';release=self.case/'probe-release';wake='literal "quote" \\ text'
        env={**os.environ,'LX06_DIALOGUED':str(self.probe),'LX06_SESSION_PROOF_FD':str(pair[1]),
             'LX06_SENDER_EXPECT_WAKE':wake,'LX06_SENDER_STARTED':str(started),'LX06_SENDER_RELEASE':str(release)}
        command=['/bin/sh','-c','exec 9<"$1"; shift; exec "$@"','sender',str(nine),str(self.runner),'run','fixture.sh','--phone-session','local_wake',wake]
        p=subprocess.Popen(command,env=env,pass_fds=(pair[1],),stdout=subprocess.PIPE,stderr=subprocess.PIPE)
        os.close(pair[1]);reader=lib.lx06_session_resource_open(pair[0],p.pid,b'fixture.sh');self.assertTrue(reader)
        try:
            deadline=time.monotonic()+3
            while not started.exists() and p.poll() is None:
                self.assertEqual(lib.lx06_session_resource_poll(reader),0)
                self.assertLess(time.monotonic(),deadline);time.sleep(.005)
            self.assertTrue(started.exists());self.assertIn('fd9=retained lease=owned',started.read_text())
            self.assertEqual(lib.lx06_session_resource_poll(reader),0);release.touch()
            deadline=time.monotonic()+3
            while True:
                state=lib.lx06_session_resource_poll(reader)
                if state:break
                self.assertLess(time.monotonic(),deadline);time.sleep(.005)
            out,err=p.communicate(timeout=3);self.assertEqual(state,1,err);self.assertEqual(p.returncode,0,err)
            self.assertEqual(Path('/tmp/lx06-session.owner').stat().st_size,0)
        finally:
            if p.poll() is None:p.terminate();p.communicate(timeout=3)
            lib.lx06_session_resource_free(reader)
        # The same product-capability helper retains its original arbitrary
        # exec/argv/status behavior when --phone-session was not selected.
        r=subprocess.run([str(self.runner),'run','ordinary','sh','-c','[ "$1" = "literal argument" ] || exit 7; exit 23','sh','literal argument'],capture_output=True)
        self.assertEqual(r.returncode,23,r.stderr)

    def test_original_official_router_script_normal_end_k6(self):
        self.seed_sender(source='official',wake='合成连接')
        self.assertEqual(self.run_sender(),0,(self.case/'stderr').read_text());self.assert_source('official');self.no_pcm()

    def test_original_mfcc_listen_script_normal_end_k6(self):
        self.seed_sender()
        self.assertEqual(self.run_sender(),0,(self.case/'stderr').read_text());self.assert_source('local');self.no_pcm()

    def test_original_local_sender_quotes_spaces_exact_pcm_cleanup(self):
        self.seed_sender(wake='choose "quoted" \\ text',speaker=True)
        self.assertEqual(self.run_sender(),0,(self.case/'stderr').read_text());self.assert_source('local')
        self.assertEqual(self.played.read_bytes(),self.expected);self.assertEqual(len(self.expected),1280)
        log=(self.case/'stderr').read_text();self.assertIn('event=player_dropped',log)
        self.assertLess(log.index('event=stop_requested'),log.index('event=player_dropped'))

    def test_original_phone_sender_missing_unknown_or_injected_source_refuses(self):
        self.seed_sender()
        for mode in ('missing','unknown'):
            self.assertNotEqual(self.run_sender(mode,False),0)
            self.assertFalse(self.argv_record.exists());self.assertEqual(self.received,[])
        for raw in ('status=hit script=fixture.sh text=synthetic\n',
                    'status=hit script=fixture.sh source=other text=synthetic selection\n',
                    'status=hit script=fixture.sh source=local text=synthetic\tselection\n'):
            self.sender_env['LX06_SENDER_RESULT']=raw
            self.run_sender('bad-result',False)
            self.assertFalse(self.argv_record.exists());self.assertEqual(self.received,[])

    def test_native_sender_original_parser_rejects_invalid_wake_and_identity(self):
        self.seed_sender()
        for identity,source,wake in [('bad','local_wake','synthetic selection'),
                                     ('fixture.sh','manual','synthetic selection'),
                                     ('fixture.sh','local_wake','x'*97),
                                     ('fixture.sh','local_wake','bad\nline'),
                                     ('fixture.sh','local_wake','bad\tline')]:
            p=subprocess.run([str(self.runner),'run',identity,'--phone-session',source,wake],env=self.sender_env,capture_output=True)
            self.assertEqual(p.returncode,2,p.stderr);self.assertEqual(self.received,[])

    def test_phone_resident_four_field_mailbox_requires_real_source(self):
        self.seed_sender(wake='resident quote "x"')
        self.sender_env['LX06_SENDER_RESIDENT']='1'
        self.assertEqual(self.run_sender(expected_command=False),0)
        event=Path('/tmp/lx06-wake-fixture.sh.event')
        parts=event.read_text().rstrip('\n').split('\t')
        self.assertEqual([parts[0],parts[1],parts[3]],[self.wake,'0','local_wake'])
        self.assertFalse(self.argv_record.exists());self.assertEqual(self.received,[]);event.unlink()


def load_tests(loader,tests,pattern):
    return unittest.TestSuite(PhoneSender(name) for name in sorted(PhoneSender.__dict__)
        if name.startswith('test_') and (not loader.testNamePatterns or any(
            fnmatch.fnmatchcase(PhoneSender.__module__+'.'+PhoneSender.__qualname__+'.'+name,p)
            for p in loader.testNamePatterns)))

if __name__=='__main__':
    if '--inside' not in sys.argv:
        env={**os.environ,'LX06_T16_INSIDE':'1','PYTHONDONTWRITEBYTECODE':'1'}
        raise SystemExit(subprocess.run(['unshare','--mount','--pid','--net','--fork','--mount-proc',sys.executable,str(Path(__file__).resolve()),'--inside',*sys.argv[1:]],env=env).returncode)
    sys.argv.remove('--inside')
    subprocess.run(['mount','--make-rprivate','/'],check=True)
    subprocess.run(['mount','-t','tmpfs','-o','mode=1777','tmpfs','/tmp'],check=True)
    subprocess.run(['ip','link','set','lo','up'],check=True)
    unittest.main()

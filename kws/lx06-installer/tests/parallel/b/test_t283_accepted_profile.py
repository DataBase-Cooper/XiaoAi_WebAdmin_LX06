"""Actual original A producer -> main/worker -> B16, synthetic Linux/TLS only.

No fabricated source current callback, save grant, credentials, phone or audio.
The receipt/reap edge models an owned pipe; this is not production ownership.
"""
import ctypes as C
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import threading
import time
import unittest

import test_t267_bridge_profile as tls

ROOT = Path(__file__).resolve().parents[5]
DRAFT = ROOT/'docs/plan/parallel-evidence/a/settings-draft'
CORE = ROOT/'kws/lx06-installer/runtime/dialogue-core'
WEB = ROOT/'kws/lx06-installer/hooks/webd'
COMMON = CORE.parent/'common/bridge-contract'


class SelectedSource(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory(prefix='t15-native-', dir='/tmp')
        cls.addClassCleanup(cls.temp.cleanup)
        cls.work = Path(cls.temp.name)
        fs = subprocess.check_output(['stat', '-f', '-c', '%T', cls.work], text=True).strip()
        assert fs in ('ext2/ext3', 'ext4', 'tmpfs'), fs
        cls.commands = []
        # The existing unique full-script parser/matcher patches are unchanged.
        # No A08 recognition/model source is compiled by this new suite.
        wt1 = DRAFT.parent/'wt1-draft'
        pins = json.loads((wt1/'inputs.json').read_text())['source_refs']
        for name, expected in pins.items():
            data = (ROOT/name).read_bytes()
            assert hashlib.sha256(data).hexdigest() == expected, name
            (cls.work/Path(name).name).write_bytes(data)
        for p in [*DRAFT.glob('*.h'), *DRAFT.glob('*.inc')]:
            if p.name != 'recognition-model.inc':
                (cls.work/p.name).write_bytes(p.read_bytes())
        for name in ('ctl-config.c', 'ctl-store.c', 'bridge-view.c', 'extension-objects.c', 'declaration-reader.c'):
            shutil.copyfile(DRAFT/name, cls.work/name)
        for name in ('dispatch-draft.h', 'dispatch-draft.c'):
            shutil.copyfile(wt1/name, cls.work/name)
        # Match recognition_preparation_draft's parser order: expression and
        # declaration first, then the typed full-script parser. Apply original
        # patches directly; no historical upload/declaration context rewrite.
        for patch in (wt1/'matcher-listen.patch', DRAFT/'rev11-matcher-capacity.patch',
                      DRAFT/'rev11-declaration-capacity.patch',
                      DRAFT/'rev12-expression.patch', DRAFT/'rev12-runtime.patch',
                      DRAFT/'rev12-declaration.patch', DRAFT/'rev13-typed-script.patch'):
            cls.run_compile(['patch', '--batch', '--fuzz=0', '-p1', '-i', str(patch)], cwd=cls.work)
        flags = ['gcc', '-std=c11', '-O1', '-Wall', '-Wextra', '-Werror', '-Wno-unused-function',
                 '-Wno-misleading-indentation', '-Wno-deprecated-declarations', '-Wno-sign-compare',
                 '-fPIC', '-ffunction-sections', '-fdata-sections',
                 '-DLX06_SETTINGS_DRAFT_FIXTURE', '-DLX06_SELECTED_SCRIPT_PROFILE_FIXTURE',
                 '-DLX06_TEST_FIXTURE_ONLY',
                 '-DLX06_EXTENSION_OBJECTS_FIXTURE', '-DLX06_INTERACTIVE_FLOW_FIXTURE',
                 '-DLX06_REV11_DECLARATION_FIXTURE', '-DLX06_REV11_UPLOAD_FIXTURE',
                 '-DLX06_REV11_TEMPLATE_FIXTURE', '-DLX06_REV12_EXPRESSION_FIXTURE',
                 '-DLX06_REV12_RUNTIME_FIXTURE', '-DLX06_REV12_DECLARATION_FIXTURE',
                 '-I'+str(cls.work), '-I'+str(WEB), '-I'+str(CORE.parent/'common')]
        flags += ['-DARGTYPE=4','-I'+str(ROOT/'kws/lx06-installer/hooks/unified/dropbear-2017.75'),
                  '-I'+str(ROOT/'kws/lx06-installer/hooks/unified/dropbear-2017.75/libtomcrypt/src/headers')]
        # Compile the actual original main/worker translation units. Hidden
        # unrelated entry sections are discarded; no copied constructor body.
        for name, path in [('main', CORE/'main.c'), ('worker', CORE/'adapters/phone_worker.c'),
                           ('mode', CORE/'mode_gate.c')]:
            cls.run_compile([*flags, '-fvisibility=hidden', '-Dmain=t15_unused_'+name,
                             '-c', str(path), '-o', str(cls.work/(name+'.o'))])
        sources = [cls.work/n for n in ('ctl-config.c', 'bridge-view.c',
                                       'declaration-reader.c', 'dispatch-draft.c')]
        sources += [DRAFT/'schedule-hash.c',ROOT/'kws/lx06-installer/hooks/unified/dropbear-2017.75/libtomcrypt/src/hashes/sha2/sha256.c']
        sources += [COMMON/n for n in ('caps.c', 'caps_json.c', 'describe.c')]
        sources += [CORE/'bridge'/n for n in ('wire.c', 'discovery.c', 'operation.c', 'session.c', 'profile.c', 'profile_owner.c')]
        sources += [CORE/'protocol.c', CORE/'adapters/support/xiaozhi/ws_frame.c', Path(__file__).parent/'shared/t283_accepted_profile_fixture.c']
        cls.run_compile([*flags, '-shared', *map(str, sources), *map(str, cls.work.glob('*.o')),
                         '-Wl,--gc-sections', '-Wl,-z,defs', '-Wl,--wrap=connect',
                         '-lssl', '-lcrypto', '-lm', '-o', str(cls.work/'selected.so')])
        cls.lib = C.CDLL(str(cls.work/'selected.so'))
        P, U, S, N, I = C.c_void_p, C.c_uint64, C.c_char_p, C.c_size_t, C.c_int
        cls.lib.t15_new.argtypes = [S]*3
        cls.lib.t15_new.restype = P
        sigs = dict(start=[S,P,N,U,U], boot=[U,U], pump=[U,U], send=[U,U,P,N],
                    match=[S,S,S,U,U],
                    release=[U,U,I], close=[U,U], invalidate=[], source_close=[], get=[I],
                    control=[U,U,I,P,N], free=[])
        for name, args in sigs.items():
            getattr(cls.lib, 't15_'+name).argtypes = [P,*args]
        cls.cert, cls.key, cls.wrong_ca = cls.work/'cert.pem', cls.work/'key.pem', cls.work/'other.pem'
        for cert, key in ((cls.cert, cls.key), (cls.wrong_ca, cls.work/'other-key.pem')):
            subprocess.run(['openssl','req','-x509','-newkey','rsa:2048','-nodes','-days','1',
                '-subj','/CN=SYNTHETIC T15','-addext','subjectAltName=IP:127.0.0.1',
                '-keyout',str(key),'-out',str(cert)], check=True, capture_output=True)
        pub = subprocess.run(['openssl','x509','-in',str(cls.cert),'-pubkey','-noout'],check=True,capture_output=True).stdout
        der = subprocess.run(['openssl','pkey','-pubin','-outform','DER'],input=pub,check=True,capture_output=True).stdout
        cls.pin = hashlib.sha256(der).hexdigest()
        cls.production = cls.work/'production.so'
        production_flags = [a for a in flags if a != '-DLX06_SELECTED_SCRIPT_PROFILE_FIXTURE']
        cls.run_compile([*production_flags,'-fvisibility=hidden','-Dmain=t15_unused_main',
            '-c',str(CORE/'main.c'),'-o',str(cls.work/'production-main.o')])
        # A small visibility shim calls the actual production-refusal function.
        shim = cls.work/'production-shim.c'
        shim.write_text('#include "mode_gate.h"\nint production_start(void){return dc_main_selected_start(0,0,0,1,7,0,0);}\n')
        cls.run_compile([*production_flags,'-I'+str(CORE),'-shared',str(shim),str(cls.work/'production-main.o'),
                         '-Wl,--gc-sections','-Wl,-z,defs','-o',str(cls.production)])

    @classmethod
    def run_compile(cls, command, **kw):
        r = subprocess.run(command,capture_output=True,text=True,timeout=120,**kw)
        cls.commands.append(dict(command=command,exit_code=r.returncode,stdout=r.stdout,stderr=r.stderr))
        folder = os.environ.get('LX06_T15_NATIVE_REPORT')
        if folder:
            out = Path(folder);out.mkdir(parents=True,exist_ok=True)
            (out/'compilations.json').write_text(json.dumps(cls.commands,indent=2)+'\n')
        if r.returncode:
            raise AssertionError(r.stdout+r.stderr)

    def setUp(self):
        self.state = tempfile.TemporaryDirectory(prefix='t15-files-', dir='/tmp')
        self.addCleanup(self.state.cleanup)
        self.root = Path(self.state.name)
        for name in ('scripts','settings','flows'):
            (self.root/name).mkdir(mode=0o700)
        self.script = self.root/'scripts/fixture.sh'
        self.record = self.root/'settings/fixture.sh.json'
        self.ca = self.root/'ca.pem'
        shutil.copyfile(self.cert,self.ca);self.ca.chmod(0o600)
        self.lock = self.root/'settings/.lock';self.lock.touch(mode=0o600)
        carrier = self.root/'flows/bridge_flows.json'
        carrier.write_text('{"version":1,"flows":[]}');carrier.chmod(0o600)
        self.f = None;self.peers = []
        self.addCleanup(self.cleanup_native)

    def cleanup_native(self):
        if self.f:
            self.lib.t15_close(self.f, self.run, self.epoch)
            if self.lib.t15_get(self.f,2):
                self.assertEqual(self.lib.t15_release(self.f,self.run,self.epoch,1),1)
            self.assertEqual(self.lib.t15_free(self.f),0)
        for p in self.peers:p.close()

    def peer(self, **kwargs):
        p=tls.Peer(self,**kwargs);self.peers.append(p);return p

    def seed(self, p, marker='phone-bridge', overrides=None, connection=None, extra='', record_name='fixture.sh.json',
             selection=('local_wake','synthetic selection'), official_wakeup='on'):
        fields = [dict(name=n,label=n,type='password' if n=='token' else 'text',maxBytes=2048) for n in
                  ('host','port','ca_file','token','spki')]
        schema = dict(version=1,title='Synthetic selection',fields=fields,
                      actions=[dict(id='save',label='save',fields=[f['name'] for f in fields])])
        head = f'''#!/bin/sh
# LX06-AUDIO-MODE: {marker}
# LX06-BRIDGE-PROTO: 2.0
# LX06-PHONE-APPS: doubao
# LX06-LOCALWAKEUP: on
# LX06-OFFICIALWAKEUP: {official_wakeup}
# 小爱通道唤醒词: select example
# LX06-LOCAL-CHANNEL: synthetic selection
# LX06-DOUBAO-BARGEIN: default interrupt
# LX06-EXIT-DOUBAO: default exit
# LX06-HANGUP-DOUBAO: default hangup
# LX06-DOUBAO-CTL: pause => doubao.search query=example
# LX06-DOUBAO-AUDIO: mic=close,speaker=close,ring=close
# LX06-MUTE-DOUBAO: keep mute
{extra}# LX06-EXTENSION-BEGIN
# {json.dumps(schema)}
# LX06-EXTENSION-END
exit 2
'''
        self.script.write_text(head);self.script.chmod(0o600)
        data=dict(host='127.0.0.1',port=str(p.port),ca_file=str(self.ca),token=tls.TOKEN,spki=self.pin,
                  unrelated='preserved synthetic value')
        # The original writer emits literal UTF-8 keys; escaped key spellings
        # are intentionally refused by its existing canonical-key check.
        if overrides is not None:data['lx06_ctl_v1']=json.dumps(overrides,ensure_ascii=False)
        if connection:data.update(connection)
        self.record=self.record.with_name(record_name)
        self.record.write_text(json.dumps(data));self.record.chmod(0o600)
        self.before={x:x.read_bytes() for x in (self.script,self.record,self.ca,self.lock)}
        self.f=self.lib.t15_new(os.fsencode(self.root),b'fixture.sh',os.fsencode(record_name))
        self.assertTrue(self.f);self.run,self.epoch=1,7
        # Construct the original native source/matcher precondition separately
        # from the receiver request. Loading alone deliberately leaves no grant.
        if selection:self.select(*selection)

    def select(self, source='local_wake', text='synthetic selection', run=1, epoch=7, app='doubao'):
        return self.lib.t15_match(self.f,source.encode(),text.encode(),app.encode(),run,epoch)

    def request(self, **updates):
        q=dict(v=1,script_id='fixture.sh',wake_source='local_wake',wake_text='synthetic selection',
               action='call.start',target='doubao');q.update(updates);return tls.encoded(q)

    def start(self, request=None, run=1, epoch=7, caps=None):
        self.run,self.epoch=run,epoch
        raw=tls.encoded(caps or tls.envelope(epoch=epoch))
        return self.lib.t15_start(self.f,request or self.request(),raw,len(raw),run,epoch)

    def wait(self, predicate, run=None, epoch=None):
        end=time.monotonic()+2;events=[]
        while time.monotonic()<end:
            rc=self.lib.t15_pump(self.f,run or self.run,epoch or self.epoch);events.append(rc)
            if predicate(rc):return rc
            time.sleep(.002)
        self.fail('native event timeout '+str(events[-8:]))

    def control(self,key):
        b=C.create_string_buffer(1024)
        rc=self.lib.t15_control(self.f,self.run,self.epoch,key,b,len(b))
        self.assertGreaterEqual(rc,0);return b.value.decode() if key<4 else rc

    def live(self, handler=None, overrides=None):
        caps=json.loads((COMMON/'caps.fixture.json').read_bytes());caps['features'].append('session.command_id')
        caps['apps'][0]['app']='doubao'
        def exchange(peer,conn):
            peer.frames.put(tls.read_ws(conn));conn.sendall(tls.ws(tls.wire(32,caps,epoch=self.epoch)))
            if handler:handler(peer,conn)
            else:
                while not peer.stop.wait(.02):pass
        p=self.peer(handler=exchange);self.seed(p,overrides=overrides)
        self.assertEqual(self.start(),1);self.wait(lambda rc:rc==1)
        self.assertEqual(self.lib.t15_get(self.f,1),1)
        first=p.frames.get(timeout=1)[1]
        self.assertEqual(json.loads(first[48:])['action'],'caps.request');return p

    def test_current_marked_controls_caps_first_same_session(self):
        ack=threading.Event()
        def operations(peer,conn):
            for i in (2,3):
                _,frame=tls.read_ws(conn);peer.frames.put((2,frame));q=json.loads(frame[48:])
                conn.sendall(tls.ws(tls.wire(6,dict(command_id=q['command_id'],task_id='t'+str(i),state='started'),generation=5)))
                self.assertTrue(ack.wait(2));ack.clear()
                conn.sendall(tls.ws(tls.wire(32,dict(kind='result',command_id=q['command_id'],task_id='t'+str(i),text='synthetic'),generation=5)))
            while not peer.stop.wait(.02):pass
        p=self.live(operations,{'LX06-DOUBAO-BARGEIN':'saved interrupt','LX06-EXIT-DOUBAO':'saved exit',
            'LX06-DOUBAO-CTL-WINDOW-START-MS':'2300','LX06-DOUBAO-CTL-WINDOW-MAX-MS':'7000','LX06-DOUBAO-CTL-TIMEOUT':'end'})
        self.assertEqual([self.control(i) for i in range(9)],['saved interrupt','saved exit','default hangup','keep mute',2300,7000,1,1,0])
        for i in (2,3):
            raw=tls.encoded(tls.envelope('doubao.search',command=tls.UUID[:-1]+str(i),params={'query':'example'}))
            self.assertEqual(self.lib.t15_send(self.f,1,7,raw,len(raw)),1)
            self.assertEqual(json.loads(p.frames.get(timeout=1)[1][48:])['action'],'doubao.search')
            self.wait(lambda rc:rc==2);self.assertEqual(self.lib.t15_get(self.f,3),0)
            ack.set();self.wait(lambda rc:rc==3)
            self.assertEqual(self.lib.t15_release(self.f,1,7,0),0)
            self.assertEqual(self.lib.t15_release(self.f,1,7,1),1)
        self.assertEqual(len(p.requests),1);self.assertEqual(self.lib.t15_get(self.f,6),2)
        for path,before in self.before.items():self.assertEqual(path.read_bytes(),before)

    def test_default_controls_and_explicit_empty_override(self):
        self.live(overrides={'LX06-DOUBAO-BARGEIN':'','LX06-DOUBAO-CTL':''})
        self.assertEqual(self.control(0),'');self.assertEqual(self.control(1),'default exit')
        self.assertEqual(self.control(7),0)

    def test_boot_is_not_selection(self):
        p=self.peer();self.seed(p)
        self.assertEqual(self.lib.t15_boot(self.f,1,7),-1);self.assertEqual(p.requests,[])

    def no_connection(self, peer):
        self.assertEqual(self.lib.t15_get(self.f,10),0,'no TCP connect syscall, including TLS failures')
        self.assertEqual(peer.requests,[]);self.assertTrue(peer.frames.empty())

    def test_loaded_source_and_matching_metadata_have_no_selection_authority(self):
        p=self.peer();self.seed(p,selection=None)
        self.assertEqual(self.start(),-1)
        self.assertEqual(self.start(request=self.request(wake_source='official_asr',wake_text='select example'),
            run=2,epoch=8,caps=dict(tls.envelope(epoch=8),wake_source='official')),-1)
        self.no_connection(p);self.assertEqual(self.lib.t15_get(self.f,4),0)

    def test_unmatched_official_final_refuses_before_tcp(self):
        p=self.peer();self.seed(p,selection=None)
        self.assertEqual(self.select('official_asr','unrelated ordinary speech'),-1)
        self.assertEqual(self.start(request=self.request(wake_source='official_asr',wake_text='unrelated ordinary speech'),
            caps=dict(tls.envelope(),wake_source='official')),-1)
        self.no_connection(p)

    def test_official_native_match_consumed_by_main_worker_and_b16(self):
        p=self.peer();self.seed(p,selection=None)
        self.assertEqual(self.select('official_asr','select example'),1)
        self.assertEqual(self.start(request=self.request(wake_source='official_asr',wake_text='select example'),
            caps=dict(tls.envelope(),wake_source='official')),1)
        frame=p.frames.get(timeout=1)[1];request=json.loads(frame[48:])
        self.assertEqual(request['action'],'caps.request');self.assertEqual(request['wake_source'],'official')
        self.assertEqual(self.lib.t15_get(self.f,10),1)

    def test_unmatched_local_and_unfenced_direct_never_create_a_selection(self):
        p=self.peer();self.seed(p,selection=None)
        self.assertEqual(self.select(text='arbitrary local metadata'),-1)
        self.assertEqual(self.start(request=self.request(wake_text='arbitrary local metadata')),-1)
        self.no_connection(p)
        self.assertEqual(self.lib.t15_free(self.f),0);self.f=None
        p=self.peer();self.seed(p,selection=None,overrides={'LX06-LOCAL-CHANNEL':''})
        self.assertEqual(self.select(),-1)
        self.assertEqual(self.start(),-1);self.no_connection(p)

    def test_native_selection_binds_text_source_app_and_event_identity(self):
        changes=[dict(wake_text='arbitrary local metadata'),dict(wake_source='official_asr'),
                 dict(target='other'),dict(script_id='other.sh')]
        for change in changes:
            with self.subTest(change=change):
                p=self.peer();self.seed(p)
                caps=dict(tls.envelope(),script_id=change.get('script_id','fixture.sh'),
                          wake_source='official' if 'wake_source' in change else 'local')
                self.assertEqual(self.start(request=self.request(**change),caps=caps),-1)
                self.no_connection(p)
                self.assertEqual(self.lib.t15_free(self.f),0);self.f=None
        p=self.peer();self.seed(p)
        self.assertEqual(self.start(run=2,epoch=8),-1);self.no_connection(p)

    def test_source_owner_event_cannot_be_rematched_or_reused(self):
        p=self.peer();self.seed(p)
        self.assertEqual(self.start(),1);p.frames.get(timeout=1)
        self.lib.t15_close(self.f,1,7)
        self.assertEqual(self.select(),-1)
        self.assertEqual(self.start(run=2,epoch=8),-1)
        self.assertEqual(self.lib.t15_get(self.f,10),1);self.assertEqual(len(p.requests),1)
        self.assertEqual(self.lib.t15_get(self.f,4),0)

    def test_new_unmatched_event_retires_the_old_pending_selection(self):
        p=self.peer();self.seed(p)
        self.assertEqual(self.select('official_asr','unrelated ordinary speech',2,8),-1)
        self.assertEqual(self.start(),-1);self.no_connection(p)

    def test_saved_official_declaration_is_the_only_matching_revision(self):
        p=self.peer();self.seed(p,selection=None,overrides={'小爱通道唤醒词':'saved choice'})
        self.assertEqual(self.select('official_asr','select example'),-1)
        self.assertEqual(self.select('official_asr','saved choice',2,8),1)
        self.assertEqual(self.start(request=self.request(wake_source='official_asr',wake_text='saved choice'),
            run=2,epoch=8,caps=dict(tls.envelope(epoch=8),wake_source='official')),1)
        self.assertEqual(self.lib.t15_get(self.f,10),1)

    def incumbent(self):
        return tuple(self.lib.t15_get(self.f,i) for i in (1,2,4,5,6,10))

    def test_mismatched_new_request_leaves_incumbent_and_lock_untouched(self):
        p=self.live();before=self.incumbent()
        self.assertEqual(self.start(request=self.request(script_id='other.sh'),run=2,epoch=8,
            caps=dict(tls.envelope(epoch=8),script_id='other.sh')),-1)
        self.assertEqual(self.incumbent(),before)
        self.run,self.epoch=1,7
        self.assertEqual(self.lib.t15_pump(self.f,1,7),0)
        self.assertEqual(self.lib.t15_source_close(self.f),-1)
        self.assertEqual(len(p.requests),1);self.assertTrue(p.frames.empty())

    def test_unselected_official_and_busy_local_cannot_preempt(self):
        p=self.live();before=self.incumbent()
        self.assertEqual(self.select(run=2,epoch=8),-1)
        self.assertEqual(self.start(run=2,epoch=8),-1)
        self.assertEqual(self.start(request=self.request(wake_source='official_asr',wake_text='select example'),
            run=3,epoch=9,caps=dict(tls.envelope(epoch=9),wake_source='official')),-1)
        self.assertEqual(self.incumbent(),before);self.run,self.epoch=1,7
        self.assertEqual(len(p.requests),1);self.assertTrue(p.frames.empty())

    def test_invalid_caps_cannot_preempt_even_with_native_selection(self):
        p=self.live();before=self.incumbent()
        for i,change in enumerate(({'command_id':'bad'},{'epoch':1},{'params':{'query':'bad'}},
                                   {'action':'doubao.search'},{'target':'doubao'}),2):
            self.assertEqual(self.select('official_asr','select example',i,i+6),1)
            caps=dict(tls.envelope(epoch=i+6),wake_source='official');caps.update(change)
            self.assertEqual(self.start(request=self.request(wake_source='official_asr',wake_text='select example'),
                run=i,epoch=i+6,caps=caps),-1)
            self.assertEqual(self.incumbent(),before)
        self.run,self.epoch=1,7;self.assertEqual(len(p.requests),1)

    def test_admitted_official_replacement_reuses_the_original_locked_source(self):
        import fcntl
        caps=json.loads((COMMON/'caps.fixture.json').read_bytes());caps['features'].append('session.command_id')
        caps['apps'][0]['app']='doubao'
        class Twice(tls.Peer):
            def run(peer):
                for _ in range(2):
                    if not peer.stop.is_set():super(Twice,peer).run()
        def exchange(peer,conn):
            _,frame=tls.read_ws(conn);peer.frames.put((2,frame));epoch=json.loads(frame[48:])['epoch']
            conn.sendall(tls.ws(tls.wire(32,caps,epoch=epoch)))
            while not peer.stop.is_set():
                conn.settimeout(.1)
                try:
                    if not conn.recv(1):return
                except TimeoutError:pass
        p=Twice(self,handler=exchange);self.peers.append(p);self.seed(p)
        self.assertEqual(self.start(),1);self.wait(lambda rc:rc==1);p.frames.get(timeout=1)
        with self.lock.open('rb') as lock:
            with self.assertRaises(BlockingIOError):fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
            self.assertEqual(self.select('official_asr','select example',2,8),1)
            self.assertEqual(self.lib.t15_get(self.f,5),0)
            self.assertEqual(self.lib.t15_get(self.f,4),1)
            self.assertEqual(self.start(request=self.request(wake_source='official_asr',wake_text='select example'),
                run=2,epoch=8,caps=dict(tls.envelope(epoch=8),wake_source='official')),1)
            self.wait(lambda rc:rc==1);frame=p.frames.get(timeout=1)[1]
            self.assertEqual(json.loads(frame[48:])['epoch'],8)
            self.assertEqual(self.lib.t15_get(self.f,5),1)
            self.assertEqual(self.lib.t15_get(self.f,10),2)
            with self.assertRaises(BlockingIOError):fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
            self.lib.t15_close(self.f,1,7)
            self.assertEqual(self.lib.t15_release(self.f,1,7,0),-1)
            self.assertEqual(self.lib.t15_get(self.f,1),1)
            self.assertEqual(self.lib.t15_get(self.f,4),1)
            self.lib.t15_close(self.f,2,8)
            self.assertEqual(self.lib.t15_source_close(self.f),0)
            fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)

    def test_admitted_successor_cannot_drop_original_unknown_ticket(self):
        def operation(peer,conn):
            _,frame=tls.read_ws(conn);peer.frames.put((2,frame));q=json.loads(frame[48:])
            conn.sendall(tls.ws(tls.wire(6,dict(command_id=q['command_id'],task_id='pending',state='started'),generation=5)))
            while not peer.stop.wait(.02):pass
        p=self.live(operation)
        raw=tls.encoded(tls.envelope('doubao.search',command=tls.UUID[:-1]+'2',params={'query':'example'}))
        self.assertEqual(self.lib.t15_send(self.f,1,7,raw,len(raw)),1);self.wait(lambda rc:rc==2)
        before=self.incumbent()
        self.assertEqual(self.select('official_asr','select example',2,8),1)
        self.assertEqual(self.start(request=self.request(wake_source='official_asr',wake_text='select example'),
            run=2,epoch=8,caps=dict(tls.envelope(epoch=8),wake_source='official')),-1)
        self.assertEqual(self.incumbent(),before);self.run,self.epoch=1,7
        self.lib.t15_close(self.f,1,7)
        self.assertEqual(self.lib.t15_get(self.f,2),1)
        self.assertEqual(self.lib.t15_source_close(self.f),-1)
        self.assertEqual(self.lib.t15_release(self.f,1,7,0),0)
        self.assertEqual(self.lib.t15_release(self.f,1,7,1),1)
        self.assertEqual(self.lib.t15_get(self.f,4),0)
        self.assertEqual(self.start(request=self.request(wake_source='official_asr',wake_text='select example'),
            run=2,epoch=8,caps=dict(tls.envelope(epoch=8),wake_source='official')),-1)
        self.assertEqual(self.lib.t15_get(self.f,10),1);self.assertEqual(len(p.requests),1)

    def test_declared_channel_off_or_empty_does_not_fall_back(self):
        for seed in ({'official_wakeup':'off'},{'overrides':{'小爱通道唤醒词':''}}):
            with self.subTest(seed=seed):
                p=self.peer();self.seed(p,selection=None,**seed)
                self.assertEqual(self.select('official_asr','select example'),-1)
                self.assertEqual(self.start(request=self.request(wake_source='official_asr',wake_text='select example'),
                    caps=dict(tls.envelope(),wake_source='official')),-1)
                self.no_connection(p)
                self.assertEqual(self.lib.t15_free(self.f),0);self.f=None

    def test_save_only_continuation_still_refuses_load(self):
        self.assertEqual(self.lib.t15_save_only_refuses(),-1)

    def test_production_constructor_remains_refused(self):
        self.assertEqual(C.CDLL(str(self.production)).production_start(),-1)

    def test_ordinary_account_doubao_xiaozhi_absent_marker(self):
        for marker in ('account-text','cloud-e2e','xiaozhi','unknown',''):
            with self.subTest(marker=marker):
                p=self.peer();self.seed(p,marker=marker)
                self.assertEqual(self.start(),-1);self.assertEqual(p.requests,[])
                self.assertEqual(self.lib.t15_free(self.f),0);self.f=None

    def test_mixed_record_name_refuses(self):
        p=self.peer();self.seed(p,record_name='other.sh.json')
        self.assertEqual(self.start(),-1);self.assertEqual(p.requests,[])

    def test_mismatched_selection_and_envelope_refuse(self):
        p=self.peer();self.seed(p)
        self.assertEqual(self.start(request=self.request(script_id='other.sh')),-1)
        self.assertEqual(self.start(run=2,epoch=8,caps=dict(tls.envelope(epoch=8),script_id='other.sh')),-1)
        self.assertEqual(self.start(request=self.request(wake_source='manual'),run=3,epoch=9),-1)
        self.assertEqual(p.requests,[])

    def test_invalid_saved_token_pin_port_or_schema(self):
        for change in ({'token':'short'},{'token':'x'*31+'!'},{'spki':'z'*64},{'port':'65536'},{'port':'0'}):
            with self.subTest(change=change):
                p=self.peer();self.seed(p,connection=change)
                self.assertEqual(self.start(),-1);self.assertEqual(p.requests,[])
                self.assertEqual(self.lib.t15_free(self.f),0);self.f=None

    def test_stale_script_record_ca_and_lock(self):
        for target in ('script','record','ca','lock'):
            with self.subTest(target=target):
                p=self.peer();self.seed(p)
                path=getattr(self,target);data=path.read_bytes();path.unlink();path.write_bytes(data);path.chmod(0o600)
                # CA is captured when constructing the new loan, unlike the
                # script/record/lock already retained by eo_saved_load.
                if target=='ca':path.write_text('synthetic invalid CA')
                self.assertLess(self.start(),0);self.assertEqual(p.requests,[])
                self.assertEqual(self.lib.t15_free(self.f),0);self.f=None

    def test_wrong_ca_pin_and_token_actual_tls(self):
        for change in ({'ca_file':str(self.wrong_ca)},{'spki':'00'*32},{'token':'bad_'+'x'*32}):
            with self.subTest(change=change):
                p=self.peer();self.seed(p,connection=change)
                self.assertEqual(self.start(),-2)
                self.assertEqual(len(p.requests),1 if 'token' in change else 0)
                self.assertEqual(self.lib.t15_get(self.f,4),0)
                self.assertEqual(self.lib.t15_free(self.f),0);self.f=None

    def test_selection_invalidation_closes_before_submit(self):
        p=self.live();self.lib.t15_invalidate(self.f)
        raw=tls.encoded(tls.envelope('doubao.search',command=tls.UUID[:-1]+'2',params={'query':'example'}))
        self.assertEqual(self.lib.t15_send(self.f,1,7,raw,len(raw)),-2)
        self.assertEqual(self.lib.t15_get(self.f,2),0);self.assertTrue(p.frames.empty())

    def test_source_close_refuses_hold_and_cleanup_releases_it(self):
        self.live();self.assertEqual(self.lib.t15_source_close(self.f),-1)
        self.lib.t15_close(self.f,1,7);self.assertEqual(self.lib.t15_get(self.f,4),0)
        self.assertEqual(self.lib.t15_source_close(self.f),0)

    def test_changed_record_closes_and_does_not_revive(self):
        p=self.live();old=self.record.read_bytes();self.record.write_bytes(old+b' ')
        self.assertEqual(self.lib.t15_pump(self.f,1,7),-2)
        self.record.write_bytes(old)
        self.assertEqual(self.lib.t15_pump(self.f,1,7),-2);self.assertTrue(p.frames.empty())

    def test_ca_replacement_closes_before_next_effect(self):
        p=self.live();self.ca.unlink();shutil.copyfile(self.cert,self.ca);self.ca.chmod(0o600)
        self.assertEqual(self.lib.t15_pump(self.f,1,7),-2);self.assertTrue(p.frames.empty())

    def test_unknown_retains_original_hold_until_actual_resource_reap(self):
        got=threading.Event()
        def operation(peer,conn):
            _,frame=tls.read_ws(conn);peer.frames.put((2,frame));q=json.loads(frame[48:])
            conn.sendall(tls.ws(tls.wire(6,dict(command_id=q['command_id'],task_id='pending',state='started'),generation=5)))
            got.set()
            while not peer.stop.wait(.02):pass
        p=self.live(operation)
        raw=tls.encoded(tls.envelope('doubao.search',command=tls.UUID[:-1]+'2',params={'query':'example'}))
        self.assertEqual(self.lib.t15_send(self.f,1,7,raw,len(raw)),1);self.wait(lambda rc:rc==2)
        self.lib.t15_invalidate(self.f);self.assertEqual(self.lib.t15_pump(self.f,1,7),-2)
        self.assertEqual(self.lib.t15_get(self.f,2),1);self.assertEqual(self.lib.t15_get(self.f,4),1)
        self.assertEqual(self.lib.t15_free(self.f),-1)
        self.assertEqual(self.lib.t15_release(self.f,1,7,0),0)
        self.assertEqual(self.lib.t15_release(self.f,1,7,1),1)
        self.assertEqual(self.lib.t15_get(self.f,4),0)

    def test_new_identity_old_callbacks_cannot_touch_successor(self):
        caps=json.loads((COMMON/'caps.fixture.json').read_bytes());caps['features'].append('session.command_id')
        caps['apps'][0]['app']='doubao'
        class Twice(tls.Peer):
            def run(peer):
                for _ in range(2):
                    if not peer.stop.is_set():super(Twice,peer).run()
        def exchange(peer,conn):
            _,frame=tls.read_ws(conn);peer.frames.put((2,frame));epoch=json.loads(frame[48:])['epoch']
            conn.sendall(tls.ws(tls.wire(32,caps,epoch=epoch)))
            while not peer.stop.is_set():
                conn.settimeout(.1)
                try:
                    if not conn.recv(1):return
                except TimeoutError:pass
        p=Twice(self,handler=exchange);self.peers.append(p);self.seed(p)
        self.assertEqual(self.start(),1);self.wait(lambda rc:rc==1);p.frames.get(timeout=1)
        self.lib.t15_close(self.f,1,7)
        self.assertEqual(self.select(run=2,epoch=8),1)
        self.assertEqual(self.start(run=2,epoch=8),1);self.wait(lambda rc:rc==1);p.frames.get(timeout=1)
        self.assertEqual(self.lib.t15_pump(self.f,1,7),-1)
        self.lib.t15_close(self.f,1,7)
        self.assertEqual(self.lib.t15_release(self.f,1,7,0),-1)
        self.assertEqual(self.lib.t15_get(self.f,1),1)
        self.assertEqual(self.lib.t15_get(self.f,4),1)
        self.assertEqual(len(p.requests),2)
        raw=tls.encoded(tls.envelope(epoch=7))
        self.assertEqual(self.lib.t15_start(self.f,self.request(),raw,len(raw),1,7),-1)
        self.assertEqual(self.lib.t15_get(self.f,1),1)

    def test_source_change_during_upgrade_prevents_caps_effect(self):
        def change(response):
            self.record.write_bytes(self.record.read_bytes()+b' ')
            return response
        p=self.peer(upgrade=change);self.seed(p)
        self.assertEqual(self.start(),-2);self.assertTrue(p.frames.empty())
        self.assertEqual(self.lib.t15_get(self.f,1),0)

    def test_missing_saved_fields_never_mix_environment_or_defaults(self):
        p=self.peer();self.seed(p)
        # Recreate a valid retained source with an intentionally incomplete
        # record; the original store does not read environment fallbacks.
        self.assertEqual(self.lib.t15_free(self.f),0);self.f=None
        d=json.loads(self.record.read_text());del d['token'];self.record.write_text(json.dumps(d))
        self.f=self.lib.t15_new(os.fsencode(self.root),b'fixture.sh',b'fixture.sh.json');self.assertTrue(self.f)
        old=os.environ.get('PHONE_TOKEN');os.environ['PHONE_TOKEN']=tls.TOKEN
        try:self.assertEqual(self.start(),-1)
        finally:
            if old is None:os.environ.pop('PHONE_TOKEN',None)
            else:os.environ['PHONE_TOKEN']=old
        self.assertEqual(p.requests,[])

    def test_source_invalidated_inside_original_reap_blocks_continuation(self):
        def operation(peer,conn):
            _,frame=tls.read_ws(conn);peer.frames.put((2,frame));q=json.loads(frame[48:])
            conn.sendall(tls.ws(tls.wire(32,dict(kind='result',command_id=q['command_id'],task_id='released',text='synthetic'),generation=5)))
            while not peer.stop.wait(.02):pass
        p=self.live(operation)
        raw=tls.encoded(tls.envelope('doubao.search',command=tls.UUID[:-1]+'2',params={'query':'example'}))
        self.assertEqual(self.lib.t15_send(self.f,1,7,raw,len(raw)),1);self.wait(lambda rc:rc==3)
        self.assertEqual(self.lib.t15_release(self.f,1,7,2),-2)
        self.assertEqual(self.lib.t15_get(self.f,1),0)
        self.assertEqual(self.lib.t15_get(self.f,2),0)
        self.assertEqual(self.lib.t15_get(self.f,4),0)
        self.assertEqual(self.lib.t15_send(self.f,1,7,raw,len(raw)),-2)


if __name__ == '__main__':unittest.main()

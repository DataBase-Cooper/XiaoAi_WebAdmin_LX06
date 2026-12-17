"""Current settings save -> unchanged original U40 native TLS/FLOW/K6 consumer.

This focused host composition keeps t276's original native main and every C
assertion. It uses the real current settings CLI as the producer, and the
existing loopback TLS peer. No legacy GeneratedSettings ancestor is involved.
External resource/CTL certificates remain t276's explicit host models; this
does not authorize runtime registration, account/device access, or audio.
"""
import hashlib
import json
import os
from pathlib import Path
import struct
import subprocess
import tempfile
import unittest
import zlib

import test_t267_bridge_profile as tls

ROOT = Path(__file__).resolve().parents[5]
INSTALLER = ROOT/'kws/lx06-installer'
BRIDGE = INSTALLER/'runtime/dialogue-core/bridge'
COMMON = INSTALLER/'runtime/common/bridge-contract'
DRAFT = ROOT/'docs/plan/parallel-evidence/a/settings-draft'
FIXTURE = Path(__file__).parent/'shared/t276_unified_flow_fixture.c'
FIXTURE_SHA = '8da7f65996e90d51d3bbd2fdd7fa6975979c3a27b5e8ad6c0456363ad91be9a3'


class CurrentUnifiedFlow(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if os.name != 'posix':
            raise AssertionError('Linux required')
        if hashlib.sha256(FIXTURE.read_bytes()).hexdigest() != FIXTURE_SHA:
            raise AssertionError('review original U40 consumer change')
        cls.temp = tempfile.TemporaryDirectory(prefix='current-u40-', dir='/tmp')
        cls.addClassCleanup(cls.temp.cleanup)
        cls.work = Path(cls.temp.name)
        fs = subprocess.check_output(['stat','-f','-c','%T',cls.work], text=True).strip()
        if fs not in ('ext2/ext3','ext4','tmpfs'):
            raise AssertionError('Linux filesystem required')
        cls.scripts, cls.settings = cls.work/'scripts', cls.work/'settings'
        for p in (cls.scripts, cls.settings):
            p.mkdir(mode=0o700)
        cls.commands = []
        cls.helper = cls.work/'settings-helper'
        # The existing run-script consumer's actual native helper build shape.
        # No helper patch, replacement save function, or fixture macro.
        cls.build(['gcc','-std=c11','-O2',
            '-DLX06_SETTINGS_DIR="'+str(cls.settings)+'"',
            str(INSTALLER/'runtime/model-adapter/script-settings.c'),'-o',str(cls.helper)])
        sources = [DRAFT/'extension-objects.c', DRAFT/'ctl-config.c', DRAFT/'schedule-hash.c',
            INSTALLER/'hooks/unified/dropbear-2017.75/libtomcrypt/src/hashes/sha2/sha256.c']
        sources += [COMMON/n for n in ('caps.c','caps_json.c','describe.c')]
        sources += [BRIDGE/n for n in ('wire.c','discovery.c','operation.c','session.c',
            'profile.c','flow.c','system_op.c','system_file.c','flow_session.c','inbox_store.c',
            'flow_session_log.c','flow_owner_store.c','flow_owner_handoff.c','flow_session_ledger.c',
            'result_inbox.c','object_flow.c')]
        sources += [BRIDGE/'../adapters/support/xiaozhi/ws_frame.c', FIXTURE]
        # Exactly t276 UnifiedFlow's native flags and source list, with its
        # original U40_NATIVE_MAIN for both normal and sanitizer execution.
        flags = ['gcc','-std=c11','-Wall','-Wextra','-Werror','-Wno-unused-function',
            '-Wno-misleading-indentation','-Wno-deprecated-declarations',
            '-DLX06_EXTENSION_OBJECTS_FIXTURE','-DLX06_SETTINGS_DRAFT_FIXTURE',
            '-DLX06_INTERACTIVE_FLOW_FIXTURE','-I'+str(INSTALLER/'hooks/webd'),'-I'+str(DRAFT),
            '-DARGTYPE=4','-I'+str(INSTALLER/'hooks/unified/dropbear-2017.75'),
            '-I'+str(INSTALLER/'hooks/unified/dropbear-2017.75/libtomcrypt/src/headers')]
        cls.runners = []
        for name, extra in (('native',['-O2']), ('sanitized',['-O1','-g',
                '-fsanitize=address,undefined','-fno-omit-frame-pointer','-fno-pie','-no-pie'])):
            runner = cls.work/name
            cls.build([*flags,'-DU40_NATIVE_MAIN',*extra,*map(str,sources),
                '-Wl,--wrap=fsync','-lssl','-lcrypto','-o',str(runner)])
            cls.runners.append(runner)
        cls.cert, cls.key = cls.work/'cert.pem', cls.work/'key.pem'
        subprocess.run(['openssl','req','-x509','-newkey','rsa:2048','-nodes','-days','1',
            '-subj','/CN=SYNTHETIC CURRENT U40','-addext','subjectAltName=IP:127.0.0.1',
            '-keyout',str(cls.key),'-out',str(cls.cert)],check=True,capture_output=True)
        pub = subprocess.run(['openssl','x509','-in',str(cls.cert),'-pubkey','-noout'],
            check=True,capture_output=True).stdout
        der = subprocess.run(['openssl','pkey','-pubin','-outform','DER'],input=pub,
            check=True,capture_output=True).stdout
        cls.pin = hashlib.sha256(der).hexdigest()

    @classmethod
    def build(cls, command):
        result = subprocess.run(command,capture_output=True,text=True,timeout=180)
        cls.commands.append(dict(command=command,exit_code=result.returncode,
            stdout=result.stdout,stderr=result.stderr))
        (cls.work/'builds.json').write_text(json.dumps(cls.commands,indent=2)+'\n')
        if result.returncode:
            raise AssertionError(result.stdout+result.stderr)

    def produce(self, token, label):
        schema = dict(version=1,title='Saved current U40 fixture',
            fields=[dict(name='token',label='Token',type='password',maxBytes=128),
                    dict(name='opaque',label='Opaque',type='text',maxBytes=64)],
            actions=[dict(id='save',label='Save',fields=['token','opaque'])])
        script = self.scripts/'target.sh'
        script.write_text('#!/bin/sh\n# LX06-AUDIO-MODE: phone-bridge\n'
            '# LX06-PHONE-APPS: demo\n# LX06-LOCAL-CHANNEL: select sample\n'
            '# LX06-EXTENSION-BEGIN\n# '+json.dumps(schema,separators=(',',':'))+
            '\n# LX06-EXTENSION-END\nexit 2\n')
        script.chmod(0o600)
        record = self.settings/'target.sh.json'
        if record.exists():
            record.unlink()
        request = dict(action='save',values=dict(token=token,opaque='SYNTHETIC-'+label))
        result = subprocess.run([str(self.helper),'save',str(script)],
            input=json.dumps(request,separators=(',',':')),capture_output=True,text=True,timeout=30)
        self.assertEqual(result.returncode,0,result.stdout+result.stderr)
        self.assertEqual(json.loads(record.read_text()),request['values'])
        self.assertEqual(record.stat().st_mode&0o777,0o600)
        self.assertTrue((self.settings/'.lock').is_file())
        return script, record, dict(command=[str(self.helper),'save',str(script)],
            exit_code=result.returncode,stdout=result.stdout,stderr=result.stderr,
            script_sha256=hashlib.sha256(script.read_bytes()).hexdigest(),
            record_sha256=hashlib.sha256(record.read_bytes()).hexdigest())

    def test_current_saved_record_reaches_original_native_and_sanitized_chain(self):
        caps = json.loads((COMMON/'caps.fixture.json').read_bytes())
        caps['features'].append('session.command_id')
        for op in caps['apps'][0]['ops']:
            op['session'] = 'keep'
        # Preserve the original sanitizer exchange, including the separate ACK
        # and terminal READY, two linked steps and three independent cycles.
        def exchange(peer, conn):
            peer.frames.put(tls.read_ws(conn))
            conn.sendall(tls.ws(tls.wire(32,caps,epoch=7)))
            for i in range(2):
                _, frame = tls.read_ws(conn)
                peer.frames.put((2,frame))
                command = json.loads(frame[48:])['command_id']
                conn.sendall(tls.ws(tls.wire(6,dict(command_id=command,
                    task_id='native-'+str(i),state='started'),epoch=7,generation=5)))
                conn.sendall(tls.ws(tls.wire(32,dict(kind='result',command_id=command,
                    task_id='native-'+str(i),text='native complete'),epoch=7,generation=5)))
            peer.stop.wait(1)
        for runner in self.runners:
            for cycle in range(3):
                label=runner.name+'-'+str(cycle)
                with self.subTest(mode=runner.name,cycle=cycle):
                    state=self.work/label;state.mkdir(mode=0o700)
                    doc=dict(version=1,flows=[dict(name='sample',steps=[
                        dict(id='s0',action='demo.search',params={'query':'first'}),
                        dict(id='s1',action='demo.search',params={'query':{'$ref':'steps.s0.text'}})])])
                    carrier=state/'bridge_flows.json'
                    carrier.write_text(json.dumps(doc,separators=(',',':')));carrier.chmod(0o600)
                    script,record,producer=self.produce('B'*32,label)
                    before=(script.read_bytes(),record.read_bytes(),carrier.read_bytes())
                    peer=tls.Peer(self,handler=exchange,token='B'*32)
                    try:
                        command=[str(runner),str(state),str(self.scripts),str(self.settings),record.name,
                            str(peer.port),str(self.cert),'B'*32,self.pin]
                        result=subprocess.run(command,capture_output=True,text=True,timeout=30,
                            env={**os.environ,'ASAN_OPTIONS':'detect_leaks=1:halt_on_error=1',
                                 'UBSAN_OPTIONS':'halt_on_error=1'})
                        evidence=dict(producer=producer,command=command,exit_code=result.returncode,
                            stdout=result.stdout,stderr=result.stderr,fixture_sha256=FIXTURE_SHA)
                        (state/'result.json').write_text(json.dumps(evidence,indent=2)+'\n')
                        print('CURRENT_U40_RESULT='+json.dumps(evidence,separators=(',',':')),flush=True)
                        self.assertEqual(result.returncode,0,result.stdout+result.stderr)
                        self.assertIn('actual A saved source/TLS/FLOW/owner/K6/reopen: pass',result.stdout)
                        self.assertEqual(len(peer.requests),1)
                        frames=[peer.frames.get(timeout=1)[1] for _ in range(3)]
                        self.assertTrue(peer.frames.empty())
                        messages=[json.loads(f[48:]) for f in frames]
                        self.assertEqual(messages[0]['action'],'caps.request')
                        self.assertEqual(messages[0]['script_id'],'target.sh')
                        self.assertEqual([m['action'] for m in messages[1:]],['demo.search','demo.search'])
                        self.assertEqual([m['params']['query'] for m in messages[1:]],['first','native complete'])
                        (state/'actual-wire.json').write_text(json.dumps(messages,indent=2)+'\n')
                        self.assertEqual((script.read_bytes(),record.read_bytes(),carrier.read_bytes()),before)
                        journal=(state/'flow-journal.v1').read_bytes()
                        self.assertEqual(journal[:8],b'LX06FLW1')
                        version,length,crc,reserved=struct.unpack('<IIII',journal[8:24])
                        self.assertEqual((version,length,reserved),(1,len(journal)-24,0))
                        self.assertEqual(zlib.crc32(journal[24:]),crc)
                        self.assertEqual(struct.unpack('<I',journal[24:28])[0],9)
                        self.assertEqual(journal[24+198:24+262].decode(),producer['record_sha256'])
                        (state/'saved-record.json').write_bytes(before[1])
                        (state/'saved-script.sh').write_bytes(before[0])
                    finally:
                        peer.close()


if __name__ == '__main__':
    unittest.main()

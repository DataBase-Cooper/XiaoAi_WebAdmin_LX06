"""A31: original complete joint save -> retained owner -> actual B16 TLS/caps.

The only synthetic part is the loopback phone/cert fixture from frozen B16.
No injected admission/identity function, token-only store or substitute writer.
"""
import ctypes as C
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import unittest

import test_target_settings_joint_draft as original
from token_sync_draft import Profile
from settings_draft import Invalid

ROOT = Path(__file__).resolve().parents[5]
DRAFT = ROOT/'docs/plan/parallel-evidence/a/settings-draft'


class SourceOwner(original.TargetSettingsJointTest):
    # Reuse the ORIGINAL composition/harness; inherited cases are run separately
    # by the four required regressions, not counted again in this package.
    for _name in dir(original.TargetSettingsJointTest):
        if _name.startswith('test_'):
            locals()[_name] = None

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        fixed = ROOT/'_input/t269-b16'
        inventory = json.loads((ROOT/'_input/t269-b16-inputs.json').read_text())
        if inventory['commit'] != '5fe2a2980fec948839f5d48e41c21442804a122d':
            raise AssertionError('wrong frozen B16')
        for name, expected in inventory['files'].items():
            if hashlib.sha256((fixed/name).read_bytes()).hexdigest() != expected:
                raise AssertionError('frozen B16 input drift: '+name)
        spec = importlib.util.spec_from_file_location('t269_fixed_peer',
            fixed/'kws/lx06-installer/tests/parallel/b/test_t267_bridge_profile.py')
        cls.peer_module = importlib.util.module_from_spec(spec);spec.loader.exec_module(cls.peer_module)
        b = cls.peer_module
        b.BridgeProfile.setUpClass();cls.addClassCleanup(b.BridgeProfile.tearDownClass)
        sources = [b.COMMON/n for n in ('caps.c','caps_json.c','describe.c')]
        sources += [b.BRIDGE/n for n in ('wire.c','discovery.c','operation.c','session.c','profile.c')]
        sources += [b.BRIDGE/'../adapters/support/xiaozhi/ws_frame.c', DRAFT/'token-sync-b16.c']
        old = cls.lib
        command = [*cls.flags, '-D_POSIX_C_SOURCE=200809L', '-DLX06_TOKEN_SYNC_FIXTURE', '-Wno-deprecated-declarations',
            '-I'+str(b.BRIDGE), '-shared', '-fPIC', '-Wl,-z,defs',
            *cls.sources, *map(str,sources), '-lssl','-lcrypto','-o',str(cls.work/'source-owner.so')]
        result = subprocess.run(command,capture_output=True,text=True,timeout=180)
        if result.returncode:raise AssertionError(result.stderr)
        cls._compile_commands.append(command)
        cls.library = cls.work/'source-owner.so';cls.lib = C.CDLL(str(cls.library))
        for name, fn in old.__dict__.items():
            if isinstance(fn,C._CFuncPtr):
                target = getattr(cls.lib,name);target.argtypes,target.restype = fn.argtypes,fn.restype
        cls.lib.recognition_target_profile_borrow.argtypes = [C.c_void_p,C.c_int,C.POINTER(Profile)]
        cls.lib.recognition_target_profile_current.argtypes = [C.c_void_p,C.c_int]
        cls.lib.recognition_target_profile_release.argtypes = [C.c_void_p]
        cls.fixed_inputs = inventory
        cls.evidence = []

    @classmethod
    def tearDownClass(cls):
        folder = os.environ.get('LX06_A31_REPORT_DIR')
        if folder:
            path = Path(folder);path.mkdir(parents=True,exist_ok=True)
            (path/'native.json').write_text(json.dumps(dict(
                commands=cls._compile_commands, frozen_b16=cls.fixed_inputs,
                artifacts={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in
                    [cls.library,*cls.joint_runners]}, consumers=cls.evidence,
                runtime_authorized=False),indent=2)+'\n')
        super().tearDownClass()

    def setUp(self):
        super().setUp()
        self.peers = [];self.addCleanup(self.close_peers)
        b = self.peer_module.BridgeProfile
        self.cert,self.key = b.cert,b.key
        self.ca = self.base/'trusted-ca.pem';self.ca.write_bytes(b.cert.read_bytes());self.ca.chmod(0o600)
        self.pin = b.pin.hex()
        self.original_full = self.full
        # Native owner freezes this candidate's field mapping. The real script
        # schema (not browser JSON) declares all mapped fields.
        def full():
            self.original_full()
            fields = [dict(name=n,label=n,type='password' if n=='token' else 'text',
                           maxBytes=128 if n=='token' else 2048) for n in
                ('host','port','ca_file','spki','token','phone_allowlist','speaker_allowlist')]
            header = json.dumps(dict(version=1,title='Host candidate connection',fields=fields,
                actions=[dict(id='save',label='Save',fields=[f['name'] for f in fields])]),indent=2)
            self.script.write_bytes(('# LX06-EXTENSION-BEGIN\n'+''.join('# '+line+'\n' for line in
                header.splitlines())+'# LX06-EXTENSION-END\n').encode()+self.script.read_bytes())
        self.full = full

    def close_peers(self):
        for peer in self.peers:peer.close()

    def peer(self, root=None, name='peer.sh', raw=None, *, mode='caps', token='B'*32):
        # Original setup uses peer(root,...) to create scripts.
        if root is not None:return super().peer(root,name,raw)
        b = self.peer_module
        caps = json.loads((b.COMMON/'caps.fixture.json').read_text())
        def exchange(peer,conn):
            opcode,frame=b.read_ws(conn);peer.frames.put((opcode,frame))
            epoch=json.loads(frame[48:])['epoch']
            if mode=='4001':conn.sendall(b.ws(b'\x0f\xa1',8))
            elif mode=='caps':conn.sendall(b.ws(b.wire(32,caps,epoch=epoch)))
            while not peer.stop.wait(.02):pass
        peer=b.Peer(self,handler=exchange,token=token);self.peers.append(peer)
        return peer

    def connection(self,peer,**extra):
        return dict(host='127.0.0.1',port=str(peer.port),ca_file=str(self.ca),spki=self.pin,
            token='B'*32,phone_allowlist='fixture.speaker',speaker_allowlist='fixture.phone',**extra)

    def load_connection(self,peer,**updates):
        fields=self.connection(peer);fields.update(updates)
        self.policy(name='target.sh',opaque='synthetic_private',removed_field='keep unknown',**fields)
        return self.load_both(),fields

    def save_connection(self,peer,**updates):
        view,fields=self.load_connection(peer,**updates)
        req=self.patch(view,changes={'local.mode':'off'})
        before=self.record.read_bytes()
        self.assertTrue(self.attempt(1,req)[1]['saveable']);self.assertEqual(self.record.read_bytes(),before)
        self.assertEqual(peer.requests,[])
        editor=self.service.form._editor;native=editor._native_edit;calls=[]
        def counted(*args):calls.append(1);return native(*args)
        editor._native_edit=counted
        status,result,wire=self.attempt(2,req)
        self.assertEqual((status,result['rc']),(200,0));self.assertEqual(calls,[1])
        for field,value in fields.items():self.assertEqual(json.loads(self.record.read_bytes())[field],value)
        self.assertNotIn(b'B'*32,wire);self.assertNotIn(b'synthetic_private',wire)
        self.assertEqual(self.lib.rtv_test_live(),0)
        self.assertEqual(self.attempt(2,req)[0],503)
        return result

    def test_confirmed_complete_joint_save_consumes_native_loan_once(self):
        peer=self.peer();result=self.save_connection(peer)
        self.assertEqual(result['sync'],'caps_ready');self.assertEqual(len(peer.requests),1)
        opened=json.loads(peer.frames.get(timeout=1)[1][48:])
        self.assertEqual((opened['action'],opened['script_id']),('caps.request','target.sh'))
        stored=json.loads(self.record.read_bytes())
        self.assertEqual(stored['removed_field'],'keep unknown')
        self.assertEqual(json.loads(stored['fixture_rec'])['channels']['local']['mode'],'off')
        self.assertEqual(json.loads(stored['lx06_ctl_v1'])['LX06-QISHUI-CTL-TIMEOUT'],'end')
        sequence=self.session._caps_sequence
        self.adopt_both();self.assertEqual(self.session._caps_sequence,sequence)
        self.assertEqual(len(peer.requests),1);self.assertTrue(peer.frames.empty())
        self.evidence.append(dict(consumer='original joint HTTP/native save -> B16 TLS/caps',
                                  saved_once=True,full_record_preserved=True))

    def test_bad_ca_pin_4001_keep_saved_values_and_consume_identity(self):
        for updates,mode,want in [({'ca_file':str(self.peer_module.BridgeProfile.wrong_ca)},'caps','failed'),
                ({'spki':'0'*64},'caps','failed'),({},'4001','token_invalid')]:
            peer=self.peer(mode=mode)
            self.assertEqual(self.save_connection(peer,**updates)['sync'],want)
            self.assertEqual(len(peer.requests),1 if mode=='4001' else 0)
            self.adopt_both()
            self.service.form._release();self.service.form._initialized=False
        self.assertEqual(self.session._caps_sequence,3)
        peer=self.peer();self.assertEqual(self.save_connection(peer)['sync'],'caps_ready')
        self.assertEqual(self.session._caps_sequence,4)

    def test_refusal_fsync_uncertainty_and_lost_native_response_zero_dial(self):
        peer=self.peer()
        for fault in ('refuse','fsync','lost'):
            view,_=self.load_connection(peer);req=self.patch(view,changes={'local.mode':'off'})
            if fault=='refuse':self.lib.wo_fault(1)
            if fault=='fsync':self.lib.wo_fault(2)
            if fault=='lost':
                native=self.service.form._editor._native_edit
                def lost(*args):
                    self.assertEqual(native(*args),0);raise OSError('host response lost')
                self.service.form._editor._native_edit=lost
            status,result,_=self.attempt(2,req)
            self.lib.wo_fault(0)
            if fault=='lost':self.assertEqual(status,503)
            else:self.assertEqual(result['rc'],1 if fault=='fsync' else -1)
            self.assertEqual(peer.requests,[]);self.assertEqual(self.session._caps_sequence,0)
            before=self.visible();self.assertEqual(self.attempt(2,req)[0],503)
            self.adopt_both();self.assertEqual(self.visible(),before)
            self.service.form._release();self.service.form._initialized=False

    def test_epipe_after_confirmed_probe_explicit_readback_never_replays(self):
        peer=self.peer();view,_=self.load_connection(peer);req=self.patch(view,changes={'local.mode':'off'})
        self.h.jh_config(32,0,0)
        try:self.assertIsNone(self.attempt(2,req)[0])
        finally:self.h.jh_config(0,0,0)
        self.assertEqual(len(peer.requests),1);self.assertEqual(self.session._caps_sequence,1)
        self.assertEqual(self.attempt(2,req)[0],503)
        before=self.visible();self.adopt_both();self.assertEqual(self.visible(),before)
        self.assertEqual(len(peer.requests),1);self.assertEqual(self.session._caps_sequence,1)

    def test_joint_binding_partial_and_uncertain_result_do_not_probe(self):
        peer=self.peer()
        for fault,expected in ((1,2),(2,1)):
            view,_=self.load_connection(peer)
            self.binding.write_bytes(b'target.sh\n')
            # Binding is captured again under the original joint audit, not
            # inferred from this browser/request token.
            view=self.adopt_both()
            self.lib.ru_io_config(os.fsencode(self.wake),fault)
            try:result=self.attempt(2,self.patch(view,changes={'official.mode':'off'}))[1]
            finally:self.lib.ru_io_config(os.fsencode(self.wake),0)
            self.assertEqual(result['rc'],expected);self.assertNotIn('view',result)
            self.assertEqual(peer.requests,[]);self.assertEqual(self.session._caps_sequence,0)
            before=self.visible();self.adopt_both();self.assertEqual(self.visible(),before)
            self.service.form._release();self.service.form._initialized=False
    def test_native_load_preview_and_release_cannot_admit_connections(self):
        peer=self.peer();view,_=self.load_connection(peer)
        snapshot=self.service.form._editor.snapshot
        profile=Profile();profile.token=b'unchanged'
        self.assertEqual(self.lib.recognition_target_profile_borrow(snapshot.handle,self.session.dir,C.byref(profile)),-1)
        self.assertTrue(self.attempt(1,self.patch(view))[1]['saveable'])
        self.assertEqual(self.lib.recognition_target_profile_borrow(snapshot.handle,self.session.dir,C.byref(profile)),-1)
        self.lib.recognition_target_profile_release(snapshot.handle)
        self.assertEqual(self.lib.recognition_target_profile_current(snapshot.handle,self.session.dir),-1)
        self.assertEqual(profile.token,b'unchanged');self.assertEqual(peer.requests,[])

    def test_dormant_form_does_not_claim_session_but_live_owner_is_exclusive(self):
        from recognition_target_form_draft import TargetRecognitionFormService
        dormant=TargetRecognitionFormService(self.session,self.audit,fixture_only=True,gate=lambda:True)
        self.addCleanup(dormant.dispose)
        peer=self.peer();view,_=self.load_connection(peer)
        with self.assertRaisesRegex(Invalid,'target_form_session_owned'):dormant.readback()
        # Disposing an unused contender must not revoke the actual editor.
        dormant.dispose()
        self.assertTrue(self.attempt(1,self.patch(view))[1]['saveable'])
        result=self.attempt(2,self.patch(view,changes={'local.mode':'off'}))[1]
        self.assertEqual(result['sync'],'caps_ready');self.assertEqual(len(peer.requests),1)

    def test_source_changes_after_commit_before_admission_refuse_same_saved_version(self):
        peer=self.peer();view,_=self.load_connection(peer)
        original_sync=self.session.sync_saved_target
        def changed(snapshot,form,current):
            self.script.write_bytes(self.script.read_bytes()+b'# source replaced\n')
            return original_sync(snapshot,form,current)
        self.session.sync_saved_target=changed
        result=self.attempt(2,self.patch(view,changes={'local.mode':'off'}))[1]
        self.assertEqual((result['rc'],result['sync']),(0,'unconfirmed'))
        self.assertEqual(peer.requests,[]);self.assertEqual(self.session._caps_sequence,0)
        self.assertIsNone(self.session._caps_active)

    def test_partial_connection_and_record_change_cannot_mix_versions(self):
        peer=self.peer();view,_=self.load_connection(peer)
        original_sync=self.session.sync_saved_target
        def changed(snapshot,form,current):
            stored=json.loads(self.record.read_bytes());stored['token']='C'*32
            self.record.write_text(json.dumps(stored))
            return original_sync(snapshot,form,current)
        self.session.sync_saved_target=changed
        result=self.attempt(2,self.patch(view,changes={'local.mode':'off'}))[1]
        self.assertEqual(result['sync'],'unconfirmed');self.assertEqual(peer.requests,[])
        self.assertEqual(json.loads(self.record.read_bytes())['token'],'C'*32)

    def test_busy_cancel_new_session_and_expired_callbacks(self):
        peer=self.peer(mode='silent');view,_=self.load_connection(peer)
        form=self.service.form;gate=form._gate;callbacks=[]
        def cancel():
            if peer.requests and not callbacks:
                callbacks.append(self.session._caps_loan[1])
                with self.assertRaises(Invalid):form.readback()
                with self.assertRaises(Invalid):self.session.close()
                with self.assertRaises(Invalid):self.session.sync_saved_target(form._editor.snapshot,form,lambda:True)
                form.dispose()
            return gate()
        form._gate=cancel
        self.assertEqual(self.attempt(2,self.patch(view,changes={'local.mode':'off'}))[0],503)
        self.assertEqual(self.session._caps_sequence,1);self.assertFalse(callbacks[0]())
        old=self.session;old.close();self.assertFalse(callbacks[0]())
        self.session=self.new_session()
        self.assertNotEqual(old._caps_namespace,self.session._caps_namespace)
        self.assertFalse(callbacks[0]());self.assertEqual(self.session._caps_sequence,0)
        with self.assertRaises(Invalid):old._claim_target_caps()
        self.session._joint_wake,self.session._joint_locks=self.wake,self.locks
        self.service=original.JointTargetSettingsHttpService(self.session,self.audit_observer,
            lambda:self.h.jh_gate()==0,fixture_only=True)
        self.addCleanup(self.service.dispose)
        self.assertEqual(self.h.jh_begin(self.cookie,self.service.callback),0)
        # Rebuild through the complete target entry, whose >8KiB public view
        # deliberately cannot be loaded by the legacy session.load() API.
        next_peer=self.peer()
        self.policy(name='target.sh',opaque='synthetic_private',**self.connection(next_peer))
        status,view,_=self.attempt(0);self.assertEqual(status,200)
        result=self.attempt(2,self.patch(view,changes={'local.mode':'regex'}))[1]
        self.assertEqual(result['sync'],'caps_ready');self.assertFalse(callbacks[0]())
        self.assertEqual(self.session._caps_sequence,1);self.assertEqual(self.lib.rtv_test_live(),0)


if __name__=='__main__':unittest.main()

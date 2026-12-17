"""B30 actual A -> original three stores -> TLS/caps/fixed-session/K6 prefix.

Frozen scheduled retirement remains BLOCKED, deliberately asserted below.
Certificates/keys are ephemeral HOST fixtures; no phone/device/production IO.
"""
from copy import deepcopy
import ctypes as C
import hashlib
import json
from pathlib import Path
import queue
import tempfile
import time
import unittest
from shared.t268_objects_build import build, BRIDGE, CONTRACT
import test_t267_bridge_profile as prior
from test_t267_bridge_profile import Peer, TOKEN, encoded, envelope, wire, ws, read_ws


class ScheduleSession(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        prior.BridgeProfile.setUpClass.__func__(cls)  # original test CA/peer setup
        cls.addClassCleanup(cls.tmp.cleanup)
        cls.fixture = Path(__file__).parent/'shared/t268d_schedule_fixture.c'
        sources = [CONTRACT/n for n in ('caps.c', 'caps_json.c', 'describe.c')]
        sources += [BRIDGE/n for n in ('object_flow.c', 'object_schedule.c', 'wire.c', 'discovery.c',
            'operation.c', 'profile.c', 'schedule_calendar.c', 'schedule.c', 'schedule_policy.c',
            'schedule_run.c', 'inbox_store.c', 'result_inbox.c', 'result_delivery.c')]
        sources += [BRIDGE/'../adapters/support/xiaozhi/ws_frame.c']
        cls.lib = C.CDLL(str(build(Path(cls.tmp.name), cls.fixture, sources,
            extra=['-Wno-deprecated-declarations', '-Wl,--wrap=fsync', '-lssl', '-lcrypto'])))
        cls.lib.b30_new.restype = C.c_void_p
        cls.lib.b30_new.argtypes = [C.c_char_p,C.c_void_p,C.c_size_t,C.c_void_p,C.c_size_t]
        for name, args in dict(dial=[C.c_uint,C.c_char_p,C.c_char_p,C.c_void_p,C.c_void_p,C.c_size_t],
            start=[C.c_int],dispatch=[C.c_uint,C.c_int],poll=[C.c_int],pump=[],sync=[],drained=[],
            get=[C.c_uint],set=[C.c_uint,C.c_int],edit=[],retire=[],release=[],reopen=[],free=[],stale=[],sync_fault=[C.c_int]).items():
            getattr(cls.lib,'b30_'+name).argtypes=[C.c_void_p,*args]

    def setUp(self):
        self.peers=[]; self.f=None
        self.state=tempfile.TemporaryDirectory(prefix='lx06-b30-state-',dir='/tmp')
        self.addCleanup(self.state.cleanup)
        self.control=queue.Queue()
        self.caps=json.loads((CONTRACT/'caps.fixture.json').read_bytes())
        self.caps['features'].append('session.command_id')
        # Original codec validates each live op, not a prefilled caps shortcut.
        for op in self.caps['apps'][0]['ops']:
            op['silent']=True

    def tearDown(self):
        if self.f:self.lib.b30_free(self.f)
        for peer in self.peers:peer.close()

    def create(self,steps=1,run=None,audible=True,flow=None):
        flow=flow or dict(version=1,flows=[dict(name='sample',steps=[dict(id='s'+str(i),action='demo.search',
            params={'query':'synthetic'}) for i in range(steps)])])
        schedule=dict(version=1,items=[dict(id='one',enabled=True,audible=audible,calendar={'kind':'daily'},
            time={'kind':'fixed','at':'10:00'},run=run or {'flow':'sample'})])
        s,f=encoded(schedule),encoded(flow)
        self.f=self.lib.b30_new(self.state.name.encode(),s,len(s),f,len(f))
        self.assertTrue(self.f)

    def live(self,steps=1,caps=None,**kwargs):
        self.create(steps=steps,**kwargs)
        peer_caps=deepcopy(caps or self.caps)
        def exchange(peer,conn):
            peer.frames.put(read_ws(conn));conn.sendall(ws(wire(32,peer_caps)))
            for number in range(1,steps+1):
                opcode,frame=read_ws(conn);peer.frames.put((opcode,frame))
                value=json.loads(frame[48:]);command=value['command_id']
                conn.sendall(ws(wire(6,dict(command_id=command,task_id='fixture-'+str(number),
                    state='started'),generation=5)))
                while not peer.stop.is_set():
                    try:action=self.control.get(timeout=.05);break
                    except queue.Empty:continue
                else:return
                if action=='disconnect':return
                if action=='old':
                    conn.sendall(ws(wire(32,dict(kind='result',command_id=command,
                        task_id='fixture-'+str(number),text='wrong epoch'),epoch=6,generation=5)))
                elif action=='ready':
                    conn.sendall(ws(wire(32,dict(kind='result',command_id=command,
                        task_id='fixture-'+str(number),text='completion '+str(number)),generation=5)))
                elif action=='error':
                    conn.sendall(ws(wire(40,dict(command_id=command,task_id='fixture-'+str(number),
                        code='unsupported',msg='fixture refusal'),generation=5)))
            while not peer.stop.wait(.01):pass
        peer=Peer(self,handler=exchange);self.peers.append(peer)
        request=encoded(envelope())
        self.assertEqual(self.lib.b30_dial(self.f,peer.port,str(self.cert).encode(),TOKEN.encode(),
            self.pin,request,len(request)),1)
        self.until(lambda r:r==1)
        self.assertEqual(json.loads(peer.frames.get(timeout=1)[1][48:])['action'],'caps.request')
        return peer

    def get(self,k):return self.lib.b30_get(self.f,k)
    def until(self,predicate):
        end=time.monotonic()+2;seen=[]
        while time.monotonic()<end:
            rc=self.lib.b30_pump(self.f);seen.append(rc)
            if predicate(rc):return rc
            time.sleep(.002)
        self.fail('event deadline '+str(seen[-10:]))

    def start(self,fault=0):return self.lib.b30_start(self.f,fault)
    def dispatch(self,ticket=1,fault=0):return self.lib.b30_dispatch(self.f,ticket,fault)
    def complete_step(self,ticket=1):
        self.assertEqual(self.dispatch(ticket),2)
        self.until(lambda r:r==2)  # ACK, never terminal
        self.assertEqual(self.get(4),0)
        self.assertEqual(self.get(6),2)
        self.control.put('ready');self.until(lambda r:r==3)
        return self.lib.b30_poll(self.f,0)

    def test_actual_tls_caps_intent_bound_prepare_k6_reap_retirement_blocked(self):
        peer=self.live();self.assertEqual(self.start(),1)
        self.assertEqual((self.get(2),self.get(3),self.get(9)),(5,2,1))
        self.lib.b30_set(self.f,0,0)
        self.assertEqual(self.complete_step(),3)  # real resources not reaped
        self.assertEqual(self.lib.b30_sync(self.f),-1)
        self.lib.b30_set(self.f,0,1);self.assertEqual(self.lib.b30_poll(self.f,0),4)
        self.assertEqual(self.get(2),3)
        self.assertEqual(self.lib.b30_sync(self.f),1)
        self.assertEqual((self.get(4),self.get(3),self.get(11)),(1,5,1))
        self.assertEqual(self.lib.b30_drained(self.f),1)
        self.assertEqual(self.lib.b30_retire(self.f),-1)
        self.assertEqual(self.lib.b30_release(self.f),-1)
        self.assertEqual((self.get(9),self.get(10),self.get(1)),(1,1,1))
        self.assertEqual(self.lib.b30_reopen(self.f),301)
        self.assertEqual(self.get(1),1)
        self.assertEqual(json.loads(peer.frames.get(timeout=1)[1][48:])['wake_source'],'scheduled')

    def test_two_steps_same_tls_epoch_original_fixed_log_and_owner_prefix(self):
        self.live(steps=2);self.assertEqual(self.start(),1)
        self.assertEqual(self.complete_step(1),1)
        self.assertEqual(self.complete_step(2),4)
        self.assertEqual(self.lib.b30_sync(self.f),1)
        self.assertEqual(self.lib.b30_reopen(self.f),302)
        self.assertEqual(self.get(1),2)

    def test_intent_seed_bound_reopen_without_send(self):
        self.live();self.assertEqual(self.start(),1)
        self.assertEqual(self.lib.b30_edit(self.f),1)
        self.assertEqual(self.lib.b30_reopen(self.f),500)
        self.assertEqual((self.get(3),self.get(1),self.get(14)),(4,0,1))

    def test_prepare_send_prefix_reopen_unknown_zero_replay(self):
        self.live();self.assertEqual(self.start(),1);self.assertEqual(self.dispatch(),2)
        self.control.put('disconnect')
        self.assertEqual(self.lib.b30_reopen(self.f),101)
        self.assertEqual(self.get(1),1)
        self.assertEqual(self.lib.b30_release(self.f),-1)

    def check_refusal(self,fault):
        self.live();self.assertLessEqual(self.start(fault),0)
        self.assertEqual(self.get(1),0)
        self.assertEqual(self.get(9),0)
    def test_untrusted_clock(self):self.check_refusal(1)
    def test_busy_activity(self):self.check_refusal(2)
    def test_stale_settings(self):self.check_refusal(3)
    def test_busy_atomic_acquire(self):self.check_refusal(4)
    def test_stale_revision(self):self.check_refusal(5)

    def test_oneway_caps_never_send(self):
        caps=deepcopy(self.caps);caps['apps'][0]['ops'][0]['oneway']=True
        self.live(caps=caps);self.assertEqual(self.start(),1)
        self.assertNotEqual(self.dispatch(),2);self.assertEqual(self.get(1),0)

    def test_caps_revoked_after_bound_zero_send(self):
        self.live();self.assertEqual(self.start(),1);self.lib.b30_set(self.f,3,0)
        self.assertNotEqual(self.dispatch(),2);self.assertEqual(self.get(1),0)
        self.assertEqual(self.get(9),1)

    def test_ambiguous_intent_seed_and_bound_fsync_prefixes_reopen(self):
        # Each case uses fresh real stores and a separate TLS connection.
        for fault in range(10,16):
            with self.subTest(fault=fault):
                self.live();self.assertNotEqual(self.start(fault),1)
                self.assertEqual(self.get(1),0)
                self.assertEqual(self.lib.b30_reopen(self.f),500 if fault==15 else 0)
                self.lib.b30_free(self.f);self.f=None
                for p in self.peers:p.close()
                self.peers=[]
                self.state.cleanup();self.state=tempfile.TemporaryDirectory(prefix='lx06-b30-fault-',dir='/tmp')
                self.addCleanup(self.state.cleanup)

    def test_prepare_log_ahead_and_owner_ahead_ambiguous_writes(self):
        for fault in (1,2,3,4):
            with self.subTest(fault=fault):
                self.live();self.assertEqual(self.start(),1)
                self.assertNotEqual(self.dispatch(fault=fault),2);self.assertEqual(self.get(1),0)
                self.assertEqual(self.lib.b30_reopen(self.f),{1:500,2:100,3:100,4:101}[fault])
                self.assertEqual(self.lib.b30_release(self.f),-1)
                self.lib.b30_free(self.f);self.f=None
                for p in self.peers:p.close()
                self.peers=[]
                self.state.cleanup();self.state=tempfile.TemporaryDirectory(prefix='lx06-b30-fault-',dir='/tmp')
                self.addCleanup(self.state.cleanup)

    def test_k6_refused_no_terminal_no_release(self):
        self.live();self.assertEqual(self.start(),1);self.assertEqual(self.complete_step(),4)
        self.lib.b30_set(self.f,1,1)
        self.assertEqual(self.lib.b30_sync(self.f),-1)
        self.assertNotEqual(self.get(3),5)
        self.assertEqual(self.lib.b30_release(self.f),-1)

    def test_cancel_keeps_both_sources_unknown(self):
        self.live();self.assertEqual(self.start(),1)
        self.assertEqual(self.lib.b30_poll(self.f,1),6)
        self.assertEqual((self.get(3),self.get(9),self.get(1)),(4,1,0))

    def test_old_run_never_dispatches_or_replaces_current_identity(self):
        self.live();self.assertEqual(self.start(),1)
        self.assertEqual(self.lib.b30_stale(self.f),-1)
        self.assertEqual((self.get(1),self.get(3),self.get(14)),(0,2,1))

    def test_old_wire_epoch_closes_original_without_replay(self):
        self.live();self.assertEqual(self.start(),1);self.assertEqual(self.dispatch(),2)
        self.until(lambda r:r==2);self.control.put('old');self.until(lambda r:r<0)
        self.lib.b30_poll(self.f,0)
        self.assertEqual((self.get(1),self.get(9)),(1,1))
        self.assertEqual(self.lib.b30_release(self.f),-1)

    def test_disconnect_keeps_original_prepare_and_holds(self):
        self.live();self.assertEqual(self.start(),1);self.assertEqual(self.dispatch(),2)
        self.until(lambda r:r==2);self.control.put('disconnect');self.until(lambda r:r<0)
        self.lib.b30_poll(self.f,0)
        self.assertEqual(self.lib.b30_reopen(self.f),101)
        self.assertEqual((self.get(1),self.get(9)),(1,1))

    def test_silent_aggregate_uses_original_k6_policy(self):
        self.live(audible=False);self.assertEqual(self.start(),1)
        self.assertEqual(self.complete_step(),4);self.assertEqual(self.lib.b30_sync(self.f),5)
        self.assertEqual(self.get(11),1)

    def test_typed_schedule_inputs_refused_even_empty(self):
        self.live(run={'flow':'sample','inputs':{}})
        self.assertEqual(self.start(),-2);self.assertEqual((self.get(1),self.get(9)),(0,0))

    def test_mixed_local_refused_without_hold_or_intent(self):
        self.live(flow=dict(version=1,flows=[dict(name='sample',steps=[dict(id='local',action='system.op')])]))
        self.assertEqual(self.start(),-3);self.assertEqual((self.get(1),self.get(9)),(0,0))

    def test_enhanced_timeout_refused_without_hold_or_intent(self):
        self.live(flow=dict(version=1,flows=[dict(name='sample',steps=[dict(id='enhanced',
            action='demo.search',timeout_ms=1000)])]))
        self.assertEqual(self.start(),-2);self.assertEqual((self.get(1),self.get(9)),(0,0))

    def test_flow_inputs_refused_without_hold_or_intent(self):
        self.live(flow=dict(version=1,flows=[dict(name='sample',inputs={'word':{'type':'string'}},
            steps=[dict(id='with_input',action='demo.search',params={'query':{'$ref':'input.word'}})])]))
        self.assertEqual(self.start(),-3);self.assertEqual((self.get(1),self.get(9)),(0,0))

    def test_ambiguous_k6_write_never_terminalizes_or_recreates(self):
        self.live();self.assertEqual(self.start(),1);self.assertEqual(self.complete_step(),4)
        self.assertEqual(self.lib.b30_sync_fault(self.f,2),-2)
        self.assertNotEqual(self.get(3),5)
        self.assertEqual(self.lib.b30_sync(self.f),-2)
        self.assertEqual(self.lib.b30_reopen(self.f),301)
        self.assertEqual((self.get(4),self.get(1),self.get(9)),(1,1,1))


if __name__=='__main__':unittest.main()

"""Pre-START instance binding through the same phase, budget and state owner."""
import ctypes as C
import errno
import os
import subprocess
import unittest

import test_recognition_extension_output_draft as output
import test_recognition_extension_exchange_draft as exchange
import test_keeper_instance_draft as instance


class ExtensionKeeperSource(output.RecognitionExtensionOutput):
    prepare_file = 'prepare-extension-keeper-source.py'
    client_file = 'test-extension-keeper-source-client.c'

    @classmethod
    def compile(cls, command):
        command = [str(cls.composed/'source-peer.generated.c')
                   if p==str(exchange.DRAFT/'test-keeper-session.c') else p for p in command]
        output.RecognitionExtensionOutput.compile.__func__(cls,
            [*command[:1], '-DLX06_EXTENSION_KEEPER_SOURCE_FIXTURE',
             '-DLX06_KEEPER_INSTANCE_FIXTURE', *command[1:]])

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.lib.rks_fault.argtypes = [C.c_int]
        cls.lib.rks_value.argtypes = [C.c_int]
        cls.lib.rks_value.restype = C.c_int64

    def setUp(self):
        super().setUp()
        self.lib.rks_fault(0)

    def source_outcome(self):
        v = [self.lib.rks_value(i) for i in range(10)]
        self.assertEqual((v[0], v[1], v[8], v[9]), (0, 0, 0, 0))
        self.executed.append(dict(method=self.id(), keeper_source=dict(zip(
            ('active','fixed','probes','bound','reads','error','uncertain_start',
             'start_boundaries','retired_pid','retired_ticks'), v))))
        return v

    def stage(self, **kwargs):
        result = super().stage(**kwargs)
        self.source_outcome()
        return result

    def source_stage(self, mode='normal', *, observe=None, before=None, around=None, after=None):
        errors = [];receipt = exchange.prior.Receipt(*([77]*6));seen = []
        original = self.visible(), (self.cache/'dynamic.json').read_bytes()
        fds = len(os.listdir('/proc/self/fd'))
        with self.session_peer(mode) as control:
            @exchange.prior.Observe
            def observer(p, ctx):
                try:
                    seen.append(C.cast(p, C.c_void_p).value)
                    self.assertEqual(self.lib.rxrt_current(p), 0)
                    self.assertEqual((self.lib.rks_value(0), self.lib.rks_value(1),
                                      self.lib.rks_value(2)), (1, 1, 1))
                    self.assertGreater(self.lib.rks_value(8), 0)
                    self.assertNotEqual(self.lib.rks_value(8), os.getpid())
                    return 0 if observe is None else observe(p, control)
                except BaseException as error:errors.append(error);return -1

            def launch(v):
                if before:before(v)
                def call():return self.lib.rxx_consume(v, observer, None, C.byref(receipt))
                result = call() if around is None else around(v, call)
                if after:after(v, control)
                return result

            result = self.launch_stage(observe=launch)
            stats = self.control(control, 'stats')
            self.assertEqual(stats['fd_delta'], 0)
            self.executed.append(dict(method=self.id(), mode=mode, stats=stats,
                receipt={n:getattr(receipt,n) for n,_ in receipt._fields_}, outer=result[0]))
        if errors:raise errors[0]
        values = self.source_outcome()
        self.assertEqual(self.lib.rxrt_active(), 0)
        self.assertEqual(len(os.listdir('/proc/self/fd')), fds)
        self.assertEqual((self.visible(), (self.cache/'dynamic.json').read_bytes()), original)
        self.clean()
        return result[0], receipt, seen, stats, values

    def test_bound_owner_first_status_fixes_real_peer_through_unwind(self):
        rc, r, seen, s, v = self.source_stage()
        self.assertEqual((rc, r.start_valid, r.entered, len(seen)), (0,1,1,1))
        self.assertEqual((v[2],v[3],v[4],v[5],v[6],v[7]),
                         (1,s['statuses']+s['starts']-1,3*(s['statuses']+s['starts']),0,0,1))
        self.assertEqual((s['starts'],s['stops']), (1,0))

    def test_probe_fault_never_starts_or_probes_again(self):
        for fault, error in ((1,errno.EIO),(2,errno.EIO),(5,errno.ETIMEDOUT)):
            self.session.load();self.lib.rks_fault(fault)
            rc,r,seen,s,v = self.source_stage()
            self.assertNotEqual(rc,0)
            self.assertEqual((r.attempted,seen,s['starts'],s['statuses'],v[2],v[3],v[5]),
                             (77,[],0,0,1,0,error))
            self.assertEqual(self.lib.rxb_value(1),error)
            self.lib.rks_fault(0);self.lib.rxb_config(2000,1024)

    def test_changed_start_source_has_zero_start_packet_and_no_adoption(self):
        rc,r,seen,s,v = self.source_stage(before=lambda _:self.lib.rks_fault(3))
        self.assertEqual((rc,r.attempted,r.start_valid,seen,s['starts'],s['stops']),
                         (1,1,0,[],0,0))
        self.assertEqual((v[2],v[5],v[6],v[7]),(1,errno.ESTALE,1,1))

    def test_changed_source_after_start_reply_is_unknown_not_retried(self):
        rc,r,seen,s,v = self.source_stage(before=lambda _:self.lib.rks_fault(4))
        self.assertEqual((rc,r.start_returned,r.start_valid,seen,s['starts'],s['post'],s['stops']),
                         (1,0,0,[],1,0,0))
        self.assertEqual((s['pid'],s['ticks']),(1234,0x100000001))
        self.assertEqual((v[2],v[5],v[6]),(1,errno.ESTALE,1))

    def test_lost_start_reply_keeps_unknown_without_new_status_or_stop(self):
        rc,r,seen,s,v = self.source_stage('lost')
        self.assertEqual((rc,r.start_returned,r.start_valid,seen,s['starts'],s['post'],s['stops']),
                         (1,0,0,[],1,0,0))
        self.assertEqual((v[2],v[6],v[7]),(1,1,1))
        self.assertNotEqual(v[5],0)

    def test_replacement_socket_real_pid_refuses_start_before_proc_read(self):
        packets=[];reads=[]
        def around(v, call):
            original_reads=self.lib.rks_value(4)
            # Old peer keeps its listener/table; this host peer binds the same
            # pathname under a different, real SO_PEERCRED PID and never executes.
            with instance.Peer(self.socket) as replacement:
                result=call()
            packets.extend(replacement.requests)
            reads.append(self.lib.rks_value(4)-original_reads)
            return result
        rc,r,seen,s,v=self.source_stage(around=around)
        self.assertEqual((rc,r.attempted,seen,s['starts'],s['stops'],packets,reads),
                         (1,77,[],0,0,[],[0]))
        self.assertEqual((v[2],v[5],v[6]),(1,errno.ESTALE,0))

    def test_state_source_revocation_restores_original_uid_and_stays_closed(self):
        def observe(p,c):
            self.lib.rks_fault(6)
            self.assertLess(self.lib.rxot_current(p),0)
            count=self.lib.rks_value(4);self.lib.rks_fault(0)
            self.assertLess(self.lib.rxot_current(p),0)
            self.assertEqual(self.lib.rks_value(4),count)
            return 0
        result,r,seen=self.stage(observe=observe)
        self.assertEqual((result[0][0][0],r.current_failed,result[1].restored,len(seen)),(1,1,1,1))
        self.assertEqual(self.lib.rks_value(5),errno.ESTALE)

    def test_original_job_change_is_independent_of_same_keeper_instance(self):
        rc,r,seen,s,v=self.source_stage('ticks-change')
        self.assertEqual((rc,r.start_valid,r.entered,seen,s['starts'],s['stops']),(1,1,0,[],1,0))
        self.assertEqual((v[2],v[5],v[6]),(1,0,0))

    def test_source_binding_cannot_reset_or_refresh_budget(self):
        def observe(p,c):
            until=self.lib.rxb_value(5)
            self.assertLess(self.lib.rxb_begin(),0)
            self.assertLess(self.lib.rxb_config(100000,100000),0)
            self.assertEqual((self.lib.rks_value(2),self.lib.rxb_value(5)),(1,until))
            self.lib.rxb_fault(1,10000)
            self.assertLess(self.lib.rxrt_current(p),0)
            reads=self.lib.rks_value(4);self.lib.rxb_fault(1,0)
            self.assertLess(self.lib.rxrt_current(p),0)
            self.assertEqual(self.lib.rks_value(4),reads)
            return 0
        rc,r,_,s,v=self.source_stage(observe=observe)
        self.assertEqual((rc,r.current_failed,s['starts'],s['stops'],v[2]),(1,1,1,0,1))
        self.assertEqual(self.lib.rxb_value(1),errno.ETIMEDOUT)

    def test_rpc_cap_retires_fixed_source_and_next_owner_probes_fresh(self):
        self.assertEqual(self.lib.rxb_config(2000,3),0)
        rc,r,seen,s,v=self.source_stage()
        self.assertNotEqual(rc,0)
        self.assertEqual((s['starts'],s['statuses'],seen,r.attempted,v[2]),(0,3,[],77,1))
        self.assertEqual(self.lib.rxb_value(1),errno.E2BIG)
        self.session.load();self.assertEqual(self.lib.rxb_config(2000,1024),0)
        self.assertEqual(self.source_stage()[0],0)

    def test_source_during_outer_unwind_can_reject_successful_inner_receipt(self):
        rc,r,seen,s,v=self.source_stage(after=lambda v,c:self.lib.rks_fault(6))
        self.assertEqual((rc,r.entered,r.current_failed,len(seen),s['starts'],s['stops']),
                         (1,1,0,1,1,0))
        self.assertEqual((v[2],v[5]),(1,errno.ESTALE))

    def test_late_start_reply_shares_original_deadline_and_reports_uncertainty(self):
        self.lib.rxb_fault(4,10000)
        rc,r,seen,s,v=self.source_stage()
        self.assertEqual((rc,r.start_returned,r.start_valid,seen,s['starts'],s['post'],s['stops']),
                         (1,0,0,[],1,0,0))
        self.assertEqual((v[2],v[6],v[7]),(1,1,1))
        self.assertEqual(self.lib.rxb_value(1),errno.ETIMEDOUT)

    def test_source_files_require_fixture_guard(self):
        draft=exchange.DRAFT
        p=subprocess.run(['gcc','-fsyntax-only',str(draft/self.client_file)],
                         capture_output=True,text=True,timeout=10)
        self.assertNotEqual(p.returncode,0);self.assertIn('fixture-only',p.stderr)


if __name__=='__main__':unittest.main()

"""Same phase cancellation, fixed source, retained volatile responsibility."""
import ctypes as C
import errno
import hashlib
import os
import subprocess

import test_extension_keeper_source_draft as source


class ExtensionCancel(source.ExtensionKeeperSource):
    prepare_file = 'prepare-extension-cancel.py'
    client_file = 'test-extension-cancel-client.c'

    @classmethod
    def compile(cls, command):
        source.ExtensionKeeperSource.compile.__func__(cls,
            [*command[:1], '-DLX06_EXTENSION_CANCEL_FIXTURE',
             '-DLX06_KEEPER_STOP_EXPECTED_FIXTURE', *command[1:]])

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.lib.rkc_config.argtypes = [C.c_int]
        cls.lib.rkc_value.argtypes = [C.c_int]
        cls.lib.rkc_value.restype = C.c_int64
        cls.cancel_runners=[]
        for suffix,extra in (('normal',[]),('sanitized',source.exchange.SANITIZE)):
            runner=cls.work/('cancel-core-'+suffix)
            # This core-only TU has no file transaction wrapper definitions.
            core_flags=[f for f in cls.flags if not f.startswith('-Wl,--wrap=')]
            cls.compile([*core_flags,*extra,'-DRKC_NATIVE',
                str(source.exchange.DRAFT/cls.client_file),'-o',str(runner)])
            symbols=subprocess.run(['nm','-u',str(runner)],capture_output=True,text=True,check=True)
            forbidden={'fork','execve','kill','setuid','setresuid','setgid','setresgid','waitid'}
            assert not forbidden.intersection(line.split()[-1].split('@')[0]
                                             for line in symbols.stdout.splitlines())
            cls.cancel_runners.append(runner)

    def setUp(self):
        self.lib.rkc_fixture_discard()
        super().setUp()

    def tearDown(self):
        # The private synthetic peer is already destroyed; not a release API.
        self.lib.rkc_fixture_discard()

    def outcome(self):
        values = [self.lib.rkc_value(i) for i in range(10)]
        self.executed.append(dict(method=self.id(), cancellation=dict(zip(
            ('pending','same_call_job','attempted','outcome','error',
             'keeper_pid','keeper_ticks','job_pid','job_ticks','job_uid'), values))))
        return values

    def cancel_stage(self, mode='normal', *, fault=0, expire=False, cap=False, root=False):
        self.assertEqual(self.lib.rkc_config(1), 0)
        if root:
            self.script.write_bytes(b'# LX06-RUN: root\n'+self.script.read_bytes())
            self.session.load()
        seen=[]
        def observer(p, control):
            before=self.outcome()
            self.assertEqual(before[:5], [1,1,0,0,0])
            self.assertEqual(before[7:9], [1234,0x100000001])
            self.control(control, 'mode:'+mode)
            if fault:self.lib.rks_fault(fault)
            if expire:self.lib.rxb_fault(1,10000)
            if cap:
                while self.lib.rxrt_current(p)==0:pass
            calls=self.lib.rxb_value(2)
            result=self.lib.rkc_cancel()
            seen.append(result)
            fixed=self.outcome()
            self.assertLess(self.lib.rxrt_current(p), 0)
            self.assertLess(self.lib.rkc_cancel(), 0)
            self.assertEqual(self.outcome(), fixed)
            self.assertLessEqual(self.lib.rxb_value(2)-calls, 1)
            return 0
        result=self.source_stage(observe=observer)
        values=self.outcome()
        self.assertNotEqual(result[0],0)
        self.assertEqual(values[0:3], [1,1,1])
        # Finish retires the borrow, but does not retire the task responsibility.
        self.assertEqual(self.lib.rks_value(0),0)
        self.assertLess(self.lib.rxb_begin(),0)
        self.assertLess(self.lib.rkc_config(0),0)
        self.assertLess(self.lib.rkc_cancel(),0)
        self.assertEqual(self.outcome(), values)
        return result,values,seen

    def test_cancel_exact_source_and_job_requests_once_without_completion(self):
        result,v,seen=self.cancel_stage()
        self.assertEqual((seen,v[3:5],result[3]['starts'],result[3]['stops']),
                         ([0],[1,0],1,1))
        self.assertEqual(v[9],61000)

    def test_cancel_root_job_preserves_original_zero_uid(self):
        result,v,_=self.cancel_stage(root=True)
        self.assertEqual((v[3],v[9],result[3]['stops']),(1,0,1))

    def test_cancel_lost_reply_keeps_unknown_and_original_tuple(self):
        result,v,seen=self.cancel_stage('stop-lost')
        self.assertEqual((v[3],result[3]['stops'],v[7:9]),(2,1,[1234,0x100000001]))
        self.assertLess(seen[0],0);self.assertNotEqual(v[4],0)

    def test_cancel_changed_pid_never_stops_replacement(self):
        result,v,seen=self.cancel_stage('stop-pid')
        self.assertEqual((v[3:5],result[3]['stops']),([2,errno.ESTALE],0))
        self.assertLess(seen[0],0)

    def test_cancel_high_ticks_never_stops_replacement(self):
        result,v,_=self.cancel_stage('stop-ticks')
        self.assertEqual((v[3:5],result[3]['stops'],v[8]),([2,errno.ESTALE],0,0x100000001))

    def test_cancel_uid_change_never_stops_replacement(self):
        result,v,_=self.cancel_stage('stop-uid')
        self.assertEqual((v[3:5],result[3]['stops'],v[9]),([2,errno.ESTALE],0,61000))

    def test_cancel_absent_job_is_unknown_not_success(self):
        result,v,_=self.cancel_stage('stop-missing')
        self.assertEqual((v[3:5],result[3]['stops']),([2,errno.ESRCH],0))

    def test_cancel_keeper_ticks_revoked_sends_no_stop(self):
        result,v,_=self.cancel_stage(fault=6)
        self.assertEqual((v[3:5],result[3]['stops']),([2,errno.ESTALE],0))

    def test_cancel_expired_budget_has_no_cleanup_extension(self):
        result,v,_=self.cancel_stage(expire=True)
        self.assertEqual((v[3:5],result[3]['stops']),([2,errno.ETIMEDOUT],0))

    def test_cancel_exhausted_rpc_cap_sends_nothing(self):
        self.assertEqual(self.lib.rxb_config(5000,128),0)
        result,v,_=self.cancel_stage(cap=True)
        self.assertEqual((v[3:5],result[3]['stops']),([2,errno.E2BIG],0))

    def test_uncertain_start_retains_source_without_adopting_status_job(self):
        self.assertEqual(self.lib.rkc_config(1),0)
        result=self.source_stage('lost')
        v=self.outcome()
        self.assertEqual((v[:5],v[7:10],result[3]['starts'],result[3]['post']),
                         ([1,0,0,2,0],[0,0,0],1,0))
        self.assertGreater(v[5],0);self.assertGreater(v[6],0)
        self.assertLess(self.lib.rxb_begin(),0)
        self.assertLess(self.lib.rkc_cancel(),0)
        self.assertEqual(self.outcome(),v)

    def test_no_active_phase_cannot_request_stop(self):
        self.assertEqual(self.lib.rkc_config(1),0)
        self.assertLess(self.lib.rkc_cancel(),0)
        self.assertEqual(self.outcome(),[0]*10)

    def test_cancel_replacement_keeper_real_pid_has_zero_send_and_no_proc_adoption(self):
        self.assertEqual(self.lib.rkc_config(1),0)
        packets=[];reads=[]
        def observe(p,c):
            before=self.lib.rks_value(4)
            with source.instance.Peer(self.socket) as replacement:
                self.assertLess(self.lib.rkc_cancel(),0)
            packets.extend(replacement.requests)
            reads.append(self.lib.rks_value(4)-before)
            return 0
        result=self.source_stage(observe=observe)
        v=self.outcome()
        self.assertEqual((result[0],v[3:5],result[3]['stops'],packets,reads),
                         (1,[2,errno.ESTALE],0,[],[0]))

    def test_successful_start_without_cancel_remains_owned_after_unwind(self):
        self.assertEqual(self.lib.rkc_config(1),0)
        self.assertEqual(self.source_stage()[0],0)
        v=self.outcome();self.assertEqual(v[:5],[1,1,0,0,0])
        self.assertLess(self.lib.rxb_begin(),0)
        self.assertEqual(self.outcome(),v)

    def test_cancel_core_native_normal_and_sanitized(self):
        for runner,server in zip(self.cancel_runners,self.servers):
            with self.session_peer(server=server) as control:
                before=self.control(control,'stats')
                env=dict(os.environ,LX06_SESSION_CONTROL_FD=str(control.fileno()),
                    ASAN_OPTIONS='detect_leaks=1:abort_on_error=1',UBSAN_OPTIONS='halt_on_error=1')
                p=subprocess.run([str(runner),'ext-'+hashlib.md5(b'target.sh').hexdigest()],
                    pass_fds=(control.fileno(),),capture_output=True,text=True,timeout=15,env=env)
                self.assertEqual(p.returncode,0,p.stdout+p.stderr)
                self.assertEqual(p.stderr,'')
                self.assertIn('cycles=16 requested=8 lost_reply=8',p.stdout)
                self.assertEqual(self.control(control,'stats')['fd_delta'],before['fd_delta'])
                self.executed.append(dict(method=self.id(),runner=runner.name,
                    output=p.stdout,stderr=p.stderr,exit_code=p.returncode))


if __name__=='__main__':
    import unittest
    unittest.main()

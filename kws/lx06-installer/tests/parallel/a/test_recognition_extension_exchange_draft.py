"""One original private keeper table throughout the locked phase owner."""
from contextlib import contextmanager
import ctypes as C
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import socket
import subprocess
import unittest

import test_recognition_extension_running_draft as prior

ROOT, DRAFT = prior.ROOT, prior.DRAFT
KEEPER = ROOT/'kws/lx06-installer/hooks/robust/keeper.c'
SANITIZE = ['-O1','-g','-fsanitize=address,undefined','-fno-omit-frame-pointer','-fno-pie','-no-pie']


class RecognitionExtensionExchange(unittest.TestCase):
    for _name in ('run_patch','peer','policy','audit','meta_write','new_session','declare','visible',
                  'invoke','assert_free','cache_bytes','write_cache','request','handoff','state','clean'):
        locals()[_name] = prior.RecognitionExtensionRunning.__dict__[_name]
    resource_stage = prior.RecognitionExtensionRunning.resource_stage
    launch_stage = prior.RecognitionExtensionRunning.launch_stage

    @classmethod
    def build(cls, name, extra=()):
        if not name.endswith('.so'):
            cls.unused_ancestor_runners.append(name)
            return
        return prior.RecognitionExtensionRunning.build.__func__(cls,name,extra)

    @classmethod
    def setUpClass(cls):
        if os.geteuid()!=0:
            raise AssertionError('original root peer check requires root, no skip')
        prior.RecognitionExtensionRunning.setUpClass.__func__(cls)
        spec=importlib.util.spec_from_file_location('exchange_prepare',
            DRAFT/getattr(cls,'prepare_file','prepare-extension-exchange.py'))
        cls.prepare=importlib.util.module_from_spec(spec);spec.loader.exec_module(cls.prepare)
        cls.composed=cls.work/'session'
        cls.pins=cls.prepare.prepare(KEEPER,cls.wrapper,cls.composed)
        # Keep ancestor quote-includes beside their already patched private
        # sources; moving the TU into session/ would select historical drafts.
        wrapper=cls.work/'exchange-wrapper.generated.c'
        wrapper.write_bytes((cls.composed/'exchange-wrapper.generated.c').read_bytes())
        cls.socket=cls.work/'keeper.sock'
        cls.commands=[];cls.executed=[];cls.artifacts=[]
        # The candidate must precede the ancestor's robust include directory.
        cls.flags=[cls.flags[0],'-I'+str(cls.composed/'client'),*cls.flags[1:],
                   '-DLX06_KEEPER_SESSION_FIXTURE','-DLK_SOCKET="'+str(cls.socket)+'"',
                   '-I'+str(cls.composed)]
        cls.sources=[str(wrapper) if p==str(cls.wrapper) else p
                     for p in cls.sources]
        cls.sources.append(str(DRAFT/getattr(cls,'client_file','test-extension-exchange-client.c')))
        native=(cls.work/'admission-native.generated.h').read_text()
        for old,new in {
            'REC_EXTENSION_ADMISSION_RUNNER':'REC_EXTENSION_EXCHANGE_RUNNER',
            'rex_native_invoke(':'rxx_native_invoke(',
            '20 runtime admission cycles':'20 original-exchange owner cycles',
            'zero_writes=1':'zero_settings_writes=1',
            '    free(ctl);close(ra_cache);':
                '    assert(rxx_attempts==20);\n'
                '    puts("same_peer_table=1 phase_attempts=20 actual_private_rpc=1");\n'
                '    free(ctl);close(ra_cache);',
        }.items():
            if native.count(old)!=1:raise AssertionError('exchange native drift: '+old)
            native=native.replace(old,new)
        (cls.composed/'exchange-native.generated.h').write_text(native)
        cls.library=cls.work/'extension-exchange.so'
        cls.compile([*cls.flags,*cls.sources,'-shared','-fPIC','-Wl,-z,defs','-o',str(cls.library)])
        old=cls.lib;cls.lib=C.CDLL(str(cls.library))
        for name in ('rr_config','rc_io_fault','ru_io_config','rex_config','rex_fixture','rah_current',
                     'rah_check_view','rxit_consume','rxit_current','rxst_consume','rxst_current',
                     'rxlt_consume','rxlt_current','rxrt_current','rex_original'):
            getattr(cls.lib,name).argtypes=getattr(old,name).argtypes
        cls.lib.rah_fixture=cls.lib.rex_fixture
        cls.lib.rxx_consume.argtypes=[C.POINTER(prior.LaunchView),prior.Observe,C.c_void_p,C.POINTER(prior.Receipt)]
        cls.lib.rxx_start.argtypes=[C.c_void_p,C.c_void_p,C.c_void_p]
        cls.lib.rxx_metric.argtypes=[C.c_int];cls.lib.rxx_metric.restype=C.c_uint64
        cls.runners=[];cls.servers=[]
        for suffix,flags in (('normal',[]),('sanitized',SANITIZE)):
            runner=cls.work/('exchange-'+suffix)
            cls.compile([*cls.flags,*flags,'-DREC_EXTENSION_EXCHANGE_RUNNER',*cls.sources,'-o',str(runner)])
            cls.runners.append(runner)
            server=cls.work/('peer-'+suffix)
            cls.compile(['gcc','-std=c11','-O2','-Wall','-Wextra','-Werror',*flags,
                '-DLX06_KEEPER_START_FIXTURE','-DLX06_KEEPER_SESSION_FIXTURE',
                '-I'+str(cls.composed),'-I'+str(KEEPER.parent),'-I'+str(DRAFT),
                str(DRAFT/'test-keeper-session.c'),'-Wl,--wrap=send','-Wl,--wrap=recv','-o',str(server)])
            cls.servers.append(server)
        for path in (*cls.runners,*cls.servers,cls.library):
            symbols=subprocess.run(['nm','-u',str(path)],capture_output=True,text=True,timeout=10)
            if symbols.returncode or symbols.stderr:raise AssertionError(symbols.stderr)
            forbidden={'fork','execve','kill','setuid','setresuid','setgid','setresgid','waitid'}
            if forbidden.intersection(line.split()[-1].split('@')[0] for line in symbols.stdout.splitlines()):
                raise AssertionError('process-changing syscall in inert composition')
        if os.environ.get('LX06_EXTENSION_EXCHANGE_REPORT'):
            def report():
                paths=[*cls.artifacts,*cls.composed.rglob('*.h'),*cls.composed.glob('*.c'),
                       *cls.work.glob('*.h'),*cls.work.glob('*.c')]
                Path(os.environ['LX06_EXTENSION_EXCHANGE_REPORT']).write_text(json.dumps(dict(
                    extraction=cls.pins,compile_commands=cls.commands,actually_executed=cls.executed,
                    unused_ancestor_runners_not_built=cls.unused_ancestor_runners,
                    artifact_sha256={str(p.relative_to(cls.work)):hashlib.sha256(p.read_bytes()).hexdigest()
                                     for p in paths},
                    actual_private_rpc=True,actual_daemon=False,actual_children=False),indent=2)+'\n')
            cls.addClassCleanup(report)

    @classmethod
    def compile(cls, command):
        p=subprocess.run(command,capture_output=True,text=True,timeout=60)
        if p.returncode or p.stderr:raise AssertionError(p.stdout+p.stderr)
        cls.commands.append(command);cls.artifacts.append(Path(command[command.index('-o')+1]))

    def setUp(self):
        prior.RecognitionExtensionRunning.setUp(self)

    @staticmethod
    def control(sock, command):
        sock.sendall(command.encode())
        raw=sock.recv(512).decode()
        return {k:int(v) for k,v in (item.split('=') for item in raw.split())}

    @contextmanager
    def session_peer(self, mode='normal', server=None):
        self.socket.unlink(missing_ok=True)
        control,child=socket.socketpair(socket.AF_UNIX,socket.SOCK_SEQPACKET)
        control.settimeout(3)
        listener=socket.socket(socket.AF_UNIX,socket.SOCK_SEQPACKET)
        listener.bind(str(self.socket));listener.listen(16)
        name='ext-'+hashlib.md5(b'target.sh').hexdigest()
        env=dict(os.environ,ASAN_OPTIONS='detect_leaks=1:abort_on_error=1',UBSAN_OPTIONS='halt_on_error=1')
        process=subprocess.Popen([str(server or self.servers[0]),str(listener.fileno()),
            str(child.fileno()),name],pass_fds=(listener.fileno(),child.fileno()),
            stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,env=env)
        child.close();listener.close()
        try:
            self.control(control,'reset:'+mode)
            yield control
        finally:
            try:
                if process.poll() is None:self.control(control,'quit')
            finally:
                try:out,err=process.communicate(timeout=4)
                finally:control.close();self.socket.unlink(missing_ok=True)
            self.assertEqual((process.returncode,out,err),(0,'',''))

    def stage(self, mode='normal', *, observe=None, after=None, allocation_fault=0, **kwargs):
        errors=[];seen=[];receipt=prior.Receipt(*([77]*6))
        before=self.visible(),(self.cache/'dynamic.json').read_bytes()
        fd_before=len(os.listdir('/proc/self/fd'))
        metrics_before=[self.lib.rxx_metric(i) for i in range(4)]
        with self.session_peer(mode) as control:
            @prior.Observe
            def observer(p,ctx):
                try:
                    seen.append(C.cast(p,C.c_void_p).value)
                    self.assertEqual(self.lib.rxrt_current(p),0)
                    return 0 if observe is None else observe(p,control)
                except BaseException as error:errors.append(error);return -1
            def launch(v):
                self.lib.rxrt_scope_fault(allocation_fault)
                try:rc=self.lib.rxx_consume(v,observer,None,C.byref(receipt))
                finally:self.lib.rxrt_scope_fault(0)
                if after:after(v,control)
                return rc
            result=self.launch_stage(observe=launch,**kwargs)
            stats=self.control(control,'stats')
            self.assertEqual(stats['fd_delta'],0)
            metrics=[self.lib.rxx_metric(i)-metrics_before[i] for i in range(4)]
            self.assertEqual(metrics[:3],[stats['statuses']+stats['starts'],stats['starts'],stats['statuses']])
            self.executed.append(dict(method=self.id(),mode=mode,stats=stats,
                actual_rpc=dict(calls=metrics[0],starts=metrics[1],statuses=metrics[2],elapsed_ns=metrics[3],
                                cumulative_max_call_ns=self.lib.rxx_metric(4)),
                outer=result[0],receipt={n:getattr(receipt,n) for n,_ in receipt._fields_}))
        if errors:raise errors[0]
        self.assertEqual(len(os.listdir('/proc/self/fd')),fd_before)
        self.assertEqual(self.lib.rxrt_active(),0)
        self.assertEqual((self.visible(),(self.cache/'dynamic.json').read_bytes()),before)
        self.clean()
        return result[0],receipt,seen,stats

    def test_same_real_table_idle_start_running_and_entire_unwind(self):
        def observe(p,control):
            job=p.contents.job.contents
            self.assertEqual((job.pid,job.start_ticks,job.uid),(1234,0x100000001,61000))
            self.assertLess(self.lib.rex_original(b'target.sh'),0)
            self.assertEqual(self.lib.rxlt_current(p.contents.launch),0)
            self.assertFalse((self.cache/'input.json').exists())
            return 0
        rc,r,seen,s=self.stage(observe=observe)
        self.assertEqual((rc,r.attempted,r.start_returned,r.start_valid,r.entered,r.current_failed),(0,1,1,1,1,0))
        self.assertEqual((len(seen),s['starts'],s['forks'],s['metadata'],s['stops']),(1,1,1,2,0))
        self.assertGreater(s['post'],0);self.assertGreater(s['statuses']-s['post'],0)
        self.assertEqual((s['sends'],s['reads']),(s['statuses']+1,)*2)
        self.assertLess(self.lib.rxrt_current(C.cast(seen[0],C.POINTER(prior.View))),0)

    def test_busy_idle_never_attempts_start(self):
        rc,r,seen,s=self.stage('idle-busy')
        self.assertLess(rc,0);self.assertEqual((r.attempted,seen,s['starts'],s['forks']),(77,[],0,0))

    def test_race_after_idle_rejects_same_name_without_adoption(self):
        rc,r,seen,s=self.stage('busy-at-start')
        self.assertEqual((rc,r.start_returned,r.start_valid,seen,s['starts'],s['forks'],s['stops']),
                         (1,0,0,[],1,0,0))

    def test_lost_original_start_reply_never_adopts_later_status(self):
        rc,r,seen,s=self.stage('lost')
        self.assertEqual((rc,r.start_returned,r.start_valid,seen,s['starts'],s['post'],s['metadata'],s['stops']),
                         (1,0,0,[],1,0,2,0))
        self.assertEqual((s['pid'],s['ticks']),(1234,0x100000001))

    def test_original_metadata_failure_never_grants_phase(self):
        rc,r,seen,s=self.stage('metadata-error')
        self.assertEqual((rc,r.start_valid,seen,s['starts'],s['metadata'],s['stops']),(1,0,[],1,1,1))

    def test_fresh_status_identity_or_policy_failure_closes_without_retry(self):
        for mode in ('pid-change','ticks-change','uid-change','missing','status-safe','status-lost'):
            self.session.load()
            with self.subTest(mode=mode):
                rc,r,seen,s=self.stage(mode)
                self.assertEqual((rc,r.start_valid,r.entered,r.current_failed,seen,s['starts'],s['post'],s['stops']),
                                 (1,1,0,1,[],1,1,0))

    def test_late_real_status_change_during_outer_unwind_rejects_inner_success(self):
        rc,r,seen,s=self.stage(after=lambda v,c:self.control(c,'mode:ticks-change'))
        self.assertEqual((rc,r.entered,r.current_failed,len(seen),s['starts'],s['stops']),(1,1,0,1,1,0))

    def test_observer_error_does_not_stop_by_name_or_revert_idle(self):
        rc,r,_,s=self.stage(observe=lambda p,c:-9)
        self.assertEqual((rc,r.entered,r.observer_result,r.current_failed,s['starts'],s['stops']),(1,1,-9,1,1,0))

    def test_switch_revocation_stays_closed_after_restore(self):
        def observe(p,c):
            path=self.state('autostart',b'off')
            self.assertLess(self.lib.rxrt_current(p),0);path.unlink()
            self.assertLess(self.lib.rxrt_current(p),0);return 0
        rc,r,_,s=self.stage(observe=observe)
        self.assertEqual((rc,r.current_failed,s['starts'],s['stops']),(1,1,1,0))

    def test_source_change_stays_closed_after_original_bytes_restore(self):
        original=self.script.read_bytes()
        def observe(p,c):
            self.script.write_bytes(original+b'# changed\n')
            self.assertLess(self.lib.rxrt_current(p),0)
            self.script.write_bytes(original)
            self.assertLess(self.lib.rxrt_current(p),0);return 0
        rc,r,_,s=self.stage(observe=observe)
        self.assertEqual((rc,r.current_failed,s['starts'],s['stops']),(1,1,1,0))

    def test_complete_8192_input_is_not_sent_as_keeper_arguments(self):
        self.schema['fields'][-1]['dynamic']=False;self.declare()
        raw=self.request(values=dict(model='seed',credential='fixture_private'))
        raw+=b' '*(8192-len(raw))
        def observe(p,c):
            self.assertEqual((self.cache/'input.new').read_bytes(),raw)
            self.assertNotIn(b'fixture_private',bytes(p.contents.launch.contents.request.contents))
            return 0
        rc,r,_,s=self.stage(raw=raw,dynamic=0,observe=observe)
        self.assertEqual((rc,r.start_valid,s['starts']),(0,1,1))

    def test_preview_and_allocation_failure_have_zero_start(self):
        for kwargs in (dict(preview=True),dict(allocation_fault=1)):
            self.session.load();rc,r,seen,s=self.stage(**kwargs)
            self.assertEqual((rc,r.attempted,seen,s['starts']),(0 if 'preview' in kwargs else 1,77,[],0))

    def test_explicit_root_start_uses_original_root_uid(self):
        self.script.write_bytes(b'# LX06-RUN: root\n'+self.script.read_bytes());self.session.load()
        def observe(p,c):self.assertEqual(p.contents.job.contents.uid,0);return 0
        rc,r,_,s=self.stage(observe=observe)
        self.assertEqual((rc,r.start_valid,s['uid']),(0,1,0))

    def test_native_normal_and_sanitized_complete_owner(self):
        for runner,server in zip(self.runners,self.servers):
            with self.session_peer(server=server) as control:
                p=subprocess.run([str(runner),str(self.work)],capture_output=True,text=True,timeout=90,
                    pass_fds=(control.fileno(),),env=dict(os.environ,
                    LX06_SESSION_CONTROL_FD=str(control.fileno()),ASAN_OPTIONS='detect_leaks=1:abort_on_error=1',
                    UBSAN_OPTIONS='halt_on_error=1'))
                self.assertEqual((p.returncode,p.stderr),(0,''),p.stdout+p.stderr)
                self.assertIn('cases=220',p.stdout)
                self.assertIn('same_peer_table=1 phase_attempts=20 actual_private_rpc=1',p.stdout)
                self.executed.append(dict(runner=runner.name,server=server.name,stdout=p.stdout))

    def test_composition_rejects_original_drift_and_existing_output(self):
        with self.assertRaises(ValueError):self.prepare.prepare(KEEPER,self.wrapper,self.composed)
        folder=self.work/'session-drift';folder.mkdir()
        for path in (KEEPER,KEEPER.with_name('keeper_client.h')):
            (folder/path.name).write_bytes(path.read_bytes()+(b'\n' if path==KEEPER else b''))
        with self.assertRaises(ValueError):self.prepare.prepare(folder/'keeper.c',self.wrapper,self.work/'refused-session')

    def test_new_native_fixtures_refuse_unguarded_compile(self):
        for filename in ('test-keeper-session.c','test-extension-exchange-client.c',
                         'test-recognition-extension-exchange.c'):
            p=subprocess.run(['gcc','-fsyntax-only','-I'+str(KEEPER.parent),'-I'+str(self.composed),
                str(DRAFT/filename)],capture_output=True,text=True,timeout=10)
            self.assertNotEqual(p.returncode,0);self.assertIn('fixture-only',p.stderr)


if __name__=='__main__':unittest.main()

"""Original START admission/handshake/reply on a private socket; no daemon/jobs."""
import errno
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import socket
import subprocess
import tempfile
import threading
import unittest

ROOT = Path(__file__).resolve().parents[5]
DRAFT = ROOT/'docs/plan/parallel-evidence/a/settings-draft'
KEEPER = ROOT/'kws/lx06-installer/hooks/robust/keeper.c'


def module(name, filename):
    spec = importlib.util.spec_from_file_location(name, DRAFT/filename)
    result = importlib.util.module_from_spec(spec);spec.loader.exec_module(result)
    return result


class KeeperStartSource(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if os.geteuid() != 0:
            raise AssertionError('root required for original SO_PEERCRED, no skip')
        cls.temp = tempfile.TemporaryDirectory(prefix='lx06-start-source-', dir='/tmp')
        cls.addClassCleanup(cls.temp.cleanup);cls.work = Path(cls.temp.name)
        cls.socket = cls.work/'start.sock';cls.commands=[];cls.executed=[];cls.artifacts=[]
        cls.extractor = module('keeper_start_extract', 'extract-keeper-start.py')
        cls.metadata = cls.extractor.extract(KEEPER, cls.work/'keeper-start.generated.h')
        cls.prepare = module('keeper_start_client', 'prepare-keeper-exchange.py')
        cls.client_meta = cls.prepare.prepare(KEEPER.with_name('keeper_client.h'), cls.work/'client')
        cls.servers=[];cls.clients=[]
        for suffix, flags in (('normal', []), ('sanitized', ['-O1', '-g',
                '-fsanitize=address,undefined', '-fno-omit-frame-pointer', '-fno-pie', '-no-pie'])):
            for kind, filename, include in (
                    ('server', 'test-keeper-start.c', KEEPER.parent),
                    ('client', 'test-keeper-start-client.c', cls.work/'client')):
                binary=cls.work/(kind+'-'+suffix)
                cmd=['gcc','-std=c11','-O2','-Wall','-Wextra','-Werror',
                     '-DLX06_KEEPER_START_FIXTURE','-DLK_SOCKET="'+str(cls.socket)+'"',
                     '-I'+str(cls.work),'-I'+str(include),*flags,str(DRAFT/filename),'-o',str(binary)]
                if kind=='server':cmd+=['-Wl,--wrap=send','-Wl,--wrap=recv']
                result=subprocess.run(cmd,capture_output=True,text=True,timeout=30)
                if result.returncode or result.stderr:raise AssertionError(result.stderr)
                symbols=subprocess.run(['nm','-u',str(binary)],capture_output=True,text=True,timeout=10)
                if symbols.returncode or symbols.stderr:raise AssertionError(symbols.stderr)
                forbidden={'fork','execve','kill','setuid','setresuid','setgid','setresgid','waitid'}
                if forbidden.intersection(line.split()[-1].split('@')[0] for line in symbols.stdout.splitlines()):
                    raise AssertionError('fixture links process/identity-changing syscall')
                cls.commands.append(cmd);cls.artifacts.append(binary)
                (cls.servers if kind=='server' else cls.clients).append(binary)
        if os.environ.get('LX06_KEEPER_START_REPORT'):
            def report():
                paths=[*cls.artifacts,cls.work/'keeper-start.generated.h']
                Path(os.environ['LX06_KEEPER_START_REPORT']).write_text(json.dumps(dict(
                    extraction=cls.metadata,client_candidate=cls.client_meta,
                    compile_commands=cls.commands,actually_executed=cls.executed,
                    artifact_sha256={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in paths},
                    actual_private_sockets=True,actual_daemon=False,actual_child_creation=False,
                    actual_business_execution=False),indent=2)+'\n')
            cls.addClassCleanup(report)

    def execute(self, server, client, mode):
        env=dict(os.environ,ASAN_OPTIONS='detect_leaks=1:abort_on_error=1',UBSAN_OPTIONS='halt_on_error=1')
        results=[];errors=[]
        self.socket.unlink(missing_ok=True)
        with socket.socket(socket.AF_UNIX,socket.SOCK_SEQPACKET) as listener:
            listener.bind(str(self.socket));listener.listen(1);listener.settimeout(3)
            def serve():
                try:
                    with listener.accept()[0] as connection:
                        connection.settimeout(2)
                        results.append(subprocess.run([str(server),mode,str(connection.fileno())],
                            pass_fds=(connection.fileno(),),capture_output=True,text=True,timeout=3,env=env))
                except BaseException as error:errors.append(error)
            worker=threading.Thread(target=serve);worker.start()
            try:
                response=subprocess.run([str(client),mode],capture_output=True,text=True,timeout=4,env=env)
            finally:
                worker.join(4)
        self.socket.unlink(missing_ok=True)
        self.assertFalse(worker.is_alive(),'private peer leaked')
        if errors:raise errors[0]
        self.assertEqual(len(results),1)
        for result in (response,*results):self.assertEqual((result.returncode,result.stderr),(0,''),result.stdout+result.stderr)
        parse=lambda s:{k:int(v) for k,v in (item.split('=') for item in s.split())}
        r,s=parse(response.stdout),parse(results[0].stdout)
        self.assertEqual((r['fd_delta'],s['fd_delta']),(0,0))
        self.executed.append(dict(server=server.name,client=client.name,mode=mode,reply=r,source=s))
        return r,s

    def case(self, mode, error=0, forks=1, stops=0, metadata=0):
        for server,client in zip(self.servers,self.clients):
            r,s=self.execute(server,client,mode)
            self.assertEqual((r['rc'],r['error']),(0,0) if not error else (-1,error))
            self.assertEqual((s['fork_seams'],s['stops'],s['metadata']),(forks,stops,metadata))
            self.assertEqual(s['request_reads'],1)
            self.assertEqual(s['reply_sends'],0 if mode in ('lost','pending') else 1)
            if error:self.assertEqual((r['cleared'],r['pid'],r['ticks'],r['jobs']),(1,0,0,0))
            else:
                self.assertEqual((r['pid'],r['ticks'],r['job_pid'],r['job_ticks'],r['uid']),
                                 (1234,0x100000001,1234,0x100000001,61000))

    def test_success_original_ready_eof_and_same_call_reply(self):self.case('normal',metadata=2)
    def test_used_same_name_cannot_adopt_existing_job(self):self.case('busy',errno.EBUSY,forks=0)
    def test_full_job_table_refuses(self):self.case('full',errno.EUSERS,forks=0)
    def test_invalid_request_never_enters_start(self):self.case('invalid',errno.EPROTO,forks=0)
    def test_disabled_policy_refuses(self):self.case('policy',errno.EPERM,forks=0)
    def test_safe_mode_refuses(self):self.case('safe-mode',errno.EPERM,forks=0)
    def test_broken_persistence_refuses(self):self.case('persist-broken',errno.EPERM,forks=0)
    def test_quitting_refuses(self):self.case('quitting',errno.EPERM,forks=0)
    def test_meminfo_failure_refuses(self):self.case('meminfo-error',errno.EIO,forks=0)
    def test_low_memory_refuses(self):self.case('low-memory',errno.ENOMEM,forks=0)
    def test_reserved_uid_residual_refuses(self):self.case('residual',errno.EBUSY,forks=0)
    def test_active_persist_failure_precedes_child(self):self.case('persist-error',errno.EIO,forks=0)
    def test_fork_failure_has_no_success_identity(self):self.case('fork-error',errno.EAGAIN)
    def test_unreadable_child_identity_has_no_success_reply(self):self.case('identity-error',errno.EIO)
    def test_eof_before_ready_stops_only_synthetic_child(self):self.case('incomplete',errno.ECHILD,stops=1)
    def test_short_handshake_refuses(self):self.case('short-handshake',errno.EPROTO,stops=1)
    def test_negative_handshake_refuses(self):self.case('negative-handshake',errno.EPROTO,stops=1)
    def test_duplicate_ready_refuses(self):self.case('duplicate-ready',errno.EPROTO,stops=1)
    def test_exec_errno_propagates_without_success_identity(self):self.case('exec-error',errno.ENOEXEC,stops=1)
    def test_pending_handshake_has_no_reply(self):self.case('pending',errno.EPROTO)
    def test_lost_reply_remains_unconfirmed_even_when_original_start_completed(self):self.case('lost',errno.EPROTO,metadata=2)
    def test_pending_at_exec_deadline_times_out(self):self.case('pending-expired',errno.ETIMEDOUT,stops=1)
    def test_interrupt_at_exec_deadline_times_out(self):self.case('interrupt',errno.ETIMEDOUT,stops=1)
    def test_killed_during_handshake_refuses(self):self.case('killed',errno.ECHILD,stops=1)
    def test_wait_error_refuses(self):self.case('wait-error',errno.ECHILD,stops=1)
    def test_revocation_before_reply_refuses(self):self.case('revoked',errno.ECANCELED,stops=1)
    def test_metadata_failure_has_no_success_identity(self):self.case('metadata-error',errno.EIO,stops=1,metadata=1)
    def test_second_metadata_write_failure_has_no_success_identity(self):self.case('metadata-state-error',errno.EIO,stops=1,metadata=2)

    def test_disconnect_detaches_start_before_same_fd_and_client_slot_reuse(self):
        for binary in self.servers:
            p=subprocess.run([str(binary),'reuse'],capture_output=True,text=True,timeout=3,
                env=dict(os.environ,ASAN_OPTIONS='detect_leaks=1:abort_on_error=1',UBSAN_OPTIONS='halt_on_error=1'))
            self.assertEqual((p.returncode,p.stderr),(0,''),p.stdout+p.stderr)
            self.executed.append(dict(server=binary.name,mode='reuse',output=p.stdout.strip()))

    def test_original_source_drift_and_output_reuse_refuse(self):
        with tempfile.TemporaryDirectory(prefix='drift-',dir=self.work) as tmp:
            path=Path(tmp)/'keeper.c';path.write_bytes(KEEPER.read_bytes()+b'\n')
            with self.assertRaises(ValueError):self.extractor.extract(path,Path(tmp)/'refused.h')
            path.write_bytes(KEEPER.read_bytes())
            path.with_name('keeper_client.h').write_bytes(KEEPER.with_name('keeper_client.h').read_bytes()+b'\n')
            with self.assertRaises(ValueError):self.extractor.extract(path,Path(tmp)/'refused.h')
        for target in (self.work/'keeper-start.generated.h',ROOT/'_input/refuse-start.h'):
            with self.assertRaises(ValueError):self.extractor.extract(KEEPER,target)

    def test_native_fixture_guards_refuse_product_builds(self):
        for filename in ('test-keeper-start.c','test-keeper-start-client.c'):
            p=subprocess.run(['gcc','-std=c11','-fsyntax-only','-I'+str(self.work),'-I'+str(KEEPER.parent),
                              str(DRAFT/filename)],capture_output=True,text=True,timeout=10)
            self.assertNotEqual(p.returncode,0);self.assertIn('fixture-only',p.stderr)


if __name__=='__main__':unittest.main()

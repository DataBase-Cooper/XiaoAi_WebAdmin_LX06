"""Bounded root-only WSL keeper tests; all writable paths stay in Hermes scratch.
Run: LX06_TEST_SCRATCH=/mnt/c/Users/developer/AppData/Local/hermes/cache/scratch python3 tests/test_keeper.py
Never contacts a device, builds an image, or uses the production /data tree.
"""
import ctypes
import errno
import json
import signal
import socket
import time
import os
import pathlib
import shutil
import subprocess
import tempfile
import unittest

SOURCE = pathlib.Path(__file__).resolve().parents[1] / 'hooks/robust/keeper.c'
ROOT = SOURCE.parents[2]


class KeeperTests(unittest.TestCase):
    def test_build_and_missing_daemon_fail_closed(self):
        root = os.environ.get('LX06_TEST_SCRATCH')
        if not root or 'hermes' not in root.lower() or 'scratch' not in root.lower():
            raise RuntimeError('explicit Hermes LX06_TEST_SCRATCH required')
        self.assertTrue(SOURCE.exists(), 'native keeper implementation missing')
        with tempfile.TemporaryDirectory(prefix='k-build-', dir=root) as path:
            binary = pathlib.Path(path) / 'keeper'
            env = dict(os.environ, TMPDIR=path)
            p = subprocess.run(['/usr/bin/gcc', '-std=c11', '-Wall', '-Wextra', '-Werror',
                                '-O2', str(SOURCE), '-o', str(binary),
                                '-DLK_SOCKET="' + str(pathlib.Path(path) / 'absent.sock') + '"'],
                               env=env, text=True, capture_output=True, timeout=30)
            self.assertEqual(p.returncode, 0, p.stderr)
            p = subprocess.run([str(binary), 'start', 'no-daemon', '--', '/bin/true'],
                               capture_output=True, timeout=2)
            self.assertNotEqual(p.returncode, 0)
            self.assertEqual(p.stdout, b'')


HELPER = r'''
#define _GNU_SOURCE
#include <dirent.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/prctl.h>
#include <sys/resource.h>
#include <unistd.h>
int main(int argc,char **argv) {
    if(argc>1 && !strcmp(argv[1],"escape")) {
        pid_t p=fork(); if(p<0)return 4;
        if(!p) {
            if(setsid()<0 || prctl(PR_SET_DUMPABLE,0)) _exit(5);
            FILE *f=fopen("child.pid","w"); if(!f)_exit(6);
            fprintf(f,"%ld\n",(long)getpid()); fclose(f); sleep(8); _exit(0);
        }
        usleep(80000); return 0;
    }
    if(argc>1 && !strcmp(argv[1],"badchild")) {
        pid_t p=fork(); if(p<0)return 4;
        if(!p) { usleep(300000); _exit(9); }
        return 0;
    }
    if(argc>1 && !strcmp(argv[1],"cancelchild")) {
        pid_t p=fork(); if(p<0)return 4;
        if(!p) {
            usleep(150000);
            execl("/bin/sh","sh","-c","sleep 3 & child=$!; kill -KILL \"$child\"; wait \"$child\"",(char *)NULL);
            _exit(6);
        }
        return 0;
    }
    if(argc>1 && !strcmp(argv[1],"flood")) {
        char b[4096]; memset(b,'X',sizeof(b));
        for(int i=0;i<40;i++) if(write(1,b,sizeof(b))<0)return 7;
        return 0;
    }
    if(argc>1 && !strcmp(argv[1],"limits")) {
        struct rlimit l; DIR *d=opendir("/proc/self/fd");
        struct dirent *e; int extra=0; if(!d)return 9;
        while((e=readdir(d))) { int fd=atoi(e->d_name); if(fd>2&&fd!=dirfd(d))extra++; }
        closedir(d); getrlimit(RLIMIT_AS,&l);
        printf("uid=%u gid=%u groups=%d np=%d nice=%d fd=%d as=%llu/%llu\n",
          getuid(),getgid(),getgroups(0,NULL),prctl(PR_GET_NO_NEW_PRIVS,0,0,0,0),
          getpriority(PRIO_PROCESS,0),extra,(unsigned long long)l.rlim_cur,(unsigned long long)l.rlim_max);
        return 0;
    }
    for(int i=1;i<argc;i++) puts(argv[i]);
    return 0;
}
'''


class Request(ctypes.Structure):
    _fields_ = [('magic', ctypes.c_uint32), ('action', ctypes.c_uint32),
                ('flags', ctypes.c_uint32), ('argc', ctypes.c_uint32),
                ('timeout_sec', ctypes.c_uint32), ('reserved', ctypes.c_uint32),
                ('name', ctypes.c_char * 65), ('argv', (ctypes.c_char * 512) * 16)]


def uid_processes():
    result = []
    for p in pathlib.Path('/proc').iterdir():
        if not p.name.isdigit():
            continue
        try:
            uid = int(next(s for s in (p / 'status').read_text().splitlines()
                           if s.startswith('Uid:')).split()[1])
            if 61000 <= uid <= 61031:
                result.append(int(p.name))
        except (FileNotFoundError, ProcessLookupError):
            pass
    return result


class SafetyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import fcntl
        root = os.environ.get('LX06_TEST_SCRATCH')
        if not root or 'hermes' not in root.lower() or 'scratch' not in root.lower():
            raise RuntimeError('explicit Hermes LX06_TEST_SCRATCH required, no /tmp fallback')
        if os.geteuid() != 0:
            raise RuntimeError('local WSL root required')
        cls.lease = open(pathlib.Path(root) / 'keeper-tests.lock', 'a+')
        fcntl.flock(cls.lease, fcntl.LOCK_EX | fcntl.LOCK_NB)
        if uid_processes():
            raise RuntimeError('reserved UID in use; refusing to touch unrelated processes')
        cls.work = pathlib.Path(tempfile.mkdtemp(prefix='k-', dir=root))
        # mkdtemp is 0700: isolated jobs and the non-root protocol probe must
        # traverse this fixture ancestor to reach the intended permission test.
        # Production paths and their permissions are never changed here.
        cls.work.chmod(0o755)
        cls.d = cls.work / 'r'
        cls.d.mkdir()
        cls.mounted = False
        try:
            subprocess.run(['mount', '-t', 'tmpfs', '-o', 'size=16m,mode=755',
                            'keeper-tests', str(cls.d)], check=True, timeout=5)
            cls.mounted = True
            cls.sock = str(cls.d / 'run/k.sock')
            if len(cls.sock) >= 108:
                raise RuntimeError('scratch path too long for sockaddr_un')
            cls.bin = cls.d / 'keeper'
            cls.flags = ['-D' + macro + '=\"' + str(cls.d / leaf) + '\"'
                         for macro, leaf in [('LK_STATE_DIR', 'state'), ('LK_RUN_DIR', 'run'),
                                             ('LK_USER_DIR', 'user'), ('LK_LOG_DIR', 'logs'),
                                             ('LK_UPLOAD_DIR', 'upload'), ('LK_BK_DIR', 'bk'),
                                             ('LK_MEMINFO', 'meminfo'), ('LX06_SCRIPT_POLICY_DIR','policy')]]
            cls.flags += ['-DLK_SOCKET=\"' + cls.sock + '\"', '-DLK_TESTING',
                          '-DLK_TEST_ANCHOR=\"' + str(cls.d) + '\"']
            cls.compile(SOURCE, cls.bin, cls.flags)
            (cls.d / 'helper.c').write_text(HELPER)
            cls.compile(cls.d / 'helper.c', cls.d / 'helper')
            ctypes.CDLL(None).prctl(36, 1, 0, 0, 0)  # child subreaper for crash cleanup
        except BaseException:
            cls.tearDownClass()
            raise

    @classmethod
    def compile(cls, source, output, flags=(), compiler='/usr/bin/gcc'):
        p = subprocess.run([compiler, '-std=c11', '-Wall', '-Wextra', '-Werror', '-O2',
                            str(source), '-o', str(output), *flags], text=True,
                           env=dict(os.environ, TMPDIR=str(cls.d)),
                           capture_output=True, timeout=45)
        if p.returncode:
            raise AssertionError(p.stderr)

    @classmethod
    def tearDownClass(cls):
        if getattr(cls, 'mounted', False):
            subprocess.run(['umount', str(cls.d)], check=True, timeout=5)
            cls.mounted = False
        if hasattr(cls, 'work'):
            shutil.rmtree(cls.work)
        if hasattr(cls, 'lease'):
            cls.lease.close()

    def setUp(self):
        for leaf in ['state', 'run', 'user', 'logs', 'upload', 'bk', 'policy']:
            p = self.d / leaf
            if p.is_symlink():
                p.unlink()
            elif p.exists():
                shutil.rmtree(p)
        self.daemon = None
        self.mem(131072, 100000)
        self.boot()

    def tearDown(self):
        self.halt()
        # Exclusive lease + initial empty UID check bounds cleanup to this test.
        for pid in uid_processes():
            try:
                os.kill(pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
        until = time.monotonic() + 2
        while time.monotonic() < until:
            try:
                pid, _ = os.waitpid(-1, os.WNOHANG)
            except ChildProcessError:
                break
            if not pid:
                time.sleep(.02)
        self.assertEqual(uid_processes(), [], 'test leaked reserved UID processes')

    def mem(self, total, available):
        (self.d / 'meminfo').write_text(f'MemTotal: {total} kB\nMemAvailable: {available} kB\n')

    def test_disabled_policy_stops_jobs_and_rejects_all_new_starts(self):
        policy=self.d/'policy';policy.mkdir(mode=0o755)
        state=policy/'autostart'
        self.cli('start','policy-sleeper','--timeout','0','--','/bin/sleep','30')
        state.write_text('off\n')
        for _ in range(100):
            status=self.cli('status')
            if status['jobs']==0:break
            time.sleep(.03)
        self.assertEqual(status['jobs'],0)
        self.assertEqual(status['safe_mode'],0)
        for args in [[],['--root'],['--auto']]:
            denied=self.cli('start','policy-denied',*args,'--','/bin/true',ok=False)
            self.assertNotEqual(denied.returncode,0)
        state.write_text('on\n')
        self.cli('start','policy-restored','--','/bin/true')

    def test_guarded_wake_reaches_cold_and_resident_account_session(self):
        folder = self.d / 'wake-admission'
        folder.mkdir()
        owner = folder / 'owner'
        epoch = owner.with_suffix('.epoch')
        mem = folder / 'session-memory'
        mem.write_text('MemFree: 16000 kB\nMemAvailable: 32000 kB\n')
        runner = folder / 'session-run'
        waiter = folder / 'account-wait'
        self.compile(ROOT / 'hooks/xiaoai/session-run.c', runner, [
            f'-DLX06_SESSION_FILE="{owner}"', f'-DLX06_MEMINFO_FILE="{mem}"'])
        self.compile(ROOT / 'runtime/model-adapter/account-wait.c', waiter)
        settings, core = folder / 'settings', folder / 'core'
        settings.write_text('#!/bin/sh\n[ "$1" = run ] || exit 2\nshift 2\nexec "$@"\n')
        heard = folder / 'heard'
        core.write_text(f'''#!/bin/sh
case "$1" in
    --protocol) echo LX06DIALOGUE/1;;
    --account) printf '%s\\n' "$4" >> '{heard}';;
    *) exit 2;;
esac
''')
        settings.chmod(0o700)
        core.chmod(0o700)
        (folder / 'fixture').mkdir()
        (folder / 'fixture/credentials.json').write_text('{}')
        app = folder / 'account.sh'
        source = (ROOT / 'runtime/model-adapter/account-voice.sh').read_text(encoding='utf-8')
        source = source.replace('/tmp/lx06-', str(folder / 'lx06-'))
        app.write_text(f'''ROOT='{folder}'
PROVIDER=fixture
MODEL_ID=fixture
MODEL_MAX_SECONDS=30
XA='{folder}'
SETTINGS='{settings}'
LX06_ACCOUNT_WAIT='{waiter}'
LX06_DIALOGUED='{core}'
# The account script wrapper consumes this flag before entering account-voice.sh.
if [ "$1" = --configured ]; then shift; fi
''' + source, encoding='utf-8')
        mailbox = folder / 'lx06-wake-account.sh.event'

        def owner_call(*args):
            return subprocess.run([runner, *args], capture_output=True, timeout=4).returncode

        def ticket(expired=False):
            now = time.monotonic_ns() // 1_000_000
            return f'{epoch.read_bytes().hex()}:{now + (-1 if expired else 2400)}'

        def publish(word, guarded_ticket):
            next_event = mailbox.with_suffix('.incoming')
            next_event.write_text(f'{word} 0.1 {time.monotonic():.2f} {guarded_ticket}\n')
            next_event.replace(mailbox)
            self.wait_for(lambda: not mailbox.exists())

        def voices():
            return heard.read_text().splitlines() if heard.exists() else []

        self.assertEqual(owner_call('run', 'initialize', '/bin/true'), 0)
        initial = ticket()
        self.start('account.sh', ('/bin/sh', app, '--wakeup', 'cold-wake', initial),
                   options=('--root', '--timeout', '0'))
        self.wait_for(lambda: voices() == ['cold-wake'])
        self.wait_for(lambda: owner_call('busy') == 1)

        publish('cold-replay', initial)
        self.wait_for(lambda: owner_call('busy') == 1)
        self.assertEqual(voices(), ['cold-wake'])

        before_competitor = ticket()
        competing = subprocess.Popen([runner, 'run', 'competing-owner', '/bin/sleep', '10'],
                                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        try:
            self.wait_for(lambda: owner_call('busy') == 0)
            publish('during-owner', before_competitor)
            self.assertEqual(voices(), ['cold-wake'])
        finally:
            competing.terminate()
            competing.wait(timeout=4)

        publish('after-owner-replay', before_competitor)
        publish('expired', ticket(expired=True))
        publish('resident-wake', ticket())
        self.wait_for(lambda: voices() == ['cold-wake', 'resident-wake'])
        self.wait_for(lambda: owner_call('busy') == 1)
        self.assertEqual(voices(), ['cold-wake', 'resident-wake'])

    def cli(self, *args, ok=True, **kwargs):
        p = subprocess.run([str(self.bin), *args], capture_output=True, text=True,
                           timeout=2, **kwargs)
        if ok:
            self.assertEqual(p.returncode, 0, p.stderr)
            return json.loads(p.stdout)
        return p

    def boot(self, **kwargs):
        self.daemon = subprocess.Popen([str(self.bin), 'daemon'], stdout=subprocess.PIPE,
                                       stderr=subprocess.PIPE, **kwargs)
        for _ in range(80):
            if self.daemon.poll() is not None:
                self.fail('daemon failed: ' + repr(self.daemon.communicate(timeout=1)))
            if pathlib.Path(self.sock).exists() and self.cli('status', ok=False).returncode == 0:
                return
            time.sleep(.025)
        self.fail('daemon did not become ready')

    def halt(self, crash=False):
        if self.daemon is not None:
            if self.daemon.poll() is None:
                self.daemon.kill() if crash else self.daemon.terminate()
                try:
                    self.daemon.communicate(timeout=4)
                except subprocess.TimeoutExpired:
                    self.daemon.kill()
                    self.daemon.communicate(timeout=2)
            self.daemon = None

    def wait_for(self, predicate, timeout=3):
        end = time.monotonic() + timeout
        while time.monotonic() < end:
            value = predicate()
            if value:
                return value
            time.sleep(.03)
        self.fail('bounded wait expired')

    def empty(self):
        self.wait_for(lambda: self.cli('status')['jobs'] == 0)

    def start(self, name, command=('/bin/sleep', '5'), options=()):
        return self.cli('start', name, *options, '--', *map(str, command))

    def raw(self, data, timeout=.5):
        import struct
        with socket.socket(socket.AF_UNIX, socket.SOCK_SEQPACKET) as s:
            s.settimeout(timeout)
            s.connect(self.sock)
            s.send(data)
            reply = s.recv(4096)
            self.assertGreaterEqual(len(reply), 8)
            return struct.unpack_from('=Ii', reply)[1]

    def test_compact_and_legacy_status_packets(self):
        status = Request(magic=0x4c4b3031, action=3)
        full = bytes(status)
        packet = full[:Request.argv.offset]
        self.assertEqual(len(packet), 89)
        self.assertEqual(self.raw(full), 0)
        self.assertEqual(self.raw(packet), 0)
        self.assertEqual(self.raw(packet[:-1]), errno.EPROTO)
        self.assertEqual(self.raw(packet + b'\0'), errno.EPROTO)
        start = Request(magic=0x4c4b3031, action=1, argc=1, name=b'cut')
        start.argv[0].value = b'/bin/true'
        prefix = bytes(start)[:Request.argv.offset + len(b'/bin/true')]
        self.assertEqual(self.raw(prefix), errno.EPROTO)

    def test_exec_all_hard_limits_are_read_back_numerically(self):
        reply = self.start('readback')
        pid = reply['pid']
        status = pathlib.Path('/proc', str(pid), 'status').read_text()
        self.assertIn('NoNewPrivs:\t1', status)
        groups = next(line.split(':', 1)[1].strip() for line in status.splitlines()
                      if line.startswith('Groups:'))
        self.assertEqual(groups, '')
        self.assertEqual(pathlib.Path('/proc', str(pid), 'oom_score_adj').read_text().strip(), '500')
        rows = pathlib.Path('/proc', str(pid), 'limits').read_text().splitlines()
        for label, number in [('Max processes', 16), ('Max open files', 32),
                              ('Max core file size', 0), ('Max file size', 262144),
                              ('Max address space', 64 * 1024 * 1024)]:
            columns = next(row[len(label):].split() for row in rows if row.startswith(label))
            self.assertEqual(list(map(int, columns[:2])), [number, number])
        self.cli('stop')
        self.empty()

    def test_unknown_reserved_uid_process_latches_safe(self):
        p = subprocess.Popen(['/bin/sleep', '5'], user=61007, group=61007, extra_groups=[])
        try:
            self.wait_for(lambda: self.cli('status')['safe_mode'])
            p.wait(timeout=2)
            self.assertLess(p.returncode, 0)
            self.assertNotEqual(self.cli('start', 'deny', '--', '/bin/true', ok=False).returncode, 0)
        finally:
            if p.poll() is None:
                p.kill()
            p.wait(timeout=2)

    def test_auto_marker_corruption_and_never_started_forget(self):
        self.cli('forget', 'never-started')
        marker = self.d / 'state/auto-boot'
        marker.write_text('Z' * 36 + '\n')
        marker.chmod(0o600)
        p = self.cli('start', 'startup.sh', '--auto', '--', '/bin/true', ok=False)
        self.assertNotEqual(p.returncode, 0)
        self.assertEqual(self.cli('status')['safe_mode'], 1)

    def test_runrc_only_existing_trusted_root_backup(self):
        root = self.d / 'bk'
        app = root / 'complete'
        root.mkdir(mode=0o700)
        app.mkdir(mode=0o700)
        (app / 'runid').write_text('test-run\n')
        (app / 'runid').chmod(0o644)
        self.start('complete', ('/bin/true',))
        self.empty()
        self.assertEqual((app / '.runrc').read_text().strip(), '0')
        self.start('no-backup', ('/bin/true',))
        self.empty()
        self.assertFalse((root / 'no-backup').exists())

    def test_missing_registry_with_old_workspace_stays_fail_closed(self):
        self.start('alpha', ('/bin/true',))
        self.empty()
        self.halt()
        registry = self.d / 'state/slots'
        saved = registry.with_suffix('.saved')
        registry.rename(saved)
        self.boot()
        for _ in range(3):
            self.assertNotEqual(self.cli('recover', ok=False).returncode, 0)
            self.assertEqual(self.cli('status')['safe_mode'], 1)
            self.assertFalse(registry.exists())
        saved.rename(registry)
        self.cli('recover')
        self.assertEqual(self.cli('status')['safe_mode'], 0)
        self.start('alpha', ('/bin/true',))
        self.empty()

    def test_recover_retries_startup_budget_without_restart(self):
        self.halt()
        self.mem(131072, 12288)
        self.boot()
        self.assertEqual(self.cli('status')['budget_kb'], 0)
        self.assertNotEqual(self.cli('recover', ok=False).returncode, 0)
        self.assertEqual(self.cli('status')['safe_mode'], 1)
        self.mem(131072, 49152)
        self.cli('recover')
        status = self.cli('status')
        self.assertEqual(status['budget_kb'], 47104)
        self.assertEqual(status['safe_mode'], 0)
        self.start('active')
        self.assertNotEqual(self.cli('recover', ok=False).returncode, 0)
        self.assertEqual(self.cli('status')['safe_mode'], 0)

    def test_inherited_sigchld_ignore_does_not_lose_rc(self):
        self.halt()
        self.boot(preexec_fn=lambda: signal.signal(signal.SIGCHLD, signal.SIG_IGN))
        self.start('real-rc', ('/bin/sleep', '0.2'))
        self.empty()
        self.assertEqual((self.d / 'upload/.real-rc.rc').read_text().strip(), '0')

    def test_valid_but_wrong_registry_cannot_reassign_existing_workspace_uid(self):
        self.start('alpha', ('/bin/true',))
        self.empty()
        self.halt()
        registry = self.d / 'state/slots'
        text = registry.read_text()
        self.assertIn('0 alpha\n', text)
        registry.write_text(text.replace('0 alpha\n', '0 beta\n'))
        self.boot()
        self.assertEqual(self.cli('status')['safe_mode'], 1)
        self.assertNotEqual(self.cli('start', 'beta', '--', '/bin/true', ok=False).returncode, 0)
        self.assertNotEqual(self.cli('recover', ok=False).returncode, 0)
        registry.write_text(text)
        self.cli('recover')
        self.assertEqual(self.cli('status')['safe_mode'], 0)
        registry.write_text(text.replace('0 alpha\n', '0 -\n'))
        self.assertNotEqual(self.cli('recover', ok=False).returncode, 0)
        self.assertEqual(self.cli('status')['safe_mode'], 1)

    def test_adopted_background_child_abnormal_exit_is_quarantined(self):
        self.start('badparent', (self.d / 'helper', 'badchild'))
        self.wait_for(lambda: self.cli('status')['safe_mode'])
        self.empty()
        reason = self.cli('status')['reason']
        self.assertIn('descendant-abnormal-exit', reason)
        self.assertIn('badparent helper', reason)
        self.assertIn('exit=9', reason)
        self.assertEqual((self.d / 'upload/.badparent.rc').read_text().strip(), '0')

    def test_adopted_shell_reporting_cancelled_child_leaves_keeper_ready(self):
        self.start('cancelparent', (self.d / 'helper', 'cancelchild'))
        self.empty()
        self.assertEqual(self.cli('status')['safe_mode'], 0)
        self.start('aftercancel', ('/bin/true',))
        self.empty()

    def test_missing_state_with_existing_registry_requires_manual_recover(self):
        self.start('alpha', ('/bin/true',))
        self.empty()
        self.halt()
        (self.d / 'state/state').unlink()
        self.boot()
        self.assertEqual(self.cli('status')['safe_mode'], 1)
        self.assertNotEqual(self.cli('start', 'deny', '--', '/bin/true', ok=False).returncode, 0)
        self.cli('recover')
        self.assertEqual(self.cli('status')['jobs'], 0)

    def test_literal_args_and_closed_fds_wide_vm(self):
        arg = '$(touch PWN); `id` & | > text'
        self.start('literal', (self.d / 'helper', arg))
        self.empty()
        log = (self.d / 'logs/literal.log').read_text()
        self.assertRegex(log, r'^\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2} ')
        self.assertEqual(log[20:], arg + '\n')
        self.assertFalse((self.d / 'user/literal/PWN').exists())
        result = self.start('limits', (self.d / 'helper', 'limits'), ('--wide-vm',))
        uid = next(j['uid'] for j in result['job'] if j['name'] == 'limits')
        self.empty()
        text = (self.d / 'logs/limits.log').read_text()
        self.assertIn(f'uid={uid} gid={uid} groups=0 np=1 nice=10 fd=0', text)
        self.assertIn(f'as={256*1024*1024}/{256*1024*1024}', text)

    def test_second_daemon_does_not_unlink_socket(self):
        inode = pathlib.Path(self.sock).stat().st_ino
        p = subprocess.run([str(self.bin), 'daemon'], capture_output=True, timeout=2)
        self.assertNotEqual(p.returncode, 0)
        self.assertEqual(pathlib.Path(self.sock).stat().st_ino, inode)
        self.assertEqual(self.cli('status')['safe_mode'], 0)

    def test_malformed_slow_and_nonroot_clients(self):
        self.assertEqual(self.raw(b'x'), errno.EPROTO)
        q = Request(magic=0x4c4b3031, action=1, argc=1, name=b'bad')
        q.argv[0].raw = b'X' * 512
        self.assertEqual(self.raw(bytes(q)), errno.EINVAL)
        q.flags = 0x80000000
        self.assertEqual(self.raw(bytes(q)), errno.EINVAL)
        q = Request(magic=0x4c4b3031, action=3)
        self.assertEqual(self.raw(bytes(q) + b'overlong'), errno.EPROTO)
        with socket.socket(socket.AF_UNIX, socket.SOCK_SEQPACKET) as slow:
            slow.connect(self.sock)
            t = time.monotonic()
            self.assertEqual(self.cli('status')['safe_mode'], 0)
            self.assertLess(time.monotonic() - t, .5)
            time.sleep(.4)
            self.assertEqual(slow.recv(1), b'')
        os.chmod(self.d / 'run', 0o755)
        os.chmod(self.sock, 0o666)
        code = ('import socket; s=socket.socket(socket.AF_UNIX,socket.SOCK_SEQPACKET); '
                's.settimeout(.6); s.connect(' + repr(self.sock) + '); assert s.recv(1)==b""')
        p = subprocess.run(['/usr/bin/python3', '-c', code], capture_output=True,
                           timeout=2, user=62000, group=62000, extra_groups=[])
        self.assertEqual(p.returncode, 0, p.stderr)
        os.chmod(self.sock, 0o600)
        os.chmod(self.d / 'run', 0o700)

    def test_abnormal_exit_quarantines_all_manual_recover(self):
        self.start('innocent')
        self.start('bad', ('/bin/sh', '-c', 'exit 7'))
        self.wait_for(lambda: self.cli('status')['safe_mode'])
        self.empty()
        self.assertEqual((self.d / 'upload/.bad.rc').read_text().strip(), '7')
        self.assertNotEqual(self.cli('start', 'denied', '--', '/bin/true', ok=False).returncode, 0)
        self.cli('recover')
        self.assertEqual(self.cli('status')['jobs'], 0)
        self.start('manual', ('/bin/true',))
        self.empty()

    def test_timeout_and_nonblocking_stop(self):
        self.start('timed', options=('--timeout', '1'))
        self.wait_for(lambda: self.cli('status')['safe_mode'])
        self.empty()
        self.cli('recover')
        self.start('stopped')
        t = time.monotonic()
        self.cli('stop', 'stopped')
        self.assertLess(time.monotonic() - t, .5)
        self.empty()
        self.assertEqual(self.cli('status')['safe_mode'], 0)

    def test_setsided_nondumpable_descendant_after_leader_exit(self):
        self.start('escape', ('/bin/sh', '-c', '"$1" escape; exit 0', 'sh', self.d / 'helper'))
        childfile = self.d / 'user/escape/child.pid'
        self.wait_for(childfile.exists)
        child = int(childfile.read_text())
        time.sleep(1.15)
        state = self.cli('status')
        self.assertEqual(state['jobs'], 1, 'live UID descendant must retain job.name')
        self.assertEqual(state['job'][0]['name'], 'escape')
        self.assertGreaterEqual(state['job'][0]['members'], 1)
        self.cli('stop', 'escape')
        self.empty()
        self.assertFalse(pathlib.Path('/proc', str(child)).exists())

    def test_active_crash_safe_and_auto_latch_same_boot(self):
        child = self.start('startup.sh', options=('--auto',))['pid']
        self.halt(crash=True)
        self.boot()
        self.assertEqual(self.cli('status')['safe_mode'], 1)
        # This Python test is subreaper, so emulate init's reap of the orphan.
        self.wait_for(lambda: os.waitpid(child, os.WNOHANG)[0] == child)
        self.wait_for(lambda: not uid_processes())
        self.cli('recover')
        self.assertEqual(self.cli('status')['jobs'], 0)
        p = self.cli('start', 'startup.sh', '--auto', '--', '/bin/true', ok=False)
        self.assertNotEqual(p.returncode, 0)
        self.assertIn('already', p.stderr.lower())
        self.start('explicit', ('/bin/true',))
        self.empty()

    def test_forget_busy_then_workspace_only_no_symlink_follow(self):
        self.start('forgetme')
        outside = self.d / 'untouched'
        outside.write_text('keep')
        (self.d / 'user/forgetme/link').symlink_to(outside)
        p = self.cli('forget', 'forgetme', ok=False)
        self.assertNotEqual(p.returncode, 0)
        self.assertIn('busy', p.stderr.lower())
        self.empty()
        self.start('other')
        self.cli('forget', 'forgetme')
        self.assertFalse((self.d / 'user/forgetme').exists())
        self.assertFalse((self.d / 'logs/forgetme.log').exists())
        self.assertEqual(outside.read_text(), 'keep')
        for suffix in ('rc', 'pid', 'st'):
            self.assertFalse((self.d / ('upload/.forgetme.' + suffix)).exists())
        self.cli('stop', 'other')
        self.empty()

    def test_total_budget_fixed_and_meminfo_failure_safe(self):
        initial = self.cli('status')['budget_kb']
        self.assertEqual(initial, 47104)
        self.mem(131072, 60000)
        time.sleep(1.15)
        self.assertEqual(self.cli('status')['budget_kb'], initial)
        self.start('victim')
        (self.d / 'meminfo').unlink()
        self.wait_for(lambda: self.cli('status')['safe_mode'])
        self.empty()
        self.assertNotEqual(self.cli('start', 'denied', '--', '/bin/true', ok=False).returncode, 0)

    def test_state_corruption_symlink_write_failure_fail_closed(self):
        self.halt()
        (self.d / 'state/state').write_text('broken\n')
        self.boot()
        self.assertEqual(self.cli('status')['safe_mode'], 1)
        self.cli('recover')
        self.start('victim')
        target = self.d / 'outside-state'
        target.write_text('untouched')
        statefile = self.d / 'state/state'
        statefile.unlink()
        statefile.symlink_to(target)
        self.mem(131072, 100)
        self.wait_for(lambda: self.cli('status')['safe_mode'])
        self.empty()
        self.assertEqual(target.read_text(), 'untouched')
        self.assertNotEqual(self.cli('recover', ok=False).returncode, 0)
        self.assertNotEqual(self.cli('start', 'denied', '--', '/bin/true', ok=False).returncode, 0)
        self.mem(131072, 49152)
        self.assertNotEqual(self.cli('recover', ok=False).returncode, 0)
        self.assertEqual(target.read_text(), 'untouched')
        statefile.unlink()
        self.cli('recover')
        self.assertEqual(self.cli('status')['safe_mode'], 0)
        self.assertTrue(statefile.is_file())

    def test_log_cap_status_latency_and_log_off(self):
        self.start('chatty', (self.d / 'helper', 'flood'))
        for _ in range(5):
            t = time.monotonic()
            self.cli('status')
            self.assertLess(time.monotonic() - t, .5)
            p = self.d / 'logs/chatty.log'
            self.assertLessEqual(p.stat().st_size, 65536)
        self.empty()
        self.assertEqual(self.cli('status')['safe_mode'], 0)
        current = self.d / 'logs/chatty.log'
        previous = self.d / 'logs/chatty.log.1'
        self.assertGreater(current.stat().st_size, 0)
        self.assertLessEqual(current.stat().st_size, 65536)
        self.assertEqual(previous.stat().st_size, 65536)
        self.start('silent', (self.d / 'helper', 'flood'), ('--log-off',))
        self.empty()
        self.assertFalse((self.d / 'logs/silent.log').exists())

    def test_wake_sink_prepares_fifo_and_replaces_previous_log(self):
        import fcntl
        fifo = self.d / 'wake-diagnostics'
        os.mkfifo(fifo, 0o600)
        writer = os.open(fifo, os.O_RDWR)
        try:
            subprocess.run([str(self.bin), 'log', 'prepare-fifo'], stdout=writer,
                           check=True, timeout=3)
            self.assertTrue(fcntl.fcntl(writer, fcntl.F_GETFL) & os.O_NONBLOCK)
            # Without a collector, diagnostics drop under pressure instead of
            # blocking an audio-producing write or receiving SIGPIPE.
            with self.assertRaises(BlockingIOError):
                for _ in range(256):
                    os.write(writer, b'x' * 4096)
        finally:
            os.close(writer)

        current = self.d / 'wake-logs/lx06-wake.log'
        previous = current.with_suffix('.log.1')
        for value in (b'a', b'b', b'c'):
            subprocess.run([str(self.bin), 'log', 'wake'], input=value * 65536,
                           check=True, timeout=3)
        self.assertEqual(current.read_bytes(), b'c' * 65536)
        self.assertEqual(previous.read_bytes(), b'b' * 65536)

    def test_exec_failure_not_running(self):
        p = self.cli('start', 'missing', '--', '/no/such/exec', ok=False)
        self.assertNotEqual(p.returncode, 0)
        self.assertEqual(p.stdout, '')
        self.empty()
        self.assertEqual((self.d / 'upload/.missing.rc').read_text().strip(), '126')

    def test_stable_registered_uids_and_cross_app_denied(self):
        a = self.start('alpha')
        b = self.start('beta')
        auid = next(j['uid'] for j in a['job'] if j['name'] == 'alpha')
        buid = next(j['uid'] for j in b['job'] if j['name'] == 'beta')
        self.assertNotEqual(auid, buid)
        secret = self.d / 'user/alpha/private'
        secret.write_text('private')
        os.chown(secret, auid, auid)
        os.chmod(secret, 0o600)
        self.cli('stop')
        self.empty()
        b2 = self.start('beta')
        self.assertEqual(next(j['uid'] for j in b2['job'] if j['name'] == 'beta'), buid)
        code = 'import pathlib; pathlib.Path(' + repr(str(secret)) + ').read_text()'
        p = subprocess.run(['/usr/bin/python3', '-c', code], user=buid, group=buid,
                           extra_groups=[], capture_output=True, timeout=2)
        self.assertNotEqual(p.returncode, 0)
        self.cli('stop')
        self.empty()
        self.halt()
        self.boot()
        a2 = self.start('alpha')
        self.assertEqual(next(j['uid'] for j in a2['job'] if j['name'] == 'alpha'), auid)
        self.cli('stop')
        self.empty()

    def test_unsafe_ancestor_and_registry_corruption_fail_closed(self):
        self.halt()
        state = self.d / 'state'
        moved = self.d / 'moved-state'
        if moved.exists():
            shutil.rmtree(moved)
        state.rename(moved)
        unsafe = self.d / 'unsafe'
        unsafe.mkdir(exist_ok=True)
        os.chmod(unsafe, 0o777)
        (unsafe / 'state').mkdir(mode=0o700, exist_ok=True)
        # Separate bounded daemon build with managed state under writable ancestor.
        flags = [x for x in self.flags if not x.startswith('-DLK_STATE_DIR=')]
        flags.append('-DLK_STATE_DIR=\"' + str(unsafe / 'state') + '\"')
        self.compile(SOURCE, self.d / 'unsafe-keeper', flags)
        p = subprocess.run([str(self.d / 'unsafe-keeper'), 'daemon'], capture_output=True, timeout=2)
        self.assertNotEqual(p.returncode, 0, 'writable ancestor must be rejected')
        moved.rename(state)
        self.boot()
        self.start('alpha', ('/bin/true',))
        self.empty()
        self.halt()
        registry = self.d / 'state/slots'
        self.assertTrue(registry.exists())
        registry.write_text('bad registry')
        self.boot()
        self.assertEqual(self.cli('status')['safe_mode'], 1)
        self.assertNotEqual(self.cli('start', 'deny', '--', '/bin/true', ok=False).returncode, 0)

    def test_exec_format_failure_never_claims_running(self):
        # execve format error must not be converted into /bin/sh root fallback.
        script = self.d / 'not-an-executable'
        script.write_bytes(b'not ELF and no shebang\n')
        script.chmod(0o755)
        p = self.cli('start', 'badformat', '--', str(script), ok=False)
        self.assertNotEqual(p.returncode, 0)
        self.assertEqual(p.stdout, '')
        self.empty()
        self.assertFalse((self.d / 'upload/.badformat.st').read_text().startswith('running'))

    def test_preexec_death_does_not_fake_successful_exec(self):
        self.halt()
        original = self.bin
        self.compile(SOURCE, self.d / 'kill-before-exec',
                     self.flags + ['-DLK_TEST_KILL_BEFORE_EXEC'])
        self.bin = self.d / 'kill-before-exec'
        try:
            self.boot()
            p = self.cli('start', 'preexec', '--', '/bin/sleep', '1', ok=False)
            self.assertNotEqual(p.returncode, 0, 'EOF alone is not proof that limits+exec succeeded')
            self.empty()
        finally:
            self.halt()
            self.bin = original

    def test_preexec_timeout_cancels_precise_root_launcher(self):
        self.halt()
        original = self.bin
        self.compile(SOURCE, self.d / 'slow-before-exec',
                     self.flags + ['-DLK_TEST_SLOW_BEFORE_EXEC'])
        self.bin = self.d / 'slow-before-exec'
        try:
            self.boot()
            p = self.cli('start', 'slow', '--', '/bin/sleep', '1', ok=False)
            self.assertNotEqual(p.returncode, 0)
            self.wait_for(lambda: self.cli('status')['jobs'] == 0, timeout=.35)
            status = self.cli('status')
            self.assertEqual(status['safe_mode'], 1)
            self.assertIn('exec-handshake-timeout job=slow phase=setup', status['reason'])
            self.assertFalse((self.d / 'upload/.slow.st').read_text().startswith('running'))
        finally:
            self.halt()
            self.bin = original

    def test_preexec_scheduling_delay_does_not_latch_safe_mode(self):
        self.halt()
        original = self.bin
        self.compile(SOURCE, self.d / 'slow-scheduling',
                     self.flags + ['-DLK_TEST_EXEC_SCHEDULING_DELAY'])
        self.bin = self.d / 'slow-scheduling'
        try:
            self.boot()
            self.start('slow-scheduling', ('/bin/sleep', '0.05'))
            self.empty()
            self.assertEqual(self.cli('status')['safe_mode'], 0)

            # A legacy client expires before the extended handshake budget.
            q = Request(magic=0x4c4b3031, action=1, argc=2, name=b'abandoned')
            q.argv[0].value = b'/bin/sleep'
            q.argv[1].value = b'10'
            with self.assertRaises(TimeoutError):
                self.raw(bytes(q), timeout=.1)
            self.empty()
            self.assertEqual(self.cli('status')['safe_mode'], 0)
            self.assertFalse((self.d / 'upload/.abandoned.st').read_text().startswith('running'))
        finally:
            self.halt()
            self.bin = original

    def test_slow_persistence_does_not_drop_an_accepted_start_reply(self):
        self.halt()
        original = self.bin
        self.compile(SOURCE, self.d / 'slow-start-ack',
                     self.flags + ['-DLK_TEST_SLOW_START_ACK'])
        self.bin = self.d / 'slow-start-ack'
        try:
            self.boot()
            q = Request(magic=0x4c4b3031, action=1, argc=2, name=b'slow-ack')
            q.argv[0].value = b'/bin/sleep'
            q.argv[1].value = b'2'
            self.assertEqual(self.raw(bytes(q), timeout=1), 0)
            self.assertEqual(self.cli('status')['safe_mode'], 0)
        finally:
            self.halt()
            self.bin = original

    def test_capacity_counts_stopped_registered_apps_and_forget_releases_uid(self):
        for i in range(32):
            self.start(f'app{i}', ('/bin/true',))
            self.empty()
        self.halt()
        self.boot()
        self.assertEqual(self.cli('status')['safe_mode'], 0)
        self.assertEqual(len((self.d / 'state/slots').read_text().splitlines()), 33)
        p = self.cli('start', 'overflow', '--', '/bin/true', ok=False)
        self.assertNotEqual(p.returncode, 0)
        self.cli('forget', 'app0')
        reply = self.start('overflow', ('/bin/true',))
        self.assertEqual(reply['job'][0]['uid'], 61000)
        self.empty()
        self.assertFalse((self.d / 'user/app0').exists())

    def test_legacy_eight_slot_registry_migrates_without_uid_changes(self):
        self.start('original', ('/bin/true',))
        self.empty()
        self.halt()
        registry = self.d / 'state/slots'
        registry.write_text('\n'.join(registry.read_text().splitlines()[:9])+'\n')
        self.boot()
        self.assertEqual(self.cli('status')['safe_mode'], 0)
        self.assertEqual(len(registry.read_text().splitlines()), 9)
        reply = self.start('original', ('/bin/true',))
        self.assertEqual(reply['job'][0]['uid'], 61000)
        self.empty()

    def test_concurrent_limit_with_larger_registry(self):
        for i in range(10):
            self.start(f'live{i}', ('/bin/sleep', '20'))
        self.assertEqual(self.cli('status')['jobs'], 10)
        p = self.cli('start', 'overflow', '--', '/bin/true', ok=False)
        self.assertNotEqual(p.returncode, 0)
        for i in range(2):
            self.start(f'ext-live{i}', ('/bin/sleep', '20'))
        self.assertEqual(self.cli('status')['jobs'], 12)
        p = self.cli('start', 'ext-overflow', '--', '/bin/true', ok=False)
        self.assertNotEqual(p.returncode, 0)
        self.assertEqual(self.cli('status')['safe_mode'], 0)
        self.cli('stop')
        self.empty()

    def test_forget_large_tree_is_bounded_and_releases_slot_only_after_cleanup(self):
        self.start('large', ('/bin/true',))
        self.empty()
        home = self.d / 'user/large'
        for i in range(400):
            (home / f'f{i}').touch()
        # At most a small batch is removed by each RPC; remain stopped and busy
        # until all entries are gone. Other app STATUS must remain responsive.
        first = self.cli('forget', 'large', ok=False)
        self.assertNotEqual(first.returncode, 0, 'large deletion must yield, not monopolize loop')
        self.assertIn('busy', first.stderr.lower())
        self.cli('status')
        for _ in range(12):
            result = self.cli('forget', 'large', ok=False)
            if result.returncode == 0:
                break
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertFalse(home.exists())

    def test_no_periodic_state_flash_writes(self):
        self.start('resident')
        state = self.d / 'state/state'
        before = state.stat().st_mtime_ns
        time.sleep(1.2)
        self.assertEqual(state.stat().st_mtime_ns, before)
        self.cli('stop')
        self.empty()

    def test_budget_fixtures_arm_static_compile(self):
        fixture = self.d / 'budget.c'
        fixture.write_text('#define main keeper_unused_main\n#include ' + json.dumps(str(SOURCE)) +
                           '\n#undef main\nint main(void){return !(' +
                           'lk_budget_kb(131072,100000)==47104 && '
                           'lk_budget_kb(131072,20000)==3616 && '
                           'lk_budget_kb(32768,16000)==0 && '
                           'lk_budget_kb(262144,60000)==27232);}\n')
        self.compile(fixture, self.d / 'budget', self.flags)
        subprocess.run([str(self.d / 'budget')], check=True, timeout=2)
        compiler = '/usr/local/bin/arm-linux-gnueabihf-gcc'
        self.assertTrue(pathlib.Path(compiler).exists())
        self.compile(SOURCE, self.d / 'keeper-arm', ['-static'], compiler)
        p = subprocess.run(['/usr/bin/file', str(self.d / 'keeper-arm')], text=True,
                           capture_output=True, check=True, timeout=2)
        self.assertIn('ARM', p.stdout)
        self.assertIn('statically linked', p.stdout)
        print(p.stdout.strip())


if __name__ == '__main__':
    unittest.main(verbosity=2)

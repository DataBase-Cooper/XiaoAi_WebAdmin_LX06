#!/usr/bin/env python3
"""Proposed KWS3 contract integration REDs; Linux only, offline and isolated.

Run inside a private mount+network namespace with LX06_TEST_SCRATCH on tmpfs.
Wire proposal: AF_UNIX datagram <name>.k3, little-endian <4s16sQII>
(magic b'KWS3', nonzero 128-bit producer generation, uint64 sequence,
rate=16000, payload bytes=320), followed by 160 S16LE samples. Generation
is stable within one tap process and changes across tap process births. Sequence
increases by exactly one without wrap; no restart, loss, malformed packet or
EOF may bridge detector state. Only KWS opts in via --kws-framed; LXA1 and
all other readers retain their original interface and bytes. This is a proposed
interface, not a claim about the present firmware or acoustic capture time.
"""
import hashlib
import os
from pathlib import Path
import select
import signal
import socket
import struct
import subprocess
import sys
import tempfile
import time
import unittest

ROOT = Path(__file__).resolve().parents[1]
HOOK = ROOT / 'hooks/xiaoai'
DETECTOR = ROOT / 'hooks/wakeword/wakeword_template.c'
WATCHER = ROOT / 'hooks/wakeword/watch-ww.sh'
HEADER = struct.Struct('<4s16sQII')
GEN_A, GEN_B = b'A' * 16, b'B' * 16


def wait_for(predicate, timeout=5, message='timed out'):
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        value = predicate()
        if value:
            return value
        time.sleep(.01)
    raise AssertionError(message)


def packet(gen, seq, value, rate=16000):
    return HEADER.pack(b'KWS3', gen, seq, rate, 320) + struct.pack('<160h', *([value] * 160))


class KwsContract(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        scratch = Path(os.environ['LX06_TEST_SCRATCH']).resolve()
        fs = subprocess.check_output(['stat', '-f', '-c', '%T', str(scratch)], text=True).strip()
        if fs != 'tmpfs':
            raise RuntimeError('LX06_TEST_SCRATCH must be on private tmpfs, got ' + fs)
        cls.tmp = tempfile.TemporaryDirectory(prefix='k3-', dir=scratch)
        cls.root = Path(cls.tmp.name)
        cls.mic = cls.root / 'mic'
        cls.mic.mkdir()
        source = (HOOK / 'processed-mic-read.c').read_text()
        if source.count('/tmp/lx06-mic') != 3:
            raise RuntimeError('reader relocation literals changed: audit fixture')
        (cls.root / 'reader.c').write_text(source.replace('/tmp/lx06-mic', str(cls.mic)))
        cls.reader = cls.root / 'reader'
        fixture_producer = '-DKWS_PRODUCER_EXE="' + str(Path(sys.executable).resolve()) + '"'
        if os.environ.get('KWS_TEST_ARM'):
            arm = cls.root / 'reader-arm'
            subprocess.run(['arm-linux-gnueabihf-gcc', '-D_TIME_BITS=32', '-D_FILE_OFFSET_BITS=32', '-static', '-O2', fixture_producer, '-I' + str(HOOK), str(cls.root / 'reader.c'), '-o', str(arm)], check=True, capture_output=True)
            cls.reader.write_text('#!/bin/sh\nexec qemu-arm "' + str(arm) + '" "$@"\n')
            cls.reader.chmod(0o755)
        else:
            cls.cc('-O2', fixture_producer, '-I' + str(HOOK), cls.root / 'reader.c', '-o', cls.reader)
        cls.supervisor = cls.root / 'supervisor'
        if os.environ.get('KWS_SUPERVISOR_ARM'):
            arm = cls.root / 'supervisor-arm'
            subprocess.run(['arm-linux-gnueabihf-gcc', '-D_TIME_BITS=32', '-D_FILE_OFFSET_BITS=32', '-static', '-O2', str(ROOT / 'hooks/wakeword/kws-supervisor.c'), '-o', str(arm)], check=True, capture_output=True)
            cls.supervisor.write_text('#!/bin/sh\nexec qemu-arm "' + str(arm) + '" "$@"\n')
            cls.supervisor.chmod(0o755)
        else:
            cls.cc('-O2', ROOT / 'hooks/wakeword/kws-supervisor.c', '-o', cls.supervisor)
        # Real detector's production read_block, with only CLI/model scaffolding
        # replaced. Each block/EOF is logged with process identity, atomically.
        wrapper = cls.root / 'detector.c'
        wrapper.write_text('''#include <unistd.h>
static ssize_t fixture_read(int,void *,size_t);
#define read fixture_read
#define WW_MFCC 3
#define main unused_detector_main
#include "''' + str(DETECTOR) + '''"
#undef main
#undef read
#include <fcntl.h>
static void trace(const char *tag,int a,int b){char s[128];int n=snprintf(s,sizeof(s),"%s %d %d %d\\n",tag,(int)getpid(),a,b);int f=open(getenv("TRACE"),O_WRONLY|O_CREAT|O_APPEND,0600);if(f<0||write(f,s,n)!=n)_exit(90);close(f);}
static ssize_t fixture_read(int fd,void *p,size_t n){ssize_t r=read(fd,p,n);if(fd==0 && r>0)trace("read",(int)r,0);return r;}
int main(int argc,char **argv){if(argc<2)return 2;if(!strcmp(argv[1],"info")){puts("FEATURE fixture model_version=1 dimension=1");return 0;}if(!strcmp(argv[1],"check"))return 0;if(strcmp(argv[1],"detect"))return 2;trace("start",0,0);int16_t pcm[BLOCK_SAMPLES];for(;;){int r=read_block(pcm);if(r!=1){trace("eof",r,0);return 3;}trace("block",pcm[0],pcm[319]);}}
''')
        cls.detector = cls.root / 'detector'
        cls.cc('-O2', wrapper, '-lm', '-o', cls.detector)
        (cls.root / 'stock.c').write_text('#include <string.h>\nint xaudio_wrapper_dnn(void*c,const void*i,int n,void*o,int*l){(void)c;memcpy(o,i,n);*l=n;return 0;}\n')
        (cls.root / 'native.c').write_text('void lx06_native_poll(void){}\nvoid lx06_native_audio(const void*p,unsigned n){(void)p;(void)n;}\n')
        (cls.root / 'driver.c').write_text('''#include <stdint.h>
extern int xaudio_wrapper_dnn(void*,const void*,int,void*,int*);
int main(void){int16_t in[320]={0},out[320];int len;for(int i=0;i<2;i++){in[0]=i+1;if(xaudio_wrapper_dnn(0,in,640,out,&len)||len!=640)return 2;}return 0;}
''')
        cls.cc('-shared', '-fPIC', cls.root / 'stock.c', '-o', cls.root / 'stock.so')
        cls.cc('-shared', '-fPIC', '-O2', '-DTAPDIR="' + str(cls.mic) + '"', HOOK / 'processed-mic-tap.c', cls.root / 'native.c', '-ldl', '-o', cls.root / 'tap.so')
        cls.cc(cls.root / 'driver.c', cls.root / 'stock.so', '-o', cls.root / 'driver')
        (cls.root / 'entropy.c').write_text('#include <errno.h>\nlong syscall(long n,...){(void)n;errno=EAGAIN;return -1;}\n')
        cls.cc('-shared', '-fPIC', cls.root / 'entropy.c', '-o', cls.root / 'entropy.so')

    @classmethod
    def cc(cls, *args):
        subprocess.run(['gcc', *map(str, args)], check=True, capture_output=True)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_real_tap_restart_changes_generation_with_same_initial_sequence(self):
        s = socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM)
        legacy = socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM)
        timed = socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM)
        try:
            s.bind(str(self.mic / 'kws.k3'))
            legacy.bind(str(self.mic / 'baseline.sock'))
            timed.bind(str(self.mic / 'kws.kt1'));timed.settimeout(.5)
            s.settimeout(.5); legacy.settimeout(.5)
            generations = []
            for _ in range(2):
                proc = subprocess.run([str(self.root / 'driver')], env={**os.environ, 'LD_PRELOAD': str(self.root / 'tap.so')}, capture_output=True, timeout=4)
                self.assertEqual(proc.returncode, 0, proc.stderr)
                old = [legacy.recv(4096) for _ in range(2)]
                for index, raw in enumerate(old):
                    self.assertEqual(struct.unpack('<IIII', raw[:16]), (0x3141584c, index, 16000, 320))
                    self.assertEqual(raw[16:], struct.pack('<h', index+1) + bytes(318))
                try: frames = [s.recv(4096) for _ in range(2)]
                except socket.timeout: self.fail('production tap does not publish opt-in KWS3 datagrams')
                h = [HEADER.unpack_from(frame) for frame in frames]
                self.assertEqual([x[0] for x in h], [b'KWS3'] * 2)
                self.assertNotEqual(h[0][1], bytes(16))
                self.assertEqual(h[0][1], h[1][1])
                self.assertEqual(h[1][2], h[0][2] + 1)
                for raw, fields, value in zip(frames, h, (1, 2)):
                    self.assertEqual(fields[3:], (16000, 320))
                    self.assertEqual(raw[HEADER.size:], struct.pack('<h', value) + bytes(318))
                generations.append((h[0][1], h[0][2]))
                # The paired subscriber joins on the first rescan. Its second
                # frame is timestamped at DNN completion, before our read.
                finished=time.monotonic_ns()//1000000
                time.sleep(.095)
                packet=timed.recv(4096)
                self.assertEqual(packet[:-8],b'KWT1'+frames[1][4:])
                stamp=struct.unpack('<Q',packet[-8:])[0]
                self.assertLessEqual(stamp,finished)
                self.assertGreaterEqual(time.monotonic_ns()//1000000-stamp,90)
            self.assertEqual(generations[0][1], generations[1][1], 'fixture requires same initial sequence')
            self.assertNotEqual(generations[0][0], generations[1][0], 'restarted producer reused its generation')
        finally:
            s.close(); legacy.close();timed.close()
            for p in (self.mic / 'kws.k3', self.mic / 'baseline.sock', self.mic/'kws.kt1'):
                p.unlink(missing_ok=True)

    def reader_fault(self, kind):
        proc = subprocess.Popen([str(self.reader), '--name', 'kws', '--kws-framed'], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        sender = socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM)
        path = self.mic / 'kws.k3'
        try:
            end = time.monotonic() + 3
            while time.monotonic() < end and not path.exists() and proc.poll() is None:
                time.sleep(.01)
            self.assertTrue(path.exists(), 'production reader lacks the proposed --kws-framed interface')
            sender.sendto(packet(GEN_A, 7, 111), str(path))
            ready, _, _ = select.select([proc.stdout], [], [], 2)
            self.assertTrue(ready, 'valid KWS3 frame did not reach reader output')
            self.assertEqual(os.read(proc.stdout.fileno(), 320), struct.pack('<160h', *([111] * 160)))
            if kind == 'restart': bad = packet(GEN_B, 8, 222)
            elif kind == 'gap': bad = packet(GEN_A, 9, 222)
            else: bad = packet(GEN_A, 8, 222, rate=8000)
            sender.sendto(bad, str(path))
            try: out, err = proc.communicate(timeout=3)
            except subprocess.TimeoutExpired: self.fail(kind + ': reader neither closed detector input nor exited')
            self.assertNotEqual(proc.returncode, 0, kind + ': discontinuity must be reported as failure')
            self.assertEqual(out, b'', kind + ': invalid/post-fault PCM escaped')
        finally:
            sender.close()
            if proc.poll() is None: proc.kill()
            proc.communicate(timeout=3)

    def test_reader_same_sequence_restart(self): self.reader_fault('restart')
    def test_reader_gap(self): self.reader_fault('gap')
    def test_reader_malformed_packet(self): self.reader_fault('malformed')

    def test_k3_entries_cannot_starve_legacy(self):
        legacy = socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM)
        paths = [self.mic / (str(i) + '.k3') for i in range(8)]
        try:
            for p in paths: p.touch()
            source = self.root / 'phased.c'
            source.write_text('''#include <stdio.h>\n#include <stdint.h>\nextern int xaudio_wrapper_dnn(void*,const void*,int,void*,int*);\nint main(void){int16_t a[320]={0},b[320]; int n; xaudio_wrapper_dnn(0,a,640,b,&n); puts("ready"); fflush(stdout); if(getchar()==EOF)return 3; for(int i=0;i<32;i++)xaudio_wrapper_dnn(0,a,640,b,&n); return 0;}\n''')
            self.cc(source, self.root / 'stock.so', '-o', self.root / 'phased')
            proc = subprocess.Popen([str(self.root / 'phased')], env={**os.environ, 'LD_PRELOAD': str(self.root / 'tap.so')}, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            self.assertEqual(proc.stdout.readline(), b'ready\n')
            legacy.bind(str(self.mic / 'baseline.sock')); legacy.settimeout(.5)
            _, err = proc.communicate(b'x', timeout=4)
            self.assertEqual(proc.returncode, 0, err)
            try: frame = legacy.recv(4096)
            except socket.timeout: self.fail('KWS entries starved legacy subscriber')
            self.assertEqual(struct.unpack_from('<I', frame)[0], 0x3141584c)
        finally:
            legacy.close()
            for p in paths + [self.mic / 'baseline.sock']: p.unlink(missing_ok=True)

    def test_no_entropy_without_kws_subscriber(self):
        source = self.root / 'entropy-forbidden.c'
        source.write_text('#include <unistd.h>\nlong syscall(long n,...){(void)n;_exit(99);}\n')
        self.cc('-shared', '-fPIC', source, '-o', self.root / 'entropy-forbidden.so')
        legacy = socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM)
        try:
            legacy.bind(str(self.mic / 'baseline.sock')); legacy.settimeout(.5)
            env = {**os.environ, 'LD_PRELOAD': str(self.root / 'entropy-forbidden.so') + ':' + str(self.root / 'tap.so')}
            proc = subprocess.run([str(self.root / 'driver')], env=env, capture_output=True, timeout=4)
            self.assertEqual(proc.returncode, 0, 'unexpected entropy syscall without KWS subscriber')
            self.assertEqual(len(legacy.recv(4096)), 336)
        finally:
            legacy.close(); (self.mic / 'baseline.sock').unlink(missing_ok=True)

    def test_transient_entropy_failure_recovers(self):
        source = self.root / 'entropy-once.c'
        source.write_text('''#include <errno.h>\n#include <stdarg.h>\n#include <string.h>\n#include <stddef.h>\nlong syscall(long n,...){static int calls; va_list a; va_start(a,n); void *p=va_arg(a,void*); size_t len=va_arg(a,size_t); va_end(a); if(!calls++){errno=EAGAIN;return -1;} memset(p,0x42,len);return len;}\n''')
        self.cc('-shared', '-fPIC', source, '-o', self.root / 'entropy-once.so')
        k3 = socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM)
        try:
            k3.bind(str(self.mic / 'kws.k3')); k3.settimeout(.5)
            env = {**os.environ, 'LD_PRELOAD': str(self.root / 'entropy-once.so') + ':' + str(self.root / 'tap.so')}
            proc = subprocess.run([str(self.root / 'driver')], env=env, capture_output=True, timeout=4)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            try: frame = k3.recv(4096)
            except socket.timeout: self.fail('KWS did not recover from transient entropy failure')
            self.assertEqual(HEADER.unpack_from(frame)[:3], (b'KWS3', b'B'*16, 0))
        finally:
            k3.close(); (self.mic / 'kws.k3').unlink(missing_ok=True)

    def test_entropy_failure_suppresses_kws_but_not_legacy(self):
        k3 = socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM)
        legacy = socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM)
        try:
            k3.bind(str(self.mic / 'kws.k3')); k3.settimeout(.3)
            legacy.bind(str(self.mic / 'baseline.sock')); legacy.settimeout(.3)
            env = {**os.environ, 'LD_PRELOAD': str(self.root / 'entropy.so') + ':' + str(self.root / 'tap.so')}
            proc = subprocess.run([str(self.root / 'driver')], env=env, capture_output=True, timeout=4)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertEqual(len(legacy.recv(4096)), 336)
            self.assertEqual(len(legacy.recv(4096)), 336)
            with self.assertRaises(socket.timeout): k3.recv(4096)
        finally:
            k3.close(); legacy.close()
            for p in (self.mic / 'kws.k3', self.mic / 'baseline.sock'): p.unlink(missing_ok=True)

    def test_reader_rejects_malformed_variants_and_sequence_wrap(self):
        valid = packet(GEN_A, 8, 222)
        cases = [b'', valid[:-1], valid + b'x', b'BAD!' + valid[4:],
                 packet(bytes(16), 8, 222), valid[:32] + struct.pack('<I', 318) + valid[36:],
                 packet(GEN_A, 7, 222)]
        for bad in cases:
            with self.subTest(size=len(bad), header=bad[:36]):
                proc = subprocess.Popen([str(self.reader), '--name', 'kws', '--kws-framed'], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
                sender = socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM)
                path = self.mic / 'kws.k3'
                try:
                    wait_for(path.exists)
                    sender.sendto(packet(GEN_A, 7, 111), str(path))
                    self.assertTrue(select.select([proc.stdout], [], [], 2)[0])
                    self.assertEqual(len(os.read(proc.stdout.fileno(), 320)), 320)
                    sender.sendto(bad, str(path))
                    out, _ = proc.communicate(timeout=3)
                    self.assertNotEqual(proc.returncode, 0); self.assertEqual(out, b'')
                finally:
                    sender.close()
                    if proc.poll() is None: proc.kill()
                    proc.communicate(timeout=3)
        proc = subprocess.Popen([str(self.reader), '--name', 'kws', '--kws-framed'], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        sender = socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM)
        try:
            wait_for(path.exists)
            sender.sendto(packet(GEN_A, 2**64-1, 111), str(path))
            self.assertTrue(select.select([proc.stdout], [], [], 2)[0]); self.assertEqual(len(os.read(proc.stdout.fileno(), 320)), 320)
            sender.sendto(packet(GEN_A, 0, 222), str(path))
            out, _ = proc.communicate(timeout=3)
            self.assertNotEqual(proc.returncode, 0); self.assertEqual(out, b'')
        finally:
            sender.close()
            if proc.poll() is None: proc.kill()
            proc.communicate(timeout=3)

    def run_watcher(self, fault):
        # All literal substitutions are path relocation, not logic changes.
        with tempfile.TemporaryDirectory(prefix='w-', dir=self.root) as d:
            d = Path(d); data = d / 'data'; (data / 'models').mkdir(parents=True)
            content = b'fixture model'; (data / 'models/小智小智.lwt').write_bytes(content)
            digest = hashlib.sha256(content).hexdigest()
            (data / 'wakeword.conf').write_text('word=小智小智|enabled=1|feature=fixture:1|model_sha256=' + digest + '\n')
            trace = d / 'trace'; args = d / 'reader-args'
            shim = d / 'reader-shim'
            shim.write_text('#!/bin/sh\nprintf "%s\\n" "$*" >> "$READER_ARGS"\nexec "' + str(self.reader) + '" "$@"\n')
            shim.chmod(0o755)
            text = WATCHER.read_text().replace('/usr/lib/lx06/wakeword/wakeword_template', str(self.detector)).replace('/usr/lib/lx06/wakeword/kws-supervisor', str(self.supervisor)).replace('/usr/lib/lx06/xiaoai/processed-mic-read', str(shim)).replace('/data/wakeword', str(data)).replace('/tmp/', str(d) + '/')
            if fault == 'feature_unavailable':
                marker = 'work=' + str(d) + '/ww-watch-$$\n'
                self.assertEqual(text.count(marker), 1)
                text = text.replace(marker, 'feature_id=\n' + marker)
            if fault == 'work_collision':
                marker = 'work=' + str(d) + '/ww-watch-$$\n'
                self.assertEqual(text.count(marker), 1)
                text = text.replace(marker, marker + 'mkdir "$work"; printf sentinel > "$work/sentinel"\n')
            if fault == 'preexec_fifo_stall':
                # Stall the real background shell before its events redirection
                # and supervisor exec, without spawning an extra sleep child.
                os.mkfifo(d / 'gate')
                line = next(x for x in text.splitlines(True) if 'GLIBC_TUNABLES=' in x)
                self.assertTrue(line.endswith(' &\n'))
                text = text.replace(line, '    ( : > "' + str(d / 'gate-entered') + '"; IFS= read -r ignored < "' + str(d / 'gate') + '"; ' + line.strip()[:-1] + ' ) 8>&- &\n')
            if fault == 'startup_delay':
                # Delay asynchronous shell before its events FIFO open.
                line = next(x for x in text.splitlines(True) if 'GLIBC_TUNABLES=' in x)
                self.assertTrue(line.endswith(' &\n'))
                text = text.replace(line, '    ( sleep 1; ' + line.strip()[:-1] + ' ) 8>&- &\n')
            if fault in ('no_startup_marker', 'recover_no_marker'):
                marker = "printf 'KWS_READY\\n';"
                self.assertEqual(text.count(marker), 1)
                stall = 'sleep 30; ' if fault == 'no_startup_marker' else 'if [ ! -e "' + str(d / 'stalled-once') + '" ]; then : > "' + str(d / 'stalled-once') + '"; sleep 30; fi; '
                text = text.replace(marker, stall + marker)
            if fault == 'before_pid_signal':
                marker = '    supervisor_pid=$!\n'
                self.assertEqual(text.count(marker), 1)
                text = text.replace(marker, '    kill -TERM $$\n' + marker)
            if fault == 'startup_signal':
                # Deliver TERM after recording the asynchronous job but before
                # the watcher opens the events FIFO for reading.
                marker = '    supervisor_pid=$!\n'
                self.assertEqual(text.count(marker), 1)
                text = text.replace(marker, marker + '    kill -TERM $$\n')
            script = d / 'watch.sh'; script.write_text(text)
            proc = subprocess.Popen(['sh', str(script)], env={**os.environ, 'TRACE': str(trace), 'READER_ARGS': str(args), 'LC_ALL': 'C'}, start_new_session=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
            sender = socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM)
            def lines(): return trace.read_text().splitlines() if trace.exists() else []
            def socket_ready():
                probe = socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM)
                try:
                    probe.connect(str(self.mic / 'kws.k3'))
                    return True
                except (FileNotFoundError, ConnectionRefusedError):
                    return False
                finally:
                    probe.close()
            def pipeline_children():
                parent = int(Path(f'/proc/{old}/stat').read_text().split(') ')[1].split()[1])
                self.assertNotEqual(parent, proc.pid, 'watcher must delegate child ownership to supervisor')
                self.assertEqual(int(Path(f'/proc/{parent}/stat').read_text().split(') ')[1].split()[1]), proc.pid)
                children = [int(x) for x in subprocess.check_output(['pgrep', '-P', str(parent)], text=True).split()]
                self.assertEqual(len(children), 2)
                self.assertIn(old, children)
                return children
            try:
                if fault == 'feature_unavailable':
                    proc.communicate(timeout=3)
                    self.assertEqual(proc.returncode, 2)
                    self.assertFalse(list(d.glob('ww-watch-*')), 'failed feature check leaked work directory')
                    return
                if fault == 'work_collision':
                    try: proc.communicate(timeout=3)
                    except subprocess.TimeoutExpired: self.fail('watcher reused a pre-existing work directory')
                    self.assertNotEqual(proc.returncode, 0)
                    self.assertEqual((d / ('ww-watch-' + str(proc.pid)) / 'sentinel').read_text(), 'sentinel')
                    return
                if fault == 'preexec_fifo_stall':
                    wait_for(lambda: (d / 'gate-entered').exists(), timeout=3, message='pre-exec shell gate was not reached')
                    self.assertFalse(args.exists(), 'reader must not have started before gate')
                    os.kill(proc.pid, signal.SIGTERM)
                    try:
                        proc.communicate(timeout=5)
                    except subprocess.TimeoutExpired:
                        self.fail('watcher TERM blocked while pre-exec shell is opening FIFO')
                    self.assertFalse(list(d.glob('ww-watch-*')), 'pre-exec stall leaked work directory')
                    # Fixture namespace teardown is containment, not cleanup proof.
                    for entry in Path('/proc').iterdir():
                        if not entry.name.isdigit(): continue
                        try:
                            stat = (entry / 'stat').read_text().split(') ')[1].split()
                            self.assertFalse(int(stat[2]) == proc.pid and stat[0] != 'Z', 'pre-exec shell survived watcher')
                        except (FileNotFoundError, ProcessLookupError): pass
                    return
                if fault == 'recover_no_marker':
                    wait_for(lambda: (d / 'stalled-once').exists(), timeout=3, message='startup stall was not injected')
                    wait_for(lambda: any(x.startswith('start ') for x in lines()), timeout=8, message='watcher did not recover from missing startup marker')
                    return
                if fault == 'no_startup_marker':
                    time.sleep(.5)
                    self.assertIsNone(proc.poll(), 'watcher exited before injected startup stall')
                    os.kill(proc.pid, signal.SIGTERM)
                    try: proc.communicate(timeout=5)
                    except subprocess.TimeoutExpired: self.fail('watcher shutdown blocked before startup marker')
                    self.assertFalse(list(d.glob('ww-watch-*')), 'stalled startup leaked work directory')
                    return
                if fault in ('startup_signal', 'before_pid_signal'):
                    try:
                        proc.communicate(timeout=3)
                    except subprocess.TimeoutExpired:
                        self.fail('watcher deadlocked during startup shutdown')
                    self.assertEqual(proc.returncode, 0)
                    def group_empty():
                        for entry in Path('/proc').iterdir():
                            if not entry.name.isdigit(): continue
                            try:
                                stat = (entry / 'stat').read_text().split(') ')[1].split()
                                if int(stat[2]) == proc.pid and stat[0] != 'Z': return False
                            except (FileNotFoundError, ProcessLookupError): pass
                        return True
                    wait_for(group_empty, timeout=2, message='watcher left an orphan process')
                    self.assertFalse(list(d.glob('ww-watch-*')), 'watcher work directory leaked')
                    return
                wait_for(lambda: args.exists() and args.read_text(), message='production watcher did not start its reader')
                self.assertIn('--kws-framed', args.read_text().split(), 'production watcher has not opted KWS into the proposed framed reader')
                sock = self.mic / 'kws.k3'
                wait_for(socket_ready, message='framed reader did not bind kws.k3')
                wait_for(lambda: any(x.startswith('start ') for x in lines()), message='detector did not start')
                if fault == 'startup_delay': return
                sender.sendto(packet(GEN_A, 10, 111), str(sock))
                sender.sendto(packet(GEN_A, 11, 112), str(sock))
                wait_for(lambda: any(x.endswith(' 111 112') and x.startswith('block ') for x in lines()), message='valid framed control never reached real detector read_block')
                old = int(next(x.split()[1] for x in lines() if x.startswith('start ')))
                if fault == 'slow_quiet':
                    # Quiet PCM is still real traffic; gaps stay below the reader's
                    # existing three-second no-frame transport timeout.
                    for seq in range(12, 16):
                        time.sleep(.9)
                        sender.sendto(packet(GEN_A, seq, 0), str(sock))
                    self.assertTrue(Path(f'/proc/{old}').exists(), 'quiet audio restarted detector')
                    time.sleep(1)
                    sender.sendto(packet(GEN_A, 16, 113), str(sock))
                    time.sleep(1)
                    sender.sendto(packet(GEN_A, 17, 114), str(sock))
                    wait_for(lambda: f'block {old} 113 114' in lines(), message='slow contiguous audio lost or detector replaced')
                    self.assertEqual(sum(x.startswith('start ') for x in lines()), 1)
                    return
                if fault in ('kill_supervisor', 'stop_supervisor'):
                    children = pipeline_children()
                    parent = int(Path(f'/proc/{old}/stat').read_text().split(') ')[1].split()[1])
                    os.kill(parent, signal.SIGKILL if fault == 'kill_supervisor' else signal.SIGSTOP)
                    def old_pipeline_stopped():
                        for pid in children:
                            try:
                                state = Path(f'/proc/{pid}/stat').read_text().split(') ')[1].split()[0]
                                if state != 'Z': return False
                            except FileNotFoundError: pass
                        return True
                    wait_for(old_pipeline_stopped, timeout=2, message=f'{fault}: old pipeline remained alive after supervisor failure')
                    wait_for(lambda: any(x.startswith('start ') and int(x.split()[1]) != old for x in lines()), timeout=7, message=f'{fault}: supervisor fault did not trigger bounded recovery')
                    for pid in children:
                        self.assertFalse(Path(f'/proc/{pid}').exists(), f'{fault}: old pipeline child {pid} still exists')
                    return
                if fault in ('stop_detector', 'stop_reader'):
                    children = pipeline_children()
                    target = old if fault == 'stop_detector' else next(p for p in children if p != old)
                    os.kill(target, signal.SIGSTOP)
                    wait_for(lambda: Path(f'/proc/{target}/status').read_text().split('State:')[1].lstrip().startswith('T'))
                    wait_for(lambda: any(x.startswith('start ') and int(x.split()[1]) != old for x in lines()), timeout=5, message=f'{fault}: stopped child did not trigger bounded recovery')
                    self.assertFalse(Path(f'/proc/{target}').exists(), 'stopped child not reaped')
                    return
                if fault == 'stop_cleanup':
                    # A stopped detector retains the events FIFO and cannot handle TERM.
                    # Watcher shutdown must escalate and reap both direct children.
                    children = pipeline_children()
                    os.kill(old, signal.SIGSTOP)
                    wait_for(lambda: Path(f'/proc/{old}/status').read_text().split('State:')[1].lstrip().startswith('T'))
                    started = time.monotonic()
                    os.kill(proc.pid, signal.SIGTERM)
                    try:
                        proc.communicate(timeout=5)
                    except subprocess.TimeoutExpired:
                        self.fail('watcher shutdown blocked on SIGSTOP child')
                    self.assertLess(time.monotonic() - started, 5)
                    for pid in children:
                        self.assertFalse(Path(f'/proc/{pid}').exists(), f'child {pid} not reaped')
                    return
                # Half a detector block is pending when the fault is introduced.
                before = len(lines())
                sender.sendto(packet(GEN_A, 12, 113), str(sock))
                wait_for(lambda: f'read {old} 320 0' in lines()[before:], message='detector never consumed pending half-block')
                if fault == 'restart': sender.sendto(packet(GEN_B, 13, 222), str(sock))
                elif fault == 'gap': sender.sendto(packet(GEN_A, 14, 222), str(sock))
                elif fault == 'malformed': sender.sendto(packet(GEN_A, 13, 222, rate=8000), str(sock))
                elif fault == 'eof':
                    # Kill only the fixture reader: AF_UNIX datagrams have no EOF.
                    children = [str(p) for p in pipeline_children()]
                    expected = os.fsencode(self.root / 'reader-arm' if os.environ.get('KWS_TEST_ARM') else self.reader)
                    def is_reader(pid):
                        args = Path('/proc/' + pid + '/cmdline').read_bytes().split(b'\0')
                        return (len(args) >= 2 and os.path.basename(args[0]) == b'qemu-arm' and args[1] == expected) if os.environ.get('KWS_TEST_ARM') else args[0] == expected
                    readers = [int(p) for p in children if is_reader(p)]
                    self.assertEqual(len(readers), 1, 'could not identify exact watcher reader')
                    os.kill(readers[0], signal.SIGTERM)
                else: self.fail('unknown fault')
                wait_for(lambda: any(x.startswith('eof ' + str(old) + ' ') for x in lines()), timeout=6, message=f'{fault}: old detector did not observe EOF')
                def replacement():
                    return next((int(x.split()[1]) for x in lines() if x.startswith('start ') and int(x.split()[1]) != old), None)
                new = wait_for(replacement, timeout=8, message=f'{fault}: watcher did not replace detector')
                wait_for(socket_ready, timeout=5, message='replacement framed reader missing')
                # No new producer frames were sent before observing replacement.
                self.assertFalse(any(x.startswith('block ' + str(old) + ' ') and x.endswith(' 113 222') for x in lines()), 'fault bridged old detector window')
                sender.sendto(packet(GEN_B, 0, 333), str(sock)); sender.sendto(packet(GEN_B, 1, 334), str(sock))
                wait_for(lambda: any(x == f'block {new} 333 334' for x in lines()), message='replacement did not consume fresh contiguous frames')
                self.assertFalse(any(x.startswith('block ' + str(old) + ' ') and (' 222' in x or ' 333' in x or ' 334' in x) for x in lines()))
            finally:
                sender.close()
                if proc.poll() is None: os.killpg(proc.pid, signal.SIGTERM)
                elif fault in ('startup_signal', 'before_pid_signal'):
                    try: os.killpg(proc.pid, signal.SIGKILL)
                    except ProcessLookupError: pass
                try: proc.communicate(timeout=5)
                except subprocess.TimeoutExpired: os.killpg(proc.pid, signal.SIGKILL); proc.communicate(timeout=5)

    def test_watcher_killed_supervisor_recovers_without_orphans(self): self.run_watcher('kill_supervisor')
    def test_watcher_stopped_supervisor_recovers_without_orphans(self): self.run_watcher('stop_supervisor')
    def test_watcher_preexec_fifo_stall_term_reaps_shell(self): self.run_watcher('preexec_fifo_stall')
    def test_watcher_stalled_pre_marker_shutdown_is_bounded(self): self.run_watcher('no_startup_marker')
    def test_watcher_missing_marker_recovers(self): self.run_watcher('recover_no_marker')
    def test_missing_feature_does_not_leak_work_directory(self): self.run_watcher('feature_unavailable')
    def test_watcher_rejects_work_directory_collision(self): self.run_watcher('work_collision')
    def test_watcher_signal_before_pid_recorded(self): self.run_watcher('before_pid_signal')
    def test_watcher_delayed_fifo_open(self): self.run_watcher('startup_delay')
    def test_watcher_startup_signal_does_not_deadlock(self): self.run_watcher('startup_signal')
    def test_watcher_same_sequence_restart(self): self.run_watcher('restart')
    def test_watcher_gap(self): self.run_watcher('gap')
    def test_watcher_malformed_packet(self): self.run_watcher('malformed')
    def test_watcher_reader_eof(self): self.run_watcher('eof')
    def test_watcher_shutdown_reaps_stopped_child(self): self.run_watcher('stop_cleanup')
    def test_watcher_stopped_detector_recovers(self): self.run_watcher('stop_detector')
    def test_watcher_stopped_reader_recovers(self): self.run_watcher('stop_reader')
    def test_watcher_quiet_and_slow_contiguous_audio(self): self.run_watcher('slow_quiet')


if __name__ == '__main__': unittest.main(verbosity=2)

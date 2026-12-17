#!/usr/bin/env python3
"""Offline continuity regressions at the production datagram-to-PCM boundary.

The original three LXA1 safety assertions failed: legacy output really stitches
across gaps, resets and rejected frames. KWS3 opts in to fail-closed continuity;
these tests apply the corresponding assertions there without changing legacy
behavior. KWS3 generation/sequence is not acoustic or session provenance.
Linux/WSL only: LX06_TEST_SCRATCH must name a private writable directory.
The fixture sets a local socket directory and trusted sender executable;
an abstract-socket bind/connect shim keeps it isolated from live device paths.
"""
import os
from pathlib import Path
import select
import socket
import struct
import subprocess
import sys
import tempfile
import time
import unittest

SOURCE = Path(__file__).resolve().parents[1] / 'hooks/xiaoai/processed-mic-read.c'
MAGIC = 0x3141584c

class CaptureProvenance(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory(prefix='ww-prov-', dir=os.environ['LX06_TEST_SCRATCH'])
        cls.root = Path(cls.temp.name)
        cls.sockdir = cls.root / 'mic'
        if len(os.fsencode(str(cls.sockdir / 'kws.sock'))) >= 108:
            raise RuntimeError('fixture Unix socket path too long')
        source = SOURCE.read_text(encoding='utf-8')
        assert source.count('/tmp/lx06-mic') == 3
        # Relocate only the directory literal; preserve the actual reader code.
        source = source.replace('/tmp/lx06-mic', str(cls.sockdir))
        staged = cls.root / 'reader.c'
        staged.write_text(source, encoding='utf-8')
        # DrvFS does not support pathname AF_UNIX sockets. Adapt only bind and
        # connect to Linux's equivalent abstract namespace; recv and framing
        # remain the production code and all fixture files stay in scratch.
        shim = cls.root / 'socket-shim.h'
        shim.write_text('''#include <sys/socket.h>\n#include <sys/un.h>\n#include <stddef.h>\n#include <string.h>\nstatic int fixture_address(int fd,const struct sockaddr *a,socklen_t n,int is_bind) {\n (void)n; struct sockaddr_un b=*(const struct sockaddr_un *)a;\n size_t len=strlen(b.sun_path); memmove(b.sun_path+1,b.sun_path,len); b.sun_path[0]=0;\n socklen_t size=offsetof(struct sockaddr_un,sun_path)+1+len;\n return is_bind ? bind(fd,(struct sockaddr *)&b,size) : connect(fd,(struct sockaddr *)&b,size);\n}\nstatic int fixture_bind(int fd,const struct sockaddr *a,socklen_t n){return fixture_address(fd,a,n,1);}\nstatic int fixture_connect(int fd,const struct sockaddr *a,socklen_t n){return fixture_address(fd,a,n,0);}\n#define bind fixture_bind\n#define connect fixture_connect\n''')
        cls.bin = cls.root / 'reader'
        compiler = ['arm-linux-gnueabihf-gcc', '-static', '-D_TIME_BITS=32', '-D_FILE_OFFSET_BITS=32'] if os.environ.get('KWS_TEST_ARM') else ['gcc']
        cls.reader_cmd = (['qemu-arm', str(cls.bin)] if os.environ.get('KWS_TEST_ARM') else [str(cls.bin)])
        fixture_producer = '-DKWS_PRODUCER_EXE="' + str(Path(sys.executable).resolve()) + '"'
        subprocess.run(compiler + ['-D_GNU_SOURCE', '-O2', fixture_producer, '-include', str(shim), '-I' + str(SOURCE.parent), str(staged), '-o', str(cls.bin)], check=True, capture_output=True)
        detector = SOURCE.parent.parent / 'wakeword/wakeword_template.c'
        wrapper = cls.root / 'block.c'
        wrapper.write_text('#define WW_MFCC 3\n#define main unused_detector_main\n#include "' + str(detector) + '"\n#undef main\nint main(void){int16_t pcm[BLOCK_SAMPLES]; int r=read_block(pcm); if(r!=1)return 1; printf("%d %d\\n",pcm[0],pcm[319]); return 0;}\n')
        cls.block = cls.root / 'block'
        subprocess.run(['gcc', '-O2', str(wrapper), '-lm', '-o', str(cls.block)], check=True, capture_output=True)
        foreign = cls.root / 'foreign.c'
        foreign.write_text(r'''#include <stddef.h>
#include <stdio.h>
#include <string.h>
#include <sys/socket.h>
#include <sys/un.h>
int main(int argc, char **argv) {
    struct sockaddr_un addr = { .sun_family = AF_UNIX };
    unsigned char frame[356];
    if (argc != 2 || strlen(argv[1]) >= sizeof(addr.sun_path) ||
        fread(frame, 1, sizeof(frame), stdin) != sizeof(frame)) return 1;
    strcpy(addr.sun_path + 1, argv[1]);
    int fd = socket(AF_UNIX, SOCK_DGRAM, 0);
    if (sendto(fd, frame, sizeof(frame), 0, (struct sockaddr *)&addr,
               offsetof(struct sockaddr_un, sun_path) + 1 + strlen(argv[1])) != sizeof(frame)) return 1;
    (void)getchar(); /* Keep /proc/<pid>/exe live while the reader checks it. */
    return 0;
}''')
        cls.foreign = cls.root / 'foreign'
        subprocess.run(['gcc', '-O2', str(foreign), '-o', str(cls.foreign)], check=True, capture_output=True)

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def setUp(self):
        self.framed = self._testMethodName.startswith('test_strict_')
        args = self.reader_cmd + ['--name', 'kws']
        if self.framed:
            args.append('--kws-framed')
        self.reader = subprocess.Popen(args, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        self.sender = socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM)
        self.path = b'\0' + os.fsencode(str(self.sockdir / ('kws.k3' if self.framed else 'kws.sock')))
        for _ in range(200):
            try:
                self.sender.connect(self.path)
                break
            except OSError:
                if self.reader.poll() is not None:
                    self.fail('reader exited during startup: ' + self.reader.stderr.read().decode())
                time.sleep(.01)
        else: self.fail('reader socket did not appear')

    def tearDown(self):
        self.sender.close()
        self.reader.terminate()
        try: self.reader.communicate(timeout=4)
        except subprocess.TimeoutExpired:
            self.reader.kill(); self.reader.communicate(timeout=4)

    def packet(self, seq, value, *, rate=16000, generation=b'A'*16):
        pcm = struct.pack('<160h', *([value] * 160))
        header = (struct.pack('<4s16sQII', b'KWS3', generation, seq, rate, len(pcm))
                  if self.framed else struct.pack('<IIII', MAGIC, seq, rate, len(pcm)))
        self.sender.sendto(header + pcm, self.path)
        return pcm

    def read_pcm(self, timeout=.6):
        if not select.select([self.reader.stdout], [], [], timeout)[0]: return b''
        return os.read(self.reader.stdout.fileno(), 4096)

    def initial(self, seq=100):
        first = self.packet(seq, 111)
        self.assertEqual(self.read_pcm(), first, 'control frame was not actually forwarded')

    def test_real_detector_read_block_currently_combines_across_gap(self):
        detector = subprocess.Popen([str(self.block)], stdin=self.reader.stdout, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        try:
            self.packet(100, 111)
            self.packet(102, 222)
            out, err = detector.communicate(timeout=3)
            self.assertEqual(detector.returncode, 0, err)
            self.assertEqual(out, b'111 222\n')
        finally:
            if detector.poll() is None:
                detector.kill(); detector.communicate()

    def test_contiguous_frames_are_forwarded(self):
        self.initial()
        second = self.packet(101, 222)
        self.assertEqual(self.read_pcm(), second)

    def test_strict_lost_frame_must_not_be_concatenated(self):
        self.initial()
        self.packet(102, 222)
        out, _ = self.reader.communicate(timeout=2)
        self.assertNotEqual(self.reader.returncode, 0)
        self.assertEqual(out, b'')

    def test_strict_sequence_reset_must_not_be_concatenated(self):
        self.initial()
        self.packet(0, 222)
        out, _ = self.reader.communicate(timeout=2)
        self.assertNotEqual(self.reader.returncode, 0)
        self.assertEqual(out, b'')

    def test_strict_producer_restart_must_not_be_concatenated(self):
        self.initial()
        self.packet(101, 222, generation=b'B'*16)
        out, _ = self.reader.communicate(timeout=2)
        self.assertNotEqual(self.reader.returncode, 0)
        self.assertEqual(out, b'')

    def test_strict_rejected_mixed_format_frame_must_not_bridge_windows(self):
        self.initial()
        self.packet(101, 333, rate=8000)
        try:
            self.packet(102, 222)
        except (ConnectionRefusedError, FileNotFoundError):
            pass  # The reader may already have closed its socket.
        out, _ = self.reader.communicate(timeout=2)
        self.assertNotEqual(self.reader.returncode, 0)
        self.assertEqual(out, b'')

    def test_strict_contiguous_frames_are_forwarded(self):
        self.initial()
        second = self.packet(101, 222)
        self.assertEqual(self.read_pcm(), second)

    def test_strict_first_frame_from_other_executable_is_rejected(self):
        frame = struct.pack('<4s16sQII', b'KWS3', b'A' * 16, 100, 16000, 320) + bytes(320)
        with subprocess.Popen([str(self.foreign), os.fsdecode(self.path[1:])], stdin=subprocess.PIPE) as sender:
            try:
                sender.stdin.write(frame)
                sender.stdin.flush()
                out, _ = self.reader.communicate(timeout=2)
                self.assertIsNone(sender.poll())
                self.assertEqual(self.reader.returncode, 3)
                self.assertEqual(out, b'')
            finally:
                sender.stdin.close()

    def test_strict_same_generation_from_other_pid_is_rejected(self):
        self.initial()
        frame = struct.pack('<4s16sQII', b'KWS3', b'A' * 16, 101, 16000, 320) + bytes(320)
        # Same executable/UID and valid consecutive frame, but the kernel records
        # a different sending PID, even on a descriptor inherited from the owner.
        subprocess.run([sys.executable, '-c',
                        'import socket,sys;s=socket.socket(fileno=int(sys.argv[1]));s.send(sys.stdin.buffer.read())',
                        str(self.sender.fileno())], pass_fds=(self.sender.fileno(),),
                       input=frame, check=True, timeout=2)
        out, _ = self.reader.communicate(timeout=2)
        self.assertEqual(self.reader.returncode, 3)
        self.assertEqual(out, b'')

    def test_strict_real_detector_does_not_combine_across_gap(self):
        detector = subprocess.Popen([str(self.block)], stdin=self.reader.stdout, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        try:
            self.packet(100, 111)
            self.packet(102, 222)
            out, _ = detector.communicate(timeout=3)
            self.assertNotEqual(detector.returncode, 0)
            self.assertEqual(out, b'')
            self.assertNotEqual(self.reader.wait(timeout=2), 0)
        finally:
            if detector.poll() is None:
                detector.kill(); detector.communicate()

if __name__ == '__main__': unittest.main()

"""Check bounded logging with the rc26 ARM syslog-ng and keeper in an offline chroot.

Set LX06_VENDOR_SYSLOG_ROM to the frozen enhanced rc26 root.squashfs. Requires
WSL/Linux root, ARM binfmt, qemu-arm-static, squashfs-tools and ARM static GCC.
"""
import hashlib
import json
import os
from pathlib import Path
import shutil
import socket
import stat
import subprocess
import sys
import tempfile
import time
import unittest

PROJECT = Path(__file__).resolve().parents[1]
ROM_SHA = 'a6be00938f2dc36ac8c1742833615a6397c0d1266e81a8dbad5300b44b0a1702'


class VendorSyslogTest(unittest.TestCase):
    @unittest.skipUnless(os.environ.get('LX06_VENDOR_SYSLOG_ROM'), 'set LX06_VENDOR_SYSLOG_ROM')
    def test_syslog_socket_rotates_in_tmp_and_archive_calls_preserve_data(self):
        rom = Path(os.environ['LX06_VENDOR_SYSLOG_ROM']).resolve(strict=True)
        with rom.open('rb') as source:
            self.assertEqual(hashlib.file_digest(source, 'sha256').hexdigest(), ROM_SHA)
        with tempfile.TemporaryDirectory(prefix='lx06-vendor-syslog-') as scratch:
            root = Path(scratch) / 'root'
            subprocess.run(['unsquashfs', '-q', '-no-progress', '-d', root, rom,
                            'etc', 'usr/sbin', 'usr/lib', 'lib', 'bin', 'var'], check=True)
            subprocess.run([sys.executable, '-B', PROJECT / 'scripts/patch_vendor_syslog.py', root], check=True)
            subprocess.run(['bash', PROJECT / 'scripts/build_keeper.sh', root / 'usr/bin/lx06-keeper'], check=True)
            shutil.copy('/usr/bin/qemu-arm-static', root / 'qemu-arm-static')
            run = ['chroot', str(root), '/qemu-arm-static']
            (root / 'tmp/run').mkdir(parents=True)
            (root / 'tmp').chmod(0o1777)
            (root / 'dev').mkdir()
            os.mknod(root / 'dev/null', stat.S_IFCHR | 0o666, os.makedev(1, 3))
            (root / 'proc').mkdir()
            (root / 'proc/kmsg').touch()
            legacy = root / 'data/log/messages.0.gz'
            legacy.parent.mkdir(parents=True)
            legacy.write_bytes(b'existing-data')
            subprocess.run(run + ['/usr/sbin/syslog-ng', '-s', '-f', '/etc/syslog-ng.conf'], check=True)
            socket_path = root / 'dev/log'
            paths = [root / 'tmp/log/messages', root / 'tmp/stat_points_rom.log']
            proc = subprocess.Popen(run + ['/usr/sbin/syslog-ng', '-F', '-f', '/etc/syslog-ng.conf'])
            try:
                deadline = time.monotonic() + 10
                while not socket_path.is_socket():
                    self.assertIsNone(proc.poll())
                    self.assertLess(time.monotonic(), deadline)
                    time.sleep(.025)
                with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as source:
                    source.settimeout(10)
                    source.connect(str(socket_path))
                    for i in range(1600):
                        source.sendall(f'<11>Nov 21 08:42:01 LX06 ozone: stat_points_none item{i:04d} '.encode()
                                       + b'Z' * 180 + b'\n')
                        if i % 20 == 0:
                            time.sleep(.006)
                deadline = time.monotonic() + 10
                while not all(p.exists() and b'item1599' in p.read_bytes() for p in paths):
                    self.assertIsNone(proc.poll())
                    self.assertLess(time.monotonic(), deadline)
                    time.sleep(.025)
                sizes = {}
                for p in paths:
                    current, previous = p.read_bytes(), p.with_name(p.name + '.1').read_bytes()
                    self.assertIn(b'stat_points_none item1599', current)
                    self.assertNotIn(b'item1599', previous)
                    self.assertNotIn(b'item0000', previous + current)
                    for size in (len(current), len(previous)):
                        self.assertGreater(size, 0)
                        self.assertLessEqual(size, 65536)
                    sizes[str(p.relative_to(root))] = [len(current), len(previous)]
                print(json.dumps(sizes))
            finally:
                proc.terminate()
                proc.wait(timeout=10)
            for argv in (['easy_logcut'], ['easy_logcut', 'size'], ['rotate_stat_points']):
                subprocess.run(run + ['/bin/sh', '/usr/sbin/' + argv[0], *argv[1:]], check=True)
            self.assertEqual(list(legacy.parent.iterdir()), [legacy])
            self.assertEqual(legacy.read_bytes(), b'existing-data')


if __name__ == '__main__':
    unittest.main()

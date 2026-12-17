"""Build the standalone on-speaker snapshot pipe client against stock glibc.

This never accesses a speaker or identity data. The qemu check has no snapshot
socket, runs in an empty network namespace and must reject before any socket IO.
"""
from pathlib import Path
import hashlib
import json
import re
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
WORK = ROOT / 'build/rc24-native-tts-offline'
OUT = WORK / 'snapshot-pipe-client-candidate'
SOURCE = ROOT / 'hooks/xiaoai/experiments/native-config-snapshot-client.c'
SHIM = ROOT / 'hooks/webd/shim225.c'
IMAGE = ROOT / 'build/releases/LX06Installer-V20261031.1-rc22/official-ssh/root.squashfs'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def call(args, **kwargs):
    return subprocess.run([str(x) for x in args], check=True, **kwargs)


def main():
    assert not OUT.exists(), 'preserve candidate evidence'
    assert sha(IMAGE) == json.loads((IMAGE.parent/'firmware.json').read_text())['sha256']
    with tempfile.TemporaryDirectory(prefix='lx06-pipe-client-build-') as temporary:
        base = Path(temporary)
        tree = base/'root'
        call(['unsquashfs', '-q', '-d', tree, IMAGE], stdout=subprocess.DEVNULL)
        common = ['-O2', '-fPIE', '-D_TIME_BITS=32', '-D_FILE_OFFSET_BITS=32']
        call(['arm-linux-gnueabihf-gcc', '-std=c11', '-Wall', '-Wextra', '-Werror',
              *common, '-c', SOURCE, '-o', base/'client.o'])
        call(['arm-linux-gnueabihf-gcc', *common, '-c', SHIM, '-o', base/'shim.o'])
        crt = Path('/usr/arm-linux-gnueabihf/lib')
        gcc = Path(subprocess.check_output(['arm-linux-gnueabihf-gcc', '-print-file-name=crtbeginS.o'], text=True).strip()).parent
        binary = base/'native-config-snapshot-client'
        call(['arm-linux-gnueabihf-gcc', '-nostdlib', '-pie',
              '-Wl,--dynamic-linker,/lib/ld-linux-armhf.so.3', '-Wl,-z,now,-z,relro',
              crt/'Scrt1.o', crt/'crti.o', gcc/'crtbeginS.o', base/'client.o', base/'shim.o',
              tree/'lib/libc.so.6', tree/'lib/libgcc_s.so.1', '-lgcc',
              gcc/'crtendS.o', crt/'crtn.o', '-o', binary])
        symbols = subprocess.check_output(['arm-linux-gnueabihf-readelf', '--dyn-syms', '-W', str(binary)], text=True)
        assert not re.search(r'@GLIBC_2\.(?:2[6-9]|[3-9][0-9])\b', symbols)
        shutil.copyfile(shutil.which('qemu-arm-static'), tree/'qemu-arm-static')
        (tree/'qemu-arm-static').chmod(0o755)
        (tree/'tmp').mkdir(exist_ok=True)
        shutil.copyfile(binary, tree/'tmp/client')
        (tree/'tmp/client').chmod(0o755)
        trace = base/'network.txt'
        result = subprocess.run(['unshare', '--net', 'strace', '-f', '-qq', '-e', 'trace=network', '-o', str(trace),
                                 'chroot', str(tree), '/qemu-arm-static', '/tmp/client', '--expect-pid', '12345'],
                                capture_output=True, timeout=10,
                                env=dict(PATH='/usr/sbin:/usr/bin:/sbin:/bin', LANG='C.UTF-8'))
        assert result.returncode == 3 and not result.stdout, 'missing endpoint must fail closed'
        assert result.stderr == b'snapshot-client: unsafe or unavailable socket\n'
        assert not re.search(r'^\d+\s+[A-Za-z_][A-Za-z_0-9]*\(', trace.read_text(), re.M)
        OUT.mkdir()
        (OUT/binary.name).write_bytes(binary.read_bytes())
        (OUT/'network.txt').write_text(trace.read_text())
        report = dict(source=str(SOURCE.relative_to(ROOT)), source_sha256=sha(SOURCE),
                      shim_sha256=sha(SHIM), image_sha256=sha(IMAGE), binary_sha256=sha(binary),
                      bytes=binary.stat().st_size, stock_glibc_225=True, qemu_loaded=True,
                      actual_device=False, actual_sdk=False, credential_reads=False,
                      network_syscalls=0, missing_socket_rejected=True)
        (OUT/'build-report.json').write_text(json.dumps(report, indent=2)+'\n')
        print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()

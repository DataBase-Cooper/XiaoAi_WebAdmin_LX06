"""Build ASR-only comparator, then run only its codec selftest without a network.

The selftest creates no IPC/Engine and uses the image's real stock Opus library.
Live use is a separate, explicit controlled experiment, never a build step.
"""
from pathlib import Path
import hashlib
import json
import re
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
WORK = ROOT/'build/rc24-native-tts-offline'
OUT = WORK/'asr-hold-client-candidate'
IMAGE = ROOT/'build/releases/LX06Installer-V20261031.1-rc22/official-ssh/root.squashfs'
SOURCES = ['hooks/xiaoai/experiments/native-asr-hold-client.c',
           'hooks/xiaoai/experiments/native-url-tts-probe-client.c',
           'runtime/doubao/src/json.c', 'runtime/doubao/src/json.h', 'hooks/webd/shim225.c']


def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()
def call(args, **kwargs): return subprocess.run([str(x) for x in args], check=True, **kwargs)


def main():
    assert not OUT.exists(), 'preserve evidence'
    assert sha(IMAGE) == json.loads((IMAGE.parent/'firmware.json').read_text())['sha256']
    with tempfile.TemporaryDirectory(prefix='lx06-asr-hold-build-') as directory:
        td = Path(directory)
        tree = td/'root'
        call(['unsquashfs', '-q', '-d', tree, IMAGE], stdout=subprocess.DEVNULL)
        for name, source in [('client', SOURCES[0]), ('json', SOURCES[2]), ('shim', SOURCES[4])]:
            flags = ['-std=c11', '-Wall', '-Wextra', '-Werror'] if name == 'client' else []
            call(['arm-linux-gnueabihf-gcc', '-O2', '-fPIE', '-D_TIME_BITS=32', '-D_FILE_OFFSET_BITS=32',
                  *flags, '-c', ROOT/source, '-o', td/(name+'.o')])
        crt = Path('/usr/arm-linux-gnueabihf/lib')
        gcc = Path(subprocess.check_output(['arm-linux-gnueabihf-gcc', '-print-file-name=crtbeginS.o'], text=True).strip()).parent
        binary = td/'native-asr-hold-client'
        call(['arm-linux-gnueabihf-gcc', '-nostdlib', '-pie', '-Wl,--dynamic-linker,/lib/ld-linux-armhf.so.3',
              '-Wl,-z,now,-z,relro', '-Wl,--unresolved-symbols=ignore-in-shared-libs',
              crt/'Scrt1.o', crt/'crti.o', gcc/'crtbeginS.o', td/'client.o', td/'json.o', td/'shim.o',
              tree/'usr/lib/libopus.so.0.6.1', tree/'lib/libm.so.6', tree/'lib/libc.so.6', tree/'lib/libgcc_s.so.1',
              '-lgcc', gcc/'crtendS.o', crt/'crtn.o', '-o', binary])
        symbols = subprocess.check_output(['arm-linux-gnueabihf-readelf', '--dyn-syms', '-W', str(binary)], text=True)
        assert not re.search(r'@GLIBC_2\.(?:2[6-9]|[3-9][0-9])\b', symbols)
        shutil.copyfile(shutil.which('qemu-arm-static'), tree/'qemu-arm-static')
        (tree/'qemu-arm-static').chmod(0o755)
        (tree/'tmp').mkdir(exist_ok=True)
        shutil.copyfile(binary, tree/'tmp/client')
        (tree/'tmp/client').chmod(0o755)
        trace = td/'network.txt'
        result = subprocess.run(['unshare', '--net', 'strace', '-f', '-qq', '-e', 'trace=network', '-o', str(trace),
                                 'chroot', str(tree), '/qemu-arm-static', '/tmp/client', '--selftest'],
                                env=dict(PATH='/usr/sbin:/usr/bin:/sbin:/bin', LANG='C'), capture_output=True, timeout=10)
        assert result.returncode == 0 and not result.stderr
        assert not re.search(r'^\d+\s+[A-Za-z_][A-Za-z_0-9]*\(', trace.read_text(), re.M)
        codec = json.loads(result.stdout)
        assert codec['frames'] == 8 and codec['decoded_peak'] <= 32
        OUT.mkdir()
        (OUT/binary.name).write_bytes(binary.read_bytes())
        (OUT/'network.txt').write_text(trace.read_text())
        report = dict(sources={name:sha(ROOT/name) for name in SOURCES}, binary_sha256=sha(binary),
                      image_sha256=sha(IMAGE), codec_selftest=codec, network_syscalls=0,
                      actual_device=False, asr_started=False, credential_reads=False, cloud_requests=False)
        (OUT/'build-report.json').write_text(json.dumps(report, indent=2)+'\n')
        print(json.dumps(report, indent=2))


if __name__ == '__main__': main()

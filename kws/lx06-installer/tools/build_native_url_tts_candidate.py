"""Build the opt-in URL-only SDK probe; never load/deploy it or use a speaker.

Uses the unchanged rc22 ARM runtime libraries and writes a fresh experiment
directory. The laboratory policy mock is a separate executable, not this SO.
"""
from __future__ import annotations
import hashlib
import argparse
import json
from pathlib import Path
import re
import subprocess
import tempfile
import shutil
from prepare_native_url_asr_snapshot import transformed

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT/'build/rc24-native-tts-offline/url-candidate'
IMAGE = ROOT/'build/releases/LX06Installer-V20261031.1-rc22/official-ssh/root.squashfs'
SOURCES = ['hooks/xiaoai/experiments/native-url-tts-probe.cc',
           'runtime/model-adapter/experiments/native-url-tts-policy.hpp',
           'runtime/doubao/src/json.c', 'runtime/doubao/src/json.h', 'hooks/webd/shim225.c',
           'hooks/xiaoai/experiments/native-url-asr-baseline.inc', 'hooks/xiaoai/control-asr-probe.cc',
           'hooks/xiaoai/experiments/native-url-tts-probe-client.c']


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def call(*args):
    subprocess.run([str(a) for a in args], check=True)


def main(out=OUT):
    assert out.parent == OUT.parent and not out.exists(), 'preserve previous candidate'
    assert (ROOT/SOURCES[5]).read_text() == transformed(), 'snapshot provenance changed'
    expected = json.loads((IMAGE.parent/'firmware.json').read_text())['sha256']
    assert sha(IMAGE) == expected
    with tempfile.TemporaryDirectory(prefix='lx06-url-candidate-') as directory:
        td = Path(directory); tree = td/'root'
        call('unsquashfs', '-q', '-d', tree, IMAGE)
        sdk = sha(tree/'usr/lib/libaivs_sdk.so')
        assert sdk == '6ba3668e9fc39d5580bfd0ee79bee1b54e1f6ee76a13dee805a3c945e4a5eb45'
        assert sha(tree/'usr/bin/mico_aivs_lab') == 'e7d03a1ddc5cd95caabfe6b87b0114236d2f54de07fd66b4e1f738252132f606'
        call('arm-linux-gnueabihf-g++', '-std=c++14', '-O2', '-fPIC', '-Wall', '-Wextra', '-Werror',
             '-D_GNU_SOURCE', '-D_TIME_BITS=32', '-D_FILE_OFFSET_BITS=32', '-c', ROOT/SOURCES[0], '-o', td/'probe.o')
        for label, source in [('json', SOURCES[2]), ('shim', SOURCES[4])]:
            call('arm-linux-gnueabihf-gcc', '-O2', '-fPIC', '-D_TIME_BITS=32', '-D_FILE_OFFSET_BITS=32',
                 '-c', ROOT/source, '-o', td/(label+'.o'))
        crt = Path('/usr/arm-linux-gnueabihf/lib')
        gcc = Path(subprocess.check_output(['arm-linux-gnueabihf-gcc', '-print-file-name=crtbeginS.o'], text=True).strip()).parent
        binary = td/'native-url-tts-probe.so'
        call('arm-linux-gnueabihf-g++', '-shared', '-nostdlib', '-Wl,-z,relro,-z,now',
             '-Wl,--unresolved-symbols=ignore-in-shared-libs', crt/'crti.o', gcc/'crtbeginS.o',
             td/'probe.o', td/'json.o', td/'shim.o', tree/'usr/lib/libstdc++.so.6',
             tree/'lib/libdl.so.2', tree/'lib/libpthread.so.0', tree/'lib/libc.so.6',
             tree/'lib/libgcc_s.so.1', '-lgcc', gcc/'crtendS.o', crt/'crtn.o', '-o', binary)
        symbols = subprocess.check_output(['arm-linux-gnueabihf-readelf', '--dyn-syms', '-W', str(binary)], text=True)
        assert not re.search(r'@GLIBC_2\.(?:2[6-9]|[3-9][0-9])\b', symbols)
        attrs = subprocess.check_output(['arm-linux-gnueabihf-readelf', '-A', str(binary)], text=True)
        assert 'Tag_ABI_VFP_args: VFP registers' in attrs
        call('arm-linux-gnueabihf-gcc', '-std=c11', '-O2', '-fPIE', '-Wall', '-Wextra', '-Werror',
             '-D_TIME_BITS=32', '-D_FILE_OFFSET_BITS=32', '-c', ROOT/SOURCES[7], '-o', td/'client.o')
        client = td/'native-url-tts-probe-client'
        call('arm-linux-gnueabihf-gcc', '-nostdlib', '-pie', '-Wl,--dynamic-linker,/lib/ld-linux-armhf.so.3',
             '-Wl,-z,relro,-z,now', '-Wl,--unresolved-symbols=ignore-in-shared-libs',
             crt/'Scrt1.o', crt/'crti.o', gcc/'crtbeginS.o', td/'client.o', td/'json.o', td/'shim.o',
             tree/'usr/lib/libopus.so.0.6.1', tree/'lib/libm.so.6', tree/'lib/libc.so.6', tree/'lib/libgcc_s.so.1',
             '-lgcc', gcc/'crtendS.o', crt/'crtn.o', '-o', client)
        client_symbols = subprocess.check_output(['arm-linux-gnueabihf-readelf', '--dyn-syms', '-W', str(client)], text=True)
        assert not re.search(r'@GLIBC_2\.(?:2[6-9]|[3-9][0-9])\b', client_symbols)
        shutil.copyfile(shutil.which('qemu-arm-static'), tree/'qemu-arm-static');(tree/'qemu-arm-static').chmod(0o755)
        (tree/'tmp').mkdir(exist_ok=True);shutil.copyfile(client, tree/'tmp/url-client');(tree/'tmp/url-client').chmod(0o755)
        trace=td/'codec-selftest.network.txt'
        checked=subprocess.run(['unshare','--net','strace','-f','-qq','-e','trace=network','-o',str(trace),
                                'chroot',str(tree),'/qemu-arm-static','/tmp/url-client','--selftest'],
                               env=dict(PATH='/usr/sbin:/usr/bin:/sbin:/bin',LANG='C'),capture_output=True,timeout=10)
        assert checked.returncode==0, checked.stderr.decode(errors='replace')
        assert not re.search(r'^\d+\s+[A-Za-z_][A-Za-z_0-9]*\(',trace.read_text(),re.M), trace.read_text()
        selftest=json.loads(checked.stdout)
        out.mkdir()
        (out/binary.name).write_bytes(binary.read_bytes())
        (out/client.name).write_bytes(client.read_bytes())
        (out/'dynamic-symbols.txt').write_text(symbols)
        (out/'arm-attributes.txt').write_text(attrs)
        (out/'codec-selftest.network.txt').write_text(trace.read_text())
        report = dict(sources={s: sha(ROOT/s) for s in SOURCES}, binary_sha256=sha(binary), client_sha256=sha(client),
            stock_image_sha256=expected, sdk_sha256=sdk, arm_hardfloat=True, client_selftest=selftest,
            glibc_symbol_ceiling='2.25', built_only=True, loaded=False, device_access=False,
            cloud_requests=False, release_image_changed=False,
            runtime_enable='LX06_NATIVE_URL_TTS_EXPERIMENT=1',
            ipc='/tmp/lx06-native-url-tts-lab.sock',
            boundaries=['Only a URL-returning silent controlled probe; no player/binary callback.',
                        'Runtime refuses nonmatching exact SDK and mico hashes and wrong postEvent slot.',
                        'Own response association and SDK timeout/Finish behavior require controlled live validation.',
                        'Unexpected STREAM binary cannot be isolated; stop the experiment if service deviates.'])
        (out/'build-report.json').write_text(json.dumps(report, ensure_ascii=False, indent=2)+'\n')
        print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-name',default=OUT.name)
    args=parser.parse_args();main(OUT.parent/args.output_name)

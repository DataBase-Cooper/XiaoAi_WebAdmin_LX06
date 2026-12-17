"""Offline stock-ARM crypto ABI/vector test; never contacts a provider/device.

The fixture vectors come from the exact public SDK arithmetic with synthetic
state. No account/session data, SDK registration, browser or audio is used.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[4]
IMAGE = ROOT / 'build/releases/LX06Installer-V20261031.1-rc22/official-ssh/root.squashfs'
BASE = ROOT / 'build/rc24-account-research'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def command(argv, **kwargs):
    result = subprocess.run([str(value) for value in argv], capture_output=True, text=True, **kwargs)
    if result.returncode:
        raise RuntimeError(f'command failed: {argv}\n{result.stdout}{result.stderr}')
    return result.stdout


def fixture(vectors):
    source = ['#include "qianwen-security-sign.h"', '#include <stdio.h>', '#include <string.h>',
              'int main(void) { unsigned checks=0; struct qw_sign_output out;']
    for index, vector in enumerate(vectors):
        parts = []
        for key in ('device', 'version', 'kp', 'values', 'sacsft', 'timestamp', 'body'):
            data = vector[key].encode('utf8'); name = 'case' + str(index) + '_' + key
            source.append('static const unsigned char ' + name + '[]={' +
                          ','.join(str(value) for value in data) + ('' if data else '0') + '};')
            parts.append('{' + name + ',' + str(len(data)) + '}')
        source.append('struct qw_sign_input item' + str(index) + '={' + ','.join(parts) + '};')
        source.append('if(qw_security_sign(&item' + str(index) + ',&out)){return 10;}\n++checks;')
        source.append('if(strcmp(out.sign,"' + vector['sign'] + '")){return 11;}\n++checks;')
        source.append('if(strcmp(out.body_sign,"' + vector['body_sign'] + '")){return 12;}\n++checks;')
    source += ['item0.sacsft.bytes=0;if(qw_security_sign(&item0,&out)!=-1){return 13;}\n++checks;',
               'if(out.sign[0]||out.body_sign[0]){return 14;}\n++checks;',
               'if(qw_security_sign(NULL,&out)!=-1){return 15;}\n++checks;',
               'printf("qw-sign-checks=%u\\n",checks);return 0;}']
    return '\n'.join(source) + '\n'


def main(output_name):
    assert os.geteuid() == 0, 'stock runtime chroot requires build-host root'
    assert re.fullmatch(r'[a-z0-9][a-z0-9-]{1,70}', output_name)
    out = BASE / output_name
    assert not out.exists(), 'preserve previous attempts'
    before = {path.name: sha(path) for path in HERE.iterdir() if path.is_file()}
    vectors = json.loads((HERE / 'official-arithmetic-vectors.json').read_text())
    assert vectors['kind'] == 'official-sdk-arithmetic-only' and not vectors['network']
    assert sha(IMAGE) == json.loads((IMAGE.parent / 'firmware.json').read_text())['sha256']
    out.mkdir()
    report = dict(passed=False, scope='pure signing arithmetic only', provider_requests=0,
        device_access=False, accounts_accessed=False, authorization_proven=False,
        registration_proven=False, inference_proven=False, voice_proven=False,
        firmware_changed=False, source_sha256=before, original_sdk_sha256=vectors['sdk_sha256'])
    try:
        for path in HERE.iterdir():
            if path.is_file(): shutil.copyfile(path, out / path.name)
        (out / 'arm-vector-fixture.c').write_text(fixture(vectors['cases']))
        tests = command(['unshare', '--net', 'python3', '-m', 'unittest', 'discover', '-s', HERE,
                         '-p', 'test_security_contract.py', '-v'], timeout=30)
        report['host_tests'] = 5
        with tempfile.TemporaryDirectory(prefix='qw-sign-arm-') as temporary:
            temp = Path(temporary); tree = temp / 'stock'; runroot = temp / 'runroot'
            command(['unsquashfs', '-q', '-d', tree, IMAGE], timeout=180)
            runroot.mkdir()
            for directory in ('lib', 'usr/lib'): shutil.copytree(tree / directory, runroot / directory, symlinks=True)
            for directory in ('tmp', 'dev', 'proc'): (runroot / directory).mkdir()
            os.mknod(runroot / 'dev/null', 0o20666, os.makedev(1, 3))
            shutil.copyfile(shutil.which('qemu-arm-static'), runroot / 'qemu-arm-static')
            (runroot / 'qemu-arm-static').chmod(0o755)
            flags = ['-std=c11', '-Os', '-fPIE', '-Wall', '-Wextra', '-Werror', '-fstack-usage',
                     '-D_TIME_BITS=32', '-D_FILE_OFFSET_BITS=32', '-I' + str(HERE)]
            objs = []
            for name, path in [('sign', HERE / 'qianwen-security-sign.c'), ('fixture', out / 'arm-vector-fixture.c')]:
                obj = temp / (name + '.o'); objs.append(obj)
                command(['arm-linux-gnueabihf-gcc', *flags, '-c', path, '-o', obj])
            # Use the existing shim's baseline build flags; keep new code under
            # strict C11 warnings without changing the shared compatibility shim.
            shim = temp / 'shim.o'; objs.append(shim)
            command(['arm-linux-gnueabihf-gcc', '-O2', '-fPIE', '-D_TIME_BITS=32', '-D_FILE_OFFSET_BITS=32',
                     '-c', ROOT / 'hooks/webd/shim225.c', '-o', shim])
            crt = Path('/usr/arm-linux-gnueabihf/lib')
            gcc = Path(command(['arm-linux-gnueabihf-gcc', '-print-file-name=crtbeginS.o']).strip()).parent
            binary = out / 'qianwen-sign-arithmetic-fixture'
            crypto = tree / 'usr/lib/libcrypto.so.1.0.0'
            command(['arm-linux-gnueabihf-gcc', '-nostdlib', '-pie',
                '-Wl,--dynamic-linker,/lib/ld-linux-armhf.so.3', '-Wl,-z,now,-z,relro',
                '-Wl,--unresolved-symbols=ignore-in-shared-libs', '-Wl,-rpath-link,' + str(tree / 'lib'),
                crt / 'Scrt1.o', crt / 'crti.o', gcc / 'crtbeginS.o', *objs, crypto,
                tree / 'lib/libc.so.6', tree / 'lib/libgcc_s.so.1', '-lgcc', gcc / 'crtendS.o', crt / 'crtn.o',
                '-o', binary])
            symbols = command(['arm-linux-gnueabihf-readelf', '--dyn-syms', '-W', binary])
            assert not re.search(r'@GLIBC_2\.(?:2[6-9]|[3-9][0-9])\b', symbols)
            dynamic = command(['arm-linux-gnueabihf-readelf', '-d', '-W', binary])
            assert 'libaivs_sdk' not in dynamic
            assert all(name in symbols for name in ('HMAC', 'EVP_sha256', 'EVP_EncodeBlock'))
            (out / 'arm-dynsyms.txt').write_text(symbols)
            (out / 'arm-dynamic.txt').write_text(dynamic)
            (out / 'arm-stack-usage.txt').write_text((temp / 'sign.su').read_text())
            sizes = command(['arm-linux-gnueabihf-size', '-A', temp / 'sign.o'])
            (out / 'arm-signer-object-size.txt').write_text(sizes)
            report['signer_object_text_bytes'] = int(re.search(r'^\.text\s+(\d+)', sizes, re.M)[1])
            report['signer_stack_frame_bytes'] = int(re.search(
                r':qw_security_sign\s+(\d+)\s+static', (temp / 'sign.su').read_text())[1])
            report['stack_measurement_excludes'] = 'caller and OpenSSL internal frames'
            shutil.copyfile(binary, runroot / 'tmp/fixture'); (runroot / 'tmp/fixture').chmod(0o755)
            trace = out / 'arm-network.strace'
            observed = command(['unshare', '--net', 'strace', '-f', '-qq', '-e', 'trace=network', '-o', trace,
                                'chroot', runroot, '/qemu-arm-static', '/tmp/fixture'], timeout=20,
                               env=dict(PATH='/usr/sbin:/usr/bin:/sbin:/bin', LANG='C'))
            assert observed == 'qw-sign-checks=12\n'
            assert not re.search(r'\b(?:AF_INET|AF_INET6)\b', trace.read_text())
            report.update(stock_glibc_225=True, arm_checks=12, arm_binary_sha256=sha(binary),
                          arm_binary_bytes=binary.stat().st_size, arm_crypto_sha256=sha(crypto),
                          arm_external_network_syscalls=0)
        assert all(sha(HERE / name) == value for name, value in before.items())
        report['passed'] = True
    except Exception as exc:
        report['failure'] = str(exc)
        raise
    finally:
        (out / 'report.json').write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output-name', required=True)
    main(p.parse_args().output_name)

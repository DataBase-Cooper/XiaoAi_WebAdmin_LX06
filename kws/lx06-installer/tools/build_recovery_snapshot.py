"""Build an experimental read-only recovery sampler; no device access.

Production has fixed paths/no arguments. Fixture paths require a separately
marked build and are not a deployable replacement for the production sampler.
"""
import argparse
import hashlib
import json
import os
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def run(args):
    done = subprocess.run(list(map(str, args)), capture_output=True, text=True)
    if done.returncode:
        raise RuntimeError(done.stderr[-4000:])
    return done.stdout


def build(output, arm=False, fixture=False, sanitize=False):
    out = Path(output).resolve()
    if out.parent != (ROOT / 'build').resolve() or out.exists() or arm and sanitize:
        raise ValueError('Use a new direct build child and a valid target')
    out.mkdir()
    source = ROOT / 'tools/recovery_snapshot.c'
    sources = [source, Path(__file__).resolve(), ROOT / 'runtime/dialogue-core/io/compat.h']
    report = dict(passed=False, arm=arm, fixture=fixture, sanitized=sanitize,
                  device_access=False, cloud_requests=0, log_content_read=False,
                  stock_services_changed=False, processes=1, threads=1,
                  sources={str(p.relative_to(ROOT)): sha(p) for p in sources})
    try:
        cc = 'arm-linux-gnueabihf-gcc' if arm else 'gcc'
        flags = ['-std=c11', '-O2', '-Wall', '-Wextra', '-Werror', '-fstack-usage', '-fPIE']
        if arm:
            flags += ['-D_TIME_BITS=32', '-D_FILE_OFFSET_BITS=32']
        if fixture:
            flags += ['-DLX06_RECOVERY_SNAPSHOT_FIXTURE']
        if sanitize:
            flags += ['-O1', '-g', '-fsanitize=address,undefined', '-fno-sanitize-recover=all']
        obj, binary = out / 'snapshot.o', out / 'recovery-snapshot'
        run([cc, *flags, '-c', source, '-o', obj])
        if not arm:
            run([cc, *flags, obj, '-pie', '-o', binary])
        else:
            legacy = Path(os.environ.get('LX06_LEGACY_LIB', '/mnt/c/root'))
            crt = Path('/usr/arm-linux-gnueabihf/lib')
            gcc = Path(run([cc, '-print-file-name=crtbeginS.o']).strip()).parent
            run([cc, '-nostdlib', '-pie', '-Wl,--dynamic-linker,/lib/ld-linux-armhf.so.3',
                 '-Wl,-z,now,-z,relro,-z,max-page-size=4096', crt / 'Scrt1.o', crt / 'crti.o',
                 gcc / 'crtbeginS.o', obj, legacy / 'sysarm-libc-2.25.so',
                 legacy / 'sysarm-libgcc_s.so.1', '-lgcc', gcc / 'crtendS.o', crt / 'crtn.o', '-o', binary])
            symbols = run(['arm-linux-gnueabihf-readelf', '--dyn-syms', '-W', binary])
            (out / 'dynsyms.txt').write_text(symbols)
            if re.search(r'@GLIBC_2\.(?:2[6-9]|[3-9][0-9])\b', symbols):
                raise RuntimeError('Unsupported post-2.25 ABI')
            banned = r'\b(?:fork|vfork|clone|clone3|pthread_create|posix_spawn|execve|system|popen|socket|connect|accept|recv|send|kill|unlink|rename|chmod|chown|mkdir|setrlimit)@'
            if re.search(banned, symbols):
                raise RuntimeError('Unexpected spawn/network/mutation import')
            report['spawn_network_mutation_imports_absent'] = True
            run(['arm-linux-gnueabihf-strip', binary])
        stacks = []
        for path in out.glob('*.su'):
            for line in path.read_text().splitlines():
                function, size, kind = line.split('\t')
                stacks.append(dict(function=function, bytes=int(size), kind=kind))
        report.update(passed=True, sha256=sha(binary), bytes=binary.stat().st_size,
                      max_stack_frame=max(x['bytes'] for x in stacks), stack=stacks)
    finally:
        report['source_unchanged'] = all(sha(ROOT / name) == digest for name, digest in report['sources'].items())
        report['passed'] &= report['source_unchanged']
        (out / 'manifest.json').write_text(json.dumps(report, indent=2) + '\n')
    return report


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True, type=Path)
    parser.add_argument('--arm', action='store_true')
    parser.add_argument('--fixture', action='store_true')
    parser.add_argument('--sanitize', action='store_true')
    options = parser.parse_args()
    print(json.dumps({k: v for k, v in build(options.output, options.arm, options.fixture, options.sanitize).items()
                      if k not in ('sources', 'stack')}))

"""Run the codec fixtures on its actual ARM build with stock 2.25 libraries.

This uses QEMU locally, not SSH and not a real speaker. The temporary loader
directory is deleted on exit. The legacy SDK files are local build inputs.
"""
import argparse
import os
from pathlib import Path
import shlex
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('binary', type=Path)
    parser.add_argument('--legacy', type=Path, default=Path('/mnt/c/root'))
    args = parser.parse_args()
    binary = args.binary.resolve()
    raw = binary.read_bytes()
    if not raw.startswith(b'\x7fELF') or raw[18:20] != b'\x28\x00':
        raise ValueError('Expected an ARM ELF')
    with tempfile.TemporaryDirectory(prefix='lx06-provider-arm-') as td:
        root = Path(td)
        for name in ['libc-2.25.so', 'libdl.so.2', 'libgcc_s.so.1']:
            destination = 'libc.so.6' if name.startswith('libc-') else name
            (root/destination).symlink_to((args.legacy/('sysarm-'+name)).resolve(strict=True))
        runner = root/'codec'
        command = ['qemu-arm', str((args.legacy/'sysarm-ld-2.25.so').resolve(strict=True)),
                   '--library-path', str(root), str(binary)]
        runner.write_text('#!/bin/sh\nexec '+shlex.join(command)+' "$@"\n')
        runner.chmod(0o700)
        env = os.environ.copy()
        env['PROVIDER_CODEC_TEST_BINARY'] = str(runner)
        subprocess.run(['python3', str(HERE/'test_provider_codec.py')], env=env, check=True)


if __name__ == '__main__':
    main()

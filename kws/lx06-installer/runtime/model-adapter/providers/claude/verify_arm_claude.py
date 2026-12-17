"""Run the generated-shell fixtures with the actual new ARM Claude codec.

Local QEMU and stock glibc2.25 only. All HTTP is the fake transport in the test
module; the process also runs in an isolated network namespace. No speaker or
account is accessed. This is distinct from actual packed extension parsing.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shlex
import subprocess
import tempfile

HERE=Path(__file__).resolve().parent


def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('binary',type=Path)
    parser.add_argument('--legacy',type=Path,default=Path('/mnt/c/root'))
    parser.add_argument('--report',required=True,type=Path)
    args=parser.parse_args()
    if args.report.exists():raise FileExistsError('never overwrite verification evidence')
    binary=args.binary.resolve();raw=binary.read_bytes()
    if raw[:4]!=b'\x7fELF' or raw[18:20]!=b'\x28\x00':raise ValueError('expected ARM ELF')
    libraries={}
    with tempfile.TemporaryDirectory(prefix='lx06-claude-arm-') as temporary:
        root=Path(temporary)
        for name in ('libc-2.25.so','libdl.so.2','libgcc_s.so.1'):
            source=(args.legacy/('sysarm-'+name)).resolve(strict=True)
            libraries[name]=sha(source)
            (root/('libc.so.6' if name.startswith('libc-') else name)).symlink_to(source)
        loader=(args.legacy/'sysarm-ld-2.25.so').resolve(strict=True);libraries['ld-2.25.so']=sha(loader)
        command=['qemu-arm',str(loader),'--library-path',str(root),str(binary)]
        runner=root/'codec';runner.write_text('#!/bin/sh\nexec '+shlex.join(command)+' "$@"\n');runner.chmod(0o700)
        env={**os.environ,'CLAUDE_CODEC_TEST_BINARY':str(runner)}
        result=subprocess.run(['unshare','--net','python3',str(HERE/'test_claude.py'),'-v'],env=env,text=True,capture_output=True,timeout=120)
    count=re.search(r'Ran (\d+) tests?',result.stdout+result.stderr)
    report=dict(schema='lx06-claude-actual-arm-fixtures-v1',passed=result.returncode==0,
                codec_sha256=sha(binary),codec_bytes=len(raw),stock_libraries_sha256=libraries,
                tests=int(count[1]) if count else 0,fixture_source_sha256=sha(HERE/'test_claude.py'),
                network_namespace_isolated=True,provider_requests=False,speaker_access=False,
                account_acceptance=False,output=result.stdout+result.stderr)
    args.report.parent.mkdir(parents=True,exist_ok=True)
    args.report.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({k:v for k,v in report.items() if k!='output'},indent=2))
    if result.returncode:print(report['output']);raise SystemExit(result.returncode)


if __name__=='__main__':main()

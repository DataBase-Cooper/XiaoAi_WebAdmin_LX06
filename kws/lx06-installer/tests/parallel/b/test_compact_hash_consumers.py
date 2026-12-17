"""Exact original digest bytes and failure behavior, native/sanitized/OEM."""
import hashlib
import json
import os
from pathlib import Path
import struct
import subprocess
import tempfile
import unittest
from test_compact_hash import CompactHash


class CompactHashConsumers(unittest.TestCase):
    fixture='compact_hash_consumers.c'
    setUpClass=classmethod(CompactHash.setUpClass.__func__)
    compile=classmethod(CompactHash.compile.__func__)
    run_build=classmethod(CompactHash.run_build.__func__)
    build_oem=classmethod(CompactHash.build_oem.__func__)
    wraps=staticmethod(CompactHash.wraps)

    def invoke(self,kind,prefix,mode,base,fault,index=0):
        command=[*prefix,mode,str(base),str(fault),str(index)]
        run=subprocess.run(command,capture_output=True,text=True,timeout=20,
            env=dict(os.environ,ASAN_OPTIONS='detect_leaks=1:halt_on_error=1',UBSAN_OPTIONS='halt_on_error=1'))
        with (self.evidence/'streaming-consumers.jsonl').open('a') as f:
            f.write(json.dumps(dict(test=self.id(),build=kind,command=command,exit_code=run.returncode,
                                   stdout=run.stdout,stderr=run.stderr))+'\n')
        self.assertEqual(run.returncode,0,run.stderr);result=json.loads(run.stdout)
        self.assertEqual((result['allocations'],result['peak'],result['remaining']),(0,0,0))
        self.assertEqual(result['ok'],0 if fault else 1);return result

    def test_actual_compact_revision_matches_fixed_200_bytes_and_refuses_vendor_errors(self):
        digests=[bytes(range(i*32,(i+1)*32)).hex().encode() for i in range(3)]
        original=digests[0]+digests[2]+digests[1]+struct.pack('<Q',0x0102030405060708)
        self.assertEqual(len(original),200);expected=hashlib.sha256(original).hexdigest()
        for kind,prefix in self.binaries:
            for fault in (0,7,8,9):
                with self.subTest(build=kind,fault=fault):
                    result=self.invoke(kind,prefix,'revision','unused',fault)
                    if not fault:self.assertEqual(result['digest'],expected)

    def test_actual_directory_metadata_names_content_match_and_refuse_vendor_errors(self):
        for kind,prefix in self.binaries:
            with tempfile.TemporaryDirectory(prefix='hash-directory-',dir='/var/tmp') as tmp:
                base=Path(tmp)
                for n in ('scripts','settings','carrier'):(base/n).mkdir(mode=0o700)
                for script in ('alpha.sh','zulu.sh'):
                    (base/'scripts'/script).write_bytes(b'#!/bin/sh\nexit 2\n')
                    (base/'settings'/(script+'.json')).write_bytes(b'{"schema":1,"values":{}}')
                    (base/'carrier'/(script+'.json')).write_bytes(b'{"version":1,"items":[]}')
                (base/'scripts/.meta').write_bytes(b'excluded script metadata')
                (base/'settings/.lock').write_bytes(b'')
                for folder in base.iterdir():
                    for p in folder.iterdir():p.chmod(0o755 if folder.name=='scripts' else 0o600)
                for index,n in enumerate(('scripts','settings','carrier')):
                    expected=hashlib.sha256();encoded=0;inputs=[]
                    for p in sorted((base/n).iterdir(),key=lambda p:p.name):
                        if index==0 and p.name.startswith('.'):continue
                        st=p.stat();fields=(st.st_dev,st.st_ino,st.st_mode,st.st_uid,st.st_gid,st.st_nlink,
                            st.st_size,st.st_mtime_ns//10**9,st.st_mtime_ns%10**9,st.st_ctime_ns//10**9,st.st_ctime_ns%10**9)
                        value=p.name.encode()+b'\0'+struct.pack('<11Q',*fields)
                        if index==2:value+=p.read_bytes();encoded+=st.st_size
                        expected.update(value);inputs.append(dict(path=str(p),hash_input_hex=value.hex()))
                    with (self.evidence/'directory-inputs.jsonl').open('a') as f:
                        f.write(json.dumps(dict(build=kind,index=index,expected=expected.hexdigest(),inputs=inputs))+'\n')
                    for fault in (0,7,8,9):
                        with self.subTest(build=kind,index=index,fault=fault):
                            result=self.invoke(kind,prefix,'directory',base,fault,index)
                            if not fault:
                                self.assertEqual(result['digest'],expected.hexdigest());self.assertEqual(result['encoded'],encoded)


if __name__=='__main__':unittest.main()

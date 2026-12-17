"""Build separate broker/session-worker experiments against stock ARM libraries.

This is build-only: it never reads identity, creates an Engine or contacts a
device/cloud. Protocol tests are separate reports; do not infer them here.
"""
from pathlib import Path
import argparse
import hashlib
import json
import re
import subprocess
import tempfile
import build_native_tts_process_experiment as baseline

ROOT=Path(__file__).resolve().parents[1]
INPUTS=[
 'runtime/model-adapter/experiments/native-tts-broker.c',
 'runtime/model-adapter/experiments/native-tts-session-worker.cpp',
 'runtime/model-adapter/experiments/native-tts-ipc.h',
 'runtime/model-adapter/experiments/native-sdk-nominated-cache.hpp',
 'runtime/model-adapter/experiments/native-sdk-capabilities.hpp',
 'runtime/model-adapter/experiments/native-config-snapshot.hpp',
 'runtime/model-adapter/experiments/native-config-symbols.hpp',
 'hooks/xiaoai/session-owner.h','hooks/webd/shim225.c',
 'tools/build_native_tts_session_backend.py']

def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def call(*args):subprocess.run([str(arg) for arg in args],check=True)

def main(name):
 out=baseline.WORK/name
 assert out.parent==baseline.WORK and not out.exists(),'preserve prior evidence'
 before={source:sha(ROOT/source) for source in INPUTS}
 assert before[INPUTS[3]]=='fd8cb236cb1d36c9c355ad94b81ada885fd097515fddd8b05a733bdfb9f0c5a8'
 assert before[INPUTS[4]]=='92e42c86e74fb7945199130b6f504cee436aa1687d632721e0319b83272ea05e'
 with tempfile.TemporaryDirectory(prefix='lx06-tts-session-build-') as directory:
  td=Path(directory);tree=td/'root';call('unsquashfs','-q','-d',tree,baseline.IMAGE)
  assert sha(tree/'usr/lib/libaivs_sdk.so')==baseline.SDK_SHA
  sdk_symbols=subprocess.check_output(['arm-linux-gnueabihf-readelf','--dyn-syms','-W',str(tree/'usr/lib/libaivs_sdk.so')],text=True)
  assert re.search(r'\s104\s+OBJECT\s+GLOBAL\s+DEFAULT\s+\d+\s+_ZTVN4aivs6EngineE\s*$',sdk_symbols,re.M)
  relocations=subprocess.check_output(['arm-linux-gnueabihf-readelf','-r','-W',str(tree/'usr/lib/libaivs_sdk.so')],text=True)
  assert any('R_ARM_JUMP_SLOT' in line and '_ZN4aivs11Instruction5buildE' in line for line in relocations.splitlines())
  common=['-O2','-fPIE','-Wall','-Wextra','-Werror','-D_TIME_BITS=32','-D_FILE_OFFSET_BITS=32']
  call('arm-linux-gnueabihf-gcc','-std=c11',*common,'-Wno-unused-function','-Wno-misleading-indentation',
       '-c',ROOT/INPUTS[0],'-o',td/'broker.o')
  call('arm-linux-gnueabihf-g++','-std=c++14',*common,'-Wno-deprecated-declarations','-I'+str(baseline.VENDOR/'include'),
       '-c',ROOT/INPUTS[1],'-o',td/'worker.o')
  call('arm-linux-gnueabihf-gcc','-O2','-fPIE','-D_TIME_BITS=32','-D_FILE_OFFSET_BITS=32','-c',ROOT/'hooks/webd/shim225.c','-o',td/'shim.o')
  crt=Path('/usr/arm-linux-gnueabihf/lib');gcc=Path(subprocess.check_output(['arm-linux-gnueabihf-gcc','-print-file-name=crtbeginS.o'],text=True).strip()).parent
  start=[crt/'Scrt1.o',crt/'crti.o',gcc/'crtbeginS.o'];end=[gcc/'crtendS.o',crt/'crtn.o']
  linker=['-nostdlib','-pie','-Wl,--dynamic-linker,/lib/ld-linux-armhf.so.3','-Wl,-z,now,-z,relro',
          '-Wl,--unresolved-symbols=ignore-in-shared-libs','-Wl,-rpath-link,'+str(tree/'usr/lib'),'-Wl,-rpath-link,'+str(tree/'lib')]
  broker=td/'native-tts-broker';worker=td/'native-tts-session-worker'
  call('arm-linux-gnueabihf-gcc',*linker,*start,td/'broker.o',td/'shim.o',tree/'lib/libc.so.6',tree/'lib/libgcc_s.so.1','-lgcc',*end,'-o',broker)
  call('arm-linux-gnueabihf-g++',*linker,'-rdynamic',*start,td/'worker.o',td/'shim.o',tree/'usr/lib/libaivs_sdk.so',
       tree/'usr/lib/libstdc++.so.6',tree/'lib/libm.so.6',tree/'lib/libdl.so.2',tree/'lib/libpthread.so.0',
       tree/'lib/libc.so.6',tree/'lib/libgcc_s.so.1','-lgcc',*end,'-o',worker)
  records={}
  for binary in [broker,worker]:
   dynamic=subprocess.check_output(['arm-linux-gnueabihf-readelf','--dyn-syms','-W',str(binary)],text=True)
   assert not re.search(r'@GLIBC_2\.(?:2[6-9]|[3-9][0-9])\b',dynamic)
   needed=subprocess.check_output(['arm-linux-gnueabihf-readelf','-d','-W',str(binary)],text=True)
   if binary==broker:assert 'libaivs_sdk' not in needed
   else:assert re.search(r'GLOBAL\s+DEFAULT\s+(?!UND)\S+\s+_ZN4aivs11Instruction5buildE',dynamic)
   records[binary.name]=dict(sha256=sha(binary),bytes=binary.stat().st_size,glibc_225_compatible_symbols=True,
                            sdk_linked=binary==worker)
  assert before=={source:sha(ROOT/source) for source in INPUTS},'source changed during build'
  out.mkdir()
  for binary in [broker,worker]:(out/binary.name).write_bytes(binary.read_bytes())
  report=dict(inputs_sha256=before,binaries=records,sdk_sha256=baseline.SDK_SHA,
              sdk_base_vtable_bytes=104,sdk_instruction_build_jump_slot=True,
              build_only=True,engine_created=False,device_access=False,identity_read=False,
              cloud_request=False,protocol_execution_proven=False,
              protocol_header='native-tts-ipc.h: 32-byte LE LNT1 v1',image_sha256=sha(baseline.IMAGE))
  (out/'build-report.json').write_text(json.dumps(report,indent=2)+'\n')
  print(json.dumps(report,indent=2))

if __name__=='__main__':
 parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--output-name',required=True)
 main(parser.parse_args().output_name)

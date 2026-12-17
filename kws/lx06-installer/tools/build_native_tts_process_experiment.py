"""Build isolated SDK worker and run no-start Factory/register/release smoke.

Only synthetic configuration/ClientInfo is supplied. No speaker, real identity
or miio file is accessed. Network namespace and syscall tracing enforce the
boundary. Host qemu RSS/clone metrics are explicitly not native device RSS.
"""
from pathlib import Path
import argparse
import hashlib
import json
import os
import re
import shutil
import signal
import stat
import subprocess
import sys
import tempfile

ROOT=Path(__file__).resolve().parents[1]
WORK=ROOT/'build/rc24-native-tts-offline'
IMAGE=ROOT/'build/releases/LX06Installer-V20261031.1-rc22/official-ssh/root.squashfs'
VENDOR=WORK/'vendor/jsoncpp-1.8.4'
SDK_SHA='6ba3668e9fc39d5580bfd0ee79bee1b54e1f6ee76a13dee805a3c945e4a5eb45'
INPUTS=['runtime/model-adapter/experiments/native-tts-process.cpp',
        'runtime/model-adapter/experiments/native-config-snapshot.hpp',
        'runtime/model-adapter/experiments/native-config-symbols.hpp',
        'runtime/model-adapter/experiments/native-sdk-capabilities.hpp','hooks/webd/shim225.c']
NETWORK=re.compile(r'\b(?:socket|socketcall|socketpair|connect|bind|listen|accept|accept4|getsockname|getpeername|sendto|sendmsg|sendmmsg|recvfrom|recvmsg|recvmmsg|shutdown|getsockopt|setsockopt)\(')

def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def call(*args):subprocess.run([str(x) for x in args],check=True)

def main(name,preserve_debug_root=False):
 out=WORK/name;assert out.parent==WORK and not out.exists(),'preserve previous evidence'
 before={source:sha(ROOT/source) for source in INPUTS}
 assert before[INPUTS[3]]=='92e42c86e74fb7945199130b6f504cee436aa1687d632721e0319b83272ea05e'
 assert sha(IMAGE)==json.loads((IMAGE.parent/'firmware.json').read_text())['sha256']
 vendor=json.loads((VENDOR/'provenance.json').read_text())
 for source,meta in vendor['files'].items():assert sha(VENDOR/source)==meta['sha256']
 with tempfile.TemporaryDirectory(prefix='lx06-independent-tts-smoke-') as directory:
  td=Path(directory);tree=td/'root';call('unsquashfs','-q','-d',tree,IMAGE)
  assert sha(tree/'usr/lib/libaivs_sdk.so')==SDK_SHA
  sdk_symbols=subprocess.check_output(['arm-linux-gnueabihf-readelf','--dyn-syms','-W',str(tree/'usr/lib/libaivs_sdk.so')],text=True)
  assert re.search(r'\s104\s+OBJECT\s+GLOBAL\s+DEFAULT\s+\d+\s+_ZTVN4aivs6EngineE\s*$',sdk_symbols,re.M),'base Engine table extent changed'
  relocations=subprocess.check_output(['arm-linux-gnueabihf-readelf','-r','-W',str(tree/'usr/lib/libaivs_sdk.so')],text=True)
  build_jump=any('R_ARM_JUMP_SLOT' in line and '_ZN4aivs11Instruction5buildE' in line for line in relocations.splitlines())
  assert build_jump,'SDK no longer exposes the audited build PLT relocation'
  call('arm-linux-gnueabihf-g++','-std=c++14','-O2','-fPIE','-Wall','-Wextra','-Werror','-Wno-deprecated-declarations',
       '-D_TIME_BITS=32','-D_FILE_OFFSET_BITS=32','-I'+str(VENDOR/'include'),'-c',ROOT/INPUTS[0],'-o',td/'worker.o')
  call('arm-linux-gnueabihf-gcc','-O2','-fPIE','-D_TIME_BITS=32','-D_FILE_OFFSET_BITS=32','-c',ROOT/INPUTS[4],'-o',td/'shim.o')
  crt=Path('/usr/arm-linux-gnueabihf/lib');gcc=Path(subprocess.check_output(['arm-linux-gnueabihf-gcc','-print-file-name=crtbeginS.o'],text=True).strip()).parent
  binary=td/'native-tts-process'
  call('arm-linux-gnueabihf-g++','-nostdlib','-pie','-rdynamic','-Wl,--dynamic-linker,/lib/ld-linux-armhf.so.3',
       '-Wl,-z,now,-z,relro','-Wl,--unresolved-symbols=ignore-in-shared-libs',
       '-Wl,-rpath-link,'+str(tree/'usr/lib'),'-Wl,-rpath-link,'+str(tree/'lib'),
       crt/'Scrt1.o',crt/'crti.o',gcc/'crtbeginS.o',td/'worker.o',td/'shim.o',tree/'usr/lib/libaivs_sdk.so',
       tree/'usr/lib/libstdc++.so.6',tree/'lib/libm.so.6',tree/'lib/libdl.so.2',tree/'lib/libpthread.so.0',
       tree/'lib/libc.so.6',tree/'lib/libgcc_s.so.1','-lgcc',gcc/'crtendS.o',crt/'crtn.o','-o',binary)
  dynamic=subprocess.check_output(['arm-linux-gnueabihf-readelf','--dyn-syms','-W',str(binary)],text=True)
  assert not re.search(r'@GLIBC_2\.(?:2[6-9]|[3-9][0-9])\b',dynamic)
  assert re.search(r'GLOBAL\s+DEFAULT\s+(?!UND)\S+\s+_ZN4aivs11Instruction5buildE',dynamic)
  assert before=={source:sha(ROOT/source) for source in INPUTS},'source changed during compilation'
  out.mkdir();(out/binary.name).write_bytes(binary.read_bytes())
  shutil.copyfile(shutil.which('qemu-arm-static'),tree/'qemu-arm-static');(tree/'qemu-arm-static').chmod(0o755)
  (tree/'tmp').mkdir(exist_ok=True);(tree/'dev').mkdir(exist_ok=True);(tree/'dev/null').touch(mode=0o666)
  shutil.copyfile(binary,tree/'tmp/worker');(tree/'tmp/worker').chmod(0o755)
  fixture=dict(schema=1,sdk_sha256=SDK_SHA,factory_type=2,config=[],
               client=dict(device_id='offline-device',network='WIFI',engine_id='offline-engine'))
  trace=td/'syscalls.txt';metrics=td/'host-metrics.json'
  # This fresh helper measures only its test child, rather than inheriting the
  # compiler's process-wide RUSAGE_CHILDREN high-water mark. /usr/bin/time is
  # optional on the development host and must not block an ABI smoke check.
  metric_helper=td/'measure-child.py'
  metric_helper.write_text('''import json,resource,subprocess,sys,time
started=time.monotonic()
child=subprocess.run(sys.argv[2:])
usage=resource.getrusage(resource.RUSAGE_CHILDREN)
with open(sys.argv[1], 'w') as stream:
 json.dump(dict(max_rss_kib=usage.ru_maxrss,elapsed_seconds=time.monotonic()-started,
                child_exit_code=child.returncode), stream)
sys.exit(child.returncode if child.returncode >= 0 else 128-child.returncode)
''')
  command=[sys.executable,str(metric_helper),str(metrics),'unshare','--net','strace','-f','-qq',
           '-e','trace=network,clone,clone3,openat','-o',str(trace),'chroot',str(tree),
           '/qemu-arm-static','/tmp/worker','--factory-smoke','/usr/lib/libaivs_sdk.so']
  timed_out=False
  process=subprocess.Popen(command,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,
                           env=dict(PATH='/usr/sbin:/usr/bin:/sbin:/bin',LANG='C'),
                           start_new_session=True)
  try:
   stdout,stderr=process.communicate(json.dumps(fixture).encode(),timeout=30)
   result=subprocess.CompletedProcess(command,process.returncode,stdout,stderr)
  except subprocess.TimeoutExpired:
   timed_out=True
   # Kill only the private session created above. Killing the metric wrapper
   # alone can strand strace/qemu and turn a failed probe into a host leak.
   try:os.killpg(process.pid,signal.SIGKILL)
   except ProcessLookupError:pass
   stdout,stderr=process.communicate()
   result=subprocess.CompletedProcess(command,124,stdout,stderr)
  raw_trace=trace.read_text() if trace.exists() else ''
  network=[line for line in raw_trace.splitlines() if NETWORK.search(line)]
  credential_access='/data/miio/' in raw_trace
  events=[];json_ok=True
  for line in result.stdout.splitlines():
   try:events.append(json.loads(line))
   except ValueError:json_ok=False
  smoke_results=[item for item in events if isinstance(item,dict) and item.get('type')=='factory_smoke_result']
  smoke_contract=(len(smoke_results)==1 and smoke_results[0].get('passed') is True and
                  smoke_results[0].get('start_called') is False and smoke_results[0].get('post_called') is False and
                  smoke_results[0].get('engine_released') is True and smoke_results[0].get('engine_reclaimed') is True)
  stats=metrics.read_text() if metrics.exists() else ''
  host_metrics=json.loads(stats) if stats else {}
  report=dict(source_inputs_sha256=before,binary_sha256=sha(binary),sdk_sha256=SDK_SHA,
              source_kind='independent_process_factory_smoke',snapshot_synthetic=True,
              sdk_base_vtable_symbol_bytes=104,sdk_instruction_build_jump_slot=True,
              native_sdk_internal_interposition_observed=False,
              stock_glibc_225=True,network_namespace_isolated=True,network_syscalls=len(network),
              credential_file_open_attempts=credential_access,device_access=False,engine_start_allowed=False,
              engine_post_allowed=False,exit_code=result.returncode,timed_out=timed_out,valid_jsonl=json_ok,
              factory_smoke_result_contract=smoke_contract,
              events=events,qemu_host_max_rss_kib=host_metrics.get('max_rss_kib'),
              qemu_host_elapsed_seconds=host_metrics.get('elapsed_seconds'),
              timeout_cleanup='private process group SIGKILL then communicate/reap',
              qemu_host_clone_invocations=sum(bool(re.search(r'\bclone3?\(',line)) for line in raw_trace.splitlines()),
              measurement_limit='RSS/clones include host qemu; not native LX06 memory/thread measurements.',
              config_lifetime='Research keepalive until isolated process exit; no invented Config destructor.')
  (out/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
  (out/'stdout.jsonl').write_bytes(result.stdout);(out/'stderr.txt').write_bytes(result.stderr)
  (out/'syscalls.txt').write_text(raw_trace);(out/'host-metrics.json').write_text(stats)
  if preserve_debug_root:
   # This input is synthetic. Never extend debug-root retention to a real
   # exported speaker snapshot; those must remain in a protected local pipe.
   def skip_special_nodes(directory,names):
    return [name for name in names if not (
        stat.S_ISREG((Path(directory)/name).lstat().st_mode) or
        stat.S_ISDIR((Path(directory)/name).lstat().st_mode) or
        stat.S_ISLNK((Path(directory)/name).lstat().st_mode))]
   shutil.copytree(tree,out/'debug-root',symlinks=True,ignore=skip_special_nodes)
   (out/'synthetic-snapshot.json').write_text(json.dumps(fixture)+'\n')
   (out/'debug-root-policy.txt').write_text(
       'Synthetic identity only. Preserved for offline debugger reproduction.\n'
       'Run under unshare --net. Debugger socket syscalls are debugging-only,\n'
       'not the zero-network-syscall proof in report.json.\n')
  print(json.dumps(report,ensure_ascii=False,indent=2))
  assert not network and not credential_access,'unexpected network/credential operation; evidence preserved'
  assert result.returncode==0 and json_ok and smoke_contract,'Factory smoke failed; evidence preserved'

if __name__=='__main__':
 parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--output-name',default='process-factory-smoke')
 parser.add_argument('--preserve-debug-root',action='store_true',help='Keep synthetic-only rootfs for offline debugging.')
 args=parser.parse_args();main(args.output_name,args.preserve_debug_root)

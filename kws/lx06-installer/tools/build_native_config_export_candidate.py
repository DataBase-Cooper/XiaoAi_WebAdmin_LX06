"""Offline build/load check for the read-only config snapshot combined hook.

Writes a new candidate directory. Does not access a speaker or create/start an
Engine. Its load check runs only the existing Event JSON roundtrip under qemu,
with both experiment environment switches absent and network namespace empty.
"""
from pathlib import Path
import hashlib
import json
import re
import shutil
import subprocess
import tempfile
from prepare_native_url_asr_snapshot import transformed

ROOT=Path(__file__).resolve().parents[1]
WORK=ROOT/'build/rc24-native-tts-offline'
OUT=WORK/'snapshot-export-candidate'
IMAGE=ROOT/'build/releases/LX06Installer-V20261031.1-rc22/official-ssh/root.squashfs'
VENDOR=WORK/'vendor/jsoncpp-1.8.4'
INPUTS=['hooks/xiaoai/experiments/native-config-export-probe.cc',
        'hooks/xiaoai/experiments/native-config-export-client.c',
        'hooks/xiaoai/experiments/native-url-asr-baseline.inc',
        'hooks/xiaoai/control-asr-probe.cc',
        'runtime/model-adapter/experiments/native-config-snapshot.hpp',
        'runtime/model-adapter/experiments/native-config-symbols.hpp',
        'runtime/doubao/src/json.c','hooks/webd/shim225.c']


def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def call(*args):subprocess.run([str(x) for x in args],check=True)


def main():
 assert not OUT.exists(),'preserve previous candidate'
 assert (ROOT/INPUTS[2]).read_text()==transformed()
 provenance=json.loads((VENDOR/'provenance.json').read_text())
 for name,meta in provenance['files'].items():assert sha(VENDOR/name)==meta['sha256']
 assert sha(IMAGE)==json.loads((IMAGE.parent/'firmware.json').read_text())['sha256']
 with tempfile.TemporaryDirectory(prefix='lx06-config-export-build-') as directory:
  td=Path(directory);tree=td/'root';call('unsquashfs','-q','-d',tree,IMAGE)
  assert sha(tree/'usr/lib/libaivs_sdk.so')=='6ba3668e9fc39d5580bfd0ee79bee1b54e1f6ee76a13dee805a3c945e4a5eb45'
  assert sha(tree/'usr/bin/mico_aivs_lab')=='e7d03a1ddc5cd95caabfe6b87b0114236d2f54de07fd66b4e1f738252132f606'
  call('arm-linux-gnueabihf-g++','-std=c++14','-O2','-fPIC','-Wall','-Wextra','-Werror',
       '-Wno-deprecated-declarations','-D_GNU_SOURCE','-D_TIME_BITS=32','-D_FILE_OFFSET_BITS=32',
       '-I'+str(VENDOR/'include'),'-c',ROOT/INPUTS[0],'-o',td/'probe.o')
  for name,source in [('json',INPUTS[6]),('shim',INPUTS[7])]:
   call('arm-linux-gnueabihf-gcc','-O2','-fPIC','-D_TIME_BITS=32','-D_FILE_OFFSET_BITS=32','-c',ROOT/source,'-o',td/(name+'.o'))
  call('arm-linux-gnueabihf-gcc','-std=c11','-O2','-fPIE','-Wall','-Wextra','-Werror',
       '-D_TIME_BITS=32','-D_FILE_OFFSET_BITS=32','-c',ROOT/INPUTS[1],'-o',td/'client.o')
  crt=Path('/usr/arm-linux-gnueabihf/lib')
  gcc=Path(subprocess.check_output(['arm-linux-gnueabihf-gcc','-print-file-name=crtbeginS.o'],text=True).strip()).parent
  binary=td/'native-config-export-probe.so';client=td/'native-config-export-client'
  libraries=[tree/'usr/lib/libaivs_sdk.so',tree/'usr/lib/libstdc++.so.6',tree/'lib/libm.so.6',
             tree/'lib/libdl.so.2',tree/'lib/libpthread.so.0',tree/'lib/libc.so.6',tree/'lib/libgcc_s.so.1']
  call('arm-linux-gnueabihf-g++','-shared','-nostdlib','-Wl,-z,relro,-z,now',
       '-Wl,--unresolved-symbols=ignore-in-shared-libs','-Wl,-rpath-link,'+str(tree/'usr/lib'),
       '-Wl,-rpath-link,'+str(tree/'lib'),crt/'crti.o',gcc/'crtbeginS.o',td/'probe.o',td/'json.o',td/'shim.o',
       *libraries,'-lgcc',gcc/'crtendS.o',crt/'crtn.o','-o',binary)
  call('arm-linux-gnueabihf-gcc','-nostdlib','-pie','-Wl,--dynamic-linker,/lib/ld-linux-armhf.so.3',
       crt/'Scrt1.o',crt/'crti.o',gcc/'crtbeginS.o',td/'client.o',td/'shim.o',tree/'lib/libc.so.6',
       tree/'lib/libgcc_s.so.1','-lgcc',gcc/'crtendS.o',crt/'crtn.o','-o',client)
  symbols={}
  for path in [binary,client]:
   symbols[path.name]=subprocess.check_output(['arm-linux-gnueabihf-readelf','--dyn-syms','-W',str(path)],text=True)
   assert not re.search(r'@GLIBC_2\.(?:2[6-9]|[3-9][0-9])\b',symbols[path.name])
  shutil.copyfile(shutil.which('qemu-arm-static'),tree/'qemu-arm-static');(tree/'qemu-arm-static').chmod(0o755)
  (tree/'tmp').mkdir(exist_ok=True);(tree/'dev').mkdir(exist_ok=True);(tree/'dev/null').touch(mode=0o666)
  for original,name in [(binary,'snapshot.so'),(WORK/'results-verified-net/aivs-event-roundtrip-armhf','event-test')]:
   shutil.copyfile(original,tree/'tmp'/name);(tree/'tmp'/name).chmod(0o755)
  fixture=dict(header=dict(id='offline-snapshot-preload',namespace='SpeechSynthesizer',name='Synthesize'),
               payload=dict(text='离线加载验证。',tts=dict(codec='MP3',audio_type='URL',lang='zh-CN'),need_avatar=False))
  trace=td/'preload.network.txt'
  result=subprocess.run(['unshare','--net','strace','-f','-qq','-e','trace=network','-o',str(trace),
                         'chroot',str(tree),'/qemu-arm-static','-E','LD_PRELOAD=/tmp/snapshot.so','/tmp/event-test','/usr/lib/libaivs_sdk.so'],
                        input=json.dumps(fixture,ensure_ascii=False).encode(),capture_output=True,
                        env=dict(PATH='/usr/sbin:/usr/bin:/sbin:/bin',LANG='C.UTF-8'),timeout=20)
  assert result.returncode==0,result.stderr.decode(errors='replace')
  assert json.loads(result.stdout)==fixture
  assert not re.search(r'^\d+\s+[A-Za-z_][A-Za-z_0-9]*\(',trace.read_text(),re.M),trace.read_text()
  OUT.mkdir()
  for path in [binary,client]:(OUT/path.name).write_bytes(path.read_bytes())
  (OUT/'preload.network.txt').write_text(trace.read_text())
  report=dict(sources={name:sha(ROOT/name) for name in INPUTS},binary_sha256=sha(binary),client_sha256=sha(client),
              stock_image_sha256=sha(IMAGE),loaded_under_qemu_only=True,loaded_on_speaker=False,
              network_syscalls=0,engine_created=False,engine_started=False,device_access=False,
              credential_reads=False,release_image_changed=False,preload_event_roundtrip=True,
              glibc_symbol_ceiling='2.25',enable='LX06_NATIVE_CONFIG_EXPORT=1',
              ipc='/tmp/lx06-native-sdk-snapshot.sock',protocol='root peer, one S, one <=96KiB JSON snapshot per process',
              limitations=['Controlled idle snapshot only; shared_ptr lifetime does not prove atomic multi-key capture.',
                           'SDK output suppression briefly redirects process-wide stdout/stderr during the one export.',
                           'Guard or export failure is fail-closed with no automatic retry; stale socket cleanup belongs to controller.'])
  (OUT/'build-report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
  print(json.dumps(report,ensure_ascii=False,indent=2))


if __name__=='__main__':main()

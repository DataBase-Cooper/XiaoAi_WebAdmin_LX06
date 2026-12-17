"""Stock-glibc-2.25 ARM offline build of an isolated framed-v2 candidate.

Never loads the official SDK, contacts a service, operates a device or builds
an installer. QEMU fixtures measure ABI/byte order, not target CPU or latency.
"""
from pathlib import Path
import argparse
import json
import os
import re
import shutil
import subprocess
import tempfile

import build_account_mic_frame_experiment as build
from test_account_mic_frame_experiment import command

ROOT=build.ROOT
BASE=build.BASE
IMAGE=ROOT/'build/releases/LX06Installer-V20261031.1-rc22/official-ssh/root.squashfs'
COMMIT='532ab666c20d3cfda38bca63abbb0f152706c369'


def main(candidate,output_name):
    candidate=Path(candidate).resolve();manifest=json.loads((candidate/'generation-report.json').read_text())
    assert manifest['passed'] and manifest['production_sources_unchanged']
    for name,digest in manifest['generated'].items():assert build.sha(candidate/name)==digest
    assert build.sha(IMAGE)==json.loads((IMAGE.parent/'firmware.json').read_text())['sha256']
    if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,79}',output_name) or (BASE/output_name).exists():
        raise ValueError('Use a new immutable output directory name')
    assert os.geteuid()==0,'Stock ABI fixture needs local chroot, never a device'
    out=BASE/output_name;out.mkdir();source=candidate/'src';common=source/'runtime/common'
    vendor=BASE/('libfvad-'+COMMIT)
    pinned=json.loads((ROOT/'runtime/model-adapter/experiments/libfvad-source-manifest.json').read_text())
    for name,item in pinned['files'].items():assert build.sha(vendor/name)==item['sha256']
    before={name:build.sha(ROOT/name) for name in build.ORIGINALS}
    report={'scope':'stock ARM32/glibc2.25 isolated offline framed-v2 build','passed':False,
            'candidate':candidate.name,'actual_device':False,'official_sdk_loaded':False,
            'cloud_requests':0,'arm_cpu_measured':False,'acoustic_accuracy_measured':False,
            'source_image_sha256':build.sha(IMAGE),'original_sha256_before':before,'fixtures':{}}
    shutil.copyfile(Path(__file__),out/Path(__file__).name)
    try:
        with tempfile.TemporaryDirectory(prefix='mfv2-arm-') as temporary:
            temp=Path(temporary);tree=temp/'root'
            command(['unsquashfs','-q','-d',tree,IMAGE],timeout=180)
            # Match inherited GNU/POSIX shim feature visibility. Independent
            # modules are separately built with strict C11 host warnings.
            flags=['-std=gnu11','-O2','-fPIE','-fstack-usage','-D_TIME_BITS=32','-D_FILE_OFFSET_BITS=32',
                   '-Werror=implicit-function-declaration','-I'+str(common),
                   '-I'+str(source/'hooks/xiaoai'),'-I'+str(vendor/'include')]
            objects=out/'objects';objects.mkdir();cache={}
            def compile_file(path,name,extra=()):
                obj=objects/(name+'.o')
                command(['arm-linux-gnueabihf-gcc',*flags,*extra,'-c',path,'-o',obj])
                return obj
            library=[]
            for path in sorted((vendor/'src').rglob('*.c')):
                name=path.relative_to(vendor/'src').as_posix().replace('/','_')
                library.append(compile_file(path,'vendor-'+name))
            for name,path in [('qev',common/'question-endpoint-vad.c'),('asr',common/'control_asr.c'),
                              ('json',source/'runtime/doubao/src/json.c'),('text',source/'runtime/doubao/src/text_match.c'),
                              ('shim',source/'hooks/webd/shim225.c'),('reader',source/'hooks/xiaoai/processed-mic-read.c'),
                              ('voice',source/'runtime/model-adapter/model-voice.c')]:
                cache[name]=compile_file(path,name)
            # Object only: the tap's native bridge symbols must later be linked
            # into the owner's reviewed combination hook; not a loadable hook.
            cache['tap_object_only']=compile_file(source/'hooks/xiaoai/processed-mic-tap.c','tap-object-only',['-fPIC'])
            crt=Path('/usr/arm-linux-gnueabihf/lib')
            gcc=Path(command(['arm-linux-gnueabihf-gcc','-print-file-name=crtbeginS.o']).stdout.strip()).parent
            core=[tree/'lib/libm.so.6',tree/'lib/libc.so.6',tree/'lib/libgcc_s.so.1']
            def link(name,parts,extra=(),opus=False):
                target=out/name
                libs=([tree/'usr/lib/libopus.so.0.6.1'] if opus else [])+core
                command(['arm-linux-gnueabihf-gcc','-nostdlib','-pie','-Wl,--dynamic-linker,/lib/ld-linux-armhf.so.3',
                    '-Wl,-z,now,-z,relro','-Wl,--unresolved-symbols=ignore-in-shared-libs',
                    crt/'Scrt1.o',crt/'crti.o',gcc/'crtbeginS.o',*parts,*extra,*libs,'-lgcc',
                    gcc/'crtendS.o',crt/'crtn.o','-o',target])
                command(['arm-linux-gnueabihf-strip','--strip-unneeded',target])
                symbols=command(['arm-linux-gnueabihf-readelf','--dyn-syms','-W',target]).stdout
                assert not re.search(r'@GLIBC_2\.(?:2[6-9]|[3-9][0-9])\b',symbols)
                (out/(name+'-dynsyms.txt')).write_text(symbols)
                return target
            reader=link('processed-mic-read-v2',[cache['reader'],cache['shim']])
            voice=link('model-voice-v2',[cache['voice'],cache['asr'],cache['qev'],cache['json'],cache['text'],cache['shim'],*library],opus=True)
            qev_test=compile_file(common/'question-endpoint-vad.c','qev-test',['-DQEV_HOST_TEST'])
            fixture=compile_file(ROOT/'tools/fixtures/question-endpoint-vad-fixture.c','qev-fixture',['-DQEV_HOST_TEST'])
            endpoint=link('qev-boundary',[qev_test,fixture,cache['shim'],*library],['-Wl,--wrap=malloc','-Wl,--wrap=calloc'])
            asr_fixture=compile_file(ROOT/'tools/fixtures/account-mic-asr-v2-fixture.c','asr-fixture')
            shared=link('asr-boundary',[asr_fixture,cache['qev'],cache['json'],cache['shim'],*library],
                        ['-Wl,--wrap=fvad_process'],opus=True)
            qemu=tree/'qemu-arm-static';shutil.copyfile(shutil.which('qemu-arm-static'),qemu);qemu.chmod(0o755)
            (tree/'tmp').mkdir(exist_ok=True)
            for name,binary,args in [('reader_protocol',reader,['--protocol']),('voice_protocol',voice,['--mic-protocol']),
                                     ('qev_boundary',endpoint,[]),('shared_asr',shared,[])]:
                target=tree/'tmp'/binary.name;shutil.copyfile(binary,target);target.chmod(0o755)
                trace=out/(name+'-network.strace')
                result=command(['unshare','--net','strace','-f','-e','trace=network','-o',trace,
                                'chroot',tree,'/qemu-arm-static','/tmp/'+binary.name,*args],timeout=60,
                               env=dict(PATH='/usr/sbin:/usr/bin:/sbin:/bin',LANG='C'))
                traffic=trace.read_text();assert not re.search(r'\bAF_INET6?\b',traffic)
                if name.endswith('_protocol'):assert result.stdout.strip()=='LXA2/2';item={'passed':True}
                else:item=json.loads(result.stdout);assert item['passed']
                report['fixtures'][name]=dict(**item,internet_socket_syscalls=0)
            stack=[]
            for path in objects.glob('*.su'):
                for line in path.read_text().splitlines():
                    name,n,kind=line.split('\t');stack.append({'function':name,'bytes':int(n),'kind':kind})
            (out/'stack-usage.json').write_text(json.dumps(stack,indent=2)+'\n')
            report['binaries']={path.name:{'bytes':path.stat().st_size,'sha256':build.sha(path)} for path in [reader,voice,endpoint,shared]}
            report['tap_built_object_only']=True
            report['stock_glibc_225']=True;report['passed']=True
    except Exception as exc:
        report['failure']=str(exc);raise
    finally:
        after={name:build.sha(ROOT/name) for name in build.ORIGINALS}
        report['original_sha256_after']=after;report['production_sources_unchanged']=before==after
        if before!=after:report['passed']=False
        report['files']={p.relative_to(out).as_posix():{'sha256':build.sha(p),'bytes':p.stat().st_size}
                         for p in sorted(out.rglob('*')) if p.is_file()}
        (out/'report.json').write_text(json.dumps(report,indent=2)+'\n')
    if not report['passed']:raise AssertionError('Offline ARM boundary failure')
    print(json.dumps({k:v for k,v in report.items() if k not in {'files','original_sha256_before','original_sha256_after'}}))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--candidate',required=True);parser.add_argument('--output-name',required=True)
    args=parser.parse_args();main(args.candidate,args.output_name)

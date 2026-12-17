"""Composable native-output revocation candidate; never deploys or edits defaults.

Generate from the existing native-account voice source and optionally compose
the frozen QUESTION empty-FINAL tail. The numeric READY contract is independent
of capture notifications: current capture-only supervisors must not publish it.
"""
from pathlib import Path
import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import tempfile

import build_native_account_voice_experiment as native
import build_question_rollover_experiment as rollover

ROOT=native.ROOT
HEADER=native.ADAPTER/'experiments/native-voice-readiness.h'


def candidate_source(original):
    return compose_native_source(native.candidate_source(original))


def compose_native_source(source):
    def change(old,new,label):
        nonlocal source
        source=native.replace_once(source,old,new,'native revoke: '+label)
    change('#include <sys/resource.h>\n',
           '#include <sys/resource.h>\n#include "experiments/native-voice-readiness.h"\n','readiness header')
    change('int speaking,uint64_t active,int is_greeting){',
           'int speaking,uint64_t active,int is_greeting,int native_reply){','route-owned spawn')
    change("   if(!is_greeting&&native[0]=='/')audio=native;",
           "   if(native_reply&&!is_greeting&&native[0]=='/')audio=native;",'native helper only for pinned reply')
    change(' int native_tts=env("LX06_NATIVE_TTS_AUDIO","")[0]==\'/\';\n'
           ' if(native_tts){stream_tts=1;tts_yield=0;smooth=0;}\n',
           ' int stock_stream_tts=stream_tts,stock_tts_yield=tts_yield,stock_smooth=smooth;\n'
           ' int native_configured=env("LX06_NATIVE_TTS_AUDIO","")[0]==\'/\',native_tts=0;\n'
           ' struct nvr_guard native_guard;nvr_guard_init(&native_guard,env("LX06_NATIVE_TTS_STATE_DIR",""));\n',
           'stock policy retained independently')
    change('   int phase_stream_tts=stream_tts&&(!native_tts||active!=greeting_generation);',
           '   int phase_stream_tts=stream_tts&&(!native_configured||active!=greeting_generation);',
           'configured native greeting retains legacy cache path')
    priority=' if(tts_yield && lx06_control_asr_tts_priority_enable(asr)!=1){tts_yield=0;note("TTS priority unavailable; recognition retained");}\n'
    change(priority,priority+' stock_tts_yield=tts_yield;\n','fallback retains validated stock priority policy')
    for before in (
        'spawn(&job,wav,argv[1],argv[2],argv[3],3,active,active==greeting_generation)',
        'spawn(&job,speech,argv[1],argv[2],argv[3],4,active,active==greeting_generation)',
        'spawn(&synth,speech,argv[1],argv[2],argv[3],phase_stream_tts?5:2,active,active==greeting_generation)',
        'spawn(&net,input,argv[1],argv[2],argv[3],0,active,active==greeting_generation)',
    ):
        change(before,before[:-1]+',native_tts)','explicit per-reply route '+before.split(',')[0])
    change('  int64_t now=lk_now_ms();\n  retire_poll(0);\n',
           '  int64_t now=lk_now_ms();\n  retire_poll(0);\n'
           '  /* Revocation is independent of text/control matching. A decoder\n'
           '   * may already possess its URL; only stopping our owned output\n'
           '   * groups can revoke that audio after the broker disappears. */\n'
           '  if(native_tts&&phase&&active!=greeting_generation&&\n'
           '     !nvr_guard_check(&native_guard,(uint64_t)now,0)){\n'
           '   uint64_t old=active;++generation;active=0;\n'
           '   cancel(&job);cancel(&synth);cancel(&net);unlink(wav);unlink(speech);unlink(input);\n'
           '   prepared=0;stream_start_pending=0;phase=0;received=1;played_first=0;offset=0;\n'
           '   answer[0]=question[0]=next_question[0]=pending[0]=streaming_text[0]=0;\n'
           '   memset(&stream,0,sizeof(stream));chunk_since=0;play_chunks=0;play_started=play_ended=0;\n'
           '   native_tts=0;stream_tts=stock_stream_tts;tts_yield=stock_tts_yield;smooth=stock_smooth;\n'
           '   last=now;echo_until=now+5000;\n'
           '   /* Preserve QUESTION ASR, its live utterance, session and confirmed\n'
           '    * history. Never replay this POST/text through the stock helper. */\n'
           '   fprintf(stderr,"{\\"type\\":\\"native_voice_revoke\\",\\"version\\":1,\\"at_ms\\":%llu,\\"old_generation\\":%llu,\\"generation\\":%llu,\\"reason\\":%u}\\n",\n'
           '    (unsigned long long)now,(unsigned long long)old,(unsigned long long)generation,native_guard.reason);\n'
           '   lx06_dialog_light(LX06_LIGHT_INTERRUPTED);lx06_dialog_light(LX06_LIGHT_LISTENING);\n'
           '  }\n',
           'revoke before ASR and output work')
    change('  if(!phase&&next_question[0]){\n',
           '  if(!phase&&next_question[0]){\n'
           '   /* Only this complete NEW question selects a transport. An active\n'
           '    * revoked session stays stock even if its marker reappears. */\n'
           '   native_tts=native_configured&&nvr_guard_begin(&native_guard,(uint64_t)now);\n'
           '   stream_tts=native_tts?1:stock_stream_tts;tts_yield=native_tts?0:stock_tts_yield;smooth=native_tts?0:stock_smooth;\n',
           'select only at new complete question')
    return source


def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main(args):
    assert os.geteuid()==0,'stock ARM verification requires build-host root'
    out=native.BASE/args.output_name
    assert out.parent==native.BASE and not out.exists(),'preserve previous evidence'
    inputs=[native.SOURCE,rollover.ASR,HEADER,Path(__file__),Path(native.__file__),Path(rollover.__file__),
            ROOT/'tools/test_native_voice_revocation_experiment.py']
    before={str(p.relative_to(ROOT)):sha(p) for p in inputs}
    assert sha(native.IMAGE)==json.loads((native.IMAGE.parent/'firmware.json').read_text())['sha256']
    out.mkdir();source=out/'model-voice-native-revocation.c';source.write_text(candidate_source(native.SOURCE.read_text()))
    asr=out/'control-asr-rollover.c';asr.write_text(rollover.candidate_asr(rollover.ASR.read_text()))
    tests=subprocess.run(['unshare','--net','python3',str(ROOT/'tools/test_native_voice_revocation_experiment.py')],capture_output=True,text=True,timeout=180)
    (out/'host-fixtures.log').write_text(tests.stdout+tests.stderr)
    assert tests.returncode==0,'host fixtures failed; evidence retained'
    summary=json.loads(tests.stdout.splitlines()[-1]);assert summary['passed']
    with tempfile.TemporaryDirectory(prefix='native-voice-revocation-') as temporary:
        temp=Path(temporary);tree=temp/'root'
        native.call(['unsquashfs','-q','-d',tree,native.IMAGE],stdout=subprocess.DEVNULL)
        flags=['-O2','-fPIE','-D_TIME_BITS=32','-D_FILE_OFFSET_BITS=32','-Werror=implicit-function-declaration',
               '-iquote',native.ADAPTER,'-iquote',ROOT/'runtime/common']
        objects=[]
        for i,path in enumerate([source,asr,ROOT/'runtime/doubao/src/json.c',ROOT/'runtime/doubao/src/text_match.c',ROOT/'hooks/webd/shim225.c']):
            obj=temp/(str(i)+'.o');objects.append(obj);native.call(['arm-linux-gnueabihf-gcc',*flags,'-c',path,'-o',obj])
        crt=Path('/usr/arm-linux-gnueabihf/lib')
        gcc=Path(subprocess.check_output(['arm-linux-gnueabihf-gcc','-print-file-name=crtbeginS.o'],text=True).strip()).parent
        binary=out/'model-voice-native-revocation'
        native.call(['arm-linux-gnueabihf-gcc','-nostdlib','-pie','-Wl,--dynamic-linker,/lib/ld-linux-armhf.so.3',
                     '-Wl,-z,now,-z,relro','-Wl,--unresolved-symbols=ignore-in-shared-libs',crt/'Scrt1.o',crt/'crti.o',gcc/'crtbeginS.o',
                     *objects,tree/'usr/lib/libopus.so.0.6.1',tree/'lib/libm.so.6',tree/'lib/libc.so.6',tree/'lib/libgcc_s.so.1',
                     '-lgcc',gcc/'crtendS.o',crt/'crtn.o','-o',binary])
        symbols=subprocess.check_output(['arm-linux-gnueabihf-readelf','--dyn-syms','-W',str(binary)],text=True)
        assert not re.search(r'@GLIBC_2\.(?:2[6-9]|[3-9][0-9])\b',symbols)
        (out/'dynsyms.txt').write_text(symbols)
        shutil.copyfile(shutil.which('qemu-arm-static'),tree/'qemu-arm-static');(tree/'qemu-arm-static').chmod(0o755)
        (tree/'tmp').mkdir(exist_ok=True);shutil.copyfile(binary,tree/'tmp/voice');(tree/'tmp/voice').chmod(0o755)
        trace=out/'arm-noargs-network.txt'
        result=subprocess.run(['unshare','--net','strace','-f','-qq','-e','trace=network','-o',str(trace),
                               'chroot',str(tree),'/qemu-arm-static','/tmp/voice'],capture_output=True,timeout=10)
        assert result.returncode==2 and not result.stdout and not result.stderr
        assert not re.search(r'^\d+\s+[A-Za-z_][A-Za-z_0-9]*\(',trace.read_text(),re.M)
    assert before=={str(p.relative_to(ROOT)):sha(p) for p in inputs},'input changed'
    report=dict(kind='isolated_native_voice_revocation',binary_sha256=sha(binary),binary_bytes=binary.stat().st_size,
                generated_voice_sha256=sha(source),generated_asr_sha256=sha(asr),inputs=before,host_fixtures=summary,
                check_interval_ms=25,existing_TERM_grace_ms=80,stock_glibc_225=True,arm_noargs_network_syscalls=0,
                production_changed=False,device_accessed=False,cloud_requests=0,post_replay=False,
                ready_requires_real_capability=True,current_capture_supervisor_ready=False,
                limitations=['Host process fixtures are not acoustic or physical mute timing acceptance.',
                             'Twenty-five-millisecond file/proc checks need real-device load measurement.',
                             'Current capture-only supervisor must not publish this readiness marker.'])
    (out/'report.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--output-name',required=True)
    main(parser.parse_args())

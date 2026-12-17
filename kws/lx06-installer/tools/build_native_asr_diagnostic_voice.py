"""Build a separate numeric-only QUESTION ASR diagnostic voice.

The native TTS voice source is byte-identical to the 614c candidate's generated
source. Only an independently generated control_asr.c gains observations; its
recognition, queue, endpoint and cancellation decisions are unchanged.
No accounts/device/cloud are accessed. Never overwrite prior build evidence.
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

ROOT=Path(__file__).resolve().parents[1]
ASR=ROOT/'runtime/common/control_asr.c'
VOICE=ROOT/'runtime/model-adapter/model-voice.c'
BASE=ROOT/'build/rc24-native-tts-offline'
EXPECTED_NATIVE_SOURCE='dd9405580a3c31f8672e7fd481843fd81fad9edbe2dea1cfa186c1ee01e281bd'
FIELDS={'type','event','at_ms','code','peak','mean_x100','quiet_ms','partial_age_ms',
        'pcm_age_ms','active','ended','has_partial','pending_bytes','outbox_bytes',
        'epoch','reply','utterance_reply','frame_count','max_pcm_gap_ms'}
EVENTS={'pcm','start','endpoint','e_queued','e_sent','stop_capture','final'}

HELPER=r'''
/* DIAGNOSTIC ONLY. Fixed numeric schema, never PCM/text/dialog/identity.
 * 500ms poll cadence bounds log volume and exposes missing/stale PCM too.
 * Epoch/reply are local sequence tags, never account/device/session identity.
 * code: endpoint 1=stable,3=turn bound,4=utterance bound; e_sent 1=direct,2=outbox.
 * All recognition/state decisions below remain the original expressions. */
static void question_numeric(lx06_control_asr *a,const char *event,unsigned code,uint64_t now) {
 if(a->profile!=LX06_ASR_QUESTION)return;
 long long partial_age=a->first_partial&&now>=a->last_partial?(long long)(now-a->last_partial):-1;
 long long pcm_age=a->pcm_seen&&now>=a->last_pcm_at?(long long)(now-a->last_pcm_at):-1;
 fprintf(stderr,"{\"type\":\"question_asr_numeric\",\"event\":\"%s\",\"at_ms\":%llu,\"code\":%u,"
   "\"peak\":%u,\"mean_x100\":%u,\"quiet_ms\":%u,\"partial_age_ms\":%lld,\"pcm_age_ms\":%lld,"
   "\"active\":%d,\"ended\":%d,\"has_partial\":%d,\"pending_bytes\":%zu,\"outbox_bytes\":%zu,"
   "\"epoch\":%u,\"reply\":%llu,\"utterance_reply\":%llu,\"frame_count\":%llu,\"max_pcm_gap_ms\":%llu}\n",
   event,(unsigned long long)now,code,a->numeric_peak,a->numeric_mean_x100,a->quiet_ms,
   partial_age,pcm_age,!!a->active,!!a->ended,!!a->first_partial,a->pending_used,a->outbox_used-a->outbox_at,
   a->epoch,(unsigned long long)a->reply,(unsigned long long)a->utterance_reply,
   (unsigned long long)a->numeric_frames,(unsigned long long)a->numeric_max_gap);
}
static uint64_t question_numeric_now(void) {
 struct timespec at={0};if(clock_gettime(CLOCK_MONOTONIC,&at))return 0;
 return (uint64_t)at.tv_sec*1000+(uint64_t)at.tv_nsec/1000000;
}
'''


def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()


def change(text,old,new,label):
    return native.replace_once(text,old,new,label)


def candidate_asr(original):
    text=change(original,'#include <sys/un.h>\n','#include <sys/un.h>\n#include <time.h>\n','diagnostic clock include')
    text=change(text,' unsigned quiet_ms;\n',' unsigned quiet_ms;\n unsigned numeric_peak,numeric_mean_x100;uint64_t numeric_next_pcm,numeric_frames,numeric_max_gap;\n','numeric-only members')
    text=change(text,'#define LX06_QUESTION_QUIET_PEAK 32U\n',HELPER+'\n#define LX06_QUESTION_QUIET_PEAK 32U\n','numeric helper')
    text=change(text,'static int question_pcm_quiet(const unsigned char *pcm,size_t n) {',
        'static int question_pcm_quiet(const unsigned char *pcm,size_t n,unsigned *seen_peak,unsigned *seen_mean_x100) {','observed PCM output args')
    text=change(text,' return peak<=LX06_QUESTION_QUIET_PEAK &&\n',
        ' *seen_peak=peak;*seen_mean_x100=(unsigned)((sum*100U)/samples);\n return peak<=LX06_QUESTION_QUIET_PEAK &&\n','observe existing scan')
    text=change(text,' int quiet=question_pcm_quiet(pcm,n);a->pcm_seen=1;\n',
        ' int quiet=question_pcm_quiet(pcm,n,&a->numeric_peak,&a->numeric_mean_x100);\n'
        ' if(a->pcm_seen&&now>=a->last_pcm_at&&now-a->last_pcm_at>a->numeric_max_gap)a->numeric_max_gap=now-a->last_pcm_at;\n'
        ' a->numeric_frames++;a->pcm_seen=1;\n','observe same quiet predicate')
    text=change(text,'  a->outbox_at+=n+2;\n',
        '  a->outbox_at+=n+2;\n  if(n==1&&p[2]==\'E\')question_numeric(a,"e_sent",2,question_numeric_now());\n','flushed E observed')
    text=change(text,'  if(sent==(ssize_t)n)return 0;\n',
        '  if(sent==(ssize_t)n){if(n==1&&((const unsigned char*)data)[0]==\'E\')question_numeric(a,"e_sent",1,question_numeric_now());return 0;}\n','direct E observed')
    text=change(text,' return 0;\n}\nstatic size_t pending_capacity',
        ' if(n==1&&((const unsigned char*)data)[0]==\'E\')question_numeric(a,"e_queued",0,question_numeric_now());\n return 0;\n}\nstatic size_t pending_capacity','queued E observed')
    text=change(text,' a->active=1;\n trace("start",now);\n',
        ' a->active=1;\n a->numeric_next_pcm=a->numeric_frames=a->numeric_max_gap=0;question_numeric(a,"start",0,now);\n trace("start",now);\n','start observation')
    text=change(text,' *text=0;\n if(flush_outbox(a)<0)return -1;\n',
        ' *text=0;\n if(a->profile==LX06_ASR_QUESTION&&(!a->numeric_next_pcm||now>=a->numeric_next_pcm)){question_numeric(a,"pcm",0,now);a->numeric_next_pcm=now+500;a->numeric_max_gap=0;}\n if(flush_outbox(a)<0)return -1;\n','bounded poll-time PCM observation')
    text=change(text,'   if(!a->ended)trace("stop-capture",now);\n',
        '   if(!a->ended){question_numeric(a,"stop_capture",0,now);trace("stop-capture",now);}\n','stop capture observation')
    text=change(text,'   a->result_reply=a->first_partial?',
        '   question_numeric(a,"final",0,now);\n   a->result_reply=a->first_partial?','final observation')
    text=change(text,'trace("bounded-endpoint",now);',
        'question_numeric(a,"endpoint",now-a->started>=a->turn_ms?3U:now-a->first_partial>=a->utterance_ms?4U:1U,now);\n  trace("bounded-endpoint",now);','bounded endpoint observation')
    return text


def main(name):
    assert os.geteuid()==0
    out=BASE/name;assert out.parent==BASE and not out.exists(),'preserve prior evidence'
    inputs=[VOICE,ASR,ROOT/'runtime/common/control_asr.h',ROOT/'runtime/doubao/src/json.c',
            ROOT/'runtime/doubao/src/text_match.c',Path(native.__file__),Path(__file__)]
    before={str(path.relative_to(ROOT)):sha(path) for path in inputs}
    voice=native.candidate_source(VOICE.read_text());assert hashlib.sha256(voice.encode()).hexdigest()==EXPECTED_NATIVE_SOURCE
    asr=candidate_asr(ASR.read_text())
    out.mkdir();voice_source=out/'model-voice-native.c';asr_source=out/'control-asr-numeric.c'
    voice_source.write_text(voice);asr_source.write_text(asr)
    with tempfile.TemporaryDirectory(prefix='lx06-asr-numeric-build-') as directory:
        td=Path(directory);tree=td/'root'
        subprocess.run(['unsquashfs','-q','-d',str(tree),str(native.IMAGE)],check=True,stdout=subprocess.PIPE)
        flags=['-O2','-fPIE','-D_TIME_BITS=32','-D_FILE_OFFSET_BITS=32','-Werror=implicit-function-declaration',
               '-iquote',str(ROOT/'runtime/model-adapter'),'-iquote',str(ROOT/'runtime/common')]
        objects=[]
        for index,path in enumerate([voice_source,asr_source,ROOT/'runtime/doubao/src/json.c',ROOT/'runtime/doubao/src/text_match.c',ROOT/'hooks/webd/shim225.c']):
            obj=td/(str(index)+'.o');objects.append(obj)
            subprocess.run(['arm-linux-gnueabihf-gcc',*flags,'-c',str(path),'-o',str(obj)],check=True)
        crt=Path('/usr/arm-linux-gnueabihf/lib');gcc=Path(subprocess.check_output(['arm-linux-gnueabihf-gcc','-print-file-name=crtbeginS.o'],text=True).strip()).parent
        binary=td/'model-voice-native-asr-diagnostic'
        args=['arm-linux-gnueabihf-gcc','-nostdlib','-pie','-Wl,--dynamic-linker,/lib/ld-linux-armhf.so.3',
              '-Wl,-z,now,-z,relro','-Wl,--unresolved-symbols=ignore-in-shared-libs',crt/'Scrt1.o',crt/'crti.o',gcc/'crtbeginS.o',
              *objects,tree/'usr/lib/libopus.so.0.6.1',tree/'lib/libm.so.6',tree/'lib/libc.so.6',tree/'lib/libgcc_s.so.1',
              '-lgcc',gcc/'crtendS.o',crt/'crtn.o','-o',binary]
        subprocess.run([str(arg) for arg in args],check=True)
        symbols=subprocess.check_output(['arm-linux-gnueabihf-readelf','--dyn-syms','-W',str(binary)],text=True)
        assert not re.search(r'@GLIBC_2\.(?:2[6-9]|[3-9][0-9])\b',symbols)
        shutil.copyfile(shutil.which('qemu-arm-static'),tree/'qemu-arm-static');(tree/'qemu-arm-static').chmod(0o755)
        (tree/'tmp').mkdir(exist_ok=True);shutil.copyfile(binary,tree/'tmp/voice');(tree/'tmp/voice').chmod(0o755)
        trace=out/'arm-invalid-cli.syscalls.txt'
        result=subprocess.run(['unshare','--net','strace','-f','-qq','-e','trace=network','-o',str(trace),
            'chroot',str(tree),'/qemu-arm-static','/tmp/voice'],capture_output=True,timeout=10)
        assert result.returncode==2 and not result.stdout and not result.stderr
        assert not re.search(r'^\d+\s+[A-Za-z_][A-Za-z_0-9]*\(',trace.read_text(),re.M)
        shutil.copyfile(binary,out/binary.name)
    assert before=={str(path.relative_to(ROOT)):sha(path) for path in inputs},'source changed'
    report=dict(binary_sha256=sha(out/binary.name),binary_bytes=(out/binary.name).stat().st_size,
        source_sha256=before,generated_voice_sha256=sha(voice_source),generated_asr_sha256=sha(asr_source),
        native_voice_source_same_as_614c=True,pcm_diagnostic_cadence_ms=500,fields=sorted(FIELDS),events=sorted(EVENTS),
        stock_glibc_225=True,arm_invalid_cli_exit=2,arm_network_syscalls=0,
        endpoint_thresholds_changed=False,control_profile_changed=False,actual_device=False,cloud_request=False,
        fixture_validation_pending=True)
    (out/'build-report.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--output-name',required=True)
    main(parser.parse_args().output_name)

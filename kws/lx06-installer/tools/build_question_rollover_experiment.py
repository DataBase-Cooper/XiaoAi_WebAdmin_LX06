"""Build an isolated QUESTION empty-FINAL tail candidate; never edit production.

The native voice stays the frozen 614c source. Only an independent copy of
shared ASR adds a bounded PCM tail and numeric decision evidence. This is an
experiment, not a claim that a particular acoustic failure has this cause.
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

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / 'build/rc24-native-tts-offline'
VOICE = ROOT / 'runtime/model-adapter/model-voice.c'
ASR = ROOT / 'runtime/common/control_asr.c'
EXPECTED_NATIVE_SOURCE = 'dd9405580a3c31f8672e7fd481843fd81fad9edbe2dea1cfa186c1ee01e281bd'
FIELDS = {'type', 'event', 'at_ms', 'code', 'tail_bytes', 'pending_bytes', 'tail_reply',
          'current_reply', 'tail_age_ms', 'cooldown_remaining_ms', 'gap_resets'}
EVENTS = {'final', 'start'}
SKIP_BITS = {'nonempty_or_invalid': 1, 'local_end': 2, 'priority': 4, 'held_or_replaying': 8,
             'pending': 16, 'outbox': 32, 'partial_pcm': 64, 'missing_tail': 128,
             'stale_tail': 256, 'cooldown': 512, 'reply_changed': 1024}

MEMBERS = '''
 /* Independent QUESTION-only experiment. CONTROL never allocates the ring. */
 unsigned char *rollover_tail;size_t rollover_head,rollover_used,rollover_prefix;
 uint64_t rollover_reply,rollover_at,rollover_last_replay,rollover_origin_reply;
 int rollover_alloc_failed,rollover_draining,rollover_origin_valid,rollover_prefix_invalid;
 unsigned rollover_gap_resets;
'''

HELPERS = r'''
#define LX06_QUESTION_ROLLOVER_CAP 32000U
#define LX06_QUESTION_ROLLOVER_COOLDOWN 2000U
static void rollover_clear_tail(lx06_control_asr *a) {
 a->rollover_head=a->rollover_used=0;a->rollover_at=0;
}
static void rollover_note(lx06_control_asr *a,const unsigned char *pcm,size_t n,uint64_t now) {
 if(a->profile!=LX06_ASR_QUESTION || a->priority || a->rollover_draining || a->rollover_prefix)return;
 if(a->rollover_used && (now<a->rollover_at || now-a->rollover_at>LX06_QUESTION_PCM_FRESH_MS)) {
  rollover_clear_tail(a);a->rollover_gap_resets++;
 }
 if(a->rollover_used && a->rollover_reply!=a->reply)rollover_clear_tail(a);
 if(!a->rollover_tail && !a->rollover_alloc_failed) {
  a->rollover_tail=malloc(LX06_QUESTION_ROLLOVER_CAP);
  if(!a->rollover_tail)a->rollover_alloc_failed=1;
 }
 if(!a->rollover_tail)return;
 a->rollover_reply=a->reply;a->rollover_at=now;
 size_t drop=a->rollover_used+n>LX06_QUESTION_ROLLOVER_CAP?
             a->rollover_used+n-LX06_QUESTION_ROLLOVER_CAP:0;
 a->rollover_head=(a->rollover_head+drop)%LX06_QUESTION_ROLLOVER_CAP;
 a->rollover_used-=drop;
 size_t at=(a->rollover_head+a->rollover_used)%LX06_QUESTION_ROLLOVER_CAP;
 size_t first=LX06_QUESTION_ROLLOVER_CAP-at;if(first>n)first=n;
 memcpy(a->rollover_tail+at,pcm,first);
 if(n>first)memcpy(a->rollover_tail,pcm+first,n-first);
 a->rollover_used+=n;
}
static void rollover_numeric(lx06_control_asr *a,const char *event,unsigned code,
                             size_t tail,uint64_t now) {
 long long age=a->rollover_at&&now>=a->rollover_at?(long long)(now-a->rollover_at):-1;
 uint64_t cooldown=a->rollover_last_replay&&now>=a->rollover_last_replay&&
                   now-a->rollover_last_replay<LX06_QUESTION_ROLLOVER_COOLDOWN?
                   LX06_QUESTION_ROLLOVER_COOLDOWN-(now-a->rollover_last_replay):0;
 fprintf(stderr,"{\"type\":\"question_rollover_numeric\",\"event\":\"%s\",\"at_ms\":%llu,\"code\":%u,"
   "\"tail_bytes\":%zu,\"pending_bytes\":%zu,\"tail_reply\":%llu,\"current_reply\":%llu,"
   "\"tail_age_ms\":%lld,\"cooldown_remaining_ms\":%llu,\"gap_resets\":%u}\n",
   event,(unsigned long long)now,code,tail,a->pending_used,(unsigned long long)a->rollover_reply,
   (unsigned long long)a->reply,age,(unsigned long long)cooldown,a->rollover_gap_resets);
}
static void rollover_drop_prefix(lx06_control_asr *a,size_t bytes) {
 if(bytes>a->pending_used)bytes=a->pending_used;
 if(a->question_pending)a->pending_head=(a->pending_head+bytes)%pending_capacity(a);
 else if(bytes)memmove(a->pending,a->pending+bytes,a->pending_used-bytes);
 a->pending_used-=bytes;
 if(!a->pending_used)a->pending_head=0;
}
static void rollover_start(lx06_control_asr *a,uint64_t now) {
 if(a->profile!=LX06_ASR_QUESTION)return;
 a->rollover_origin_valid=0;
 if(a->rollover_prefix) {
  unsigned changed=a->rollover_prefix_invalid||a->rollover_reply!=a->reply?1024U:0;
  size_t prefix=a->rollover_prefix;
  if(changed)rollover_drop_prefix(a,prefix);
  else {a->rollover_origin_valid=1;a->rollover_origin_reply=a->rollover_reply;a->rollover_last_replay=now;}
  rollover_numeric(a,"start",changed,prefix,now);a->rollover_prefix=0;a->rollover_prefix_invalid=0;
 }
 rollover_clear_tail(a);
}
static void rollover_final(lx06_control_asr *a,int valid_empty,uint64_t now) {
 if(a->profile!=LX06_ASR_QUESTION)return;
 unsigned skip=valid_empty?0U:1U;
 if(a->ended)skip|=2U;
 if(a->priority)skip|=4U;
 if(a->tts_held||a->replay_pending)skip|=8U;
 if(a->pending_used)skip|=16U;
 if(a->outbox_used!=a->outbox_at)skip|=32U;
 if(a->used)skip|=64U;
 if(!a->rollover_used)skip|=128U;
 if(!a->rollover_at||now<a->rollover_at||now-a->rollover_at>LX06_QUESTION_PCM_FRESH_MS)skip|=256U;
 if(a->rollover_last_replay&&now>=a->rollover_last_replay&&
    now-a->rollover_last_replay<LX06_QUESTION_ROLLOVER_COOLDOWN)skip|=512U;
 if(a->rollover_reply!=a->reply)skip|=1024U;
 size_t tail=a->rollover_used;
 if(!skip) {
  size_t first=LX06_QUESTION_ROLLOVER_CAP-a->rollover_head;if(first>tail)first=tail;
  defer_audio(a,a->rollover_tail+a->rollover_head,first);
  if(tail>first)defer_audio(a,a->rollover_tail,tail-first);
  a->rollover_prefix=tail;a->rollover_prefix_invalid=0;
 }
 rollover_numeric(a,"final",skip,tail,now);
 rollover_clear_tail(a);a->rollover_origin_valid=0;
}
'''


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def change(text, old, new, label):
    return native.replace_once(text, old, new, label)


def candidate_asr(original):
    text = change(original, ' unsigned quiet_ms;\n', ' unsigned quiet_ms;\n' + MEMBERS, 'rollover private members')
    text = change(text, 'void lx06_control_asr_reply(lx06_control_asr *a,uint64_t reply) {if(a)a->reply=reply;}',
                  'void lx06_control_asr_reply(lx06_control_asr *a,uint64_t reply) {\n'
                  ' if(a){if(a->profile==LX06_ASR_QUESTION && a->reply!=reply){\n'
                  '  a->rollover_head=a->rollover_used=0;a->rollover_at=0;\n'
                  '  if(a->rollover_prefix)a->rollover_prefix_invalid=1;\n'
                  ' }a->reply=reply;}\n}', 'reply transitions invalidate captured tail')
    text = change(text, 'int lx06_control_asr_tts_priority_enable(lx06_control_asr *a) {',
                  HELPERS + '\nint lx06_control_asr_tts_priority_enable(lx06_control_asr *a) {', 'rollover helpers after defer')
    text = change(text, ' a->pending_dropped+=drop;\n',
                  ' if(a->profile==LX06_ASR_QUESTION && drop && a->rollover_prefix){\n'
                  '  size_t prefix_drop=drop<a->rollover_prefix?drop:a->rollover_prefix;\n'
                  '  a->rollover_prefix-=prefix_drop;\n'
                  ' }\n a->pending_dropped+=drop;\n', 'prefix accounting on bounded pending eviction')
    text = change(text, " a->dialog[0]=0;a->ended=a->final_seen=0;a->started=now;a->finish_at=0;\n",
                  " rollover_start(a,now);\n a->dialog[0]=0;a->ended=a->final_seen=0;a->started=now;a->finish_at=0;\n", 'start boundary')
    text = change(text, '  a->last_pcm_at=0;a->quiet_ms=0;a->pcm_seen=0;return 0;\n',
                  '  a->last_pcm_at=0;a->quiet_ms=0;a->pcm_seen=0;\n'
                  '  if(a->profile==LX06_ASR_QUESTION){rollover_clear_tail(a);a->rollover_prefix=0;a->rollover_origin_valid=0;a->rollover_prefix_invalid=0;}\n'
                  '  return 0;\n', 'explicit cancel invalidates tail')
    text = change(text, ' if(a->pending_used) {\n  size_t saved=',
                  ' if(a->pending_used) {\n  if(a->profile==LX06_ASR_QUESTION)a->rollover_draining++;\n  size_t saved=', 'do not recapture replay')
    text = change(text, '   if(lx06_control_asr_feed(a,1,source,take,now))return -1;\n',
                  '   if(lx06_control_asr_feed(a,1,source,take,now)){if(a->profile==LX06_ASR_QUESTION)a->rollover_draining--;return -1;}\n', 'drain error balance')
    text = change(text, '   saved-=take;at=(at+take)%capacity;\n  }\n }\n const unsigned char *p=pcm;',
                  '   saved-=take;at=(at+take)%capacity;\n  }\n  if(a->profile==LX06_ASR_QUESTION)a->rollover_draining--;\n }\n const unsigned char *p=pcm;', 'drain completion balance')
    text = change(text, '   if(send_packet(a,packet,(size_t)bytes+3))return -1;\n',
                  '   if(send_packet(a,packet,(size_t)bytes+3))return -1;\n'
                  '   rollover_note(a,a->pcm,sizeof(a->pcm),now);\n', 'record only submitted full PCM frames')
    text = change(text,
                  'a->utterance_reply=a->replay_first_partial?a->replay_reply:a->reply;',
                  'a->utterance_reply=a->replay_first_partial?a->replay_reply:a->rollover_origin_valid?a->rollover_origin_reply:a->reply;',
                  'bind partial to replay source reply')
    text = change(text,
                  'a->result_reply=a->first_partial?a->utterance_reply:a->replay_first_partial?a->replay_reply:a->reply;',
                  'a->result_reply=a->first_partial?a->utterance_reply:a->replay_first_partial?a->replay_reply:a->rollover_origin_valid?a->rollover_origin_reply:a->reply;',
                  'bind final without partial to replay source reply')
    text = change(text, '   a->final_seen=1;a->active=0;',
                  '   int empty_token=results>=0 && d->tokens[results].type==XZ_JSON_ARRAY &&\n'
                  '      d->tokens[results].first_child>=0 && d->tokens[results].first_child==d->tokens[results].last_child?\n'
                  '      xz_json_object_get(d,d->tokens[results].first_child,"text"):-1;\n'
                  '   int valid_empty=empty_token>=0 && d->tokens[empty_token].type==XZ_JSON_STRING &&\n'
                  '      d->tokens[empty_token].start==d->tokens[empty_token].end;\n'
                  '   rollover_final(a,valid_empty,now);\n'
                  '   a->final_seen=1;a->active=0;', 'strict empty FINAL eligibility')
    text = change(text, ' free(a->question_pending);\n', ' free(a->question_pending);\n free(a->rollover_tail);\n', 'free experimental ring')
    return text


def main(name):
    assert os.geteuid() == 0
    out = BASE / name
    assert out.parent == BASE and not out.exists(), 'preserve prior evidence'
    inputs = [VOICE, ASR, ROOT/'runtime/common/control_asr.h', ROOT/'runtime/doubao/src/json.c',
              ROOT/'runtime/doubao/src/text_match.c', Path(native.__file__), Path(__file__)]
    before = {str(path.relative_to(ROOT)): sha(path) for path in inputs}
    voice = native.candidate_source(VOICE.read_text())
    assert hashlib.sha256(voice.encode()).hexdigest() == EXPECTED_NATIVE_SOURCE
    asr = candidate_asr(ASR.read_text())
    out.mkdir(); voice_source = out/'model-voice-native.c'; asr_source = out/'control-asr-rollover.c'
    voice_source.write_text(voice); asr_source.write_text(asr)
    with tempfile.TemporaryDirectory(prefix='lx06-rollover-build-') as temporary:
        td=Path(temporary); tree=td/'root'
        subprocess.run(['unsquashfs','-q','-d',str(tree),str(native.IMAGE)], check=True, stdout=subprocess.PIPE)
        flags=['-O2','-fPIE','-D_TIME_BITS=32','-D_FILE_OFFSET_BITS=32','-Werror=implicit-function-declaration',
               '-iquote',str(ROOT/'runtime/model-adapter'),'-iquote',str(ROOT/'runtime/common')]
        objects=[]
        for index,path in enumerate([voice_source,asr_source,ROOT/'runtime/doubao/src/json.c',ROOT/'runtime/doubao/src/text_match.c',ROOT/'hooks/webd/shim225.c']):
            obj=td/(str(index)+'.o'); objects.append(obj)
            subprocess.run(['arm-linux-gnueabihf-gcc',*flags,'-c',str(path),'-o',str(obj)],check=True)
        crt=Path('/usr/arm-linux-gnueabihf/lib')
        gcc=Path(subprocess.check_output(['arm-linux-gnueabihf-gcc','-print-file-name=crtbeginS.o'],text=True).strip()).parent
        binary=td/'model-voice-native-question-rollover'
        args=['arm-linux-gnueabihf-gcc','-nostdlib','-pie','-Wl,--dynamic-linker,/lib/ld-linux-armhf.so.3',
              '-Wl,-z,now,-z,relro','-Wl,--unresolved-symbols=ignore-in-shared-libs',crt/'Scrt1.o',crt/'crti.o',gcc/'crtbeginS.o',
              *objects,tree/'usr/lib/libopus.so.0.6.1',tree/'lib/libm.so.6',tree/'lib/libc.so.6',tree/'lib/libgcc_s.so.1',
              '-lgcc',gcc/'crtendS.o',crt/'crtn.o','-o',binary]
        subprocess.run([str(arg) for arg in args],check=True)
        symbols=subprocess.check_output(['arm-linux-gnueabihf-readelf','--dyn-syms','-W',str(binary)],text=True)
        assert not re.search(r'@GLIBC_2\.(?:2[6-9]|[3-9][0-9])\b',symbols)
        shutil.copyfile(shutil.which('qemu-arm-static'),tree/'qemu-arm-static'); (tree/'qemu-arm-static').chmod(0o755)
        (tree/'tmp').mkdir(exist_ok=True); shutil.copyfile(binary,tree/'tmp/voice'); (tree/'tmp/voice').chmod(0o755)
        trace=out/'arm-invalid-cli.syscalls.txt'
        result=subprocess.run(['unshare','--net','strace','-f','-qq','-e','trace=network','-o',str(trace),
            'chroot',str(tree),'/qemu-arm-static','/tmp/voice'],capture_output=True,timeout=10)
        assert result.returncode==2 and not result.stdout and not result.stderr
        assert not re.search(r'^\d+\s+[A-Za-z_][A-Za-z_0-9]*\(',trace.read_text(),re.M)
        shutil.copyfile(binary,out/binary.name)
    assert before=={str(path.relative_to(ROOT)):sha(path) for path in inputs}, 'source changed'
    report=dict(binary_sha256=sha(out/binary.name),binary_bytes=(out/binary.name).stat().st_size,
                source_sha256=before,generated_voice_sha256=sha(voice_source),generated_asr_sha256=sha(asr_source),
                native_voice_source_same_as_614c=True,tail_bytes=32000,tail_pcm_ms=1000,cooldown_ms=2000,
                fields=sorted(FIELDS),events=sorted(EVENTS),skip_bits=SKIP_BITS,stock_glibc_225=True,
                arm_invalid_cli_exit=2,arm_network_syscalls=0,endpoint_thresholds_changed=False,
                control_profile_changed=False,actual_device=False,cloud_request=False,fixture_validation_pending=True)
    (out/'build-report.json').write_text(json.dumps(report,indent=2)+'\n'); print(json.dumps(report,indent=2))


if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-name',required=True)
    main(parser.parse_args().output_name)

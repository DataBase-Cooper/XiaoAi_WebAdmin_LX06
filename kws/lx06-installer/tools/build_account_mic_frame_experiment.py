"""Generate isolated account framed-mic-v2 tap/read/voice/ASR source copies.

No device, account, network service, installer or production source writes.
The producer timestamp is post-DNN availability, never ADC capture. Raw/old
reader mode keeps the original endpoint, and CONTROL never allocates a VAD.
"""
from pathlib import Path
import argparse
import hashlib
import json
import re
import shutil
import subprocess

ROOT=Path(__file__).resolve().parents[1]
BASE=ROOT/'build/rc24-question-vad-research'
EXPERIMENTS=ROOT/'runtime/model-adapter/experiments'
ORIGINALS=['hooks/xiaoai/processed-mic-tap.c','hooks/xiaoai/processed-mic-read.c',
           'runtime/model-adapter/model-voice.c','runtime/model-adapter/account-voice.sh',
           'runtime/common/control_asr.c','runtime/common/control_asr.h']


def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()


def replace(text,old,new):
    count=text.count(old)
    if count!=1:raise ValueError(f'Expected one exact anchor, got {count}: {old[:160]}')
    return text.replace(old,new,1)


def tap_source(text):
    text=replace(text,'#define MAX_PCM 4096\n',
                 '#define MAX_PCM 4096\n#include "account-mic-publisher-v2.h"\n')
    return replace(text,'if (result == 0 && output && output_bytes && *output_bytes == 640) {\n',
                   'if (result == 0 && output && output_bytes && *output_bytes == 640) {\n'
                   '        lxaf_publish(output,320); /* post-DNN availability; no PCM mutation */\n')


STAMPED_FEED=r'''
/* New account-only entry point. PCM always follows the original upload path.
 * A backlog invalidates endpoint evidence; draining it never re-stamps it LIVE. */
int lx06_control_asr_feed_stamped(lx06_control_asr *a,int protect,const void *pcm,size_t n,
                                 const struct qev_stamp *stamp,uint64_t now) {
 if(!a || a->profile!=LX06_ASR_QUESTION)return lx06_control_asr_feed(a,protect,pcm,n,now);
 int blocked=a->tts_held||a->ended||a->replay_pending||a->pending_used||
             a->outbox_at<a->outbox_used||(!a->active&&now<a->ready_after);
 a->stamped_input=1;
 int result=lx06_control_asr_feed(a,protect,pcm,n,now);
 a->stamped_input=0;
 if(result||!a->question_vad)return result;
 if(!protect){qev_begin(a->question_vad,0,now);return result;}
 if(!stamp||!pcm||(n!=320&&n!=640&&n!=960)) {
  (void)qev_feed(a->question_vad,NULL,0,NULL,now);return result;
 }
 struct qev_stamp metadata=*stamp;
 if(blocked||!a->active||a->ended||a->tts_held||a->replay_pending||a->pending_used||
    a->outbox_at<a->outbox_used)metadata.origin=QEV_DEFERRED;
 /* Unaligned raw PCM remains legal for the original uploader. The classifier
  * receives its own bounded aligned immutable copy. */
 int16_t aligned[480];memcpy(aligned,pcm,n);
 (void)qev_feed(a->question_vad,aligned,n/2,&metadata,now);
 return result;
}
'''


def asr_source(text):
    text=replace(text,'#include "control_asr.h"\n',
                 '#include "control_asr.h"\n#include "question-endpoint-vad.h"\n')
    text=replace(text,'struct lx06_control_asr {\n',
                 'struct lx06_control_asr {\n qev_endpoint *question_vad;unsigned stamped_input;size_t mic_wire_pending;\n')
    text=replace(text,'static int question_quiet_ready(const struct lx06_control_asr *a,uint64_t now) {\n',
                 '''static int question_quiet_ready(const struct lx06_control_asr *a,uint64_t now) {
 if(a->mic_wire_pending)return 0;
 if(a->question_vad) {
  struct qev_stats evidence;qev_stats_read(a->question_vad,&evidence);
  if(evidence.metadata_valid&&evidence.voice_seen) {
   struct qev_gate gate={a->epoch,a->last_partial,(unsigned)a->active,(unsigned)a->protect,
    (unsigned)!!a->partial[0],(unsigned)a->ended,(unsigned)a->tts_held,(unsigned)a->replay_pending,
    a->pending_used,a->outbox_used-a->outbox_at,a->used+a->mic_wire_pending};
   return qev_ready(a->question_vad,&gate,now);
  }
 }
 /* No metadata, raw input, unavailable VAD, or unobserved weak speech keeps
  * the released quiet predicate. Never suppress the original fallback. */
''')
    text=replace(text,' a->active=1;\n trace("start",now);',
                 ' a->active=1;\n if(a->question_vad)qev_begin(a->question_vad,a->epoch,now);\n trace("start",now);')
    text=replace(text,'a->fd=-1;a->profile=profile;\n',
                 'a->fd=-1;a->profile=profile;\n if(profile==LX06_ASR_QUESTION)a->question_vad=qev_new(1);\n')
    # All experimental QUESTION endpoints retain 1600 ms, including raw fallback.
    old=''' if(profile==LX06_ASR_QUESTION) {
  const char *value=getenv("LX06_QUESTION_STABLE_MS");
  if(value) {char *end;long ms=strtol(value,&end,10);if(*value&&!*end&&ms>=1000&&ms<=2000)a->stable_ms=(uint64_t)ms;}
 }
'''
    text=replace(text,old,' /* Independent framed-v2 experiment: stable_ms remains fixed1600. */\n')
    text=replace(text,' if(!a||n%2||n>32000)return -1;\n',
                 ' if(!a||n%2||n>32000)return -1;\n'
                 ' if(n&&a->question_vad&&!a->stamped_input)(void)qev_feed(a->question_vad,NULL,0,NULL,now);\n')
    text=replace(text,'void lx06_control_asr_close(lx06_control_asr *a) {',
                 '''void lx06_control_asr_mic_pending(lx06_control_asr *a,size_t bytes) {
 if(a&&a->profile==LX06_ASR_QUESTION)a->mic_wire_pending=bytes;
}
'''+STAMPED_FEED+'\nvoid lx06_control_asr_close(lx06_control_asr *a) {')
    return replace(text,' free(a->question_pending);\n',
                   ' free(a->question_pending);\n qev_free(a->question_vad);\n')


VOICE_CALLBACK=r'''
struct lxaf_voice_context {lx06_control_asr *asr;uint64_t now;};
static int lxaf_voice_receive(const struct lxaf_view *view,void *user) {
 struct lxaf_voice_context *context=user;
 int16_t aligned[480];memcpy(aligned,view->pcm,view->bytes);
 return lx06_control_asr_feed_stamped(context->asr,1,aligned,view->bytes,&view->stamp,context->now);
}
'''


def voice_source(text):
    text=replace(text,'#include "../common/control_asr.h"\n',
                 '#include "../common/control_asr.h"\n#include "../common/account-mic-frame-v2.h"\n')
    text=replace(text,'int main(int argc,char**argv){\n',VOICE_CALLBACK+'''
int main(int argc,char**argv){
 if(argc==2&&!strcmp(argv[1],"--mic-protocol")){puts("LXA2/2");return 0;}
''')
    text=replace(text,' unsigned char pcm[640];size_t used=0;\n',
                 ''' unsigned char pcm[640];size_t used=0;
 int mic_framed=!strcmp(env("MODEL_MIC_FORMAT","raw"),"lxa2");
 struct lxaf_stream mic_stream={0};
''')
    start=text.index('  if(now>=next){\n')
    end=text.index('  char text[2048];int result=',start)
    original=text[start:end]
    framed='''  if(mic_framed){
   unsigned char wire[2048];ssize_t n=read(0,wire,sizeof(wire));
   lx06_control_asr_reply(asr,active);
   struct lxaf_voice_context context={asr,(uint64_t)now};
   if(n>0){
    if(lxaf_stream_feed(&mic_stream,wire,(size_t)n,lxaf_voice_receive,&context)){
     note("framed microphone malformed");rc=3;break;
    }
   }else if(!n){
    if(lxaf_stream_end(&mic_stream)){note("framed microphone truncated");rc=3;}
    else note("microphone closed");
    break;
   }else if(errno!=EAGAIN&&errno!=EWOULDBLOCK&&errno!=EINTR){rc=3;break;}
   /* A split producer record or unread wire bytes cannot be called quiet.
    * This is only an endpoint gate: preserve all queued PCM for the next read. */
   struct pollfd mic_wait={0,POLLIN,0};int waiting=poll(&mic_wait,1,0);
   lx06_control_asr_mic_pending(asr,mic_stream.used+(waiting!=0?1U:0U));
   if(lx06_control_asr_feed(asr,1,NULL,0,(uint64_t)now)){rc=3;break;}
  }else
'''
    return text[:start]+framed+original+text[end:]


def worker_source(text):
    text=replace(text,'    mkfifo "$SESSION/mic"\n', '''    # Both helpers must positively identify the new protocol. Old/absent
    # readers select the complete original raw path, never guessed framing.
    MIC_READER="$XA/processed-mic-read"
    if [ -x "${MODEL_MIC_V2_READER:-}" ] && [ -x "${MODEL_MIC_V2_VOICE:-}" ] &&
       [ "$("$MODEL_MIC_V2_READER" --protocol 2>/dev/null)" = LXA2/2 ] &&
       [ "$("$MODEL_MIC_V2_VOICE" --mic-protocol 2>/dev/null)" = LXA2/2 ]; then
        MIC_READER="$MODEL_MIC_V2_READER"; VOICE="$MODEL_MIC_V2_VOICE"
        export MODEL_MIC_FORMAT=lxa2
    else
        unset MODEL_MIC_FORMAT
    fi
    mkfifo "$SESSION/mic"
''')
    return replace(text,'"$XA/processed-mic-read" --name','"$MIC_READER" --name')


def main(args):
    if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,79}',args.output_name):
        raise ValueError('Use a new short directory name')
    out=BASE/args.output_name
    if out.exists():raise FileExistsError('Preserve old experiment output: '+str(out))
    before={name:sha(ROOT/name) for name in ORIGINALS}
    voice=Path(args.voice_source).resolve() if args.voice_source else ROOT/ORIGINALS[2]
    asr=Path(args.asr_source).resolve() if args.asr_source else ROOT/ORIGINALS[4]
    out.mkdir(parents=True);tree=out/'src'
    report={'scope':'isolated account framed-v2 source experiment','passed':False,
            'timestamp_semantics':'post-DNN availability; NOT ADC capture',
            'actual_device':False,'cloud_requests':0,'deployed':False,'published':False,
            'original_sha256_before':before,'voice_input_sha256':sha(voice),'asr_input_sha256':sha(asr),
            'stable_ms':1600,'raw_fallback':True,'control_vad_allocation':False}
    try:
        # Mirror only required source headers; never copy any account/user state.
        dependencies=['runtime/doubao/src/json.c','runtime/doubao/src/json.h',
                      'runtime/doubao/src/text_match.c','runtime/doubao/src/text_match.h',
                      'hooks/robust/keeper_client.h','hooks/xiaoai/dialog-light.h',
                      'hooks/xiaoai/glibc_ni_trap.h','hooks/webd/shim225.c']
        for name in dependencies:
            target=tree/name;target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/name,target)
        generated={ORIGINALS[0]:tap_source((ROOT/ORIGINALS[0]).read_text()),
                   ORIGINALS[1]:(EXPERIMENTS/'account-mic-reader-v2.c').read_text(),
                   ORIGINALS[2]:voice_source(voice.read_text()),
                   ORIGINALS[3]:worker_source((ROOT/ORIGINALS[3]).read_text()),
                   ORIGINALS[4]:asr_source(asr.read_text()),
                   ORIGINALS[5]:replace((ROOT/ORIGINALS[5]).read_text(),'#include <stdint.h>\n',
                       '#include <stdint.h>\n#include "question-endpoint-vad.h"\n')}
        generated[ORIGINALS[5]]=replace(generated[ORIGINALS[5]],'#endif\n',
            'int lx06_control_asr_feed_stamped(lx06_control_asr *,int,const void *,size_t,const struct qev_stamp *,uint64_t);\n'
            'void lx06_control_asr_mic_pending(lx06_control_asr *,size_t);\n#endif\n')
        for name,text in generated.items():
            target=tree/name;target.parent.mkdir(parents=True,exist_ok=True);target.write_text(text)
        for name in ['account-mic-frame-v2.h','question-endpoint-vad.h','question-endpoint-vad.c']:
            shutil.copyfile(EXPERIMENTS/name,tree/'runtime/common'/name)
        for name in ['account-mic-publisher-v2.h','account-mic-frame-v2.h','question-endpoint-vad.h']:
            shutil.copyfile(EXPERIMENTS/name,tree/'hooks/xiaoai'/name)
        shutil.copyfile(Path(__file__),out/Path(__file__).name)
        report['generated']={str(path.relative_to(out)):sha(path) for path in sorted(tree.rglob('*')) if path.is_file()}
        report['passed']=True
    except Exception as exc:
        report['failure']=str(exc);raise
    finally:
        after={name:sha(ROOT/name) for name in ORIGINALS};report['original_sha256_after']=after
        report['production_sources_unchanged']=before==after
        if before!=after:report['passed']=False
        (out/'generation-report.json').write_text(json.dumps(report,indent=2)+'\n')
    if before!=after:raise AssertionError('Original sources changed during generation')
    print(json.dumps({k:v for k,v in report.items() if k not in {'generated','original_sha256_before','original_sha256_after'}}))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-name',required=True)
    parser.add_argument('--voice-source')
    parser.add_argument('--asr-source')
    main(parser.parse_args())

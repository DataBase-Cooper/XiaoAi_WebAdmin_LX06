"""Generate an independent lifecycle-supervised broker candidate, never install it.

The original broker and owner authorization are read-only. Exact one-occurrence
anchors add a private inherited status channel and epoch-bound snapshot CLI.
Only an authorized WARM and actual worker NTTS_READY can publish a capability.
"""
from pathlib import Path
import argparse
import hashlib
import json
import re
import shutil
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[1]
BASE=ROOT/'build/rc24-native-tts-offline'
SOURCE=ROOT/'runtime/model-adapter/experiments/native-tts-broker.c'
IPC=SOURCE.with_name('native-tts-ipc.h')
WIRE=SOURCE.with_name('native-broker-supervision-wire.h')
OWNER=ROOT/'hooks/xiaoai/session-owner.h'
TEST=ROOT/'tools/test_native_audio_supervised_broker_experiment.py'
CODEC=ROOT/'tools/fixtures/native-broker-supervision-wire-fixture.c'


def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()


def replace(text,old,new):
    if text.count(old)!=1:raise ValueError('Source anchor no longer unique: '+old[:100])
    return text.replace(old,new,1)


def generate(text):
    text=replace(text,'#include "native-tts-ipc.h"','#include "native-tts-ipc.h"\n#include "native-broker-supervision-wire.h"')
    text=replace(text,'struct options{int op;const char*socket,*worker,*snapshot_client,*sdk;unsigned mico;uint64_t generation;};',
'''struct options{int op;const char*socket,*worker,*snapshot_client,*sdk;unsigned mico;uint64_t generation;
    int supervisor_status_fd;uint64_t mico_birth,factory_generation;const char*snapshot_export_dir;};
static int supervision_fd_valid(int fd){
    int type=0;socklen_t length=sizeof(type);struct sockaddr_un address;length=sizeof(address);
    if(fd<3||getsockname(fd,(struct sockaddr*)&address,&length)||address.sun_family!=AF_UNIX)return 0;
    length=sizeof(type);if(getsockopt(fd,SOL_SOCKET,SO_TYPE,&type,&length)||length!=sizeof(type)||type!=SOCK_SEQPACKET)return 0;
    struct ucred peer;length=sizeof(peer);
    return !getsockopt(fd,SOL_SOCKET,SO_PEERCRED,&peer,&length)&&length==sizeof(peer)&&peer.uid==0&&peer.pid==getppid()&&nonblock(fd)==0;
}''')
    text=replace(text,'memset(out,0,sizeof(*out));out->generation=NTTS_DEFAULT_GENERATION;',
                 'memset(out,0,sizeof(*out));out->generation=NTTS_DEFAULT_GENERATION;out->supervisor_status_fd=-1;')
    text=replace(text,'        else if(!strcmp(argv[i],"--generation")){bit=32;if(number(argv[i+1],&out->generation)||!out->generation)return -1;}',
'''        else if(!strcmp(argv[i],"--generation")){bit=32;if(number(argv[i+1],&out->generation)||!out->generation)return -1;}
        else if(!strcmp(argv[i],"--supervisor-status-fd")){uint64_t value;bit=64;if(number(argv[i+1],&value)||value<3||value>INT32_MAX)return -1;out->supervisor_status_fd=(int)value;}
        else if(!strcmp(argv[i],"--mico-birth")){bit=128;if(number(argv[i+1],&out->mico_birth)||!out->mico_birth)return -1;}
        else if(!strcmp(argv[i],"--factory-generation")){bit=256;if(number(argv[i+1],&out->factory_generation)||!out->factory_generation)return -1;}
        else if(!strcmp(argv[i],"--snapshot-export-dir")){bit=512;out->snapshot_export_dir=argv[i+1];if(out->snapshot_export_dir[0]!='/'||strlen(out->snapshot_export_dir)>=108)return -1;}''')
    text=replace(text,'    if(!out->op)return seen==31?0:-1;\n    if(seen&30)return -1;',
'''    if(!out->op)return seen==991&&supervision_fd_valid(out->supervisor_status_fd)?0:-1;
    if(seen&990)return -1;''')
    text=replace(text,'    struct lx06_session_record owner;\n    struct client clients[CLIENTS];',
'''    struct lx06_session_record owner;
    uint64_t broker_birth,worker_birth,capability_generation;
    int warm_authorized,capability_published,supervision_broken,supervision_closed;
    struct nbs_supervision_state capability;
    struct client clients[CLIENTS];''')
    text=replace(text,'static void client_close(struct server*s,unsigned index){',
'''/* This channel is private and inherited from the exact root parent. Any
 * incoming bytes, EOF/error, malformed worker READY, or failed send disables
 * this broker candidate; it never silently keeps a usable capability. */
static int supervision_alive(struct server*s){
    struct pollfd channel={s->options->supervisor_status_fd,POLLIN,0};
    int result=poll(&channel,1,0);
    return result==0||(result<0&&errno==EINTR);
}
static int supervision_send(struct server*s,const struct nbs_supervision_state*state){
    unsigned char wire[NBS_SUPERVISION_BYTES];
    if(s->supervision_closed||nbs_encode(wire,sizeof(wire),state)||send(s->options->supervisor_status_fd,wire,sizeof(wire),MSG_NOSIGNAL|MSG_DONTWAIT)!=(ssize_t)sizeof(wire)){
        s->supervision_broken=1;return -1;
    }
    return 0;
}
static void supervision_withdraw(struct server*s){
    if(!s->capability_published)return;
    struct nbs_supervision_state old=s->capability;old.kind=NBS_WITHDRAW;
    (void)supervision_send(s,&old);s->capability_published=0;
}
static void supervision_failure(struct server*s){
    if(s->capability_published){struct nbs_supervision_state old=s->capability;old.kind=NBS_FAILURE;
        (void)supervision_send(s,&old);s->capability_published=0;}
    s->supervision_broken=1;
    if(!s->supervision_closed){close(s->options->supervisor_status_fd);s->supervision_closed=1;}
}
static int supervision_publish(struct server*s){
    if(s->capability_published)return 0;
    struct process_identity worker,broker;
    if(!s->worker_ready||!s->warm_authorized||!s->owner_valid||s->worker_pid<2||
       process_read((unsigned)s->worker_pid,&worker)||worker.ticks!=s->worker_birth||worker.parent!=(unsigned)getpid()||
       process_read((unsigned)getpid(),&broker)||broker.ticks!=s->broker_birth||s->capability_generation==UINT64_MAX||
       !supervision_alive(s)){s->supervision_broken=1;return -1;}
    struct nbs_supervision_state state={NBS_READY,s->options->mico,(uint32_t)getpid(),s->mico_ticks,
        s->options->factory_generation,s->broker_birth,++s->capability_generation,(uint32_t)s->worker_pid,s->worker_birth};
    if(supervision_send(s,&state))return -1;
    s->capability=state;s->capability_published=1;return 0;
}
static void client_close(struct server*s,unsigned index){''')
    text=replace(text,'static void worker_stop(struct server*s){\n',
'''static void worker_stop(struct server*s){
    supervision_withdraw(s); /* Full old tuple precedes every worker teardown. */
    s->warm_authorized=0;
''')
    text=replace(text,'    kill_child(s->worker_pid);s->worker_pid=0;s->worker_ready=0;s->snapshot_sent=0;',
                 '    kill_child(s->worker_pid);s->worker_pid=0;s->worker_birth=0;s->worker_ready=0;s->snapshot_sent=0;')
    text=replace(text,'static void worker_fail(struct server*s){\n',
'''static void worker_end(struct server*s){
''')
    text=replace(text,'    worker_stop(s);\n}\nstatic int capture_snapshot',
'''    worker_stop(s);
}
static void worker_fail(struct server*s){supervision_failure(s);worker_end(s);}
static int capture_snapshot''')
    text=replace(text,'        execl(s->options->snapshot_client,s->options->snapshot_client,"--expect-pid",pid,(char*)NULL);_exit(127);',
'''        char birth[32];snprintf(birth,sizeof(birth),"%llu",(unsigned long long)s->options->mico_birth);
        execl(s->options->snapshot_client,s->options->snapshot_client,"--expect-pid",pid,"--expect-birth",birth,
            "--export-dir",s->options->snapshot_export_dir,(char*)NULL);_exit(127);''')
    text=replace(text,'    s->worker_pid=child;s->worker_fd=channel[0];s->input_fd=input[1];s->snapshot_sent=0;s->worker_deadline=millis()+6000;s->worker_ready=0;return 0;',
'''    s->worker_pid=child;s->worker_fd=channel[0];s->input_fd=input[1];s->snapshot_sent=0;s->worker_deadline=millis()+6000;s->worker_ready=0;
    struct process_identity identity;if(process_read((unsigned)child,&identity)||identity.parent!=(unsigned)getpid()){worker_stop(s);return -1;}
    s->worker_birth=identity.ticks;return 0;''')
    text=replace(text,'    if(h.type==NTTS_WARM&&!h.payload_len){c->kind=NTTS_WARM;c->generation=s->generation;}',
                 '    if(h.type==NTTS_WARM&&!h.payload_len){c->kind=NTTS_WARM;c->generation=s->generation;s->warm_authorized=1;}')
    text=replace(text,'    if(h.type==NTTS_READY&&!h.request_id&&!h.payload_len&&!h.code){s->worker_ready=1;return;}',
'''    if(h.type==NTTS_READY&&!h.request_id&&!h.payload_len&&!h.code){
        if(s->worker_ready){worker_fail(s);return;}
        struct process_identity identity;
        if(process_read((unsigned)s->worker_pid,&identity)||identity.ticks!=s->worker_birth||identity.parent!=(unsigned)getpid()){worker_fail(s);return;}
        s->worker_ready=1;return;
    }''')
    text=replace(text,'static void dispatch(struct server*s){\n    if(!s->worker_ready)return;',
'''static void dispatch(struct server*s){
    if(!s->worker_ready)return;
    if(s->warm_authorized&&supervision_publish(s)){worker_fail(s);return;}''')
    text=replace(text,'    struct process_identity mico;if(process_read(options->mico,&mico))return NTTS_UNAVAILABLE;s.mico_ticks=mico.ticks;',
'''    struct process_identity mico,broker;
    if(process_read(options->mico,&mico)||mico.ticks!=options->mico_birth||process_read((unsigned)getpid(),&broker))return NTTS_UNAVAILABLE;
    s.mico_ticks=mico.ticks;s.broker_birth=broker.ticks;
    if(!supervision_alive(&s))return NTTS_UNAVAILABLE;''')
    text=replace(text,'    while(!stopping){\n        if(process_read(options->mico,&mico)||mico.ticks!=s.mico_ticks)',
'''    while(!stopping){
        if(s.supervision_broken||!supervision_alive(&s)){supervision_failure(&s);exit_code=NTTS_UNAVAILABLE;break;}
        if(process_read(options->mico,&mico)||mico.ticks!=s.mico_ticks)''')
    text=replace(text,'if((!valid&&s.owner_valid)||(valid&&s.owner_valid&&!owner_same(&current,&s.owner))){worker_fail(&s);s.owner_valid=0;}',
                 'if((!valid&&s.owner_valid)||(valid&&s.owner_valid&&!owner_same(&current,&s.owner))){worker_end(&s);s.owner_valid=0;}')
    text=replace(text,'    worker_fail(&s);close(s.listener);(void)unlink(options->socket);wipe(s.snapshot,NTTS_MAX_SNAPSHOT);free(s.snapshot);return exit_code;',
'''    worker_end(&s);close(s.listener);(void)unlink(options->socket);wipe(s.snapshot,NTTS_MAX_SNAPSHOT);free(s.snapshot);
    if(!s.supervision_closed)close(options->supervisor_status_fd);return s.supervision_broken?NTTS_UNAVAILABLE:exit_code;''')
    assert 'struct lx06_session_record current;if(lx06_session_read(&current))return -1;' in text
    return text


def command(args):
    result=subprocess.run([str(a) for a in args],capture_output=True,text=True,timeout=90)
    if result.returncode:raise RuntimeError(str(args)+'\n'+result.stdout+result.stderr)
    return result


def main(name,generate_only):
    if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,79}',name) or (BASE/name).exists():raise ValueError('Use a new immutable output name')
    out=BASE/name;out.mkdir();inputs=[SOURCE,IPC,OWNER,WIRE,TEST,CODEC,Path(__file__)]
    before={str(p.relative_to(ROOT)):sha(p) for p in inputs}
    report={'passed':False,'actual_device':False,'real_sdk_loaded':False,'cloud_requests':0,'inputs':before,
            'generation_only':generate_only,'host_fixtures_executed':not generate_only}
    try:
        generated=out/'native-tts-supervised-broker.c';generated.write_text(generate(SOURCE.read_text()))
        for path in [IPC,WIRE,CODEC,Path(__file__)]:shutil.copyfile(path,out/path.name)
        from test_native_audio_supervised_broker_experiment import MOCK,SNAPSHOT
        shutil.copyfile(TEST,out/TEST.name)
        for name,body in [('synthetic-worker.py',MOCK),('synthetic-snapshot-client.py',SNAPSHOT)]:
            path=out/name;path.write_text(body);path.chmod(0o755)
        report['candidate_source']=generated.name;report['owner_busy_capture_gate_preserved']=True
        if not generate_only:
            for variant,sanitize in [('ordinary',False),('sanitized',True)]:
                binary=out/('broker-'+variant)
                flags=['-std=c11','-O1' if sanitize else '-O2','-g','-Wall','-Wextra','-Werror','-Wno-unused-function',
                       '-Wno-misleading-indentation','-DNTTS_BROKER_TEST','-fno-pie','-no-pie']
                if sanitize:flags+=['-fsanitize=address,undefined','-fno-sanitize-recover=all']
                command(['gcc',*flags,generated,'-o',binary])
                for language,compiler in [('c','gcc'),('c++','g++')]:
                    codec=out/('codec-'+variant+'-'+language)
                    codec_flags=[f for f in flags if not f.startswith('-std=')]
                    result=command([compiler,'-x',language,'-std=c11' if language=='c' else '-std=c++14',*codec_flags,
                                    '-I'+str(WIRE.parent),CODEC,'-o',codec])
                    checked=command(['unshare','--net',codec]);report.setdefault('codec',{})[variant+'-'+language]=json.loads(checked.stdout)
                args=['unshare','--net']
                if not sanitize:args+=['strace','-f','-e','trace=network','-o',out/'host-network.strace']
                args+=[sys.executable,TEST,'--binary',binary,'--output',out/(variant+'-report.json')]
                result=command(args);report[variant]=json.loads(result.stdout)
                if not sanitize:assert not re.search(r'\bAF_INET6?\b',(out/'host-network.strace').read_text())
        report['passed']=True
    except Exception as exc:
        report['failure']=str(exc);raise
    finally:
        report['inputs_unchanged']=before=={str(p.relative_to(ROOT)):sha(p) for p in inputs}
        if not report['inputs_unchanged']:report['passed']=False
        report['files']={p.name:{'bytes':p.stat().st_size,'sha256':sha(p)} for p in out.iterdir() if p.is_file()}
        (out/'report.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({k:v for k,v in report.items() if k not in {'files','inputs'}}))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--output-name',required=True)
    parser.add_argument('--generate-only',action='store_true')
    args=parser.parse_args();main(args.output_name,args.generate_only)

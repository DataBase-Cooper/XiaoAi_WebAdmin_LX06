"""Isolated numeric SSE parser timings; no scripts/defaults/accounts/devices.

The original fgets, framing/completion policy, stdout and flush calls remain.
Diagnostics use at most six fixed numeric stderr rows and saturating counters.
"""
from pathlib import Path
import argparse
import json
import re
import shutil
import subprocess
import tempfile

import build_native_http_experiment as base

ROOT=base.ROOT
SOURCE=base.ADAPTER/'model-tool.c'

DIAGNOSTICS=r'''
/* EXPERIMENT: fixed numeric metadata only. No event name/body/text is logged.
 * A line timestamp observes fgets completion, never the first network byte. */
#define SSE_NUMERIC_COUNT_MAX 65535U
struct sse_numeric_state { unsigned seen,lines,json,visible,reasoning,unknown,done;int streaming; };
static struct sse_numeric_state sse_numeric;
static void sse_numeric_inc(unsigned *value){if(*value<SSE_NUMERIC_COUNT_MAX)(*value)++;}
static void sse_numeric_emit(unsigned phase,unsigned category,int result){
    int64_t now=lk_now_ms();
    fprintf(stderr,"model-sse-phase: version=1 phase=%u category=%u at_mono_ms=%llu input_lines=%u json_events=%u visible_events=%u reasoning_events=%u unknown_events=%u done_events=%u result=%d streaming=%d\n",
            phase,category,(unsigned long long)(now<0?0:now),sse_numeric.lines,sse_numeric.json,sse_numeric.visible,
            sse_numeric.reasoning,sse_numeric.unknown,sse_numeric.done,result,sse_numeric.streaming);
}
static void sse_numeric_first(unsigned phase,unsigned category){
    unsigned bit=1U<<phase;if(sse_numeric.seen&bit)return;sse_numeric.seen|=bit;sse_numeric_emit(phase,category,0);
}
static int sse_numeric_parse(xz_json_doc*d,const char*event){
    int valid=parse(d,event);
    if(valid){sse_numeric_inc(&sse_numeric.json);sse_numeric_first(2,0);}return valid;
}
static void sse_numeric_type(const char*type,const char*delta,const char*done){
    if(!strcmp(type,delta)||!strcmp(type,done))return;
    /* Exact Responses event names only. An unrecognized name containing
     * "reason" is UNKNOWN; never infer private upstream event semantics. */
    const char*known[]={"response.reasoning_summary_text.delta","response.reasoning_summary_text.done",
        "response.reasoning_summary_part.added","response.reasoning_summary_part.done",
        "response.reasoning_text.delta","response.reasoning_text.done"};
    for(unsigned i=0;i<sizeof(known)/sizeof(known[0]);i++)if(!strcmp(type,known[i])){
        sse_numeric_inc(&sse_numeric.reasoning);sse_numeric_first(4,3+i);return;
    }
    sse_numeric_inc(&sse_numeric.unknown);
}
'''


def candidate_source(original):
    def change(text,old,new):return base.once(text,old,new)
    text=change(original,'static int sse(const char*typekey,const char*delta,const char*textkey,const char*done,const char*fail,int streaming) {',
                DIAGNOSTICS+'\nstatic int sse(const char*typekey,const char*delta,const char*textkey,const char*done,const char*fail,int streaming) {')
    text=change(text,'    int completed=0;\n    while(fgets(line,sizeof(line),stdin)) {',
                '    int completed=0;\n    memset(&sse_numeric,0,sizeof(sse_numeric));sse_numeric.streaming=streaming;\n'
                '    while(fgets(line,sizeof(line),stdin)) {\n'
                '        sse_numeric_inc(&sse_numeric.lines);sse_numeric_first(1,0);')
    text=change(text,'            if(!parse(&d,event)||!string(&d,0,typekey,type,sizeof(type)))return 3;',
                '            if(!sse_numeric_parse(&d,event)||!string(&d,0,typekey,type,sizeof(type)))return 3;\n'
                '            sse_numeric_type(type,delta,done);')
    text=change(text,'                size_t n=strlen(piece);if(al+n>=sizeof(answer))return 3;memcpy(answer+al,piece,n);al+=n;',
                '                size_t n=strlen(piece);if(al+n>=sizeof(answer))return 3;memcpy(answer+al,piece,n);al+=n;\n'
                '                if(n){sse_numeric_inc(&sse_numeric.visible);sse_numeric_first(3,1);}')
    text=change(text,'            } else if(!strcmp(type,done))completed=1;',
                '            } else if(!strcmp(type,done)){completed=1;sse_numeric_inc(&sse_numeric.done);sse_numeric_first(5,2);}')
    text=change(text,'        int rc=sse(argv[2],argv[3],argv[4],argv[5],argv[6],streaming);',
                '        int rc=sse(argv[2],argv[3],argv[4],argv[5],argv[6],streaming);\n'
                '        sse_numeric_emit(6,0,rc);')
    return text


def main(args):
    out=base.BASE/args.output_name
    assert out.parent==base.BASE and not out.exists(),'preserve previous evidence'
    inputs=[SOURCE,Path(__file__),ROOT/'tools/test_sse_phase_experiment.py',base.ADAPTER/'account-common.sh']
    before={str(p.relative_to(ROOT)):base.sha(p) for p in inputs}
    assert base.sha(base.IMAGE)==json.loads((base.IMAGE.parent/'firmware.json').read_text())['sha256']
    out.mkdir();source=out/'model-tool-sse-phase.c';source.write_text(candidate_source(SOURCE.read_text()))
    tests=subprocess.run(['unshare','--net','python3',str(ROOT/'tools/test_sse_phase_experiment.py')],capture_output=True,text=True,timeout=120)
    (out/'host-fixtures.log').write_text(tests.stdout+tests.stderr)
    assert tests.returncode==0,'host fixtures failed; evidence preserved'
    summary=json.loads(tests.stdout.splitlines()[-1]);assert summary['passed']
    with tempfile.TemporaryDirectory(prefix='sse-phase-arm-') as temporary:
        temp=Path(temporary);tree=temp/'root';base.call(['unsquashfs','-q','-d',tree,base.IMAGE],stdout=subprocess.DEVNULL)
        flags=['-O2','-fPIE','-D_TIME_BITS=32','-D_FILE_OFFSET_BITS=32','-Werror=implicit-function-declaration']
        base.call(['arm-linux-gnueabihf-gcc',*flags,'-iquote',base.ADAPTER,'-c',source,'-o',temp/'tool.o'])
        base.call(['arm-linux-gnueabihf-gcc',*flags,'-c',ROOT/'hooks/webd/shim225.c','-o',temp/'shim.o'])
        crt=Path('/usr/arm-linux-gnueabihf/lib')
        gcc=Path(subprocess.check_output(['arm-linux-gnueabihf-gcc','-print-file-name=crtbeginS.o'],text=True).strip()).parent
        binary=out/'model-tool-sse-phase'
        crypto=next(tree.rglob('libcrypto.so.1.0.0'))
        base.call(['arm-linux-gnueabihf-gcc','-nostdlib','-pie','-Wl,--dynamic-linker,/lib/ld-linux-armhf.so.3',
                   '-Wl,-z,now,-z,relro','-Wl,--unresolved-symbols=ignore-in-shared-libs',crt/'Scrt1.o',crt/'crti.o',gcc/'crtbeginS.o',
                   temp/'tool.o',temp/'shim.o',crypto,tree/'lib/libc.so.6',tree/'lib/libgcc_s.so.1',
                   '-lgcc',gcc/'crtendS.o',crt/'crtn.o','-o',binary])
        symbols=subprocess.check_output(['arm-linux-gnueabihf-readelf','--dyn-syms','-W',str(binary)],text=True)
        assert not re.search(r'@GLIBC_2\.(?:2[6-9]|[3-9][0-9])\b',symbols);(out/'dynsyms.txt').write_text(symbols)
        shutil.copyfile(shutil.which('qemu-arm-static'),tree/'qemu-arm-static');(tree/'qemu-arm-static').chmod(0o755)
        (tree/'tmp').mkdir(exist_ok=True);shutil.copyfile(binary,tree/'tmp/tool');(tree/'tmp/tool').chmod(0o755)
        prefix=['unshare','--net','strace','-f','-qq','-e','trace=network']
        trace=out/'arm-noargs-network.txt'
        result=subprocess.run([*prefix,'-o',str(trace),'chroot',str(tree),'/qemu-arm-static','/tmp/tool'],capture_output=True,timeout=10)
        assert result.returncode==2 and not result.stdout and not result.stderr
        assert not re.search(r'^\d+\s+[A-Za-z_][A-Za-z_0-9]*\(',trace.read_text(),re.M)
        trace=out/'arm-sse-network.txt'
        result=subprocess.run([*prefix,'-o',str(trace),'chroot',str(tree),'/qemu-arm-static','/tmp/tool',
                               'sse-stream','type','delta','text','done','failed,error'],
                              input=b'data: {"type":"delta","text":"synthetic"}\n\ndata: {"type":"done"}\n\n',capture_output=True,timeout=10)
        assert result.returncode==0 and result.stdout==b'{"delta":"synthetic"}\n'
        assert len(result.stderr.splitlines())==5 and b'phase=3 category=1' in result.stderr and b'phase=5 category=2' in result.stderr
        assert not re.search(r'^\d+\s+[A-Za-z_][A-Za-z_0-9]*\(',trace.read_text(),re.M)
        (out/'arm-sse-stderr.txt').write_bytes(result.stderr)
    assert before=={str(p.relative_to(ROOT)):base.sha(p) for p in inputs},'input changed'
    report=dict(kind='isolated_sse_numeric_phases',binary_sha256=base.sha(binary),binary_bytes=binary.stat().st_size,
                generated_source_sha256=base.sha(source),inputs=before,host_fixtures=summary,
                stock_glibc_225=True,arm_noargs_network_syscalls=0,arm_sse_network_syscalls=0,
                max_numeric_rows=6,counter_max=65535,script_fields_changed=False,production_changed=False,
                device_accessed=False,cloud_requests=0,
                limitations=['First input line is observed after fgets, not at the first HTTP body byte.',
                             'First visible phase means a nonempty accepted delta; it precedes the unchanged stdout flush.',
                             'Unknown events are not evidence of reasoning or cloud thinking.',
                             'Host pipe timing does not establish current provider performance.'])
    (out/'report.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--output-name',required=True)
    main(parser.parse_args())

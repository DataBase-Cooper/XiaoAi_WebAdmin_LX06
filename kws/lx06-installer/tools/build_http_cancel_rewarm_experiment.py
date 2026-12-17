"""Isolated HTTP candidate: one anonymous HEAD after a canceled failed POST.

Never edits production/defaults, old candidates, credentials or account state.
The approved startup HEAD stays in RAM; a failed client is closed before the
one recovery HEAD. Failed POSTs remain non-replayable.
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


def candidate_source(original):
    text=base.candidate_source(original)
    text=base.once(text,'static int perform(int fd,CURL *easy,struct request *r,int allow_http,const char *ca) {\n    int failed=1;',
                   'static int perform(int fd,CURL *easy,struct request *r,int allow_http,const char *ca,int *client_canceled) {\n'
                   '    int failed=1;if(client_canceled)*client_canceled=0;')
    text=base.once(text,'    CURLcode code=curl.easy_perform(easy);long status=0;curl.easy_getinfo(easy,CURLINFO_RESPONSE_CODE,&status);',
                   '    CURLcode code=curl.easy_perform(easy);\n'
                   '    /* Observe parser cancellation BEFORE delivering its terminal frame.\n'
                   '     * An ordinary failed request closes after E; that is not cancellation. */\n'
                   '    if(client_canceled)*client_canceled=client_gone(fd);\n'
                   '    long status=0;curl.easy_getinfo(easy,CURLINFO_RESPONSE_CODE,&status);')
    text=base.once(text,'if(perform(-1,easy,&warm,allow_http,ca)) {',
                   'if(perform(-1,easy,&warm,allow_http,ca,NULL)) {')
    text=base.once(text,'static int serve(const char *path,int allow_http,const char *ca,const char *warm_path) {',
        '''/* Recovery is permitted only for an explicitly anonymous warm request.
 * Keep credentialed/query-bearing warm requests on their original one-shot
 * startup behavior. Never derive a HEAD from an inference/login POST. */
static int anonymous_warm(const struct request *r) {
    return r->method && !strcmp(r->method,"HEAD") && !r->lens[2] && !r->lens[3] &&
           r->url && !strchr(r->url,'@') && !strchr(r->url,'?') && !strchr(r->url,'#');
}
static int serve(const char *path,int allow_http,const char *ca,const char *warm_path) {''')
    text=base.once(text,'    int warm_dir=-1;struct request warm={0};',
                   '    int warm_dir=-1,warm_anonymous=0;struct request warm={0};')
    text=base.once(text,'    CURL *easy=NULL;int listener=-1,result=2,bound=0,ready=0;',
                   '    if(warm_path)warm_anonymous=anonymous_warm(&warm);\n'
                   '    CURL *easy=NULL;int listener=-1,result=2,bound=0,ready=0;')
    text=base.once(text,'        free_request(&warm);\n    }\n    result=0;',
                   '        /* Retain only an anonymous validated startup request until shutdown.\n'
                   '         * Empty headers cannot be damaged by request_headers line splitting. */\n'
                   '        if(!warm_anonymous)free_request(&warm);\n'
                   '    }\n    result=0;')
    text=base.once(text,'        int client=accept4(listener,NULL,NULL,SOCK_CLOEXEC);if(client<0)continue;',
                   '        int client=accept4(listener,NULL,NULL,SOCK_CLOEXEC);if(client<0)continue;\n'
                   '        int rewarm_after_cancel=0,client_canceled=0;')
    text=base.once(text,'                if(perform(client,easy,&request,allow_http,ca)) {\n',
                   '                if(perform(client,easy,&request,allow_http,ca,&client_canceled)) {\n'
                   '                    rewarm_after_cancel=warm_anonymous && !stopped &&\n'
                   '                        !strcmp(request.method,"POST") && client_canceled;\n')
    text=base.once(text,'        close(client);\n    }\nend:',
                   '''        close(client);
        /* The canceled parser sees EOF before optional transport work. No
         * POST object survives here and no inference request is ever retried.
         * Exactly one HEAD attempt per qualifying canceled transfer; there
         * is no idle timer, polling network request, or recursive recovery. */
        if(rewarm_after_cancel && !stopped) {
            uint32_t saved_timeout=warm.timeout;
            if(warm.timeout>6)warm.timeout=6;
            int64_t begin=now_ms();int failed=perform(-1,easy,&warm,allow_http,ca,NULL);
            fprintf(stderr,"model-http-rewarm: begin_mono_ms=%lld finished_mono_ms=%lld result=%d timeout_s=%u client_closed=1\\n",
                    (long long)begin,(long long)now_ms(),failed,warm.timeout);
            warm.timeout=saved_timeout;
            if(failed) {
                curl.easy_cleanup(easy);easy=curl.easy_init();
                if(!easy){result=2;break;}
            }
        }
    }
end:''')
    return text


def main(args):
    output=base.BASE/args.output_name
    assert output.parent==base.BASE and not output.exists(),'preserve prior candidates'
    before=base.sha(base.SOURCE)
    assert base.sha(base.IMAGE)==json.loads((base.IMAGE.parent/'firmware.json').read_text())['sha256']
    output.mkdir();source=output/'model-http.c';source.write_text(candidate_source(base.SOURCE.read_text()))
    tests=subprocess.run(['unshare','--net','python3',str(ROOT/'tools/test_http_cancel_rewarm_experiment.py')],
                         capture_output=True,text=True,timeout=180)
    (output/'host-fixtures.log').write_text(tests.stdout+tests.stderr)
    assert tests.returncode==0,'host fixture failed; generated source and evidence preserved'
    summary=json.loads(tests.stdout.splitlines()[-1]);assert summary['passed']
    with tempfile.TemporaryDirectory(prefix='lx06-http-rewarm-build-') as temporary:
        temp=Path(temporary);tree=temp/'root'
        base.call(['unsquashfs','-q','-d',tree,base.IMAGE],stdout=subprocess.DEVNULL)
        flags=['-O2','-fPIE','-D_TIME_BITS=32','-D_FILE_OFFSET_BITS=32']
        base.call(['arm-linux-gnueabihf-gcc','-Wall','-Wextra','-Werror',*flags,'-iquote',base.ADAPTER,
                   '-c',source,'-o',temp/'main.o'])
        base.call(['arm-linux-gnueabihf-gcc',*flags,'-c',ROOT/'hooks/webd/shim225.c','-o',temp/'shim.o'])
        crt=Path('/usr/arm-linux-gnueabihf/lib')
        gcc=Path(subprocess.check_output(['arm-linux-gnueabihf-gcc','-print-file-name=crtbeginS.o'],text=True).strip()).parent
        binary=output/'model-http'
        base.call(['arm-linux-gnueabihf-gcc','-nostdlib','-pie','-Wl,--dynamic-linker,/lib/ld-linux-armhf.so.3',
                   '-Wl,-z,now,-z,relro','-Wl,--unresolved-symbols=ignore-in-shared-libs',crt/'Scrt1.o',crt/'crti.o',gcc/'crtbeginS.o',
                   temp/'main.o',temp/'shim.o',tree/'lib/libdl.so.2',tree/'lib/libc.so.6',tree/'lib/libgcc_s.so.1',
                   '-lgcc',gcc/'crtendS.o',crt/'crtn.o','-o',binary])
        symbols=subprocess.check_output(['arm-linux-gnueabihf-readelf','--dyn-syms','-W',str(binary)],text=True)
        assert not re.search(r'@GLIBC_2\.(?:2[6-9]|[3-9][0-9])\b',symbols)
        (output/'dynsyms.txt').write_text(symbols)
        shutil.copyfile(shutil.which('qemu-arm-static'),tree/'qemu-arm-static');(tree/'qemu-arm-static').chmod(0o755)
        (tree/'tmp').mkdir(exist_ok=True);shutil.copyfile(binary,tree/'tmp/model-http');(tree/'tmp/model-http').chmod(0o755)
        trace=output/'arm-network.txt'
        result=subprocess.run(['unshare','--net','strace','-f','-qq','-e','trace=network','-o',str(trace),
                               'chroot',str(tree),'/qemu-arm-static','/tmp/model-http'],capture_output=True,timeout=10)
        assert result.returncode==2 and not result.stdout and result.stderr.startswith(b'usage: model-http ')
        assert not re.search(r'^\d+\s+[A-Za-z_][A-Za-z_0-9]*\(',trace.read_text(),re.M)
    assert base.sha(base.SOURCE)==before,'production source changed'
    report=dict(kind='isolated_http_cancel_rewarm',binary_sha256=base.sha(binary),binary_bytes=binary.stat().st_size,
                original_source_sha256=before,generated_source_sha256=base.sha(source),generator_sha256=base.sha(Path(__file__)),
                fixture_sha256=base.sha(ROOT/'tools/test_http_cancel_rewarm_experiment.py'),host_fixtures=summary,
                stock_glibc_225=True,arm_noargs_network_syscalls=0,device_accessed=False,cloud_requests=0,
                rewarm_requires='failed POST + client gone + not stopped + explicit anonymous startup HEAD',
                rewarm_max_attempts_per_canceled_post=1,rewarm_timeout_max_seconds=6,
                client_closed_before_rewarm=True,post_replay=False,timer_polling=False,account_reads=False,
                limitations=['Recovery HEAD can still delay a very early next question until its bounded completion.',
                             'Host TLS tests do not establish current provider speed.',
                             'No production/default or previous candidate bytes were changed.'])
    (output/'report.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--output-name',required=True)
    main(parser.parse_args())

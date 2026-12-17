"""Build isolated per-session HTTP candidate with numeric phase diagnostics.

Never deploys or accesses devices/platforms. Production sources stay unchanged.
The generated source changes only timestamps/diagnostics, retaining HTTP/no-
replay/cancellation policy and the existing model-http timing line verbatim.
"""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
ADAPTER = ROOT / 'runtime/model-adapter'
SOURCE = ADAPTER / 'model-http.c'
IMAGE = ROOT / 'build/releases/LX06Installer-V20261031.1-rc22/official-ssh/root.squashfs'
BASE = ROOT / 'build/rc24-native-tts-offline'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def once(text, old, new):
    if text.count(old) != 1:
        raise ValueError('HTTP diagnostic anchor missing or ambiguous')
    return text.replace(old, new, 1)


def candidate_source(text):
    text = once(text,
        'struct transfer {int fd;CURL *easy;size_t received,body_size,body_read;const char *body;};',
        'struct transfer {int fd;CURL *easy;size_t received,body_size,body_read;const char *body;int64_t began,first_body;};')
    text = once(text, '    t->received+=n;\n',
        '    if(n&&!t->first_body)t->first_body=now_ms();\n    t->received+=n;\n')
    text = once(text, 'static void timing(CURL *easy,long status,CURLcode code,int warm) {',
        'static void timing(CURL *easy,long status,CURLcode code,int warm,const struct transfer *t) {')
    text = once(text,
        '            warm?"warm=1 ":"",connects,dns*1000,tcp*1000,tls*1000,first*1000,total*1000,status,(int)code);\n',
        '            warm?"warm=1 ":"",connects,dns*1000,tcp*1000,tls*1000,first*1000,total*1000,status,(int)code);\n'
        '    /* EXPERIMENT: no URL/headers/body; first_body is wire data, not a model token. */\n'
        '    fprintf(stderr,"model-http-phase: warm=%d perform_begin_mono_ms=%lld first_body_mono_ms=%lld finished_mono_ms=%lld received_bytes=%zu request_body_bytes=%zu\\n",\n'
        '            warm,(long long)t->began,(long long)t->first_body,(long long)now_ms(),t->received,t->body_size);\n')
    text = once(text,
        'curl.easy_reset(easy);struct transfer transfer={.fd=fd,.easy=easy,.body_size=r->lens[3],.body=r->body};',
        'curl.easy_reset(easy);struct transfer transfer={.fd=fd,.easy=easy,.body_size=r->lens[3],.body=r->body,.began=now_ms()};')
    text = once(text, 'timing(easy,status,code,fd<0);', 'timing(easy,status,code,fd<0,&transfer);')
    text = once(text,
        '    int result=2,fd=-1;struct request r={0};\n',
        '    int result=2,fd=-1;struct request r={0};\n'
        '    int64_t begin=now_ms(),connected=0,enqueued=0,first_frame=0;\n')
    text = once(text,
        '    /* After connect, even a partial request is never eligible for POST retry. */\n',
        '    connected=now_ms();\n'
        '    /* After connect, even a partial request is never eligible for POST retry. */\n')
    text = once(text,
        '    int64_t deadline=now_ms()+((int64_t)r.timeout+20)*1000;\n',
        '    enqueued=now_ms();\n    int64_t deadline=now_ms()+((int64_t)r.timeout+20)*1000;\n')
    text = once(text,
        "        if(frame[0]=='D'){if(!fd_write(STDOUT_FILENO,data,size))break;}\n",
        "        if(frame[0]=='D'){if(!first_frame)first_frame=now_ms();if(!fd_write(STDOUT_FILENO,data,size))break;}\n")
    text = once(text,
        '    free_request(&r);close(dir);return result;\n',
        '    fprintf(stderr,"model-http-client: begin_mono_ms=%lld connected_mono_ms=%lld enqueued_mono_ms=%lld first_data_frame_mono_ms=%lld finished_mono_ms=%lld result=%d\\n",\n'
        '            (long long)begin,(long long)connected,(long long)enqueued,(long long)first_frame,(long long)now_ms(),result);\n'
        '    free_request(&r);close(dir);return result;\n')
    return text


def call(argv, **options):
    return subprocess.run([str(value) for value in argv], check=True, **options)


def main(args):
    output = BASE / args.output_name
    assert output.parent == BASE and not output.exists(), 'do not overwrite evidence'
    before = sha(SOURCE); assert sha(IMAGE) == json.loads((IMAGE.parent / 'firmware.json').read_text())['sha256']
    output.mkdir(); source = output / 'model-http.c'
    source.write_text(candidate_source(SOURCE.read_text()), newline='\n')
    tests = call(['python3', ROOT / 'tools/test_native_http_experiment.py'], capture_output=True, text=True, timeout=120)
    (output / 'host-fixtures.log').write_text(tests.stdout + tests.stderr)
    with tempfile.TemporaryDirectory(prefix='native-http-build-') as temporary:
        temp = Path(temporary); tree = temp / 'root'
        call(['unsquashfs', '-q', '-d', tree, IMAGE], stdout=subprocess.DEVNULL)
        flags = ['-O2', '-fPIE', '-D_TIME_BITS=32', '-D_FILE_OFFSET_BITS=32']
        call(['arm-linux-gnueabihf-gcc', '-Wall', '-Wextra', '-Werror', *flags, '-iquote', ADAPTER,
              '-c', source, '-o', temp / 'main.o'])
        call(['arm-linux-gnueabihf-gcc', *flags, '-c', ROOT / 'hooks/webd/shim225.c', '-o', temp / 'shim.o'])
        crt = Path('/usr/arm-linux-gnueabihf/lib')
        gcc = Path(subprocess.check_output(['arm-linux-gnueabihf-gcc', '-print-file-name=crtbeginS.o'], text=True).strip()).parent
        binary = output / 'model-http'
        call(['arm-linux-gnueabihf-gcc', '-nostdlib', '-pie', '-Wl,--dynamic-linker,/lib/ld-linux-armhf.so.3',
              '-Wl,-z,now,-z,relro', '-Wl,--unresolved-symbols=ignore-in-shared-libs', crt/'Scrt1.o', crt/'crti.o', gcc/'crtbeginS.o',
              temp/'main.o', temp/'shim.o', tree/'lib/libdl.so.2', tree/'lib/libc.so.6', tree/'lib/libgcc_s.so.1',
              '-lgcc', gcc/'crtendS.o', crt/'crtn.o', '-o', binary])
        symbols = subprocess.check_output(['arm-linux-gnueabihf-readelf', '--dyn-syms', '-W', str(binary)], text=True)
        assert not re.search(r'@GLIBC_2\.(?:2[6-9]|[3-9][0-9])\b', symbols)
        (output/'dynsyms.txt').write_text(symbols)
        shutil.copyfile(shutil.which('qemu-arm-static'), tree/'qemu-arm-static'); (tree/'qemu-arm-static').chmod(0o755)
        (tree/'tmp').mkdir(exist_ok=True); shutil.copyfile(binary, tree/'tmp/model-http'); (tree/'tmp/model-http').chmod(0o755)
        trace = temp/'network.txt'
        run = subprocess.run(['unshare', '--net', 'strace', '-f', '-qq', '-e', 'trace=network', '-o', str(trace),
                              'chroot', str(tree), '/qemu-arm-static', '/tmp/model-http'], capture_output=True, timeout=10)
        assert run.returncode == 2 and not run.stdout and run.stderr.startswith(b'usage: model-http ')
        assert not re.search(r'^\d+\s+[A-Za-z_][A-Za-z_0-9]*\(', trace.read_text(), re.M)
        (output/'arm-network.txt').write_text(trace.read_text())
    assert sha(SOURCE) == before, 'production source changed'
    report = dict(kind='isolated_http_numeric_phases', binary_sha256=sha(binary), binary_bytes=binary.stat().st_size,
                  original_source_sha256=before, generated_source_sha256=sha(source), generator_sha256=sha(Path(__file__)),
                  fixture_sha256=sha(ROOT/'tools/test_native_http_experiment.py'), stock_glibc_225=True,
                  arm_noargs_network_syscalls=0, host_fixture_passed=True, device_accessed=False, cloud_requests=0,
                  vendor_headers={str(path.relative_to(ADAPTER)):sha(path) for path in sorted((ADAPTER/'vendor/curl').rglob('*.h'))},
                  limitations=['First HTTP body byte is not necessarily a model text token.',
                               'Host TLS tests do not prove current cloud speed or real-device connection reuse.',
                               'No production or frozen candidate byte was changed.'])
    (output/'report.json').write_text(json.dumps(report, indent=2)+'\n')
    print(json.dumps({key:report[key] for key in ('binary_sha256','binary_bytes','original_source_sha256','generated_source_sha256','stock_glibc_225','host_fixture_passed')},indent=2))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-name', default='http-candidate-attempt1')
    main(parser.parse_args())

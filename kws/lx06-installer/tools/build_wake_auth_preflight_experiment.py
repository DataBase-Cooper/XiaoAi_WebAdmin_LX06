"""Exact-anchor account preflight candidate, opt-in and never production/default.

Generate into a new output folder only. Optional input scripts may already be
native/managed harness candidates; their normal request body is unchanged.
No upload, account, device, network or production file is modified/executed.
"""
from pathlib import Path
import argparse
import hashlib
import json
import re
import shlex
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[1]
ADAPTER=ROOT/'runtime/model-adapter'
HELPER=ADAPTER/'experiments/wake-auth-runner.c'
BLOCK=ADAPTER/'experiments/wake-auth-preflight.sh'
BASE=ROOT/'build/rc24-native-tts-offline'
PRODUCTION=[ADAPTER/name for name in ('account-common.sh','account-voice.sh','build_accounts.py',
                                    'grok-account.sh','chatgpt-account.sh')]


def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()


def once(text,old,new,label):
    if text.count(old)!=1:raise ValueError(f'{label}: expected one exact anchor, got {text.count(old)}')
    return text.replace(old,new,1)


def runner_path(path):
    if not re.fullmatch(r'/tmp/[A-Za-z0-9_./-]{1,170}',path) or any(x in ('.','..','') for x in path[1:].split('/')):
        raise ValueError('runner must be an explicit simple /tmp path')
    return path


def compose(original,runner):
    runner=runner_path(runner)
    if 'wake_auth_preflight()' in original:raise ValueError('candidate already patched')
    text=once(original,'    flock -n 9 || fail \'账户正在执行另一项操作，请稍后再试。\'\n',
        '    if [ "${WAKE_AUTH_SERIAL:-0}" = 1 ]; then\n'
        '        if [ -x "$WAKE_AUTH_RUNNER" ]; then\n'
        '            "$WAKE_AUTH_RUNNER" --lock "${0##*/}" 9 || fail \'账户操作等待失败；原账户保留。\'\n'
        '        else\n'
        '            flock 9 || fail \'账户操作等待失败；原账户保留。\'\n'
        '        fi\n'
        '    else\n'
        '        flock -n 9 || fail \'账户正在执行另一项操作，请稍后再试。\'\n'
        '    fi\n','voice-only serial credential lock')
    text=once(text,'    prepare\n    model=$(field model)\n',
        '    wake_auth_barrier\n    WAKE_AUTH_SERIAL=1\n    prepare\n    model=$(field model)\n',
        'first request barrier')
    text=once(text,'    WORK=$(mktemp -d /tmp/lx06-account.XXXXXX)\n',
        '    if [ "${WAKE_AUTH_PREFLIGHT:-0}" = 1 ]; then\n'
        '        WORK=$(mktemp -d "$LX06_WAKE_AUTH_DIR/work.XXXXXX")\n'
        '    else\n'
        '        WORK=$(mktemp -d /tmp/lx06-account.XXXXXX)\n'
        '    fi\n','preflight work belongs to session cleanup')
    text=once(text,'voice_http_start() {\n',
        'WAKE_AUTH_RUNNER='+shlex.quote(runner)+'\n'+BLOCK.read_text()+'\nvoice_http_start() {\n',
        'private helper block')
    # Both base and native/managed worker declarations retain this exact prefix.
    declaration=next((line for line in text.splitlines(True) if line.startswith('    READER=; CORE=; HTTP_PID=')),None)
    if declaration is None:raise ValueError('worker declaration missing')
    text=once(text,declaration,declaration.rstrip('\n')+'; AUTH_PID=\n','auth PID owner')
    text=once(text,'    voice_cleanup() {\n        trap - EXIT\n',
        '    voice_cleanup() {\n        trap - EXIT\n        voice_auth_stop\n','owned preflight cancellation')
    text=once(text,'    voice_http_start\n','    voice_auth_start\n    voice_http_start\n','wake concurrency')
    text=once(text,'    --model-request) model_request;;\n',
        '    --wake-auth-preflight) wake_auth_preflight;;\n    --model-request) model_request;;\n','private preflight entry')
    return text


def generate(out,runner,inputs=None):
    if out.exists():raise ValueError('preserve all earlier candidates; use a new output directory')
    before={str(path.relative_to(ROOT)):sha(path) for path in PRODUCTION}
    out.mkdir(parents=True);scripts=out/'scripts'
    if inputs is None:
        sys.path.insert(0,str(ADAPTER));from build_accounts import build
        build(scripts,candidate=False,speed_runtime=False)
    else:
        scripts.mkdir()
        for provider in ('grok','chatgpt'):
            source=Path(inputs)/(provider+'_account.sh')
            (scripts/source.name).write_bytes(source.read_bytes())
    reports={}
    for provider in ('grok','chatgpt'):
        path=scripts/(provider+'_account.sh');original=path.read_text()
        path.write_text(compose(original,runner),encoding='utf8',newline='\n')
        subprocess.run(['sh','-n',str(path)],check=True)
        reports[provider]=dict(input_sha256=hashlib.sha256(original.encode()).hexdigest(),
                               candidate_sha256=sha(path),bytes=path.stat().st_size)
    assert before=={str(path.relative_to(ROOT)):sha(path) for path in PRODUCTION}
    report=dict(passed=True,production_changed=False,default_enabled=False,deployed=False,
                device_access=False,accounts_accessed=False,cloud_requests=0,
                source_sha256={str(p.relative_to(ROOT)):sha(p) for p in [HELPER,BLOCK,Path(__file__)]},
                production_sha256=before,runner=runner,scripts=reports,
                input_scripts=None if inputs is None else str(inputs))
    (out/'generation-report.json').write_text(json.dumps(report,indent=2)+'\n')
    return report


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output-name',required=True);p.add_argument('--runner',required=True)
    p.add_argument('--input-scripts',type=Path)
    args=p.parse_args()
    if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,79}',args.output_name):raise ValueError('invalid new output name')
    print(json.dumps(generate(BASE/args.output_name,args.runner,args.input_scripts),indent=2))

"""Build a standalone account wait candidate from explicitly supplied sources.

The base must be an exported source tree containing runtime/model-adapter. A
bundle with a src/ child is also accepted. No private build directory is searched,
no device is accessed, and existing outputs are never overwritten. Run the
separate test_account_wait_candidate.py for Host and stock ARM verification.
"""
from __future__ import annotations
import argparse
import difflib
import hashlib
import json
from pathlib import Path
import shutil

ROOT = Path(__file__).resolve().parents[1]
HEADER = ROOT/'runtime/model-adapter/experiments/account-wait.h'
TOOLS = ROOT/'tools'
DOCUMENTATION = ROOT/'docs/ACCOUNT_WAIT.md'
PROVENANCE = HEADER.with_name('account-wait-provenance.json')
# Copied reproduction tools also run from a generated candidate's provenance/
# payload. These are two explicit exported layouts, never a build-dir search.
if not HEADER.is_file() and (ROOT.parent/'src/account-wait.h').is_file():
    HEADER = ROOT.parent/'src/account-wait.h'
    DOCUMENTATION = ROOT/'ACCOUNT_WAIT.md'
    PROVENANCE = ROOT/'account-wait-provenance.json'
HELPERS = r"""# Optional generic wait modes live in the same voice ELF. All login/voice
# protocol and event routing remain in this upload. A failure disables this
# optional optimization for this shell; old firmware keeps its original path.
VOICE_WAIT_OK=0
VOICE_WAIT_HELPER=
voice_wait_init() {
    VOICE_WAIT_OK=0
    for VOICE_WAIT_HELPER in /usr/lib/lx06/account-voice "$VOICE"; do
        if [ -x "$VOICE_WAIT_HELPER" ] && [ "$("$VOICE_WAIT_HELPER" --wait-protocol 2>/dev/null)" = LX06WAIT/1 ]; then VOICE_WAIT_OK=1; return 0; fi
    done
    VOICE_WAIT_HELPER=
}
voice_wait_birth() {
    _voice_wait_stat=
    IFS= read -r _voice_wait_stat < "/proc/$1/stat" 2>/dev/null || return 1
    _voice_wait_stat=${_voice_wait_stat##*) }
    set -- $_voice_wait_stat
    [ "$#" -ge 20 ] || return 1
    shift 19
    VOICE_WAIT_BIRTH=$1
    case "$VOICE_WAIT_BIRTH" in ''|*[!0-9]*) return 1;; esac
    [ "$VOICE_WAIT_BIRTH" != 0 ]
}
voice_wait_disable() {
    VOICE_WAIT_OK=0
    printf '%s\n' 'account-wait: native wait unavailable; original polling retained' >&2
}
voice_wait_event() {
    if [ "$VOICE_WAIT_OK" = 1 ]; then
        set -- --wait-event "$EVENT"
        if [ -n "$WARMUP_PID" ]; then
            if voice_wait_birth "$WARMUP_PID"; then set -- "$@" "$WARMUP_PID" "$VOICE_WAIT_BIRTH";
            elif ! kill -0 "$WARMUP_PID" 2>/dev/null; then wait "$WARMUP_PID" 2>/dev/null || :; WARMUP_PID=;
            else voice_wait_disable; sleep .1; return 0; fi
        fi
        _voice_wait_status=0
        "$VOICE_WAIT_HELPER" "$@" || _voice_wait_status=$?
        case "$_voice_wait_status" in
            0) return 0;;
            10) wait "$WARMUP_PID" 2>/dev/null || :; WARMUP_PID=; return 0;;
            *) voice_wait_disable;;
        esac
    fi
    sleep .1
}
voice_wait_children() {
    if [ "$VOICE_WAIT_OK" = 1 ]; then
        if voice_wait_birth "$CORE" && _voice_wait_core_birth=$VOICE_WAIT_BIRTH &&
           voice_wait_birth "$READER" && _voice_wait_reader_birth=$VOICE_WAIT_BIRTH; then
            if "$VOICE_WAIT_HELPER" --wait-children "$CORE" "$_voice_wait_core_birth" "$READER" "$_voice_wait_reader_birth"; then return 0; fi
            voice_wait_disable
        elif ! kill -0 "$CORE" 2>/dev/null || ! kill -0 "$READER" 2>/dev/null; then return 0;
        else voice_wait_disable; fi
    fi
    sleep .2
    return 1
}
"""


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def normalize_stage5(path):
    path = Path(path).resolve(strict=True)
    if (path/'runtime/model-adapter/model-voice.c').is_file():
        return path
    if (path/'src/runtime/model-adapter/model-voice.c').is_file():
        return path/'src'
    raise ValueError('Explicit --stage5 must contain runtime/model-adapter/model-voice.c, directly or inside src/')


def once(text, old, new):
    if text.count(old) != 1:
        raise ValueError('Expected exactly one unmodified base anchor: '+old[:120])
    return text.replace(old, new, 1)


def launcher_candidate(original):
    text = HELPERS+original
    text = once(text, "    trap 'exit 0' TERM INT HUP\n    # One optional native connection",
                     "    trap 'exit 0' TERM INT HUP\n    voice_wait_init\n    # One optional native connection")
    text = once(text, '        sleep .2\n    done\n',
                     '        if voice_wait_children; then break; fi\n    done\n')
    text = once(text, "    trap 'exit 0' TERM INT HUP\n    rm -f \"$EVENT\"",
                     "    trap 'exit 0' TERM INT HUP\n    voice_wait_init\n    rm -f \"$EVENT\"")
    return once(text, '        sleep .1\n    done\n', '        voice_wait_event\n    done\n')


def voice_candidate(original):
    return once(original, 'int main(int argc,char**argv){\n',
        '#include "account-wait.h"\nint main(int argc,char**argv){\n'
        ' if(argc>1&&(!strcmp(argv[1],"--wait-protocol")||!strcmp(argv[1],"--wait-event")||!strcmp(argv[1],"--wait-children")))return aw_cli(argc,argv);\n')


def build(stage5, output):
    stage5 = normalize_stage5(stage5)
    output = Path(output).resolve()
    if output.exists():
        raise ValueError('Use a new output directory; previous evidence is immutable')
    if output == stage5 or stage5 in output.parents:
        raise ValueError('Output must be outside the supplied source tree')
    adapter = stage5/'runtime/model-adapter'
    inputs = {'base/model-voice.c':adapter/'model-voice.c',
              'base/account-voice.sh':adapter/'account-voice.sh',
              'module/account-wait.h':HEADER}
    before = {key:sha(path) for key,path in inputs.items()}
    original = (adapter/'account-voice.sh').read_text()
    voice = (adapter/'model-voice.c').read_text()
    generated = {'account-voice.sh':launcher_candidate(original),
                 'model-voice.c':voice_candidate(voice)}
    output.mkdir(parents=True)
    src = output/'src';src.mkdir()
    for name, text in generated.items():
        (src/name).write_text(text)
    shutil.copyfile(HEADER,src/HEADER.name)
    for name,old,new in [('launcher',original,generated['account-voice.sh']),
                         ('voice',voice,generated['model-voice.c'])]:
        (output/(name+'.diff')).write_text(''.join(difflib.unified_diff(
            old.splitlines(True),new.splitlines(True),fromfile='base/'+name,tofile='candidate/'+name)))
    provenance = output/'provenance';(provenance/'tools').mkdir(parents=True)
    for name in ['build_account_wait_candidate.py','test_account_wait_candidate.py']:
        shutil.copyfile(TOOLS/name,provenance/'tools'/name)
    for path in [DOCUMENTATION,PROVENANCE]:
        shutil.copyfile(path,provenance/path.name)
    report = {'version':1,'passed':True,'source_tree_explicit':True,
        'production_sources_unchanged':before=={key:sha(path) for key,path in inputs.items()},
        'input_sha256':before,'generated':{p.name:sha(p) for p in sorted(src.iterdir())},
        'device_access':False,'sdk_loaded':False,'cloud_requests':0,
        'files':{p.relative_to(output).as_posix():{'sha256':sha(p),'bytes':p.stat().st_size}
                 for p in sorted(output.rglob('*')) if p.is_file()}}
    (output/'generation-report.json').write_text(json.dumps(report,indent=2)+'\n')
    if not report['production_sources_unchanged']:
        raise AssertionError('Source input changed during generation')
    print(json.dumps({'passed':True,'output':str(output),'generated':report['generated'],
                      'production_sources_unchanged':True}))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--stage5',required=True,type=Path,help='Explicit compatible base source export or bundle')
    parser.add_argument('--output',required=True,type=Path,help='New standalone candidate directory')
    args = parser.parse_args()
    build(args.stage5,args.output)

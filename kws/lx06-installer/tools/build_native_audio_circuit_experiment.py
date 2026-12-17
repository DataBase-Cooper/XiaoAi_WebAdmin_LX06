"""Build isolated same-epoch circuit fixtures; never supervise a real speaker.

Only synthetic epochs/hashes and temporary 104-byte policy files are used.
This does not capture/replay configuration, start SDKs, flash or access accounts.
"""
from pathlib import Path
import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / 'build/rc24-native-audio-circuit'
FILES = [ROOT/'runtime/model-adapter/experiments/native-audio-circuit.c',
         ROOT/'runtime/model-adapter/experiments/native-audio-circuit.h',
         ROOT/'tools/fixtures/native-audio-circuit-fixture.c']
ORIGINALS = ['hooks/xiaoai/experiments/native-config-export-probe.cc',
             'runtime/model-adapter/experiments/native-tts-broker.c',
             'runtime/model-adapter/experiments/native-tts-audio-wrapper.c',
             'runtime/model-adapter/model-voice.c', 'runtime/common/control_asr.c',
             'runtime/common/control_asr.h', 'runtime/model-adapter/account-voice.sh']


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def command(args, env=None):
    run = subprocess.run([str(value) for value in args], text=True,
                         stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=env)
    if run.returncode:
        raise RuntimeError(f'command failed ({run.returncode}): {args}\n{run.stdout}{run.stderr}')
    return run.stdout


def main(name):
    if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,79}', name):
        raise ValueError('Use one new short output directory name')
    out = BASE/name
    if out.exists():
        raise FileExistsError('Previous evidence is immutable: '+str(out))
    before = {name: digest(ROOT/name) for name in ORIGINALS}
    out.mkdir(parents=True)
    report = dict(passed=False, scope='supervisor circuit policy/storage only',
                  real_process_supervision_tested=False, hook_invalidation_integrated=False,
                  first_snapshot_atomicity_proved=False, sdk_executed=False,
                  device_access=False, cloud_requests=False, same_epoch_replay=False,
                  mico_restart=False, marker_bytes=104, production_defaults_changed=False,
                  source_sha256_before=before)
    try:
        local = out/'src'; local.mkdir()
        for source in FILES:
            shutil.copyfile(source, local/source.name)
        shutil.copyfile(Path(__file__), out/Path(__file__).name)
        report['compiler'] = command(['gcc', '--version']).splitlines()[0]
        common = ['-std=c11', '-g', '-fno-pie', '-fno-omit-frame-pointer',
                  '-Wall', '-Wextra', '-Werror', '-Wshadow', '-Wconversion',
                  '-pedantic', '-I'+str(local)]
        report['fixtures'] = {}
        for name, sanitized in [('ordinary', False), ('sanitized', True)]:
            folder = out/name; folder.mkdir()
            flags = [*common, '-O1' if sanitized else '-O2']
            if sanitized:
                flags += ['-fsanitize=address,undefined']
            source = local/'native-audio-circuit.c'
            obj = folder/'native-audio-circuit.o'
            command(['gcc', *flags, '-c', source, '-o', obj])
            symbols = command(['nm', '-u', obj])
            (folder/'module-undefined-symbols.txt').write_text(symbols)
            if re.search(r'\b(?:fork|vfork|exec\w*|kill\w*|system|popen|socket\w*|connect|dlopen)\b', symbols):
                raise AssertionError('Circuit must not operate a process, SDK or network')
            binary = folder/'circuit-fixture'
            command(['gcc', *flags, '-no-pie', obj, local/'native-audio-circuit-fixture.c',
                     '-Wl,--wrap=write', '-Wl,--wrap=fsync', '-o', binary])
            env = dict(os.environ)
            if sanitized:
                env['ASAN_OPTIONS'] = 'detect_leaks=1:abort_on_error=1'
                env['UBSAN_OPTIONS'] = 'halt_on_error=1:print_stacktrace=1'
            value = json.loads(command([binary], env=env))
            report['fixtures'][name] = value
            if not value.get('passed'):
                raise AssertionError('Circuit fixture failed')
        # LSan is never run under ptrace. The ordinary fixture separately proves
        # its zero network syscalls in an isolated network namespace.
        trace = out/'ordinary/network-syscalls.strace'
        value = json.loads(command(['unshare', '--net', '--', 'strace', '-f', '-e',
                                   'trace=network', '-o', trace, out/'ordinary/circuit-fixture']))
        network = [line for line in trace.read_text().splitlines() if re.search(
            r'\b(?:socket|socketpair|connect|bind|listen|accept4?|send\w*|recv\w*|getsock\w*|setsock\w*|shutdown)\(', line)]
        if network:
            raise AssertionError('Fixture attempted network access')
        report['network_isolated'] = dict(**value, network_syscalls=0)
        report['passed'] = True
    except Exception as exc:
        report['failure'] = str(exc)
        raise
    finally:
        after = {name: digest(ROOT/name) for name in ORIGINALS}
        report['source_sha256_after'] = after
        report['original_sources_unchanged'] = before == after
        if before != after:
            report['passed'] = False
        report['files'] = {p.relative_to(out).as_posix(): dict(bytes=p.stat().st_size,
                          sha256=digest(p)) for p in sorted(out.rglob('*')) if p.is_file()}
        (out/'report.json').write_text(json.dumps(report, indent=2)+'\n')
    if not report['original_sources_unchanged']:
        raise AssertionError('Concurrent original source change; investigate before accepting')
    print(json.dumps({key:value for key,value in report.items() if key not in {
        'files', 'source_sha256_before', 'source_sha256_after'}}))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-name', required=True)
    main(parser.parse_args().output_name)

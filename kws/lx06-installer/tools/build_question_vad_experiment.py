"""Build isolated QUESTION endpoint host fixtures from pinned public libfvad.

Never edits production source, generates a flash image, operates a device or
fetches cloud data. No raw-PCM ASR candidate is generated: the production pipe
has no producer availability metadata. Outputs are immutable and never reused.
"""
from pathlib import Path
import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / 'build/rc24-question-vad-research'
COMMIT = '532ab666c20d3cfda38bca63abbb0f152706c369'
MANIFEST = ROOT / 'runtime/model-adapter/experiments/libfvad-source-manifest.json'
MODULE = ROOT / 'runtime/model-adapter/experiments/question-endpoint-vad.c'
HEADER = MODULE.with_suffix('.h')
FIXTURE = ROOT / 'tools/fixtures/question-endpoint-vad-fixture.c'
ORIGINALS = [
    'hooks/xiaoai/processed-mic-tap.c',
    'hooks/xiaoai/processed-mic-read.c',
    'runtime/model-adapter/model-voice.c',
    'runtime/model-adapter/account-voice.sh',
    'runtime/common/control_asr.c',
    'runtime/common/control_asr.h',
]


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def command(args, env=None):
    run = subprocess.run([str(a) for a in args], text=True,
                         stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=env)
    if run.returncode:
        raise RuntimeError(f'command failed ({run.returncode}): {args}\n{run.stdout}{run.stderr}')
    return run.stdout


def file_map(folder):
    return {p.relative_to(folder).as_posix(): {'bytes': p.stat().st_size,
            'sha256': digest(p)} for p in sorted(folder.rglob('*')) if p.is_file()}


def main(output_name, vendor_root=None):
    if not re.fullmatch(r'[a-zA-Z0-9][a-zA-Z0-9_.-]{0,79}', output_name):
        raise ValueError('Use one new short output directory name.')
    out = BASE / output_name
    if out.exists():
        raise FileExistsError('Refusing to overwrite previous experiment output: '+str(out))
    source = Path(vendor_root).resolve() if vendor_root else BASE / ('libfvad-'+COMMIT)
    manifest = json.loads(MANIFEST.read_text())
    if manifest['commit'] != COMMIT or manifest['repository'] != 'https://github.com/dpirch/libfvad':
        raise ValueError('Unexpected fixed public source identity')
    for name, item in manifest['files'].items():
        path = source / name
        if name.startswith('/') or '..' in Path(name).parts or not path.is_file():
            raise ValueError('Missing or unsafe public source path: '+name)
        if path.stat().st_size != item['bytes'] or digest(path) != item['sha256']:
            raise ValueError('Pinned public source hash mismatch: '+name)
    original_before = {name: digest(ROOT/name) for name in ORIGINALS}
    out.mkdir(parents=True)
    report = {'scope': 'isolated QUESTION-only host experiment; no voice integration',
              'passed': False, 'source_commit': COMMIT, 'source_manifest_sha256': digest(MANIFEST),
              'network_requests': False,
              'device_access': False, 'production_candidate_built': False,
              'original_source_sha256_before': original_before,
              'stable_ms': 1600, 'tail_ms': 300, 'fresh_ms': 120,
              'timestamp_semantics': 'post-DNN producer availability, never ADC capture or consumer read time',
              'acoustic_accuracy_measured': False, 'arm_cpu_measured': False}
    try:
        vendor = out / 'vendor/libfvad'
        for name in manifest['files']:
            target = vendor/name; target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source/name, target)
        shutil.copyfile(MANIFEST, out/'libfvad-source-manifest.json')
        local = out/'src'; local.mkdir()
        for path in [MODULE, HEADER, FIXTURE]:
            shutil.copyfile(path, local/path.name)
        shutil.copyfile(Path(__file__), out/Path(__file__).name)
        report['compiler'] = command(['gcc', '--version']).splitlines()[0]
        sources = sorted((vendor/'src').rglob('*.c'))
        report['vendor_c_files'] = len(sources)
        includes = ['-I'+str(vendor/'include'), '-I'+str(local)]
        common = ['-std=c11', '-g', '-fno-omit-frame-pointer', '-fno-pie', *includes]
        strict = ['-Wall', '-Wextra', '-Werror', '-Wshadow', '-Wconversion', '-pedantic']
        # All third-party bytes remain pinned. No sanitizer ignorelists/suppressions.
        for variant, sanitizer in [('ordinary', False), ('sanitized', True)]:
            folder = out/variant; folder.mkdir()
            flags = [*common, '-O1' if sanitizer else '-O2']
            if sanitizer:
                flags += ['-fsanitize=address,undefined']
            objects = []
            for source_file in sources:
                name = source_file.relative_to(vendor/'src').as_posix().replace('/', '_')
                obj = folder/(name+'.o')
                command(['gcc', *flags, '-c', source_file, '-o', obj]); objects.append(obj)
            for test_mode in [False, True]:
                name = 'boundary' if test_mode else 'normal'
                defines = ['-DQEV_HOST_TEST'] if test_mode else []
                own = []
                for source_file in [local/MODULE.name, local/FIXTURE.name]:
                    obj = folder/(name+'-'+source_file.stem+'.o')
                    command(['gcc', *flags, *strict, *defines, '-c', source_file, '-o', obj])
                    own.append(obj)
                binary = folder/('question-vad-'+name)
                command(['gcc', *flags, '-no-pie', *objects, *own,
                         '-Wl,--wrap=malloc', '-Wl,--wrap=calloc', '-o', binary])
                if not test_mode:
                    symbols = command(['nm', '-g', '--defined-only', own[0]])
                    if 'qev_feed_decision_for_test' in symbols:
                        raise AssertionError('Test classifier leaked into normal module')
                    (folder/'normal-module-symbols.txt').write_text(symbols)
                env = dict(os.environ)
                if sanitizer:
                    env['ASAN_OPTIONS'] = 'detect_leaks=1:abort_on_error=1'
                    env['UBSAN_OPTIONS'] = 'halt_on_error=1:print_stacktrace=1'
                result = json.loads(command([binary], env=env))
                report.setdefault('fixtures', {})[variant+'_'+name] = result
                if not result.get('passed'):
                    raise AssertionError('Host fixture failed')
        # Separate unsanitized execution under ptrace. LSan is never run under it.
        trace = out/'ordinary/network-syscalls.strace'
        binary = out/'ordinary/question-vad-boundary'
        isolated = json.loads(command(['unshare', '--net', '--', 'strace', '-f',
                                     '-e', 'trace=network', '-o', trace, binary]))
        syscalls = [line for line in trace.read_text().splitlines()
                    if re.search(r'\b(?:socket|socketpair|connect|bind|listen|accept4?|send\w*|recv\w*|getsock\w*|setsock\w*|shutdown)\(', line)]
        if syscalls:
            raise AssertionError('Fixture attempted a network syscall')
        report['network_isolation_fixture'] = dict(**isolated, network_syscalls=0,
                                                  isolated_network_namespace=True)
        report['passed'] = True
    except Exception as exc:
        report['failure'] = str(exc)
        raise
    finally:
        after = {name: digest(ROOT/name) for name in ORIGINALS}
        report['original_source_sha256_after'] = after
        report['production_sources_unchanged'] = original_before == after
        if not report['production_sources_unchanged']:
            report['passed'] = False
        report['files'] = file_map(out)
        (out/'report.json').write_text(json.dumps(report, indent=2)+'\n')
    if not report['production_sources_unchanged']:
        raise AssertionError('Original sources changed during experiment; investigate other active work')
    print(json.dumps({k:v for k,v in report.items() if k not in {
        'files', 'original_source_sha256_before', 'original_source_sha256_after'}}))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-name', required=True)
    parser.add_argument('--vendor-root')
    options = parser.parse_args()
    main(options.output_name, options.vendor_root)

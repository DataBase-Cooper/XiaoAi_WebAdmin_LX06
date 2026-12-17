"""Offline diagnostic only: never an enforced release/packaging gate.

Run on Linux/WSL with TMPDIR set to a private scratch directory:
    python3 tests/dialogue_readiness_reporter.py
A nonzero exit means BLOCKED, including when this one regression passes.
"""
import glob
import hashlib
import re
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CORE = ROOT / 'runtime' / 'dialogue-core'
RED_MARKER = 'RED: old pending audio can cancel new reply through real recognition/session'
PASS_MARKER = 'PASS: old pending audio did not cancel new reply'


def report(regression, exit_code=None, output='', **extra):
    return dict(status='BLOCKED', regression=regression, exit_code=exit_code,
                output=output, artifact_inclusion='UNKNOWN',
                artifact_detail='No selected final artifact, nested payload, or inclusion path was inspected.',
                comprehensive_coverage=False,
                limitations=['Synthetic ASR text and socket peer; not acoustic recognition.',
                             'Counter callbacks; not real player or startup/ownership.',
                             'Positive, negative, mixed-span and target/device acceptance remain unverified.',
                             'Not a packaging guard; candidate source inventory is non-exhaustive.',
                             'Source hashes bracket compilation and execution, but cannot detect transient changes restored between snapshots; compiler, system headers and libraries are trusted.',
                             'Output is not authenticated against a malicious compiler or executable.'],
                **extra)


def run_regression(command, timeout=30):
    try:
        child = subprocess.run(command, capture_output=True, text=True, errors='replace', timeout=timeout)
    except (OSError, subprocess.TimeoutExpired) as exc:
        return report('INDETERMINATE', output=str(exc))
    output = child.stdout + child.stderr
    lines = child.stderr.splitlines()
    # The real fixture emits one deterministic production rollover trace first.
    # Do not discard arbitrary output: unexpected diagnostics remain indeterminate.
    rollover = ('{"type":"question_rollover_numeric","event":"final","at_ms":1120,'
                '"code":18,"tail_bytes":640,"pending_bytes":640,"tail_reply":1,'
                '"current_reply":1,"tail_age_ms":120,"cooldown_remaining_ms":0,"gap_resets":0}')
    if lines and lines[0] == rollover:
        lines = lines[1:]
    diagnostic = (re.fullmatch(r'pending-old-reply=1, recognized-reply=(\d+), serial=(\d+), cancels=(\d+), current-live=([01])', lines[0]) if lines else None)
    if (child.returncode == 1 and child.stdout == '' and len(lines) == 2 and
            diagnostic and lines[1] == RED_MARKER and
            (int(diagnostic.group(3)) != 1 or diagnostic.group(4) != '1')):
        result = 'COUNTEREXAMPLE'
    elif (child.returncode == 0 and child.stdout.splitlines() == [PASS_MARKER] and
          len(lines) == 1 and diagnostic and int(diagnostic.group(3)) == 1 and
          diagnostic.group(4) == '1'):
        result = 'PASS'
    else:
        result = 'INDETERMINATE'
    return report(result, child.returncode, output)


def snapshot_sources():
    # Include indirect project headers and sources, not only compiler arguments.
    roots = (CORE, ROOT / 'runtime' / 'doubao' / 'src',
             ROOT / 'runtime' / 'model-adapter' / 'experiments',
             ROOT / 'hooks' / 'xiaoai')
    result = {}
    for root in roots:
        if not root.is_dir():
            raise FileNotFoundError('missing source directory: ' + str(root))
        for path in sorted(root.rglob('*')):
            if path.is_file() and path.suffix in ('.c', '.h'):
                result[str(path)] = hashlib.sha256(path.read_bytes()).hexdigest()
    return result


def main():
    if os.name != 'posix' or not os.environ.get('TMPDIR'):
        return report('INDETERMINATE', output='Linux/WSL and explicit private TMPDIR required.')
    sources = ['tests/test_pending_source_red.c', 'asr/question-endpoint-vad.c',
               'vendor/libfvad/src/fvad.c']
    signal_sources = sorted(glob.glob(str(CORE / 'vendor/libfvad/src/signal_processing/*.c')))
    vad_sources = sorted(glob.glob(str(CORE / 'vendor/libfvad/src/vad/*.c')))
    if not signal_sources or not vad_sources:
        return report('INDETERMINATE', output='Missing libfvad source dependencies.')
    sources += signal_sources + vad_sources
    sources += ['io/player.c', 'media.c', 'session.c', 'control.c', 'tts.c',
                'account.c', 'bootstrap.c', 'audio_route.c', 'protocol.c',
                '../doubao/src/text_match.c', '../doubao/src/json.c']
    try:
        with tempfile.TemporaryDirectory(prefix='dialogue-readiness-', dir=os.environ['TMPDIR']) as tmp:
            before = snapshot_sources()
            binary = str(Path(tmp) / 'pending-source-red')
            cmd = ['gcc', '-std=c11', '-O1', '-g', '-Wall', '-Wextra', '-Werror',
                   '-Wno-unused-function', '-ffunction-sections', '-fdata-sections',
                   '-fsanitize=address,undefined', '-fno-sanitize-recover=all', '-no-pie',
                   '-Ivendor/libfvad/include', *sources, '-Wl,--gc-sections', '-pthread',
                   '-lm', '-lopus', '-o', binary]
            built = subprocess.run(cmd, cwd=CORE, capture_output=True, text=True, errors='replace', timeout=120)
            if built.returncode:
                return report('INDETERMINATE', output=built.stdout + built.stderr,
                              compile_exit_code=built.returncode)
            if not Path(binary).is_file():
                return report('INDETERMINATE', output='Compiler succeeded without producing the fresh binary.', compile_exit_code=0)
            if snapshot_sources() != before:
                return report('INDETERMINATE', output='Source changed during compilation.', compile_exit_code=0)
            result = run_regression([binary])
            if snapshot_sources() != before:
                return report('INDETERMINATE', output='Source changed during regression.', compile_exit_code=0)
            result['compile_exit_code'] = built.returncode
            return result
    except (OSError, subprocess.TimeoutExpired) as exc:
        return report('INDETERMINATE', output=str(exc))


if __name__ == '__main__':
    result = main()
    print(json.dumps(result, indent=2, ensure_ascii=False))
    sys.exit(2)  # A diagnostic cannot establish release readiness.

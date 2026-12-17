"""Build and check one immutable, offline-only domestic Qianwen v4 candidate.

Run under WSL root with an explicit ARM codec and frozen firmware image. This
script does not execute an upload, contact a provider, or access an LX06 device.
"""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import subprocess
import sys

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parents[4]


def module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    result = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(result)
    return result


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True, type=Path)
    parser.add_argument('--codec', required=True, type=Path)
    parser.add_argument('--image', required=True, type=Path)
    args = parser.parse_args()
    out = args.output.resolve()
    if out.exists():
        raise FileExistsError('Preserve prior research; select a new output directory')
    codec = args.codec.resolve(strict=True)
    image = args.image.resolve(strict=True)
    # Match the current codec embedded by the immutable v3/test3 baseline.
    # An earlier build/new-providers codec predates the final provider source.
    # Never silently accept that older helper while hashing the newer C input.
    expected_codec = 'e0009993dc8f14e0bc23a7afeffc0444f69ab38ca62892648f564784303f2e04'
    expected_codec_source = '74c4e40e43536f06962e7d05b0645cd0026affdb395feba595d7f94f7fd59f04'
    if digest(codec) != expected_codec or digest(HERE.parents[1] / 'provider-codec.c') != expected_codec_source:
        raise ValueError('Explicit codec/source must match the current frozen provider baseline')
    out.mkdir(parents=True)
    candidate = out / 'qianwen_account.sh'
    module('qianwen_v4', HERE / 'build_qianwen.py').build(candidate, codec)
    subprocess.run(['sh', '-n', str(candidate)], check=True)
    command = ['unshare', '-n', sys.executable, '-m', 'unittest', 'discover',
               '-s', str(HERE), '-p', 'test_qianwen_v4.py', '-v']
    tests = subprocess.run(command, capture_output=True, text=True)
    output = tests.stdout + tests.stderr
    (out / 'unittest.log').write_text(output, 'utf8')
    count = re.search(r'Ran (\d+) tests', output)
    report = dict(
        purpose='domestic_qianwen_session_research_v4',
        network_namespace_isolated=True,
        real_provider_requests=False,
        qr_generation_requests=False,
        account_login_acceptance=False,
        security_registration_acceptance=False,
        voice_acceptance=False,
        device_access=False,
        frozen_test3_modified=False,
        candidate=dict(name=candidate.name, bytes=candidate.stat().st_size,
                       sha256=digest(candidate)),
        codec=dict(bytes=codec.stat().st_size, sha256=digest(codec),
                   matches_current_frozen_provider_baseline=True,
                   source_sha256=expected_codec_source),
        host_tests=dict(passed=tests.returncode == 0,
                        count=int(count[1]) if count else None,
                        log_sha256=digest(out / 'unittest.log')),
    )
    if tests.returncode:
        (out / 'report.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', 'utf8')
        raise RuntimeError('Offline host checks failed; preserve this attempt')
    verifier = module('provider_arm_verifier', HERE.parents[1] / 'verify_uploads_arm.py')
    arm = verifier.verify(image, codec, [candidate])
    (out / 'actual-arm-parser.json').write_text(json.dumps(arm, ensure_ascii=False, indent=2) + '\n', 'utf8')
    report['actual_arm_parser_report_sha256'] = digest(out / 'actual-arm-parser.json')
    report['actual_arm_parser_passed'] = True
    frozen = PROJECT / 'build/releases/LX06账号脚本-20261101-test3.zip'
    expected = '32b7fe1f674553fb28c11841032aef0b79924a5981f232afc73e68e63973114e'
    if digest(frozen) != expected:
        raise ValueError('Frozen test3 identity changed; do not relabel it')
    report['frozen_test3_sha256'] = expected
    paths = [
        *sorted(p for p in HERE.iterdir() if p.is_file()),
        HERE.parent / 'build_qianwen.py',
        HERE.parent / 'test_qianwen.py',
        HERE.parents[1] / 'gemini/build_gemini.py',
        HERE.parents[1] / 'provider-codec.c',
        HERE.parents[1] / 'build-codec.sh',
        HERE.parents[1] / 'verify_uploads_arm.py',
        HERE.parents[2] / 'model-tool.c',
        HERE.parents[2] / 'script-settings.c',
    ]
    report['source_inputs'] = [dict(path=p.relative_to(PROJECT).as_posix(), sha256=digest(p)) for p in paths]
    (out / 'report.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', 'utf8')
    print(json.dumps(dict(candidate_sha256=report['candidate']['sha256'],
                          host_tests=report['host_tests']['count'],
                          actual_arm_parser_passed=True,
                          real_account_or_voice_acceptance=False,
                          report=str(out / 'report.json')), ensure_ascii=False))


if __name__ == '__main__':
    main()

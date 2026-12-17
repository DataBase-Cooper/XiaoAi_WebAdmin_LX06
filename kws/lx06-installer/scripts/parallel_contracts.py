#!/usr/bin/env python3
"""K8 I0 consumer check and fixture-input guard. No device or release actions."""
import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import stat

ROOT = Path(__file__).resolve().parents[1]
CONTRACT = ROOT / 'runtime/common/bridge-contract'
MARKER = b'LX06_TEST_FIXTURE_ONLY'


def content_digest(directory=CONTRACT):
    """Hash sorted name/size/content hashes, excluding caches and generated files.

    This identifies content before runner commits; it is never a Git commit SHA.
    Include both fixtures and validators so consumers cannot mix revisions.
    """
    records = []
    for path in sorted(directory.iterdir()):
        if path.is_file() and path.suffix in ('.json', '.h', '.c', '.py'):
            payload = path.read_bytes()
            records.append(dict(path=path.name, size=len(payload),
                                sha256=hashlib.sha256(payload).hexdigest()))
    if not records:
        raise ValueError('empty-contract')
    digest = hashlib.sha256(json.dumps(records, sort_keys=True, separators=(',', ':')).encode()).hexdigest()
    return digest, records


def audit_production_inputs(paths):
    """Scan selected uncompressed source/ELF inputs, not entire release archives.

    Caller must enumerate ALL actual compiler/linker/package inputs; this guard
    alone is not proof that an unlisted or compressed artifact contains no stub.
    Both declared and resolved paths are checked to catch fixture symlinks.
    Sample regular descriptors and paths around a fixed-length streaming scan;
    earlier Closure checks cannot protect this later open from substitution.
    This is not atomic isolation, an I/O deadline or a total input-size budget.
    """
    if not paths:
        raise ValueError('missing-production-inputs')
    for path in paths:
        path = Path(path)
        for candidate in (path, path.resolve()):
            if 'tests' in candidate.parts or '.fixture.' in candidate.name or candidate.name.endswith('_stub.py'):
                raise ValueError('fixture-input')
        if not path.is_file():
            raise ValueError('not-a-file')
        descriptor = os.open(path, os.O_RDONLY | getattr(os, 'O_BINARY', 0) |
                             getattr(os, 'O_NONBLOCK', 0))
        try:
            initial = os.fstat(descriptor)
            if not stat.S_ISREG(initial.st_mode):
                raise ValueError('not-a-file')
            identity = lambda s: (s.st_dev, s.st_ino, s.st_size, s.st_mtime_ns, s.st_ctime_ns)
            if identity(initial) != identity(os.stat(path)):
                raise ValueError('production-input-changed')
            remaining, carry = initial.st_size, b''
            with os.fdopen(descriptor, 'rb', buffering=0, closefd=False) as stream:
                while remaining:
                    chunk = stream.read(min(65536, remaining))
                    if not chunk:
                        raise ValueError('production-input-changed')
                    remaining -= len(chunk)
                    chunk = carry + chunk
                    if MARKER in chunk:
                        raise ValueError('fixture-marker')
                    carry = chunk[-(len(MARKER)-1):]
                if stream.read(1):
                    raise ValueError('production-input-changed')
            final = os.fstat(descriptor)
            if identity(initial) != identity(final) or identity(final) != identity(os.stat(path)):
                raise ValueError('production-input-changed')
        finally:
            os.close(descriptor)


def check():
    baseline_spec = importlib.util.spec_from_file_location('lx06_baseline', Path(__file__).with_name('parallel_baseline.py'))
    baseline = importlib.util.module_from_spec(baseline_spec)
    baseline_spec.loader.exec_module(baseline)
    authority = baseline.verify_authority()
    spec = importlib.util.spec_from_file_location('lx06_contract_check', CONTRACT / 'validate.py')
    validator = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(validator)
    # JSON syntax plus the documented semantic validators; not a general
    # Draft2020-12 engine and not a substitute for the behavioral test suite.
    for path in CONTRACT.glob('*.json'):
        json.loads(path.read_bytes())
    for name in ('caps.fixture.json', 'caps-apps.fixture.json', 'caps-rows.fixture.json'):
        validator.live_caps(validator.loads((CONTRACT / name).read_bytes()))
    rows = validator.loads((CONTRACT / 'rows-contract.fixture.json').read_bytes())
    validator.params(rows['caps_params'], rows['valid_params'])
    validator.describe_response(validator.loads((CONTRACT / 'describe.fixture.json').read_bytes()))
    messages = json.loads((CONTRACT / 'hook-ipc.fixture.json').read_text())
    variants = json.loads((CONTRACT / 'hook-ipc.schema.json').read_text())['oneOf']
    if len(messages) != len(variants):
        raise ValueError('incomplete-hook-fixtures')
    for value, variant in zip(messages, variants):
        record = validator.encoded(value, 65535) + b'\n'
        validator.hook_message(record, variant['x-directions'][0])
        if value['type'] != variant['title']:
            raise ValueError('hook-fixture-order')
    digest, files = content_digest()
    return dict(stage='I0-host-only', contract_revision=validator.VERSIONS['contract_revision'],
                authority=authority,
                contract_sha256=digest, files=files, device='pending',
                consumer_signoff='pending')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--expected-sha256')
    parser.add_argument('--production-input', type=Path, action='append')
    args = parser.parse_args()
    try:
        result = check()
        if args.expected_sha256 and args.expected_sha256 != result['contract_sha256']:
            raise ValueError('contract-digest-mismatch')
        if args.production_input is not None:
            audit_production_inputs(args.production_input)
            result['production_input_guard'] = 'pass-enumerated-files-only'
        print(json.dumps(result, sort_keys=True))
    except (ValueError, OSError, RecursionError):
        # Public output must never echo credentials, private paths or input text.
        print(json.dumps(dict(ok=False, stage='I0-host-only')))
        return 2
    return 0


if __name__ == '__main__':
    raise SystemExit(main())

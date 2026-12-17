"""Freeze rc23 script UI while retaining rc22's verified executable payloads.

This entry never executes/deploys an upload. Provider/login/model declarations
come from the current source; audio worker shell and every embedded ARM helper
come from the immutable rc22 scripts. Do not substitute current experimental
model-audio/model-voice/model-http or rebuild an account_speed_runtime block.
"""
from __future__ import annotations

import argparse
import base64
import gzip
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
VERSION = 'V20261031.1-rc23'
BASE = ROOT/'build/releases/LX06Installer-V20261031.1-rc22/用户脚本'
sys.path.insert(0, str(ROOT/'runtime/model-adapter'))
from build_accounts import build as accounts
from build_deepseek_login import build as deepseek
from voice_settings import integrate
from sanitize_script_payloads import decode, payload_groups

VOICE = '# Included independently in each upload.'
SPEED = '# Optional account latency runtime; no cloud/authentication policy here.'
NAMES = ('chatgpt_account.sh', 'grok_account.sh', 'deepseek_account.sh',
         'xz_watch.sh', 'doubao_watch.sh', 'door_open.sh')


def digest(data):
    return hashlib.sha256(data).hexdigest()


def speed_payloads(data):
    """Decode the alternate literal pipeline grammar without executing shell."""
    pattern = rb'\{\n((?:\s+printf \'(?:\\[0-3][0-7]{2})+\'\n)+)\s+\} \| gzip -dc > "\$lx06_speed_stage/([^"\n]+)"'
    result = {}
    for match in re.finditer(pattern, data):
        packed = bytes(int(v, 8) for v in re.findall(rb'\\([0-3][0-7]{2})', match[1]))
        result[match[2].decode()] = decode(packed)
    return result


def payload_identity(data):
    result = {target.decode(): digest(decode(value)) for target, value in payload_groups(data).items()}
    result.update({'safe-runtime/'+name: digest(value) for name, value in speed_payloads(data).items()})
    return result


def freeze_worker(new, old):
    assert new.count(VOICE) == old.count(VOICE) == 1
    prefix = new.split(VOICE, 1)[0]
    if SPEED in old:
        assert SPEED not in prefix, 'never regenerate the safe runtime from current binaries'
        prefix += old[old.index(SPEED):old.index(VOICE)]
    return prefix + old[old.index(VOICE):]


def conservative_defaults(text):
    # Explicitly pin the three experimental flags, without exposing a stream
    # control whose runtime was deliberately excluded from this release.
    for key in ('MODEL_TTS_YIELD', 'MODEL_TRACE_ASR'):
        text, count = re.subn(r'^export '+key+r'=.*$', 'export '+key+'=0', text, flags=re.M)
        assert count == 1, key
    assert 'export MODEL_TTS_STREAM=' not in text
    text = text.replace('export MODEL_TTS_YIELD=0\n',
                        'export MODEL_TTS_YIELD=0\nexport MODEL_TTS_STREAM=0\n', 1)
    return text


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input', type=Path, default=BASE)
    parser.add_argument('--output', type=Path, default=ROOT/'build/rc23-scripts')
    args = parser.parse_args()
    assert not args.output.exists(), 'preserve earlier outputs; use a new directory'
    assert all((args.input/name).is_file() for name in NAMES)
    os.environ['PYTHONUTF8'] = '1'
    before = {name: (args.input/name).read_bytes() for name in NAMES}
    old = {name: value.decode('utf8') for name, value in before.items()}
    args.output.mkdir(parents=True)
    accounts(args.output, speed_runtime=False)
    with tempfile.TemporaryDirectory(prefix='lx06-rc23-script-') as td:
        td = Path(td)
        ds_payload = payload_groups(before['deepseek_account.sh'])
        sealer = td/'auth-seal'; sealer.write_bytes(decode(ds_payload[b'$WORK/auth-seal.gz']))
        streamer = td/'deepseek-stream'; streamer.write_bytes(decode(ds_payload[b'$WORK/streamer.gz']))
        der = re.search(r"printf '((?:\\[0-3][0-7]{2})+)' > \"\$WORK/auth-public.der\"", old['deepseek_account.sh'])
        assert der, 'retain the matching rc22 login encryption public key'
        public = bytes(int(v, 8) for v in re.findall(r'\\([0-3][0-7]{2})', der[1]))
        deepseek(args.output, sealer=sealer, public_key=base64.b64encode(public).decode(),
                 voice=True, streamer=streamer, speed_runtime=False)
    for name in NAMES[:3]:
        path = args.output/name
        updated = freeze_worker(path.read_text('utf8'), old[name])
        path.write_text(conservative_defaults(updated), encoding='utf8', newline='\n')
    for name, provider in [('xz_watch.sh', 'xiaozhi'), ('doubao_watch.sh', 'doubao')]:
        text = old[name].replace('wc -c < "$LOG" 2>/dev/null', 'wc -c 2>/dev/null < "$LOG"')
        (args.output/name).write_text(integrate(text, provider), encoding='utf8', newline='\n')
    shutil.copyfile(args.input/'door_open.sh', args.output/'door_open.sh')
    report = dict(version=VERSION, base_version='V20261031.1-rc22',
                  uploaded=False, executed=False, experimental_audio_included=False, scripts={})
    for name in NAMES:
        path = args.output/name
        data = path.read_bytes()
        assert b'\r' not in data
        subprocess.run(['sh', '-n', str(path)], check=True)
        assert payload_identity(data) == payload_identity(before[name]), name+' helper bytes changed'
        if name in NAMES[:3]:
            assert data.split(VOICE.encode(), 1)[1] == before[name].split(VOICE.encode(), 1)[1]
            assert all(('export '+flag+'=0').encode() in data[:16384] for flag in
                       ('MODEL_TTS_YIELD', 'MODEL_TTS_STREAM', 'MODEL_TRACE_ASR'))
        report['scripts'][name] = dict(sha256=digest(data), bytes=len(data),
            baseline_sha256=digest(before[name]), embedded_helpers=payload_identity(data),
            voice_tail_rc22=name in NAMES[:3])
    assert (args.output/'door_open.sh').read_bytes() == before['door_open.sh']
    assert re.search(r'^export XZ_BARGE_ANY=[\'"]?0', (args.output/'xz_watch.sh').read_text('utf8'), re.M)
    assert re.search(r'^export DB_BARGE_ANY=[\'"]?1', (args.output/'doubao_watch.sh').read_text('utf8'), re.M)
    report['door_unchanged'] = True
    report['default_barge_modes'] = dict(xiaozhi=0, doubao=1)
    report['generator_sources'] = {p.relative_to(ROOT).as_posix(): digest(p.read_bytes()) for p in
        [Path(__file__), *sorted((ROOT/'runtime/model-adapter').glob('*.py')),
         *sorted((ROOT/'runtime/model-adapter').glob('*.sh'))]}
    (args.output/'provenance.json').write_text(json.dumps(report, ensure_ascii=False, indent=2)+'\n', 'utf8')
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()

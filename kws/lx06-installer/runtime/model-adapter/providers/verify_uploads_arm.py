"""Check new uploads with the ARM programs extracted from a frozen image.

Run as WSL root. Every DATA write stays in a disposable chroot; no upload is
executed and no provider/device is contacted. This supplements the real-shell
HTTP fixtures, which use a host codec, with the actual packaged parser/settings
and the exact embedded ARM payload. It does not prove account or voice access.
"""
from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile


def sha(data):
    return hashlib.sha256(data).hexdigest()


def extension(data):
    head = data[:16384]
    match = re.search(rb'^# LX06-EXTENSION-BEGIN\n# (.+)\n# LX06-EXTENSION-END$', head, re.M)
    if not match:
        raise ValueError('missing early extension declaration')
    return json.loads(match[1].decode('utf8')), data[:match.end()].decode('utf8')


def embedded_codec(data):
    text = data.decode('utf8')
    start = text.index('provider_codec_runtime() {')
    end = text.index('} | gzip -dc > "$stage"', start)
    parts = re.findall(r"^[ \t]*printf '((?:\\[0-7]{3})+)'$", text[start:end], re.M)
    if not parts:
        raise ValueError('missing embedded codec')
    compressed = bytes(int(octal, 8) for part in parts for octal in re.findall(r'\\([0-7]{3})', part))
    raw = gzip.decompress(compressed)
    if len(raw) > 1024 * 1024 or raw[:4] != b'\x7fELF' or raw[18:20] != b'\x28\x00':
        raise ValueError('expected bounded ARM ELF codec')
    return raw


def verify(image, codec, scripts):
    codec_bytes = codec.read_bytes()
    entries = []
    with tempfile.TemporaryDirectory(prefix='lx06-new-uploads-') as td:
        tree = Path(td)/'root'
        subprocess.run(['unsquashfs', '-no-progress', '-d', str(tree), str(image)],
                       check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
        shutil.copyfile(shutil.which('qemu-arm-static'), tree/'qemu-arm-static')
        (tree/'qemu-arm-static').chmod(0o755)
        (tree/'tmp').mkdir(exist_ok=True)
        (tree/'data/lx06').mkdir(parents=True, exist_ok=True)

        def invoke(binary, args, body=None, extension_dir=None):
            env = os.environ.copy()
            env.pop('LX06_EXTENSION_DIR', None)
            if extension_dir is not None:
                env['LX06_EXTENSION_DIR'] = extension_dir
            return subprocess.run(['unshare', '--net', 'chroot', str(tree), '/qemu-arm-static', binary, *args],
                                  input=None if body is None else json.dumps(body), capture_output=True,
                                  text=True, timeout=20, env=env)

        for script in scripts:
            data = script.read_bytes()
            if b'\r' in data:
                raise ValueError(script.name+': uploads must use LF')
            schema, _ = extension(data)
            if embedded_codec(data) != codec_bytes:
                raise ValueError(script.name+': codec mismatch')
            # Full bytes go to the parser, never to a shell.
            target = tree/'tmp'/script.name
            target.write_bytes(data)
            target.chmod(0o600)
            parsed = invoke('/usr/sbin/lx06webd', ['--check-extension', '/tmp/'+script.name])
            if parsed.returncode or json.loads(parsed.stdout).get('ok') is not True:
                raise ValueError(script.name+': packed parser rejected upload: '+parsed.stdout+parsed.stderr)
            shown = invoke('/usr/lib/lx06/script-settings', ['show', '/tmp/'+script.name])
            if shown.returncode:
                raise ValueError(script.name+': packed settings rejected upload: '+shown.stdout+shown.stderr)
            values = json.loads(shown.stdout)['values']
            sensitive = {'auth_code', 'account', 'sms_code', 'password', 'callback'}
            if sensitive & set(values):
                raise ValueError(script.name+': transient login values became visible settings')
            # A harmless test-question default may be shown without saving it.
            # Actual account/OTP values and test questions must be absent from
            # the save action's explicit field allowlist.
            for action in schema['actions']:
                if action['id'] == 'save' and (sensitive | {'question'}) & set(action['fields']):
                    raise ValueError(script.name+': transient field is in the save allowlist')
            voice = b'# LX06-LOCALWAKEUP: on\n' in data[:16384]
            catalogue_fixtures = []
            fixture_cache = None
            if voice:
                # Save, reload and export real settings inside the disposable
                # device filesystem. Do not run an account or its voice worker.
                changes = {'MODEL_IDLE_SECONDS': '121', 'MODEL_BARGE_ANY': '0'}
                fields = next(a['fields'] for a in schema['actions'] if a['id'] == 'save')
                # An empty provider-owned dynamic select legitimately has no
                # current value before the account supplies a real catalogue.
                # Give the *disposable chroot only* a conspicuously fake entry
                # to exercise the packaged save/show/exec contract. Never add
                # a guessed model to the upload or contact a provider here.
                options = {}
                for field in schema['fields']:
                    if field['name'] in fields and field['name'] not in values and field.get('dynamic'):
                        name = field['name']
                        value = 'fixture-not-a-real-provider-model'
                        options[name] = [{'value': value, 'label': 'Offline verification fixture'}]
                        values[name] = value
                        catalogue_fixtures.append(name)
                extension_dir = None
                if options:
                    top = tree/'tmp/lx06-extensions'
                    top.mkdir(exist_ok=True)
                    top.chmod(0o755)
                    cachedir = top/('ext-'+sha(data)[:32])
                    cachedir.mkdir(mode=0o700)
                    # ext_read retains a newline after each declaration line.
                    raw_schema = re.search(rb'^# LX06-EXTENSION-BEGIN\n# (.+)\n# LX06-EXTENSION-END$', data[:16384], re.M)[1]+b'\n'
                    raw_options = json.dumps({'options': options}, separators=(',', ':')).encode()
                    current = b''
                    header = f'{len(raw_schema)} {len(raw_options)} {len(current)}\n'.encode()
                    cache = cachedir/'dynamic.json'
                    cache.write_bytes(header+raw_schema+raw_options+current)
                    cache.chmod(0o600)
                    extension_dir = '/tmp/lx06-extensions/'+cachedir.name
                    fixture_cache = dict(directory=extension_dir, options=options,
                                         disposable_chroot_only=True, provider_model=False)
                    checked = invoke('/usr/lib/lx06/script-settings', ['has-options', '/tmp/'+script.name],
                                     extension_dir=extension_dir)
                    if checked.returncode:
                        raise ValueError(script.name+': isolated fixture catalogue rejected: '+checked.stdout+checked.stderr)
                request_values = {k: values[k] for k in fields}
                request_values.update(changes)
                saved = invoke('/usr/lib/lx06/script-settings', ['save', '/tmp/'+script.name],
                               {'action': 'save', 'values': request_values}, extension_dir=extension_dir)
                if saved.returncode:
                    raise ValueError(script.name+': settings save failed: '+saved.stdout+saved.stderr)
                loaded = invoke('/usr/lib/lx06/script-settings', ['show', '/tmp/'+script.name])
                if loaded.returncode or any(json.loads(loaded.stdout)['values'].get(k) != v for k,v in changes.items()):
                    raise ValueError(script.name+': settings reload mismatch')
                exported = invoke('/usr/lib/lx06/script-settings',
                                  ['run', '/tmp/'+script.name, '/qemu-arm-static', '/bin/busybox', 'env'])
                if exported.returncode or any(k+'='+v not in exported.stdout.splitlines() for k,v in changes.items()):
                    raise ValueError(script.name+': settings worker environment mismatch')
            else:
                if b'# LX06-RESIDENT:' in data[:16384] or b'# LX06-SESSION-MANAGED:' in data[:16384]:
                    raise ValueError(script.name+': login experiment may not claim a voice session')
            entries.append(dict(name=script.name, bytes=len(data), sha256=sha(data),
                                steps=[step['id'] for step in schema['flow']['steps']],
                                actual_packed_arm_parser=True, actual_packed_arm_settings=True,
                                codec_sha256=sha(codec_bytes), voice_candidate=voice,
                                settings_save_show_exec=voice, login_values_not_persisted=True,
                                verification_only_dynamic_options=catalogue_fixtures,
                                verification_only_fixture_catalogue=fixture_cache))
        binaries = {name: sha((tree/name).read_bytes()) for name in
                    ('usr/sbin/lx06webd', 'usr/lib/lx06/script-settings')}
    return dict(image_sha256=sha(image.read_bytes()), packed_binaries=binaries, scripts=entries,
                network_namespace_isolated=True, provider_requests=False, speaker_access=False,
                uploads_executed=False, account_voice_acceptance=False)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--image', required=True, type=Path)
    parser.add_argument('--codec', required=True, type=Path)
    parser.add_argument('--report', required=True, type=Path)
    parser.add_argument('scripts', nargs='+', type=Path)
    args = parser.parse_args()
    if args.report.exists():
        raise FileExistsError('preserve existing verification evidence')
    report = verify(args.image.resolve(strict=True), args.codec.resolve(strict=True),
                    [p.resolve(strict=True) for p in args.scripts])
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(report, ensure_ascii=False, indent=2)+'\n', 'utf8')
    print(json.dumps(dict(scripts_verified=len(report['scripts']), report=str(args.report),
                          actual_packed_arm_binary=True), ensure_ascii=False))


if __name__ == '__main__':
    main()

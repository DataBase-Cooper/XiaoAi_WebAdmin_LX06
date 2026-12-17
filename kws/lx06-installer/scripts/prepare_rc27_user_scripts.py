"""Generate and verify the five rc27 voice uploads without device/provider access."""
from __future__ import annotations

import argparse
import base64
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
from zipfile import ZIP_DEFLATED, ZipFile

from export_github import generic_secret
from prepare_rc23_scripts import payload_identity, speed_payloads
from replace_script_payload import replace_payload
from sanitize_script_payloads import decode, payload_groups

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'runtime/model-adapter'))
from build_accounts import build as build_accounts
from build_deepseek_login import build as build_deepseek
from voice_settings import integrate

BASE = ROOT / 'scripts/examples/user-scripts/V20261101.1-rc24'
ROM_SHA256 = 'a6be00938f2dc36ac8c1742833615a6397c0d1266e81a8dbad5300b44b0a1702'
DOUBAO_SHA256 = 'e1b696cd2bdd21f1b17180b9ba319e0fc99b58af229eea0d1abf53dce7f86ccc'
NAMES = ('doubao_watch.sh', 'xz_watch.sh', 'chatgpt_account.sh', 'grok_account.sh', 'deepseek_account.sh')
LOCAL = b'# LX06-LOCALWAKEUP: on\n'
OFFICIAL = b'# LX06-OFFICIALWAKEUP: on\n'
ADMISSION = b'# LX06-LOCAL-ADMISSION: epoch-v1\n'


def digest(data):
    return hashlib.sha256(data).hexdigest()


def pinned(path, expected):
    data = path.read_bytes()
    if digest(data) != expected:
        raise ValueError(f'Unexpected input bytes for {path.name}')
    return data


def opt_in(data, mode):
    if data.count(LOCAL) != 1 or b'# LX06-OFFICIALWAKEUP:' in data:
        raise ValueError('Each voice upload needs one explicit official opt-in')
    if b'# LX06-AUDIO-MODE:' not in data:
        data = data.replace(LOCAL, b'# LX06-AUDIO-MODE: ' + mode + b'\n' + LOCAL)
    elif data.count(b'# LX06-AUDIO-MODE: ' + mode + b'\n') != 1:
        raise ValueError('Unexpected audio mode')
    return data.replace(LOCAL, LOCAL + ADMISSION + OFFICIAL)


def guarded_cloud_wake(data, name):
    source = data.decode()
    xiaozhi = name == 'xz_watch.sh'
    limit = '${XZ_MAX_SESSION_SECONDS:-900}' if xiaozhi else '$DB_MAX_SECONDS'
    worker_args = ' "$3"' if xiaozhi else ''
    launch_args = ' "${1:-${XZ_LOCAL_WAKE_TEXT:-小智小智}}"' if xiaozhi else ''
    log = ' >>"$LOG" 2>&1' if xiaozhi else ''
    direct = 'local_session "${2:-}"; exit $? ;;' if xiaozhi else 'local_session; exit 0;;'
    resident = 'local_session "$word"' if xiaozhi else 'local_session'
    launch = (
        f'  "$SETTINGS" run "$0" sh -c \'LX06_DIALOG_LIGHTS=1 LX06_SESSION_MAX_SECONDS="{limit}" '
        f'exec "$1/session-run" run {name} sh "$2" --session-worker{worker_args}\' '
        f'lx06 "$XA" "$0"{launch_args}{log} &'
    )
    launch_guarded = f'''  ticket=${{2:-}}
  epoch=; expires=
  case "$ticket" in
    *:*) epoch=${{ticket%%:*}}; expires=${{ticket#*:}};;
    '') ;;
    *) return 2;;
  esac
  [ -z "$ticket" ] || {{ [ -n "$epoch" ] && [ -n "$expires" ]; }} || return 2
  "$SETTINGS" run "$0" sh -c '
    export LX06_DIALOG_LIGHTS=1 LX06_SESSION_MAX_SECONDS="{limit}"
    if [ -n "$4" ]; then
      exec "$1/session-run" run-local {name} "$4" "$5" sh "$2" --session-worker{worker_args}
    fi
    exec "$1/session-run" run {name} sh "$2" --session-worker{worker_args}
  ' lx06 "$XA" "$0"{launch_args or ' "${1:-}"'} "$epoch" "$expires"{log} &'''
    substitutions = (
        (launch, launch_guarded),
        ('  --wakeup) ' + direct, '  --wakeup) [ "$#" -le 3 ] || exit 2; local_session "${2:-}" "${3:-}"; exit $?;;'),
        ('    IFS=\' \' read -r word score stamp < "$WWEV"',
         '    IFS=\' \' read -r word score stamp ticket extra < "$WWEV" || :'),
        ('      ' + resident + '\n', '      [ -n "$extra" ] || local_session "$word" "$ticket"\n'),
    )
    for old, new in substitutions:
        if source.count(old) != 1:
            raise ValueError(f'{name}: guarded wake source anchor differs')
        source = source.replace(old, new)
    return source.encode()


def generate(output, scratch, doubao, xiaozhi):
    db = pinned(doubao, DOUBAO_SHA256)
    if not re.search(rb"(?m)^export DB_API_KEY=''\s*$", db):
        raise ValueError('Doubao baseline must be the empty-key template')
    rebuilt_db = integrate(db.decode(), 'doubao').encode()
    if payload_identity(rebuilt_db) != payload_identity(db):
        raise ValueError('Unexpected Doubao payload change while preparing declarations')
    (output / NAMES[0]).write_bytes(opt_in(guarded_cloud_wake(rebuilt_db, NAMES[0]), b'cloud-e2e'))

    xz = pinned(BASE / NAMES[1], '09ed8353b889da001324f5e85d90a234d52d9fa2acb5e9dd665b61fa0aa408bb')
    elf = xiaozhi.read_bytes()
    if elf[:4] != b'\x7fELF' or elf[18:20] != b'\x28\x00':
        raise ValueError('Xiaozhi requires an ARM ELF')
    xz = integrate(xz.decode(), 'xiaozhi').encode()
    xz = replace_payload(xz, b'$WORK/xz_client.gz', elf)
    (output / NAMES[1]).write_bytes(opt_in(guarded_cloud_wake(xz, NAMES[1]), b'cloud-e2e'))

    build_accounts(output)
    ds = pinned(BASE / NAMES[4], '84e8dfa47b2482afa6effd8e03599c4b737b0a18a42239919b7dc42841e83496')
    groups = payload_groups(ds)
    sealer = scratch / 'auth-seal'
    streamer = scratch / 'deepseek-stream'
    sealer.write_bytes(decode(groups[b'$WORK/auth-seal.gz']))
    streamer.write_bytes(decode(groups[b'$WORK/streamer.gz']))
    key = re.search(rb"printf '((?:\\[0-3][0-7]{2})+)' > \"\$WORK/auth-public.der\"", ds)
    if not key:
        raise ValueError('Cannot verify DeepSeek public key from the pinned baseline')
    der = bytes(int(v, 8) for v in re.findall(rb'\\([0-3][0-7]{2})', key[1]))
    build_deepseek(output, sealer=sealer, public_key=base64.b64encode(der).decode(),
                   voice=True, streamer=streamer)
    for name in NAMES[2:]:
        path = output / name
        path.write_bytes(opt_in(path.read_bytes(), b'account-text'))
    if payload_identity((output / NAMES[4]).read_bytes()) != payload_identity(ds):
        raise ValueError('DeepSeek embedded helpers no longer match the published baseline')


def verify(output, rom, webd, old_doubao):
    qemu = shutil.which('qemu-arm-static')
    if not qemu:
        raise ValueError('qemu-arm-static is required on the assembly host')
    shutil.copyfile(qemu, rom / 'qemu-arm-static')
    (rom / 'qemu-arm-static').chmod(0o755)
    (rom / 'tmp').mkdir(exist_ok=True)
    (rom / 'data/lx06').mkdir(parents=True, exist_ok=True)
    shutil.copyfile(webd, rom / 'tmp/lx06webd-new')
    (rom / 'tmp/lx06webd-new').chmod(0o755)

    def run(binary, *args, body=None):
        command = ['unshare', '--net', 'chroot', str(rom), '/qemu-arm-static', binary, *args]
        proc = subprocess.run(command, input=body, timeout=25, capture_output=True, text=True)
        if proc.returncode:
            raise ValueError(f'ARM validation failed: {binary} {args[:2]} (exit {proc.returncode})')
        return proc.stdout

    settings = '/usr/lib/lx06/script-settings'
    if (run('/usr/bin/lx06-dialogued', '--protocol').strip(),
            run('/usr/lib/lx06/account-wait', '--wait-protocol').strip()) != ('LX06DIALOGUE/1', 'LX06WAIT/1'):
        raise ValueError('Incompatible account voice runtime')

    checks = {}
    voice_fields = {'doubao_watch.sh': ('DB_IDLE_SECONDS', '121'), 'xz_watch.sh': ('XZ_INPUT_GAIN_DB', '1.25')}
    for name in NAMES:
        path = output / name
        data = path.read_bytes()
        if b'\r' in data or any(data[:8192].count(marker) != 1 for marker in (LOCAL, OFFICIAL, ADMISSION)):
            raise ValueError(f'{name}: incomplete wake markers or non-LF input')
        subprocess.run(['sh', '-n', str(path)], check=True, capture_output=True)
        helpers = [decode(packed) for packed in payload_groups(data).values()] + list(speed_payloads(data).values())
        if any(generic_secret(piece) for piece in [data, *helpers]):
            raise ValueError(f'{name}: non-placeholder credential found')
        for index, helper in enumerate(helpers):
            temp = rom / 'tmp' / f'{name}.{index}'
            temp.write_bytes(helper)
            headers = subprocess.check_output(['arm-linux-gnueabihf-readelf', '-hV', str(temp)], text=True)
            versions = [tuple(map(int, v.split('.'))) for v in re.findall(r'GLIBC_(2\.[0-9]+)', headers)]
            if not re.search(r'Machine:\s+ARM\s*$', headers, re.M) or any(v > (2, 25) for v in versions):
                raise ValueError(f'{name}: incompatible embedded ARM helper')
            if 'Requesting program interpreter' in subprocess.check_output(
                    ['arm-linux-gnueabihf-readelf', '-l', str(temp)], text=True):
                run('/lib/ld-linux-armhf.so.3', '--list', '/tmp/' + temp.name)
        target = rom / 'tmp' / name
        target.write_bytes(data)
        target.chmod(0o600)
        for parser in ('/usr/sbin/lx06webd', '/tmp/lx06webd-new'):
            if json.loads(run(parser, '--check-extension', '/tmp/' + name)).get('ok') is not True:
                raise ValueError(f'{name}: packed firmware parser rejected the upload')
        field, value = voice_fields.get(name, ('MODEL_IDLE_SECONDS', '121'))
        script = '/tmp/' + name
        declaration = json.loads(re.search(rb'(?m)^# LX06-EXTENSION-BEGIN\n# (.+)\n# LX06-EXTENSION-END$', data[:16384])[1])
        save_fields = next(action['fields'] for action in declaration['actions'] if action['id']=='save')
        if name == 'xz_watch.sh':
            # Exercise the deployed script entry, including the quoted xz.env
            # written at first install. Checking script-settings directly
            # would miss the variables that the shell imports before load.
            env_file = rom / 'data/lx06/xiaozhi/xz.env'
            env_file.parent.mkdir()
            saved_url = 'wss://legacy-fixture.invalid/xiaozhi/v1/'
            legacy_token = 'fixture-local-only-token'
            old_env = f"XZ_WS_URL='{saved_url}'\nXZ_ACCESS_TOKEN='{legacy_token}'\n"
            env_file.write_text(old_env, encoding='utf-8')
            load = json.loads(run('/bin/busybox', 'sh', script, '--web-action', 'load'))['values']
            if load.get('XZ_WS_URL') != saved_url or 'XZ_ACCESS_TOKEN' in load:
                raise ValueError('Xiaozhi legacy loader lost the address or exposed the token')
            next_url = 'wss://updated-fixture.invalid/xiaozhi/v1/'
            values = {name:load.get(name,'') for name in save_fields}
            values.update(XZ_WS_URL=next_url, XZ_ACCESS_TOKEN='')
            request = json.dumps({'action':'save','values':values}, ensure_ascii=False)
            run('/bin/busybox', 'sh', script, '--web-action', 'save', body=request)
            load = json.loads(run('/bin/busybox', 'sh', script, '--web-action', 'load'))['values']
            exported = run(settings, 'run', script, '/qemu-arm-static', '/bin/busybox', 'env')
            if (load.get('XZ_WS_URL') != next_url or 'XZ_ACCESS_TOKEN' in load
                    or f'XZ_ACCESS_TOKEN={legacy_token}' not in exported.splitlines()
                    or env_file.read_text(encoding='utf-8') != old_env):
                raise ValueError('Xiaozhi save did not preserve the legacy token with an empty password field')
        shown = json.loads(run(settings, 'show', script))['values']
        values = {name:shown.get(name,'') for name in save_fields}
        if field not in values:
            raise ValueError(f'{name}: saved field absent')
        values[field] = value
        request = json.dumps({'action':'save', 'values':values}, ensure_ascii=False)
        run(settings, 'save', script, body=request)
        if json.loads(run(settings, 'show', script))['values'].get(field) != value:
            raise ValueError(f'{name}: setting did not survive reload')
        exported = run(settings, 'run', script, '/qemu-arm-static', '/bin/busybox', 'env')
        if field + '=' + value not in exported.splitlines():
            raise ValueError(f'{name}: setting was not passed to the worker')
        checks[name] = {'bytes':len(data), 'sha256':digest(data), 'arm_web_parsers':'rc26 and hot-update',
                        'arm_settings_save_show_exec':True, 'embedded_helpers':payload_identity(data)}
        if name == 'xz_watch.sh':
            checks[name]['arm_legacy_quoted_config_load_save_keep_token'] = True

    # Reuse the installed Doubao path and existing persistent settings, just
    # as Web88 does on a same-name script upload. The token is synthetic.
    script = '/tmp/' + NAMES[0]
    target = rom / script.lstrip('/')
    new_doubao = target.read_bytes()
    target.write_bytes(old_doubao)
    schema = json.loads(re.search(rb'(?m)^# LX06-EXTENSION-BEGIN\n# (.+)\n# LX06-EXTENSION-END$', old_doubao[:16384])[1])
    names = next(action['fields'] for action in schema['actions'] if action['id']=='save')
    values = json.loads(run(settings, 'show', script))['values']
    save = {name:values.get(name,'') for name in names}
    save.update(DB_API_KEY='fixture-local-only-key', DB_BARGE_ANY='0')
    run(settings, 'save', script, body=json.dumps({'action':'save','values':save},ensure_ascii=False))
    target.write_bytes(new_doubao)
    shown = json.loads(run(settings, 'show', script))['values']
    if 'DB_API_KEY' in shown or shown.get('DB_BARGE_ANY') != '0':
        raise ValueError('Same-name Doubao update lost the saved mode or exposed a password')
    exported = run(settings, 'run', script, '/qemu-arm-static', '/bin/busybox', 'env')
    if 'DB_API_KEY=fixture-local-only-key' not in exported.splitlines():
        raise ValueError('Same-name Doubao update lost the saved key')
    checks[NAMES[0]]['same_name_saved_key_and_mode_preserved'] = True
    return checks


def package(args):
    archive = args.output.with_suffix('.zip')
    if args.output.exists() or archive.exists():
        raise ValueError('Choose a fresh output directory and ZIP')
    if digest(args.image.read_bytes()) != ROM_SHA256:
        raise ValueError('Use the frozen rc26 enhanced image')
    with tempfile.TemporaryDirectory(prefix='lx06-rc27-uploads-') as td:
        scratch = Path(td)
        generated = scratch / 'scripts'
        generated.mkdir()
        generate(generated, scratch, args.doubao, args.xiaozhi)
        rom = scratch / 'rom'
        subprocess.run(['unsquashfs', '-no-progress', '-d', str(rom), str(args.image)],
                       check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
        checks = verify(generated, rom, args.webd, pinned(args.doubao, DOUBAO_SHA256))
        (generated / 'provenance.json').write_text(json.dumps({
            'schema':'lx06-voice-uploads-test-v1', 'rom_sha256':ROM_SHA256,
            'webd_hotupdate_sha256':digest(args.webd.read_bytes()),
            'webd_rom_sha256':digest((rom/'usr/sbin/lx06webd').read_bytes()),
            'settings_rom_sha256':digest((rom/'usr/lib/lx06/script-settings').read_bytes()),
            'scripts':checks, 'provider_requests':0, 'device_access':False,
        }, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
        (generated / 'README.md').write_text(
            '# LX06 五平台测试脚本\n\n'
            '解压后通过音箱网页逐个上传同名 .sh 文件。保留文件名可以继续使用已保存的设置。'
            '首次使用时在扩展中填豆包 API Key，或保存小智连接地址和令牌后配对。'
            'ChatGPT、Grok、DeepSeek 通过对应的扩展登录。'
            '本包使用公开模板和凭据占位符。\n\n'
            '五份脚本均可在官方小爱与本地唤醒词的绑定菜单中选择。选择官方绑定后，'
            '喊「小爱同学」将尝试启动所选脚本。恢复「不绑定」即可回到官方小爱。'
            '豆包使用端到端直连。\n\n'
            '已用 rc26 镜像中的实际 ARM 设置程序验证保存、读取与导出，'
            '并用 rc26 和热更新的 ARM Web 程序验证五份完整脚本。'
            '账号服务和真机声学需分别实测。\n', encoding='utf-8')
        shutil.copytree(generated, args.output)
    with ZipFile(archive, 'x', ZIP_DEFLATED, compresslevel=9) as z:
        for path in sorted(args.output.iterdir()):
            z.write(path, path.name)
    with ZipFile(archive) as z:
        if z.testzip() is not None or set(z.namelist()) != {p.name for p in args.output.iterdir()}:
            raise ValueError('ZIP integrity check failed')
        if any(z.read(path.name) != path.read_bytes() for path in args.output.iterdir()):
            raise ValueError('ZIP member readback mismatch')
    print(json.dumps({'script_count':len(checks), 'archive_sha256':digest(archive.read_bytes()),
                      'archive_bytes':archive.stat().st_size}))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('image','webd','doubao','xiaozhi','output'):
        parser.add_argument('--' + key, required=True, type=Path)
    package(parser.parse_args())


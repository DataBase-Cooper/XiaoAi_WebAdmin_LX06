"""Build a private, standalone action script from the existing door.conf."""
import argparse
import hashlib
from pathlib import Path
import shlex


def build(config: Path, template: Path) -> bytes:
    fields = {}
    required = ('LOOKDOOR_PHONE', 'LOOKDOOR_PASSWORD', 'LOOKDOOR_DEVICE_ID', 'LOOKDOOR_EQUIPMENT_ID')
    for line in config.read_text(encoding='utf-8-sig').splitlines():
        tokens = shlex.split(line, comments=True)
        if not tokens:
            continue
        if len(tokens) != 1 or '=' not in tokens[0]:
            raise ValueError('Door config must contain literal variable assignments only')
        name, value = tokens[0].split('=', 1)
        if name not in required or name in fields or not value or any(c in value for c in '\r\n\x00'):
            raise ValueError('Invalid or duplicate door config field')
        fields[name] = value
    if set(fields) != set(required):
        raise ValueError('Missing door config fields')
    fields['LOOKDOOR_PASSWORD_MD5'] = hashlib.md5(fields.pop('LOOKDOOR_PASSWORD').encode()).hexdigest()
    assignments = '\n'.join(f'{k}={shlex.quote(v)}' for k, v in fields.items())
    source = template.read_text(encoding='utf-8')
    assert source.count('__DOOR_CONFIG__') == 1
    return source.replace('__DOOR_CONFIG__', assignments).encode()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('config', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    result = build(args.config, root/'runtime/door/door_open.sh.tpl')
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_bytes(result)
    args.output.chmod(0o600)
    print('Built private door script:', args.output, 'bytes:', len(result))


if __name__ == '__main__':
    main()

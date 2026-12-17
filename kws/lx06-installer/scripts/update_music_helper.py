"""Refresh the embedded ARM audio helper and music preset in a staged script."""
import argparse
import base64
import gzip
import hashlib
import io
from pathlib import Path
import tarfile
import json


def preset(script):
    doc = json.loads(script.split('# LX06-EXTENSION-BEGIN\n# ')[1].splitlines()[0])
    return next(field['default'] for field in doc['fields'] if field['name'] == 'mcp_channel_words')


def update(script, helper, catalog=None):
    if not helper.startswith(b'\x7fELF\x01\x01') or helper[18:20] != b'\x28\x00':
        raise ValueError('expected little-endian ARM ELF32')
    if catalog is not None and (not catalog.startswith(b'\x7fELF\x01\x01') or catalog[18:20] != b'\x28\x00'):
        raise ValueError('expected little-endian ARM catalog')
    source = Path(__file__).resolve().parents[1] / 'runtime/model-adapter/online_music_mcp.sh'
    # Both scripts share a single extracted bundle on low-RAM speakers.
    if '# LX06-MUSIC-MCP: 1\n' in script:
        before = preset(script)
        after = preset(source.read_text(encoding='utf-8'))
        if not before or script.count(before) != 1 or len(after.encode()) > 1536:
            raise ValueError('invalid music preset')
        script = script.replace(before, after)
    marker = '# LX06-MUSIC-PAYLOAD-BEGIN\n'
    start = script.index(marker) + len(marker)
    end = script.index('# LX06-MUSIC-PAYLOAD-END', start)
    old = base64.b64decode(''.join(line[7:] for line in script[start:end].splitlines()
                                   if line.startswith('# data ')), validate=True)
    digest = 'bundled_music_sha=' + hashlib.sha256(old).hexdigest()
    if script.count(digest) != 1:
        raise ValueError('invalid bundle digest')
    out = io.BytesIO()
    with tarfile.open(fileobj=io.BytesIO(old), mode='r:gz') as src, \
         tarfile.open(fileobj=out, mode='w', format=tarfile.GNU_FORMAT) as dest:
        if src.getnames().count('douyin-helper') != 1:
            raise ValueError('missing or duplicate helper')
        if catalog is not None and src.getnames().count('bilibili-catalog') != 1:
            raise ValueError('missing or duplicate catalog')
        for member in src:
            if not member.isfile():
                raise ValueError('invalid entry')
            data = helper if member.name == 'douyin-helper' else src.extractfile(member).read()
            if member.name == 'bilibili-catalog' and catalog is not None:
                data = catalog
            member.size = len(data)
            dest.addfile(member, io.BytesIO(data))
    bundle = gzip.compress(out.getvalue(), mtime=0)
    lines = ''.join('# data ' + line + '\n' for line in base64.encodebytes(bundle).decode().splitlines())
    return (script[:start] + lines + script[end:]).replace(
        digest, 'bundled_music_sha=' + hashlib.sha256(bundle).hexdigest())


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('base', type=Path)
    parser.add_argument('helper', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--catalog', type=Path)
    args = parser.parse_args()
    if args.output.resolve() == args.base.resolve():
        parser.error('use a separate output file to preserve the base release')
    args.output.write_bytes(update(args.base.read_text(encoding='utf-8'), args.helper.read_bytes(),
                                   args.catalog.read_bytes() if args.catalog else None).encode())

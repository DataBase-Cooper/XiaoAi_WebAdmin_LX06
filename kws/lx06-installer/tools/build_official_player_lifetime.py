#!/usr/bin/env python3
"""Build the exact-stock player lifetime DSO offline; never install or start it."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shlex
import shutil
import subprocess
import tempfile

SUPPORTED = {
    'usr/bin/miplayer': 'a3ca2e652bd8468cdb161031760370c36e01acc1b9512e29b04685342fe5aa5e',
    'usr/lib/libxiaomimediaplayerlite.so': 'd8db5a3721ad07a8539c3528cbf1b1c4e53d9e7437175a69cd6b5ec87e3172a3',
    'usr/lib/libffmpeg-miplayer.so': '345ba4c5ffea7994e8ee320446a0cbeb7bc7b5a5ac715ab8120972ed332b802f',
    'lib/libc.so.6': 'bb3519e0960b2e0a6c0f7d68cd216276ad4ca69d8f2df297f0afd5da504aaec3',
    'lib/libpthread.so.0': 'dc0a4526d6f0b43f1f1589c0dfb94a7560bc6a051fa06b7d65393c7b671b1c60',
    'lib/libdl.so.2': '5bba721934c37e7a1c14f7c2d0c36034af5709c932c555c2463fb23900a83abd',
    'lib/libgcc_s.so.1': '956e88d402565f284730b1ab4a9b0c7e9fe117b1da5004f607344a7cadb80bb8',
    'lib/ld-linux-armhf.so.3': '173d43fb858d61f301d41f652fd361a3559d18c96ce7cf35356efac4e8226a92',
}
REQUIRED = ('libvlc_media_player_new', 'libvlc_media_player_retain',
            'libvlc_media_player_release', 'libvlc_media_player_stop',
            'libvlc_media_player_set_media', 'libvlc_media_player_play',
            'vlc_object_release')
INSTALLER = Path('kws/lx06-installer')
HASH_DIR = Path('docs/plan/parallel-evidence/a/settings-draft')
VENDOR = INSTALLER / 'hooks/unified/dropbear-2017.75'
TRANSLATION_UNITS = {
    'observer': INSTALLER / 'hooks/xiaoai/official-player-lifetime.c',
    'identity': INSTALLER / 'hooks/xiaoai/official-player-identity.c',
    'hash': HASH_DIR / 'schedule-hash.c',
    'sha256': VENDOR / 'libtomcrypt/src/hashes/sha2/sha256.c',
}


def source_files(source):
    """The reusable build's complete repository-relative source closure."""
    root = source.resolve().parents[1]
    required = [*TRANSLATION_UNITS.values(),
                INSTALLER / 'hooks/xiaoai/official-player-lifetime.h',
                INSTALLER / 'hooks/xiaoai/official-player-identity.h',
                HASH_DIR / 'schedule-hash.h', VENDOR / 'options.h',
                VENDOR / 'sysoptions.h', VENDOR / 'libtomcrypt/LICENSE']
    required += sorted(path.relative_to(root) for path in
                       (root / VENDOR / 'libtomcrypt/src/headers').glob('*.h'))
    if not (root / VENDOR / 'libtomcrypt/src/headers/tomcrypt.h').is_file():
        raise ValueError('missing existing LibTomCrypt headers')
    for relative in required:
        path = root / relative
        if not path.is_file() or not path.resolve().is_relative_to(root):
            raise ValueError('missing or external build source: ' + str(relative))
    return required


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def build(stock, source, output, cc='arm-linux-gnueabihf-gcc'):
    stock, source, output = stock.resolve(), source.resolve(), output.absolute()
    if output.exists():
        raise ValueError('output already exists; preserve it and choose a new directory')
    for name, expected in SUPPORTED.items():
        path = stock / name
        if not path.resolve().is_relative_to(stock) or digest(path) != expected:
            raise ValueError('unsupported stock input: ' + name)
    source_root = source.parents[1]
    required_sources = source_files(source)
    tools = {name: shutil.which(name) for name in (cc, 'arm-linux-gnueabihf-readelf')}
    if not all(tools.values()):
        raise ValueError('ARM compiler and readelf must be available')
    output.mkdir(parents=True, exist_ok=False)
    commands, observed, links = [], [], []

    def run(tag, args):
        args = list(map(str, args))
        commands.append(args)
        result = subprocess.run(args, capture_output=True, text=True, check=False)
        (output / (tag + '.txt')).write_text(result.stdout + result.stderr)
        if result.returncode:
            raise RuntimeError(tag + ' failed; raw output preserved')
        return result.stdout

    def save(path, category):
        path = path.resolve()
        sha = digest(path)
        target = output / 'inputs' / sha
        target.parent.mkdir(exist_ok=True)
        if not target.exists():
            shutil.copyfile(path, target)
        row = dict(path=str(path), sha256=sha, snapshot='inputs/' + sha, category=category)
        observed.append(row)
        return row

    report = dict(status='FAIL', runtime_authorized=False, global_idle_authority=False,
                  stock_fingerprints=SUPPORTED, commands=commands, inputs=observed,
                  loader_activation=False, source_closure=[], translation_units=[])
    try:
        readelf = tools['arm-linux-gnueabihf-readelf']
        save(Path(__file__), 'builder source')
        for name in SUPPORTED:
            save(stock / name, 'stock ABI input')
        syms = run('stock-symbols', [readelf, '--dyn-syms', '-W', stock / 'usr/lib/libxiaomimediaplayerlite.so'])
        for name in REQUIRED:
            if not re.search(r'\bGLOBAL\s+DEFAULT\s+\d+\s+' + re.escape(name) + r'(?:@@\S+)?\s*$', syms, re.M):
                raise RuntimeError('required stock symbol absent: ' + name)
        with tempfile.TemporaryDirectory(prefix='lx06-player-build-') as tmp:
            work = Path(tmp)
            for relative in required_sources:
                original = source_root / relative
                row = save(original, 'declared source closure')
                report['source_closure'].append(dict(relative=str(relative), sha256=row['sha256']))
                target = work / relative
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(original, target)
            version = run('compiler', [tools[cc], '--version'])
            report['compiler'] = dict(path=tools[cc], sha256=digest(Path(tools[cc])), version=version.splitlines()[0])
            objects = []
            includes = [work / INSTALLER / 'hooks/xiaoai', work / HASH_DIR,
                        work / VENDOR, work / VENDOR / 'libtomcrypt/src/headers']
            for name, relative in TRANSLATION_UNITS.items():
                obj, dep = work / (name + '.o'), output / (name + '.d')
                run('compile-' + name, [tools[cc], '-std=c11', '-O2', '-fPIC', '-Wall', '-Wextra', '-Werror',
                     '-D_TIME_BITS=32', '-D_FILE_OFFSET_BITS=32', '-DARGTYPE=4',
                     *('-I' + str(path) for path in includes), '-MD', '-MF', dep,
                     '-fstack-usage', '-c', work / relative, '-o', obj])
                dependencies = [save(Path(path), 'translation unit input') for path in
                                shlex.split(dep.read_text().replace('\\\n', ' ').split(':', 1)[1])]
                report['translation_units'].append(dict(name=name, source=str(relative),
                    object_sha256=digest(obj), dependencies=dependencies))
                shutil.copyfile(obj.with_suffix('.su'), output / (name + '.su'))
                objects.append(obj)
            crt = {name: Path(run(name.replace('.', '-'), [tools[cc], '-print-file-name=' + name]).strip())
                   for name in ('crti.o', 'crtbeginS.o', 'crtendS.o', 'crtn.o', 'libgcc.a')}
            library = output / 'official-player-lifetime.so'
            inputs = [crt['crti.o'], crt['crtbeginS.o'], *objects,
                      stock / 'lib/libdl.so.2', stock / 'lib/libpthread.so.0',
                      stock / 'lib/libc.so.6', stock / 'lib/libgcc_s.so.1',
                      stock / 'lib/ld-linux-armhf.so.3', crt['libgcc.a'],
                      crt['crtendS.o'], crt['crtn.o']]
            for path in inputs:
                links.append(save(path, 'link input'))
            run('link', [tools[cc], '-nostdlib', '-shared', '-Wl,-z,defs,-z,now,-z,relro',
                         '-Wl,-soname,official-player-lifetime.so', *inputs, '-o', library])
            dynamic = run('dynamic', [readelf, '-dW', library])
            exports = run('symbols', [readelf, '--dyn-syms', '-W', library])
            run('versions', [readelf, '--version-info', '-W', library])
            for name in (*REQUIRED, 'lx06_official_player_token', 'lx06_official_player_read', 'lx06_official_player_totals'):
                if not re.search(r'\bGLOBAL\s+DEFAULT\s+\d+\s+' + re.escape(name) + r'\s*$', exports, re.M):
                    raise RuntimeError('built export absent: ' + name)
            if '(TEXTREL)' in dynamic:
                raise RuntimeError('unexpected text relocation')
            report.update(status='BUILT_NOT_INSTALLED', library_sha256=digest(library),
                          library='official-player-lifetime.so', link_inputs=links,
                          runtime_identity_guard=True,
                          note='Exact player image guard is built; preload installation, complete ownership and global idle remain unaccepted.')
    except Exception as error:
        report['error'] = str(error)
        raise
    finally:
        (output / 'manifest.json').write_text(json.dumps(report, indent=2) + '\n')
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--stock-root', required=True, type=Path)
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    report = build(args.stock_root, Path(__file__).resolve().parents[1], args.output)
    print(json.dumps({'status': report['status'], 'sha256': report['library_sha256']}))


if __name__ == '__main__':
    main()

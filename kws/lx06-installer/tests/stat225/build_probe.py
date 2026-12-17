#!/usr/bin/env python3
"""Build the silent ARM burst probe; optionally run it under host QEMU only."""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
    return module


def build_probe(output, *, linkage='dynamic', source_text=None, source_edits=None):
    """Exercise the original adapter/compiler closure with synthetic inputs only.

    Stage exact source and sysroot bytes on the Linux output filesystem. No
    application caller is changed or built. The temporary adapter is process
    local and its provenance is explicitly marked as a synthetic probe.
    """
    import shutil
    source_build = load('oem_source_build', ROOT/'scripts/parallel_build.py')
    compiler = source_build._compiler
    sr = ROOT/'sysroot/oem-glibc-2.25'
    original = compiler.Closure(ROOT)
    sources = [Path(__file__).with_name('burst.c'), ROOT/'hooks/robust/stat225_shim.c']
    if linkage != 'static':
        sources.append(ROOT/'hooks/robust/shim225.c')
    policy = [ROOT/'scripts'/name for name in ('parallel_build.py', 'parallel_compiler.py',
              'parallel_sysroot.py', 'parallel_contracts.py')]
    original.observe([Path(__file__), *sources, *policy])
    pinned = compiler._sysroot.snapshot(sr/'lib')
    out = Path(output).resolve(); out.mkdir(parents=True, exist_ok=False)
    staged = out/'source'; staged.mkdir()
    for path in sources:
        (staged/path.name).write_bytes(path.read_bytes())
    if source_text is not None:
        (staged/'burst.c').write_text(source_text)
    installer = out/'candidate/kws/lx06-installer'
    (installer/'scripts').mkdir(parents=True)
    for path in policy:
        (installer/'scripts'/path.name).write_bytes(path.read_bytes())
    shutil.copytree(sr, installer/'sysroot/oem-glibc-2.25')
    build = load('oem_staged_build', installer/'scripts/parallel_build.py')
    compiler = build._compiler
    libraries = installer/'sysroot/oem-glibc-2.25/lib'
    if compiler._sysroot.snapshot(libraries) != pinned:
        raise ValueError('probe staging changed fixed sysroot')
    for name, (before, after) in (source_edits or {}).items():
        path = staged/name
        text = path.read_text()
        if before not in text:
            raise ValueError('probe mutation target missing')
        path.write_text(text.replace(before, after))
    cc = build.tool_path('arm-linux-gnueabihf-gcc')
    tools = [build.tool_path('arm-linux-gnueabihf-'+name) for name in ('readelf', 'nm', 'objdump')]
    name = 'stat225-probe'
    compiler.ADAPTERS[name] = ('stat225-burst', linkage, [str(staged/path.name) for path in sources])
    try:
        discovery_root = out/'discovery'; discovery_root.mkdir()
        discovery = compiler.discover_component(name, discovery_root, libraries, cc, tools)
        binary, closure, details = compiler.compile_component(name, out, libraries, cc, tools,
                                                              discovery=discovery)
        audit = (build.inspect_static(binary) if linkage == 'static' else
                 build.inspect_elf(binary, libraries, shared=linkage == 'shared', require_shims=True))
        result = dict(stage='relinked_abi_checked_not_arm_loaded', synthetic_probe=True,
                      runtime_authorized=False, sysroot=pinned,
                      original_sources=original.report(), compiler=details, **audit,
                      stat_bridge_check=build.inspect_stat_bridge(binary), device='pending actual LX06 verification')
        original.verify(); discovery.verify(); closure.verify()
        source_build._sysroot.verify_unchanged(sr/'lib', pinned)
        (out/'result.json').write_text(json.dumps(result, indent=2, ensure_ascii=False)+'\n', encoding='utf-8')
        return binary, result
    except subprocess.CalledProcessError as error:
        # Preserve actual compiler diagnostics in a failing unittest/CLI raw.
        for payload in (error.output, error.stderr):
            if payload:
                sys.stderr.write(payload.decode('utf-8', errors='replace'))
        raise
    finally:
        del compiler.ADAPTERS[name]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True, help='new Linux isolated output directory')
    parser.add_argument('--qemu-host', action='store_true', help='host evidence only, never device acceptance')
    args = parser.parse_args()
    binary, result = build_probe(args.output)
    if args.qemu_host:
        run = ['qemu-arm', '-L', str(args.output.resolve()/'candidate/kws/lx06-installer/sysroot/oem-glibc-2.25'), str(binary)]
        result['qemu_burst'] = subprocess.check_output([*run, '10000'], text=True, timeout=60).strip()
        for _ in range(100):
            subprocess.run([*run, '10'], check=True, stdout=subprocess.DEVNULL, timeout=10)
        result['qemu_sequential_starts'] = 100
        (args.output/'result.json').write_text(json.dumps(result, indent=2, ensure_ascii=False)+'\n', encoding='utf-8')
    print(json.dumps(result, ensure_ascii=False))


if __name__ == '__main__': main()

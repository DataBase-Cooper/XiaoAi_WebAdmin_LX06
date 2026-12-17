#!/usr/bin/env python3
"""Run the unchanged stock miplayer CLI locally under qemu, with no devices."""
import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import resource
import shlex
import shutil
import signal
import socket
import subprocess
import tempfile
import time


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--stock-root', required=True, type=Path)
    ap.add_argument('--output', required=True, type=Path)
    ap.add_argument('--product-only', action='store_true',
                    help='reuse the separately frozen original CLI baseline; run only affected product/loader cases')
    args = ap.parse_args()
    stock = args.stock_root.resolve()
    out = args.output.absolute()
    out.mkdir(parents=True, exist_ok=False)
    work = Path(tempfile.mkdtemp(prefix='lx06-original-miplayer-', dir='/var/tmp'))
    source = Path(__file__).resolve().parents[2]
    source_root = source.parents[1]
    bootstrap_spec = importlib.util.spec_from_file_location('player_build_source', source / 'tools/build_official_player_lifetime.py')
    bootstrap = importlib.util.module_from_spec(bootstrap_spec)
    bootstrap_spec.loader.exec_module(bootstrap)
    required = bootstrap.source_files(source) + [
        bootstrap.INSTALLER / 'tools/build_official_player_lifetime.py',
        bootstrap.INSTALLER / 'tests/official-player-lifetime-cli/test_cli.py',
        bootstrap.INSTALLER / 'tests/official-player-lifetime-cli/audit.c',
    ]
    repo_root = work / 'repo'
    repo = repo_root / bootstrap.INSTALLER
    snapshot = []
    for relative in required:
        original = source_root / relative
        target = repo_root / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(original, target)
        if sha(original) != sha(target):
            raise RuntimeError('source changed while taking build snapshot: ' + str(relative))
        snapshot.append(dict(path=str(relative), sha256=sha(target)))
    shutil.copytree(repo_root, out / 'source')
    tree = work / 'root'
    (tree / 'tmp').mkdir(parents=True)
    (tree / 'dev').mkdir()
    (tree / 'dev/null').touch(mode=0o666)
    commands, stock_inputs, results = [], [], []
    report = dict(status='FAIL', runtime_authorized=False, global_idle_authority=False,
                  private_root=str(tree), private_repo=str(repo),
                  stock_inputs=stock_inputs, commands=commands, results=results,
                  source_snapshot=snapshot, original_baseline_repeated=not args.product_only)

    def run(tag, command):
        command = list(map(str, command))
        commands.append(command)
        p = subprocess.run(command, capture_output=True, text=True, timeout=30)
        (out / (tag + '.txt')).write_text(p.stdout + p.stderr)
        (out / (tag + '-result.json')).write_text(json.dumps({'exit_code': p.returncode, 'command': command}) + '\n')
        if p.returncode:
            raise RuntimeError(tag + ' failed; original output preserved')
        return p.stdout

    def copy_dependency(name):
        origin = next((stock / part / name for part in ('lib', 'usr/lib')
                       if (stock / part / name).exists()), None)
        if origin is None:
            raise RuntimeError('stock dependency missing: ' + name)
        relative = origin.relative_to(stock)
        dest = tree / relative
        if dest.exists():
            return
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(origin, dest)
        stock_inputs.append(dict(path=str(origin), relative=str(relative), sha256=sha(origin)))
        dynamic = subprocess.check_output(['arm-linux-gnueabihf-readelf', '-d', str(origin)], text=True)
        for dep in re.findall(r'\(NEEDED\).*?\[([^]]+)\]', dynamic):
            copy_dependency(dep)

    def clip_inputs(dep):
        rows = []
        for item in shlex.split(dep.read_text().replace('\\\n', ' ').split(':', 1)[1]):
            p = Path(item).resolve()
            value = sha(p)
            dest = out / 'audit-inputs' / value
            dest.parent.mkdir(exist_ok=True)
            if not dest.exists():
                shutil.copyfile(p, dest)
            rows.append(dict(path=str(p), sha256=value, snapshot='audit-inputs/' + value))
        (out / 'audit-dependencies.json').write_text(json.dumps(rows, indent=2) + '\n')

    def invoke_case(name, preload=None, hold=False):
        evidence = out / name
        evidence.mkdir()
        sock_path = tree / 'tmp/events.sock'
        if sock_path.exists():
            sock_path.unlink()
        observations = tree / 'tmp/lifetime-observations.jsonl'
        if observations.exists():
            observations.unlink()
        barrier_path = tree / 'tmp/release-callback'
        if hold:
            os.mkfifo(barrier_path)
            barrier = os.open(barrier_path, os.O_RDWR | os.O_CLOEXEC)
        else:
            barrier = None
        events = b''
        server = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        server.bind(str(sock_path))
        server.listen(1)
        server.settimeout(15)
        cmd = ['unshare', '--net', 'strace', '-f', '-qq', '-e', 'trace=network,openat,clone,clone3',
               '-o', str(evidence / 'syscalls.txt'), 'chroot', str(tree), '/qemu-arm-static']
        if preload:
            cmd += ['-E', 'LD_PRELOAD=' + preload]
        cmd += ['/usr/bin/miplayer', '--file', 'file:///tmp/invalid.fixture', '--socket', '/tmp/events.sock']
        commands.append(cmd)

        def setup():
            resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
        process = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                   start_new_session=True, preexec_fn=setup,
                                   env=dict(PATH='/usr/sbin:/usr/bin:/sbin:/bin', LANG='C'))
        failure = None
        try:
            connection, _ = server.accept()
            with connection:
                connection.settimeout(15)
                while len(events) < 128:
                    part = connection.recv(128 - len(events))
                    if not part:
                        raise RuntimeError('original CLI closed before error event')
                    events += part
                if hold:
                    deadline = time.monotonic() + 10
                    while time.monotonic() < deadline:
                        data = observations.read_text() if observations.exists() else ''
                        if 'original_error_delivered_callback_held' in data:
                            break
                        if process.poll() is not None:
                            raise RuntimeError('CLI exited before callback barrier')
                        time.sleep(.01)
                    else:
                        raise RuntimeError('callback barrier observation missing')
                    held = [json.loads(row) for row in data.splitlines()]
                    row = held[-1]
                    if row['stage'] != 'original_error_delivered_callback_held' or row['occupied'] != 1 or row['unknown'] or not row['references']:
                        raise RuntimeError('actual error callback falsely retired its owner')
                    (evidence / 'held-callback.json').write_text(json.dumps(held, indent=2) + '\n')
                    os.write(barrier, b'R')
            stdout, stderr = process.communicate(timeout=15)
        except Exception as error:
            failure = str(error)
            os.killpg(process.pid, signal.SIGKILL)
            stdout, stderr = process.communicate()
        finally:
            server.close()
            if barrier is not None:
                os.close(barrier)
        (evidence / 'stdout.txt').write_bytes(stdout)
        (evidence / 'stderr.txt').write_bytes(stderr)
        (evidence / 'original-consumer-events.bin').write_bytes(events)
        if observations.exists():
            shutil.copyfile(observations, evidence / observations.name)
        trace = (evidence / 'syscalls.txt').read_text()
        net = [row for row in trace.splitlines() if re.search(r'\b(?:socket|connect|sendto|sendmsg|recvfrom|recvmsg|bind|listen|accept)\(', row)]
        forbidden = [row for row in trace.splitlines() if 'openat(' in row and any(p in row for p in ('/data/miio', '/dev/snd', '/dev/dsp'))]
        inet = [row for row in net if 'AF_INET' in row]
        (evidence / 'network-calls.json').write_text(json.dumps(net, indent=2) + '\n')
        result = dict(name=name, exit_code=process.returncode, error=failure,
                      events_hex=events.hex(), forbidden_access=forbidden, inet_calls=inet)
        results.append(result)
        if failure or process.returncode or events != expected_frame or forbidden or inet:
            raise RuntimeError('original CLI case failed: ' + name)
        return result

    try:
        spec = importlib.util.spec_from_file_location('player_build', repo / 'tools/build_official_player_lifetime.py')
        builder = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(builder)
        build = builder.build(stock, repo, out / 'build')
        report['build_library_sha256'] = build['library_sha256']
        if {row['name'] for row in build['translation_units']} != set(builder.TRANSLATION_UNITS):
            raise RuntimeError('builder omitted a declared translation unit')
        expected_sources = {str(path): sha(repo_root / path) for path in builder.source_files(repo)}
        if {row['relative']: row['sha256'] for row in build['source_closure']} != expected_sources:
            raise RuntimeError('builder source closure differs from exact snapshot')
        for unit in build['translation_units']:
            if not unit['dependencies'] or not any(row['sha256'] == unit['object_sha256'] for row in build['link_inputs']):
                raise RuntimeError('compiled dependency or object missing from final link')
        report['complete_declared_source_closure'] = True
        # A one-byte incompatible vendor input must be rejected before compilation.
        bad = work / 'bad-stock'
        for relative in builder.SUPPORTED:
            dest = bad / relative
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(stock / relative, dest)
        incompatible = bad / 'usr/lib/libxiaomimediaplayerlite.so'
        original = incompatible.read_bytes()
        incompatible.write_bytes(original[:-1] + bytes([original[-1] ^ 1]))
        try:
            builder.build(bad, repo, out / 'rejected-build')
            raise AssertionError('incompatible stock accepted')
        except ValueError as error:
            if 'unsupported stock input' not in str(error) or (out / 'rejected-build').exists():
                raise
            report['incompatible_stock_rejected'] = str(error)
        try:
            builder.build(stock, repo, out / 'build')
            raise AssertionError('existing output overwritten')
        except ValueError as error:
            if 'output already exists' not in str(error):
                raise
            report['existing_output_preserved'] = True
        executable = stock / 'usr/bin/miplayer'
        # The exact OEM CLI sends a fixed 128-byte frame from its error literal,
        # including following read-only literals. Preserve and compare every
        # byte; do not silently replace the actual ABI with an invented "error".
        blob = executable.read_bytes()
        marker = b'error\n\0handle_error_event endl\n\0'
        if blob.count(marker) != 1:
            raise RuntimeError('exact OEM error-frame source is ambiguous')
        frame_start = blob.index(marker)
        expected_frame = blob[frame_start:frame_start + 128]
        (out / 'expected-original-error-frame.bin').write_bytes(expected_frame)
        report['expected_error_frame_sha256'] = hashlib.sha256(expected_frame).hexdigest()
        (tree / 'usr/bin').mkdir(parents=True)
        shutil.copyfile(executable, tree / 'usr/bin/miplayer')
        (tree / 'usr/bin/miplayer').chmod(0o755)
        stock_inputs.append(dict(path=str(executable), relative='usr/bin/miplayer', sha256=sha(executable)))
        dynamic = subprocess.check_output(['arm-linux-gnueabihf-readelf', '-d', str(executable)], text=True)
        for name in re.findall(r'\(NEEDED\).*?\[([^]]+)\]', dynamic):
            copy_dependency(name)
        copy_dependency('ld-linux-armhf.so.3')
        (tree / 'lib/ld-linux-armhf.so.3').chmod(0o755)
        shutil.copyfile(shutil.which('qemu-arm-static'), tree / 'qemu-arm-static')
        (tree / 'qemu-arm-static').chmod(0o755)
        library = tree / 'usr/lib/official-player-lifetime.so'
        shutil.copyfile(out / 'build/official-player-lifetime.so', library)
        (tree / 'tmp/invalid.fixture').write_bytes(b'LX06 synthetic invalid local media; no recording or user data.\n')
        loader = run('original-loader', ['unshare', '--net', 'chroot', tree, '/qemu-arm-static',
                     '-E', 'LD_PRELOAD=/usr/lib/official-player-lifetime.so',
                     '/lib/ld-linux-armhf.so.3', '--list', '/usr/bin/miplayer'])
        if 'official-player-lifetime.so' not in loader:
            raise RuntimeError('original loader did not resolve product')
        fixture = repo / 'tests/official-player-lifetime-cli/audit.c'
        obj, dep = work / 'audit.o', out / 'audit.d'
        run('compile-audit', ['arm-linux-gnueabihf-gcc', '-std=c11', '-O2', '-fPIC', '-Wall', '-Wextra', '-Werror',
             '-D_TIME_BITS=32', '-D_FILE_OFFSET_BITS=32', '-I' + str(repo / 'hooks/xiaoai'), '-MD', '-MF', dep,
             '-c', fixture, '-o', obj])
        clip_inputs(dep)
        crt = {name: Path(subprocess.check_output(['arm-linux-gnueabihf-gcc', '-print-file-name=' + name], text=True).strip())
               for name in ('crti.o', 'crtbeginS.o', 'crtendS.o', 'crtn.o', 'libgcc.a')}
        link_inputs = [crt['crti.o'], crt['crtbeginS.o'], obj, library, tree / 'lib/libdl.so.2',
                       tree / 'lib/libpthread.so.0', tree / 'lib/libc.so.6', tree / 'lib/libgcc_s.so.1',
                       crt['libgcc.a'], crt['crtendS.o'], crt['crtn.o']]
        run('link-audit', ['arm-linux-gnueabihf-gcc', '-nostdlib', '-shared', '-Wl,-z,defs,-z,now,-z,relro',
             *link_inputs, '-o', tree / 'usr/lib/cli-audit.so'])
        link_rows = []
        for p in link_inputs:
            value = sha(p)
            dest = out / 'audit-link-inputs' / value
            dest.parent.mkdir(exist_ok=True)
            shutil.copyfile(p, dest)
            link_rows.append(dict(path=str(p), sha256=value))
        (out / 'audit-link-inputs.json').write_text(json.dumps(link_rows, indent=2) + '\n')
        shutil.copyfile(tree / 'usr/lib/cli-audit.so', out / 'cli-audit.so')
        if not args.product_only:
            invoke_case('original-without-preload')
        invoke_case('original-with-product', '/usr/lib/official-player-lifetime.so')
        invoke_case('original-with-held-callback', '/usr/lib/cli-audit.so:/usr/lib/official-player-lifetime.so', True)
        observed = [json.loads(row) for row in (out / 'original-with-held-callback/lifetime-observations.jsonl').read_text().splitlines()]
        expected = ['original_factory_returned', 'original_set_media_returned',
                    'original_error_delivered_callback_held', 'original_error_callback_released',
                    'original_cli_process_exit_still_occupied']
        if [row['stage'] for row in observed] != expected or len({row['generation'] for row in observed}) != 1:
            raise RuntimeError('unexpected original-consumer observation sequence')
        if observed[1]['media_generation'] != observed[0]['media_generation'] + 1:
            raise RuntimeError('actual original set_media did not reach product observer')
        if any(sha(repo_root / item['path']) != item['sha256'] for item in snapshot):
            raise RuntimeError('snapshot source changed during consumer run')
        report.update(status='PASS_ORIGINAL_MIPLAYER_CLI_LOADER_AND_OCCUPIED_ERROR',
                      original_library_modified=False, device_operations=False,
                      meaningful_behavior='Exact original CLI error frame delivered with product preload; original notification worker held while exact player stays occupied.')
    except Exception as error:
        report['error'] = str(error)
    finally:
        (out / 'result.json').write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps(dict(output=str(out), status=report['status'], error=report.get('error')), indent=2))
    return 0 if report['status'].startswith('PASS_') else 1


if __name__ == '__main__':
    raise SystemExit(main())

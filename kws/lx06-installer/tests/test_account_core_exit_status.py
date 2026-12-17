#!/usr/bin/env python3
"""Offline: actual account wrapper and session-run, synthetic core only.

Run in a private mount+network namespace with private /tmp. No provider scripts.
"""
import os
import pathlib
import signal
import subprocess
import tempfile
import time

ROOT = pathlib.Path(__file__).resolve().parents[1]


def main():
    # This fixture's production wrapper uses absolute /tmp and fixed lock names.
    # Refuse execution unless /tmp is tmpfs in a private mount namespace.
    if os.stat('/proc/self/ns/mnt').st_ino == os.stat('/proc/1/ns/mnt').st_ino:
        raise RuntimeError('requires a private mount namespace')
    mounts = pathlib.Path('/proc/self/mountinfo').read_text().splitlines()
    if not any(' /tmp ' in line and ' - tmpfs ' in line for line in mounts):
        raise RuntimeError('requires a private tmpfs mounted at /tmp')
    with tempfile.TemporaryDirectory(prefix='account-exit-', dir='/tmp') as temp:
        d = pathlib.Path(temp)
        (d / 'meminfo').write_text('MemFree: 100000 kB\nMemAvailable: 100000 kB\n')
        subprocess.run(['cc', '-O2', '-Wall', '-Wextra', '-Werror',
                        f'-DLX06_SESSION_FILE="{d}/lease"',
                        f'-DLX06_MEMINFO_FILE="{d}/meminfo"',
                        str(ROOT / 'hooks/xiaoai/session-run.c'), '-o', str(d / 'session-run')], check=True)
        wrapper = d / 'account.sh'
        wrapper.write_bytes(b'#!/bin/sh\nMODEL_ID=fixture\n' + (ROOT / 'runtime/model-adapter/account-voice.sh').read_bytes())
        wrapper.chmod(0o700)
        core = d / 'core'
        core.write_text('''#!/bin/sh
if [ "$1" = --protocol ]; then echo LX06DIALOGUE/1; exit 0; fi
printf '%s' "$$" > "$TEST_CORE_PID"
if [ "${TEST_HTTP:-}" = yes ]; then
  while [ ! -f "$TEST_HTTP_PID" ]; do sleep 0.01; done
fi
if [ "${TEST_WAIT:-}" = yes ]; then
  trap 'exit 0' TERM INT HUP
  while :; do sleep 0.05; done
fi
if [ "${TEST_SIGNAL:-}" = yes ]; then kill -TERM "$$"; fi
exit "$TEST_STATUS"
''')
        core.chmod(0o700)
        env = dict(os.environ, LX06_DIALOGUED=str(core), TEST_CORE_PID=str(d / 'core.pid'))
        shell_commands = [('host-sh', ['sh']), ('busybox-ash', ['/usr/bin/busybox', 'sh'])]
        stock = ROOT / 'build/native-ready-offline-attempt2/stock-root'
        arm_busybox = stock / 'bin/busybox'
        if arm_busybox.exists():
            shell_commands.append(('qemu-arm-busybox-ash', ['qemu-arm', '-L', str(stock), str(arm_busybox), 'sh']))
        for shell_name, shell in shell_commands:
            missing = subprocess.run([*shell, str(wrapper), '--session-worker'], env=dict(env, LX06_DIALOGUED=str(d / 'missing')), capture_output=True, text=True, timeout=10)
            assert missing.returncode != 0, (shell_name, 'missing core reported success', missing.stdout)
            for status, expected in [(0, 0), (1, 1), (2, 2), (42, 42), (75, 75), (125, 125)]:
                env['TEST_STATUS'] = str(status)
                r = subprocess.run([str(d / 'session-run'), 'run', 'synthetic', *shell, str(wrapper), '--session-worker', 'fixture'], env=env, capture_output=True, text=True, timeout=10)
                assert r.returncode == expected, f'{shell_name} core {status}: got {r.returncode}, expected {expected}; {r.stderr}'
                assert (d / 'lease').stat().st_size == 0
                assert not list(pathlib.Path('/tmp').glob('lx06-account-mic.*')), 'worker session directory leaked'
                print(f'{shell_name} core={status} session-run={r.returncode} lease=cleared cleanup=ok', flush=True)
        for code in (0, 2, 42, 75):
            legacy = subprocess.run([str(d / 'session-run'), 'run', 'synthetic', 'sh', '-c', f'exit {code}'], capture_output=True, timeout=10)
            assert legacy.returncode == code
        print('generic legacy script 0/2/42/75 preserved; status alone does not authenticate cause', flush=True)
        for shell_name, shell in shell_commands:
            signal_env = dict(env, TEST_SIGNAL='yes')
            r = subprocess.run([str(d / 'session-run'), 'run', 'synthetic', *shell, str(wrapper), '--session-worker'], env=signal_env, capture_output=True, text=True, timeout=10)
            assert r.returncode == 128 + signal.SIGTERM, (shell_name, r.returncode, r.stderr)
            assert (d / 'lease').stat().st_size == 0
            assert not list(pathlib.Path('/tmp').glob('lx06-account-mic.*'))
            print(f'{shell_name} core TERM: status={r.returncode} lease=cleared cleanup=ok', flush=True)
        http = d / 'http'
        http.write_text('''#!/bin/sh
if [ "${TEST_CLEANUP_FAIL:-}" = yes ]; then : > "${2%/*}/unexpected"; fi
printf '%s' "$$" > "$TEST_HTTP_PID"
trap 'exit 0' TERM INT HUP
while :; do sleep 0.05; done
''')
        http.chmod(0o700)
        http_env = dict(env, HTTP=str(http), TEST_HTTP='yes', TEST_HTTP_PID=str(d / 'http.pid'), TEST_STATUS='75')
        r = subprocess.run([str(d / 'session-run'), 'run', 'synthetic', 'sh', str(wrapper), '--session-worker'], env=http_env, capture_output=True, text=True, timeout=10)
        assert r.returncode == 75, (r.returncode, r.stderr)
        http_pid = int((d / 'http.pid').read_text())
        try:
            os.kill(http_pid, 0)
        except ProcessLookupError:
            pass
        else:
            raise AssertionError('HTTP worker remains after cleanup')
        assert not list(pathlib.Path('/tmp').glob('lx06-account-mic.*'))
        print('core 75 with HTTP worker: reaped and cleaned', flush=True)
        for status in (0, 42):
            (d / 'http.pid').unlink(missing_ok=True)
            fail_env = dict(http_env, TEST_CLEANUP_FAIL='yes', TEST_STATUS=str(status))
            r = subprocess.run([str(d / 'session-run'), 'run', 'synthetic', 'sh', str(wrapper), '--session-worker'], env=fail_env, capture_output=True, text=True, timeout=10)
            assert r.returncode == (status or 1), (status, r.returncode, r.stderr)
            assert 'session cleanup incomplete' in r.stderr, r.stderr
            assert (d / 'lease').stat().st_size == 0
            remaining = list(pathlib.Path('/tmp').glob('lx06-account-mic.*'))
            assert len(remaining) == 1 and (remaining[0] / 'unexpected').is_file(), remaining
            (remaining[0] / 'unexpected').unlink()
            remaining[0].rmdir()
            print(f'cleanup failure diagnosed, child {status} -> wrapper {r.returncode}, lease cleared', flush=True)
        settings = d / 'settings'
        settings.write_text('#!/bin/sh\nshift 2\nexec "$@"\n')
        settings.chmod(0o700)
        waiter = d / 'waiter'
        waiter.write_text('''#!/bin/sh
if [ "$1" = --wait-protocol ]; then echo LX06WAIT/1; exit 0; fi
printf '%s' "$$" > "$TEST_RESIDENT_READY"
exec sleep 20
''')
        waiter.chmod(0o700)
        for shell_name, shell in shell_commands:
            missing_wait = subprocess.run([*shell, str(wrapper)], env=dict(env, PROVIDER='fixture', LX06_ACCOUNT_WAIT=str(d / 'missing-wait')), capture_output=True, text=True, timeout=10)
            assert missing_wait.returncode != 0, (shell_name, 'missing required wait helper reported success', missing_wait.stderr)
        for shell_name, shell in shell_commands:
            ready = d / 'resident.ready'
            ready.unlink(missing_ok=True)
            term_env = dict(env, PROVIDER='fixture', LX06_ACCOUNT_WAIT=str(waiter), TEST_RESIDENT_READY=str(ready))
            p = subprocess.Popen([*shell, str(wrapper)], env=term_env, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True)
            end = time.monotonic() + 10
            while not ready.exists() and p.poll() is None and time.monotonic() < end:
                time.sleep(.01)
            assert ready.exists() and p.poll() is None, (shell_name, 'resident not waiting')
            pid = int(ready.read_text())
            p.terminate()
            _, stderr = p.communicate(timeout=10)
            assert p.returncode == 0 and 'idle-wait failed' not in stderr, (shell_name, p.returncode, stderr)
            try:
                os.kill(pid, 0)
            except ProcessLookupError:
                pass
            else:
                raise AssertionError((shell_name, 'waiter survived TERM'))
            print(f'{shell_name} resident TERM: status=0 waiter=reaped', flush=True)
        failing_waiter = d / 'failing-waiter'
        failing_waiter.write_text('''#!/bin/sh
if [ "$1" = --wait-protocol ]; then echo LX06WAIT/1; exit 0; fi
printf x >> "$TEST_WAIT_CALLS"
exit 42
''')
        failing_waiter.chmod(0o700)
        for shell_name, shell in shell_commands:
            calls = d / 'wait.calls'
            calls.unlink(missing_ok=True)
            r = subprocess.run([*shell, str(wrapper)], env=dict(env, PROVIDER='fixture', LX06_ACCOUNT_WAIT=str(failing_waiter), TEST_WAIT_CALLS=str(calls)), capture_output=True, text=True, timeout=10)
            assert calls.read_text() == 'x', (shell_name, 'wait was not called exactly once')
            assert 'idle-wait failed (42)' in r.stderr, (shell_name, r.stderr)
            assert r.returncode != 0, (shell_name, 'idle wait failure reported success', r.returncode)
            print(f'{shell_name} idle wait failure: status={r.returncode}, one attempt', flush=True)
        short_waiter = d / 'short-waiter'
        short_waiter.write_text('#!/bin/sh\n[ "$1" = --wait-protocol ] && { echo LX06WAIT/1; exit 0; }\nexit 1\n')
        short_waiter.chmod(0o700)
        for shell_name, shell in shell_commands:
            missing_settings = subprocess.run([*shell, str(wrapper), '--wakeup', 'fixture'], env=dict(env, PROVIDER='fixture', LX06_ACCOUNT_WAIT=str(short_waiter), SETTINGS=str(d / 'missing-settings')), capture_output=True, text=True, timeout=10)
            assert missing_settings.returncode != 0, (shell_name, 'missing settings reported success')
        for code in (2, 75):
            resident_env = dict(env, SETTINGS=str(settings), XA=str(d), PROVIDER='testfixture', MODEL_MAX_SECONDS='20', LX06_ACCOUNT_WAIT=str(waiter), TEST_RESIDENT_READY=str(d / 'resident.ready'), TEST_STATUS=str(code))
            (d / 'core.pid').unlink(missing_ok=True)
            (d / 'resident.ready').unlink(missing_ok=True)
            p = subprocess.Popen(['sh', str(wrapper), '--wakeup', 'fixture'], env=resident_env, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True)
            end = time.monotonic() + 10
            while not (d / 'resident.ready').exists() and p.poll() is None and time.monotonic() < end:
                time.sleep(.02)
            assert (d / 'resident.ready').exists() and p.poll() is None, f'resident failed to continue listening after exit {code}'
            assert (d / 'core.pid').exists(), 'resident did not start synthetic core'
            p.terminate()
            _, stderr = p.communicate(timeout=10)
            assert f'status={code}' in stderr, stderr
            assert p.returncode == 0, (p.returncode, stderr)
            print(f'resident wake: core {code} consumed, listener continues; TERM exits cleanly', flush=True)
        env['TEST_WAIT'] = 'yes'
        (d / 'core.pid').unlink(missing_ok=True)
        p = subprocess.Popen([str(d / 'session-run'), 'run', 'synthetic', 'sh', str(wrapper), '--session-worker', 'fixture'], env=env, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True)
        end = time.monotonic() + 5
        while not (d / 'core.pid').exists() and time.monotonic() < end:
            time.sleep(.01)
        assert (d / 'core.pid').exists(), 'core did not start'
        pid = int((d / 'core.pid').read_text())
        p.send_signal(signal.SIGTERM)
        _, stderr = p.communicate(timeout=10)
        assert p.returncode == 0, (p.returncode, stderr)
        try:
            os.kill(pid, 0)
        except ProcessLookupError:
            pass
        else:
            raise AssertionError('core remains after session shutdown')
        assert (d / 'lease').stat().st_size == 0
        assert not list(pathlib.Path('/tmp').glob('lx06-account-mic.*'))
        print('supervisor TERM=0 core=reaped lease=cleared cleanup=ok', flush=True)


if __name__ == '__main__':
    main()

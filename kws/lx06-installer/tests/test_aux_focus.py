"""Exercise the resident with real file locks and a private line-in simulator."""
import fcntl
import os
from pathlib import Path
import struct
import subprocess
import tempfile
import time
import unittest

ADAPTER = Path(__file__).resolve().parents[1] / 'runtime/model-adapter'


class AuxFocus(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        cls.root = root = Path(temp.name)
        for directory in ('media', 'media/public-a.pcm', 'apps'):
            (root / directory).mkdir()
        (root / 'settings').mkdir(mode=0o700)
        src = (ADAPTER / 'aux-focus.c').read_text()
        for old, new in [('/tmp/lx06-online-music/', 'media/'), ('/sys/auxin_det/status', 'cable'), ('/tmp/lx06-native-wake', 'native-wake'),
                         ('/tmp/lx06-aux-focus.lock', 'guard'), ('/data/lx06/apps/', 'apps/'),
                         ('/proc/asound/card0/pcm1c/sub0/status', 'stream'),
                         ('/bin/ubus', './ubus'), ('/usr/bin/jsonfilter', 'cat')]:
            src = src.replace(old, new)
        (root / 'aux.c').write_text(r'''
#define _GNU_SOURCE
#define LX06_SESSION_FILE "session"
#define LX06_SETTINGS_DIR "settings"
#include "../../hooks/robust/keeper_client.h"
#include <stdio.h>
static int jobs(const struct lk_request *req, struct lk_reply *r, int timeout) {
    (void)req; (void)timeout;
    *r = (struct lk_reply){.jobs = 1, .job = {{.pid = 11, .name = "idle.sh"}}};
    if (!access("job", F_OK)) {
        r->job[1] = (struct lk_job_info){.pid = 22, .name = "run.sh"};
        r->jobs++;
    }
    return 0;
}
#define lk_call jobs
''' + src.replace('cat -e @.info', 'cat').replace('cat -e @.status', 'cat'))
        (root / 'apps/idle.sh').write_text('#!/bin/sh\n# LX06-RESIDENT: on\n')
        (root / 'ubus').write_text(r'''#!/bin/sh
case "$6" in
    get_mdc_active_status)
        player=$(cat source)
        number=2; [ "$player" != mediaplayer ] || number=1
        printf '{"code":0,"player":"%s","status":%s}\n' "$player" "$number" ;;
    player_aux_operation)
        [ -e detach ] || exit 2
        case "$7" in
            '{"aux_operation":"stop","aux_tip":0}')
                echo detach >>actions; echo mediaplayer >source; echo 0 >play;;
            '{"aux_operation":"play","aux_tip":0}')
                echo attach >>actions; echo aux >source; echo 1 >play;;
            *) exit 2;;
        esac
        echo '{"code":0}' ;;
    player_get_play_status) cat stock ;;
    play_status) printf '{"play_status":%s}\n' "$(cat play)" ;;
    start|stop)
        if [ -e fail ]; then echo '{"info":"1"}'; exit 0; fi
        echo "$6" >>actions
        if [ "$6" = stop ]; then echo 0 >play; else echo 1 >play; fi
        echo '{"info":"0"}' ;;
    *) exit 2 ;;
esac
''')
        (root / 'ubus').chmod(0o700)
        subprocess.run(['cc', '-O2', '-I', str(ADAPTER), 'aux.c',
                        str(ADAPTER.parent / 'doubao/src/json.c'), '-o', 'guard-bin'],
                       cwd=root, check=True)

    def setUp(self):
        (self.root / 'settings/aux_focus.sh.json').unlink(missing_ok=True)
        for name in ('detach', 'native-wake', 'actions', 'job', 'fail', 'session', 'media/pcm-stock-focus', 'media/public-a.pcm/status'):
            (self.root / name).unlink(missing_ok=True)
        for name, value in [('cable', 'aux_in'), ('play', '1'), ('source', 'aux'),
                            ('stock', '0'), ('stream', 'closed')]:
            self.write(name, value)
        proc = subprocess.Popen(['./guard-bin'], cwd=self.root, stderr=subprocess.DEVNULL)
        self.addCleanup(proc.wait, timeout=4)
        self.addCleanup(proc.terminate)
        self.proc = proc

    def write(self, name, value):
        tmp = self.root / 'next'
        tmp.write_text(value + '\n')
        tmp.chmod(0o600)
        tmp.replace(self.root / name)

    def wait_for(self, active):
        until = time.monotonic() + 3
        while time.monotonic() < until:
            if (self.root / 'play').read_text().strip() == str(active):
                return
            time.sleep(.03)
        self.fail(f'line-in did not reach {active}')

    def acquire(self, name, kind):
        handle = (self.root / name).open('a+')
        self.addCleanup(handle.close)
        fcntl.flock(handle, kind)
        return handle

    def test_empty_reservation_and_stale_record_are_idle(self):
        probe = self.acquire('session', fcntl.LOCK_EX)
        time.sleep(.8)
        os.write(probe.fileno(), bytes(32))
        time.sleep(.4)
        probe.close()
        (self.root / 'session').write_bytes(struct.pack('<I28x', 0x3153584c))
        time.sleep(.8)
        self.assertFalse((self.root / 'actions').exists())

    def test_handoff_and_concurrent_jobs(self):
        dialogue = self.acquire('session', fcntl.LOCK_EX)
        os.write(dialogue.fileno(), struct.pack('<I28x', 0x3153584c))
        self.wait_for(0)
        dialogue.truncate(0)
        dialogue.close()
        time.sleep(.25)
        player = self.acquire('media/aux-focus.lock', fcntl.LOCK_SH)
        self.write('job', 'running')
        time.sleep(.8)
        player.close()
        time.sleep(.9)
        self.assertEqual((self.root / 'actions').read_text(), 'stop\n')
        (self.root / 'job').unlink()
        self.wait_for(1)
        self.assertEqual((self.root / 'actions').read_text(), 'stop\nstart\n')

    def test_toggle_during_playback_and_persist(self):
        self.write('job', 'running')
        self.wait_for(0)
        self.write('settings/aux_focus.sh.json', '{"aux_priority":"false"}')
        self.wait_for(1)
        self.proc.terminate()
        self.proc.wait(timeout=3)
        with subprocess.Popen(['./guard-bin'], cwd=self.root, stderr=subprocess.DEVNULL) as guard:
            try:
                time.sleep(.8)
                self.assertEqual((self.root / 'actions').read_text(), 'stop\nstart\n')
                self.write('settings/aux_focus.sh.json', '{"aux_priority":"true"}')
                self.wait_for(0)
                self.write('source', 'bluetooth')
                self.write('settings/aux_focus.sh.json', '{"aux_priority":"false"}')
                time.sleep(.8)
                self.assertEqual((self.root / 'actions').read_text(), 'stop\nstart\nstop\n')
            finally:
                guard.terminate()

    def test_bad_settings_and_resume_retry(self):
        self.write('settings/aux_focus.sh.json', '{"aux_priority":')
        time.sleep(.4)
        self.write('job', 'running')
        time.sleep(.8)
        self.assertFalse((self.root / 'actions').exists())
        self.write('settings/aux_focus.sh.json', '{"aux_priority":"true"}')
        self.wait_for(0)
        self.write('fail', 'yes')
        self.write('settings/aux_focus.sh.json', '{"aux_priority":"false"}')
        time.sleep(.8)
        (self.root / 'fail').unlink()
        self.wait_for(1)
        self.assertEqual((self.root / 'actions').read_text(), 'stop\nstart\n')

    def test_disconnect_and_new_source(self):
        self.write('job', 'running')
        self.wait_for(0)
        self.write('cable', 'aux_out')
        time.sleep(.25)
        (self.root / 'job').unlink()
        time.sleep(1)
        self.assertEqual((self.root / 'play').read_text(), '0\n')
        self.write('cable', 'aux_in')
        self.write('play', '1')
        self.write('job', 'running')
        self.wait_for(0)
        self.write('source', 'bluetooth')
        (self.root / 'job').unlink()
        time.sleep(1.1)
        self.assertEqual((self.root / 'actions').read_text(), 'stop\nstop\n')

    def test_idle_paused_and_fault(self):
        self.write('play', '0')
        self.write('job', 'running')
        time.sleep(.5)
        (self.root / 'job').unlink()
        time.sleep(.9)
        self.assertFalse((self.root / 'actions').exists())
        self.write('fail', 'yes')
        self.write('play', '1')
        self.write('job', 'running')
        time.sleep(.7)
        self.assertFalse((self.root / 'actions').exists())
        (self.root / 'fail').unlink()
        self.wait_for(0)
        self.write('play', '1')
        self.wait_for(0)
        self.proc.terminate()
        self.wait_for(1)

    def test_combined_media_aux_resume(self):
        for owner, platform in (('music','douyin'), ('story','douyin'), ('video','douyin'), ('video','bili')):
            with self.subTest(owner=owner, platform=platform):
                self.write('media/owner', owner)
                self.write('media/public-queue', ('douyin-aac:123' if platform=='douyin' else 'bilibili:BV1234567890')+'\t120000')
                self.write('media/public-a.pcm/status', f'live 1 {int(time.monotonic()*1000)} {os.getpid()} 0')
                self.wait_for(0)
                self.write('media/public-a.pcm/status', f'done 120000 {int(time.monotonic()*1000)} {os.getpid()} 0')
                self.wait_for(1)
        for path in ('media/owner','media/public-queue'):
            (self.root/path).unlink()

    def test_detach_during_stock_pause_then_handoff(self):
        self.write('detach', 'supported')
        self.write('stream', 'state: RUNNING')
        self.write('native-wake', 'official 1 1')
        time.sleep(.45)
        self.write('stream', 'closed')
        self.write('play', '0')
        self.write('native-wake', 'official 2 1')
        time.sleep(.45)
        self.assertEqual((self.root / 'source').read_text().strip(), 'mediaplayer')
        worker = self.acquire('media/aux-focus.lock', fcntl.LOCK_SH)
        time.sleep(2.6)
        self.assertEqual((self.root / 'actions').read_text(), 'detach\n')
        worker.close()
        self.wait_for(1)
        self.assertEqual((self.root / 'actions').read_text(), 'detach\nattach\n')

    def test_detach_reasserted_and_switched(self):
        self.write('detach', 'supported')
        self.write('job', 'media')
        self.wait_for(0)
        self.write('source', 'aux')
        self.write('play', '1')
        self.write('stream', 'state: RUNNING')
        self.wait_for(0)
        self.write('source', 'bluetooth')
        (self.root / 'job').unlink()
        time.sleep(1.2)
        self.assertEqual((self.root / 'actions').read_text(), 'detach\ndetach\n')
        self.assertEqual((self.root / 'source').read_text().strip(), 'bluetooth')

    def test_detach_disconnect(self):
        self.write('detach', 'supported')
        self.write('job', 'media')
        self.wait_for(0)
        self.write('cable', 'aux_out')
        (self.root / 'job').unlink()
        time.sleep(1.2)
        self.assertEqual((self.root / 'actions').read_text(), 'detach\n')

    def test_real_player_and_stale_status(self):
        self.write('media/public-a.pcm/status', f'live 1 {int(time.monotonic()*1000)} {os.getpid()} 0')
        self.wait_for(0)
        self.wait_for(1)
        self.write('stock', '1')
        self.wait_for(0)
        self.write('stock', '0')
        self.wait_for(1)

    def test_software_input_official_and_worker_kill(self):
        self.write('cable', 'aux_out')
        self.write('stream', 'state: RUNNING')
        self.write('media/pcm-stock-focus', str(int(time.monotonic())))
        self.wait_for(0)
        worker = subprocess.Popen(['flock', '-s', '-F', 'media/aux-focus.lock', 'sleep', '8'], cwd=self.root)
        self.addCleanup(worker.wait, timeout=2)
        self.addCleanup(worker.kill)
        time.sleep(.2)
        (self.root / 'media/pcm-stock-focus').unlink()
        time.sleep(1)
        self.assertEqual((self.root / 'actions').read_text(), 'stop\n')
        worker.kill()
        self.wait_for(1)


if __name__ == '__main__':
    unittest.main()

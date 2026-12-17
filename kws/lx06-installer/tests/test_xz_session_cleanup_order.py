"""Real shell entry + C lease supervisor, using a synthetic unified core.

The retired reader/player must not be launched. Session exit/preemption must
reap the core and its child even when that child ignores TERM. No cloud/audio.
"""
import os
from pathlib import Path
import signal
import subprocess
import tempfile
import time
import unittest

ROOT=Path(__file__).resolve().parents[1]
SOURCE=ROOT.parent/'webdeploy166/xz_watch.sh.tpl'

class CleanupTest(unittest.TestCase):
    def test_core_failure_normal_exit_and_official_preemption(self):
        source=SOURCE.read_text()
        worker=source[source.index('core_ready() {'):source.index('local_session() {')]
        for case in ('core-failure','normal','preempt'):
            with self.subTest(case=case),tempfile.TemporaryDirectory() as td:
                p=Path(td);helper=p/'owner-run';owner=p/'owner'
                subprocess.run(['gcc','-O2',f'-DLX06_SESSION_FILE="{owner}"',str(ROOT/'hooks/xiaoai/session-run.c'),'-o',str(helper)],check=True)
                core=p/'core'
                core.write_text('''#!/usr/bin/env python3
import os,signal,sys,time
from pathlib import Path
if sys.argv[1:]==['--protocol']:print('LX06DIALOGUE/1');raise SystemExit(0)
p=Path(os.environ['TEST_ROOT']);(p/'core.pid').write_text(str(os.getpid()))
child=os.fork()
if not child:
 signal.signal(signal.SIGTERM,signal.SIG_IGN)
 (p/'child.pid').write_text(str(os.getpid()))
 while True:time.sleep(1)
while not (p/'child.pid').exists():time.sleep(.005)
mode=os.environ['TEST_CASE']
if mode=='core-failure':raise SystemExit(7)
if mode=='normal':raise SystemExit(0)
while True:time.sleep(1)
''');core.chmod(0o755)
                shell=p/'worker.sh'
                shell.write_text('log(){ :; }\n'+worker+'\nxz_identity(){ export XZ_CLIENT_ID=fixture XZ_DEVICE_ID=fixture; }\nsession_worker test\nexit $?\n')
                env={**os.environ,'TEST_ROOT':td,'TEST_CASE':case,'BASE':td,'DIALOGUED':str(core),'XZ_BARGE_ANY':'0'}
                process=subprocess.Popen([str(helper),'run','test','sh',str(shell)],env=env,stderr=subprocess.PIPE)
                try:
                    deadline=time.monotonic()+3
                    while not (p/'child.pid').exists():
                        self.assertLess(time.monotonic(),deadline);time.sleep(.01)
                    if case=='preempt':process.send_signal(signal.SIGUSR1)
                    self.assertEqual(process.wait(4),7 if case=='core-failure' else 0)
                    for pidfile in p.glob('*.pid'):
                        self.assertFalse(Path('/proc/'+pidfile.read_text().strip()).exists(),pidfile.name)
                    self.assertEqual(subprocess.run([str(helper),'busy']).returncode,1)
                finally:
                    if process.poll() is None:process.terminate();process.wait(3)
                    process.stderr.close()

if __name__=='__main__':unittest.main()

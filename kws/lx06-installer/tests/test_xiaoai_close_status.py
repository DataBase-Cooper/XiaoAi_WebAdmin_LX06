"""Exercise actual xiaoai-ctl audio-close return semantics with stubbed pns."""
import os
import subprocess
import tempfile
import unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
SOURCE=ROOT/'hooks'/'xiaoai'/'xiaoai-ctl.c'

class AudioCloseTest(unittest.TestCase):
    def test_event_failure_is_reported_after_cleanup(self):
        source=SOURCE.read_text(encoding='utf8')
        start=source.index('static int cmd_audio_close(void)')
        end=source.index('static int cmd_audio_status(void)',start)
        function=source[start:end]
        with tempfile.TemporaryDirectory(dir=os.environ.get('LX06_TEST_SCRATCH')) as tmp:
            p=Path(tmp);holder=str(p/'holder.pid')
            code=('#define _DEFAULT_SOURCE\n#include <stdio.h>\n#include <stdlib.h>\n'
                  '#include <unistd.h>\n#include <signal.h>\n#include <string.h>\n'
                  '#define HOLDER_PID "'+holder+'"\n'
                  'static int pns_event(int ev) { return ev == 3 && getenv("FAIL_EVENT") ? -1 : 0; }\n'
                  'static int test_kill(int pid, int sig) { fprintf(stderr, "kill %d %d\\n", pid, sig); return -1; }\n'
                  '#define kill test_kill\n'
                  +function+'\nint main(void) { return cmd_audio_close(); }\n')
            (p/'test.c').write_text(code,encoding='utf8')
            subprocess.run(['cc','-std=c99','-Wall','-Werror',str(p/'test.c'),'-o',str(p/'test')],check=True,capture_output=True,text=True)
            # Stub tests presence of FAIL_EVENT, so remove it for the success case.
            ok=subprocess.run([str(p/'test')],capture_output=True,text=True,env={k:v for k,v in os.environ.items() if k!='FAIL_EVENT'})
            self.assertEqual(ok.returncode,0,ok.stderr)
            (p/'holder.pid').write_text('54321\n',encoding='ascii')
            fail=subprocess.run([str(p/'test')],capture_output=True,text=True,env=dict(os.environ,FAIL_EVENT='1'))
            self.assertIn('event 3 failed',fail.stderr)
            self.assertIn('kill 54321 ',fail.stderr,'holder must be cleaned even on failure')
            self.assertFalse((p/'holder.pid').exists())
            self.assertNotEqual(fail.returncode,0,'failed close must be reported to its caller')

if __name__=='__main__':unittest.main()

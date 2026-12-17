"""Original codec/read-only frame consumer, no device or production admission."""
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
ROOT=Path(__file__).resolve().parents[3]
BRIDGE=ROOT/'runtime/dialogue-core/bridge'
class CodecProbe(unittest.TestCase):
    def test_original_codec_projection_and_private_store(self):
        with tempfile.TemporaryDirectory(prefix='lx06-codec-probe-') as directory:
            binary=Path(directory)/'consumer'
            command=['cc','-std=c11','-Wall','-Wextra','-Werror','-I'+str(BRIDGE),str(Path(__file__).parent/'shared/schedule_codec_probe_fixture.c')]+[str(BRIDGE/n) for n in ['schedule.c','schedule_calendar.c','inbox_store.c']]+['-Wl,--wrap=read','-o',str(binary)]
            build=subprocess.run(command,capture_output=True,text=True)
            self.assertEqual(build.returncode,0,build.stderr)
            state=Path(directory)/'state';state.mkdir(mode=0o700)
            run=subprocess.run([str(binary),str(state)],capture_output=True,text=True,timeout=20)
            self.assertEqual(run.returncode,0,run.stderr)
            self.assertTrue(all(json.loads(run.stdout).values()))
if __name__=='__main__':unittest.main()

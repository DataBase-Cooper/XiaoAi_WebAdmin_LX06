"""Policy parser security and legacy default, without changing device settings."""
import ctypes
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]

class ScriptPolicyTest(unittest.TestCase):
    @unittest.skipUnless(os.geteuid()==0,'production policy requires root-owned state')
    def test_missing_on_off_corruption_and_unsafe_files(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);policy=root/'policy'
            (root/'test.c').write_text('#include "script-policy.h"\nint allowed(void){return lx06_scripts_allowed();}\n')
            subprocess.run(['gcc','-shared','-fPIC','-Wall','-Wextra','-Werror','-I'+str(ROOT/'hooks/robust'),
                            '-DLX06_SCRIPT_POLICY_DIR="'+str(policy)+'"',str(root/'test.c'),'-o',str(root/'test.so')],check=True)
            fn=ctypes.CDLL(str(root/'test.so')).allowed
            self.assertEqual(fn(),1)
            policy.mkdir(mode=0o755);state=policy/'autostart'
            self.assertEqual(fn(),1)
            for value,expected in [('on',1),('on\n',1),('off\n',0),('',0),('on\nextra',0),('ON',0),('on\0',0),('on'+'\n'*30,0)]:
                state.write_text(value);self.assertEqual(fn(),expected,value)
            state.write_text('on\n');state.chmod(0o666);self.assertEqual(fn(),0)
            state.unlink();target=root/'target';target.write_text('on\n');state.symlink_to(target)
            self.assertEqual(fn(),0)
            state.unlink();os.mkfifo(state);self.assertEqual(fn(),0)

if __name__=='__main__':unittest.main()

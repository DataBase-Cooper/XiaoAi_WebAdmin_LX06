#!/usr/bin/env python3
"""Offline contract: every file accepted for enrollment can be scored.

Synthetic tones exercise the real native embedding pipeline, not recognition.
Run under Linux/WSL with LX06_TEST_SCRATCH set to a writable scratch directory.
"""
import math
import os
import re
from pathlib import Path
import struct
import subprocess
import tempfile
import unittest
import wave

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / 'lx06-installer/hooks/wakeword/wakeword_template.c'
LIB = ROOT / 'lwake-c/src'

class ScoreFrameContract(unittest.TestCase):
    def test_short_four_character_samples_train_and_score_with_same_context(self):
        with tempfile.TemporaryDirectory(dir=os.environ['LX06_TEST_SCRATCH']) as temp:
            d = Path(temp)
            wrapper = d / 'wrapper.c'
            wrapper.write_text('#include <unistd.h>\n#define main project_main_not_called\n'
                + '#include "' + str(SOURCE) + '"\n#undef main\n'
                + 'int main(int n,char **a){if(n>=5 && !strcmp(a[1],"train")) return train(a[2],a[3],n-4,a+4);'
                  'if(n>=4 && !strcmp(a[1],"score")) return score_file(a[2],a[3]);return 99;}\n')
            binary = d / 'runner'
            build = subprocess.run(['gcc','-D_DEFAULT_SOURCE','-DLWAKE_MAX_S=51200','-O2','-ffast-math','-I'+str(LIB),str(wrapper),
                *[str(LIB / n) for n in ('lwake.c','lwake_mel.c','lwake_cnn.c','lwake_tables.c')],'-lm','-o',str(binary)],capture_output=True,text=True,timeout=90)
            self.assertEqual(build.returncode, 0, build.stderr)
            models = {}
            for seconds in (.50,.70,.92,1.38,1.54,2.40):
                wav = d / (str(seconds)+'.wav')
                samples = b''.join(struct.pack('<h', int(5000*math.sin(2*math.pi*440*i/16000))) for i in range(round(16000*seconds)))
                with wave.open(str(wav),'wb') as w:
                    w.setnchannels(1); w.setsampwidth(2); w.setframerate(16000); w.writeframes(samples)
                model = d / (str(seconds)+'.lwt')
                trained = subprocess.run([str(binary),'train','tone',str(model),str(wav)],capture_output=True,text=True,timeout=90)
                self.assertEqual(trained.returncode,0,trained.stderr)
                frames=int(re.search(r'frames=(\d+)',trained.stderr)[1])
                self.assertGreaterEqual(frames,8)
                models[seconds] = model
                scored = subprocess.run([str(binary),'score',str(wav),'tone='+str(model)],capture_output=True,text=True,timeout=90)
                self.assertEqual(scored.returncode,0,scored.stderr)
                self.assertIn('frames='+str(frames),scored.stdout)
                self.assertLess(abs(float(scored.stdout.split()[2])),1e-5)
            short = d/'7.wav'
            with wave.open(str(short),'wb') as w:
                w.setnchannels(1); w.setsampwidth(2); w.setframerate(16000)
                w.writeframes(b''.join(struct.pack('<h', int(5000*math.sin(2*math.pi*440*i/16000))) for i in range(round(16000*.49))))
            rejected = subprocess.run([str(binary),'score',str(short),'tone='+str(models[.50])],capture_output=True,text=True,timeout=90)
            self.assertEqual(rejected.returncode,2,rejected.stderr)
            self.assertIn('utterance too short',rejected.stderr)
            rejected_train=subprocess.run([str(binary),'train','tone',str(d/'bad.lwt'),str(short)],capture_output=True,text=True,timeout=90)
            self.assertNotEqual(rejected_train.returncode,0)
            self.assertFalse((d/'bad.lwt').exists())

if __name__ == '__main__':
    unittest.main()

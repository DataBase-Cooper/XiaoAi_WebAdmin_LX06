#!/usr/bin/env python3
"""Run the actual ww-record score branch; scoring errors must not look like zero distance."""
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

SOURCE = Path(__file__).resolve().parents[1] / 'hooks/wakeword/ww-record.sh'

class ScoreFailureContract(unittest.TestCase):
    def run_case(self, mode):
        text = SOURCE.read_text(encoding='utf-8')
        start = text.index('if [ -n "$test" ]; then\n    cp "$work/capture.wav"')
        end = text.index('\nelse\n    n=1',start)
        body = text[start:end] + '\nfi\n'
        with tempfile.TemporaryDirectory(dir=os.environ['LX06_TEST_SCRATCH']) as td:
            d=Path(td)
            (d/'capture.wav').write_bytes(b'capture')
            tool=d/'template'
            tool.write_text('#!/bin/sh\ncase "$MODE" in fail) exit 2;; empty) exit 0;; malformed) echo "SCORE word NaN frames=8";; negzero) echo "SCORE word -0.0000 frames=8";; valid) echo "SCORE word 0.1234 frames=8";; esac\n')
            tool.chmod(0o755)
            env=dict(os.environ,MODE=mode)
            script='test=1; work="$1"; recdir="$1"; tpl="$1/template"; name=word; model="$1/model"; log="$1/log"\nstatef() { printf "STATE:%s:%s\\n" "$1" "$2"; }; fail() { printf "FAIL:%s\\n" "$1"; exit 42; }\n'+body
            return subprocess.run(['/bin/sh','-c',script,'sh',str(d)],env=env,capture_output=True,text=True,timeout=5)

    def test_failed_score_is_error_not_a_successful_zero(self):
        r=self.run_case('fail')
        self.assertEqual(r.returncode,42,r.stdout+r.stderr)
        self.assertIn('FAIL:',r.stdout)
        self.assertNotIn('STATE:done:',r.stdout)

    def test_empty_score_is_error(self):
        r=self.run_case('empty')
        self.assertEqual(r.returncode,42,r.stdout+r.stderr)
        self.assertNotIn('STATE:done:',r.stdout)

    def test_malformed_score_is_error(self):
        r=self.run_case('malformed')
        self.assertEqual(r.returncode,42,r.stdout+r.stderr)
        self.assertNotIn('STATE:done:',r.stdout)

    def test_negative_zero_from_arm_is_valid(self):
        r=self.run_case('negzero')
        self.assertEqual(r.returncode,0,r.stdout+r.stderr)
        self.assertIn('STATE:done:score=-0.0000',r.stdout)

    def test_valid_score_is_returned(self):
        r=self.run_case('valid')
        self.assertEqual(r.returncode,0,r.stderr)
        self.assertIn('STATE:done:score=0.1234',r.stdout)

if __name__=='__main__': unittest.main()

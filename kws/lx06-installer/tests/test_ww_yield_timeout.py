"""A concurrent recorder cannot take another recording's mutation lock."""
import fcntl
import unittest
from record_fixture import recorder_fixture

class RecorderLockTests(unittest.TestCase):
    def test_busy_recorder_does_not_prompt_capture_or_replace_state(self):
        with recorder_fixture() as (root,run):
            with (root/'mutate.lock').open('w') as lock:
                fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
                result,state=run()
                self.assertNotEqual(result.returncode,0)
                self.assertIsNone(state)
                self.assertFalse((root/'events').exists())
                self.assertFalse((root/'audio-delivered').exists())
                self.assertFalse((root/'ww-record-lock').exists())

if __name__=='__main__':unittest.main()

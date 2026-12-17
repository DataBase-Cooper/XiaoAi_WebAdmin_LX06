"""Passive recording fails without closing the official audio stream."""
import unittest
from record_fixture import recorder_fixture,assert_children_gone

class RecorderFailureTests(unittest.TestCase):
    def test_reader_failure_does_not_prompt_user_to_speak(self):
        with recorder_fixture() as (root,run):
            result,state=run('reader')
            self.assertNotEqual(result.returncode,0)
            self.assertEqual(state['status'],'error')
            self.assertEqual((root/'events').read_text().splitlines(),['prompt'])
            self.assertFalse((root/'data/recs/小智小智/1.wav').exists())
            assert_children_gone(self,root)

if __name__=='__main__':unittest.main()

"""Reader readiness precedes the cue; capture is gated until cue completion."""
import unittest
from record_fixture import recorder_fixture,assert_children_gone

class EnrollmentPromptTests(unittest.TestCase):
    def test_epoch_enrollment_preserves_prior_recordings_and_binding(self):
        with recorder_fixture() as (root,run):
            legacy=root/'data/recs/小智小智'
            legacy.mkdir(parents=True)
            (legacy/'1.wav').write_bytes(b'legacy')
            conf=root/'data/wakeword.conf'
            conf.write_text('word=小智小智|script=original\n')
            (root/'runtime/epoch-capture-v2').touch()
            profile=root/'data/profiles/raw-slot4-hp65-g8-kwe2-v2'
            profile.mkdir(parents=True)
            (profile/'capture-domain').write_text('raw-slot4-hp65-g8-kwe2-v2\n')
            result,state=run()
            self.assertEqual(result.returncode,0,result.stderr)
            self.assertEqual(state['status'],'done')
            self.assertEqual((legacy/'2.wav').read_bytes(), b'captured-real-frame-fixture')
            self.assertFalse((profile/'recs').exists())
            self.assertEqual((legacy/'1.wav').read_bytes(), b'legacy')
            self.assertEqual(conf.read_text(),'word=小智小智|script=original\n')
            assert_children_gone(self,root)

    def test_ready_then_cue_then_capture(self):
        with recorder_fixture() as (root,run):
            result,state=run()
            self.assertEqual(result.returncode,0,result.stderr)
            self.assertEqual(state['status'],'done')
            self.assertEqual((root/'events').read_text().splitlines(),['prompt','cue'])
            self.assertEqual((root/'data/recs/小智小智/1.wav').read_bytes(),b'captured-real-frame-fixture')
            assert_children_gone(self,root)

    def test_score_uses_stock_processed_audio_and_the_users_model_with_legacy_marker(self):
        with recorder_fixture() as (root,run):
            (root/'runtime/epoch-capture-v2').touch()
            models=root/'data/models'
            models.mkdir(parents=True)
            (models/'小智小智.lwt').write_bytes(b'stock model')
            result,state=run(mode='test')
            self.assertEqual(result.returncode,0,result.stderr)
            self.assertEqual(state['detail'],'score=0.15')
            self.assertFalse(list((root/'data').rglob('*.wav')))
            assert_children_gone(self,root)

    def test_cue_failure_does_not_save_silence_or_leave_capture(self):
        with recorder_fixture() as (root,run):
            result,state=run('cue')
            self.assertNotEqual(result.returncode,0)
            self.assertEqual(state['status'],'error')
            self.assertFalse((root/'audio-delivered').exists())
            self.assertFalse((root/'data/recs/小智小智/1.wav').exists())
            assert_children_gone(self,root)

if __name__=='__main__':unittest.main()

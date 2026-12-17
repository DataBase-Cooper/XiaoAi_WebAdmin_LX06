"""Actual normal joint K4 boundary regressions; no permission/audit stubs.

The old normal module accepted and committed these unsupported declaration
shapes. Keep that failed run as evidence; this suite requires a closed gate.
"""
import ctypes as C,json,subprocess
from pathlib import Path
import test_native_target_settings as prior

class Candidate(C.Structure):_fields_=[('script',C.c_char_p),('line',C.c_int),('phrase',C.c_char_p)]
class Variable(C.Structure):_fields_=[('name',C.c_char*17),('value',C.c_char*257)]
class Match(C.Structure):_fields_=[('kind',C.c_int),('index',C.c_int),('fixed_chars',C.c_int),('var_count',C.c_int),('vars',Variable*4),('prompt',C.c_char*96)]

class NativeK4(prior.NativeJoint):
    def require_refused(self,kind,extra):
        rc,loaded,_=self.load();save_rc=None
        if rc==0:save_rc=self.save(loaded,self.connection)[0]
        self.results.append(dict(case=self.id(),kind=kind,load_rc=rc,save_rc=save_rc,record_exists=self.record.exists(),**extra))
        self.assertLess(rc,0,'unsupported K4 shape must not become a saved native connection');self.assertFalse(self.record.exists())
    def test_template_intersection_rejected_before_any_native_commit(self):
        self.write(self.script,self.source.replace('normal target','open {a}'))
        self.write(self.apps/'peer.sh',self.source.replace('normal target','open {b}').replace('official target','peer official'))
        self.lib.lx06_native_template_match.argtypes=[C.c_char_p,C.POINTER(Candidate),C.c_int,C.POINTER(Match)]
        for script,phrase in ((b'target.sh',b'open {a}'),(b'peer.sh',b'open {b}')):
            result=Match();candidate=Candidate(script,0,phrase);self.assertEqual(self.lib.lx06_native_template_match(b'open kit',C.byref(candidate),1,C.byref(result)),0);self.assertEqual(result.kind,2)
        self.require_refused('cross-script template overlap',dict(original_native_matcher_accepts_same_text_both=True))
    def test_expression_pronunciation_pending_rejected_before_native_commit(self):
        self.write(self.script,self.source.replace('official target','"小明小明"'))
        self.write(self.apps/'peer.sh',self.source.replace('official target','小智小智').replace('normal target','peer local'))
        library=self.base/'original-pronunciation.so';source=prior.INSTALLER/'hooks/wakeword/wake_pinyin.c'
        result=subprocess.run(['gcc','-std=c11','-shared','-fPIC',str(source),'-o',str(library)],capture_output=True,text=True);self.assertEqual(result.returncode,0,result.stderr)
        scorer=C.CDLL(str(library));scorer.wake_pinyin_warn_similarity.argtypes=[C.c_char_p,C.c_char_p];scorer.wake_pinyin_warn_similarity.restype=C.c_float
        score=scorer.wake_pinyin_warn_similarity('小明小明'.encode(),'小智小智'.encode());self.assertGreaterEqual(score,0.6)
        self.require_refused('quoted expression pronunciation pending',dict(original_pronunciation_score=score,original_warning_threshold=0.6))
    def test_or_expression_intersection_rejected_before_native_commit(self):
        self.write(self.script,self.source.replace('normal target','"alpha" OR "beta"'))
        self.write(self.apps/'peer.sh',self.source.replace('normal target','alpha').replace('official target','peer official'))
        self.require_refused('OR expression intersects retained exact channel',{})
    def test_plain_exact_channel_keeps_original_native_save(self):
        self.write(self.apps/'peer.sh',self.source.replace('normal target','peer local').replace('official target','peer official'))
        rc,loaded,_=self.load();self.assertEqual(rc,0);self.assertEqual(self.save(loaded,self.connection)[0],0);self.results.append(dict(case=self.id(),plain_exact_saved=True))

if __name__=='__main__':
    import unittest
    unittest.main(verbosity=2)

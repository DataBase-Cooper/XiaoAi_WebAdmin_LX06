"""LX06_TEST_FIXTURE_ONLY: original owner success retirement, no Ledger fabrication."""
import unittest
import test_flow_session_log_c as log_tests
from test_ctl_flow_driver_c import SOURCES
from pathlib import Path
import subprocess
import tempfile
import json
from test_contracts import ROOT
BRIDGE=log_tests.BRIDGE

class FlowSessionRetireC(unittest.TestCase):
    compile=classmethod(log_tests.FlowSessionLogC.compile.__func__)
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory(dir='/tmp');cls.binary=Path(cls.tmp.name)/'retire'
        cls.sources=SOURCES+[BRIDGE/n for n in ('inbox_store.c','flow_session_log.c')]+[
            Path(__file__).parent/'shared/flow_session_retire_fixture.c']
        cls.compile(cls.binary)
        d=json.loads((ROOT/'caps.fixture.json').read_bytes());d['features'].append('session.command_id')
        d['apps'][0]['session']={'cancel':'pause_hold','end_op':'choose'}
        d['apps'][0]['ops'][0]['returns']={'json_fields':['index']}
        cls.caps=Path(cls.tmp.name)/'caps.json';cls.caps.write_text(json.dumps(d))
    @classmethod
    def tearDownClass(cls):cls.tmp.cleanup()
    def case(self,mode,binary=None):
        with tempfile.TemporaryDirectory(dir='/tmp') as directory:
            r=subprocess.run([str(binary or self.binary),directory,str(mode),str(self.caps)],capture_output=True,text=True)
            self.assertEqual(r.returncode,0,r.stderr);self.assertIn('fixed session retirement: pass',r.stdout)
    def test_asan_ubsan_real_owner_close_rebind_faults_and_truncation(self):
        out=Path(self.tmp.name)/'sanitize';self.compile(out,True)
        for mode in range(36):self.case(mode,out)

CASES=['success_tombstone_new_session_and_dispatch','reopened_tombstone_explicit_new_intent',
 'partial_success_refused','live_session_refused','cancelled_unknown_refused','recovered_reaped_refused',
 'release_zero','release_two','release_negative','retire_callback_reentry',
 'retire_file_fsync_failure','retire_directory_ambiguity','changed_disk_blocks_retirement',
 'old_flow_run','old_session_run','old_epoch','old_generation',
 'rebind_release_zero','rebind_release_two','rebind_release_negative',
 'new_owner_zero','new_owner_two','new_owner_negative','rebind_file_fsync_failure',
 'rebind_directory_ambiguity','rebind_callback_reentry','uncleared_original_and_duplicate_retire',
 'changed_disk_blocks_rebind','scheduled_rebind_refused','current_owner_refused','original_record_mismatch',
 'retired_schema_all_truncations_and_incomplete_count_refused','scheduled_live_success_refused',
 'replacement_discovery_cannot_authorize_old_retirement','missing_tombstone_not_empty_fallback',
 'already_dispatched_next_run_refused']
for index,name in enumerate(CASES):
    setattr(FlowSessionRetireC,'test_'+name,lambda self,index=index:self.case(index))
if __name__=='__main__':unittest.main()

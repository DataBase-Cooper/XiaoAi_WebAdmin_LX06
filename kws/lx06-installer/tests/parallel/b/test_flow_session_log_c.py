"""LX06_TEST_FIXTURE_ONLY: durable fixed identity, real driver/FLOW/session/store."""
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from test_ctl_flow_driver_c import SOURCES
from test_contracts import ROOT
BRIDGE=ROOT.parents[2]/'runtime/dialogue-core/bridge'
FIXTURE=Path(__file__).parent/'shared/flow_session_log_fixture.c'

class FlowSessionLogC(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory(dir='/tmp');cls.binary=Path(cls.tmp.name)/'session-log'
        cls.sources=SOURCES+[BRIDGE/n for n in ('inbox_store.c','flow_session_log.c')]+[FIXTURE]
        cls.compile(cls.binary)
        d=json.loads((ROOT/'caps.fixture.json').read_bytes());d['features'].append('session.command_id')
        d['apps'][0]['session']={'cancel':'pause_hold','end_op':'choose'}
        d['apps'][0]['ops'][0]['returns']={'json_fields':['index']}
        cls.caps=Path(cls.tmp.name)/'caps.json';cls.caps.write_text(json.dumps(d))
    @classmethod
    def compile(cls,out,sanitize=False):
        flags=['-O1','-g','-fsanitize=address,undefined','-fno-omit-frame-pointer'] if sanitize else ['-O2']
        r=subprocess.run(['gcc','-std=c11','-Wall','-Wextra','-Werror',*flags,*map(str,cls.sources),
            '-Wl,--wrap=fsync','-o',str(out)],capture_output=True,text=True)
        if r.returncode:raise RuntimeError(r.stderr)
    @classmethod
    def tearDownClass(cls):cls.tmp.cleanup()
    def case(self,mode,binary=None):
        with tempfile.TemporaryDirectory(dir='/tmp') as directory:
            r=subprocess.run([str(binary or self.binary),directory,str(mode),str(self.caps)],capture_output=True,text=True)
            self.assertEqual(r.returncode,0,r.stderr);self.assertIn('fixed session identity log: pass',r.stdout)
    def test_asan_ubsan_actual_driver_store_faults_and_rechecksummed_schema(self):
        out=Path(self.tmp.name)/'sanitize';self.compile(out,True)
        for mode in range(79):self.case(mode,out)

CASES=['same_wss_two_steps_refs_and_readonly_restart','bound_restart_cannot_resume',
 'bound_file_fsync_failure','bound_directory_ambiguity','success_file_fsync_failure','success_directory_ambiguity',
 'reaped_file_fsync_failure','reaped_directory_ambiguity','prepare_file_failure_blocks_send','prepare_directory_ambiguity_blocks_send',
 'script_binding','flow_binding','revision_binding','definition_digest_binding','input_digest_binding','flow_run_binding',
 'session_run_binding','epoch_binding','generation_binding','ctl_run_binding','cycle_binding','job_binding','count_binding','source_binding',
 'success_waits_for_real_reap','official_cancel_stays_unknown','truncation_mutation_duplicate_uuid_ticket',
 'owner_reentry_rejected','owner_zero_rejected','owner_two_rejected','owner_negative_rejected','uncertain_send_stays_prepare',
 'changed_session_generation_blocked','generic_checkpoint_and_not_sent_rejected','identical_prepare_idempotent',
 'recovery_requires_current_strict_owner','legacy_schema_preserved','single_writer_lock','invalid_binding_rejected',
 'changed_flow_generation_rejected_before_send','all_16_steps_same_session_and_maximum_schema',
 'disk_has_no_result_declarations_or_text','reap_before_success_rejected','stale_ticket_does_not_mutate_log',
 'live_log_cannot_be_used_for_recovery_or_foreign_run','file_appearing_before_attach_is_preserved',
 'attach_owner_cannot_reenter_adapter_or_driver']
for index,name in enumerate(CASES):
    setattr(FlowSessionLogC,'test_'+name,lambda self,index=index:self.case(index))
for index in range(32):
    setattr(FlowSessionLogC,f'test_proof_loss_reopen_original_identity_{index:02}',
        lambda self,index=index:self.case(47+index))
if __name__=='__main__':unittest.main()

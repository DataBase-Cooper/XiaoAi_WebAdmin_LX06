"""t268 B10 actual A -> B schedule, original global run/disk/K6 consumers."""
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from shared.t268_objects_build import build, BRIDGE, CONTRACT


class ScheduleConsumer(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory(prefix='lx06-t268-schedule-')
        cls.addClassCleanup(cls.tmp.cleanup)
        sources=[CONTRACT/n for n in ('caps.c','caps_json.c','describe.c')]+[BRIDGE/n for n in (
            'wire.c','discovery.c','operation.c','schedule_calendar.c','schedule.c','schedule_policy.c',
            'schedule_run.c','inbox_store.c','result_inbox.c','result_delivery.c','object_flow.c','object_schedule.c')]
        cls.binary=build(Path(cls.tmp.name),Path(__file__).parent/'shared/t268_schedule_fixture.c',sources,
                         extra=['-Wl,--wrap=fsync','-lcrypto'],native=True)

    @staticmethod
    def item(**updates):
        value=dict(id='one',enabled=True,calendar={'kind':'daily'},time={'kind':'fixed','at':'10:00'},
                   run={'action':'demo.search','params':{'query':'synthetic'}})
        value.update(updates);return value

    def case(self,mode,items=None):
        with tempfile.TemporaryDirectory(prefix='lx06-t268-state-') as directory:
            carrier=Path(directory)/'synthetic.json'
            carrier.write_text(json.dumps(dict(version=1,items=items or [self.item()]),ensure_ascii=False))
            command=[str(self.binary),str(carrier),directory,str(mode)]
            run=subprocess.run(command,capture_output=True,text=True,timeout=20)
            self.assertEqual(run.returncode,0,run.stderr)
            report=json.loads(run.stdout)
            folder=os.environ.get('LX06_T268_DETAIL_DIR')
            if folder:
                (Path(folder)/f'schedule-call-{mode:02}.json').write_text(json.dumps(dict(command=command,
                    exit_code=run.returncode,consumer_result=report),indent=2)+'\n')
            return report

    def test_real_a_config_intent_send_ack_k6_reap_release(self):self.assertEqual(self.case(0)['k6_rows'],1)
    def test_untrusted_clock_invalidates_previous_candidate(self):self.case(1)
    def test_busy_activity_invalidates_previous_candidate(self):self.case(2)
    def test_replaced_source_invalidates_previous_candidate(self):self.case(3)
    def test_flow_never_becomes_phone_action_before_three_store_adapter(self):self.case(4,[self.item(run={'flow':'sample'})])
    def test_atomic_owner_busy_sends_nothing_and_releases_local_borrow(self):self.case(5)
    def test_intent_storage_failure_never_sends_or_retires(self):self.case(6)
    def test_monotonic_clock_rollback_blocks(self):self.case(7)
    def test_random_first_seed_and_due_survive_original_store_reopen(self):self.case(8,[self.item(time={'kind':'random','start':'09:00','end':'10:00'})])
    def test_settings_digest_participates_in_original_revision(self):self.case(9)
    def test_32_total_including_disabled_share_one_runner(self):
        self.case(10,[self.item(id='item_'+str(i),enabled=i==0) for i in range(32)])
    def test_a_projection_uses_original_every_n_week_month_calendar(self):
        self.case(11,[self.item(calendar={'kind':'every_n_days','anchor_date':'2026-11-11','interval_days':2}),
            self.item(id='weekly',enabled=False,calendar={'kind':'weekly','days':[1,3,7]}),
            self.item(id='monthly',enabled=False,calendar={'kind':'monthly','days':[11,31]})])
    def test_original_store_restart_keeps_unknown_identity_without_replay(self):self.case(12)
    def test_timeout_unknown_never_releases_original_definition(self):self.case(13)
    def test_k6_association_loss_cannot_release_held_definition(self):self.case(14)
    def test_current_caps_loss_refuses_before_owner_acquisition(self):self.case(15)
    def test_oneway_is_explicitly_unverified_in_this_consumer(self):self.case(16)
    def test_audible_policy_is_frozen_in_same_k6_without_playback(self):self.case(17,[self.item(audible=True)])


if __name__=='__main__':unittest.main()

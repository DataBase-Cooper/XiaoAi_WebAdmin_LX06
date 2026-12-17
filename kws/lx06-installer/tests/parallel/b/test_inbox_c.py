import os
import shutil
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[3]
class InboxC(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.scratch=tempfile.TemporaryDirectory(dir='/tmp')
        cls.binary=Path(cls.scratch.name)/'inbox'
        bridge=ROOT/'runtime/dialogue-core/bridge'
        subprocess.run(['gcc','-std=c11','-Wall','-Wextra','-Werror','-O2','-I'+str(bridge),
                        str(Path(__file__).with_name('shared')/'inbox_fixture.c'),
                        str(bridge/'inbox_store.c'),str(bridge/'result_inbox.c'),
                        '-Wl,--wrap=fsync','-o',str(cls.binary)],check=True,capture_output=True)
    @classmethod
    def tearDownClass(cls):cls.scratch.cleanup()
    def run_case(self,case):
        with tempfile.TemporaryDirectory(dir='/tmp') as d:
            os.chmod(d,0o700)
            subprocess.run([str(self.binary),d,case],check=True,capture_output=True)
    def test_durable_queue_restart_capacity_and_busy(self):self.run_case('behavior')
    def test_fsync_failure_before_and_after_rename(self):self.run_case('failures')
    def test_corruption_version_and_permissions(self):self.run_case('corrupt')
    def test_single_writer_symlink_and_hardlink(self):self.run_case('safety')
    def test_stale_temp_permissions_bounds_and_recheck_original_owner(self):self.run_case('recovery')
    def test_mixed_local_ledger_schema_and_truncation_mutation_restore(self):self.run_case('sync-codec')
    def test_local_and_ledger_share_same_capacity_and_pending_budget(self):self.run_case('sync-capacity')
    def test_local_receipt_eviction_is_absent_without_reissuing(self):self.run_case('sync-expired-receipt')
    def test_local_schema2_sanitizers_truncation_mutation_and_shared_capacity(self):
        bridge=ROOT/'runtime/dialogue-core/bridge';out=Path(self.scratch.name)/'inbox-sanitize'
        run=subprocess.run(['gcc','-std=c11','-Wall','-Wextra','-Werror','-O1','-g',
            '-fsanitize=address,undefined','-fno-omit-frame-pointer','-I'+str(bridge),
            str(Path(__file__).with_name('shared')/'inbox_fixture.c'),
            str(bridge/'inbox_store.c'),str(bridge/'result_inbox.c'),'-Wl,--wrap=fsync','-o',str(out)],
            capture_output=True,text=True)
        self.assertEqual(run.returncode,0,run.stderr)
        for case in ('sync-codec','sync-capacity','sync-expired-receipt'):
            with tempfile.TemporaryDirectory(dir='/tmp') as d:
                run=subprocess.run([str(out),d,case],capture_output=True,text=True)
                self.assertEqual(run.returncode,0,run.stderr)
    @unittest.skipUnless(shutil.which('arm-linux-gnueabihf-gcc'),'cross compiler not installed')
    def test_arm_objects_use_stock_stat_abi_without_claiming_link_or_load(self):
        bridge=ROOT/'runtime/dialogue-core/bridge'
        for source in ('inbox_store','result_inbox','wire'):
            obj=Path(self.scratch.name)/(source+'.o')
            subprocess.run(['arm-linux-gnueabihf-gcc','-std=c11','-Wall','-Wextra','-Werror',
                            '-D_TIME_BITS=32','-D_FILE_OFFSET_BITS=32','-c',str(bridge/(source+'.c')),
                            '-o',str(obj)],check=True,capture_output=True)
            if source=='inbox_store':
                symbols=subprocess.check_output(['arm-linux-gnueabihf-nm','--undefined-only',str(obj)],text=True)
                self.assertIn('__fxstat64',symbols);self.assertIn('__fxstatat64',symbols)
                self.assertNotIn(' U fstat\n',symbols);self.assertNotIn(' U fstatat\n',symbols)

"""T21/T24 optional log/tree/marker guards; original owner in private TMP."""
import ctypes as C
import errno
import os
from pathlib import Path
import shutil
import subprocess
import unittest

import test_web_uninstall_draft as original


class WebUninstallPaths(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        original.WebUninstall.setUpClass.__func__(cls)
        (cls.work / 'web-writers.generated.h').unlink()
        cls.path_writer_pins = original.writers.extractor.extract(
            cls.webd, cls.work / 'web-writers.generated.h', cls.uploads, cls.persistent,
            cls.metadata, uninstall_paths=True)
        cls.logs=cls.work/'log-parent'/'logs'
        cls.logs.parent.mkdir(mode=0o755)
        (cls.work / 'web-uninstall.generated.h').unlink()
        cls.path_uninstall_pins = cls.extractor.extract(cls.webd, cls.work / 'web-uninstall.generated.h',
            cls.logs, cls.oldlogs, cls.backup, uninstall_paths=True)
        cls.uninstall_wrapper.write_text('#define LX06_UNINSTALL_PATHS_FIXTURE 1\n'
            '#define WEB_UNINSTALL_NO_MAIN 1\n' + cls.uninstall_wrapper.read_text() +
            '\n#include "test-web-uninstall-paths.c"\n')
        for target, flags in ((cls.uninstall_library, ['-fPIC', '-shared', '-DWEB_UNINSTALL_PATHS_NO_MAIN']),
                              (cls.uninstall_runner, []), (cls.uninstall_sanitized,
                              ['-O1', '-g', '-fsanitize=address,undefined', '-fno-omit-frame-pointer',
                               '-fno-pie', '-no-pie'])):
            result = subprocess.run([*cls.uninstall_flags, *flags, *cls.uninstall_sources,
                '-Wl,--wrap=fsync', '-o', str(target)], capture_output=True, text=True)
            if result.returncode: raise AssertionError(result.stderr)

    seed = original.WebUninstall.seed
    callbacks = original.WebUninstall.callbacks
    attempt = original.WebUninstall.attempt
    run_owner = original.WebUninstall.run_owner
    response = original.WebUninstall.response
    state = original.WebUninstall.state
    assert_released = original.WebUninstall.assert_released

    def setUp(self):
        original.WebUninstall.setUp(self)
        self.lib.uninst_paths_begin.argtypes = [C.c_int]
        self.lib.uninst_paths_begin.restype = C.c_int
        self.lib.uninst_paths_release_refused.restype = C.c_int

    def begin(self):
        self.assertEqual(self.lib.uninst_paths_begin(self.server.fileno()), 0)

    def configure(self, **kwargs):
        self.errors.clear();self.events.clear();self.reviews.clear()
        original.WebUninstall.configure(self, **kwargs)

    def test_complete_owner_and_pinned_source_functions_stay_original(self):
        self.assertEqual(self.path_writer_pins, self.pins)
        self.assertEqual(self.path_uninstall_pins, self.uninstall_pins)
        self.assertEqual(self.run_owner(), (0, 1, 0))
        self.assertEqual(self.state(), (False, False, False, False))
        self.assertFalse((self.backup / self.name).exists())
        self.assertFalse(list(self.logs.iterdir()))
        self.assertFalse(self.lib.uninst_paths_release_refused())
        self.assert_released()

    def test_missing_optional_roots_stay_missing_without_creation(self):
        for root in (self.logs, self.oldlogs, self.backup): shutil.rmtree(root)
        self.assertEqual(self.run_owner(), (0, 1, 0))
        self.assertTrue(all(not p.exists() for p in (self.logs, self.oldlogs, self.backup)))
        self.assert_released()

    def test_optional_root_replacement_before_first_external_action_is_rejected(self):
        for label in ('logs', 'oldlogs', 'backup'):
            with self.subTest(label=label):
                self.seed();self.configure();root=getattr(self, label)
                moved=root.with_name(label+'-old')
                fired=[]
                def event(stage):
                    if stage==1 and not fired:
                        fired.append(1);root.rename(moved);root.mkdir(mode=0o700 if label=='backup' else 0o755)
                        (root/'keep').write_text('replacement')
                try:
                    self.assertEqual(self.run_owner(event), (0, 0, 0))
                    self.assertEqual(self.lib.uninst_status(),503)
                    self.assertEqual(self.state(), (True,True,True,True))
                    self.assertEqual((root/'keep').read_text(),'replacement')
                    self.assertTrue((moved/self.name).exists() if label=='backup' else
                                    (moved/(self.name+'.log')).exists())
                    self.assert_released()
                finally:
                    shutil.rmtree(root);moved.rename(root)

    def test_missing_root_created_by_callback_is_not_adopted(self):
        shutil.rmtree(self.logs)
        def event(stage):
            if stage==1:
                self.logs.mkdir(mode=0o755);(self.logs/(self.name+'.log')).write_text('new')
        self.assertEqual(self.run_owner(event), (0,0,0))
        self.assertEqual(self.state(), (True,True,True,True))
        self.assertEqual((self.logs/(self.name+'.log')).read_text(),'new')
        self.assert_released()

    def test_log_ancestor_replacement_preserves_detached_original_tree(self):
        parent=self.logs.parent;moved=self.work/'old-log-parent';fired=[]
        def event(stage):
            if stage==7 and not fired:
                fired.append(1);parent.rename(moved);parent.mkdir(mode=0o755)
                self.logs.mkdir(mode=0o755);(self.logs/(self.name+'.log')).write_text('replacement')
        try:
            self.assertEqual(self.run_owner(event),(0,0,0))
            self.assertEqual(fired,[1]);self.assertEqual(self.lib.uninst_status(),503)
            self.assertEqual(self.state(),(True,True,True,True))
            self.assertEqual((self.logs/(self.name+'.log')).read_text(),'replacement')
            self.assertEqual((moved/'logs'/(self.name+'.log')).read_text(),'synthetic')
            self.assert_released()
        finally:
            shutil.rmtree(parent);moved.rename(parent)

    def test_optional_symlink_and_mode_changes_fail_before_side_effects(self):
        for kind in ('symlink', 'mode'):
            with self.subTest(kind=kind):
                self.seed();self.configure();moved=self.work/'saved-logs'
                if kind=='symlink':
                    self.logs.rename(moved);self.logs.symlink_to(moved,target_is_directory=True)
                else: self.logs.chmod(0o777)
                try:
                    self.assertEqual(self.run_owner(), (-1,777,888))
                    self.assertEqual([e for e in self.events if e<1000],[])
                    self.assertEqual(self.state(), (True,True,True,True))
                    self.assert_released()
                finally:
                    if kind=='symlink': self.logs.unlink();moved.rename(self.logs)
                    else: self.logs.chmod(0o755)

    def test_nested_directory_replacement_during_recursion_preserves_both_trees(self):
        for target_depth in (1,2):
            with self.subTest(depth=target_depth):
                self.seed();self.configure();fired=[]
                target=self.backup/self.name if target_depth==1 else self.backup/self.name/'child'
                moved=target.with_name(target.name+'-old')
                def event(stage):
                    if stage==2000+target_depth and not fired:
                        fired.append(1);target.rename(moved);target.mkdir(mode=0o700)
                        (target/'keep').write_text('replacement')
                try:
                    self.assertEqual(self.run_owner(event), (0,0,0))
                    self.assertEqual(fired,[1]);self.assertEqual(self.lib.uninst_status(),503)
                    self.assertEqual(self.state(), (False,False,True,True))
                    self.assertEqual((target/'keep').read_text(),'replacement')
                    self.assertTrue((moved/'child'/'evidence').exists() if target_depth==1 else
                                    (moved/'evidence').exists())
                    self.assert_released()
                finally:
                    shutil.rmtree(target);moved.rename(target)

    def test_log_root_swap_after_first_unlink_preserves_exact_partial_state(self):
        moved=self.work/'log-partial';fired=[]
        def event(stage):
            # Bootstrap (1..3), deploy marker (4,5), scripts (6,7), first log (8).
            if stage==1008 and not fired:
                fired.append(1);self.logs.rename(moved);self.logs.mkdir(mode=0o755)
                (self.logs/(self.name+'.log.1')).write_text('new')
        try:
            self.assertEqual(self.run_owner(event), (0,0,0))
            self.assertEqual(self.state(), (False,False,True,True))
            self.assertFalse((moved/(self.name+'.log')).exists())
            self.assertTrue((moved/(self.name+'.log.1')).exists())
            self.assertEqual((self.logs/(self.name+'.log.1')).read_text(),'new')
            self.assert_released()
        finally:
            shutil.rmtree(self.logs);moved.rename(self.logs)

    def test_file_replacement_after_recursive_stat_is_not_unlinked(self):
        target=self.backup/self.name/'child'/'evidence';moved=target.with_name('old-evidence');fired=[]
        def event(stage):
            if stage==2003 and not fired:
                fired.append(1);target.rename(moved);target.write_text('replacement')
        self.assertEqual(self.run_owner(event),(0,0,0))
        self.assertEqual(fired,[1]);self.assertEqual(self.lib.uninst_status(),503)
        self.assertEqual(target.read_text(),'replacement');self.assertEqual(moved.read_text(),'synthetic')
        self.assertEqual(self.state(),(False,False,True,True))
        self.assert_released()

    def test_recursive_directory_replaced_by_symlink_never_follows_target(self):
        outside=self.work/'outside-link';outside.mkdir();(outside/'keep').write_text('keep')
        self.addCleanup(shutil.rmtree,outside)
        target=self.backup/self.name/'child';moved=target.with_name('old-child');fired=[]
        def event(stage):
            if stage==2002 and not fired:
                fired.append(1);target.rename(moved);target.symlink_to(outside,target_is_directory=True)
        self.assertEqual(self.run_owner(event),(0,0,0))
        self.assertEqual(fired,[1]);self.assertEqual(self.lib.uninst_status(),503)
        self.assertTrue(target.is_symlink());self.assertTrue((moved/'evidence').exists())
        self.assertEqual((outside/'keep').read_text(),'keep')
        self.assertEqual(self.state(),(False,False,True,True))
        self.assert_released()

    def test_same_holder_replacement_at_marker_creation_or_release_is_preserved(self):
        for at in (1004,1005,4,12):
            with self.subTest(at=at):
                self.seed();self.configure();marker=self.metadata/'.deploy.lock'
                moved=self.metadata/'owned-marker';fired=[]
                def event(stage):
                    if stage==at and not fired:
                        fired.append(1);marker.rename(moved);marker.write_text(self.name+'\n');marker.chmod(0o600)
                try:
                    rc,removed,sync=self.run_owner(event)
                    self.assertEqual((rc,sync),(0,0));self.assertEqual(fired,[1])
                    self.assertTrue(self.lib.uninst_paths_release_refused())
                    self.assertEqual(marker.read_text(),self.name+'\n')
                    self.assertEqual(moved.read_text(),self.name+'\n')
                    if at==12:
                        self.assertEqual(removed,1);self.assertTrue(self.response()['ok'])
                    else:
                        self.assertEqual(removed,0);self.assertEqual(self.lib.uninst_status(),503)
                        self.assertEqual(self.state(),(True,True,True,True))
                    self.assertFalse(self.lib.uninst_active())
                finally:
                    marker.unlink(missing_ok=True);moved.unlink(missing_ok=True)

    def test_take_failure_never_unlinks_replacement_marker(self):
        marker=self.metadata/'.deploy.lock';moved=self.metadata/'owned-marker'
        self.configure(fault=4)
        def event(stage):
            if stage==1004:
                marker.rename(moved);marker.write_text(self.name+'\n');marker.chmod(0o600)
        try:
            self.assertEqual(self.run_owner(event),(0,0,0))
            self.assertEqual(self.lib.uninst_status(),409)
            self.assertTrue(self.lib.uninst_paths_release_refused())
            self.assertTrue(marker.exists());self.assertTrue(moved.exists())
            self.assertEqual(self.state(),(True,True,True,True))
        finally:
            marker.unlink(missing_ok=True);moved.unlink(missing_ok=True)

    def test_in_place_marker_holder_change_is_refused_and_preserved(self):
        for at in (4,12):
            with self.subTest(at=at):
                self.seed();self.configure();marker=self.metadata/'.deploy.lock'
                def event(stage):
                    if stage==at: marker.write_text('other.sh\n')
                try:
                    self.assertEqual(self.run_owner(event),(0,int(at==12),0))
                    self.assertTrue(self.lib.uninst_paths_release_refused())
                    self.assertEqual(marker.read_text(),'other.sh\n')
                    if at==4:
                        self.assertEqual(self.state(),(True,True,True,True));self.assertEqual(self.lib.uninst_status(),503)
                    else: self.assertTrue(self.response()['ok'])
                finally: marker.unlink(missing_ok=True)

    def test_marker_hardlink_is_not_treated_as_exclusive_ownership(self):
        marker=self.metadata/'.deploy.lock';link=self.metadata/'marker-link'
        def event(stage):
            if stage==4: os.link(marker,link)
        try:
            self.assertEqual(self.run_owner(event),(0,0,0))
            self.assertEqual(self.lib.uninst_status(),503)
            self.assertTrue(self.lib.uninst_paths_release_refused())
            self.assertEqual(marker.stat().st_ino,link.stat().st_ino)
            self.assertEqual(self.state(),(True,True,True,True))
        finally:
            link.unlink(missing_ok=True);marker.unlink(missing_ok=True)

    def test_metadata_root_replacement_does_not_release_either_marker(self):
        moved=self.work/'metadata-old';fired=[]
        def event(stage):
            if stage==4 and not fired:
                fired.append(1);self.metadata.rename(moved);self.metadata.mkdir(mode=0o755)
                (self.metadata/'.deploy.lock').write_text(self.name+'\n')
                (self.metadata/'.deploy.lock').chmod(0o600)
                (self.metadata/'.appmeta').write_text('replacement')
        try:
            self.assertEqual(self.run_owner(event),(0,0,0))
            self.assertTrue(self.lib.uninst_paths_release_refused())
            self.assertTrue((moved/'.deploy.lock').exists())
            self.assertTrue((self.metadata/'.deploy.lock').exists())
            self.assertEqual((self.metadata/'.appmeta').read_text(),'replacement')
        finally:
            shutil.rmtree(self.metadata);moved.rename(self.metadata)

    def test_deep_tree_and_symlink_keep_original_limits_and_no_follow(self):
        outside=self.work/'outside';outside.mkdir();(outside/'keep').write_text('keep')
        self.addCleanup(shutil.rmtree,outside)
        (self.backup/self.name/'link').symlink_to(outside,target_is_directory=True)
        self.assertEqual(self.run_owner(),(0,1,0))
        self.assertEqual((outside/'keep').read_text(),'keep')
        self.seed();self.configure()
        node=self.backup/self.name
        for i in range(18): node=node/str(i);node.mkdir()
        (node/'keep').write_text('deep')
        self.assertEqual(self.run_owner(),(0,0,0))
        self.assertEqual(self.lib.uninst_status(),503)
        self.assertTrue((node/'keep').exists())
        self.assertEqual(self.state(),(False,False,True,True))
        self.assert_released()

    def test_original_boundary_matrix_and_sanitizers(self):
        self.lib.uninst_events(original.EVENT())
        for runner in (self.uninstall_runner,self.uninstall_sanitized):
            self.seed()
            result=subprocess.run([str(runner)],capture_output=True,text=True,timeout=90,
                env={**os.environ,'ASAN_OPTIONS':'detect_leaks=1:halt_on_error=1',
                     'UBSAN_OPTIONS':'halt_on_error=1'})
            self.assertEqual(result.returncode,0,result.stdout+result.stderr)
            self.assertIn('fd stable',result.stdout)
            self.assertEqual(result.stderr,'')

    def test_fixture_macro_is_required(self):
        result=subprocess.run(['cc','-x','c','-fsyntax-only','-'],input=
            '#include "'+str(original.writers.DRAFT/'ctl-web-uninstall-paths.inc')+'"\n',
            capture_output=True,text=True)
        self.assertNotEqual(result.returncode,0)
        self.assertIn('fixture-only',result.stderr)


if __name__=='__main__': unittest.main()

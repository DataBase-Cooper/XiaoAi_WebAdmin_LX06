"""Real retained settings/script source -> same guarded expression WINDOW/sink."""
import ctypes as C
import fcntl
import json
import os
import subprocess
import unittest

import test_bound_source_draft as prior
from test_expression_guard_draft import Delivery
from test_expression_window_draft import Outcome, Prepared, DRAFT


class ExpressionSource(unittest.TestCase):
    HEADER_STAGE=True
    for _name in ('run_patch','multipart','wire','receive_all','values','attempt','attach',
                  'decode','peer','record_for','bind','send','done','unchanged','hook','put',
                  'source_acquire','source_release','source_send','snapshot_files','assert_free',
                  'effects','run_caller','fixture','poll','take'):
        locals()[_name]=prior.BoundSource.__dict__[_name]

    @classmethod
    def setUpClass(cls):
        prior.BoundSource.setUpClass.__func__(cls)
        for name in ('template-expression.h','template-expression.inc','template-runtime.h',
                     'template-runtime.inc','ctl-expression.inc','declaration-expression.h',
                     'declaration-expression.inc','expression-window.h','expression-window.inc',
                     'expression-guard.h','expression-guard.inc','expression-source.inc',
                     'test-expression-source.c'):
            (cls.work/name).write_bytes((DRAFT/name).read_bytes())
        for name in ('rev12-expression.patch','rev12-runtime.patch','rev12-declaration.patch',
                     'rev12-window.patch','rev12-guard.patch'):
            patch=DRAFT/name
            if name=='rev12-declaration.patch':
                typed=DRAFT/'rev13-typed-script.patch'
                if typed.is_file():
                    # The earlier owner setup already built the old upload
                    # loop. Rebuild these generated parser inputs through the
                    # exact current capacity -> expression -> typed-upload
                    # recipe; keep every original pin and behavioral assertion.
                    build=cls.work/'typed-script-recipe';build.mkdir()
                    for source in ('ctl-config.c','ctl-config.h','declaration-reader.c'):
                        (build/source).write_bytes((DRAFT/source).read_bytes())
                    for piece in ('rev11-declaration-capacity.patch','rev12-declaration.patch','rev13-typed-script.patch'):
                        result=subprocess.run(['patch','--batch','--fuzz=0','-p1','-i',str(DRAFT/piece)],
                            cwd=build,capture_output=True,text=True)
                        if result.returncode:raise AssertionError(result.stdout+result.stderr)
                    for source in ('ctl-config.c','ctl-config.h','declaration-reader.c'):
                        (cls.work/source).write_bytes((build/source).read_bytes())
                    (cls.work/'ctl-list-approval.h').write_bytes((DRAFT/'ctl-list-approval.h').read_bytes())
                    continue
                else:
                    # The original full-script parser already renamed cfg_parse
                    # to cfg_parse_common. Adapt ONLY that adjacent context; keep
                    # every +/- line and require exact remaining context (fuzz=0).
                    text=patch.read_text()
                    old=('@@ -231,7 +233,7 @@\n'
                         '         }\n         if(count>CFG_CANDIDATES) return CFG_CAPACITY;\n'
                         '     }\n-    return CFG_OK;\n+    return cfg_expr_channels(c);\n }\n'
                         ' int cfg_parse(const char *header,size_t length,struct cfg *out) {\n'
                         '     if(!header||!out) return CFG_INVALID;\n')
                    new=old.replace(
                        ' int cfg_parse(const char *header,size_t length,struct cfg *out) {\n'
                        '     if(!header||!out) return CFG_INVALID;\n',
                        ' static int cfg_parse_common(const char *header,size_t length,int script,\n'
                        '                             struct cfg *out,size_t *extent) {\n')
                    if text.count(old)!=1:raise AssertionError('declaration patch context drift')
                    patch=cls.work/'rev12-source-declaration.patch'
                    patch.write_text(text.replace(old,new))
            cls.run_patch(patch)
        p=cls.work/'template-matcher.c';raw=p.read_text()
        needle='int *branch, unsigned budget) {\n'
        if raw.count(needle)!=1:raise AssertionError('original matcher entry drift')
        p.write_text(raw.replace(needle,needle+
            '    extern void expr_test_note_match(void); expr_test_note_match();\n'))
        cls.wrapper.write_text(cls.wrapper.read_text()+'\n#include "test-expression-source.c"\n')
        cls.command+=['-DLX06_REV12_EXPRESSION_FIXTURE','-DLX06_REV12_RUNTIME_FIXTURE',
            '-DLX06_REV12_DECLARATION_FIXTURE','-DLX06_REV12_WINDOW_FIXTURE',
            '-DLX06_REV12_GUARD_FIXTURE','-DLX06_EXPRESSION_SOURCE_FIXTURE','-Wno-unused-function']
        old=cls.lib;cls.expression_runners=[]
        for name,flags in (('expression-source.so',['-shared','-fPIC','-Wl,-z,defs']),
            ('expression-source-runner',['-DEXPR_SOURCE_RUNNER']),
            ('expression-source-sanitized',['-DEXPR_SOURCE_RUNNER','-O1','-g',
                '-fsanitize=address,undefined','-fno-omit-frame-pointer','-fno-pie','-no-pie'])):
            p=subprocess.run([*cls.command,*flags,'-o',str(cls.work/name)],capture_output=True)
            if p.returncode:raise AssertionError(p.stderr.decode())
            if name.endswith('.so'):cls.lib=C.CDLL(str(cls.work/name))
            else:cls.expression_runners.append(cls.work/name)
        for name,fn in old.__dict__.items():
            if isinstance(fn,C._CFuncPtr):
                getattr(cls.lib,name).argtypes=fn.argtypes;getattr(cls.lib,name).restype=fn.restype
        lib=cls.lib
        lib.es_prepare.argtypes=[C.c_char_p,C.c_char_p,C.c_char_p]
        lib.es_config.argtypes=[C.c_int]*4
        lib.es_poll.argtypes=[C.c_char_p,C.c_uint64,C.POINTER(Outcome)]
        lib.es_prompt.argtypes=[C.c_int]
        lib.es_take.argtypes=[C.c_uint64,C.c_uint64]
        lib.es_saved.argtypes=[C.POINTER(Delivery),C.POINTER(Prepared)]
        lib.es_stat.argtypes=[C.c_int]
        lib.es_fault.argtypes=[C.c_int]

    def setUp(self):
        self.lib.es_reset()
        prior.BoundSource.setUp(self)
        self.header=('# LX06-PHONE-APPS: demo\n# LX06-OFFICIALWAKEUP: on\n'
            '# LX06-DEMO-CTL: (播放 OR 我要听){query}|点播{query} => play value={query}\n').encode()
        self.put(self.script,self.header+b'exit 2\n')

    def tearDown(self):
        self.lib.es_release();prior.BoundSource.tearDown(self)

    def prepare(self,rc=0,app=b'demo',source=b'official'):
        self.assertEqual(self.lib.es_prepare(os.fsencode(self.persistent),app,source),rc)

    def final(self,text='我要听 A B，C！',now=10):
        out=Outcome();rc=self.lib.es_poll(text.encode() if text else None,now,C.byref(out))
        return rc,out

    def stats(self):return tuple(self.lib.es_stat(i) for i in range(6))

    def saved(self):
        d=Delivery();p=Prepared();self.lib.es_saved(C.byref(d),C.byref(p))
        return d,p,{v.key.decode():v.value.decode() for v in p.params[:p.count]}

    def overlay(self,value):
        # Original persistent contract: one string, ordered rows joined by LF.
        if isinstance(value,list):value='\n'.join(value)
        self.put(self.record,json.dumps({'opaque':'fixture_private','lx06_ctl_v1':json.dumps(
            {'LX06-DEMO-CTL':value},ensure_ascii=False)},ensure_ascii=False).encode())

    def assert_cancelled(self):
        rc,o=self.final();self.assertEqual((rc,o.status,o.branch,o.text),(1,6,-1,b''))
        self.assertLess(self.lib.es_take(3,4),0);self.assertEqual(self.stats()[0],0)
        self.assertEqual(self.stats()[3],0)

    def test_original_source_lock_survives_writer_return_and_closes_after_reader(self):
        self.prepare()
        with (self.store/'.lock').open('rb') as fd:
            with self.assertRaises(BlockingIOError):fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
        self.assertEqual(self.final()[1].branch,1);self.assertEqual(self.lib.es_take(3,4),0)
        d,p,params=self.saved()
        self.assertEqual((d.script,d.source,p.branch,p.op,params),
            (b'demo.sh',b'official',1,b'play',{'value':'A B，C'}))
        self.assertEqual(self.stats(),(0,1,1,1,1,1))
        self.lib.es_release();self.lib.es_release()
        with (self.store/'.lock').open('rb') as fd:fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)

    def test_same_record_overlay_replaces_ctl_without_leaking_other_fields(self):
        self.overlay('(呼叫 OR 拨打){query} => dial recipient={query}')
        raw=self.record.read_bytes();inode=self.record.stat().st_ino
        self.prepare(source=b'local');self.assertEqual(self.final('拨打示例')[1].branch,1)
        self.assertEqual(self.lib.es_take(3,4),0);d,p,values=self.saved()
        self.assertEqual((d.source,p.op,values),(b'local',b'dial',{'recipient':'示例'}))
        self.assertNotIn(b'fixture_private',bytes(d)+bytes(p))
        self.assertEqual((self.record.read_bytes(),self.record.stat().st_ino),(raw,inode))

    def test_empty_ctl_or_unknown_app_refuses_before_asr_and_releases_lock(self):
        for app,value in [(b'demo',[]),(b'other',['播放{query} => play value={query}'])]:
            self.lib.es_reset();self.overlay(value);self.prepare(-1,app)
            self.assertEqual(self.stats()[:4],(0,0,0,0))
            with (self.store/'.lock').open('rb') as fd:fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)

    def test_script_body_beyond_header_changes_cancel_before_matching(self):
        self.put(self.script,self.header+b'exit 2\n#'+b'x'*40000+b'\n')
        self.prepare()
        with self.script.open('ab') as fd:fd.write(b'# changed\n')
        self.assert_cancelled();self.assertEqual(self.stats()[-1],0)

    def test_same_bytes_replaced_script_cancels_and_restoration_does_not_revive(self):
        self.prepare();old=self.script.with_suffix('.old');self.script.rename(old)
        self.put(self.script,old.read_bytes());self.assert_cancelled()
        self.script.unlink();old.rename(self.script);self.assert_cancelled()

    def test_missing_record_appearing_and_present_record_replacement_revoke(self):
        for present in (False,True):
            self.lib.es_reset()
            if present:self.overlay(['播放{query} => play value={query}'])
            self.prepare()
            if present:
                replacement=self.record.with_suffix('.new');self.put(replacement,self.record.read_bytes())
                replacement.replace(self.record)
            else:self.overlay([])
            self.assert_cancelled()

    def test_hit_then_record_change_rejects_sink_without_second_match(self):
        self.prepare();self.assertEqual(self.final()[1].status,1);self.overlay([])
        self.assertLess(self.lib.es_take(3,4),0);self.assertLess(self.lib.es_take(3,4),0)
        self.assertEqual(self.stats(),(0,1,1,0,1,1))

    def test_lock_replacement_cancels_active_reader(self):
        self.prepare();lock=self.store/'.lock';lock.unlink();self.put(lock,b'');self.assert_cancelled()

    def test_script_directory_named_root_replacement_cancels(self):
        self.prepare();old=self.persistent.with_name('saved-script-root');self.persistent.rename(old)
        self.persistent.mkdir(mode=0o700)
        try:self.assert_cancelled()
        finally:self.persistent.rmdir();old.rename(self.persistent)

    def test_settings_directory_named_root_replacement_cancels(self):
        self.prepare();old=self.store.with_name('saved-settings-root');self.store.rename(old)
        self.store.mkdir(mode=0o700)
        try:self.assert_cancelled()
        finally:self.store.rmdir();old.rename(self.store)

    def test_asr_callbacks_cannot_publish_late_hit_after_source_change(self):
        for event in (3,4,5,6):
            for mutation in (1,2,3):
                self.lib.es_reset();self.record.unlink(missing_ok=True)
                self.put(self.script,self.header+b'exit 2\n');self.prepare()
                self.lib.es_config(event,mutation,0,0);self.assert_cancelled()
                self.assertEqual(self.stats()[1:3],(1,1))

    def test_source_change_during_asr_open_refuses_and_closes_reader(self):
        self.lib.es_config(1,1,0,0);self.prepare(-1)
        self.assertEqual(self.stats()[:4],(0,1,1,0))

    def test_feed_callback_source_change_releases_reader(self):
        self.prepare();self.lib.es_config(2,1,0,0)
        self.assertLess(self.lib.es_feed(),0);self.assert_cancelled()

    def test_external_owner_callback_mutation_is_rechecked_before_asr(self):
        self.lib.es_config(7,1,0,0);self.prepare(-1)
        self.assertEqual(self.stats()[:4],(0,0,0,0))

    def test_required_review_rejects_or_detects_its_own_source_mutation(self):
        self.lib.es_config(0,0,-1,0);self.prepare(-1);self.assertEqual(self.stats()[4],1)
        self.lib.es_reset();self.lib.es_config(8,1,0,0);self.prepare(-1)
        self.assertEqual(self.stats()[:5],(0,0,0,0,1))

    def test_reask_source_change_cannot_remount(self):
        self.prepare();self.assertEqual(self.final('播放')[1].pending,1)
        self.assertEqual(self.stats()[:3],(0,1,1));self.overlay([])
        self.assertLess(self.lib.es_prompt(1),0);self.assert_cancelled()
        self.assertEqual(self.stats()[:3],(0,1,1))

    def test_one_reask_then_second_branch_and_exactly_one_sink(self):
        self.prepare();self.assertEqual(self.final('播放')[0],0)
        self.assertEqual(self.lib.es_prompt(1),0)
        self.assertEqual(self.final('点播示例',21)[1].branch,0)
        self.assertEqual(self.lib.es_take(3,4),0);self.assertLess(self.lib.es_take(3,4),0)
        self.assertEqual(self.stats(),(0,2,2,1,1,2));self.assertEqual(self.saved()[2],{'value':'示例'})

    def test_wrong_owner_epoch_and_failed_sink_never_retry(self):
        self.prepare();self.final()
        self.assertLess(self.lib.es_take(2,4),0);self.assertLess(self.lib.es_take(3,5),0)
        self.lib.es_config(0,0,0,-7);self.assertEqual(self.lib.es_take(3,4),-7)
        self.assertLess(self.lib.es_take(3,4),0);self.assertEqual(self.stats()[3],1)

    def test_busy_settings_lock_refuses_without_asr(self):
        self.put(self.store/'.lock',b'')
        with (self.store/'.lock').open('rb') as fd:
            fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB);self.prepare(-1)
        self.assertEqual(self.stats()[:4],(0,0,0,0))

    def test_source_object_allocation_failure_releases_original_writer_lock(self):
        self.lib.es_fault(1);self.prepare(-1)
        self.assertEqual(self.stats(),(0,0,0,0,0,0))
        with (self.store/'.lock').open('rb') as fd:fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)

    def test_invalid_record_or_ctl_never_falls_back_to_script_defaults(self):
        for raw in (b'{}junk',b'{"lx06_ctl_v1":"bad"}'):
            self.put(self.record,raw);self.prepare(-1)
            self.assertEqual(self.stats()[:4],(0,0,0,0))
        self.overlay('(播放 OR){query} => play value={query}');self.prepare(-1)
        self.assertEqual(self.stats()[:4],(0,0,0,0))

    def test_owner_callback_source_change_at_take_blocks_pending_sink(self):
        self.prepare();self.assertEqual(self.final()[1].status,1)
        self.lib.es_config(7,1,0,0);self.assertLess(self.lib.es_take(3,4),0)
        self.assertEqual(self.stats(),(0,1,1,0,1,1))

    def test_normal_and_sanitized_real_source_cycles(self):
        for runner in self.expression_runners:
            p=subprocess.run([str(runner)],capture_output=True,timeout=40,
                env=dict(os.environ,ASAN_OPTIONS='detect_leaks=1:halt_on_error=1',UBSAN_OPTIONS='halt_on_error=1'))
            self.assertEqual(p.returncode,0,p.stderr.decode());self.assertEqual(p.stderr,b'')
            self.assertIn(b'cycles=60 sink=60 revoke=60 fd_stable=1',p.stdout)

    def test_fixture_macro_is_required(self):
        command=[v for v in self.command if v!='-DLX06_EXPRESSION_SOURCE_FIXTURE']
        p=subprocess.run([*command,'-shared','-fPIC','-o',str(self.work/'must-refuse-expression-source.so')],
            capture_output=True)
        self.assertNotEqual(p.returncode,0);self.assertIn(b'expression retained source is fixture-only',p.stderr)


if __name__=='__main__':unittest.main()

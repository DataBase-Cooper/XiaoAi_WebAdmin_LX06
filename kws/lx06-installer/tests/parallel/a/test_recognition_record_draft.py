"""Same original flat record/CTL overlay -> typed policy -> original matcher/store."""
import ctypes as C
import fcntl
import hashlib
import json
import os
import subprocess
import unittest

import test_recognition_policy_draft as prior
import test_ctl_helper_draft as helper
DRAFT, ROOT = helper.DRAFT, helper.ROOT
Settings, Effective, Recognition = prior.Settings, prior.Effective, prior.Recognition


class RecognitionRecord(unittest.TestCase):
    cfg = prior.RecognitionPolicy.cfg
    read = prior.RecognitionPolicy.read
    build = prior.RecognitionPolicy.__dict__['build']
    run_patch = prior.RecognitionPolicy.__dict__['run_patch']

    @classmethod
    def setUpClass(cls):
        prior.RecognitionPolicy.setUpClass.__func__(cls)
        raw=helper.ORIGINAL.read_bytes()
        if hashlib.sha256(raw).hexdigest()!=helper.ORIGINAL_SHA:
            raise AssertionError('original helper changed')
        (cls.work/'script-settings.c').write_bytes(raw)
        prior.RecognitionPolicy.run_patch.__func__(cls,DRAFT/'helper.patch')
        for name in ('recognition-record.inc','test-recognition-record.c'):
            (cls.work/name).write_bytes((DRAFT/name).read_bytes())
        cls.store=cls.work/'settings';cls.store.mkdir(mode=0o700)
        cls.record=cls.store/'demo.sh.json'
        cls.flags += ['-DLX06_RECOGNITION_RECORD_FIXTURE',
            '-iquote',str(helper.ORIGINAL.parent),'-I'+str(DRAFT),
            '-I'+str(ROOT/'kws/lx06-installer/runtime/common'),
            '-I'+str(ROOT/'kws/lx06-installer/runtime/doubao/src'),
            f'-DLX06_SETTINGS_DIR="{cls.store}"']
        cls.sources=[str(cls.work/n) for n in ('ctl-config.c','test-recognition-record.c')]
        (cls.work/'bridge-view.c').write_bytes((DRAFT/'bridge-view.c').read_bytes())
        cls.sources.append(str(cls.work/'bridge-view.c'))
        cls.runners=[]
        for name,extra in (('record.so',['-shared','-fPIC','-Wl,-z,defs']),
                ('record-runner',['-DREC_RECORD_RUNNER']),
                ('record-sanitized',['-DREC_RECORD_RUNNER','-O1','-g',
                    '-fsanitize=address,undefined','-fno-omit-frame-pointer','-fno-pie','-no-pie'])):
            prior.RecognitionPolicy.build.__func__(cls,name,extra)
            if name.endswith('.so'):new=C.CDLL(str(cls.work/name))
            else:cls.runners.append(cls.work/name)
        old=cls.lib;cls.lib=new
        for name in ('decl_test_cfg_size','cfg_parse','cfg_value','decl_test_fault','rec_test_calls'):
            a=getattr(old,name);b=getattr(new,name);b.argtypes=a.argtypes;b.restype=a.restype
        new.rr_load.argtypes=[C.c_void_p,C.c_char_p,C.POINTER(C.c_void_p)]
        new.rr_reload.argtypes=[C.c_void_p,C.POINTER(C.c_void_p)]
        new.rr_close.argtypes=[C.c_void_p]
        new.rr_view.argtypes=[C.c_void_p,C.POINTER(Settings),C.POINTER(Effective)]
        new.rr_match.argtypes=[C.c_void_p,C.c_int,C.c_char_p,C.POINTER(Recognition)]
        new.rr_merge.argtypes=[C.c_void_p,C.c_char_p,C.c_char_p,C.c_void_p]
        new.rr_save.argtypes=[C.c_void_p,C.c_char_p,C.c_int]
        new.rr_config.argtypes=[C.c_int]*3

    def setUp(self):
        self.lib.decl_test_fault(0);self.lib.rr_config(1,0,0)
        if self.record.exists():self.record.unlink()
        self.header=('# LX06-PHONE-APPS: demo\n# 小爱通道唤醒词: 暂停,播放{query}\n'
            '# LX06-LOCAL-CHANNEL: 暂停|播放{query}\n# LX06-DEMO-CTL: 暂停 => pause\n'
            '# LX06-DEMO-CTL: 播放{query} => play value={query}\n').encode()
        rc,self.defaults=self.read(self.header);self.assertEqual(rc,0)

    @staticmethod
    def encoded(obj):return json.dumps(obj,ensure_ascii=False,separators=(',',':')).encode()

    def outer(self,policy=None,**extra):
        if policy is not None:extra['fixture_rec']=self.encoded(policy).decode()
        return self.encoded(extra)

    def load(self,raw=b'{}',rc=0):
        out=C.c_void_p(1)
        self.assertEqual(self.lib.rr_load(self.defaults,raw,C.byref(out)),rc)
        if rc:self.assertEqual(out.value,1);return
        self.addCleanup(self.lib.rr_close,out)
        return out

    def view(self,r):
        s=Settings();e=Effective();self.assertEqual(self.lib.rr_view(r,C.byref(s),C.byref(e)),0)
        return s,e

    def merge(self,policy,current=b'{}',rc=0):
        out=C.create_string_buffer(b'Z'*8193,8193);before=out.raw
        raw=policy if isinstance(policy,bytes) else self.encoded(policy)
        self.assertEqual(self.lib.rr_merge(self.defaults,current,raw,out),rc)
        if rc:self.assertEqual(out.raw,before)
        return out.value

    @staticmethod
    def local(mode='off',dispatch='listen',**kw):
        return dict(channels=dict(local=dict(mode=mode,wake_dispatch=dispatch,**kw)))

    def test_missing_policy_is_read_only_legacy_defaults(self):
        r=self.load();s,e=self.view(r)
        self.assertEqual((s.fixed,s.regex,s.model,e.official,e.local,e.dispatch),(1,1,0,1,1,1))
        self.assertFalse(self.record.exists())

    def test_empty_legacy_is_off_direct(self):
        rc,self.defaults=self.read(b'# LX06-PHONE-APPS: demo\n');self.assertEqual(rc,0)
        s,e=self.view(self.load());self.assertEqual((e.official,e.local,e.dispatch),(0,0,0))

    def test_partial_channel_object_keeps_other_legacy_channel(self):
        s,e=self.view(self.load(self.outer(self.local())))
        self.assertEqual((e.official,e.local,e.dispatch),(1,0,0))
        s,e=self.view(self.load(self.outer(dict(channels=dict(official=dict(mode='off'))))))
        self.assertEqual((e.official,e.local,e.dispatch),(0,1,1))

    def test_local_close_derives_direct_without_enabling_text(self):
        raw=self.merge(self.local());s,e=self.view(self.load(raw))
        self.assertEqual((e.local,e.dispatch),(0,0))
        result=Recognition();self.assertEqual(self.lib.rr_match(self.load(raw),1,'暂停'.encode(),C.byref(result)),0)
        self.assertEqual(result.status,0)

    def test_local_enabled_regex_normalizes_effective_listen(self):
        s,e=self.view(self.load(self.outer(self.local('regex','direct'))))
        self.assertEqual((e.local,e.dispatch),(1,1))

    def test_explicit_off_can_keep_explicit_direct(self):
        s,e=self.view(self.load(self.outer(self.local('off','direct'))))
        self.assertEqual((e.local,e.dispatch),(0,0))

    def test_whole_record_overlay_precedes_policy_validation(self):
        raw=self.outer(self.local('regex'),lx06_ctl_v1=self.encoded({
            'LX06-LOCAL-CHANNEL':'','LX06-DEMO-CTL':'用户 => stop'}).decode())
        r=self.load(raw);s,e=self.view(r);self.assertEqual((e.local,e.dispatch),(0,0))
        out=Recognition();self.assertEqual(self.lib.rr_match(r,3,'用户'.encode(),C.byref(out)),0)
        self.assertEqual((out.status,out.match.index,out.match.kind),(2,0,1))

    def test_original_match_index_branch_capture_and_single_call(self):
        r=self.load(self.outer(dict(recognition=dict(fixed_enabled=False))))
        out=Recognition();self.assertEqual(self.lib.rr_match(r,0,'播放 A B，C！'.encode(),C.byref(out)),0)
        self.assertEqual((out.status,out.match.index,out.branch,out.match.vars[0].value),(2,1,0,'A B，C'.encode()))
        self.assertEqual(self.lib.rec_test_calls(),1)

    def test_strict_booleans_and_global_all_off_preserve_output(self):
        for value in (0,1,None,'true',[],{}):
            self.load(self.outer(dict(recognition=dict(fixed_enabled=value))),-1)
        self.load(self.outer(dict(recognition=dict(fixed_enabled=False,regex_enabled=False))),-1)

    def test_duplicate_unknown_and_escaped_keys_reject(self):
        for raw in (b'{"recognition":{"fixed_enabled":true,"fixed_enabled":false}}',
            b'{"recognition":{"fixed_\\u0065nabled":true}}',b'{"recognition":{"model_enabled":true}}',
            b'{"channels":{"local":{"mode":"off","wake_dispatch":"listen","extra":1}}}',
            b'{"other":true}',b'{"channels":{"local":{"mode":"off","wake_dispatch":"invalid"}}}'):
            self.merge(raw,rc=-1)

    def test_bad_json_types_and_text_reject(self):
        for raw in (b'[]',b'null',b'{"channels":[]}',b'{"recognition":null}',b'{"model_understanding":false}',
                    b'{"channels":{"official":{"mode":2}}}',b'{"channels":{"official":{"mode":"unknown"}}}',
                    b'{"channels":{"official":{"mode":"off","connection_id":"\\u0000"}}}',b'{"channels":{"official":{"mode":"off","prompt_override":"\\ud800"}}}',b'\xff'):
            self.merge(raw,rc=-1)

    def test_model_connection_lists_keep_original_array_types(self):
        for field in ('connections','intent_connections','extract_connections'):
            for value in (True,None,'example',{}):
                self.merge(dict(model_understanding={field:value}),rc=-1)

    def test_encoded_bytes_exact_record_limit(self):
        raw=self.merge(self.local());obj=json.loads(raw)
        obj['opaque']=''
        empty=self.encoded(obj)
        obj['opaque']='x'*(8192-len(empty))
        current=self.encoded(obj);self.assertEqual(len(current),8192)
        r=self.load(current);self.assertEqual(self.view(r)[1].dispatch,0)
        self.assertEqual(self.merge(self.local(),current),current)
        obj['opaque']+='x';self.load(self.encoded(obj),-1)

    def model(self,**kwargs):
        p=self.local('model',connection_id='example',**kwargs)
        p['model_understanding']=dict(enabled=True);return p

    def test_model_resolves_empty_override_from_connection_default(self):
        s,e=self.view(self.load(self.outer(self.model())))
        self.assertEqual((e.local,e.dispatch,s.local.connection,s.local.prompt),(2,1,b'example',b'Connection default'))
        self.assertEqual(self.lib.rr_stat(0),1)

    def test_model_uses_channel_override_as_data(self):
        prompt='提示 $(example) `example` 原样'
        s,e=self.view(self.load(self.outer(self.model(prompt_override=prompt))))
        self.assertEqual(s.local.prompt,prompt.encode())

    def test_complete_local_edit_preserves_independent_official_model(self):
        policy=self.model(prompt_override='Local prompt')
        policy['channels']['official']=dict(mode='model',connection_id='example',prompt_override='Official prompt')
        current=self.merge(policy)
        proposal=json.loads(json.loads(current)['fixture_rec'])
        proposal['channels']['local']['mode']='off'
        saved=self.merge(proposal,current)
        s,e=self.view(self.load(saved))
        self.assertEqual((e.official,e.local,e.dispatch,s.official.prompt),(2,0,0,b'Official prompt'))
        self.assertEqual(json.loads(json.loads(saved)['fixture_rec'])['channels']['official'],policy['channels']['official'])

    def test_model_without_regex_is_listen(self):
        rc,self.defaults=self.read(b'# LX06-PHONE-APPS: demo\n');self.assertEqual(rc,0)
        s,e=self.view(self.load(self.outer(self.model())))
        self.assertEqual((e.local,e.dispatch,e.paths[1]),(2,1,4))

    def test_empty_model_is_off_without_resolution(self):
        s,e=self.view(self.load(self.outer(self.local('model',connection_id='　',prompt_override=' '))))
        self.assertEqual((e.local,e.dispatch,self.lib.rr_stat(0)),(0,0,0))

    def test_half_model_or_failed_resolution_is_atomic(self):
        self.merge(self.local('model',prompt_override='orphan'),rc=-1)
        for mode in range(1,5):
            self.lib.rr_config(1,mode,0);self.merge(self.model(),rc=-1)

    def test_model_permission_revocation_and_global_off_reject(self):
        self.lib.rr_config(0,0,0);self.merge(self.model(),rc=-1)
        self.lib.rr_config(1,0,0);p=self.model();p['model_understanding']['enabled']=False
        self.merge(p,rc=-1)

    def test_archived_off_model_data_retained_without_lookup(self):
        raw=self.merge(self.local(connection_id='removed',prompt_override='archive'))
        self.assertIn('archive',raw.decode());self.assertEqual(self.lib.rr_stat(0),0)

    def test_raw_unrelated_tokens_and_ctl_are_preserved(self):
        current=b'{ "opaque" : "fixture_private_\\u0078", "lx06_ctl_v1":"{}", "retired":"keep" }'
        raw=self.merge(self.local(),current)
        self.assertIn(b'"opaque" : "fixture_private_\\u0078"',raw)
        self.assertIn(b'"lx06_ctl_v1":"{}"',raw);self.assertEqual(json.loads(raw)['retired'],'keep')

    def test_equal_policy_keeps_whole_record_exact(self):
        p=self.local(dispatch='direct');inner=self.encoded(p).decode()
        current=(' { "opaque" : "fixture_private", "fixture_rec" : '+json.dumps(inner)+' } ').encode()
        self.assertEqual(self.merge(p,current),current)

    def test_dispatch_can_be_omitted_and_is_not_added_on_explicit_save(self):
        for mode,expected in [('off',0),('regex',1)]:
            p=dict(channels=dict(local=dict(mode=mode)))
            raw=self.merge(p)
            self.assertEqual(self.view(self.load(raw))[1].dispatch,expected)
            self.assertNotIn('wake_dispatch',json.loads(raw)['fixture_rec'])

    def test_legacy_dispatch_load_never_writes_then_explicit_save_normalizes(self):
        p=self.local();raw=self.outer(p,opaque='fixture_private')
        self.record.write_bytes(raw);self.record.chmod(0o600)
        before=(self.record.read_bytes(),self.record.stat().st_ino)
        r=C.c_void_p();self.assertEqual(self.lib.rr_reload(self.defaults,C.byref(r)),0)
        self.addCleanup(self.lib.rr_close,r)
        s,e=self.view(r);self.assertEqual((s.local.dispatch,e.dispatch),(1,0))
        self.assertEqual((self.record.read_bytes(),self.record.stat().st_ino),before)
        self.assertEqual(self.lib.rr_save(self.defaults,self.encoded(p),0),0)
        saved=self.record.read_bytes();obj=json.loads(json.loads(saved)['fixture_rec'])
        self.assertEqual(obj['channels']['local']['wake_dispatch'],'direct')
        self.assertEqual(json.loads(saved)['opaque'],'fixture_private')
        canonical=self.encoded(obj);inode=self.record.stat().st_ino
        self.assertEqual(self.lib.rr_save(self.defaults,canonical,0),0)
        self.assertEqual((self.record.read_bytes(),self.record.stat().st_ino),(saved,inode))

    def test_enabled_modes_normalize_old_direct_metadata_on_save(self):
        for p in [self.local('regex','direct'),self.model()]:
            p['channels']['local']['wake_dispatch']='direct'
            raw=self.merge(p);obj=json.loads(json.loads(raw)['fixture_rec'])
            self.assertEqual(obj['channels']['local']['wake_dispatch'],'listen')
            self.assertEqual(self.view(self.load(raw))[1].dispatch,1)

    def test_normalization_keeps_inner_unrelated_bytes_and_escaped_dispatch(self):
        policy=b' { "channels" : { "local" : { "mode":"off", "wake_dispatch":"li\\u0073ten", "connection_id":"old", "prompt_override":"archive" }, "official":{"mode":"regex"} } } '
        raw=self.merge(policy);inner=json.loads(raw)['fixture_rec'].encode()
        self.assertEqual(inner,policy.replace(b'li\\u0073ten',b'direct'))
        self.assertEqual(self.view(self.load(raw))[1].official,1)

    def test_full_capacity_legacy_record_normalizes_without_losing_other_values(self):
        p=self.local();empty=self.outer(p,opaque='')
        current=self.outer(p,opaque='x'*(8192-len(empty)))
        self.assertEqual(len(current),8192)
        saved=self.merge(p,current);self.assertEqual(len(saved),8192)
        self.assertEqual(json.loads(saved)['opaque'],json.loads(current)['opaque'])
        self.assertEqual(json.loads(json.loads(saved)['fixture_rec'])['channels']['local']['wake_dispatch'],'direct')
        self.merge(self.local('regex','direct'),self.outer(None,opaque='x'*8100),rc=-2)

    def test_wrong_dispatch_type_still_rejects_legacy_metadata(self):
        for value in (None,True,0,[],{},''):
            p=self.local();p['channels']['local']['wake_dispatch']=value
            self.merge(p,rc=-1)

    def test_encoded_record_capacity_not_only_inner_size(self):
        current=self.outer(None,opaque='x'*8100)
        self.merge(self.local(),current,rc=-2)
        self.merge(b' '*8193,rc=-2)

    def test_invalid_outer_record_or_ctl_is_rejected(self):
        for current in (b'[]',b'{"opaque":"a","opaque":"b"}',b'{"fixture_rec":{}}',
                b'{"lx06_ctl_v1":"{bad}"}',b'{"opaque":"\\u0000"}'):
            self.load(current,-1)

    def test_original_store_save_reload_and_noop_inode(self):
        self.assertEqual(self.lib.rr_save(self.defaults,self.encoded(self.local()),0),0)
        raw=self.record.read_bytes();inode=self.record.stat().st_ino
        self.assertEqual(self.record.stat().st_mode&0o777,0o600)
        self.assertEqual(self.view(self.load(raw))[1].dispatch,0)
        saved=C.c_void_p();self.assertEqual(self.lib.rr_reload(self.defaults,C.byref(saved)),0)
        self.addCleanup(self.lib.rr_close,saved)
        self.assertEqual(self.view(saved)[1].dispatch,0)
        self.assertEqual(self.lib.rr_save(self.defaults,self.encoded(self.local()),0),0)
        self.assertEqual((self.record.read_bytes(),self.record.stat().st_ino),(raw,inode))

    def test_invalid_proposal_and_guard_refusal_preserve_record_and_release_lock(self):
        self.record.write_bytes(b'{"opaque":"fixture_private"}');self.record.chmod(0o600)
        before=(self.record.read_bytes(),self.record.stat().st_ino)
        for policy,deny in ((dict(recognition=dict(fixed_enabled=False,regex_enabled=False)),0),(self.local(),1)):
            self.assertEqual(self.lib.rr_save(self.defaults,self.encoded(policy),deny),-1)
            self.assertEqual((self.record.read_bytes(),self.record.stat().st_ino),before)
        self.assertFalse(list(self.store.glob('*.new')))
        with (self.store/'.lock').open('rb') as fd:fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)

    def test_busy_original_lock_refuses_before_edit(self):
        lock=self.store/'.lock';lock.touch(mode=0o600,exist_ok=True)
        with lock.open('rb') as fd:
            fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
            self.assertEqual(self.lib.rr_save(self.defaults,self.encoded(self.local()),0),-1)
        self.assertFalse(self.record.exists())

    def test_checked_reload_missing_is_read_only_and_rejects_symlink(self):
        out=C.c_void_p();self.assertEqual(self.lib.rr_reload(self.defaults,C.byref(out)),0)
        self.addCleanup(self.lib.rr_close,out);self.assertFalse(self.record.exists())
        target=self.work/'outside-record';target.write_bytes(b'{}');target.chmod(0o600)
        self.record.symlink_to(target)
        out=C.c_void_p(1);self.assertEqual(self.lib.rr_reload(self.defaults,C.byref(out)),-1)
        self.assertEqual(out.value,1)

    def test_defaults_and_original_record_are_not_mutated(self):
        before=self.defaults.raw;raw=self.outer(self.local(),opaque='fixture_private')
        self.load(raw);self.assertEqual(self.defaults.raw,before)
        self.merge(self.local('regex'),raw);self.assertEqual(self.defaults.raw,before)

    def test_owned_view_survives_input_buffer_changes(self):
        raw=C.create_string_buffer(self.outer(self.model(prompt_override='original')))
        r=self.load(C.cast(raw,C.c_char_p));C.memset(raw,ord('x'),C.sizeof(raw))
        self.assertEqual(self.view(r)[0].local.prompt,b'original')

    def test_plain_and_sanitized_runners(self):
        for runner in self.runners:
            env=dict(os.environ,ASAN_OPTIONS='detect_leaks=1:halt_on_error=1',UBSAN_OPTIONS='halt_on_error=1')
            p=subprocess.run([str(runner)],capture_output=True,env=env)
            self.assertEqual((p.returncode,p.stderr),(0,b''),p.stdout.decode(errors='replace'))
            self.assertIn(b'100 record cycles',p.stdout)

    def test_new_fixture_macro_required(self):
        flags=[x for x in self.flags if x!='-DLX06_RECOGNITION_RECORD_FIXTURE']
        p=subprocess.run([*flags,'-fsyntax-only',self.sources[1]],capture_output=True)
        self.assertNotEqual(p.returncode,0);self.assertIn(b'recognition record is fixture-only',p.stderr)

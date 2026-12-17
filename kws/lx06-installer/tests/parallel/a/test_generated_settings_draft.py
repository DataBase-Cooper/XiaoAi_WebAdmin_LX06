"""Generated complete defaults and retained settings share one native parse."""
import ctypes as C
from dataclasses import replace
import fcntl
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import unittest

import test_recognition_record_draft as prior
import generate_rev11_draft as generator
import template_table_draft as table

DRAFT = prior.DRAFT
Event = C.CFUNCTYPE(C.c_int, C.c_int)


class GeneratedSettings(unittest.TestCase):
    build = prior.RecognitionRecord.__dict__['build']
    run_patch = prior.RecognitionRecord.__dict__['run_patch']

    @classmethod
    def setUpClass(cls):
        prior.RecognitionRecord.setUpClass.__func__(cls)
        # Original preparers consume a pinned helper snapshot. Prove that its
        # only difference from CURRENT runtime code is the accepted typed
        # effective-value block, then retain that current block in compilation.
        pinned = (Path(__file__).parent/'shared/original-ctl-projection.inc').read_bytes()
        if hashlib.sha256(pinned).hexdigest() != '02baff6f1b9981bfaffd040765164dd432869af878ea04b3869a9832b391cda8':
            raise AssertionError('original generated helper resource drift')
        current = (DRAFT/'ctl-helper.inc').read_bytes()
        first = b'static int ctl_effective('
        typed = b'/* The legacy helper is also built without the revision-12 compiler.'
        last = b'static int ctl_public('
        include = b'#include "ctl-config.h"\n'
        typed_include = include+b'#include "ctl-list-approval.h"\n'
        if any(data.count(marker) != 1 for data, marker in ((pinned,first),(pinned,last),
                (current,typed),(current,last),(pinned,include))):
            raise AssertionError('current typed helper boundary drift')
        old_block = pinned[pinned.index(first):pinned.index(last)]
        current_block = current[current.index(typed):current.index(last)]
        if pinned.replace(old_block,current_block,1).replace(include,typed_include,1) != current:
            raise AssertionError('unreviewed helper change outside typed effective block')
        # Keep all original prepare functions, PINS, guards and algorithms.
        source_root = cls.work/'original-generated-source'
        sources = source_root/'docs/plan/parallel-evidence/a/settings-draft'
        sources.mkdir(parents=True)
        # Preserve the original preparers' repository-relative runtime/header
        # reads without substituting any compiled current source.
        (source_root/'kws').symlink_to(DRAFT.parents[4]/'kws', target_is_directory=True)
        for name in (
                'ctl-store.c', 'extension-helper-cache-forget.inc', 'extension-helper-forget.inc',
                'extension-helper-run.inc', 'extension-helper-save.inc', 'extension-intent-store.inc',
                'extension-intent.inc', 'extension-job-store.inc', 'extension-mutation-gate.inc',
                'extension-reserved-schema.inc', 'extract-helper-cache-forget.py', 'audit-writers.py', 'keeper-instance.inc',
                'prepare-extension-helper-cache-forget.py', 'prepare-extension-helper-ctl.py',
                'prepare-extension-helper-forget.py', 'prepare-extension-helper-run.py',
                'prepare-extension-helper-save.py', 'prepare-extension-reserved-owners.py',
                'prepare-extension-reserved-schema.py', 'test-extension-helper-cache-forget.c',
                'test-extension-helper-forget.c', 'test-extension-helper-run.c', 'test-extension-helper-save.c',
                'prepare-generated-settings.py', 'prepare-generated-settings-view.py', 'generator-declaration.c'):
            (sources/name).write_bytes((DRAFT/name).read_bytes())
        (sources/'ctl-helper.inc').write_bytes(pinned)
        spec=importlib.util.spec_from_file_location('generated_settings_prepare',sources/'prepare-generated-settings.py')
        cls.preparer=importlib.util.module_from_spec(spec);spec.loader.exec_module(cls.preparer)
        cls.composition=cls.preparer.prepare(cls.work)
        gate_spec=importlib.util.spec_from_file_location('generated_settings_gate',sources/'prepare-extension-helper-ctl.py')
        gate_module=importlib.util.module_from_spec(gate_spec);gate_spec.loader.exec_module(gate_module)
        cls.gate=gate_module.prepare(cls.work/'script-settings.c',cls.work/'gate')
        # The original gate changes ctl_main only. Compose CURRENT typed
        # effective-value code into that generated gate with exact seams.
        part = cls.work/'gate/helper-ctl.generated.h'
        generated = part.read_bytes()
        if generated.count(old_block) != 1 or generated.count(include) != 1:
            raise AssertionError('original generated typed helper seam drift')
        composed = generated.replace(old_block,current_block,1).replace(include,typed_include,1)
        part.write_bytes(composed)
        cls.gate['current_helper_composition'] = dict(original_sha256=hashlib.sha256(pinned).hexdigest(),
            current_sha256=hashlib.sha256(current).hexdigest(), original_generated_sha256=hashlib.sha256(generated).hexdigest(),
            typed_block_sha256=hashlib.sha256(current_block).hexdigest())
        cls.gate['generated_sha256'][part.name] = hashlib.sha256(composed).hexdigest()
        (cls.work/'script-settings.c').write_bytes(Path(cls.gate['helper']).read_bytes())
        cls.flags += [*cls.composition['flags'],'-I'+str(cls.work),
            *cls.gate['flags'],'-I'+str(cls.work/'gate'),
            '-Wl,--wrap=cfg_parse','-Wl,--wrap=fsync','-Wl,--wrap=renameat']
        (cls.work/'test-generated-settings.c').write_bytes((DRAFT/'test-generated-settings.c').read_bytes())
        cls.sources[1]=str(cls.work/'test-generated-settings.c')
        cls.declaration=generator.qishui_declaration(ctl=True)
        cls.header=cls.work/'generated-header.txt';cls.header.write_bytes(cls.declaration.header().encode())
        def literal(s):
            return 'NULL' if s is None else '"'+''.join('\\%03o'%b for b in s.encode())+'"'
        expected='static const struct gen_field gs_fields[]={\n'+''.join(
            '{'+literal(k)+','+literal(v)+'},\n' for k,v in cls.declaration.fields)+'};\n'
        expected+='static const struct gen_candidate gs_candidates[]={\n'+''.join(
            '{%d,%d,%s,%s},\n'%(s,i,literal(p),literal(r)) for s,i,p,r in cls.declaration.candidates)+'};\n'
        (cls.work/'generated-settings-expected.generated.h').write_text(expected)
        cls.commands=[];cls.outputs=[]
        cls.runners=[]
        for name,extra in [('generated-settings.so',['-shared','-fPIC','-Wl,-z,defs']),
                ('generated-settings-normal',['-DGENERATED_SETTINGS_RUNNER']),
                ('generated-settings-sanitized',['-DGENERATED_SETTINGS_RUNNER','-O1','-g',
                    '-fsanitize=address,undefined','-fno-omit-frame-pointer','-fno-pie','-no-pie'])]:
            command=[*cls.flags,*extra,*cls.sources,'-o',str(cls.work/name)]
            run=subprocess.run(command,capture_output=True,text=True)
            if run.returncode:raise AssertionError(run.stdout+run.stderr)
            cls.commands.append(command)
            if name.endswith('.so'):cls.lib=C.CDLL(str(cls.work/name))
            else:cls.runners.append(cls.work/name)
        lib=cls.lib
        args=[C.c_int,C.c_char_p,C.POINTER(generator._Field),C.c_size_t,
            C.POINTER(generator._Candidate),C.c_size_t]
        lib.gs_test_open.argtypes=[C.c_int,C.c_char_p,C.c_size_t,*args[2:],C.POINTER(C.c_void_p)]
        lib.gs_test_close.argtypes=[C.c_void_p]
        lib.gs_test_match.argtypes=[C.c_void_p,C.c_int,C.c_char_p,C.POINTER(prior.Recognition)]
        lib.gs_test_view.argtypes=[C.c_void_p,C.POINTER(prior.Settings),C.POINTER(prior.Effective)]
        lib.gs_test_counts.argtypes=[C.c_void_p,C.POINTER(C.c_size_t),C.POINTER(C.c_size_t)]
        lib.gs_test_save.argtypes=[C.c_int,C.c_int,*args,C.c_int,C.c_int]
        lib.gs_test_legacy_ctl.argtypes=[C.c_int,C.c_char_p,C.c_char_p,*args[2:]]
        lib.gs_test_config.argtypes=[C.c_int,C.c_int,Event]
        lib.gs_test_pending.argtypes=[C.c_int,C.c_void_p]
        cls.methods=[]

    @classmethod
    def tearDownClass(cls):
        report=os.environ.get('LX06_GENERATED_SETTINGS_REPORT')
        if report:
            target=Path(report).parent/'generated';target.mkdir(exist_ok=True)
            for name in [*cls.composition['generated_sha256'],'generated-settings-expected.generated.h','script-settings.c']:
                (target/name).write_bytes((cls.work/name).read_bytes())
            gate_target=target/'gate';gate_target.mkdir(exist_ok=True)
            for p in (cls.work/'gate').iterdir():
                if p.is_file():(gate_target/p.name).write_bytes(p.read_bytes())
            Path(report).write_text(json.dumps(dict(methods=cls.methods,composition=cls.composition,
                gate=cls.gate,commands=cls.commands,native=cls.outputs,fixture_only=True,integrated=False,
                artifacts={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in cls.runners}),indent=2)+'\n')

    def setUp(self):
        self.lib.gs_test_config(0,0,Event())
        self.record.unlink(missing_ok=True)
        self.header.write_bytes(self.declaration.header().encode())
        self.fields,self.candidates=self.arguments(self.declaration)

    def tearDown(self):self.methods.append(self.id())

    @staticmethod
    def arguments(d):
        return ((generator._Field*len(d.fields))(*(generator._Field(k.encode(),v.encode()) for k,v in d.fields)),
            (generator._Candidate*len(d.candidates))(*(generator._Candidate(s,i,p.encode(),None if r is None else r.encode())
                for s,i,p,r in d.candidates)))

    @staticmethod
    def encoded(obj):return json.dumps(obj,ensure_ascii=False,separators=(',',':')).encode()

    def outer(self,policy=None,overrides=None,**extra):
        if policy is not None:extra['fixture_rec']=self.encoded(policy).decode()
        if overrides is not None:extra['lx06_ctl_v1']=self.encoded(overrides).decode()
        return self.encoded(extra)

    def load(self,raw=b'{}',rc=0,fields=None,candidates=None):
        fields=self.fields if fields is None else fields;candidates=self.candidates if candidates is None else candidates
        out=C.c_void_p(1)
        with self.header.open('rb') as f:
            f.seek(7)
            result=self.lib.gs_test_open(f.fileno(),raw,len(raw),fields,len(fields),candidates,len(candidates),C.byref(out))
            self.assertEqual(f.tell(),7)
        self.assertEqual(result,rc)
        if rc:self.assertEqual(out.value,1);return
        self.addCleanup(self.lib.gs_test_close,out)
        return out

    def save(self,policy,rc=0,missing_owner=False,operation=0):
        raw=policy if isinstance(policy,bytes) else self.encoded(policy)
        with self.header.open('rb') as f:
            dirfd=os.open(self.store,os.O_DIRECTORY|os.O_RDONLY)
            lock=os.open(self.store/'.lock',os.O_CREAT|os.O_WRONLY,0o600)
            try:
                result=self.lib.gs_test_save(dirfd,lock,f.fileno(),raw,self.fields,len(self.fields),
                    self.candidates,len(self.candidates),missing_owner,operation)
                self.assertEqual(result,rc)
            finally:os.close(lock);os.close(dirfd)

    def counts(self,obj):
        n=(C.c_size_t*4)();used=C.c_size_t()
        self.assertEqual(self.lib.gs_test_counts(obj,n,C.byref(used)),0)
        return list(n),used.value

    def test_full_defaults_one_parse_no_defaults_persisted(self):
        obj=self.load();self.assertEqual(self.lib.gs_test_stat(0),1)
        self.assertEqual(self.counts(obj)[0],[280,280,224,292])
        self.assertFalse(self.record.exists());self.assertGreater(self.counts(obj)[1],8192)

    def test_all_224_templates_match_four_effective_scopes(self):
        obj=self.load()
        for row in table.qishui().templates:
            text=row.phrases[0].replace('{artist}','周杰伦').replace('{song}','晴天').replace('{query}','晴天')
            seen=[]
            for scope in range(4):
                out=prior.Recognition()
                self.assertEqual(self.lib.gs_test_match(obj,scope,text.encode(),C.byref(out)),0)
                self.assertEqual(out.status,2)
                seen.append([(v.name,v.value) for v in out.match.vars[:out.match.count]])
            self.assertEqual(seen,[seen[0]]*4)

    def test_existing_ordered_override_and_explicit_empty_are_retained(self):
        raw=self.outer(overrides={'LX06-QISHUI-CTL':'用户乙 => play query=乙\n用户甲 => play query=甲',
            'LX06-LOCAL-CHANNEL':''},opaque='fixture_private')
        obj=self.load(raw);self.assertEqual(self.counts(obj)[0],[280,0,224,2])
        out=prior.Recognition();self.assertEqual(self.lib.gs_test_match(obj,3,'用户甲'.encode(),C.byref(out)),0)
        self.assertEqual((out.status,out.match.index),(2,1))
        self.record.write_bytes(raw);self.record.chmod(0o600)
        self.save({'channels':{'official':{'mode':'off'}}})
        saved=json.loads(self.record.read_bytes());self.assertEqual(saved['opaque'],'fixture_private')
        self.assertEqual(json.loads(saved['lx06_ctl_v1']),json.loads(json.loads(raw)['lx06_ctl_v1']))
        self.assertLess(self.record.stat().st_size,8192)
        self.assertEqual(self.counts(self.load(self.record.read_bytes()))[0],[280,0,224,2])

    def test_explicit_policy_save_reload_normalizes_direct_and_preserves_secret_tokens(self):
        raw=b'{"opaque":"fixture_\\u0078","archived":"keep"}'
        self.record.write_bytes(raw);self.record.chmod(0o600)
        self.save({'channels':{'local':{'mode':'off','wake_dispatch':'listen'}}})
        saved=self.record.read_bytes();self.assertIn(b'"opaque":"fixture_\\u0078"',saved)
        obj=self.load(saved);s=prior.Settings();e=prior.Effective()
        self.assertEqual(self.lib.gs_test_view(obj,C.byref(s),C.byref(e)),0)
        self.assertEqual((e.official,e.local,e.dispatch),(1,0,0))
        before=saved,self.record.stat().st_ino
        self.save({'channels':{'local':{'mode':'off','wake_dispatch':'direct'}}})
        self.assertEqual((self.record.read_bytes(),self.record.stat().st_ino),before)

    def test_complete_encoded_record_8192_boundary_noop_and_overflow(self):
        policy={'channels':{'local':{'mode':'off'}}}
        raw=self.outer(policy,opaque='');data=json.loads(raw);data['opaque']='x'*(8192-len(raw))
        raw=self.encoded(data);self.assertEqual(len(raw),8192)
        self.record.write_bytes(raw);self.record.chmod(0o600);inode=self.record.stat().st_ino
        self.load(raw);self.save(policy);self.assertEqual(self.record.stat().st_ino,inode)
        self.assertEqual(self.record.read_bytes(),raw)
        self.save({'channels':{'local':{'mode':'off','connection_id':'archive'}}},rc=-1)
        self.assertEqual(self.record.read_bytes(),raw)
        data['opaque']+='x';self.load(self.encoded(data),rc=-1)

    def test_full_defaults_ctl_save_and_targeted_restore_use_original_merge(self):
        raw=b'{"opaque":"fixture_\\u0078","archived":"keep"}'
        self.record.write_bytes(raw);self.record.chmod(0o600)
        request={'version':1,'values':{'LX06-LOCAL-CHANNEL':'',
            'LX06-QISHUI-CTL':'用户乙 => play query=乙\n用户甲 => play query=甲',
            'LX06-QISHUI-CTL-WINDOW-START-MS':'6500'}}
        # The former helper cannot serialize full defaults into its 8192B
        # public buffer. This is a real old/new differential, not a mock.
        with self.header.open('rb') as f:
            self.assertNotEqual(self.lib.gs_test_legacy_ctl(f.fileno(),raw,self.encoded(
                {'version':1,'values':{'LX06-QISHUI-CTL-WINDOW-START-MS':'6500'}}),
                self.fields,len(self.fields),self.candidates,len(self.candidates)),0)
        self.save(request,operation=1)
        saved=self.record.read_bytes();self.assertIn(b'"opaque":"fixture_\\u0078"',saved)
        self.assertEqual(self.counts(self.load(saved))[0],[280,0,224,2])
        self.save({'version':1,'keys':['LX06-QISHUI-CTL']},operation=2)
        after=self.record.read_bytes();self.assertEqual(self.counts(self.load(after))[0],[280,0,224,292])
        overrides=json.loads(json.loads(after)['lx06_ctl_v1'])
        self.assertEqual(overrides,{'LX06-LOCAL-CHANNEL':'','LX06-QISHUI-CTL-WINDOW-START-MS':'6500'})
        self.save({'version':1,'keys':list(overrides)},operation=2)
        self.assertNotIn('lx06_ctl_v1',json.loads(self.record.read_bytes()))
        self.assertEqual(self.counts(self.load(self.record.read_bytes()))[0],[280,280,224,292])
        self.assertEqual(json.loads(self.record.read_bytes())['archived'],'keep')

    def test_reupload_preserves_full_raw_record_inode_and_new_defaults_are_not_saved(self):
        raw=self.outer(overrides={'LX06-LOCAL-CHANNEL':'','LX06-QISHUI-CTL':''},opaque='keep')
        self.record.write_bytes(raw);self.record.chmod(0o600);inode=self.record.stat().st_ino
        self.save({},operation=3)
        self.assertEqual((self.record.read_bytes(),self.record.stat().st_ino),(raw,inode))
        # A new legitimate generated declaration has independent entry flags.
        d=generator.qishui_declaration(official=False,local=True,ctl=True)
        self.header.write_bytes(d.header().encode());self.fields,self.candidates=self.arguments(d)
        self.save({},operation=3)
        self.assertEqual((self.record.read_bytes(),self.record.stat().st_ino),(raw,inode))
        self.assertEqual(self.counts(self.load(raw))[0],[0,0,224,0])
        self.record.unlink();self.save({},operation=3);self.assertFalse(self.record.exists())

    def test_ctl_candidate_policy_validation_refuses_inconsistent_overlay(self):
        self.record.write_bytes(self.outer(policy={'recognition':{'regex_enabled':False}}))
        self.record.chmod(0o600);before=self.record.read_bytes()
        # A malformed proposed row or unauthorized transport key is refused
        # by the original request/overlay path; no partial update is retained.
        for values in ({'LX06-QISHUI-CTL':'invalid'},{'LX06-PHONE-TOKEN':'no'},
                {'LX06-QISHUI-CTL-TIMEOUT':'unknown'},{'LX06-QISHUI-CTL':'甲 => play query={missing}'}):
            self.save({'version':1,'values':values},operation=1,rc=-1)
            self.assertEqual(self.record.read_bytes(),before)

    def test_ctl_record_overflow_preserves_unrelated_values_and_whole_defaults(self):
        raw=self.outer(opaque='x'*8000)
        self.record.write_bytes(raw);self.record.chmod(0o600)
        self.save({'version':1,'values':{'LX06-QISHUI-CTL':'甲 => play query='+('甲'*100)}},
            operation=1,rc=-1)
        self.assertEqual(self.record.read_bytes(),raw)
        self.assertEqual(self.counts(self.load(raw))[0],[280,280,224,292])

    def test_busy_original_lock_refuses_before_parse_or_owner(self):
        with (self.store/'.lock').open('a+b') as f:
            (self.store/'.lock').chmod(0o600)
            fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
            self.save({},rc=-1)
        self.assertEqual(self.lib.gs_test_stat(0),0);self.assertEqual(self.lib.gs_test_stat(1),0)
        self.assertFalse(self.record.exists())

    def test_generated_full_projection_drift_and_tail_alias_refuse_atomically(self):
        bad=list(self.declaration.fields);i=next(i for i,(k,v) in enumerate(bad) if k=='LX06-QISHUI-CTL')
        bad[i]=(bad[i][0],bad[i][1].replace('play','wrong',1))
        self.header.write_bytes(replace(self.declaration,fields=tuple(bad)).header().encode())
        self.load(rc=-1)
        self.header.write_bytes(self.declaration.header().encode())
        self.load(rc=-1,candidates=(generator._Candidate*(len(self.candidates)-1))(*self.candidates[:-1]))

    def test_malformed_whole_record_bad_policy_and_overlay_reject_without_output(self):
        for raw in (b'{"x":null}',b'{"x":"a","x":"b"}',b'[]',b'{}\0tail',
                self.outer(policy={'recognition':{'fixed_enabled':False,'regex_enabled':False}}),
                self.outer(overrides={'LX06-QISHUI-CTL':'invalid'})):
            self.load(raw,rc=-1)

    def test_no_ctl_and_independent_channel_flags_do_not_create_defaults(self):
        for ctl in (False,True):
            for official,local in ((False,False),(True,False),(False,True)):
                d=generator.qishui_declaration(ctl=ctl,official=official,local=local)
                self.header.write_bytes(d.header().encode());f,c=self.arguments(d)
                obj=self.load(fields=f,candidates=c)
                self.assertEqual(self.counts(obj)[0],[280*official,280*local,224,292*ctl])

    def test_missing_owner_and_owner_refusal_do_not_parse_or_write(self):
        self.save({},rc=-1,missing_owner=True);self.assertEqual(self.lib.gs_test_stat(0),0)
        self.lib.gs_test_config(1,0,Event());self.save({},rc=-1)
        self.assertEqual(self.lib.gs_test_stat(0),0);self.assertFalse(self.record.exists())

    def test_both_pending_versions_and_bad_envelopes_refuse_all_mutations_before_owner(self):
        records=[]
        for version in (1,2):
            out=C.create_string_buffer(8193);self.assertEqual(self.lib.gs_test_pending(version,out),0)
            records.append(self.outer(lx06_extension_intent_v1=out.value.decode(),opaque='keep'))
        records += [self.outer(lx06_extension_intent_v1='bad'),self.outer(lx06_extension_intent_v1='')]
        requests=[{}, {'version':1,'values':{'LX06-QISHUI-CTL-WINDOW-START-MS':'6500'}},
            {'version':1,'keys':['LX06-QISHUI-CTL-WINDOW-START-MS']},{}]
        for raw in records:
            for operation,request in enumerate(requests):
                self.record.write_bytes(raw);self.record.chmod(0o600)
                self.lib.gs_test_config(0,0,Event());self.save(request,rc=-1,operation=operation)
                self.assertEqual(self.record.read_bytes(),raw)
                self.assertEqual((self.lib.gs_test_stat(0),self.lib.gs_test_stat(1)),(0,0))

    def test_new_pending_responsibility_at_final_guard_is_preserved_without_commit(self):
        out=C.create_string_buffer(8193);self.assertEqual(self.lib.gs_test_pending(2,out),0)
        raw=self.outer(lx06_extension_intent_v1=out.value.decode())
        def arrive(n):
            if n==4:self.record.write_bytes(raw);self.record.chmod(0o600)
            return 0
        event=Event(arrive);self.lib.gs_test_config(0,0,event)
        self.save({},rc=-1);self.assertEqual(self.record.read_bytes(),raw)
        self.assertEqual(self.lib.gs_test_stat(0),1);self.assertFalse(list(self.store.glob('.*.new')))

    def test_effective_object_owns_strings_after_fd_and_expected_arrays_are_gone(self):
        obj=self.load()
        self.header.unlink();self.fields=None;self.candidates=None
        self.assertEqual(self.counts(obj)[0],[280,280,224,292])
        out=prior.Recognition();self.assertEqual(self.lib.gs_test_match(obj,3,'来一首晴天'.encode(),C.byref(out)),0)
        self.assertEqual(out.match.vars[0].value,'晴天'.encode())

    def test_final_owner_cancellation_preserves_record_and_releases_original_lock(self):
        raw=b'{"opaque":"keep"}';self.record.write_bytes(raw);self.record.chmod(0o600)
        event=Event(lambda n:1 if n==4 else 0);self.lib.gs_test_config(0,0,event)
        self.save({},rc=-1);self.assertEqual(self.record.read_bytes(),raw)
        self.assertFalse(list(self.store.glob('.*.new')))
        with (self.store/'.lock').open('rb') as f:fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)

    def test_final_owner_changes_header_after_parse_are_refused(self):
        def change(n):
            if n==4:
                with self.header.open('ab') as f:f.write(b'# changed after parse\n')
            return 0
        event=Event(change);self.lib.gs_test_config(0,0,event)
        self.save({},rc=-1);self.assertFalse(self.record.exists())
        self.assertEqual(self.lib.gs_test_stat(0),1)

    def test_original_temp_fsync_rename_failure_and_postrename_uncertainty(self):
        for fault,rc in ((1,-1),(3,-1),(2,1)):
            self.record.write_bytes(b'{"opaque":"keep"}');self.record.chmod(0o600)
            self.lib.gs_test_config(0,fault,Event());self.save({},rc=rc)
            if rc<0:self.assertEqual(self.record.read_bytes(),b'{"opaque":"keep"}')
            else:self.assertEqual(json.loads(self.record.read_bytes())['fixture_rec'],'{}')
            self.assertFalse(list(self.store.glob('.*.new')))

    def test_fd_read_failures_and_allocation_refusals_are_atomic(self):
        for fault in (3,4,8,101,102,103):
            self.lib.decl_test_fault(fault);self.load(rc=-2 if fault>=101 else -1)
        self.lib.decl_test_fault(0)

    def test_materializer_rejects_non_tmp_and_reused_output_and_macro_missing(self):
        with self.assertRaisesRegex(ValueError,'existing direct private TMP'):self.preparer.prepare(DRAFT)
        with self.assertRaisesRegex(ValueError,'refuse existing'):self.preparer.prepare(self.work)
        flags=[f for f in self.flags if f!='-DLX06_GENERATED_SETTINGS_FIXTURE']
        run=subprocess.run([*flags,'-c',str(self.work/'test-generated-settings.c'),'-o',str(self.work/'must-fail.o')],capture_output=True)
        self.assertNotEqual(run.returncode,0);self.assertIn(b'fixture',run.stderr)

    def test_native_full_composition_normal_and_sanitized_cycles(self):
        for binary in self.runners:
            run=subprocess.run([str(binary),str(self.header)],capture_output=True,text=True,timeout=120,
                env=dict(os.environ,ASAN_OPTIONS='detect_leaks=1:halt_on_error=1',UBSAN_OPTIONS='halt_on_error=1'))
            self.assertEqual(run.returncode,0,run.stdout+run.stderr);self.assertEqual(run.stderr,'')
            self.assertIn('40 full generated/settings/matcher cycles',run.stdout)
            self.outputs.append(dict(binary=binary.name,stdout=run.stdout))

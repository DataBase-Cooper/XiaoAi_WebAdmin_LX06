"""Original web88 writer: both directories + metadata + complete native views."""
import ctypes as C
import fcntl
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import unittest

import test_web_declaration_preflight_draft as previous
import test_web_upload_header_draft as header
import test_web_upload_declaration_draft as complete
import test_web_declaration_review_draft as declaration
import test_web_writer_draft as writers
import test_declaration_reader_draft as reader
import declaration_preflight_draft as analysis

CAT_SESSION = C.CFUNCTYPE(C.c_int, C.c_char_p, C.c_char_p, C.POINTER(C.c_int), C.c_void_p)


class Summary(C.Structure):
    _fields_ = [('scripts', C.c_size_t), ('apps', C.c_size_t), ('channels', C.c_size_t)]


class WebDeclarationCatalog(unittest.TestCase):
    HEADER_STAGE = True
    run_patch = classmethod(complete.UploadDeclaration.run_patch.__func__)
    multipart = header.UploadHeader.multipart
    wire = header.UploadHeader.wire
    receive_all = header.UploadHeader.receive_all
    values = header.UploadHeader.values
    attempt = header.UploadHeader.attempt

    def attach(self):
        self.last_client,fd=header.UploadHeader.attach(self)
        return self.last_client,fd

    def decode(self, raw, status):
        self.assertFalse(self.errors,self.errors)
        self.assertTrue(raw.startswith(b'HTTP/1.1 '+str(status).encode()+b' '),raw[:300])
        return header.UploadHeader.decode(self,raw,status)

    @classmethod
    def setUpClass(cls):
        previous.WebDeclarationPreflight.setUpClass.__func__(cls)
        spec = importlib.util.spec_from_file_location('web_catalog_extractor', writers.DRAFT/'extract-web-catalog.py')
        cls.extractor = importlib.util.module_from_spec(spec); spec.loader.exec_module(cls.extractor)
        cls.catalog_pins = cls.extractor.extract(cls.webd, cls.work/'web-catalog.generated.h')
        cls.wrapper = cls.work/'catalog-http-wrapper.c'
        text = (cls.work/'upload-declaration-wrapper.c').read_text()
        text = text.replace('#include "ctl-web-declaration-review.inc"',
            '#include "ctl-web-declaration-review.inc"\n#include "web-catalog.generated.h"\n'
            '#include "ctl-web-declaration-catalog.inc"')
        text = text.replace('#include "test-web-upload-header.c"',
            '#define __wrap_fsync wc_original_fsync\n#include "test-web-upload-header.c"\n#undef __wrap_fsync')
        cls.wrapper.write_text(text+'\n#include "test-web-declaration-catalog.c"\n')
        command = [str(cls.wrapper) if p == str(cls.work/'upload-declaration-wrapper.c') else p for p in cls.command]
        cls.command = command+['-DLX06_WEB_DECLARATION_CATALOG_FIXTURE']
        cls.runners = []
        for name, options in (
            ('catalog-http.so', ['-shared','-fPIC','-Wl,-z,defs']),
            ('catalog-runner', ['-DWEB_CATALOG_RUNNER']),
            ('catalog-sanitized', ['-DWEB_CATALOG_RUNNER','-O1','-g','-fsanitize=address,undefined',
                                   '-fno-omit-frame-pointer','-fno-pie','-no-pie'])):
            p = subprocess.run([*cls.command,*options,'-o',str(cls.work/name)],capture_output=True)
            if p.returncode: raise AssertionError(p.stderr.decode())
            if name.endswith('.so'): cls.lib = C.CDLL(str(cls.work/name))
            else: cls.runners.append(cls.work/name)
        for name, args in (
            ('uh_first_init',[]),('uh_init',[]),('uh_attach',[C.c_int,C.c_int]),('uh_receive',[]),
            ('uh_value',[C.c_int]),('uh_config',[C.c_int]*4),('uh_send_config',[C.c_int]*4),
            ('uh_preflight_config',[C.c_int]*4+[C.c_long]*2),
            ('uh_set_review',[writers.REVIEW,C.c_void_p]),('ud_budget',[C.c_size_t]),
            ('ud_busy',[]),('ud_boundary',[C.c_int]),('web_catalog_begin',[C.c_void_p]),
            ('web_catalog_visit',[C.c_void_p,CAT_SESSION,declaration.AUDIT,C.c_void_p,C.POINTER(Summary)])):
            getattr(cls.lib,name).argtypes = args
        cls.lib.uh_value.restype = C.c_long
        cls.lib.uh_first_init(); cls.addClassCleanup(cls.lib.uh_init)

    def setUp(self):
        header.UploadHeader.setUp(self)
        self.projections, self.reports, self.peer_names = [], [], []
        self.cat_summary = Summary()
        C.memset(C.byref(self.cat_summary),0x5a,C.sizeof(self.cat_summary))
        self.cat_prior = bytes(self.cat_summary)
        self.lib.wc_fault(0)

    def peer(self, name, raw=None, *, temporary=False):
        path = (self.uploads if temporary else self.persistent)/name
        path.write_bytes(self.raw if raw is None else raw);path.chmod(0o755)
        return path

    def record_for(self, name, values=None):
        path = self.hcls.store/(name+'.json')
        raw = json.dumps({'opaque':'synthetic_private','lx06_ctl_v1':json.dumps(values or {})}).encode()
        path.write_bytes(raw);path.chmod(0o600)
        return path

    def acquire(self, scope, *unused):
        self.scope = scope
        if self.lib.web_catalog_begin(scope): return -1
        def session(script, app, out, ctx):
            self.peer_names.append((script.decode(),app.decode()))
            out[0] = 2
            return 0
        def review(name,defaults,effective,metadata,app,table,ctx):
            try:
                self.projections.append(self.analysis_owner.capture(table,effective,name.decode()))
                return 0
            except BaseException as e:
                self.errors.append(e);return -1
        self.cat_callbacks = CAT_SESSION(session),declaration.AUDIT(review)
        return self.lib.web_catalog_visit(scope,*self.cat_callbacks,None,C.byref(self.cat_summary))

    def review(self, name,defaults,effective,table):
        p = self.analysis_owner.capture(table,effective,name.decode())
        report = analysis.preflight([*self.projections,p],(),self.analysis_owner,pair_budget=1)
        self.reports.append(report)
        return 0 if report['saveable'] else -1

    def send(self, **kwargs):
        try:
            return self.attempt(original=kwargs.pop('original',self.acquire),review=kwargs.pop('review',self.review),**kwargs)
        finally:
            if hasattr(self,'last_client'): self.last_client.close()

    def test_metadata_order_persistent_precedence_and_temporary_fallback(self):
        self.peer('z.sh');self.peer('z.sh',b'# LX06-LOCAL-CHANNEL: shadow\nexit 2\n',temporary=True)
        self.peer('a.sh',temporary=True);self.peer('unlisted.sh',b'# ordinary script\nexit 2\n')
        self.meta.write_text('z.sh|2\na.sh|1\nz.sh|3\n');self.meta.chmod(0o600)
        self.decode(self.send(),200)
        self.assertFalse(self.errors,self.errors)
        self.assertEqual([p.script for p in self.projections],['z.sh','a.sh','unlisted.sh'])
        self.assertEqual([len(s) for s in self.projections[0].scopes],[280,280,224,292])
        self.assertEqual((self.cat_summary.scripts,self.cat_summary.apps,self.cat_summary.channels),(3,2,1))
        self.assertEqual(self.lib.uh_header_parse_count(),4)  # target + each selected peer ONCE
        self.assertEqual(self.lib.wc_active(),0)
        self.assertEqual((self.persistent/self.name).read_bytes(),self.raw)

    def test_channel_only_complete_tail_uses_same_analyzer_without_synthetic_app(self):
        # Only channel declarations, including all 280 at each entry; no PHONE
        # session, EXIT, CTL, fake app or guessed mode is added.
        channels = b''.join(l for l in self.header.splitlines(keepends=True)
                            if l.startswith(('# 小爱通道唤醒词:'.encode(),b'# LX06-LOCAL-CHANNEL:')))
        self.peer('channels.sh',channels+b'exit 2\n')
        self.decode(self.send(),200)
        p = self.projections[0]
        self.assertEqual((p.app,p.controls),('',((),(),())))
        self.assertEqual([len(s) for s in p.scopes],[280,280,0,0])
        self.assertEqual(self.peer_names,[])
        self.assertEqual((self.cat_summary.apps,self.cat_summary.channels),(0,1))
        self.assertIn('pair_analysis_unchecked',[i['kind'] for i in self.reports[0]['issues']])
        self.assertFalse(self.reports[0]['runtime_authorized'])

    def test_cross_script_last_template_warning_uses_entire_real_catalog(self):
        self.peer('channels.sh','# 小爱通道唤醒词: 点播{query}\nexit 2\n'.encode())
        def review(name,defaults,effective,table):
            p=self.analysis_owner.capture(table,effective,name.decode())
            report=analysis.preflight([*self.projections,p],(),self.analysis_owner)
            self.reports.append(report)
            candidates=[(q.script,r,s) for q in [*self.projections,p] for r,a,s in q.scopes[0]]
            self.assertEqual(self.analysis_owner.resolve('点播晴天',candidates)[0],3)
            return 0 if report['saveable'] else -1
        self.decode(self.send(review=review),200)
        self.assertTrue(any(i['kind']=='cross_script_duplicate' and
                            any(l['row']==223 for l in i['locations']) for i in self.reports[0]['issues']))
        raw=json.dumps(self.reports[0],ensure_ascii=False)
        for private in ('channels.sh',self.name,'qishui','query','晴天'):
            self.assertNotIn(private,raw)

    def test_multi_app_peer_is_parsed_once_and_each_explicit_mode_is_consumed(self):
        self.peer('multi.sh',b'# LX06-PHONE-APPS: demo,other\n# LX06-EXIT-DEMO: bye\n'
                  b'# LX06-EXIT-OTHER: goodbye\n# LX06-LOCAL-CHANNEL: multi phrase\nexit 2\n')
        self.decode(self.send(),200)
        self.assertEqual(self.peer_names,[('multi.sh','demo'),('multi.sh','other')])
        self.assertEqual([p.app for p in self.projections],['demo','other'])
        self.assertEqual((self.cat_summary.scripts,self.cat_summary.apps,self.cat_summary.channels),(1,2,0))
        self.assertEqual(self.lib.uh_header_parse_count(),2)

    def test_current_peer_overrides_and_records_survive_upload(self):
        self.peer('peer.sh')
        record = self.record_for('peer.sh',{'LX06-LOCAL-CHANNEL':''})
        prior = record.read_bytes(),record.stat().st_ino
        self.decode(self.send(),200)
        self.assertEqual([len(s) for s in self.projections[0].scopes],[280,0,224,292])
        self.assertEqual((record.read_bytes(),record.stat().st_ino),prior)

    def test_target_disk_version_is_never_used_as_candidate(self):
        self.peer(self.name,b'# LX06-LOCAL-CHANNEL: stale disk phrase\nexit 2\n')
        self.meta.write_text(self.name+'|1\n');self.meta.chmod(0o600)
        self.decode(self.send(),200)
        self.assertEqual(self.projections,[])
        self.assertEqual(self.lib.uh_header_parse_count(),1)
        self.assertEqual((self.persistent/self.name).read_bytes(),self.raw)

    def test_peer_tail_metadata_membership_and_whole_record_changes_refuse(self):
        for mode in ('tail','replace','new','remove','record','same_record','metadata'):
            with self.subTest(mode=mode):
                self.setUp();peer=self.peer('peer.sh');record=self.record_for('peer.sh')
                self.meta.write_text('peer.sh|1\n');self.meta.chmod(0o600)
                def mutate(*args):
                    if mode=='tail': peer.write_bytes(peer.read_bytes()+b'body private tail\n')
                    elif mode=='replace':
                        other=peer.with_suffix('.new');other.write_bytes(peer.read_bytes());other.chmod(0o755);other.replace(peer)
                    elif mode=='new': self.peer('added.sh')
                    elif mode=='remove': peer.unlink()
                    elif mode=='record': record.write_bytes(record.read_bytes().replace(b'synthetic_private',b'changed_private'))
                    elif mode=='same_record':
                        other=record.with_suffix('.new');other.write_bytes(record.read_bytes());other.chmod(0o600);other.replace(record)
                    else: self.meta.write_text('peer.sh|2\n')
                    return 0
                self.decode(self.send(policy=mutate),503)
                self.assertEqual(bytes(self.summary),self.prior)
                self.assertFalse((self.persistent/self.name).exists())
                self.assertEqual(self.lib.wc_active(),0)

    def test_shadow_change_and_absent_shadow_creation_both_refuse(self):
        for present in (False,True):
            self.setUp();self.peer('peer.sh')
            if present: self.peer('peer.sh',b'# shadow\nexit 2\n',temporary=True)
            def mutate(*args): self.peer('peer.sh',b'# changed shadow\nexit 2\n',temporary=True);return 0
            self.decode(self.send(policy=mutate),503)
            self.assertFalse((self.persistent/self.name).exists())

    def test_stale_meta_unsafe_nodes_corrupt_record_and_elf_do_not_disappear(self):
        for mode in ('stale','symlink','hardlink','fifo','writable','record','elf','utf8','nulmeta'):
            self.setUp()
            if mode=='stale': self.meta.write_text('missing.sh|1\n')
            elif mode=='nulmeta': self.meta.write_bytes(b'\0hidden\n')
            else:
                peer=self.peer('peer.sh')
                if mode=='symlink': peer.unlink();peer.symlink_to('absent')
                elif mode=='hardlink': os.link(peer,self.work/'private-hardlink');self.addCleanup((self.work/'private-hardlink').unlink)
                elif mode=='fifo': peer.unlink();os.mkfifo(peer)
                elif mode=='writable': peer.chmod(0o777)
                elif mode=='record': self.record_for('peer.sh').write_bytes(b'{broken')
                elif mode=='elf': peer.write_bytes(b'\x7fELF\0synthetic')
                else: peer.write_bytes(b'# invalid \xff\nexit 2\n')
            if self.meta.exists(): self.meta.chmod(0o600)
            self.decode(self.send(),503)
            self.assertEqual(bytes(self.cat_summary),self.cat_prior)
            self.assertFalse((self.persistent/self.name).exists())
            self.assertEqual(self.lib.wc_active(),0)

    def test_aggregate_snapshot_budget_and_count_refuse_without_truncation(self):
        for mode in ('bytes','count','meta'):
            self.setUp()
            if mode=='count':
                for i in range(32): self.peer(f'peer{i}.sh',b'exit 2\n')
            elif mode=='bytes':
                for i in range(3): self.peer(f'peer{i}.sh',b'exit 2\n'+b'x'*(1024*1024-7))
            else: self.meta.write_bytes(b'x'*16383);self.meta.chmod(0o600)
            self.decode(self.send(),503)
            self.assertEqual(bytes(self.cat_summary),self.cat_prior)
            self.assertFalse((self.persistent/self.name).exists())

    def test_begin_is_scoped_single_use_and_native_lock_remains_exclusive(self):
        self.assertEqual(self.lib.web_catalog_begin(None),-1)
        def acquire(scope,*args):
            rc=self.acquire(scope,*args)
            self.assertEqual(self.lib.web_catalog_begin(scope),-1)
            with (self.hcls.store/'.lock').open('rb') as lock:
                with self.assertRaises(BlockingIOError): fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
            return rc
        self.decode(self.send(original=acquire),200)
        self.assertEqual(self.lib.web_catalog_begin(self.scope),-1)
        self.assertEqual(self.lib.wc_active(),0)

    def test_missing_session_or_peer_rejection_cannot_publish_summary(self):
        self.peer('peer.sh')
        def acquire(scope,*args):
            self.assertEqual(self.lib.web_catalog_begin(scope),0)
            self.cat_callbacks=CAT_SESSION(lambda *a:-1),declaration.AUDIT(lambda *a:0)
            return self.lib.web_catalog_visit(scope,*self.cat_callbacks,None,C.byref(self.cat_summary))
        self.decode(self.send(original=acquire),503)
        self.assertEqual(bytes(self.cat_summary),self.cat_prior)
        self.assertEqual(bytes(self.summary),self.prior)

    def test_catalog_review_reentry_refuses_without_damaging_outer_loan(self):
        self.peer('peer.sh')
        def acquire(scope,*args):
            self.assertEqual(self.lib.web_catalog_begin(scope),0)
            def audit(name,defaults,effective,metadata,app,table,ctx):
                self.assertEqual(self.lib.web_catalog_begin(scope),-1)
                self.assertEqual(self.lib.web_catalog_visit(scope,*self.cat_callbacks,None,C.byref(self.cat_summary)),-1)
                self.assertEqual(bytes(self.cat_summary),self.cat_prior)
                self.projections.append(self.analysis_owner.capture(table,effective,name.decode()))
                return 0
            self.cat_callbacks=CAT_SESSION(lambda s,a,k,c: (k.__setitem__(0,2) or 0)),declaration.AUDIT(audit)
            return self.lib.web_catalog_visit(scope,*self.cat_callbacks,None,C.byref(self.cat_summary))
        self.decode(self.send(original=acquire),200)
        self.assertEqual(self.cat_summary.apps,1)
        self.assertEqual(self.lib.wc_active(),0)

    def test_final_pre_rename_gate_detects_peer_change_and_fd_is_stable(self):
        self.peer('peer.sh')
        def review(*args):
            rc=self.review(*args);self.lib.wc_fault(1);return rc
        self.decode(self.send(review=review),503)
        self.assertFalse((self.persistent/self.name).exists())
        self.assertEqual(self.lib.wc_active(),0)
        self.setUp();self.peer('peer.sh',b'# ordinary\nexit 2\n')
        before=len(os.listdir('/proc/self/fd'))
        for _ in range(20):
            self.lib.uh_init();self.lib.ud_budget(262144)
            self.projections=[]
            self.decode(self.send(),200)
            self.assertEqual(self.lib.wc_active(),0)
        self.assertEqual(len(os.listdir('/proc/self/fd')),before)

    def test_native_ordinary_and_sanitized_catalog_cycles(self):
        path=self.work/'catalog-input.sh';path.write_bytes(self.raw)
        for binary in self.runners:
            p=subprocess.run([str(binary),str(path)],capture_output=True,
                env=dict(os.environ,ASAN_OPTIONS='detect_leaks=1:halt_on_error=1',UBSAN_OPTIONS='halt_on_error=1'))
            self.assertEqual(p.returncode,0,p.stderr.decode())
            self.assertEqual(p.stderr,b'')
            self.assertEqual(p.stdout,b'catalog rounds=20 cases=80 peer_matches=240 fd_stable=1\n')

    def test_extractor_and_new_fixture_macro_refuse_unreviewed_inputs(self):
        self.assertEqual(set(self.catalog_pins),{'appmeta_count','appmeta_get'})
        with self.assertRaisesRegex(ValueError,'private TMP'):
            self.extractor.extract(self.webd,Path('/var/tmp/catalog.h'))
        altered=self.work/'altered-webd.c';altered.write_bytes(self.webd.read_bytes()+b'\n')
        with self.assertRaisesRegex(ValueError,'source drift'):
            self.extractor.extract(altered,self.work/'bad-catalog.h')
        command=[p for p in self.command if p!='-DLX06_WEB_DECLARATION_CATALOG_FIXTURE']
        p=subprocess.run([*command[:command.index(str(self.wrapper))],'-c',str(self.wrapper),
                          '-o',str(self.work/'refused-catalog.o')],capture_output=True)
        self.assertNotEqual(p.returncode,0);self.assertIn(b'fixture-only',p.stderr)


if __name__=='__main__': unittest.main()

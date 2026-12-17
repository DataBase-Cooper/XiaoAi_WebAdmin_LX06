"""Full rev11 normalized candidate + current record in original writer scope."""
import ctypes as C
import fcntl
import json
import os
from pathlib import Path
import shutil
import subprocess
import unittest

import test_ctl_helper_draft as helper
import test_declaration_reader_draft as reader
import test_web_writer_draft as writers
import generate_rev11_draft as generator
import template_table_draft as templates

SESSION = C.CFUNCTYPE(C.c_int, C.c_char_p, C.POINTER(C.c_int), C.c_void_p)
AUDIT = C.CFUNCTYPE(C.c_int, C.c_char_p, C.c_void_p, C.c_void_p, C.c_void_p,
                   C.c_void_p, C.c_void_p, C.c_void_p)


class Summary(C.Structure):
    _fields_ = [('header', C.c_size_t), ('apps', C.c_size_t), ('counts', C.c_size_t * 4)]


class WebDeclarationReview(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        helper.CtlHelper.setUpClass()
        cls.addClassCleanup(helper.CtlHelper.tearDownClass)
        cls.hcls = helper.CtlHelper
        cls.work, cls.store = cls.hcls.work, cls.hcls.store
        reader.DeclarationReader.setUpClass()
        cls.addClassCleanup(reader.DeclarationReader.doClassCleanups)
        # A single widened cfg layout in EVERY TU, including original helper.
        for path in helper.DRAFT.iterdir():
            if path.suffix in ('.h', '.inc', '.c'):
                (cls.work / path.name).write_bytes(path.read_bytes())
        for name in ('ctl-config.h', 'ctl-config.c', 'template-matcher.h', 'template-matcher.c'):
            (cls.work / name).write_bytes((reader.DeclarationReader.work / name).read_bytes())
        cls.run_patch(helper.DRAFT / 'rev11-upload-parser.patch')
        cls.uploads, cls.persistent, cls.metadata = [cls.work / n for n in ('uploads', 'persistent', 'metadata')]
        for path, mode in ((cls.uploads, 0o700), (cls.persistent, 0o755), (cls.metadata, 0o755)):
            path.mkdir(mode=mode)
        cls.pins = writers.extractor.extract(helper.ROOT / 'kws/lx06-installer/hooks/webd/webd.c',
            cls.work / 'web-writers.generated.h', cls.uploads, cls.persistent, cls.metadata)
        cls.wrapper = cls.work / 'review-wrapper.c'
        cls.wrapper.write_text('#define main ctl_original_fixture_main\n#include "script-settings.c"\n'
            '#undef main\n#include "ctl-owner.inc"\n#include "ctl-writer.inc"\n'
            '#include "ctl-bootstrap.inc"\n#include "web-writers.generated.h"\n'
            '#include "ctl-web-writer.inc"\n#include "test-web-declaration-review.c"\n')
        cls.flags = [*cls.hcls.flags, '-DLX06_REV11_DECLARATION_FIXTURE',
                     '-DLX06_REV11_TEMPLATE_FIXTURE', '-DLX06_REV11_UPLOAD_FIXTURE',
                     '-DLX06_WEB_DECLARATION_REVIEW_FIXTURE', '-I' + str(cls.work)]
        cls.sources = [str(cls.work / n) for n in
                       ('review-wrapper.c', 'ctl-config.c', 'bridge-view.c', 'declaration-reader.c')]
        for name, options in (('review.so', ['-shared', '-fPIC', '-Wl,-z,defs']),
                              ('review-runner', ['-DWEB_DECLARATION_RUNNER']),
                              ('review-sanitized', ['-DWEB_DECLARATION_RUNNER', '-O1', '-g',
                                  '-fsanitize=address,undefined', '-fno-omit-frame-pointer', '-fno-pie', '-no-pie'])):
            p = subprocess.run([*cls.flags, *options, *cls.sources, '-Wl,--wrap=fsync',
                                '-o', str(cls.work / name)], capture_output=True)
            if p.returncode: raise AssertionError(p.stderr.decode())
        lib = cls.lib = C.CDLL(str(cls.work / 'review.so'))
        lib.web_writer_run.argtypes = [C.c_int, C.c_char_p, C.c_void_p, C.c_size_t,
                                       writers.REVIEW, C.c_void_p, writers.GATE, C.c_void_p, C.POINTER(C.c_int)]
        lib.web_writer_review_declaration.argtypes = [C.c_void_p, SESSION, AUDIT, C.c_void_p, C.POINTER(Summary)]
        lib.cfg_value.argtypes, lib.cfg_value.restype = [C.c_void_p, C.c_char_p], C.c_char_p
        lib.wd_count.argtypes, lib.wd_count.restype = [C.c_void_p, C.c_int], C.c_size_t
        lib.wd_owned.argtypes = [C.c_void_p, C.c_void_p]
        lib.decl_match.argtypes = [C.c_void_p, C.c_int, C.c_char_p, C.c_char_p, C.POINTER(reader.Result)]
        lib.decl_ctl_row.argtypes, lib.decl_ctl_row.restype = [C.c_void_p, C.c_size_t], C.c_char_p
        lib.decl_candidate.argtypes = [C.c_void_p, C.c_int, C.c_size_t, C.c_char_p, C.POINTER(reader.Candidate)]
        lib.lx06_template_match.argtypes = [C.c_char_p, C.POINTER(reader.Candidate), C.c_int, C.POINTER(reader.Result)]
        cls.header = generator.qishui_declaration(ctl=True).header().encode()
        cls.raw = cls.header + b'exit 2\n'
        cls.script_path = cls.work / 'complete.sh'
        cls.script_path.write_bytes(cls.raw)

    run_patch = classmethod(reader.DeclarationReader.run_patch.__func__)

    def setUp(self):
        for path, mode in ((self.uploads, 0o700), (self.persistent, 0o755),
                           (self.metadata, 0o755), (self.store, 0o700)):
            if path.exists(): shutil.rmtree(path)  # class-owned private TMP only
            path.mkdir(mode=mode)
        self.lib.wd_fault(0)
        self.lib.web_test_fault(0)
        self.name = b'review.sh'
        self.saved = self.persistent / self.name.decode()
        self.record = self.store / (self.name.decode() + '.json')
        self.seen, self.errors, self.sessions = [], [], []
        self.summary = Summary()
        C.memset(C.byref(self.summary), 0x5a, C.sizeof(self.summary))
        self.prior = bytes(self.summary)

    def record_values(self, values):
        raw = json.dumps({'opaque': 'synthetic_private', 'retired': 'keep',
                         helper.RESERVED: json.dumps(values, ensure_ascii=False)}, ensure_ascii=False).encode()
        self.record.write_bytes(raw)
        self.record.chmod(0o600)
        return raw, self.record.stat().st_ino

    def attempt(self, raw=None, *, session=None, audit=None, gate=None, operation=1):
        def kind(app, result, ctx):
            try:
                self.sessions.append(app)
                result[0] = 2
                return session(app, result) if session else 0
            except BaseException as e:
                self.errors.append(e)
                return -1
        def check(name, defaults, effective, metadata, app, table, ctx):
            try:
                self.seen.append([self.lib.wd_count(table, s) for s in range(4)])
                self.assertTrue(self.lib.wd_owned(table, effective))
                with (self.store / '.lock').open('rb') as lock:
                    with self.assertRaises(BlockingIOError): fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
                return audit(defaults, effective, table) if audit else 0
            except BaseException as e:
                self.errors.append(e)
                return -1
        self.session_cb, self.audit_cb = SESSION(kind), AUDIT(check)
        def owner(scope, op, name, content, length, ctx):
            self.scope = scope
            return self.lib.web_writer_review_declaration(scope, self.session_cb, self.audit_cb,
                                                          None, C.byref(self.summary))
        raw = self.raw if raw is None else raw
        result = C.c_int(777)
        rc = self.lib.web_writer_run(operation, self.name, raw, len(raw), writers.REVIEW(owner),
                                    None, writers.GATE(lambda ctx: bool(gate())) if gate else writers.GATE(),
                                    None, C.byref(result))
        if self.errors: raise self.errors[0]
        self.assertEqual(self.lib.wd_busy(), 0)
        self.assertEqual(self.lib.web_test_lock_errors(), 0)
        self.assertFalse((self.metadata / '.deploy.lock').exists())
        return rc, result.value

    def rejected(self, result):
        self.assertEqual(result, (0, -1))
        self.assertEqual(bytes(self.summary), self.prior)
        self.assertFalse(self.saved.exists())
        self.assertFalse(list(self.uploads.iterdir()))

    def test_full_revision11_object_reaches_real_writer_and_preserves_record(self):
        raw, inode = self.record_values({})
        self.assertEqual(self.attempt(raw=self.raw.replace(b'\n', b'\r\n')), (0, 0))
        self.assertEqual(self.seen, [[280, 280, 224, 292]])
        self.assertEqual(self.sessions, [b'qishui'])
        self.assertEqual((self.summary.header, self.summary.apps, list(self.summary.counts)),
                         (len(self.header), 1, [280, 280, 224, 292]))
        self.assertEqual(self.saved.read_bytes(), self.raw)
        self.assertEqual((self.record.read_bytes(), self.record.stat().st_ino), (raw, inode))

    def test_current_overrides_replace_only_effective_defaults_and_keep_order(self):
        row = '用户后行 => control mode=2\n用户前行 => control mode=1'
        raw, inode = self.record_values({'LX06-QISHUI-CTL': row, 'LX06-LOCAL-CHANNEL': ''})
        def audit(defaults, effective, bank):
            self.assertEqual(self.lib.cfg_value(defaults, b'LX06-LOCAL-CHANNEL'),
                             dict(generator.qishui_declaration(ctl=True).fields)['LX06-LOCAL-CHANNEL'].encode())
            self.assertEqual(self.lib.cfg_value(effective, b'LX06-LOCAL-CHANNEL'), b'')
            self.assertEqual([self.lib.decl_ctl_row(bank, i).decode() for i in range(2)], row.splitlines())
            return 0
        self.assertEqual(self.attempt(audit=audit), (0, 0))
        self.assertEqual(self.seen, [[280, 0, 224, 2]])
        self.assertEqual((self.record.read_bytes(), self.record.stat().st_ino), (raw, inode))

    def test_complete_last_template_and_original_action_are_reviewable(self):
        def audit(defaults, effective, bank):
            for source in templates.qishui().templates:
                text = source.phrases[0].replace('{artist}', '周杰伦').replace('{song}', '晴天').replace('{query}', '晴天')
                for scope in range(4):
                    r = reader.Result()
                    self.assertEqual(self.lib.decl_match(bank, scope, self.name, text.encode(), C.byref(r)), 0)
                    self.assertEqual(r.kind, 2)
                    if scope == 3:
                        self.assertIsNotNone(self.lib.decl_ctl_row(bank, r.index))
            return 0
        self.assertEqual(self.attempt(audit=audit), (0, 0))

    def test_explicit_session_owner_required_and_invalid_or_unset_kind_refuses(self):
        for value in (-1, 3, 99):
            self.rejected(self.attempt(session=lambda app, kind: kind.__setitem__(0, value) or 0))
        self.rejected(self.attempt(session=lambda app, kind: -1))
        self.assertEqual(self.seen, [])

    def test_owner_rejection_does_not_replace_existing_script_or_settings(self):
        old = b'old candidate'
        self.saved.write_bytes(old)
        raw, inode = self.record_values({})
        self.assertEqual(self.attempt(audit=lambda *args: -1), (0, -1))
        self.assertEqual(self.saved.read_bytes(), old)
        self.assertEqual((self.record.read_bytes(), self.record.stat().st_ino), (raw, inode))
        self.assertEqual(bytes(self.summary), self.prior)

    def test_actual_shared_matcher_conflict_at_end_of_complete_domain_refuses(self):
        def audit(defaults, effective, bank):
            count = self.lib.wd_count(bank, 0)
            candidates = (reader.Candidate * (count+1))()
            for i in range(count):
                self.assertEqual(self.lib.decl_candidate(bank, 0, i, self.name, C.byref(candidates[i])), 0)
            # A second script shares the LAST variable template; all 280
            # original candidates go to the original matcher in ONE call.
            self.assertEqual(self.lib.decl_candidate(bank, 0, 223, b'other.sh', C.byref(candidates[count])), 0)
            result = reader.Result()
            self.assertEqual(self.lib.lx06_template_match('点播晴天'.encode(), candidates, count+1,
                                                         C.byref(result)), 0)
            self.assertEqual(result.kind, 3)
            return -1
        self.rejected(self.attempt(audit=audit))

    def test_session_specific_exit_and_hangup_and_no_apps_are_not_inferred(self):
        self.rejected(self.attempt(session=lambda app, kind: kind.__setitem__(0, 1) or 0))
        # Command session requires EXIT even when audio says mic=0.
        raw = self.raw.replace(b'# LX06-EXIT-QISHUI:', b'# ignored-exit:')
        self.rejected(self.attempt(raw=raw))
        self.assertEqual(self.seen, [])
        self.rejected(self.attempt(raw=b'#!/bin/sh\nexit 2\n'))

    def test_dormant_app_overrides_are_retained_without_enabling_an_app(self):
        raw, inode = self.record_values({'LX06-NAVIGATION-CTL': '返回 => back', 'LX06-QISHUI-CTL': ''})
        self.assertEqual(self.attempt(), (0, 0))
        self.assertEqual(self.sessions, [b'qishui'])
        self.assertEqual(self.seen, [[280,280,224,0]])
        self.assertEqual((self.record.read_bytes(), self.record.stat().st_ino), (raw, inode))

    def test_cancel_from_session_and_review_never_crosses_next_stage(self):
        cancelled = []
        self.rejected(self.attempt(session=lambda *args: cancelled.append(1) or 0,
                                   gate=lambda: cancelled))
        self.assertEqual(self.seen, [])
        cancelled.clear()
        self.rejected(self.attempt(audit=lambda *args: cancelled.append(1) or 0,
                                   gate=lambda: cancelled))
        self.assertEqual(len(self.seen), 1)

    def test_reentrancy_and_wrong_scope_are_rejected_without_retiring_outer(self):
        def audit(*args):
            for scope in (self.scope, None):
                self.assertEqual(self.lib.web_writer_review_declaration(scope, self.session_cb,
                    self.audit_cb, None, C.byref(self.summary)), -1)
            self.assertEqual(bytes(self.summary), self.prior)
            return 0
        self.assertEqual(self.attempt(audit=audit), (0, 0))
        self.assertEqual(len(self.seen), 1)
        self.assertEqual(self.lib.web_writer_review_declaration(self.scope, self.session_cb,
            self.audit_cb, None, C.byref(self.summary)), -1)

    def test_malformed_oversize_truncated_and_elf_declarations_refuse(self):
        for raw in (self.header[:-1], self.header+b'#'+b'x'*65536, b'\177ELF'+self.raw,
                    b'# \xff\n'+self.raw, self.raw.replace(b'2.0', b'9.0', 1)):
            self.rejected(self.attempt(raw=raw))
        self.assertEqual(self.seen, [])

    def test_body_is_opaque_and_cannot_change_declaration(self):
        raw = self.raw+b'\0\xff'+b'x'*100000+b'\n# LX06-QISHUI-CTL: bad\n'
        self.assertEqual(self.attempt(raw=raw), (0, 0))
        self.assertEqual(self.seen, [[280, 280, 224, 292]])
        self.assertEqual(self.saved.read_bytes(), raw)

    def test_two_apps_reviewed_in_declared_order_and_last_refusal_is_atomic(self):
        raw = (self.header.replace(b'APPS: qishui', b'APPS: qishui,navigation') +
               '# LX06-NAVIGATION-CTL: 返回 => back\n# LX06-EXIT-NAVIGATION: 退出导航\n'.encode() + b'exit 2\n')
        self.rejected(self.attempt(raw=raw, session=lambda app, kind: -1 if app==b'navigation' else 0))
        self.assertEqual(self.sessions, [b'qishui', b'navigation'])
        self.assertEqual(self.seen, [[280,280,224,292]])
        self.sessions.clear(); self.seen.clear()
        self.assertEqual(self.attempt(raw=raw), (0, 0))
        self.assertEqual(self.sessions, [b'qishui', b'navigation'])
        self.assertEqual(self.seen, [[280,280,224,292], [280,280,0,1]])
        self.assertEqual(self.summary.apps, 2)

    def test_bad_or_changed_current_record_refuses_and_no_override_is_lost(self):
        self.record.write_bytes(b'{"lx06_ctl_v1":"bad"}')
        self.record.chmod(0o600)
        self.rejected(self.attempt())
        self.assertEqual(self.seen, [])
        self.record_values({})
        def audit(*args):
            self.record_values({'LX06-LOCAL-CHANNEL': ''})
            return 0
        self.rejected(self.attempt(audit=audit))
        self.assertEqual(json.loads(json.loads(self.record.read_bytes())[helper.RESERVED]), {'LX06-LOCAL-CHANNEL': ''})

    def test_original_record_budget_and_untrusted_record_refuse_atomically(self):
        raw = b'{"opaque":"'+b'x'*8180+b'"}'  # 8193 bytes including original record fields
        self.assertEqual(len(raw), 8193)
        self.record.write_bytes(raw)
        self.record.chmod(0o600)
        self.rejected(self.attempt())
        self.assertEqual(self.record.read_bytes(), raw)
        self.record.unlink()
        other = self.work / 'untrusted-record.json'
        other.write_bytes(b'{}')
        self.record.symlink_to(other)
        self.rejected(self.attempt())
        self.assertTrue(self.record.is_symlink())
        self.assertEqual(other.read_bytes(), b'{}')

    def test_full_default_restore_follows_current_record_and_not_cached_table(self):
        self.record_values({'LX06-QISHUI-CTL': '', 'LX06-LOCAL-CHANNEL': ''})
        self.assertEqual(self.attempt(), (0, 0))
        self.assertEqual(self.seen[-1], [280,0,224,0])
        # Restoration itself remains the existing helper owner's transaction;
        # this fixture supplies its completed record, never writes it in review.
        raw, inode = self.record_values({})
        self.assertEqual(self.attempt(), (0, 0))
        self.assertEqual(self.seen[-1], [280,280,224,292])
        self.assertEqual((self.record.read_bytes(), self.record.stat().st_ino), (raw, inode))

    def test_successful_review_summary_is_not_a_managed_save_receipt(self):
        def audit(*args):
            # Inject original temp-file fsync failure AFTER successful review.
            self.lib.web_test_fault(1)
            return 0
        self.assertEqual(self.attempt(audit=audit), (0, -1))
        self.assertEqual((self.summary.apps, list(self.summary.counts)), (1, [280,280,224,292]))
        self.assertFalse(self.saved.exists())
        self.assertFalse(list(self.uploads.iterdir()))

    def test_allocation_failure_outside_scope_and_managed_remove_refuse(self):
        self.lib.wd_fault(1)
        self.rejected(self.attempt())
        self.lib.wd_fault(0)
        self.assertEqual(self.seen, [])
        self.rejected(self.attempt(operation=2))

    def test_native_ordinary_and_sanitized_matrix(self):
        for binary in ('review-runner', 'review-sanitized'):
            env = dict(os.environ, ASAN_OPTIONS='detect_leaks=1:halt_on_error=1', UBSAN_OPTIONS='halt_on_error=1')
            p = subprocess.run([str(self.work / binary), str(self.script_path)], capture_output=True, env=env)
            self.assertEqual(p.returncode, 0, p.stderr.decode())
            self.assertEqual(p.stderr, b'')
            self.assertEqual(p.stdout, b'review rounds=20 cases=80 full_matches=240 fd_stable=1\n')

    def test_each_fixture_gate_is_required(self):
        for macro in ('LX06_SETTINGS_DRAFT_FIXTURE', 'LX06_REV11_DECLARATION_FIXTURE',
                      'LX06_REV11_TEMPLATE_FIXTURE', 'LX06_REV11_UPLOAD_FIXTURE',
                      'LX06_WEB_DECLARATION_REVIEW_FIXTURE'):
            flags = [f for f in self.flags if not f.startswith('-D'+macro)]
            p = subprocess.run([*flags, '-c', str(self.wrapper), '-o', str(self.work / 'refused.o')], capture_output=True)
            self.assertNotEqual(p.returncode, 0, macro)
            self.assertIn(b'fixture-only', p.stderr)


if __name__ == '__main__':
    unittest.main()

"""Original HTTP locked review consumes complete native analysis projections."""
import ctypes as C
import json
import subprocess
import unittest

import test_web_upload_header_draft as header
import test_web_upload_declaration_draft as complete
import test_declaration_reader_draft as reader
import declaration_preflight_draft as analysis


class WebDeclarationPreflight(unittest.TestCase):
    HEADER_STAGE=True
    run_patch=classmethod(complete.UploadDeclaration.run_patch.__func__)
    multipart=header.UploadHeader.multipart
    wire=header.UploadHeader.wire
    attach=header.UploadHeader.attach
    receive_all=header.UploadHeader.receive_all
    values=header.UploadHeader.values
    decode=header.UploadHeader.decode
    attempt=header.UploadHeader.attempt

    @classmethod
    def setUpClass(cls):
        # The consumer library and HTTP fixture use identical widened cfg/table
        # source bytes and ABI. The original review callback loans them here.
        header.UploadHeader.setUpClass.__func__(cls)
        wake=reader.ROOT/'kws/lx06-installer/hooks/wakeword'
        cmd=['gcc','-std=c11','-O2','-Wall','-Wextra','-Werror','-Wno-unused-function',
             '-DLX06_SETTINGS_DRAFT_FIXTURE','-DLX06_REV11_DECLARATION_FIXTURE',
             '-DLX06_REV11_UPLOAD_FIXTURE',
             '-DLX06_REV11_TEMPLATE_FIXTURE','-DLX06_REV11_ANALYSIS_FIXTURE',
             '-DLX06_PREFLIGHT_DRAFT_FIXTURE','-I'+str(cls.work),'-I'+str(wake),
             str(cls.work/'declaration-analysis.c'),str(cls.work/'ctl-config.c'),
             str(wake/'wake_pinyin.c'),'-shared','-fPIC','-Wl,-z,defs',
             '-o',str(cls.work/'locked-analysis.so')]
        p=subprocess.run(cmd,capture_output=True)
        if p.returncode: raise AssertionError(p.stderr.decode())
        cls.analysis_owner=analysis.NativeProjectionOwner(cls.work/'locked-analysis.so')

    def setUp(self):
        header.UploadHeader.setUp(self)
        self.reports=[]

    def review(self, name, defaults, effective, table):
        p=self.analysis_owner.capture(table,effective,name.decode())
        report=analysis.preflight([p],(),self.analysis_owner)
        self.reports.append((p,report))
        return 0 if report['saveable'] else -1

    def test_complete_original_http_chain_analyzes_all_native_candidates_once(self):
        self.decode(self.attempt(review=self.review),200)
        p,report=self.reports[0]
        self.assertEqual([len(s) for s in p.scopes],[280,280,224,292])
        self.assertEqual(self.lib.uh_header_parse_count(),1)
        self.assertEqual(self.stages,['original','official','policy','session','declaration'])
        self.assertTrue(report['saveable'])
        self.assertFalse(report['runtime_authorized'])
        self.assertEqual((self.persistent/self.name).read_bytes(),self.raw)
        self.assertEqual(list(self.summary.counts),[280,280,224,292])

    def test_current_record_empty_override_is_the_actual_analysis_source(self):
        raw=json.dumps({'opaque':'synthetic_private','lx06_ctl_v1':json.dumps({'LX06-LOCAL-CHANNEL':''})}).encode()
        self.record.write_bytes(raw);self.record.chmod(0o600);inode=self.record.stat().st_ino
        self.decode(self.attempt(review=self.review),200)
        self.assertEqual([len(s) for s in self.reports[0][0].scopes],[280,0,224,292])
        self.assertEqual((self.record.read_bytes(),self.record.stat().st_ino),(raw,inode))

    def test_native_last_template_exit_collision_refuses_without_publishing_summary(self):
        raw=json.dumps({'opaque':'synthetic_private','lx06_ctl_v1':json.dumps({'LX06-EXIT-QISHUI':'点播{query}'})}).encode()
        self.record.write_bytes(raw);self.record.chmod(0o600);inode=self.record.stat().st_ino
        old=self.persistent/self.name;old.write_bytes(b'prior script')
        self.decode(self.attempt(review=self.review),503)
        report=self.reports[0][1]
        duplicate=[i for i in report['issues'] if i['kind']=='duplicate_phrase']
        self.assertTrue(any(any(l['field']=='exit' for l in i['locations']) for i in duplicate))
        self.assertFalse(report['saveable'])
        self.assertEqual(bytes(self.summary),self.prior)
        self.assertEqual(old.read_bytes(),b'prior script')
        self.assertEqual((self.record.read_bytes(),self.record.stat().st_ino),(raw,inode))

    def test_original_gate_rechecks_after_full_analysis_cancel(self):
        def cancel(*args):
            rc=self.review(*args)
            self.lib.ud_boundary(1)
            return rc
        self.decode(self.attempt(review=cancel),503)
        self.assertEqual(len(self.reports),1)
        self.assertEqual(bytes(self.summary),self.prior)
        self.assertFalse((self.persistent/self.name).exists())

    def test_cross_script_warning_uses_complete_tail_and_preserves_original_policy(self):
        def review(name,defaults,effective,table):
            p=self.analysis_owner.capture(table,effective,name.decode())
            # Copy the last native variable template, keeping a separate script
            # scope. No reparse, guessed natural language or caps acceptance.
            from dataclasses import replace
            q=replace(p,script='other-private',scopes=((p.scopes[0][223],),(),(),()),controls=((),(),()))
            report=analysis.preflight([p,q],(),self.analysis_owner)
            self.reports.append((p,report))
            return 0 if report['saveable'] else -1
        self.decode(self.attempt(review=review),200)
        report=self.reports[0][1]
        self.assertTrue(any(i['kind']=='cross_script_duplicate' and
                            any(l['row']==223 for l in i['locations']) for i in report['issues']))
        raw=json.dumps(report,ensure_ascii=False)
        self.assertNotIn('other-private',raw)
        self.assertFalse(report['runtime_authorized'])


if __name__=='__main__': unittest.main()

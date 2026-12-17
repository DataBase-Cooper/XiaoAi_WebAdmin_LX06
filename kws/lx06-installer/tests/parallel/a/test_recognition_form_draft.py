"""Test-only UI host -> original recognition record/C validator/locked store.

No product codec/route. Python dictionaries below stage fixture edits; all
semantic checks and persistence use the existing native owner. The fixture's
revision check precedes rr_save, NOT a production lock-bound CAS guarantee.
"""
from copy import deepcopy
import ctypes as C
import hashlib
import json
from pathlib import Path
import selectors
import shutil
import subprocess
import time
import unittest

import test_recognition_record_draft as original


class FixtureHost:
    def __init__(self, case):
        self.case = case
        self.checks = self.writes = self.commits = 0

    def raw(self):
        return self.case.record.read_bytes() if self.case.record.exists() else b'{}'

    def revision(self):
        # Same test script/record; real deployment/global/binding dependencies
        # still require the production retained owner/session scope.
        return hashlib.sha256(self.case.header + b'\0' + self.raw()).hexdigest()

    def load(self):
        raw = self.raw()
        out = C.c_void_p()
        if self.case.lib.rr_load(self.case.defaults, raw, C.byref(out)):
            raise ValueError('fixture_load')
        try:
            settings, e = self.case.view(out)
            policy = json.loads(json.loads(raw).get('fixture_rec', '{}'))
            names = ('off', 'regex', 'model')
            public = dict(fixed_enabled=bool(settings.fixed), regex_enabled=bool(settings.regex),
                          model_enabled=bool(settings.model))
            for channel in ('official', 'local'):
                cfg = getattr(settings, channel)
                stored = policy.get('channels', {}).get(channel, {})
                public[channel] = dict(mode=names[cfg.mode],
                    connection_id=stored.get('connection_id', ''),
                    prompt_override=stored.get('prompt_override', ''))
            return dict(fixture_only=True, runtime_authorized=False, revision=self.revision(),
                        settings=public, effective=dict(local=names[e.local], official=names[e.official],
                            dispatch=('direct', 'listen')[e.dispatch]))
        finally:
            self.case.lib.rr_close(out)

    def proposed(self, request):
        if request['revision'] != self.revision():
            raise ValueError('fixture_stale')
        policy = json.loads(json.loads(self.raw()).get('fixture_rec', '{}'))
        loaded = self.load()
        for key, value in request['changes'].items():
            if key in ('fixed_enabled', 'regex_enabled'):
                policy.setdefault('recognition', {})[key] = value
            elif key == 'model_enabled':
                policy.setdefault('model_understanding', {})['enabled'] = value
            else:
                channel, field = key.split('.')
                if channel not in ('official', 'local') or field not in ('mode', 'connection_id', 'prompt_override'):
                    raise ValueError('fixture_field')
                target = policy.setdefault('channels', {}).setdefault(channel, {})
                target.setdefault('mode', loaded['settings'][channel]['mode'])
                target[field] = value
        return self.case.encoded(policy)

    def review(self, request):
        self.checks += 1
        revision = request['revision']
        try:
            policy = self.proposed(request)
            out = C.create_string_buffer(8193)
            rc = self.case.lib.rr_merge(self.case.defaults, self.raw(), policy, out)
            if rc:
                raise ValueError('fixture_invalid')
            record = C.c_void_p()
            if self.case.lib.rr_load(self.case.defaults, out.value, C.byref(record)):
                raise ValueError('fixture_invalid')
            try:
                _, e = self.case.view(record)
                names = ('off', 'regex', 'model')
                effect = dict(local=names[e.local], official=names[e.official], dispatch=('direct','listen')[e.dispatch])
            finally:
                self.case.lib.rr_close(record)
            return dict(fixture_only=True, runtime_authorized=False, revision=revision,
                        saveable=True, effective=effect)
        except ValueError:
            return dict(fixture_only=True, runtime_authorized=False, revision=revision, saveable=False)

    def write(self, request):
        self.writes += 1
        # Re-review instead of treating the browser's old report as authority.
        if not self.review(request)['saveable']:
            return dict(fixture_only=True, rc=-3)
        policy = self.proposed(request)
        rc = self.case.lib.rr_save(self.case.defaults, policy, 0)
        result = dict(fixture_only=True, rc=rc)
        if rc == 0:
            self.commits += 1
            result['view'] = self.load()
        return result

    def call(self, kind, payload=None):
        if kind == 'load':
            return self.load()
        if kind == 'review':
            return self.review(payload)
        if kind == 'write':
            return self.write(payload)
        raise ValueError('fixture_method')


class RecognitionForm(unittest.TestCase):
    cfg = original.RecognitionRecord.cfg
    read = original.RecognitionRecord.read
    build = original.RecognitionRecord.__dict__['build']
    run_patch = original.RecognitionRecord.__dict__['run_patch']
    view = original.RecognitionRecord.view
    encoded = staticmethod(original.RecognitionRecord.encoded)

    @classmethod
    def setUpClass(cls):
        original.RecognitionRecord.setUpClass.__func__(cls)

    def setUp(self):
        original.RecognitionRecord.setUp(self)
        self.host = FixtureHost(self)
        # Synthetic examples only, not actual account/device values.
        self.initial = {'opaque':'fixture_private', 'lx06_ctl_v1':self.encoded({
            'LX06-DEMO-CTL':'User fixture => pause'}).decode(),
            'fixture_rec':self.encoded({'model_understanding':{
                'connections':[{'fixture':'hidden'}], 'intent_connections':[], 'extract_connections':[]},
                'channels':{'local':{'mode':'regex','wake_dispatch':'direct',
                    'connection_id':'archived-local','prompt_override':'Archived local prompt'},
                    'official':{'mode':'regex','connection_id':'archived-official','prompt_override':'Archived official prompt'}}}).decode()}
        self.record.write_bytes(self.encoded(self.initial))
        self.record.chmod(0o600)

    def request(self, **changes):
        return dict(revision=self.host.revision(), changes=changes)

    def test_load_readonly_legacy_dispatch_is_effective_listen(self):
        before = self.record.read_bytes()
        v = self.host.load()
        self.assertEqual(v['effective']['dispatch'], 'listen')
        self.assertEqual(self.record.read_bytes(), before)
        self.assertNotIn('hidden', json.dumps(v))
        self.assertNotIn('opaque', json.dumps(v))
        self.assertEqual((self.host.checks,self.host.writes), (0,0))

    def test_off_preview_then_save_normalizes_and_preserves_unrelated_values(self):
        before = self.record.read_bytes()
        req = self.request(**{'local.mode':'off'})
        review = self.host.review(req)
        self.assertEqual(review['effective'], dict(local='off',official='regex',dispatch='direct'))
        self.assertEqual(self.record.read_bytes(), before)
        receipt = self.host.write(req)
        self.assertEqual(receipt['rc'], 0)
        result = json.loads(self.record.read_bytes())
        for key in ('opaque','lx06_ctl_v1'):
            self.assertEqual(result[key],self.initial[key])
        old = json.loads(self.initial['fixture_rec']); new = json.loads(result['fixture_rec'])
        self.assertEqual(new['channels']['local'],dict(old['channels']['local'],mode='off',wake_dispatch='direct'))
        self.assertEqual(new['channels']['official'],old['channels']['official'])
        self.assertEqual(new['model_understanding'],old['model_understanding'])

    def test_independent_model_connections_and_empty_override_inherits(self):
        req = self.request(model_enabled=True, **{'local.mode':'model','local.connection_id':'example',
            'local.prompt_override':'','official.mode':'off'})
        self.assertEqual(self.host.write(req)['rc'],0)
        v = self.host.load()
        self.assertEqual(v['effective'],dict(local='model',official='off',dispatch='listen'))
        policy = json.loads(json.loads(self.record.read_bytes())['fixture_rec'])
        self.assertEqual(policy['channels']['official']['connection_id'],'archived-official')
        self.assertEqual(v['settings']['local']['prompt_override'],'')

    def test_native_half_model_and_disabled_model_reject_without_writing(self):
        for changes in [dict(model_enabled=True, **{'local.mode':'model','local.connection_id':'','local.prompt_override':'Half'}),
                        {'local.mode':'model','local.connection_id':'example'},
                        dict(model_enabled=True, **{'local.mode':'model','local.connection_id':'unknown'})]:
            before = self.record.read_bytes(); req = self.request(**changes)
            self.assertFalse(self.host.review(req)['saveable']);self.assertEqual(self.host.write(req)['rc'],-3)
            self.assertEqual(self.record.read_bytes(),before)

    def test_native_global_combinations_not_reimplemented_in_ui(self):
        for mask in range(8):
            req = self.request(fixed_enabled=bool(mask&1),regex_enabled=bool(mask&2),model_enabled=bool(mask&4))
            # Both entry tables contain fixed/regex words, but the saved CTL
            # override contains only a fixed word. Regex-only cannot run that
            # CTL; adding the available model path makes it valid. Only-model
            # still conflicts with these still-regex entry modes.
            expected = mask in (1,3,5,6,7)
            self.assertEqual(self.host.review(req)['saveable'],expected,mask)

    def test_only_model_is_valid_with_both_entry_models_explicitly_configured(self):
        req = self.request(fixed_enabled=False,regex_enabled=False,model_enabled=True,
            **{'official.mode':'model','official.connection_id':'example',
               'local.mode':'model','local.connection_id':'example'})
        self.assertEqual(self.host.write(req)['rc'],0)
        self.assertEqual(self.host.load()['effective'],dict(local='model',official='model',dispatch='listen'))

    def test_empty_model_pair_derives_direct_and_does_not_clear_official_or_ctl(self):
        req = self.request(model_enabled=True, **{'local.mode':'model','local.connection_id':'',
                                                 'local.prompt_override':''})
        self.assertEqual(self.host.review(req)['effective'],dict(local='off',official='regex',dispatch='direct'))
        self.assertEqual(self.host.write(req)['rc'],0)
        stored = json.loads(self.record.read_bytes())
        self.assertEqual(stored['lx06_ctl_v1'],self.initial['lx06_ctl_v1'])
        self.assertEqual(self.host.load()['settings']['official']['mode'],'regex')

    def test_empty_legacy_local_table_native_preview_is_direct_without_writing(self):
        stored = deepcopy(self.initial)
        stored['lx06_ctl_v1'] = self.encoded({'LX06-LOCAL-CHANNEL':''}).decode()
        self.record.write_bytes(self.encoded(stored));before = self.record.read_bytes()
        self.assertEqual(self.host.load()['effective'],dict(local='off',official='regex',dispatch='direct'))
        self.assertTrue(self.host.review(self.request())['saveable'])
        self.assertEqual(self.record.read_bytes(),before)

    def test_form_read_review_save_never_runs_matcher_or_business(self):
        self.host.load();req = self.request(**{'local.mode':'off','official.mode':'off'})
        self.assertTrue(self.host.review(req)['saveable']);self.assertEqual(self.host.write(req)['rc'],0)
        self.assertEqual(self.lib.rec_test_calls(),0)

    def test_native_global_all_off_keeps_the_original_record(self):
        before = self.record.read_bytes()
        req = self.request(fixed_enabled=False,regex_enabled=False,model_enabled=False)
        self.assertFalse(self.host.review(req)['saveable']);self.assertEqual(self.host.write(req)['rc'],-3)
        self.assertEqual(self.record.read_bytes(),before)

    def test_model_owner_availability_rechecked_after_successful_preview(self):
        req = self.request(model_enabled=True, **{'local.mode':'model','local.connection_id':'example'})
        self.assertTrue(self.host.review(req)['saveable']);before = self.record.read_bytes()
        self.lib.rr_config(0,0,0)
        self.assertEqual(self.host.write(req)['rc'],-3)
        self.assertEqual(self.record.read_bytes(),before)

    def test_fixture_source_revision_change_rejects_stale_edit(self):
        req = self.request(**{'local.mode':'off'});self.assertTrue(self.host.review(req)['saveable'])
        self.record.write_bytes(self.encoded(dict(self.initial,opaque='new fixture')))
        before = self.record.read_bytes()
        self.assertEqual(self.host.write(req)['rc'],-3);self.assertEqual(self.record.read_bytes(),before)

    def test_original_record_budget_applies_to_prompt_and_preserves_record(self):
        before = self.record.read_bytes()
        req = self.request(**{'local.prompt_override':'x'*8193})
        self.assertFalse(self.host.review(req)['saveable']);self.assertEqual(self.host.write(req)['rc'],-3)
        self.assertEqual(self.record.read_bytes(),before)

    def test_real_node_controller_native_save_and_reload(self):
        node = shutil.which('node') or shutil.which('node.exe')
        self.assertIsNotNone(node,'Node is required')
        driver = Path(__file__).with_name('recognition_form_integration.cjs')
        if node.endswith('.exe'):
            driver_name = subprocess.check_output(['wslpath','-w',str(driver)],text=True).strip()
        else:
            driver_name = str(driver)
        process = subprocess.Popen([node,driver_name],stdin=subprocess.PIPE,stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,text=True,encoding='utf-8')
        self.addCleanup(lambda: process.kill() if process.poll() is None else None)
        selector = selectors.DefaultSelector();self.addCleanup(selector.close)
        selector.register(process.stdout,selectors.EVENT_READ)
        deadline = time.monotonic()+30;done = None
        while time.monotonic() < deadline:
            self.assertTrue(selector.select(max(0,deadline-time.monotonic())), 'Node RPC timed out')
            line = process.stdout.readline()
            if not line:
                break
            req = json.loads(line)
            if req.get('done'):
                done = req;break
            try:
                result = dict(ok=True,result=self.host.call(req['kind'],req.get('payload')))
            except Exception:
                result = dict(ok=False,error='fixture_refused')
            process.stdin.write(json.dumps(result,ensure_ascii=False)+'\n');process.stdin.flush()
        process.stdin.close();process.wait(timeout=10)
        self.assertEqual(process.returncode,0,process.stderr.read())
        process.stdout.close();process.stderr.close()
        self.assertEqual(done,dict(done=True,controller_native_store='passed',runtime_authorized=False))
        self.assertEqual((self.host.writes,self.host.commits),(3,3))
        v = self.host.load();self.assertEqual(v['effective'],dict(local='model',official='model',dispatch='listen'))
        self.assertEqual(json.loads(self.record.read_bytes())['opaque'],'fixture_private')


if __name__ == '__main__':
    unittest.main()

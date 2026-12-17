"""Exact internal-key rejection by the original isolated schema/helper chain."""
import copy
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import unittest

import test_ctl_helper_draft as parent

KEYS = ('lx06_ctl_v1', 'lx06_extension_intent_v1')


class ExtensionReservedSchema(parent.CtlHelper):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.addClassCleanup(cls.tmp.cleanup)
        path = parent.DRAFT/'prepare-extension-reserved-schema.py'
        spec = importlib.util.spec_from_file_location('reserved_schema_prepare', path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        cls.preparer = module
        cls.legacy_binary = cls.work/'helper-before-reservation'
        generated = module.prepare(cls.work, cls.sources[0])
        cls.cache_root = cls.work/'options-root'
        cls.cache_root.mkdir(mode=0o755)
        cls.flags += ['-DLX06_EXTENSION_RESERVED_SCHEMA_FIXTURE',
                      '-DEXT_OPTIONS_ROOT="'+str(cls.cache_root)+'"']
        cls.commands = []
        cls.compile([*cls.flags, *cls.sources, '-o', str(cls.legacy_binary)])
        cls.sources = [str(generated), *cls.sources[1:]]
        cls.compile([*cls.flags, *cls.sources, '-o', str(cls.binary)])
        cls.runners = []
        for name, extra in [('normal', []), ('sanitized', ['-fsanitize=address,undefined',
            '-fno-omit-frame-pointer', '-g', '-no-pie'])]:
            runner = cls.work/('reserved-schema-'+name)
            cls.compile([*cls.flags, *extra, '-I'+str(cls.work),
                str(parent.DRAFT/'test-extension-reserved-schema.c'), '-o', str(runner)])
            cls.runners.append(runner)
        cls.results = []
        cls.native = []

    @classmethod
    def compile(cls, command):
        run = subprocess.run(command, capture_output=True, text=True)
        if run.returncode:
            raise AssertionError(run.stdout+run.stderr)
        cls.commands.append(command)

    @classmethod
    def tearDownClass(cls):
        report = os.environ.get('LX06_RESERVED_SCHEMA_REPORT')
        if report:
            artifacts = [cls.binary, cls.legacy_binary, *cls.runners, Path(cls.sources[0]),
                         cls.work/'reserved-app-extension.generated.h']
            Path(report).write_text(json.dumps(dict(methods=cls.results, native=cls.native,
                compile_commands=cls.commands,
                artifacts={p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in artifacts},
                fixture_only=True, production_integrated=False, exact_keys=list(KEYS)), indent=2)+'\n')
        super().tearDownClass()

    def tearDown(self):
        self.results.append(self.id())

    def schema_with(self, name, kind='text', position=0):
        schema = copy.deepcopy(parent.SCHEMA)
        field = dict(name=name, label='Synthetic field', type=kind)
        if kind == 'select':
            field.update(dynamic=True, options=[])
        schema['fields'].insert(position, field)
        schema['actions'][0]['fields'].append(name)
        return schema

    def reject_all(self):
        before = self.path.read_bytes() if self.path.exists() else None
        files = {p.name: p.read_bytes() for p in self.store.iterdir() if p.is_file()}
        calls = [('show', None, ()), ('save', dict(action='save', values={'model':'changed'}), ()),
            ('run', None, ('/usr/bin/touch', str(self.work/'must-not-execute'))),
            ('forget', None, ()), ('has-options', None, ()), ('forget-options', None, ()),
            ('ctl-show', None, ()), ('ctl-save', dict(version=1, values={'LX06-DEMO-CTL':'changed => go'}), ()),
            ('ctl-restore', dict(version=1, keys=['LX06-DEMO-CTL']), ())]
        for cmd, data, extra in calls:
            run = subprocess.run([str(self.binary), cmd, str(self.script), *extra],
                input=json.dumps(data).encode() if data else b'', capture_output=True,
                env=dict(os.environ, LX06_EXTENSION_DIR=str(self.cache)))
            self.assertEqual((run.returncode, run.stderr), (2, b''), run.stdout)
            for key in KEYS:
                self.assertNotIn(key.encode(), run.stdout)
            self.assertFalse((self.work/'must-not-execute').exists())
            self.assertEqual(self.path.read_bytes() if self.path.exists() else None, before)
            self.assertEqual({p.name: p.read_bytes() for p in self.store.iterdir() if p.is_file()}, files)
            self.assertEqual((self.cache/'dynamic.json').read_bytes(), b'synthetic cache untouched')

    def setUp(self):
        super().setUp()
        self.cache = self.cache_root/('ext-'+hashlib.sha256(self.id().encode()).hexdigest()[:32])
        self.cache.mkdir(exist_ok=True, mode=0o700)
        (self.cache/'dynamic.json').write_bytes(b'synthetic cache untouched')

    def test_reserved_every_entry_rejects_both_keys_all_widget_types_first_and_last(self):
        self.record(b'{"model":"kept","opaque":"fixture_opaque","lx06_ctl_v1":"{}",'
                    b'"lx06_extension_intent_v1":"synthetic unresolved responsibility"}')
        for key in KEYS:
            for kind in ('text','textarea','password','number','checkbox','select'):
                for position in (0, 2):
                    with self.subTest(key=key, kind=kind, position=position):
                        self.write_script(schema=self.schema_with(key, kind, position))
                        self.reject_all()

    def test_reserved_missing_record_stays_missing_with_no_lock_creation(self):
        lock = self.store/'.lock'
        saved = self.store/'.saved-reserved-lock'
        existed = lock.exists()
        if existed:
            lock.rename(saved)
        try:
            for key in KEYS:
                self.write_script(schema=self.schema_with(key))
                self.reject_all()
            self.assertFalse(self.path.exists())
            self.assertFalse(lock.exists())
        finally:
            if existed:
                saved.rename(lock)

    def test_reserved_counterfactual_original_helper_can_show_and_overwrite_claimed_intent(self):
        key = KEYS[1]
        self.write_script(schema=self.schema_with(key))
        raw = b'{"model":"kept","lx06_extension_intent_v1":"synthetic unresolved responsibility"}'
        self.record(raw)
        shown = self.invoke('show', binary=self.legacy_binary)
        self.assertEqual(shown['values'][key], 'synthetic unresolved responsibility')
        self.invoke('save', dict(action='save', values={key:'replaced','model':'kept','opaque':''}),
                    binary=self.legacy_binary)
        self.assertEqual(self.stored()[key], 'replaced')
        forgotten = subprocess.run([str(self.legacy_binary),'forget-options',str(self.script)],
            capture_output=True,env=dict(os.environ,LX06_EXTENSION_DIR=str(self.cache)))
        self.assertEqual((forgotten.returncode,forgotten.stdout,forgotten.stderr),(0,b'',b''))
        self.assertFalse((self.cache/'dynamic.json').exists())
        (self.cache/'dynamic.json').write_bytes(b'synthetic cache untouched')
        self.record(raw)
        self.reject_all()

    def test_reserved_full_field_table_rejects_last_field_without_partial_acceptance(self):
        for key in KEYS:
            schema = dict(version=1,title='Synthetic',fields=[
                dict(name='field'+str(i),label='Field',type='text') for i in range(23)],
                actions=[dict(id='save',label='Save',fields=[])])
            schema['fields'].append(dict(name=key,label='Internal collision',type='text'))
            self.write_script(schema=schema)
            self.reject_all()

    def test_reserved_preparer_drift_and_fixture_guard_fail_closed(self):
        bad = self.work/'helper-without-seam.c'
        bad.write_text('/* missing original include seam */\n')
        destination = self.work/'must-remain-empty'
        destination.mkdir()
        with self.assertRaises(ValueError):
            self.preparer.prepare(destination, bad)
        self.assertEqual(list(destination.iterdir()), [])
        old_pin = self.preparer.HEADER_SHA
        try:
            self.preparer.HEADER_SHA = '0'*64
            with self.assertRaisesRegex(ValueError, 'source drift'):
                self.preparer.prepare(destination, self.sources[0])
            self.assertEqual(list(destination.iterdir()), [])
        finally:
            self.preparer.HEADER_SHA = old_pin
        run = subprocess.run([*self.flags, '-ULX06_EXTENSION_RESERVED_SCHEMA_FIXTURE',
            '-Wno-misleading-indentation','-x','c','-fsyntax-only',
            str(self.work/'reserved-app-extension.generated.h')],
            capture_output=True,text=True)
        self.assertNotEqual(run.returncode, 0)
        self.assertIn('reserved schema review is fixture-only', run.stderr)

    def test_reserved_json_escape_aliases_reject_in_original_decoded_name(self):
        for key in KEYS:
            self.write_script(schema=self.schema_with(key))
            raw = self.script.read_text()
            for index in (0, 5, len(key)-1):
                escaped = key[:index]+'\\u%04x'%ord(key[index])+key[index+1:]
                self.script.write_text(raw.replace('"name": "'+key+'"', '"name": "'+escaped+'"'))
                self.reject_all()

    def test_reserved_exact_namespace_neighbours_remain_script_owned(self):
        for name in ('lx06_ctl_v10','lx06_extension_intent_v10','LX06_extension_intent_v1',
                     'lx06_extension_intent','lx06_ctl_v1_suffix'):
            self.write_script(schema=self.schema_with(name))
            self.invoke('save', dict(action='save', values={name:'ordinary value', 'model':'kept', 'opaque':''}))
            self.assertEqual(self.invoke('show')['values'][name], 'ordinary value')
            self.path.unlink()

    def test_reserved_labels_env_action_ids_and_values_are_separate_namespaces(self):
        schema = copy.deepcopy(parent.SCHEMA)
        schema['fields'][0].update(label=KEYS[0], env=KEYS[1].upper())
        schema['actions'].append(dict(id=KEYS[0],label='Synthetic',fields=['model']))
        self.write_script(schema=schema)
        self.invoke('save',dict(action='save',values={'model':KEYS[1],'opaque':''}))
        self.assertEqual(self.invoke('show')['values']['model'], KEYS[1])

    def test_reserved_unclaimed_record_keys_preserved_hidden_and_not_exported(self):
        raw = b'{"model":"kept","lx06_extension_intent_v1":"synthetic opaque \\u0061"}'
        self.record(raw)
        self.assertEqual(self.invoke('show')['values'], {'model':'kept'})
        self.invoke('save', dict(action='save',values={'model':'changed','opaque':''}))
        self.assertIn(b'"lx06_extension_intent_v1":"synthetic opaque \\u0061"',self.path.read_bytes())
        self.save({'LX06-DEMO-CTL':'changed => go'})
        self.restore(['LX06-DEMO-CTL'])
        self.assertIn(b'"lx06_extension_intent_v1":"synthetic opaque \\u0061"',self.path.read_bytes())
        run = subprocess.run([str(self.binary),'run',str(self.script),'/usr/bin/printenv',KEYS[1]],
            capture_output=True, env={})
        self.assertEqual((run.returncode,run.stdout,run.stderr),(1,b'',b''))

    def test_reserved_native_original_parser_normal_and_sanitizers(self):
        for runner in self.runners:
            run = subprocess.run([str(runner)], capture_output=True, text=True, timeout=30,
                env=dict(os.environ,ASAN_OPTIONS='detect_leaks=1:abort_on_error=1',UBSAN_OPTIONS='halt_on_error=1'))
            self.assertEqual((run.returncode,run.stderr),(0,''),run.stdout+run.stderr)
            self.assertIn('rejected=800 accepted=1000 parser=original',run.stdout)
            self.native.append(dict(runner=runner.name,stdout=run.stdout,stderr=run.stderr,exit_code=run.returncode))


if __name__ == '__main__':
    unittest.main()

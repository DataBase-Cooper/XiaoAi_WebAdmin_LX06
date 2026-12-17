"""Same original reserved parser through retained owners and upload catalogue.

All previous owner/HTTP assertions are inherited without edits. Materialized
helper/header copies live only in each ancestor's private TemporaryDirectory.
"""
import ctypes as C
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import unittest

import test_recognition_owner_draft as owner
import test_recognition_upload_draft as upload
import test_recognition_extension_http_draft as extension

DRAFT = owner.DRAFT
KEYS = ('lx06_ctl_v1', 'lx06_extension_intent_v1')


def materializer():
    spec = importlib.util.spec_from_file_location('reserved_owners',
        DRAFT/'prepare-extension-reserved-owners.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def install(cls):
    helper = cls.work/'script-settings.c'
    cls.reserved = materializer().prepare(helper, cls.work/'reserved-owners')
    # Only the ancestor fixture's private helper is replaced, after every
    # original extraction/patch. Consumers keep their original parse calls.
    helper.write_bytes(Path(cls.reserved['helper']).read_bytes())
    cls.reserved_commands = []
    cls.reserved_artifacts = []
    cls.reserved_native = []
    cls.reserved_methods = []
    report = os.environ.get('LX06_RESERVED_OWNERS_REPORT_DIR')
    if report:
        def save():
            Path(report, cls.__name__+'.json').write_text(json.dumps(dict(
                materialization=cls.reserved, methods=cls.reserved_methods,
                compile_commands=cls.reserved_commands, native=cls.reserved_native,
                artifacts={p.name: hashlib.sha256(p.read_bytes()).hexdigest()
                           for p in cls.reserved_artifacts},
                fixture_only=True, production_integrated=False), indent=2)+'\n')
        cls.addClassCleanup(save)


def compile_candidate(cls, command):
    run = subprocess.run(command, capture_output=True, text=True, timeout=90)
    if run.returncode or run.stderr:
        raise AssertionError(run.stdout+run.stderr)
    cls.reserved_commands.append(command)
    cls.reserved_artifacts.append(Path(command[command.index('-o')+1]))


def block(key, escaped=False):
    schema = dict(version=1, title='Synthetic owner collision', fields=[
        dict(name=key, label='Synthetic', type='text')], actions=[
        dict(id='save', label='Save', fields=[key])])
    raw = json.dumps(schema).encode()
    if escaped:
        raw = raw.replace(b'"name": "l', b'"name": "\\u006c')
    return b'# LX06-EXTENSION-BEGIN\n# '+raw+b'\n# LX06-EXTENSION-END\n'


class ReservedOwner(owner.RecognitionOwner):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        install(cls)
        cls.flags = [cls.flags[0], *cls.reserved['flags'], *cls.flags[1:]]
        cls.library = cls.work/'reserved-owner.so'
        compile_candidate(cls, [*cls.flags, *cls.sources, '-shared', '-fPIC', '-Wl,-z,defs',
                                '-o', str(cls.library)])
        # Configure the SAME existing exports with the ancestor's ABI.
        old, cls.lib = cls.lib, C.CDLL(str(cls.library))
        for name in ('rr_config', 'wo_fault', 'ro_audits'):
            getattr(cls.lib, name).argtypes = getattr(old, name).argtypes
            getattr(cls.lib, name).restype = getattr(old, name).restype
        cls.runners = []
        cls.reject_runners = []
        for suffix, flags in (('normal', []), ('sanitized', ['-O1', '-g',
                '-fsanitize=address,undefined', '-fno-omit-frame-pointer', '-fno-pie', '-no-pie'])):
            path = cls.work/('reserved-owner-'+suffix)
            compile_candidate(cls, [*cls.flags, *flags, '-DREC_OWNER_RUNNER', *cls.sources,
                                    '-o', str(path)])
            cls.runners.append(path)
            reject = cls.work/('reserved-owner-reject-'+suffix)
            compile_candidate(cls, [*cls.flags, *flags, *cls.sources,
                str(DRAFT/'test-extension-reserved-owner.c'), '-o', str(reject)])
            cls.reject_runners.append(reject)

    def tearDown(self):
        self.reserved_methods.append(self.id())

    def test_reserved_owner_load_and_stale_edit_refuse_without_publishing_or_writing(self):
        for key in KEYS:
            for escaped in (False, True):
                self.script.write_bytes(block(key, escaped)+b'#!/bin/sh\n'+self.header+b'exit 2\n')
                before = self.record.read_bytes(), self.record.stat().st_ino
                revision = self.session.revision.value
                with self.assertRaises(owner.Invalid):
                    self.session.load()
                self.assertEqual(self.session.revision.value, revision)
                self.assertLess(self.edit({'local.mode': 'off'})['rc'], 0)
                self.assertEqual((self.record.read_bytes(), self.record.stat().st_ino), before)
                self.assertEqual(self.audits, 0)

    def test_reserved_owner_materializer_refuses_drift_aliases_and_existing_output(self):
        module = materializer()
        # Refuse an already adapted helper or a second output; leave it intact.
        before = (self.work/'script-settings.c').read_bytes()
        with self.assertRaises(ValueError):
            module.prepare(self.work/'script-settings.c', self.work/'another-output')
        self.assertFalse((self.work/'another-output').exists())
        self.assertEqual((self.work/'script-settings.c').read_bytes(), before)
        with self.assertRaises(ValueError):
            module.prepare(self.work/'script-settings.c', self.work/'reserved-owners')
        link = self.work/'linked-helper.c'
        link.symlink_to(self.work/'script-settings.c')
        with self.assertRaises(ValueError):
            module.prepare(link, self.work/'alias-output')
        original = self.work/'not-a-helper.c'
        original.write_text('/* no original include */\n')
        with self.assertRaises(ValueError):
            module.prepare(original, self.work/'bad-output')
        self.assertFalse((self.work/'bad-output').exists())
        original.write_text('#include "../../hooks/webd/app-extension.h"\n')
        module.PINS['extension-reserved-schema.inc']='0'*64
        with self.assertRaisesRegex(ValueError,'dependency drift'):
            module.prepare(original,self.work/'drift-output')
        self.assertFalse((self.work/'drift-output').exists())
        hard=self.work/'hard-helper.c'
        os.link(original,hard)
        with self.assertRaisesRegex(ValueError,'regular helper'):
            materializer().prepare(original,self.work/'hard-output')
        self.assertFalse((self.work/'hard-output').exists())
        command=[p for p in self.flags if p!='-DLX06_EXTENSION_RESERVED_SCHEMA_FIXTURE']
        run=subprocess.run([*command,'-Wno-misleading-indentation','-x','c','-fsyntax-only',
            str(Path(self.reserved['include'])/'app-extension.h')],capture_output=True,text=True)
        self.assertNotEqual(run.returncode,0)
        self.assertIn('reserved schema review is fixture-only',run.stderr)

    def test_reserved_owner_native_rejections_normal_and_sanitizers(self):
        for key in KEYS:
            for escaped in (False, True):
                self.script.write_bytes(block(key,escaped)+b'exit 2\n')
                before=self.record.read_bytes(),self.record.stat().st_ino
                for runner in self.reject_runners:
                    run=subprocess.run([str(runner),str(self.work),self.script.name],
                        capture_output=True,text=True,timeout=30,env=dict(os.environ,
                        ASAN_OPTIONS='detect_leaks=1:abort_on_error=1',UBSAN_OPTIONS='halt_on_error=1'))
                    self.assertEqual((run.returncode,run.stderr),(0,''),run.stdout+run.stderr)
                    self.assertIn('original_owner_rejected=100',run.stdout)
                    self.assertEqual((self.record.read_bytes(),self.record.stat().st_ino),before)
                    self.reserved_native.append(dict(runner=runner.name,key=key,escaped=escaped,
                        exit_code=run.returncode,stdout=run.stdout,stderr=run.stderr))


class ReservedUpload(upload.RecognitionUpload):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        install(cls)
        cls.command = [cls.command[0], *cls.reserved['flags'], *cls.command[1:]]
        library = cls.work/'reserved-upload.so'
        compile_candidate(cls, [*cls.command, '-shared', '-fPIC', '-Wl,-z,defs', '-o', str(library)])
        old, cls.lib = cls.lib, C.CDLL(str(library))
        for name in ('uh_first_init','uh_init','uh_attach','uh_receive','uh_value','uh_config',
                'uh_send_config','uh_preflight_config','uh_set_review','ud_budget','ud_busy',
                'ud_boundary','web_catalog_begin','web_catalog_visit','wb_config','uh_set_event',
                'ru_config','ro_fault'):
            getattr(cls.lib,name).argtypes = getattr(old,name).argtypes
            getattr(cls.lib,name).restype = getattr(old,name).restype
        cls.lib.uh_first_init()
        cls.addClassCleanup(cls.lib.uh_init)
        cls.rec_runners = []
        for suffix, flags in (('normal', []), ('sanitized', ['-O1','-g',
                '-fsanitize=address,undefined','-fno-omit-frame-pointer','-fno-pie','-no-pie'])):
            path = cls.work/('reserved-upload-'+suffix)
            compile_candidate(cls, [*cls.command,*flags,'-DWEB_REVIEW_BUNDLE_RUNNER','-o',str(path)])
            cls.rec_runners.append(path)

    def tearDown(self):
        self.reserved_methods.append(self.id())

    def test_reserved_target_and_selected_peer_refuse_whole_upload_before_finish(self):
        for key in KEYS:
            for peer in (False, True):
                for escaped in (False, True):
                    self.setUp()
                    if peer:
                        self.peer('peer.sh', block(key,escaped)+self.raw)
                    else:
                        self.content = block(key,escaped)+self.raw
                    record = self.policy(opaque='synthetic retained',
                        lx06_extension_intent_v1='synthetic unresolved responsibility')
                    before = record.read_bytes(), record.stat().st_ino
                    self.decode(self.send(),503)
                    self.done()
                    self.unchanged()
                    self.assertEqual(self.finished,0)
                    self.assertEqual((record.read_bytes(),record.stat().st_ino),before)
                    self.assertEqual((self.lib.ru_guard(),self.lib.wb_active(),self.lib.wc_active()),(0,0,0))

    def test_reserved_shadow_is_not_a_selected_peer_and_exact_neighbour_is_accepted(self):
        self.peer('peer.sh')
        self.peer('peer.sh',block(KEYS[1])+self.raw,temporary=True)
        self.content = block(KEYS[1]+'0')+self.raw
        self.decode(self.send(),200)
        self.done(accepted=1,managed=0)
        self.assertEqual(self.target.read_bytes(),self.content)


class ReservedExtensionHttp(extension.RecognitionExtensionHttp):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        install(cls)
        cls.flags = [cls.flags[0], *cls.reserved['flags'], *cls.flags[1:]]
        library=cls.work/'reserved-extension-owner.so'
        compile_candidate(cls,[*cls.flags,*cls.sources,'-shared','-fPIC','-Wl,-z,defs','-o',str(library)])
        old,cls.lib=cls.lib,C.CDLL(str(library))
        for name,value in vars(old).items():
            if isinstance(value,C._CFuncPtr):
                getattr(cls.lib,name).argtypes=value.argtypes
                getattr(cls.lib,name).restype=value.restype
        cls.library=library
        # HTTP action compiles app-extension.h directly in a separate TU. The
        # alias must precede webd's include directory, using the same header.
        cls.extension_command = [cls.extension_command[0], *cls.reserved['flags'], *cls.extension_command[1:]]
        path = cls.work/'reserved-extension-http.so'
        compile_candidate(cls,[*cls.extension_command,'-shared','-fPIC','-Wl,-z,defs','-o',str(path)])
        old, cls.http_lib = cls.http_lib, C.CDLL(str(path))
        for name in ('jh_begin','ea_configure','ea_flags','ea_value','jh_attach','jh_config',
                'jh_value','jh_cancel','jh_gate','jh_receive','jh_end','ea_end'):
            getattr(cls.http_lib,name).argtypes=getattr(old,name).argtypes
            getattr(cls.http_lib,name).restype=getattr(old,name).restype
        cls.extension_runners=[]
        command=[str(DRAFT/'test-recognition-extension-http-runner.c')
            if p==str(DRAFT/'test-recognition-joint-http.c') else p for p in cls.extension_command]
        for suffix,flags in (('normal',[]),('sanitized',['-O1','-g',
                '-fsanitize=address,undefined','-fno-omit-frame-pointer','-fno-pie','-no-pie'])):
            target=cls.work/('reserved-extension-'+suffix)
            compile_candidate(cls,[*command,*flags,'-o',str(target)])
            cls.extension_runners.append(target)

    def tearDown(self):
        self.reserved_methods.append(self.id())

    def test_reserved_original_action_rejects_before_validated_save(self):
        loaded=self.load()
        for key in KEYS:
            for escaped in (False,True):
                self.script.write_bytes(block(key,escaped)+self.schema_bytes)
                before=self.visible()
                status,_,_=self.attempt(2,self.envelope(loaded,{'official.mode':'off'}))
                self.assertEqual(status,400)
                self.assertEqual(self.h.ea_value(0),0)
                self.assertEqual(self.h.ea_value(2),0)
                self.assertEqual(self.visible(),before)
                self.assert_free()


if __name__=='__main__':
    unittest.main()

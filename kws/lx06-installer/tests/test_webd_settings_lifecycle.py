"""Original production handlers/helper coordinate through the existing lock.

Host only: disposable chroot, synthetic keeper and synthetic source. The real
webd daemon and any uploaded script are never started. Chroot consumers use
ASan/UBSan with leak tracing disabled because /proc is intentionally absent;
the real helper uses ASan/UBSan plus leak tracing outside the chroot.
"""
import fcntl
import hashlib
import json
import os
from pathlib import Path
import shlex
import shutil
import subprocess
import tempfile
import time
import unittest

ROOT=Path(__file__).resolve().parents[1]
SCHEMA={"version":1,"title":"Synthetic","fields":[{"name":"message","type":"text","label":"Message","default":"old","env":"DEMO_MESSAGE"}],"actions":[{"id":"save","label":"Save","fields":["message"]}]}


class WebdSettingsLifecycle(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.work=Path(tempfile.mkdtemp(prefix='lx06-settings-lifecycle-'))
        cls.addClassCleanup(shutil.rmtree,cls.work)
        cls.sandbox=cls.work/'sandbox'
        cls.evidence=Path(os.environ.get('LX06_LIFECYCLE_EVIDENCE',cls.work/'evidence'))
        cls.evidence.mkdir(parents=True,exist_ok=True)
        cls.binaries={};cls.commands=[]
        vendor=ROOT/'hooks/unified/dropbear-2017.75'
        common=['gcc','-std=c11','-O1','-g','-MD','-ffunction-sections','-fdata-sections',
                '-Wl,--gc-sections','-DARGTYPE=4','-DOTA_VERIFY_LIBRARY',
                '-I'+str(ROOT/'hooks/robust'),'-I'+str(vendor),'-I'+str(vendor/'libtomcrypt/src/headers')]
        for kind,flags in [('native',[]),('sanitized',['-fsanitize=address,undefined','-fno-omit-frame-pointer','-no-pie'])]:
            web=cls.work/(kind+'-web');helper=cls.work/(kind+'-helper')
            cls.build(kind+'-web',common+flags+['-Wl,--wrap=renameat,--wrap=fsync',str(ROOT/'tests/webd_settings_lifecycle_harness.c'),
                str(ROOT/'hooks/upgrade/ota-verify.c'),str(vendor/'libtomcrypt/src/hashes/sha2/sha256.c'),'-o',str(web)])
            cls.build(kind+'-helper',['gcc','-std=c11','-O1','-g','-MD']+flags+
                ['-DLX06_SETTINGS_DIR="'+str(cls.sandbox/'data/lx06/script-settings')+'"',
                 '-Wl,--wrap=fsync',str(ROOT/'runtime/model-adapter/script-settings.c'),
                 str(ROOT/'tests/settings_lifecycle_faults.c'),'-o',str(helper)])
            cls.binaries[kind]=(web,helper)
        # Compile and link untouched production entry with the actual candidate
        # source, no syscall wrappers or fixture macro. Never execute this ELF.
        native=ROOT/'hooks/webd/native-settings'
        bridge=ROOT/'runtime/dialogue-core/bridge'
        common_bridge=ROOT/'runtime/common/bridge-contract'
        native_flags=['-D_POSIX_C_SOURCE=200809L','-DLX06_NATIVE_TARGET_SETTINGS=1','-DLX06_NATIVE_TOKEN_SETTINGS=1',
                      '-I'+str(native),'-I'+str(bridge),'-I'+str(ROOT/'runtime/doubao/src')]
        native_sources=[ROOT/'hooks/webd/app-target-settings.c',
            *(native/(x+'.c') for x in ('ctl-config','bridge-view','declaration-reader','token-sync-b16')),
            *(common_bridge/(x+'.c') for x in ('caps','caps_json','describe')),
            *(bridge/(x+'.c') for x in ('wire','discovery','operation','session','profile')),
            ROOT/'runtime/dialogue-core/adapters/support/xiaozhi/ws_frame.c']
        cls.build('production-web',['gcc']+native_flags+['-std=c11','-O2','-MD','-DLX06_WEBD_STANDALONE',
            '-I'+str(ROOT/'hooks/robust'),'-c',str(ROOT/'hooks/webd/webd.c'),'-o',str(cls.work/'webd.o')])
        cls.build('production-link',common+native_flags+list(map(str,native_sources))+['-lcrypto','-lssl','-lz',str(ROOT/'hooks/webd/webd_standalone.c'),str(cls.work/'webd.o'),
            str(ROOT/'hooks/upgrade/ota-verify.c'),str(vendor/'libtomcrypt/src/hashes/sha2/sha256.c'),'-o',str(cls.work/'webd-production')])
        cls.build('production-helper',['gcc','-std=c11','-O2','-MD',str(ROOT/'runtime/model-adapter/script-settings.c'),
            '-o',str(cls.work/'helper-production')])
        deps=[]
        for dep in sorted(cls.work.glob('*.d')):
            shutil.copyfile(dep,cls.evidence/dep.name);entries=[]
            for name in shlex.split(dep.read_text().replace('\\\n',' ').split(':',1)[1]):
                p=Path(name).resolve();data=p.read_bytes();digest=hashlib.sha256(data).hexdigest()
                target=cls.evidence/'inputs'/digest;target.parent.mkdir(exist_ok=True)
                if not target.exists():target.write_bytes(data)
                entries.append({'path':str(p),'sha256':digest,'bytes':len(data)})
            deps.append({'depfile':dep.name,'inputs':entries})
        (cls.evidence/'dependencies.json').write_text(json.dumps(deps,indent=2)+'\n')
        (cls.evidence/'commands.json').write_text(json.dumps(cls.commands,indent=2)+'\n')
        for binary in cls.work.glob('*'):
            if binary.is_file() and os.access(binary,os.X_OK):shutil.copyfile(binary,cls.evidence/binary.name)

    @classmethod
    def build(cls,name,command):
        # Each actual TU gets its own compiler-observed dependency file. A
        # multi-source gcc -MD link overwrites a single .d with the last TU.
        if '-c' not in command:
            sources=[arg for arg in command if arg.endswith('.c')]
            if sources:
                oi=command.index('-o');flags=command[:oi]
                flags=[arg for arg in flags if not arg.endswith(('.c','.o')) and not arg.startswith(('-Wl,','-l'))]
                objects=[]
                for index,source in enumerate(sources):
                    obj=cls.work/(name+'-'+str(index)+'-'+Path(source).stem+'.o')
                    cls.build(name+'-tu-'+str(index),flags+['-c',source,'-o',str(obj)]);objects.append(str(obj))
                command=[arg for arg in command if arg not in sources and arg!='-MD' and not arg.startswith('-l')]+objects+[arg for arg in command if arg.startswith('-l')]
        run=subprocess.run(command,capture_output=True,text=True,cwd=cls.work)
        (cls.evidence/(name+'-build.log')).write_text(run.stdout+run.stderr)
        cls.commands.append({'name':name,'command':command,'exit_code':run.returncode})
        if run.returncode:raise AssertionError(run.stderr)

    def reset(self):
        if self.sandbox.exists():shutil.rmtree(self.sandbox)
        for name,mode in [('data',0o755),('data/lx06',0o755),('data/lx06/apps',0o755),
            ('data/lx06/script-settings',0o700),('tmp',0o1777),('var',0o755),('var/run',0o755)]:
            p=self.sandbox/name;p.mkdir(parents=True,exist_ok=True);p.chmod(mode)
        self.source=self.sandbox/'data/lx06/apps/demo.sh'
        self.source.write_text('#!/bin/sh\n# LX06-EXTENSION-BEGIN\n# '+json.dumps(SCHEMA,separators=(',',':'))+'\n# LX06-EXTENSION-END\nexit 0\n')
        self.source.chmod(0o755)
        self.record=self.sandbox/'data/lx06/script-settings/demo.sh.json'
        self.record.write_text('{"message":"stored"}');self.record.chmod(0o600)
        self.lock=self.record.parent/'.lock';self.lock.touch(mode=0o600)
        self.original=(self.source.read_bytes(),self.source.stat().st_ino,self.record.read_bytes(),self.record.stat().st_ino)

    def unchanged(self):
        self.assertEqual((self.source.read_bytes(),self.source.stat().st_ino,self.record.read_bytes(),self.record.stat().st_ino),self.original)

    def env(self,chroot=False):
        return dict(os.environ,ASAN_OPTIONS='detect_leaks='+('0' if chroot else '1')+':halt_on_error=1',UBSAN_OPTIONS='halt_on_error=1')

    def web(self,kind,scenario):
        run=subprocess.run([str(self.binaries[kind][0]),str(self.sandbox),scenario],capture_output=True,text=True,env=self.env(True),timeout=10)
        self.log(kind+'-'+scenario,run);self.assertEqual(run.returncode,0,run.stderr);return run.stdout

    def helper(self,kind,operation,request='',*args):
        run=subprocess.run([str(self.binaries[kind][1]),operation,str(self.source),*args],input=request,capture_output=True,text=True,env=self.env(),timeout=10)
        self.log(kind+'-'+operation,run);return run

    def log(self,name,run):
        with (self.evidence/'consumer-results.jsonl').open('a') as out:
            out.write(json.dumps({'test':self.id(),'name':name,'exit':run.returncode,'stdout':run.stdout,'stderr':run.stderr})+'\n')

    def test_actual_save_blocks_upload_then_new_source_upload_preserves_record(self):
        for kind in self.binaries:
            with self.subTest(build=kind):
                self.reset()
                proc=subprocess.Popen([str(self.binaries[kind][1]),'save',str(self.source)],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,env=self.env())
                try:
                    with self.lock.open('r+') as lock:
                        until=time.monotonic()+3
                        while True:
                            try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB);fcntl.flock(lock,fcntl.LOCK_UN)
                            except BlockingIOError:break
                            if proc.poll() is not None:self.fail(proc.communicate())
                            if time.monotonic()>until:self.fail('actual save did not reach locked input read')
                            time.sleep(.01)
                    self.assertIn('409',self.web(kind,'upload'));self.unchanged()
                    stdout,stderr=proc.communicate('{"action":"save","values":{"message":"updated"}}',timeout=5)
                    self.log(kind+'-held-save',subprocess.CompletedProcess(proc.args,proc.returncode,stdout,stderr))
                    self.assertEqual(proc.returncode,0,stdout+stderr)
                    self.assertEqual(json.loads(self.record.read_text()),{'message':'updated'})
                    self.assertIn('200 OK',self.web(kind,'upload'))
                    self.assertEqual(self.source.read_text(),'#!/bin/sh\n# synthetic lifecycle template\nexit 0\n')
                    self.assertEqual(json.loads(self.record.read_text()),{'message':'updated'})
                finally:
                    if proc.poll() is None:proc.kill();proc.communicate()

    def test_actual_upload_blocks_helper_then_releases_on_success(self):
        for kind in self.binaries:
            with self.subTest(build=kind):
                self.reset();self.assertEqual(self.helper(kind,'show').returncode,0)
                proc=subprocess.Popen([str(self.binaries[kind][0]),str(self.sandbox),'pause-upload'],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,env=self.env(True))
                try:
                    self.assertEqual(proc.stdout.readline().strip(),'source-commit-pending')
                    request='{"action":"save","values":{"message":"must-not-save"}}'
                    self.assertEqual(self.helper(kind,'save',request).returncode,2);self.unchanged()
                    stdout,stderr=proc.communicate('x',timeout=5);self.assertEqual(proc.returncode,0,stderr)
                    self.log(kind+'-held-upload',subprocess.CompletedProcess(proc.args,proc.returncode,stdout,stderr))
                    self.assertIn('200 OK',stdout)
                    with self.lock.open('r+') as lock:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
                finally:
                    if proc.poll() is None:proc.kill();proc.communicate()

    def test_uninstall_busy_retains_source_then_original_handler_removes_it(self):
        for kind in self.binaries:
            with self.subTest(build=kind):
                self.reset()
                with self.lock.open('r+') as lock:
                    fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
                    self.assertIn('"pending":true',self.web(kind,'uninstall'));self.unchanged()
                self.assertIn('200 OK',self.web(kind,'uninstall'));self.assertFalse(self.source.exists())
                self.assertEqual(self.record.read_bytes(),self.original[2])

    def test_original_keeper_refusal_and_precommit_failures_keep_old_source(self):
        for kind in self.binaries:
            for scenario in ('keeper-refuses','rename-failure','lock-replaced'):
                with self.subTest(build=kind,scenario=scenario):
                    self.reset();reply=self.web(kind,scenario)
                    self.assertTrue('"pending":true' in reply or '500 ' in reply,reply);self.unchanged()
                    self.assertFalse((self.sandbox/'data/lx06/.deploy.lock').exists())

    def test_postrename_durability_failure_remains_error_without_rollback(self):
        for kind in self.binaries:
            with self.subTest(build=kind):
                self.reset();self.assertIn('500 ',self.web(kind,'directory-fsync-failure'))
                self.assertEqual(self.source.read_text(),'#!/bin/sh\n# synthetic lifecycle template\nexit 0\n')
                self.assertEqual(self.record.read_bytes(),self.original[2])
                self.assertFalse((self.sandbox/'data/lx06/.deploy.lock').exists())

    def test_keeper_handoff_releases_settings_lock_keeps_deploy_source_guard(self):
        for kind in self.binaries:
            with self.subTest(build=kind):
                self.reset();self.assertIn('503 ',self.web(kind,'handoff-refuses'))
                self.assertEqual(self.source.read_text(),'#!/bin/sh\n# synthetic lifecycle template\nexit 0\n')
                self.assertEqual(self.record.read_bytes(),self.original[2])
                self.assertFalse((self.sandbox/'data/lx06/.deploy.lock').exists())

    def test_unsafe_lock_denies_original_helper_and_upload(self):
        for kind in self.binaries:
            for node in ('symlink','hardlink','permissions'):
                with self.subTest(build=kind,node=node):
                    self.reset()
                    if node=='symlink':self.lock.unlink();self.lock.symlink_to(self.record.name)
                    elif node=='hardlink':self.lock.unlink();os.link(self.record,self.lock)
                    else:self.lock.chmod(0o644)
                    self.assertEqual(self.helper(kind,'show').returncode,2)
                    self.assertIn('409',self.web(kind,'upload'));self.unchanged()

    def test_replaced_lock_during_actual_save_refuses_without_retry_or_hang(self):
        for kind in self.binaries:
            with self.subTest(build=kind):
                self.reset()
                run=subprocess.run([str(self.binaries[kind][1]),'save',str(self.source)],
                    input='{"action":"save","values":{"message":"must-not-save"}}',capture_output=True,text=True,
                    env=dict(self.env(),LX06_TEST_REPLACE_LOCK='1'),timeout=2)
                self.log(kind+'-save-replaced-lock',run);self.assertEqual(run.returncode,2);self.unchanged()

    def test_original_helper_show_restore_forget_and_lock_refusals(self):
        for kind in self.binaries:
            with self.subTest(build=kind):
                self.reset();show=self.helper(kind,'show');self.assertEqual(show.returncode,0,show.stdout+show.stderr)
                self.assertEqual(json.loads(show.stdout)['values']['message'],'stored')
                with self.lock.open('r+') as lock:
                    fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
                    for op in ('show','restore','forget'):
                        self.assertEqual(self.helper(kind,op,'',*(['message'] if op=='restore' else [])).returncode,2)
                        self.unchanged()
                self.assertEqual(self.helper(kind,'restore','','message').returncode,0)
                self.assertEqual(json.loads(self.record.read_text()),{})
                self.assertEqual(self.helper(kind,'forget').returncode,0);self.assertFalse(self.record.exists())


if __name__=='__main__':unittest.main()

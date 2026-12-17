"""Real helper -> actual dash/BusyBox -> script tail -> observer; synthetic only."""
import fcntl,hashlib,json,os,shlex,shutil,subprocess,tempfile,unittest
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
SCHEMA={'version':1,'title':'Synthetic','fields':[{'name':'message','type':'text','label':'Message','env':'DEMO_MESSAGE'}],
        'actions':[{'id':'save','label':'Save','fields':['message']}]}

class RunScriptFD(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp=tempfile.TemporaryDirectory(prefix='lx06-run-script-test-',dir='/var/tmp');cls.addClassCleanup(cls.temp.cleanup)
        cls.work=Path(cls.temp.name);cls.store=cls.work/'settings';cls.store.mkdir(mode=0o700)
        cls.evidence=Path(os.environ['LX06_RUN_SCRIPT_EVIDENCE']);cls.evidence.mkdir(parents=True,exist_ok=True)
        cls.units=[];cls.builds=[];cls.binaries=[];cls.plain=[]
        for kind,flags in [('native',['-O2']),('sanitized',['-O1','-g','-fsanitize=address,undefined','-fno-omit-frame-pointer','-no-pie'])]:
            objects=[]
            for i,source in enumerate((ROOT/'runtime/model-adapter/script-settings.c',ROOT/'tests/run_script_faults.c')):
                obj=cls.work/(kind+'-'+str(i)+'.o');dep=obj.with_suffix('.d')
                command=['gcc','-std=c11',*flags,'-DLX06_SETTINGS_DIR="'+str(cls.store)+'"','-MD','-MF',str(dep),'-c',str(source),'-o',str(obj)]
                run=subprocess.run(command,capture_output=True,text=True,timeout=90);cls.builds.append(dict(command=command,exit_code=run.returncode,stdout=run.stdout,stderr=run.stderr))
                (cls.evidence/'build-progress.json').write_text(json.dumps(cls.builds,indent=2)+'\n')
                if run.returncode:raise AssertionError(run.stderr)
                entries=[]
                for value in shlex.split(dep.read_text().replace('\\\n',' ').split(':',1)[1]):
                    p=Path(value).resolve();data=p.read_bytes();sha=hashlib.sha256(data).hexdigest();dest=cls.evidence/'inputs'/sha;dest.parent.mkdir(exist_ok=True);dest.write_bytes(data)
                    entries.append(dict(path=str(p),sha256=sha,bytes=len(data)))
                cls.units.append(dict(command=command,inputs=entries));shutil.copyfile(dep,cls.evidence/dep.name);shutil.copyfile(obj,cls.evidence/obj.name);objects.append(obj)
            helper=cls.work/(kind+'-helper');command=['gcc',*flags,*map(str,objects),'-Wl,--wrap=execv,--wrap=execvp,--wrap=setenv','-o',str(helper)]
            run=subprocess.run(command,capture_output=True,text=True,timeout=90);cls.builds.append(dict(command=command,exit_code=run.returncode,stdout=run.stdout,stderr=run.stderr))
            if run.returncode:raise AssertionError(run.stderr)
            shutil.copyfile(helper,cls.evidence/helper.name)
            plain=cls.work/(kind+'-plain-helper');command=['gcc',*flags,str(objects[0]),'-o',str(plain)]
            run=subprocess.run(command,capture_output=True,text=True,timeout=90);cls.builds.append(dict(command=command,exit_code=run.returncode,stdout=run.stdout,stderr=run.stderr))
            if run.returncode:raise AssertionError(run.stderr)
            shutil.copyfile(plain,cls.evidence/plain.name);cls.plain.append((kind+'-plain-dash',plain,None))
            cls.binaries.append((kind+'-dash',helper,None))
            busybox=shutil.which('busybox')
            if not busybox:raise AssertionError('explicit actual BusyBox consumer required')
            cls.binaries.append((kind+'-busybox',helper,busybox))
        (cls.evidence/'translation-units.json').write_text(json.dumps(cls.units,indent=2)+'\n')
        (cls.evidence/'builds.json').write_text(json.dumps(cls.builds,indent=2)+'\n')
        cls.observer=cls.work/'observer.py'
        cls.observer.write_text('import json,os,sys\n'
            'def opened(fd):\n try:return os.fstat(fd).st_ino\n except OSError:return None\n'
            'print(json.dumps(dict(argv=sys.argv[1:],stdin=sys.stdin.buffer.read().hex(),fd9=opened(9),fd8=opened(8),'
            'message=os.environ.get("DEMO_MESSAGE"),path=os.environ.get("LX06_SCRIPT_PATH"),identity=os.environ.get("LX06_SCRIPT_ID"),'
            'protocol=os.environ.get("LX06_SCRIPT_EXEC_PROTOCOL"))))\n')
        shutil.copyfile(cls.observer,cls.evidence/'observer.py')

    def reset(self,label='OLD',schema=SCHEMA):
        self.script=self.work/'demo.sh';self.replacement=self.work/'replacement.sh';self.record=self.store/'demo.sh.json'
        for p in (self.script,self.replacement,self.work/'hardlink.sh'):
            if p.exists() or p.is_symlink():p.unlink()
        self.script.write_text(self.source(label,schema));self.script.chmod(0o700)
        self.replacement.write_text(self.source('NEW',schema));self.replacement.chmod(0o700)
        self.record.write_text('{"message":"saved-first"}');self.record.chmod(0o600)
        self.next_record=self.work/'next-record';self.next_record.write_text('{"message":"saved-second"}');self.next_record.chmod(0o600)
        self.fdlog=self.work/'fd.jsonl'
        if self.fdlog.exists():self.fdlog.unlink()
        self.original_inode=self.script.stat().st_ino

    @staticmethod
    def source(label,schema):
        return '#!/bin/sh\n# LX06-EXEC: shell-fd-v1\n# LX06-EXTENSION-BEGIN\n# '+json.dumps(schema,separators=(',',':'))+'\n# LX06-EXTENSION-END\nexec 9<&-\n'+(
            '# The interpreter must keep reading its own source after inherited FD 9 closes.\n'*600)+(
            '[ "$LX06_SCRIPT_EXEC_PROTOCOL" = shell-fd-v1 ] || exit 21\n'
            '[ "${LX06_SCRIPT_PATH##*/}" = "$LX06_SCRIPT_ID" ] || exit 22\n'
            'if [ "${1-}" = --reenter ]; then shift; exec "$FIXTURE_HELPER" run-script "$LX06_SCRIPT_PATH" "$@"; fi\n'
            'exec /usr/bin/python3 "$FIXTURE_OBSERVER" '+label+' "$0" "$@"\n')

    def invoke(self,case,args=(),stdin=b'',mode='run-script',extra=None,pass_fds=()):
        kind,helper,busybox=case
        env={**os.environ,'FIXTURE_SOURCE':str(self.script),'FIXTURE_REPLACEMENT':str(self.replacement),
             'FIXTURE_RECORD':str(self.record),'FIXTURE_NEXT_RECORD':str(self.next_record),'FIXTURE_FD_LOG':str(self.fdlog),
             'FIXTURE_HELPER':str(helper),'FIXTURE_OBSERVER':str(self.observer),
             'LX06_SCRIPT_EXEC_PROTOCOL':'forged','LX06_SCRIPT_PATH':'/forged/other.sh','LX06_SCRIPT_ID':'other.sh',
             'ASAN_OPTIONS':'detect_leaks=1:halt_on_error=1','UBSAN_OPTIONS':'halt_on_error=1'}
        if busybox:env['FIXTURE_BUSYBOX']=busybox
        if extra:env.update(extra)
        command=[str(helper),mode,str(self.script),*args]
        run=subprocess.run(command,input=stdin,capture_output=True,env=env,pass_fds=pass_fds,timeout=15)
        with (self.evidence/'consumer-results.jsonl').open('a') as f:
            f.write(json.dumps(dict(test=self.id(),kind=kind,command=command,exit_code=run.returncode,stdin_hex=stdin.hex(),
                stdout=run.stdout.decode(),stderr=run.stderr.decode(),fault=extra,original_inode=self.original_inode,
                source_sha256=hashlib.sha256(self.script.read_bytes()).hexdigest() if self.script.is_file() else None,
                fd_observations=self.fdlog.read_text() if self.fdlog.exists() else ''))+'\n')
        return run

    def check_success(self,run,label='OLD',args=(),stdin=b'',message='saved-first'):
        self.assertEqual(run.returncode,0,run.stderr);r=json.loads(run.stdout)
        self.assertEqual(r['argv'],[label,'/proc/self/fd/9',*args]);self.assertEqual(r['stdin'],stdin.hex());self.assertIsNone(r['fd9'])
        self.assertEqual((r['message'],r['path'],r['identity'],r['protocol']),(message,str(self.script),'demo.sh','shell-fd-v1'))
        return r

    def test_actual_shell_reads_long_tail_after_closing_fd9_preserves_arguments_stdin_and_identity(self):
        args=['','a b','literal$(do-not-run)','quote"and\'','--','你好'];data=b'{"prompt":"hello"}\nsecond\x00tail'
        for case in self.binaries:
            with self.subTest(build=case[0]):
                self.reset();self.assertGreater(self.script.stat().st_size,32768)
                self.check_success(self.invoke(case,args,data),args=args,stdin=data)

    def test_atomic_replace_at_actual_exec_keeps_original_source_and_original_config(self):
        for case in self.binaries:
            with self.subTest(build=case[0]):
                self.reset();self.check_success(self.invoke(case,extra={'FIXTURE_AT_EXEC':'rename'}))
                self.assertNotEqual(self.script.stat().st_ino,self.original_inode)
                observations=[json.loads(x) for x in self.fdlog.read_text().splitlines()]
                self.assertEqual(observations[0],dict(inode=self.original_inode,offset=0,cloexec=0))

    def test_explicit_self_call_uses_named_identity_and_loads_next_saved_config(self):
        for case in self.binaries:
            with self.subTest(build=case[0]):
                self.reset();self.check_success(self.invoke(case,['--reenter','next'],b'untouched',extra={'FIXTURE_AT_EXEC':'record'}),
                    args=['next'],stdin=b'untouched',message='saved-second')
                self.assertEqual(len(self.fdlog.read_text().splitlines()),2)
                self.reset();self.check_success(self.invoke(case,['--reenter','replacement'],extra={'FIXTURE_AT_EXEC':'rename'}),
                    label='NEW',args=['replacement'])

    def test_uninstrumented_helper_executes_actual_shell_and_keeps_stdin(self):
        for case in self.plain:
            self.reset();self.check_success(self.invoke(case,['plain'],b'plain stdin\n'),args=['plain'],stdin=b'plain stdin\n')

    def test_missing_store_keeps_original_noncreating_behavior(self):
        absent=self.work/'settings-held-aside'
        for case in self.binaries:
            self.reset();self.store.rename(absent)
            try:
                self.check_success(self.invoke(case,extra={'DEMO_MESSAGE':'inherited'}),message='inherited')
                self.assertFalse(self.store.exists())
            finally:absent.rename(self.store)

    def test_source_changes_during_overlay_refuse_before_exec(self):
        for case in self.binaries:
            for fault in ('rename','write'):
                with self.subTest(build=case[0],fault=fault):
                    self.reset();r=self.invoke(case,extra={'FIXTURE_DURING_OVERLAY':fault})
                    self.assertEqual(r.returncode,2,r.stderr);self.assertEqual(r.stdout,b'');self.assertFalse(self.fdlog.exists())

    def test_protocol_requires_exact_version_shell_and_first_close(self):
        for before,after in [('# LX06-EXEC: shell-fd-v1\n',''),('shell-fd-v1','shell-fd-v2'),
            ('# LX06-EXEC: shell-fd-v1\n','# LX06-EXEC: shell-fd-v1\n# LX06-EXEC: shell-fd-v1\n'),
            ('#!/bin/sh','#!/usr/bin/env sh'),('exec 9<&-','true\nexec 9<&-')]:
            for case in self.binaries:
                with self.subTest(build=case[0],replacement=after):
                    self.reset();self.script.write_text(self.script.read_text().replace(before,after,1))
                    self.assertEqual(self.invoke(case).returncode,2);self.assertFalse(self.fdlog.exists())

    def test_fd9_conflict_is_refused_without_clobbering_other_inherited_fd(self):
        for case in self.binaries:
            self.reset()
            with (self.work/'sentinel').open('w+b') as sentinel:
                sentinel.write(b'original sentinel');sentinel.flush();saved={}
                try:
                    for fd in (8,9):
                        try:saved[fd]=os.dup(fd)
                        except OSError:saved[fd]=None
                        os.dup2(sentinel.fileno(),fd)
                    self.assertEqual(self.invoke(case,pass_fds=(8,9)).returncode,2);self.assertFalse(self.fdlog.exists())
                    os.close(9);r=self.check_success(self.invoke(case,pass_fds=(8,)))
                    self.assertEqual(r['fd8'],os.fstat(sentinel.fileno()).st_ino)
                    sentinel.seek(0);self.assertEqual(sentinel.read(),b'original sentinel')
                finally:
                    for fd,backup in saved.items():
                        if backup is None:
                            try:os.close(fd)
                            except OSError:pass
                        else:os.dup2(backup,fd);os.close(backup)

    def test_source_permissions_nodes_and_argument_capacity_refuse(self):
        for mode in ('symlink','hardlink','fifo','writable','too-large','arguments','bytes'):
            for case in self.binaries:
                with self.subTest(build=case[0],mode=mode):
                    self.reset();args=[]
                    if mode=='symlink':self.script.unlink();self.script.symlink_to(self.replacement)
                    elif mode=='hardlink':os.link(self.script,self.work/'hardlink.sh')
                    elif mode=='fifo':self.script.unlink();os.mkfifo(self.script,0o600)
                    elif mode=='writable':self.script.chmod(0o722)
                    elif mode=='too-large':
                        with self.script.open('ab') as f:f.truncate(1024*1024+1)
                    elif mode=='arguments':args=['x']*129
                    elif mode=='bytes':args=['x'*65536]
                    self.assertEqual(self.invoke(case,args).returncode,2);self.assertFalse(self.fdlog.exists())

    def test_other_inherited_descriptors_do_not_let_internal_opens_occupy_reserved_fd9(self):
        for case in self.binaries:
            self.reset()
            with (self.work/'many-fds').open('w+b') as sentinel:
                saved={}
                try:
                    for fd in range(3,9):
                        try:saved[fd]=fcntl.fcntl(fd,fcntl.F_DUPFD_CLOEXEC,32)
                        except OSError:saved[fd]=None
                    for fd in range(3,9):os.dup2(sentinel.fileno(),fd)
                    r=self.check_success(self.invoke(case,pass_fds=tuple(range(3,9))))
                    self.assertEqual(r['fd8'],os.fstat(sentinel.fileno()).st_ino)
                finally:
                    for fd,backup in saved.items():
                        if backup is None:
                            try:os.close(fd)
                            except OSError:pass
                        else:os.dup2(backup,fd);os.close(backup)

    def test_exec_failure_is_127_and_releases_settings_lock(self):
        for case in self.binaries:
            self.reset();self.assertEqual(self.invoke(case,extra={'FIXTURE_AT_EXEC':'fail'}).returncode,127)
            with (self.store/'.lock').open('r+') as lock:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)

    def test_legacy_run_keeps_arbitrary_command_overlay(self):
        for case in self.binaries:
            self.reset();self.script.write_text(self.script.read_text().replace('# LX06-EXEC: shell-fd-v1\n',''))
            r=self.invoke(case,['/bin/sh','-c','printf "%s|%s" "$DEMO_MESSAGE" "$1"','fixed-zero','literal argument'],mode='run')
            self.assertEqual((r.returncode,r.stdout),(0,b'saved-first|literal argument'))

    def test_retained_inode_is_not_a_sealed_snapshot_against_postcheck_inplace_writer(self):
        for case in self.binaries:
            self.reset();self.check_success(self.invoke(case,extra={'FIXTURE_AT_EXEC':'write'}),label='NEW')
            self.assertEqual(self.script.stat().st_ino,self.original_inode)

if __name__=='__main__':unittest.main()

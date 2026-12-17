'''Real rmio -> original keeper -> original runner -> shell/script consumers.

Run this file as a script. It enters fresh mount/PID/network namespaces, mounts
its own /tmp, and selects an unused 32-UID block before any keeper is started.
Only test-generated namespace constants and fault/scheduling wrappers differ.
'''
import hashlib,importlib.util,json,os,shlex,shutil,subprocess,sys,tempfile,time,unittest
from pathlib import Path

HERE=Path(__file__).resolve().parent
INSTALLER=HERE.parents[2]
REPO=INSTALLER.parents[1]
REPORT=Path(os.environ.get('LX06_MODEL_FD_REPORT','/mnt/c/Users/developer/lx06-ai/codex-work/t283-A08-runtime-schema/docs/plan/t283-handoff/reports/A08-runtime-schema/model-fd-exec-1794873741902287944'))
BINDING=json.loads((REPORT/'binding.json').read_text())
BASE=Path(BINDING['base'])
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()

def free_uids():
    occupied=set()
    for p in Path('/proc').glob('[0-9]*/status'):
        try:
            for line in p.read_text().splitlines():
                if line.startswith('Uid:'):occupied.update(map(int,line.split()[1:]));break
        except (FileNotFoundError,ProcessLookupError,PermissionError):pass
    start=2000000+(time.time_ns()%10000)*32
    for value in range(start,start+32768,32):
        if not any(value<=uid<value+32 for uid in occupied):return value
    raise AssertionError('no private UID block available; no runtime started')

def module(path,name):
    spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m

class ModelScriptFD(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        assert os.environ.get('LX06_FD_INSIDE_NAMESPACE')=='1','Run this test file, not bare unittest import.'
        cls.uid_base=int(os.environ['LX06_FD_TEST_UID_BASE']);assert cls.uid_base>=2000000
        cls.evidence=REPORT/('consumer-'+str(time.time_ns()));cls.evidence.mkdir()
        cls.work=Path(tempfile.mkdtemp(prefix='lx06-model-fd-consumer-',dir='/var/tmp'));cls.work.chmod(0o755)
        namespaces={key:os.readlink('/proc/self/ns/'+key) for key in ('mnt','pid','net')}
        before=json.loads(os.environ['LX06_FD_PARENT_NAMESPACES']);assert all(namespaces[k]!=before[k] for k in before)
        (cls.evidence/'namespace.json').write_text(json.dumps(dict(before=before,current=namespaces,private_tmp=True,uid_base=cls.uid_base,uid_count=32,old_uid_range_not_used=[61000,61031],actual_device=False,runtime_authorized=False),indent=2)+'\n')
        cls.commands=[];cls.dependencies=[];cls.broad=[];cls.builds={};cls.daemons=[]
        original=REPORT.parent/'agents/account-structured/adapter-receipt-v1/main-source-inputs.json'
        cls.broad_names=[row['path'] for row in json.loads(original.read_text())];assert len(cls.broad_names)==733
        selected=os.environ.get('LX06_FD_TEST_BUILDS','original,candidate,candidate-nonroot').split(',')
        assert selected and len(set(selected))==len(selected) and all(n in ('original','candidate','candidate-nonroot') for n in selected)
        for name in selected:cls.build(name,BASE if name=='original' else REPO)
        cls.addClassCleanup(cls.cleanup)

    @classmethod
    def execute(cls,command,name,**kw):
        command=list(map(str,command));r=subprocess.run(command,capture_output=True,text=True,**kw)
        record=dict(name=name,command=command,exit_code=r.returncode,stdout=r.stdout,stderr=r.stderr)
        cls.commands.append(record);(cls.evidence/'commands.json').write_text(json.dumps(cls.commands,indent=2)+'\n')
        (cls.evidence/(name+'.log')).write_text(r.stdout+r.stderr)
        if r.returncode:raise AssertionError((name,r.returncode,r.stdout,r.stderr))
        return r.stdout

    @classmethod
    def guard(cls):
        for row in cls.broad:
            assert hashlib.sha256(Path(row['original']).read_bytes().replace(b'\r\n',b'\n')).hexdigest()==row['sha256'],('source drift',row['original'])

    @classmethod
    def capture_dependencies(cls,dep,obj,name):
        rows=[]
        for token in sorted(set(shlex.split(dep.read_text().replace('\\\n',' ').partition(':')[2]))):
            path=Path(token).resolve();digest=sha(path);dest=cls.evidence/'inputs'/digest;dest.parent.mkdir(exist_ok=True)
            if not dest.exists():shutil.copyfile(path,dest)
            rows.append(dict(path=str(path),sha256=digest,snapshot='inputs/'+digest))
        record=dict(name=name,object=str(obj),object_sha256=sha(obj),dependency_file=str(dep),dependencies=rows)
        cls.dependencies.append(record);(cls.evidence/'translation-units.json').write_text(json.dumps(cls.dependencies,indent=2)+'\n')
        saved=cls.evidence/'build-artifacts'/name;saved.mkdir(parents=True);shutil.copyfile(dep,saved/dep.name);shutil.copyfile(obj,saved/obj.name)

    @classmethod
    def build(cls,name,source):
        area=cls.work/name;area.mkdir(mode=0o755);root=area/'repo';shutil.copytree(source,root,ignore=shutil.ignore_patterns('.git','__pycache__','*.pyc'))
        original_rows=[]
        # Retain the SAME 733-entry broad owner snapshot, then supplement it
        # with the new common header/consumer sources and all actual MD inputs.
        names=set(cls.broad_names)
        names.update(('docs/plan/parallel-evidence/a/settings-draft/recognition-model-io.inc','kws/lx06-installer/runtime/common/script-exec-source-v1.h'))
        if source==REPO:names.update(str(p.relative_to(REPO)) for p in (Path(__file__),HERE/'shared/t283_model_script_fd_fixture.c'))
        for relative in sorted(names):
            original=source/relative
            if not original.is_file():
                assert relative not in cls.broad_names,relative;continue
            data=original.read_bytes().replace(b'\r\n',b'\n');digest=hashlib.sha256(data).hexdigest();dest=root/relative;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(data)
            snapshot=cls.evidence/'inputs'/digest;snapshot.parent.mkdir(exist_ok=True)
            if not snapshot.exists():snapshot.write_bytes(data)
            row=dict(build=name,path=relative,original=str(original),sha256=digest,snapshot='inputs/'+digest);cls.broad.append(row);original_rows.append(row)
        (cls.evidence/'broad-source-inputs.json').write_text(json.dumps(cls.broad,indent=2)+'\n')
        D=root/'docs/plan/parallel-evidence/a/settings-draft';WEB=root/'kws/lx06-installer/hooks/webd';ROB=WEB.parent/'robust'
        runtime=Path(tempfile.mkdtemp(prefix='lx06-fd-runtime-',dir='/tmp'));runtime.chmod(0o755)
        for part in ('apps','data','run','user','logs','uploads','bk','ext'):(runtime/part).mkdir(mode=0o755)
        for part in ('run','uploads','bk'):(runtime/part).chmod(0o700)
        (runtime/'data/autostart').write_text('on\n');(area/'meminfo').write_text('MemTotal: 131072 kB\nMemAvailable: 100000 kB\n')
        keeper=module(D/'prepare-keeper-stop-expected.py',name+'_stop').prepare(ROB/'keeper.c',runtime/'keeper-source')
        client=module(D/'prepare-keeper-instance.py',name+'_instance').prepare(ROB/'keeper_client.h',runtime/'client-source')
        for folder in (runtime/'keeper-source',runtime/'client-source'):
            p=folder/'keeper_client.h';raw=p.read_text();assert raw.count('#define LK_UID_BASE 61000')==1
            p.write_text(raw.replace('#define LK_UID_BASE 61000','#define LK_UID_BASE '+str(cls.uid_base)))
        keeper_copy=area/'keeper';client_copy=area/'client';shutil.copytree(runtime/'keeper-source',keeper_copy);shutil.copytree(runtime/'client-source',client_copy)
        text=(ROB/'keeper.c').read_text();audit=module(D/'audit-writers.py',name+'_audit');start=text.index('struct procinfo {')
        (area/'source-proc.generated.h').write_text(text[start:text.index('\n',start)]+'\n'+audit.function(text,'read_proc')+'\n')
        common=[f'-DLK_SOCKET="{runtime}/run/keeper.sock"',f'-DLX06_SCRIPT_POLICY_DIR="{runtime}/data"']
        kflags=[*common,'-DLK_TESTING',f'-DLK_TEST_ANCHOR="{runtime}"','-DLX06_KEEPER_STOP_EXPECTED_FIXTURE']
        for key,value in (('STATE','data/keeper'),('RUN','run'),('USER','user'),('LOG','logs'),('UPLOAD','uploads'),('BK','bk')):kflags.append(f'-DLK_{key}_DIR="{runtime}/{value}"')
        kflags.append(f'-DLK_MEMINFO="{area}/meminfo"')
        keeper_object=area/'keeper.o';dep=area/'keeper.d'
        cls.execute(['gcc','-O1','-g','-I'+str(ROB),*kflags,'-MD','-MF',dep,'-c',keeper_copy/'keeper-candidate.c','-o',keeper_object],name+'-keeper-compile')
        cls.capture_dependencies(dep,keeper_object,name+'-keeper')
        daemon=area/'keeper-candidate';cls.execute(['gcc',keeper_object,'-o',daemon],name+'-keeper-link')
        w=(WEB/'webd.c').read_text().replace('/data/lx06',str(runtime/'data'))
        anchor='#define APPPERSIST "'+str(runtime/'data')+'/apps"';assert w.count(anchor)==2;w=w.replace(anchor,'#define APPPERSIST "'+str(runtime/'apps')+'"',1)
        anchor='static struct lk_reply keeper_cached;';assert w.count(anchor)==1
        w=w.replace(anchor,'static int rmio_keeper_call(const struct lk_request *,struct lk_reply *,int);\n#define lk_call rmio_keeper_call\n'+anchor,1)
        for old,new in (('app-extension-runner.h','fd-runner.generated.h'),('app-extension-api.h','fd-api.generated.h')):
            raw=(WEB/old).read_text();generated=raw.replace('/tmp/lx06-extensions',str(runtime/'ext')).replace('/data/lx06/keeper',str(runtime/'data/keeper'))
            (WEB/new).write_text(generated);anchor='#include "'+old+'"';assert w.count(anchor)==1;w=w.replace(anchor,'#include "'+new+'"',1)
        anchor='#include "fd-api.generated.h"';w=w.replace(anchor,anchor+'\n#include "recognition-model-io.inc"',1)
        assert w.count('int main(void) {')==1;w=w.replace('int main(void) {','int fd_unused_webd_main(void) {',1)
        w+='\nint rmio_runner_main(int argc,char **argv){return webd_extension_main(argc,argv);}\n'
        generated=WEB/'fd-webd.generated.c';generated.write_text(w)
        flags=['-O1','-g','-ffunction-sections','-fdata-sections','-Werror=implicit-function-declaration','-I'+str(client_copy),'-I'+str(area),'-I'+str(D),'-I'+str(ROB),'-I'+str(root/'kws/lx06-installer/runtime/common'),'-DLX06_RECOGNITION_MODEL_IO_FIXTURE','-DLX06_KEEPER_INSTANCE_FIXTURE',f'-DLX06_SETTINGS_DIR="{runtime}/data/script-settings"',*common]
        objects=[]
        for label,path in (('adapter',generated),('consumer',HERE/'shared/t283_model_script_fd_fixture.c')):
            obj=area/(label+'.o');dep=area/(label+'.d');extra=[f'-DFD_RUNTIME="{runtime}"']
            cls.execute(['gcc',*flags,*extra,'-MD','-MF',dep,'-c',path,'-o',obj],name+'-'+label+'-compile');cls.capture_dependencies(dep,obj,name+'-'+label);objects.append(obj)
        binary=area/'consumer';cls.execute(['gcc',*objects,'-Wl,--gc-sections','-Wl,--wrap=execl,--wrap=execv,--wrap=open,--wrap=fork,--wrap=pread','-lm','-o',binary],name+'-consumer-link')
        saved=cls.evidence/'build-artifacts'/name;saved.mkdir(exist_ok=True)
        for path in (daemon,binary,generated):shutil.copyfile(path,saved/path.name)
        data=dict(name=name,root=str(root),runtime=str(runtime),binary=str(binary),binary_sha256=sha(binary),keeper_binary=str(daemon),keeper_sha256=sha(daemon),keeper_preparation=keeper,client_preparation=client,original_733_paths=len(cls.broad_names),generated_uid_base=cls.uid_base,namespace_only_uid_constant_change=True,runner_source_sha256=sha(source/'kws/lx06-installer/hooks/webd/app-extension-runner.h'))
        cls.builds[name]=data;(cls.evidence/'builds.json').write_text(json.dumps(cls.builds,indent=2)+'\n')
        cls.guard()

    @classmethod
    def start(cls,build):
        if 'process' in build:return
        log=(cls.evidence/(build['name']+'-daemon.log')).open('x')
        p=subprocess.Popen([build['keeper_binary'],'daemon'],stdout=log,stderr=log);build['process']=p;build['daemon_log']=log;cls.daemons.append(build)
        socket=Path(build['runtime'])/'run/keeper.sock'
        for _ in range(150):
            if socket.exists():break
            assert p.poll() is None,('keeper stopped',p.returncode);time.sleep(.02)
        assert socket.exists(),'owned keeper did not publish its socket'

    @classmethod
    def cleanup(cls):
        stopped=[]
        for b in cls.daemons:
            p=b['process'];p.terminate()
            try:p.wait(timeout=5)
            except subprocess.TimeoutExpired:p.kill();p.wait()
            b['daemon_log'].close();stopped.append(dict(name=b['name'],exit_code=p.returncode,reaped=not Path('/proc',str(p.pid)).exists()))
        (cls.evidence/'owned-daemons-stopped.json').write_text(json.dumps(stopped,indent=2)+'\n')

    def consume(self,build_name='candidate',marked=True,mode='normal',root_run=True,source_variant=''):
        cls=type(self);build=cls.builds[build_name];cls.start(build);R=Path(build['runtime']);case=cls.evidence/(self.id().split('.')[-1]+'-'+build_name+'-'+('marked' if marked else 'legacy')+'-'+mode+('-'+source_variant if source_variant else ''));case.mkdir()
        for name in ('script.jsonl','boundary.jsonl','helper.jsonl','control','sentinel'):
            p=R/name;p.write_text('sentinel' if name=='sentinel' else '');p.chmod(0o666)
        (R/'mode').write_text(mode)
        if (R/'occupied-result.json').exists():(R/'occupied-result.json').unlink()
        if (R/'read-failure.json').exists():(R/'read-failure.json').unlink()
        store=R/'data/script-settings';store.mkdir(mode=0o700,exist_ok=True)
        for name,data in (('.lock',''),('model.sh.json','{"setting":"saved"}')):
            p=store/name;p.write_text(data);p.chmod(0o600)
        schema=dict(version=1,title='Synthetic exact-source model',fields=[dict(name=n,label=n,type='textarea',maxBytes=2048) for n in ('request','prompt','response','invocation','status')]+[dict(name='setting',label='setting',type='text',env='FD_SETTING')],actions=[dict(id='account_status',label='Status',fields=['invocation'])]+[dict(id=n,label=n,fields=['request','prompt','invocation']) for n in ('intent','extract','understand')],structured=dict(version=1,request_field='request',prompt_field='prompt',response_field='response',invocation_field='invocation',status_action='account_status',status_field='status',logged_in_value='logged_in',actions=['intent','extract','understand']))
        helper=R/'helper.py';helper.write_text('''import json,os,pathlib,sys,time
R=pathlib.Path(__file__).parent
q=json.load(sys.stdin);values=q['values'];nonce=values['invocation'];mode=(R/'mode').read_text()
with (R/'helper.jsonl').open('a') as log:log.write(json.dumps(dict(label=sys.argv[1],argv=sys.argv[2:],request=q,uid=os.getuid(),protocol=os.environ.get('LX06_SCRIPT_EXEC_PROTOCOL'),path=os.environ.get('LX06_SCRIPT_PATH'),identity=os.environ.get('LX06_SCRIPT_ID')))+'\\n')
if q['action']=='account_status':event=dict(values=dict(status='logged_in',invocation=nonce))
else:
 if mode in ('deadline','cancel','revoke'):time.sleep(5)
 request=json.loads(values['request']);answer=dict(version=1,request_id=request['request_id'],scores=[dict(intent='demo.perform',score=.99)],intent='demo.perform',confidence=.99,fields=dict(query='on'))
 event=dict(values=dict(response=json.dumps(answer,separators=(',',':')),invocation='stale' if mode=='stale_nonce' else nonce))
print(json.dumps(event,separators=(',',':')),flush=True)
''');helper.chmod(0o755)
        def source(label):
            prefix='#!/bin/sh\n'+('# LX06-RUN: root\n' if root_run else '')+('# LX06-EXEC: shell-fd-v1\n' if marked else '')+'# LX06-EXTENSION-BEGIN\n# '+json.dumps(schema,separators=(',',':'))+'\n# LX06-EXTENSION-END\n'+('exec 9<&-\n' if marked else '')
            record=json.dumps(dict(label=label,action='%s'),separators=(',',':'))+chr(92)+'n'
            body='printf '+shlex.quote(record)+' "${2:-}" >> '+shlex.quote(str(R/'script.jsonl'))+chr(10)
            # Resume only this fixture's owner, after real shell source bytes
            # have run. This is a deterministic scheduling seam, not current bypass.
            body+='case "$(cat '+shlex.quote(str(R/'mode'))+')" in exec_rename|exec_write) read -r fd_owner < '+shlex.quote(str(R/'owner.pid'))+'; kill -CONT "$fd_owner";; esac\n'
            body+='exec /usr/bin/python3 '+shlex.quote(str(helper))+' '+label+' "$0" "$@"\n'
            return prefix+('# The real interpreter keeps reading its already opened source stream after inherited FD9 closes.\n'*600 if marked else '')+body
        for name,label in (('model.sh','OLD'),('next.sh','NEW')):
            p=R/'apps'/name
            if p.is_symlink():p.unlink()
            p.write_text(source(label));p.chmod(0o755);shutil.copyfile(p,case/(name+'.input'))
        # Added directed entrance cases only; default old consumers unchanged.
        selected=R/'apps/model.sh';peer=R/'apps/model-peer.sh'
        if peer.exists():peer.unlink()
        if source_variant=='hardlink':os.link(selected,peer)
        elif source_variant=='too_large':
            with selected.open('ab') as stream:stream.truncate(1024*1024+1)
        elif source_variant=='set_id':selected.chmod(0o4755)
        elif source_variant=='writable':selected.chmod(0o777)
        elif source_variant=='symlink':selected.unlink();selected.symlink_to(R/'apps/next.sh')
        elif source_variant:
            code=selected.read_text()
            edits={'duplicate_marker':('# LX06-EXEC: shell-fd-v1\n','# LX06-EXEC: shell-fd-v1\n# LX06-EXEC: shell-fd-v1\n'),
                   'unsupported_marker':('shell-fd-v1','shell-fd-v2'),
                   'wrong_shell':('#!/bin/sh','#!/usr/bin/env sh'),
                   'first_command':('exec 9<&-','true\nexec 9<&-')}
            old,new=edits[source_variant];assert old in code;selected.write_text(code.replace(old,new,1))
        original_inode=(R/'apps/model.sh').stat().st_ino
        result=None
        try:
            command=[build['binary'],'consume'];r=subprocess.run(command,capture_output=True,text=True,timeout=15)
            (case/'consumer.json').write_text(json.dumps(dict(command=command,exit_code=r.returncode,stdout=r.stdout,stderr=r.stderr,original_inode=original_inode),indent=2)+'\n')
            (case/'raw.txt').write_text(r.stdout+r.stderr);self.assertEqual(r.returncode,0,r.stdout+r.stderr)
            lines=r.stdout.splitlines();result=json.loads(lines[0]);result['response']=json.loads(lines[1]) if len(lines)>1 else None
            status=json.loads(cls.execute([build['keeper_binary'],'status'],case.name+'-keeper-status'))
            self.assertEqual((status['jobs'],status['safe_mode'],status['job']),(0,0,[]),status)
            self.assertEqual(result['starts'],result['reaped'],result);self.assertEqual(result['unknown'],0,result)
            cls.guard()
            return result,[json.loads(x) for x in (R/'script.jsonl').read_text().splitlines()],[json.loads(x) for x in (R/'helper.jsonl').read_text().splitlines()],case
        finally:
            for name in ('script.jsonl','boundary.jsonl','helper.jsonl','control','sentinel','occupied-result.json','read-failure.json'):
                if (R/name).exists():shutil.copyfile(R/name,case/name)
            if result:(case/'result.json').write_text(json.dumps(result,indent=2)+'\n')

    def test_original_path_reopen_counterexamples_preserved(self):
        for marked in (False,True):
            result,trace,helpers,_=self.consume('original',marked,'exec_rename')
            self.assertEqual(result['observe'],0);self.assertLess(result['invoke'],0)
            self.assertTrue(any(x['action']=='understand' and x['label']=='NEW' for x in trace),trace)

    def test_optin_same_fd_exec_rename_runs_original_then_current_rejects(self):
        result,trace,helpers,case=self.consume(mode='exec_rename')
        self.assertEqual(result['observe'],0);self.assertLess(result['invoke'],0)
        self.assertTrue(any(x['action']=='understand' and x['label']=='OLD' for x in trace),trace)
        self.assertFalse(any(x['action']=='understand' and x['label']=='NEW' for x in trace),trace)
        boundary=[json.loads(x) for x in (case/'boundary.jsonl').read_text().splitlines()]
        after=next(x for x in boundary if x['stage']=='postcheck-mutation');self.assertNotEqual(after['held_inode'],after['named_inode']);self.assertTrue(after['fd9_present'])

    def test_undeclared_legacy_path_semantics_unchanged(self):
        result,trace,helpers,_=self.consume(marked=False,mode='exec_rename')
        self.assertLess(result['invoke'],0);self.assertTrue(any(x['action']=='understand' and x['label']=='NEW' for x in trace),trace)

    def test_wrong_source_before_parse_and_same_inode_edit_before_exec_refuse(self):
        for mode in ('before_parse_rename','before_parse_write','after_parse_rename','after_parse_write'):
            result,trace,helpers,_=self.consume(mode=mode)
            self.assertEqual(result['observe'],0);self.assertLess(result['invoke'],0);self.assertFalse(any(x['action']=='understand' for x in trace),trace)

    def test_postcheck_same_inode_write_remains_unsealed_counterexample(self):
        result,trace,helpers,case=self.consume(mode='exec_write')
        self.assertLess(result['invoke'],0);self.assertTrue(any(x['action']=='understand' and x['label']=='NEW' for x in trace),trace)
        after=next(json.loads(x) for x in (case/'boundary.jsonl').read_text().splitlines() if json.loads(x)['stage']=='postcheck-mutation');self.assertEqual(after['held_inode'],after['named_inode'])

    def test_occupied_fd9_refused_and_caller_descriptor_preserved(self):
        result,trace,helpers,case=self.consume(mode='occupied_fd9')
        self.assertEqual(result['observe'],0);self.assertLess(result['invoke'],0);self.assertFalse(any(x['action']=='understand' for x in trace),trace)
        self.assertTrue(json.loads((case/'occupied-result.json').read_text())['preserved']);self.assertEqual((case/'sentinel').read_text(),'sentinel')

    def test_stdin_nonce_and_identity_survive_actual_script(self):
        result,trace,helpers,_=self.consume()
        self.assertEqual((result['observe'],result['invoke']),(0,0));self.assertGreater(result['size'],0)
        calls=[x for x in helpers if x['request']['action']=='understand'];self.assertEqual(len(calls),1);call=calls[0]
        self.assertEqual(call['request']['values']['prompt'],'system prompt');request=json.loads(call['request']['values']['request']);self.assertEqual(request['text'],'开灯')
        self.assertEqual(call['protocol'],'shell-fd-v1');self.assertEqual(call['identity'],'model.sh');self.assertEqual(call['argv'][0],'/proc/self/fd/9')
        self.assertEqual(len(call['request']['values']['invocation']),48)

    def test_root_owned_nonroot_script_keeps_original_isolated_uid(self):
        for marked in (False,True):
            result,trace,helpers,_=self.consume('candidate-nonroot',marked,root_run=False)
            self.assertEqual((result['observe'],result['invoke']),(0,0),result)
            self.assertTrue(all(x['uid']>=type(self).uid_base and x['uid']<type(self).uid_base+32 for x in helpers),helpers)

    def test_source_and_settings_current_invalidation_prevents_new_start(self):
        for mode in ('source_edit_before_invoke','settings_edit_before_invoke'):
            result,trace,helpers,_=self.consume(mode=mode)
            self.assertLess(result['invoke'],0);self.assertEqual(result['starts'],1);self.assertFalse(any(x['action']=='understand' for x in trace),trace)

    def test_original_nonce_cancellation_owner_current_and_deadline(self):
        for mode in ('stale_nonce','cancel','revoke','deadline'):
            result,trace,helpers,_=self.consume(mode=mode)
            self.assertEqual(result['observe'],0);self.assertLess(result['invoke'],0);self.assertEqual(result['size'],0)
            if mode=='deadline':self.assertLessEqual(result['elapsed_ms'],700)

    def test_source_protocol_read_failure_refuses_before_original_start(self):
        for mode in ('contract_read_error','contract_read_eof'):
            with self.subTest(mode=mode):
                result,trace,helpers,case=self.consume(mode=mode)
                self.assertTrue((case/'read-failure.json').is_file())
                self.assertLess(result['observe'],0,result);self.assertEqual(result['starts'],0,result)
                self.assertFalse(trace,trace);self.assertFalse(helpers,helpers)

    def test_explicit_contract_and_source_permissions_refuse_without_legacy_fallback(self):
        for variant in ('duplicate_marker','unsupported_marker','wrong_shell','first_command',
                        'hardlink','too_large','set_id','writable','symlink'):
            with self.subTest(variant=variant):
                result,trace,helpers,_=self.consume(source_variant=variant)
                self.assertLess(result['observe'],0,result);self.assertEqual(result['starts'],0,result)
                self.assertFalse(trace,trace);self.assertFalse(helpers,helpers)
        # Original Web app_regular also rejects hardlinks before START;
        # the unchanged legacy path must preserve that existing permission gate.
        result,trace,helpers,_=self.consume(marked=False,source_variant='hardlink')
        self.assertLess(result['observe'],0,result);self.assertEqual(result['starts'],0,result)
        self.assertFalse(trace,trace);self.assertFalse(helpers,helpers)

if __name__=='__main__':
    if '--inside' not in sys.argv:
        namespaces={key:os.readlink('/proc/self/ns/'+key) for key in ('mnt','pid','net')}
        env={**os.environ,'LX06_FD_INSIDE_NAMESPACE':'1','LX06_FD_TEST_UID_BASE':str(free_uids()),'LX06_FD_PARENT_NAMESPACES':json.dumps(namespaces),'PYTHONDONTWRITEBYTECODE':'1'}
        raise SystemExit(subprocess.run(['unshare','--mount','--pid','--net','--fork','--mount-proc',sys.executable,str(Path(__file__).resolve()),'--inside',*sys.argv[1:]],env=env).returncode)
    sys.argv.remove('--inside')
    subprocess.run(['mount','--make-rprivate','/'],check=True)
    subprocess.run(['mount','-t','tmpfs','-o','mode=1777,size=64m','tmpfs','/tmp'],check=True)
    unittest.main()

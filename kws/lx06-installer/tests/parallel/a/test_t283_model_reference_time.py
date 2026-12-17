"""Model reference time through the original request/HTTP/TLS consumers.

The synchronized clock implementation is unchanged; only its two Linux
query symbols are redirected to deterministic kernel samples. TLS, request
serialization, model owner, parser, date deferral and source gates are real.
"""
import datetime
import hashlib
import http.server
import importlib.util
import json
import os
from pathlib import Path
import shlex
import shutil
import ssl
import subprocess
import threading
import tempfile
import unittest

class ModelReferenceTime(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        root=Path(__file__).resolve().parents[5]
        cls.temp=tempfile.TemporaryDirectory(prefix='model-reference-',dir='/var/tmp')
        cls.addClassCleanup(cls.temp.cleanup);cls.work=Path(cls.temp.name)
        fs=subprocess.check_output(['stat','-f','-c','%T',str(cls.work)],text=True).strip()
        if fs not in ('tmpfs','ext2/ext3','ext4'):raise AssertionError('Linux filesystem required')
        generator=root/'kws/lx06-installer/scripts/bridge-generator/recognition_preparation_draft.py'
        spec=importlib.util.spec_from_file_location('model_reference_stage',generator)
        module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);module.stage(cls,root)
        common=root/'kws/lx06-installer/runtime/common'
        adapter=root/'kws/lx06-installer/runtime/model-adapter'
        fixture=Path(__file__).parent/'shared/t283_model_reference_time_fixture.c'
        source=str(common/'system-clock.c')
        macros=['LX06_SETTINGS_DRAFT_FIXTURE','LX06_REV11_UPLOAD_FIXTURE','LX06_REV11_DECLARATION_FIXTURE','LX06_REV12_DECLARATION_FIXTURE',
                'LX06_REV12_RUNTIME_FIXTURE','LX06_REV12_RECOGNITION_FIXTURE','LX06_PARAMETER_PREPARATION_FIXTURE',
                'LX06_RECOGNITION_MODEL_FIXTURE','LX06_TEST_FIXTURE_ONLY','LX06_REV11_TEMPLATE_FIXTURE',
                'LX06_REV12_EXPRESSION_FIXTURE']
        flags=['-std=c11','-O2','-Wall','-Wextra','-Werror','-Wno-unused-function','-Wno-unused-parameter',
               '-Wno-misleading-indentation','-Wno-sign-compare','-ffunction-sections','-fdata-sections',*['-D'+m for m in macros]]
        draft=root/'docs/plan/parallel-evidence/a/settings-draft'
        flags+=['-I'+str(p) for p in (cls.work,draft,draft.parent/'wt1-draft',common,
                  root/'kws/lx06-installer/hooks/webd',root/'kws/lx06-installer/hooks/xiaoai')]
        flags+=['-I'+str(adapter),'-DLX06_MODEL_HTTP_OWNED_FIXTURE','-DLX06_MODEL_HTTP_LIBRARY']
        cls.executables=[];cls.evidence=[]
        for name,extra in [('native',[]),('sanitized',['-O1','-g','-fsanitize=address,undefined',
                             '-fno-omit-frame-pointer','-fno-pie','-no-pie'])]:
            obj=cls.work/('clock-'+name+'.o')
            command=['gcc',*flags,*extra,'-Dclock_gettime=mc_clock_gettime','-Dadjtimex=mc_adjtimex',
                     '-c',source,'-o',str(obj)]
            cls.compile(command)
            target=cls.work/('reference-'+name)
            sources=[str(cls.work/'ctl-config.c'),str(cls.work/'dispatch-draft.c'),str(fixture),str(adapter/'model-http.c')]
            command=['gcc',*flags,*extra,*sources,str(obj),'-Wl,--gc-sections','-lm','-ldl','-o',str(target)]
            cls.compile(command)
            cls.executables.append((name,target))
            deps=subprocess.run(['gcc',*flags,*sources,'-M','-MT','model-reference'],capture_output=True,text=True,timeout=60)
            if deps.returncode:raise AssertionError(deps.stderr)
            paths={Path(s) for line in deps.stdout.replace('\\\n',' ').splitlines()
                   for s in shlex.split(line.partition(':')[2])}
            paths.update([common/'system-clock.c',common/'system-clock.h'])
            closure={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(paths)}
            (cls.work/('reference-'+name+'-dependencies.json')).write_text(json.dumps(closure,indent=2)+'\n')
        cls.cert=cls.work/'reference-cert.pem';cls.key=cls.work/'reference-key.pem'
        result=subprocess.run(['openssl','req','-x509','-newkey','rsa:2048','-nodes','-days','1',
            '-subj','/CN=SYNTHETIC MODEL CLOCK','-addext','subjectAltName=IP:127.0.0.1',
            '-keyout',str(cls.key),'-out',str(cls.cert)],capture_output=True,text=True,timeout=30)
        if result.returncode:raise AssertionError(result.stderr)
        report=os.environ.get('LX06_MODEL_REFERENCE_REPORT')
        if report:
            Path(report).mkdir(parents=True,exist_ok=True)
            (Path(report)/'build.json').write_text(json.dumps({'work':str(cls.work),'commands':cls.evidence},indent=2)+'\n')
            shutil.copytree(cls.work,Path(report)/'build-files')

    @classmethod
    def compile(cls,command):
        result=subprocess.run(command,capture_output=True,text=True,timeout=180)
        cls.evidence.append(dict(command=command,exit_code=result.returncode,stdout=result.stdout,stderr=result.stderr))
        if result.returncode:raise AssertionError(result.stdout+result.stderr)

    def exercise(self,mode):
        for kind,binary in self.executables:
            with self.subTest(mode=mode,kind=kind):
                requests=[];errors=[]
                class Peer(http.server.BaseHTTPRequestHandler):
                    def log_message(self,*args):pass
                    def do_POST(self):
                        try:
                            body=json.loads(self.rfile.read(int(self.headers['Content-Length'])))
                            self.server.test.assertEqual(body['model'],'SYNTHETIC')
                            self.server.test.assertFalse(body['stream'])
                            request=json.loads(body['messages'][1]['content']);requests.append(request)
                            response=dict(version=1,request_id=request['request_id'],intent='demo.perform',confidence=.95,
                                          fields=dict(query='2026-11-13' if mode=='date' else 'on'))
                            if mode=='reply' and len(requests)==1:response['fields']={}
                            if request['task']!='extract':response['scores']=[dict(intent='demo.perform',score=.95)]
                            envelope=dict(choices=[dict(index=0,finish_reason='stop',message=dict(role='assistant',
                                          content=json.dumps(response,separators=(',',':'))))])
                            encoded=json.dumps(envelope).encode()
                            self.send_response(200);self.send_header('Content-Type','application/json')
                            self.send_header('Content-Length',str(len(encoded)));self.end_headers();self.wfile.write(encoded)
                        except Exception as error:
                            errors.append(repr(error));self.close_connection=True
                server=http.server.ThreadingHTTPServer(('127.0.0.1',0),Peer);server.test=self
                ctx=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER);ctx.load_cert_chain(self.cert,self.key)
                server.socket=ctx.wrap_socket(server.socket,server_side=True)
                thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
                try:
                    run=subprocess.run([str(binary),'https://127.0.0.1:'+str(server.server_port)+'/model',str(self.cert),mode],
                         capture_output=True,text=True,timeout=30,env={**os.environ,
                         'ASAN_OPTIONS':'detect_leaks=1:halt_on_error=1','UBSAN_OPTIONS':'halt_on_error=1:print_stacktrace=1'})
                finally:
                    server.shutdown();server.server_close();thread.join(5)
                record=dict(mode=mode,kind=kind,exit_code=run.returncode,stdout=run.stdout,stderr=run.stderr,requests=requests,errors=errors)
                report=os.environ.get('LX06_MODEL_REFERENCE_REPORT')
                if report:(Path(report)/(mode+'-'+kind+'.json')).write_text(json.dumps(record,ensure_ascii=False,indent=2)+'\n')
                self.assertEqual(run.returncode,0,run.stdout+run.stderr)
                self.assertFalse(errors)
                count=5 if mode in ('loss','jump','rollback') else 3 if mode=='reply' else 1 if mode in ('cancel','revoke','budget') else 2
                self.assertEqual(len(requests),count)
                self.assertEqual(len({request['request_id'] for request in requests}),count)
                for i,request in enumerate(requests):
                    self.assertEqual(request['timezone'],'Asia/Shanghai')
                    self.assertEqual(request['task'],'extract' if mode=='reply' and i==1 else 'understand')
                    null=i==0 or mode=='absent' or (mode in ('loss','jump','rollback') and i in (2,3)) or (mode=='preflight-loss' and i==1)
                    if null:self.assertIsNone(request['reference_time'])
                    else:
                        base=1794499199 if mode=='rollover' else 1794445620
                        shift=60 if mode=='preflight-fresh' and i>=1 else 3600 if mode=='jump' and i>=2 else 0
                        expected=datetime.datetime.fromtimestamp(base+i+shift,datetime.timezone(datetime.timedelta(hours=8))).isoformat()
                        self.assertEqual(request['reference_time'],expected)
                print('model reference consumer='+json.dumps({k:record[k] for k in ('mode','kind','exit_code','stdout')}),flush=True)

    def test_original_tls_request_across_new_chains_and_extract(self):
        for mode in ('continuous','reply','rollover','absent'):self.exercise(mode)

    def test_sync_loss_wall_jump_and_monotonic_rollback_require_new_baseline(self):
        for mode in ('loss','jump','rollback'):self.exercise(mode)

    def test_preflight_point_of_use_and_cancel_source_budget_gates(self):
        for mode in ('preflight-fresh','preflight-loss','cancel','revoke','budget'):self.exercise(mode)

    def test_trusted_time_does_not_grant_model_date_execution(self):
        self.exercise('date')


if __name__=='__main__':unittest.main()

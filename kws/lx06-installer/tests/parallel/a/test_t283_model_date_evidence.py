"""Complete single missing-date answers through original TLS/PP owners.

No alternate intent or command matcher: initial and mixed text stays missing.
Only the entire reply value, with ASCII SP/HT/CR/LF trim, can be normalized.
"""
import hashlib,http.server,importlib.util,json,os,shlex,shutil,ssl,subprocess,tempfile,threading,unittest
from pathlib import Path
import test_t283_model_reference_time as original

class ModelDateEvidence(unittest.TestCase):
    compile=classmethod(original.ModelReferenceTime.compile.__func__)

    @classmethod
    def setUpClass(cls):
        root=Path(__file__).resolve().parents[5]
        cls.temp=tempfile.TemporaryDirectory(prefix='model-date-',dir='/var/tmp')
        cls.addClassCleanup(cls.temp.cleanup);cls.work=Path(cls.temp.name)
        fs=subprocess.check_output(['stat','-f','-c','%T',str(cls.work)],text=True).strip()
        if fs not in ('tmpfs','ext2/ext3','ext4'):raise AssertionError('Linux filesystem required')
        generator=root/'kws/lx06-installer/scripts/bridge-generator/recognition_preparation_draft.py'
        spec=importlib.util.spec_from_file_location('date_preparation_stage',generator)
        module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);module.stage(cls,root)
        common=root/'kws/lx06-installer/runtime/common';adapter=root/'kws/lx06-installer/runtime/model-adapter'
        draft=root/'docs/plan/parallel-evidence/a/settings-draft'
        macros=['LX06_SETTINGS_DRAFT_FIXTURE','LX06_REV11_UPLOAD_FIXTURE','LX06_REV11_DECLARATION_FIXTURE',
                'LX06_REV12_DECLARATION_FIXTURE','LX06_REV12_RUNTIME_FIXTURE','LX06_REV12_RECOGNITION_FIXTURE',
                'LX06_PARAMETER_PREPARATION_FIXTURE','LX06_RECOGNITION_MODEL_FIXTURE','LX06_TEST_FIXTURE_ONLY',
                'LX06_REV11_TEMPLATE_FIXTURE','LX06_REV12_EXPRESSION_FIXTURE','LX06_MODEL_HTTP_OWNED_FIXTURE','LX06_MODEL_HTTP_LIBRARY']
        flags=['-std=c11','-O2','-Wall','-Wextra','-Werror','-Wno-unused-function','-Wno-unused-parameter',
               '-Wno-misleading-indentation','-Wno-sign-compare','-ffunction-sections','-fdata-sections','-fstack-usage',*['-D'+m for m in macros]]
        flags+=['-I'+str(p) for p in (cls.work,draft,draft.parent/'wt1-draft',common,
                   root/'kws/lx06-installer/hooks/webd',root/'kws/lx06-installer/hooks/xiaoai',adapter)]
        fixture=Path(__file__).parent/'shared/t283_model_date_evidence_fixture.c'
        sources=[cls.work/'ctl-config.c',cls.work/'dispatch-draft.c',fixture,adapter/'model-http.c',common/'system-clock.c']
        cls.executables=[];cls.evidence=[]
        for name,extra in [('native',[]),('sanitized',['-O1','-g','-fsanitize=address,undefined','-fno-omit-frame-pointer','-fno-pie','-no-pie'])]:
            objects=[];closure={};compiled=[]
            for i,source in enumerate(sources):
                obj=cls.work/f'{name}-{i}.o';dep=obj.with_suffix('.d')
                redirect=['-Dclock_gettime=mc_clock_gettime','-Dadjtimex=mc_adjtimex'] if source.name=='system-clock.c' else []
                command=['gcc',*flags,*extra,*redirect,'-MD','-MF',str(dep),'-c',str(source),'-o',str(obj)]
                cls.compile(command);objects.append(obj)
                paths=[Path(p) for p in shlex.split(dep.read_text().replace('\\\n',' ').partition(':')[2])]
                for p in paths:
                    digest=hashlib.sha256(p.read_bytes()).hexdigest();closure[str(p)]=digest
                    target=cls.work/'inputs'/digest;target.parent.mkdir(exist_ok=True)
                    if not target.exists():shutil.copyfile(p,target)
                compiled.append(dict(source=str(source),dependency_file=str(dep),object=str(obj),object_sha256=hashlib.sha256(obj.read_bytes()).hexdigest(),inputs=len(paths)))
            target=cls.work/('reference-'+name)
            cls.compile(['gcc',*extra,*map(str,objects),'-Wl,--gc-sections','-lm','-ldl','-o',str(target)])
            cls.executables.append((name,target))
            (cls.work/f'{name}-dependencies.json').write_text(json.dumps(closure,indent=2)+'\n')
            (cls.work/f'{name}-objects.json').write_text(json.dumps(compiled,indent=2)+'\n')
        cls.cert=cls.work/'date-cert.pem';cls.key=cls.work/'date-key.pem'
        result=subprocess.run(['openssl','req','-x509','-newkey','rsa:2048','-nodes','-days','1','-subj','/CN=SYNTHETIC MODEL DATE',
            '-addext','subjectAltName=IP:127.0.0.1','-keyout',str(cls.key),'-out',str(cls.cert)],capture_output=True,text=True,timeout=30)
        if result.returncode:raise AssertionError(result.stderr)
        report=os.environ.get('LX06_MODEL_REFERENCE_REPORT')
        if report:
            Path(report).mkdir(parents=True,exist_ok=True)
            (Path(report)/'build.json').write_text(json.dumps({'work':str(cls.work),'commands':cls.evidence},indent=2)+'\n')
            shutil.copytree(cls.work,Path(report)/'build-files')

    def exercise(self,text,value,accepted=True,mode='normal',wall=1794445620):
        for kind,binary in self.executables:
            with self.subTest(text=text,value=value,mode=mode,kind=kind):
                requests=[];errors=[]
                class Peer(http.server.BaseHTTPRequestHandler):
                    def log_message(self,*args):pass
                    def do_POST(self):
                        try:
                            envelope=json.loads(self.rfile.read(int(self.headers['Content-Length'])))
                            self.server.test.assertEqual(envelope['model'],'SYNTHETIC')
                            body=json.loads(envelope['messages'][1]['content']);requests.append(body)
                            self.server.test.assertEqual(body['timezone'],'Asia/Shanghai')
                            reply=body['task']=='extract';fields={'query':value if reply else '2026-11-13'}
                            if mode=='multi':fields['other']=value if reply else '2026-11-14'
                            else:fields['note']='changed' if reply else 'keep'
                            if reply:
                                self.server.test.assertEqual(body['text'],text)
                                self.server.test.assertEqual(set(body['fields_schema']),{'query','other'} if mode=='multi' else {'query'})
                            response=dict(version=1,request_id=body['request_id'],intent='demo.perform',confidence=.95,fields=fields)
                            if not reply:response['scores']=[dict(intent='demo.perform',score=.95)]
                            answer=json.dumps({'choices':[{'index':0,'finish_reason':'stop','message':{'role':'assistant','content':json.dumps(response)}}]}).encode()
                            self.send_response(200);self.send_header('Content-Type','application/json');self.send_header('Content-Length',str(len(answer)))
                            self.end_headers();self.wfile.write(answer)
                        except Exception as e:errors.append(repr(e));self.close_connection=True
                server=http.server.HTTPServer(('127.0.0.1',0),Peer);server.test=self
                context=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER);context.load_cert_chain(str(self.cert),str(self.key))
                server.socket=context.wrap_socket(server.socket,server_side=True)
                thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
                command=[str(binary),f'https://127.0.0.1:{server.server_address[1]}/v1/chat/completions',str(self.cert),mode,text,value,str(wall),'1' if accepted else '0']
                try:
                    run=subprocess.run(command,capture_output=True,text=True,timeout=30,env={**os.environ,
                        'ASAN_OPTIONS':'detect_leaks=1:halt_on_error=1','UBSAN_OPTIONS':'halt_on_error=1:print_stacktrace=1'})
                finally:server.shutdown();thread.join(5);server.server_close()
                result=dict(command=command,exit_code=run.returncode,stdout=run.stdout,stderr=run.stderr,requests=requests,errors=errors)
                report=os.environ.get('LX06_MODEL_REFERENCE_REPORT')
                if report:
                    target=Path(report)/('date-'+hashlib.sha256(json.dumps([kind,text,value,mode,wall]).encode()).hexdigest()[:20]+'.json')
                    target.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
                self.assertFalse(errors,errors);self.assertEqual(run.returncode,0,run.stdout+run.stderr)
                self.assertIn('PASS original missing-only single-date reply',run.stdout)
                count=1 if mode in ('cancel','revoke','budget') else 3 if mode=='initial-trusted' else 2
                self.assertEqual(len(requests),count)
                self.assertIsNone(requests[0]['reference_time'])
                if mode in ('absent','date-loss','date-jump','date-rollback'):
                    self.assertTrue(all(x['reference_time'] is None for x in requests))
                elif count>1:self.assertIsNotNone(requests[-1]['reference_time'])
                if count>1:self.assertEqual(requests[-1]['task'],'extract')

    def test_complete_supported_date_answer_reaches_original_one_shot_export(self):
        for text,value in [('2026-11-13','2026-11-13'),('2026年11月13日','2026-11-13'),
                           ('2026年1月3号','2026-01-03'),('今天','2026-11-12'),('明天','2026-11-13'),
                           ('后天','2026-11-14'),(' \t明天\r\n','2026-11-13')]:self.exercise(text,value)

    def test_mixed_text_ambiguous_unsupported_and_invented_values_exhaust_original_reply(self):
        for text,value in [('明天','2026-11-14'),('安排日期','2026-11-13'),('安排2026-11-13','2026-11-13'),
                           ('明天或下周五','2026-11-13'),('明天或者后天','2026-11-13'),
                           ('2026-11-13和2026-11-14','2026-11-13'),('11月13日','2026-11-13'),
                           ('大后天','2026-11-15'),('2026-02-30','2026-11-13'),('明天。','2026-11-13'),
                           ('\u3000明天','2026-11-13'),('不是明天','2026-11-13')]:self.exercise(text,value,False)
        self.exercise('明天','2026-11-13',False,mode='multi')

    def test_frozen_request_calendar_rollover_and_leap_day(self):
        self.exercise('明天','2026-11-14',wall=1794499199)
        self.exercise('明天','2028-02-29',wall=1835341200)
        self.exercise('后天','2028-03-01',wall=1835341200)
        self.exercise('明天','2026-11-13',mode='frozen')

    def test_absent_untrusted_clock_and_canceled_owner_never_export_date(self):
        for mode in ('absent','date-loss','date-jump','date-rollback','cancel','revoke','budget'):
            self.exercise('明天','2026-11-13',False,mode)

    def test_initial_trusted_mixed_request_still_needs_original_missing_only_reply(self):
        self.exercise('明天','2026-11-13',mode='initial-trusted')

    def test_invalid_gregorian_model_value_still_refuses(self):
        for value in ('2026-02-30','0000-01-01','2026-13-01','2026-11-00'):
            self.exercise('明天',value,False)

if __name__=='__main__':unittest.main()

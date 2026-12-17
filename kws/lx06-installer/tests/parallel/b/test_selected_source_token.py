"""Actual original source/TLS lifetime token consumers; no runtime registration."""
import ctypes as C
import hashlib,json,os,shlex,shutil,subprocess,sys,time,unittest
from pathlib import Path
import test_t283_accepted_profile as original
tls=original.tls

class SourceToken(original.SelectedSource):
    @classmethod
    def setUpClass(cls):
        cls.input_rows=[];cls.unit_rows=[];cls.sequence=0
        super().setUpClass()
        P,U,I=C.c_void_p,C.c_uint64,C.c_int
        cls.lib.st_fork_current.argtypes=[P]
        if hasattr(cls.lib,'st_token'):
            cls.lib.st_token.argtypes=[P,U,U];cls.lib.st_token.restype=P
            cls.lib.st_inspect.argtypes=[P,P,I,I];cls.lib.st_inspect.restype=C.c_int64
            cls.lib.st_token_free.argtypes=[P,P,I];cls.lib.st_fork_token.argtypes=[P,P]
            cls.lib.st_source_fd.argtypes=[P,I];cls.lib.st_exhaust_incarnations.argtypes=[]
            cls.lib.t15_transport_closed.argtypes=[P,U,U]
            cls.lib.st_reload.argtypes=[P,C.c_char_p,U]

    @classmethod
    def run_compile(cls, command, **kw):
        command=list(map(str,command));command=[str(Path(__file__).parent/'shared/selected_source_token_fixture.c') if x.endswith('/shared/t283_accepted_profile_fixture.c') else x for x in command]
        sources=[x for x in command if x.endswith('.c') and Path(x).is_file()]
        if command[0]=='gcc' and sources and '-c' not in command:
            objects=[];output=command[command.index('-o')+1]
            compile_args=[];skip=False
            for x in command[1:]:
                if skip:skip=False;continue
                if x=='-o':skip=True;continue
                if x in sources or x.endswith('.o') or x=='-shared' or x.startswith(('-Wl,','-l')):continue
                compile_args.append(x)
            for source in sources:
                cls.sequence+=1;obj=Path(output).parent/('st-unit-'+str(cls.sequence)+'.o')
                cls.run_compile(['gcc',*compile_args,'-c',source,'-o',str(obj)],**kw);objects.append(str(obj))
            at=min(command.index(x) for x in sources);command=[x for x in command if x not in sources];command[at:at]=objects
        dep=None
        if command[0]=='gcc' and '-c' in command:
            output=Path(command[command.index('-o')+1]);dep=output.with_suffix('.d');command+=['-MD','-MF',str(dep)]
            if os.environ.get('LX06_SOURCE_TOKEN_UBSAN')=='1':command+=['-fsanitize=undefined','-fno-sanitize-recover=all','-g']
        elif command[0]=='gcc' and os.environ.get('LX06_SOURCE_TOKEN_UBSAN')=='1':command+=['-fsanitize=undefined','-fno-sanitize-recover=all']
        result=subprocess.run(command,capture_output=True,text=True,timeout=120,**kw);cls.commands.append(dict(command=command,exit_code=result.returncode,stdout=result.stdout,stderr=result.stderr))
        report=Path(os.environ['LX06_SOURCE_TOKEN_REPORT']);report.mkdir(exist_ok=True,parents=True);(report/'commands.json').write_text(json.dumps(cls.commands,indent=2)+'\n')
        if result.returncode:raise AssertionError(result.stdout+result.stderr)
        if command[0]=='gcc' and '-o' in command and dep is None:
            target=Path(command[command.index('-o')+1]);digest=hashlib.sha256(target.read_bytes()).hexdigest();dest=report/'linked'/digest;dest.parent.mkdir(exist_ok=True);shutil.copyfile(target,dest)
            records=json.loads((report/'links.json').read_text()) if (report/'links.json').exists() else [];records.append(dict(command=command,sha256=digest,snapshot='linked/'+digest));(report/'links.json').write_text(json.dumps(records,indent=2)+'\n')
        if dep:
            dependencies=[]
            for x in shlex.split(dep.read_text().replace('\\\n',' ').partition(':')[2]):
                q=Path(x).resolve();digest=hashlib.sha256(q.read_bytes()).hexdigest();dest=report/'inputs'/digest;dest.parent.mkdir(exist_ok=True)
                if not dest.exists():shutil.copyfile(q,dest)
                dependencies.append(dict(path=str(q),sha256=digest,snapshot='inputs/'+digest))
            target=Path(command[command.index('-o')+1]);digest=hashlib.sha256(target.read_bytes()).hexdigest();shutil.copyfile(target,report/(str(len(cls.unit_rows))+'-'+target.name));shutil.copyfile(dep,report/(str(len(cls.unit_rows))+'-'+dep.name));cls.unit_rows.append(dict(command=command,object_sha256=digest,dependencies=dependencies));(report/'units.json').write_text(json.dumps(cls.unit_rows,indent=2)+'\n')

    def setUp(self):
        super().setUp();self.tokens=[];self.addCleanup(self.cleanup_tokens)
    def cleanup_tokens(self):
        for token in self.tokens:self.assertEqual(self.lib.st_token_free(self.f,token,0),0)
        self.tokens=[]
    def token(self):
        token=self.lib.st_token(self.f,self.run,self.epoch);self.assertTrue(token);self.tokens.append(token);return token
    def observe(self,token):return tuple(self.lib.st_inspect(self.f,token,key,0) for key in range(12))
    def drop(self,token):
        self.assertEqual(self.lib.st_token_free(self.f,token,0),0);self.tokens.remove(token)
    def test_fork_inherited_original_source_cannot_claim_current(self):
        self.live();token=self.token();before=self.observe(token)
        self.assertEqual(self.lib.st_fork_current(self.f),0,'inherited same-address original source must refuse in child process')
        self.assertEqual(self.lib.st_fork_token(self.f,token),1)
        self.assertEqual(self.observe(token),before);self.assertEqual(self.lib.t15_get(self.f,4),1)
    def test_real_tls_capture_and_exact_retired_descriptor_lifetimes(self):
        self.live();a=self.token();b=self.token();x=self.observe(a);y=self.observe(b)
        self.assertEqual(x[:5],(1,0,1,1,1));self.assertEqual(x[8:12],(1,7,os.getpid(),1))
        self.assertGreater(x[5],0);self.assertGreater(x[6],x[5]);self.assertGreater(x[7],x[6]);self.assertGreater(y[7],x[7])
        self.assertEqual(x[5:7],y[5:7]);self.assertEqual(self.lib.st_inspect(self.f,a,0,1),-1)
        self.assertEqual(self.lib.st_token_free(self.f,a,1),-1);self.assertEqual(self.observe(a),x)
        descriptors=[self.lib.st_source_fd(self.f,i) for i in range(11)]
        self.lib.t15_close(self.f,1,7)
        self.assertEqual(self.lib.t15_transport_closed(self.f,1,7),1)
        self.assertEqual(self.observe(a)[:5],(0,1,0,1,2))
        with self.assertRaises(OSError):os.fstat(descriptors[10])
        for fd in descriptors[:10]:os.fstat(fd)
        self.assertEqual(self.lib.t15_source_close(self.f),0)
        self.assertEqual(self.observe(a)[:5],(0,1,0,2,2))
        for fd in descriptors[:10]:
            with self.assertRaises(OSError):os.fstat(fd)
        self.assertEqual(self.observe(b)[:5],(0,1,0,2,2))
    def test_invalid_source_and_transport_retirement_preserve_unknown_holds(self):
        def work(peer,conn):
            _,frame=tls.read_ws(conn);peer.frames.put((2,frame));command=json.loads(frame[48:])['command_id']
            conn.sendall(tls.ws(tls.wire(6,dict(command_id=command,task_id='retained-task',state='started'),generation=5)))
            while not peer.stop.wait(.02):pass
        peer=self.live(work);token=self.token()
        raw=tls.encoded(tls.envelope('doubao.search',params={'query':'nonempty actual request'}))
        self.assertEqual(self.lib.t15_send(self.f,1,7,raw,len(raw)),1);self.wait(lambda event:event==2)
        self.assertEqual(self.lib.t15_get(self.f,2),1);self.assertEqual(self.lib.t15_get(self.f,3),0)
        original=self.script.read_bytes();self.script.write_bytes(original+b'\n# observed new source bytes\n')
        self.assertEqual(self.observe(token)[:5],(0,0,1,1,1))
        self.script.write_bytes(original)
        self.assertEqual(self.observe(token)[0],0)
        self.lib.t15_close(self.f,1,7)
        self.assertEqual(self.lib.t15_transport_closed(self.f,1,7),1)
        self.assertEqual(self.observe(token)[:5],(0,1,1,1,1))
        self.assertEqual(self.lib.t15_source_close(self.f),-1)
        for key in (2,4):self.assertEqual(self.lib.t15_get(self.f,key),1)
        self.drop(token)
        for key in (2,4):self.assertEqual(self.lib.t15_get(self.f,key),1)
        self.assertEqual(self.lib.t15_source_close(self.f),-1)
        _,frame=peer.frames.get(timeout=1);self.assertEqual(json.loads(frame[48:])['params']['query'],'nonempty actual request')
    def test_source_descriptor_close_error_remains_unknown(self):
        self.live();token=self.token();self.lib.t15_close(self.f,1,7)
        fd=self.lib.st_source_fd(self.f,0);os.close(fd)
        self.assertEqual(self.lib.t15_source_close(self.f),0)
        self.assertEqual(self.observe(token)[:5],(0,1,-1,-1,2))
    def test_same_address_identical_source_reload_never_revives_old_token(self):
        caps=json.loads((original.COMMON/'caps.fixture.json').read_bytes());caps['features'].append('session.command_id');caps['apps'][0]['app']='doubao'
        class Twice(tls.Peer):
            def run(peer):
                for _ in range(2):
                    if not peer.stop.is_set():super(Twice,peer).run()
        def exchange(peer,conn):
            _,frame=tls.read_ws(conn);peer.frames.put((2,frame));epoch=json.loads(frame[48:])['epoch']
            conn.sendall(tls.ws(tls.wire(32,caps,epoch=epoch)))
            while not peer.stop.is_set():
                conn.settimeout(.05)
                try:
                    if not conn.recv(1):return
                except TimeoutError:continue
        peer=Twice(self,handler=exchange);self.peers.append(peer);self.seed(peer)
        self.assertEqual(self.start(),1);self.wait(lambda event:event==1);old=self.token();before=self.observe(old)
        self.lib.t15_close(self.f,1,7);self.assertEqual(self.lib.t15_source_close(self.f),0)
        retired=self.observe(old);self.assertEqual(retired[:5],(0,1,0,2,2))
        self.assertEqual(self.lib.st_reload(self.f,os.fsencode(self.root),2),0)
        self.assertEqual(self.select(run=2,epoch=8),1)
        self.assertEqual(self.start(run=2,epoch=8,caps=tls.envelope(epoch=8)),1);self.wait(lambda event:event==1)
        fresh=self.token();after=self.observe(fresh)
        self.assertEqual(after[:5],(1,0,1,1,1));self.assertGreater(after[5],before[5]);self.assertGreater(after[6],before[6]);self.assertEqual(after[11],2)
        self.assertEqual(self.observe(old),retired)
        for path,data in self.before.items():self.assertEqual(path.read_bytes(),data)

    def test_zz_incarnation_exhaustion_refuses_without_releasing_incumbent(self):
        self.live();token=self.token();before=self.observe(token)
        self.assertEqual(self.lib.st_exhaust_incarnations(),0)
        self.assertFalse(self.lib.st_token(self.f,1,7));self.assertEqual(self.observe(token),before)
        self.assertEqual(self.lib.t15_get(self.f,4),1);self.assertEqual(self.lib.t15_source_close(self.f),-1)

if __name__=='__main__':unittest.main()

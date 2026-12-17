"""Typed two-file entry through original normal source/parser/CA/lock code.

No original main or fixture ownership bypass is used. The parent owns actual
normal main/worker TLS/K6 integration; these cases exercise the changed source.
"""
import hashlib,importlib.util,json,os,subprocess,tempfile,unittest
from pathlib import Path
INSTALLER=Path(__file__).resolve().parents[3]
CORE=INSTALLER/'runtime/dialogue-core'
class EntrySource(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.work=Path(tempfile.mkdtemp(prefix='lx06-entry-source-',dir='/var/tmp'))
        cls.commands=[]
        (INSTALLER/'build').mkdir(exist_ok=True)
        cls.output=INSTALLER/'build'/('t16-entry-'+cls.work.name);cls.output.mkdir()
        spec=importlib.util.spec_from_file_location('original_normal_recipe',CORE/'build.py');recipe=importlib.util.module_from_spec(spec);spec.loader.exec_module(recipe)
        _,flags=recipe.phone_sources(cls.output)
        stage=cls.output/'phone-source';cls.stage=stage
        cls.cert,cls.key=cls.work/'cert.pem',cls.work/'key.pem'
        cls.command(['openssl','req','-x509','-newkey','rsa:2048','-nodes','-days','1','-subj','/CN=normal source test','-addext','subjectAltName=IP:127.0.0.1','-keyout',cls.key,'-out',cls.cert])
        pub=subprocess.run(['openssl','x509','-in',cls.cert,'-pubkey','-noout'],check=True,capture_output=True).stdout
        der=subprocess.run(['openssl','pkey','-pubin','-outform','DER'],input=pub,check=True,capture_output=True).stdout;cls.pin=hashlib.sha256(der).hexdigest()
        sources=[stage/n for n in ('ctl-config.c','bridge-view.c','declaration-reader.c','dispatch-draft.c','extension-objects.c','schedule-hash.c')]
        sources += [INSTALLER/'runtime/common/unicode-nfc.c',INSTALLER/'hooks/unified/dropbear-2017.75/libtomcrypt/src/hashes/sha2/sha256.c',Path(__file__).parent/'shared/t16_entry_source_consumer.c']
        common=['gcc','-std=c11','-O1','-g','-Wall','-Wextra','-Werror','-Wno-unused-function',*flags,*map(str,sources),'-lm','-lssl','-lcrypto']
        cls.binary=cls.work/'normal-source';cls.command([*common,'-o',cls.binary])
        cls.sanitized=cls.work/'normal-source-asan';cls.command([*common,'-fsanitize=address,undefined','-fno-sanitize-recover=all','-fno-omit-frame-pointer','-fno-pie','-no-pie','-o',cls.sanitized])
        (cls.work/'source-pins.json').write_text(json.dumps({str(s):hashlib.sha256(s.read_bytes()).hexdigest() for s in sources},indent=2))
    @classmethod
    def command(cls,command,**kw):
        command=list(map(str,command));p=subprocess.run(command,capture_output=True,text=True,timeout=120,**kw)
        cls.commands.append(dict(command=command,exit_code=p.returncode,stdout=p.stdout,stderr=p.stderr));(cls.work/'commands.json').write_text(json.dumps(cls.commands,indent=2))
        if p.returncode:raise AssertionError(p.stdout+p.stderr)
        return p
    @classmethod
    def tearDownClass(cls):print('ENTRY_SOURCE_EVIDENCE='+str(cls.work))
    def seed(self,legacy=False,script_mode=0o755,settings_mode=0o600):
        case=self.work/(self.id().split('.')[-1]);case.mkdir(mode=0o700)
        apps=case/'apps';apps.mkdir(mode=0o755);settings=case/'script-settings';settings.mkdir(mode=0o700)
        (settings/'.lock').touch(mode=0o600)
        fields=[dict(name=n,label=n,type='password' if n=='token' else 'text',maxBytes=2048) for n in ('host','port','ca_file','token','spki','phone_allowlist','speaker_allowlist')]
        schema=dict(version=1,title='normal source',fields=fields,actions=[dict(id='save',label='save',fields=[v['name'] for v in fields])])
        source=apps/'entry.sh';source.write_text('#!/bin/sh\n# LX06-AUDIO-MODE: phone-bridge\n# LX06-BRIDGE-PROTO: 2.0\n# LX06-PHONE-APPS: doubao\n# LX06-LOCALWAKEUP: on\n# LX06-OFFICIALWAKEUP: on\n# LX06-LOCAL-CHANNEL: normal selection\n# 小爱通道唤醒词: official selection\n# LX06-DOUBAO-AUDIO: mic=close,speaker=open,ring=close\n# LX06-EXTENSION-BEGIN\n# '+json.dumps(schema)+'\n# LX06-EXTENSION-END\nexit 2\n');source.chmod(script_mode)
        record=settings/'entry.sh.json';record.write_text(json.dumps(dict(host='127.0.0.1',port='18765',ca_file=str(self.cert),token='synthetic_token_'+'x'*32,spki=self.pin,phone_allowlist='phone-one',speaker_allowlist='speaker-one')));record.chmod(settings_mode)
        if legacy:
            flows=case/'flows';flows.mkdir(mode=0o700)
            carrier=flows/'real.json';carrier.write_text(json.dumps(dict(version=1,flows=[dict(name='controlled-flow',steps=[dict(id='s0',action='doubao.call.status',params={})])])));carrier.chmod(0o600)
        self.case=case;self.original={p:p.read_bytes() for p in case.rglob('*') if p.is_file()};return case
    def invoke(self,case,mode,sanitized=False):
        self.command([self.sanitized if sanitized else self.binary,case,str(mode)],env={**os.environ,'ASAN_OPTIONS':'detect_leaks=1:halt_on_error=1','UBSAN_OPTIONS':'halt_on_error=1'})
    def test_real_deployed_two_file_entry_match_hold_release_without_carrier(self):
        case=self.seed();self.invoke(case,1)
        self.assertFalse((case/'flows').exists());self.assertFalse((case/'bridge-flows').exists())
        for p,b in self.original.items():self.assertEqual(p.read_bytes(),b)
    def test_entry_original_source_lifecycle_sanitizers(self):
        case=self.seed();self.invoke(case,1,True)
        self.assertFalse((case/'flows').exists())
    def test_original_private_flow_and_carrier_observer_still_work(self):
        case=self.seed(legacy=True,script_mode=0o600);self.invoke(case,4)
        for p,b in self.original.items():self.assertEqual(p.read_bytes(),b)
    def test_original_flow_lifecycle_sanitizers(self):
        case=self.seed(legacy=True,script_mode=0o600);self.invoke(case,4,True)
    def test_other_writable_deployed_source_refuses(self):self.invoke(self.seed(script_mode=0o777),2)
    def test_nonprivate_settings_refuses(self):self.invoke(self.seed(settings_mode=0o644),2)
    def test_entire_retained_source_change_refuses(self):self.invoke(self.seed(),3)

if __name__=='__main__':unittest.main()

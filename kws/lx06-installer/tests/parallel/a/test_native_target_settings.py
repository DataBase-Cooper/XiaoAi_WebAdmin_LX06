"""Real normal C joint module, actual directory/source/settings/binding files.

Only path constants point to this private host sandbox. No fixture permission,
allocator, writer, audit or filesystem fault hook replaces product behavior.
"""
import ctypes as C,fcntl,hashlib,json,os,shutil,subprocess,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[5]
INSTALLER=ROOT/'kws/lx06-installer'
GATE=C.CFUNCTYPE(C.c_int,C.c_void_p)
class Receipt(C.Structure):
    _fields_=[(n,C.c_int) for n in ('settings_result','required','attempted','binding_result','release_failed')]
class Profile(C.Structure):
    _fields_=[('host',C.c_char*129),('ca_file',C.c_char*2049),('token',C.c_char*129),('spki',C.c_char*65),('port',C.c_uint),('phone_allowlist',C.c_char*2049),('speaker_allowlist',C.c_char*2049)]

class NativeJoint(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base=Path(tempfile.mkdtemp(prefix='lx06-native-joint-',dir='/var/tmp'))
        cls.data=cls.base/'data';cls.apps=cls.data/'apps';cls.uploads=cls.base/'uploads';cls.wake=cls.base/'wake';cls.locks=cls.base/'locks';cls.settings=cls.data/'script-settings'
        for d in (cls.data,cls.apps,cls.uploads,cls.wake,cls.locks,cls.settings):d.mkdir(mode=0o700)
        cls.libfile=cls.base/'normal-native.so'
        paths=dict(APP_TARGET_PERSIST=cls.apps,APP_TARGET_PERSIST_PARENT=cls.data,APP_TARGET_UPLOAD=cls.uploads,APP_TARGET_UPLOAD_PARENT=cls.base,APP_TARGET_META=cls.data,APP_TARGET_META_PARENT=cls.base,APP_TARGET_WAKE=cls.wake,APP_TARGET_LOCKS=cls.locks,LX06_SETTINGS_DIR=cls.settings)
        native=INSTALLER/'hooks/webd/native-settings'
        sources=[INSTALLER/'hooks/webd/app-target-settings.c',INSTALLER/'runtime/doubao/src/json.c',*[native/name for name in ('ctl-config.c','bridge-view.c','declaration-reader.c')]]
        cls.command=['gcc','-std=c11','-O1','-g','-Wall','-Wextra','-Werror','-Wno-unused-function','-Wno-misleading-indentation','-Wno-sign-compare','-shared','-fPIC','-Wl,-z,defs','-DLX06_NATIVE_TARGET_SETTINGS=1','-I'+str(native),'-I'+str(INSTALLER/'runtime/doubao/src'),*[f'-D{k}="{v}"' for k,v in paths.items()],*map(str,sources),'-lm','-o',str(cls.libfile)]
        q=subprocess.run(cls.command,text=True,capture_output=True)
        (cls.base/'build.json').write_text(json.dumps(dict(command=cls.command,exit_code=q.returncode,stdout=q.stdout,stderr=q.stderr),indent=2))
        if q.returncode:raise AssertionError(q.stdout+q.stderr)
        cls.lib=C.CDLL(str(cls.libfile))
        cls.lib.app_target_settings_supported.argtypes=[C.c_int]
        cls.lib.app_target_settings_load.argtypes=[C.c_int,C.c_int,C.c_char_p,GATE,C.c_void_p,C.POINTER(C.c_void_p),C.c_void_p]
        cls.lib.app_target_settings_save_connection.argtypes=[C.c_int,C.c_int,C.c_char_p,C.c_void_p,C.c_char_p,C.c_size_t,GATE,C.c_void_p,C.POINTER(C.c_void_p),C.POINTER(Receipt)]
        cls.lib.recognition_target_view_close.argtypes=[C.c_void_p]
        cls.lib.recognition_target_profile_borrow.argtypes=[C.c_void_p,C.c_int,C.POINTER(Profile)]
        cls.lib.recognition_target_profile_current.argtypes=[C.c_void_p,C.c_int]
        cls.lib.recognition_target_profile_release.argtypes=[C.c_void_p]
        cls.results=[]

    @classmethod
    def tearDownClass(cls):
        (cls.base/'results.json').write_text(json.dumps(cls.results,indent=2))
        print('NATIVE_JOINT_EVIDENCE='+str(cls.base))

    def write(self,path,data,mode=0o600):
        path.write_bytes(data.encode() if isinstance(data,str) else data);path.chmod(mode)
    def setUp(self):
        for directory in (self.apps,self.uploads,self.wake,self.locks,self.settings):
            for path in directory.iterdir():path.unlink()
        self.write(self.settings/'.lock',b'');self.write(self.locks/'lx06-ww-mutate.lock',b'')
        self.write(self.wake/'wakeword.conf',b'');self.write(self.wake/'official_xiaoai',b'1');self.write(self.wake/'official_bind',b'')
        self.script=self.apps/'target.sh';self.record=self.settings/'target.sh.json'
        self.connection=dict(host='127.0.0.1',port='18765',ca_file='/data/lx06/trust/phone.pem',spki='1'*64,token='synthetic_token_'+'x'*32,phone_allowlist='phone-one',speaker_allowlist='speaker-one')
        fields=[dict(name=n,label=n,type='password' if n=='token' else 'text',maxBytes=2048) for n in self.connection]
        fields.append(dict(name='ordinary',label='ordinary',type='text',default='script default'))
        schema=dict(version=1,title='normal settings',fields=fields,actions=[dict(id='save',label='save',fields=list(self.connection)+['ordinary'])])
        self.source='#!/bin/sh\n# LX06-AUDIO-MODE: phone-bridge\n# LX06-BRIDGE-PROTO: 2.0\n# LX06-PHONE-APPS: doubao\n# LX06-EXIT-DOUBAO: end normal\n# LX06-LOCAL-CHANNEL: normal target\n# 小爱通道唤醒词: official target\n# LX06-RECOGNITION-FIELD: recognition_settings\n# LX06-EXTENSION-BEGIN\n# '+json.dumps(schema)+'\n# LX06-EXTENSION-END\nexit 2\n'
        self.write(self.script,self.source);self.scripts=os.open(self.apps,os.O_RDONLY|os.O_DIRECTORY);self.fd=os.open(self.script,os.O_RDONLY)
        self.handles=[];self.calls=0
        @GATE
        def gate(ctx):self.calls+=1;return 0
        self.gate=gate
    def tearDown(self):
        for h in self.handles:self.lib.recognition_target_view_close(h)
        os.close(self.fd);os.close(self.scripts)
    def load(self,gate=None):
        h=C.c_void_p();public=C.create_string_buffer(8193)
        rc=self.lib.app_target_settings_load(self.scripts,self.fd,b'target.sh',gate or self.gate,None,C.byref(h),public)
        if h.value:self.handles.append(h)
        return rc,h,json.loads(public.value) if public.value else None
    def save(self,loaded,values,gate=None):
        body=json.dumps(values).encode();saved=C.c_void_p();receipt=Receipt(-9,-9,-9,-9,-9)
        rc=self.lib.app_target_settings_save_connection(self.scripts,self.fd,b'target.sh',loaded,body,len(body),gate or self.gate,None,C.byref(saved),C.byref(receipt))
        if saved.value:self.handles.append(saved)
        return rc,saved,dict((n,getattr(receipt,n)) for n,_ in receipt._fields_)
    def test_real_first_saved_profile_and_private_public_projection(self):
        self.assertEqual(self.lib.app_target_settings_supported(self.fd),1)
        rc,loaded,public=self.load();self.assertEqual(rc,0);self.assertEqual(public,{})
        rc,saved,receipt=self.save(loaded,self.connection);self.assertEqual(rc,0,receipt)
        self.assertEqual(json.loads(self.record.read_bytes()),self.connection)
        profile=Profile();self.assertEqual(self.lib.recognition_target_profile_borrow(saved,self.scripts,C.byref(profile)),0)
        self.assertEqual(profile.host,b'127.0.0.1');self.assertEqual(profile.token,self.connection['token'].encode());self.assertEqual(profile.port,18765)
        self.assertEqual(self.lib.recognition_target_profile_current(saved,self.scripts),0)
        self.lib.recognition_target_profile_release(saved)
        self.assertNotEqual(self.save(loaded,dict(host='127.0.0.2'))[0],0)
        rc,again,public=self.load();self.assertEqual(rc,0);self.assertNotIn('token',public);self.assertNotIn('ordinary',public)
        self.assertEqual(public,dict((k,v) for k,v in self.connection.items() if k!='token'))
        self.results.append(dict(case=self.id(),record_exact=True,profile_exact=True,private_token_not_public=True,source_unchanged=self.script.read_text()==self.source))
    def test_actual_partial_unbind_keeps_settings_and_original_binding(self):
        original=dict(self.connection,recognition_settings=json.dumps(dict(channels=dict(official=dict(mode='off')))),opaque='kept')
        self.write(self.record,json.dumps(original));self.write(self.wake/'official_bind','target.sh\n')
        self.write(self.wake/'official_bind.tmp','occupied original\n')
        rc,loaded,_=self.load();self.assertEqual(rc,0)
        rc,saved,receipt=self.save(loaded,dict(host='127.0.0.2'));self.assertEqual(rc,2,receipt);self.assertFalse(saved.value)
        self.assertEqual(json.loads(self.record.read_bytes())['host'],'127.0.0.2')
        self.assertEqual((self.wake/'official_bind').read_bytes(),b'target.sh\n');self.assertEqual((self.wake/'official_bind.tmp').read_bytes(),b'occupied original\n')
        self.assertEqual(receipt['required'],1);self.assertEqual(receipt['attempted'],1)
        self.assertNotEqual(self.save(loaded,dict(host='127.0.0.3'))[0],0)
        self.results.append(dict(case=self.id(),rc=rc,receipt=receipt,settings_committed=True,binding_unchanged=True,automatic_retry=False))
    def test_source_change_and_busy_lock_refuse_without_second_writer(self):
        self.write(self.record,json.dumps(dict(self.connection,opaque='kept')));before=self.record.read_bytes()
        rc,loaded,_=self.load();self.assertEqual(rc,0)
        with (self.settings/'.lock').open('rb') as lock:
            fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
            rc,_,_=self.save(loaded,dict(host='127.0.0.2'));self.assertLess(rc,0)
        self.assertEqual(self.record.read_bytes(),before)
        rc,loaded,_=self.load();self.assertEqual(rc,0)
        with self.script.open('ab') as source:source.write(b'# source changed\n')
        self.assertLess(self.save(loaded,dict(host='127.0.0.2'))[0],0);self.assertEqual(self.record.read_bytes(),before)
    def test_actual_peer_catalog_rejects_malformed_executable(self):
        self.write(self.apps/'peer.sh',b'\x7fELFnot a declaration')
        rc,loaded,_=self.load();self.assertLess(rc,0);self.assertFalse(loaded.value);self.assertFalse(self.record.exists())
    def test_blank_password_and_unknown_fields_preserved_in_one_joint_save(self):
        original=dict(self.connection,opaque='preserve bytes',ordinary='stored ordinary')
        self.write(self.record,json.dumps(original));rc,loaded,public=self.load();self.assertEqual(rc,0);self.assertEqual(public['ordinary'],'stored ordinary')
        rc,saved,_=self.save(loaded,dict(token='',host='127.0.0.2'));self.assertEqual(rc,0)
        actual=json.loads(self.record.read_bytes());self.assertEqual(actual['token'],original['token']);self.assertEqual(actual['opaque'],original['opaque']);self.assertEqual(actual['ordinary'],original['ordinary'])
    def test_actual_peer_channel_collision_is_refused_by_native_catalog(self):
        self.write(self.apps/'peer.sh',self.source)
        rc,loaded,_=self.load();self.assertLess(rc,0);self.assertFalse(loaded.value);self.assertFalse(self.record.exists())
    def test_actual_stock_protected_phrase_is_refused_by_original_matcher(self):
        self.write(self.script,self.source.replace('official target','小爱同学'))
        rc,loaded,_=self.load();self.assertLess(rc,0);self.assertFalse(loaded.value);self.assertFalse(self.record.exists())
    def test_native_address_undefined_and_leak_sanitized_joint_consumer(self):
        driver=self.base/'normal-consumer.c'
        driver.write_text(r"""#define _GNU_SOURCE
#include "app-target-settings.h"
#include "token-sync-profile.h"
#include <assert.h>
#include <fcntl.h>
#include <stdio.h>
#include <string.h>
#include <unistd.h>
static int gate(void *ctx){(void)ctx;return 0;}
int main(int argc,char **argv){
 assert(argc==2);int scripts=open(argv[1],O_RDONLY|O_DIRECTORY|O_CLOEXEC);assert(scripts>=0);
 int source=openat(scripts,"target.sh",O_RDONLY|O_CLOEXEC);assert(source>=0);
 struct rtv_snapshot *loaded=NULL,*saved=NULL;char public_values[8193];struct rec_unbind_receipt receipt;
 assert(app_target_settings_supported(source)==1);
 assert(!app_target_settings_load(scripts,source,"target.sh",gate,NULL,&loaded,public_values));
 assert(!strcmp(public_values,"{}"));
 const char *body="{\"host\":\"127.0.0.1\",\"port\":\"18765\",\"ca_file\":\"/data/lx06/trust/phone.pem\",\"spki\":\"1111111111111111111111111111111111111111111111111111111111111111\",\"token\":\"synthetic_token_xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx\",\"phone_allowlist\":\"phone-one\",\"speaker_allowlist\":\"speaker-one\"}";
 assert(!app_target_settings_save_connection(scripts,source,"target.sh",loaded,body,strlen(body),gate,NULL,&saved,&receipt));
 struct ts_profile profile;assert(!recognition_target_profile_borrow(saved,scripts,&profile));
 assert(!strcmp(profile.host,"127.0.0.1")&&profile.port==18765);
 assert(!strcmp(profile.token,"synthetic_token_xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx"));
 assert(!recognition_target_profile_current(saved,scripts));recognition_target_profile_release(saved);
 recognition_target_view_close(loaded);recognition_target_view_close(saved);close(source);close(scripts);
 puts("normal joint: exact source/load/save/profile/release");return 0;
}
""")
        command=[x for x in self.command if x not in ('-shared','-fPIC','-Wl,-z,defs')]
        command[-1]=str(self.base/'normal-consumer-asan')
        command[1:1]=['-fsanitize=address,undefined','-fno-sanitize-recover=all','-fno-omit-frame-pointer','-fno-pie','-no-pie','-I'+str(INSTALLER/'hooks/webd')]
        command.insert(command.index('-lm'),str(driver))
        built=subprocess.run(command,text=True,capture_output=True)
        self.assertEqual(built.returncode,0,built.stderr)
        ran=subprocess.run([command[-1],str(self.apps)],text=True,capture_output=True,env={**os.environ,'ASAN_OPTIONS':'detect_leaks=1:halt_on_error=1','UBSAN_OPTIONS':'halt_on_error=1'})
        (self.base/'sanitized-consumer.json').write_text(json.dumps(dict(command=command,build_exit=built.returncode,build_stderr=built.stderr,exit_code=ran.returncode,stdout=ran.stdout,stderr=ran.stderr),indent=2))
        self.assertEqual(ran.returncode,0,ran.stdout+ran.stderr)
    def test_declared_policy_field_is_source_scoped_across_actual_peers(self):
        peer=self.apps/'peer.sh'
        self.write(peer,self.source.replace('recognition_settings','peer_recognition').replace('normal target','peer local').replace('official target','peer official'))
        peer_record=self.settings/'peer.sh.json'
        raw=json.dumps(dict(peer_recognition=json.dumps(dict(channels=dict(official=dict(mode='off')))),recognition_settings='opaque unbound field'))
        self.write(peer_record,raw)
        rc,loaded,_=self.load();self.assertEqual(rc,0)
        self.assertEqual(self.save(loaded,self.connection)[0],0);self.assertEqual(peer_record.read_text(),raw)
    def test_complete_late_schema_uses_same_saved_profile_source(self):
        self.write(self.script,self.source.replace('#!/bin/sh\n','#!/bin/sh\n'+'# padding\n'*2000))
        self.assertEqual(self.lib.app_target_settings_supported(self.fd),1)
        rc,loaded,_=self.load();self.assertEqual(rc,0)
        rc,saved,_=self.save(loaded,self.connection);self.assertEqual(rc,0)
        profile=Profile();self.assertEqual(self.lib.recognition_target_profile_borrow(saved,self.scripts,C.byref(profile)),0)
        self.assertEqual(profile.token,self.connection['token'].encode());self.lib.recognition_target_profile_release(saved)
    def test_source_without_explicit_policy_binding_keeps_legacy_route(self):
        self.write(self.script,self.source.replace('# LX06-RECOGNITION-FIELD: recognition_settings\n',''))
        self.assertEqual(self.lib.app_target_settings_supported(self.fd),0)

if __name__=='__main__':unittest.main()

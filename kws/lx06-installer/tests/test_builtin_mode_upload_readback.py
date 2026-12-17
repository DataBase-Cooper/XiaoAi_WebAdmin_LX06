"""Offline production upload and action bodies with synthetic keeper/storage.

Run in a private Linux mount/network namespace on POSIX scratch. Upload never
runs the script; the stub keeper executes only the generated --web-action save.
"""
import json
import os
from pathlib import Path
import subprocess
import tempfile
import time
import unittest

from test_builtin_mode_full_chain import C, ROOT, build
from test_greeting_upload_handler_red import PREFIX


class UploadReadback(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory(prefix='mode-upload-')
        cls.p = Path(cls.tmp.name)
        cls.store = cls.p/'store'
        cls.helper = cls.p/'settings'
        tool = cls.p/'tool'
        subprocess.run(['gcc','-O2',f'-DLX06_SETTINGS_DIR="{cls.store}"',str(ROOT/'runtime/model-adapter/script-settings.c'),'-o',str(cls.helper)],check=True)
        subprocess.run(['gcc','-O2',str(ROOT/'runtime/model-adapter/model-tool.c'),'-lcrypto','-o',str(tool)],check=True)
        build(cls.p/'generated')
        cls.tool=tool
        prefix=PREFIX.replace('return strcmp(s,"fixture.sh")==0;', 'return !strcmp(s,"chatgpt_account.sh")||!strcmp(s,"grok_account.sh");')
        old='static int app_copy_from_tmp(int d,const char *n,size_t len){char b[256];int f=openat(AT_FDCWD,"tmp/fixture.sh",O_RDONLY);if(f<0||len>sizeof b)return -1;ssize_t r=read(f,b,len);close(f);return r==(ssize_t)len?app_atomic(d,n,b,len,0755):-1;}'
        new='static int app_copy_from_tmp(int d,const char*n,size_t len){char p[200];snprintf(p,sizeof p,"tmp/%s",n);int f=open(p,O_RDONLY);char*b=malloc(len);if(f<0||!b)return -1;ssize_t r=read(f,b,len);close(f);int rc=r==(ssize_t)len?app_atomic(d,n,b,len,0755):-1;free(b);return rc;}'
        assert old in prefix
        prefix=prefix.replace(old,new)
        source=(ROOT/'hooks/webd/webd.c').read_text(encoding='utf8')
        upload=source[source.index('static void h_apps_upload('):source.index('static int app_log_open(')]
        main=r'''
int main(int argc,char**argv){if(argc!=3)return 2;FILE*f=fopen(argv[2],"rb");if(!f)return 3;fseek(f,0,SEEK_END);long n=ftell(f);rewind(f);char*b=malloc(n+512);int h=snprintf(b,n+512,"--testboundary\r\nContent-Disposition: form-data; name=\"file\"; filename=\"%s\"\r\n\r\n",argv[1]);if(fread(b+h,1,n,f)!=(size_t)n)return 4;fclose(f);int z=snprintf(b+h+n,512,"\r\n--testboundary--\r\n");h_apps_upload(0,"",b,h+n+z,"");free(b);printf("%d\n",status);return status==200?0:1;}
'''
        (cls.p/'upload.c').write_text(prefix+upload+main)
        subprocess.run(['gcc','-O2',str(cls.p/'upload.c'),'-o',str(cls.p/'upload')],check=True)
        api=(ROOT/'hooks/webd/app-extension-api.h').read_text(encoding='utf8')
        handler=api[api.index('static void h_extension_action('):api.index('/* Uninstall stops')]
        c=C.replace('return !strcmp(n,"chatgpt_account.sh");','return !strcmp(n,"chatgpt_account.sh")||!strcmp(n,"grok_account.sh");')
        c=c.replace('static int ext_running(const char*n){(void)n;return 0;}','static int ext_running(const char*n){(void)n;return access(FIXTURE "/busy",F_OK)==0;}')
        needle='if(!child){char p[512];'
        assert needle in c
        c=c.replace(needle, 'if(!child){if(getenv("GATE")){int gate=open(FIXTURE "/busy",O_CREAT|O_WRONLY,0600);if(gate<0)_exit(92);close(gate);int i;for(i=0;i<500&&access(FIXTURE "/release",F_OK);i++)usleep(10000);if(i==500)_exit(93);}char p[512];')
        main=r'''int main(int argc,char**argv){if(argc!=2)return 2;h_extension_action(1,"",argv[1]);int status=0;if(child>0){if(waitpid(child,&status,0)<0)return 3;unlink(FIXTURE "/busy");if(!WIFEXITED(status)||WEXITSTATUS(status))return 4;}fprintf(stderr,"%d %d\n",response,starts);return 0;}'''
        (cls.p/'action.c').write_text(c+handler+main)
        subprocess.run(['gcc','-O2','-I'+str(ROOT/'hooks/webd'),'-I'+str(ROOT/'hooks/robust'),f'-DFIXTURE="{cls.p}/persist"',f'-DHELPER="{cls.helper}"',str(cls.p/'action.c'),'-o',str(cls.p/'action')],check=True)
        cls.store.mkdir(mode=0o700)

    @classmethod
    def tearDownClass(cls): cls.tmp.cleanup()

    def action(self, body):
        return subprocess.run([str(self.p/'action'),json.dumps(body)],capture_output=True,text=True,timeout=15,env={'PATH':'/usr/bin:/bin'},check=True)

    def test_generated_upload_save_and_readback(self):
        for provider in ('chatgpt','grok'):
            name=provider+'_account.sh'
            text=(self.p/'generated'/name).read_text(encoding='utf8')
            text=text.replace('SETTINGS=/usr/lib/lx06/script-settings','SETTINGS='+str(self.helper)).replace('TOOL=/usr/bin/lx06-model-tool','TOOL='+str(self.tool))
            src=self.p/'upload-input';src.write_text(text,encoding='utf8')
            r=subprocess.run([str(self.p/'upload'),name,str(src)],cwd=self.p,capture_output=True,text=True,check=True)
            self.assertEqual(r.stdout.strip(),'200')
            script=self.p/'persist'/name
            self.assertEqual(script.read_bytes(),src.read_bytes())
            schema=json.loads(text.split('# LX06-EXTENSION-BEGIN\n# ',1)[1].split('\n',1)[0])
            fields={f['name']:f for f in schema['fields']}
            save=next(a for a in schema['actions'] if a['id']=='save')
            values={n:fields[n]['default'] for n in save['fields']};values['MODEL_GREETING']='synthetic new'
            state=self.store/(name+'.json')
            for mode in (None,'','0','1'):
                with self.subTest(provider=provider,mode=mode):
                    initial={'MODEL_GREETING':'synthetic old'}
                    if mode is not None:initial['MODEL_BARGE_ANY']=mode
                    state.write_text(json.dumps(initial));state.chmod(0o600)
                    body={'name':name,'action':'save','values':values}
                    busy=self.p/'persist'/'busy';release=self.p/'persist'/'release'
                    release.unlink(missing_ok=True)
                    first=subprocess.Popen([str(self.p/'action'),json.dumps(body)],stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,env={'PATH':'/usr/bin:/bin','GATE':'1'})
                    try:
                        deadline=time.monotonic()+5
                        while not busy.exists() and first.poll() is None and time.monotonic()<deadline:time.sleep(.01)
                        self.assertTrue(busy.exists(),'first save did not reach gated keeper')
                        self.assertIn('409 0',self.action(body).stderr)
                        self.assertEqual(json.loads(state.read_text()),initial)
                    finally:
                        release.touch()
                        stdout,stderr=first.communicate(timeout=15)
                    if mode == '':
                        # Empty is not a legal select value; the helper must fail
                        # closed rather than rewrite or silently default it.
                        self.assertEqual(first.returncode,4,stdout+stderr)
                        self.assertIn('invalid or unavailable configuration',stderr)
                        self.assertEqual(json.loads(state.read_text()),initial)
                        continue
                    self.assertEqual(first.returncode,0,stdout+stderr)
                    self.assertIn('200 1',stderr)
                    saved=json.loads(state.read_text())
                    self.assertEqual(saved.get('MODEL_BARGE_ANY'),mode)
                    self.assertEqual('MODEL_BARGE_ANY' in saved,mode is not None)
                    self.assertEqual(saved['MODEL_GREETING'],'synthetic new')
                    shown=subprocess.run([str(self.helper),'show',str(script)],capture_output=True,text=True,check=True)
                    self.assertEqual(json.loads(shown.stdout)['values']['MODEL_GREETING'],'synthetic new')
                    before=state.read_bytes()
                    forged=dict(body,values=dict(values,MODEL_BARGE_ANY='1'))
                    self.assertIn('400 0',self.action(forged).stderr)
                    self.assertEqual(state.read_bytes(),before)

    def test_malformed_uploaded_schema_rejected_without_mode_mutation(self):
        name='chatgpt_account.sh'
        invalid=self.p/'malformed';invalid.write_text('#!/bin/sh\n# LX06-EXTENSION-BEGIN\n# {"version":1,"fields":null}\n# LX06-EXTENSION-END\n')
        subprocess.run([str(self.p/'upload'),name,str(invalid)],cwd=self.p,capture_output=True,text=True,check=True)
        state=self.store/(name+'.json');state.write_text('{"MODEL_BARGE_ANY":"1"}');state.chmod(0o600)
        before=state.read_bytes()
        self.assertIn('400 0',self.action({'name':name,'action':'save','values':{}}).stderr)
        self.assertEqual(state.read_bytes(),before)

if __name__=='__main__': unittest.main()

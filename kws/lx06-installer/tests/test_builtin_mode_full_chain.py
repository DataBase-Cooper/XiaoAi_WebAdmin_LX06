"""Synthetic offline handler -> stub keeper -> real helper -> generated ChatGPT."""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'runtime/model-adapter'))
from build_accounts import build

C = r'''
#define _GNU_SOURCE
#include <sys/stat.h>
#include <sys/wait.h>
#include <fcntl.h>
#include "app-extension.h"
#include "keeper_client.h"
#define APPPERSIST FIXTURE
#define APP_RUN_ROOT 1
static struct lk_reply keeper_cached;
static int response, starts; static pid_t child;
static int lx06_scripts_allowed(void){return 1;}
static void app_http_error(int f,int c,const char*m){(void)f;(void)m;response=c;}
static int ext_same_origin(const char*h){(void)h;return 1;}
static int app_name_safe(const char*n){return !strcmp(n,"chatgpt_account.sh");}
static int deploy_lock_active(char*h,size_t n){(void)h;(void)n;return 0;}
static int ext_running(const char*n){(void)n;return 0;}
static int ext_schema_load(const char*n,struct ext_schema*s){char p[512];snprintf(p,sizeof(p),"%s/%s",FIXTURE,n);int f=open(p,O_RDONLY);if(f<0)return 0;int r=ext_read(f,s);close(f);return r;}
static int ext_dir_open(const char*n,int create,char*p,size_t z){(void)n;snprintf(p,z,"%s/job",FIXTURE);if(create)mkdir(p,0700);return open(p,O_RDONLY|O_DIRECTORY);}
static int ext_cache_load(struct ext_schema*s,int d){(void)s;(void)d;return 0;}
static void ext_reap_idle(void){}
static void ext_job(const char*n,char*j){(void)n;strcpy(j,"fixture");}
static int app_atomic(int d,const char*n,const char*b,size_t z,int m){int f=openat(d,n,O_WRONLY|O_CREAT|O_EXCL,m);if(f<0)return -1;ssize_t w=write(f,b,z);close(f);return w==(ssize_t)z?0:-1;}
static int ext_save_state(int d,int a,int b,const char*c){(void)d;(void)a;(void)b;(void)c;return 0;}
static int app_file_marker_flags(const char*n){(void)n;return APP_RUN_ROOT;}
static int fake_call(const struct lk_request*q,struct lk_reply*r,int t){(void)r;(void)t;if(q->action!=LK_START||q->argc!=5||strcmp(q->argv[1],"--extension-run")||strcmp(q->argv[4],"save"))return -1;starts++;child=fork();if(child<0)return -1;if(!child){char p[512];snprintf(p,sizeof(p),"%s/input.json",q->argv[2]);int f=-1;for(int i=0;i<500&&f<0;i++){f=open(p,O_RDONLY);if(f<0)usleep(10000);}if(f<0)_exit(90);dup2(f,0);close(f);execl(HELPER,HELPER,"run",q->argv[3],"sh",q->argv[3],"--web-action",q->argv[4],(char*)0);_exit(91);}return 0;}
#define lk_call fake_call
static int keeper_status_read(int f){(void)f;keeper_cached.jobs=1;strcpy(keeper_cached.job[0].name,"fixture");keeper_cached.job[0].uid=getuid();return 1;}
static int ext_cache_handoff(struct ext_schema*s,int d,uid_t u){(void)s;(void)d;(void)u;return 0;}
static int app_open_file(int d,const char*n,int f){return openat(d,n,f);}
static void keeper_invalidate(void){}
static void send_json(int f,const char*s){(void)f;(void)s;response=200;}
''' 

class FullChain(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory(prefix='chain-')
        cls.p = Path(cls.tmp.name)
        cls.store = cls.p/'store'
        cls.helper = cls.p/'settings'
        subprocess.run(['gcc','-O2',f'-DLX06_SETTINGS_DIR="{cls.store}"',str(ROOT/'runtime/model-adapter/script-settings.c'),'-o',str(cls.helper)],check=True)
        tool = cls.p/'model-tool'
        subprocess.run(['gcc','-O2',str(ROOT/'runtime/model-adapter/model-tool.c'),'-lcrypto','-o',str(tool)],check=True)
        build(cls.p/'generated')
        cls.script = cls.p/'chatgpt_account.sh'
        text = (cls.p/'generated/chatgpt_account.sh').read_text()
        text = text.replace('SETTINGS=/usr/lib/lx06/script-settings', 'SETTINGS='+str(cls.helper))
        text = text.replace('TOOL=/usr/bin/lx06-model-tool', 'TOOL='+str(tool))
        cls.script.write_text(text)
        cls.script.chmod(0o600)
        schema = json.loads(text.split('# LX06-EXTENSION-BEGIN\n# ',1)[1].split('\n',1)[0])
        fields = {f['name']: f for f in schema['fields']}
        action = next(a for a in schema['actions'] if a['id']=='save')
        cls.values = {n:fields[n]['default'] for n in action['fields']}
        cls.values['MODEL_GREETING'] = 'synthetic change'
        source = (ROOT/'hooks/webd/app-extension-api.h').read_text()
        handler = source[source.index('static void h_extension_action('):source.index('/* Uninstall stops')]
        main = r'''int main(int argc,char**argv){if(argc!=2)return 2;h_extension_action(1,"",argv[1]);int status=0;if(child>0){if(waitpid(child,&status,0)<0)return 3;if(!WIFEXITED(status)||WEXITSTATUS(status))return 4;}fprintf(stderr,"%d %d\n",response,starts);return 0;}'''
        src=cls.p/'harness.c';src.write_text(C+handler+main)
        cls.exe=cls.p/'harness'
        subprocess.run(['gcc','-O2','-I'+str(ROOT/'hooks/webd'),'-I'+str(ROOT/'hooks/robust'),f'-DFIXTURE="{cls.p}"',f'-DHELPER="{cls.helper}"',str(src),'-o',str(cls.exe)],check=True)
    @classmethod
    def tearDownClass(cls): cls.tmp.cleanup()
    def test_save_preserves_absent_and_exact_existing_modes(self):
        self.store.mkdir(mode=0o700,exist_ok=True)
        state=self.store/(self.script.name+'.json')
        for mode in (None,'0','1'):
            with self.subTest(mode=mode):
                initial={'MODEL_GREETING':'old'}
                if mode is not None: initial['MODEL_BARGE_ANY']=mode
                state.write_text(json.dumps(initial));state.chmod(0o600)
                body=json.dumps({'name':self.script.name,'action':'save','values':self.values})
                r=subprocess.run([str(self.exe),body],text=True,capture_output=True,timeout=15,env={'PATH':'/usr/bin:/bin'})
                self.assertEqual(r.returncode,0,r.stderr+' '+r.stdout)
                self.assertIn('200 1',r.stderr)
                saved=json.loads(state.read_text())
                self.assertEqual(saved.get('MODEL_BARGE_ANY'),mode)
                self.assertEqual('MODEL_BARGE_ANY' in saved, mode is not None)
                self.assertEqual(saved['MODEL_GREETING'],'synthetic change')
                before=state.read_bytes()
                forged=json.dumps({'name':self.script.name,'action':'save',
                                   'values':dict(self.values,MODEL_BARGE_ANY='1')})
                rejected=subprocess.run([str(self.exe),forged],text=True,capture_output=True,timeout=15,env={'PATH':'/usr/bin:/bin'})
                self.assertEqual(rejected.returncode,0,rejected.stderr)
                self.assertIn('400 0',rejected.stderr)
                self.assertEqual(state.read_bytes(),before)

if __name__=='__main__': unittest.main()

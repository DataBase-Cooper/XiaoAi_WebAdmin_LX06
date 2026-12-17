"""Real file regression: enrolling/restarting one resident preserves its peers."""
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]

class ResidentRegistryTest(unittest.TestCase):
    def test_preserve_remove_and_heal_multiple_entries(self):
        source=(ROOT/'hooks/webd/webd.c').read_text()
        clean=source[source.index('static int resident_line_clean(const char *p, size_t n, char *out, size_t outsz) {'):source.index('/* 渲染单个应用')]
        funcs=source[source.index('static int resident_sync(const char *name, int on) {'):source.index('/* multipart 上传同时')]
        with tempfile.TemporaryDirectory() as td:
            path=Path(td);registry=path/'resident'
            code=r'''
#include <stdio.h>
#include <string.h>
#include <fcntl.h>
#include <unistd.h>
#include <errno.h>
#include <sys/stat.h>
#include <assert.h>
static int app_name_safe(const char *s){size_t n=strlen(s);return n>0&&n<=64&&strspn(s,"abcdefghijklmnopqrstuvwxyz0123456789_.-")==n;}
static int resident_apply_block(void){return 0;}
CLEAN
FUNCS
static void expect(const char *s){char b[1024]={0};int f=open("REGISTRY",O_RDONLY);assert(f>=0);ssize_t n=read(f,b,1023);close(f);assert(n==(ssize_t)strlen(s));assert(!strcmp(b,s));}
int main(void){
 assert(!resident_sync("xz_watch.sh",1));
 assert(!resident_sync("doubao_watch.sh",1));expect("xz_watch.sh\ndoubao_watch.sh\n");
 assert(!resident_sync("xz_watch.sh",1));expect("doubao_watch.sh\nxz_watch.sh\n");
 resident_heal_boot();expect("doubao_watch.sh\nxz_watch.sh\n");
 assert(!resident_sync("doubao_watch.sh",0));expect("xz_watch.sh\n");
 int f=open("REGISTRY",O_WRONLY|O_TRUNC);assert(f>=0);
 const char legacy[]="\0\0xz_watch.sh\n\0doubao_watch.sh\n";
 assert(write(f,legacy,sizeof(legacy)-1)==sizeof(legacy)-1);close(f);
 resident_heal_boot();expect("xz_watch.sh\ndoubao_watch.sh\n");
 return 0;
}
'''.replace('CLEAN',clean).replace('FUNCS',funcs).replace('/data/lx06/keeper/resident',str(registry)).replace('REGISTRY',str(registry))
            (path/'test.c').write_text(code)
            subprocess.run(['gcc','-Wall','-Wextra','-Werror',str(path/'test.c'),'-o',str(path/'test')],check=True,capture_output=True)
            subprocess.run([str(path/'test')],check=True,timeout=5)

if __name__=='__main__':unittest.main()

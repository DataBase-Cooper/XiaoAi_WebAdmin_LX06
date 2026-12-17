"""Exercise Web88's bounded audio-status probe without speaker access."""
from pathlib import Path
import os
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]

class CoreNoiseTest(unittest.TestCase):
    @unittest.skipUnless(os.name == 'posix' and os.geteuid() == 0,
                         'requires root in a local test namespace for stock SCM_CREDENTIALS')
    def test_routes_mappings_and_producer_frames(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)
            binary = path/'test'
            source = path/'probe.c'
            source.write_text(r'''
#include "webd.c"
#include <assert.h>
static void packet(uint32_t sequence, int length) {
    int s = socket(AF_UNIX, SOCK_DGRAM, 0);
    struct sockaddr_un a = { .sun_family = AF_UNIX, .sun_path = NOISE_SOCKET };
    uint32_t frame[84] = {0x3141584c,sequence,16000,320};
    assert(sendto(s,frame,length,0,(struct sockaddr *)&a,sizeof(a)) == length);
    close(s);
}
int main(int argc, char **argv) {
    assert(argc == 7);
    assert(noise_route(argv[1],1,0) && noise_route(argv[2],0,0));
    assert(noise_route(argv[3],1,0) && noise_route(argv[4],0,0));
    assert(!noise_route(argv[3],1,1) && !noise_route(argv[4],0,1));
    assert(noise_route(argv[5],1,1) && noise_route(argv[6],0,1));
    assert(!ww_epoch_capture_enabled() && !strcmp(WWCONF, WWBASE "/wakeword.conf"));
    LX06_STATBUF st = {.st_dev = 0x1f05,.st_ino = 1784};
    FILE *f = tmpfile(); assert(f);
    fputs("1-2 r-xp 00 00:10 1784 /alias/processed-mic-tap.so\n"
          "3-4 r--p 00 1f:05 1784 /actual\n",f);
    rewind(f); assert(!noise_mapped(f,&st));
    fputs("5-6 r-xp 00 1f:05 1784 /different/alias.so\n",f);
    rewind(f); assert(noise_mapped(f,&st)); fclose(f);
    noise_start(getpid(),1,1);
    assert(noise_probe.fd >= 0 && !noise_probe.sampled);
    pid_t other = fork(); assert(other >= 0);
    if (!other) { packet(1,336); packet(2,336); _exit(0); }
    int status; assert(waitpid(other,&status,0)==other && status==0);
    noise_tick(5); assert(noise_probe.first==0);
    packet(1,16); packet(2,16); noise_tick(6); assert(noise_probe.first==0);
    packet(1,336); packet(1,336); noise_tick(7); assert(!noise_probe.sampled);
    packet(2,336); noise_tick(8); assert(noise_probe.sampled>0 && noise_probe.sampled<=8 && noise_probe.fd==-1);
    noise_probe.refresh_until = 12001;
    noise_tick(7001); assert(noise_probe.fd>=0);
    packet(3,336); packet(4,336); noise_tick(7002); assert(noise_probe.sampled>=7000 && noise_probe.sampled<=7002);
    noise_tick(12002); assert(noise_probe.fd==-1);
    noise_start(getpid(),2,12003); assert(!noise_probe.sampled);
    packet(5,336); packet(6,336);
    usleep(1000000);
    noise_tick(13000); assert(noise_probe.fd==-1 && access(NOISE_SOCKET,F_OK));
    return 0;
}
''')
            old_record = path/'record'
            old_watch = path/'watch'
            for old, cmd in ((old_record, '"$reader" --name enrollment'), (old_watch, '"$reader" --name kws --kws-framed')):
                old.write_text('reader=/usr/lib/lx06/xiaoai/processed-mic-read\n' + cmd + '\n')
            experimental = []
            marker = path/'epoch-capture-v2'
            marker.touch()
            for old in (old_record, old_watch):
                script = path/(old.name + '-raw')
                script.write_text(old.read_text() + 'if [ -r "$base/epoch-capture-v2" ]; then capture=--kws-epoch; fi\n')
                experimental.append(script)
            includes = [ROOT/'hooks/webd', ROOT/'hooks/robust', ROOT/'hooks/unified/dropbear-2017.75',
                        ROOT/'hooks/unified/dropbear-2017.75/libtomcrypt/src/headers']
            subprocess.run(['gcc', '-O0', '-ffunction-sections', '-fdata-sections', '-Wl,--gc-sections','-DARGTYPE=4',
                            f'-DNOISE_MIC_DIR="{path}/mic"', f'-DWW_EPOCH_PROFILE="{marker}"',
                            *[f'-I{inc}' for inc in includes], source,'-o',binary],check=True)
            subprocess.run([binary, ROOT/'hooks/wakeword/ww-record.sh', ROOT/'hooks/wakeword/watch-ww.sh',
                            old_record, old_watch, *experimental],check=True)

if __name__ == '__main__': unittest.main()

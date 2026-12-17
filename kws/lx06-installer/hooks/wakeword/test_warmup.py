"""Exercise the detector's real threshold/queue logic with no microphone or network."""
import subprocess
import tempfile
import unittest
from pathlib import Path


class WarmupTests(unittest.TestCase):
    def test_capture_binding(self):
        import hashlib
        import os
        import struct
        base = Path(__file__).parent
        store = (base/"openwakeword/model-store.h").read_text()
        log = (base/"../xiaoai/wake-log.h").read_text()
        detector = (base/"openwakeword-paired.inc").read_text()
        harness = """
#include <assert.h>
#include <errno.h>
#include <stdlib.h>
#include <string.h>
#include <stdio.h>
#include <stdint.h>
#include <sys/stat.h>
#include <fcntl.h>
#include <unistd.h>
#include <openssl/sha.h>
#define OWW_MODELS 13
#define OWW_HEAD_WEIGHTS (768u*48u+145u*4u)
#define OWW_HEAD_MAX (80u+OWW_HEAD_WEIGHTS+65536u+32u)
#define OWW_WARM_DIR "queue"
static unsigned oww_warm_mask(void){return 1u;}
static int oww_heads_changed;
enum {RING_SAMPLES=64000};
static uint64_t p05_stream_end=64017;
static int16_t history[RING_SAMPLES];
"""
        harness += store[store.index("struct oww_head {"):store.index("static inline int oww_head_slot")]
        harness += store[store.index("#define OWW_WARM_DEPTH"):store.index("#ifndef LX06_MODEL_MARKET",store.index("enum { OWW_WARM_TAG_SIZE"))]
        harness += log[log.index("enum { WAKE_LOG_LIMIT"):log.index("enum wake_log_word")]
        harness += log[log.index("static inline int wake_log_write_all"):log.index("/* One tmpfs")]
        harness += detector[detector.index("static void warm_store"):detector.index("static void warm_flush")]
        harness += """
int main(void) {
    unsigned char raw[OWW_HEAD_MAX];
    size_t n=fread(raw,1,sizeof raw,stdin);
    assert(oww_head_valid((const struct oww_head*)raw,n));
    const char *path="queue/slot-0-0.wav";
    warm_store(0);assert(access(path,F_OK)!=0);
    oww_heads[0].head=(const struct oww_head*)raw;
    oww_heads[0].st.st_size=n;
    for(int i=0;i<64000;i++)history[(i+17)%64000]=(i%8192)-4096;
    warm_store(0);
    int fd=open(path,O_RDONLY);
    assert(fd>=0 && oww_warm_matches(fd,128084,0));
    assert(!oww_warm_matches(fd,128044,0) && !oww_warm_matches(fd,128084,1));
    raw[80]^=1;
    assert(SHA256(raw,n-32,raw+n-32) && oww_head_valid((const struct oww_head*)raw,n));
    assert(!oww_warm_matches(fd,128084,0));
    close(fd);
}
"""
        with tempfile.TemporaryDirectory() as directory:
            exe = Path(directory)/"capture"
            subprocess.run(["cc","-x","c","-","-lcrypto","-o",str(exe)],input=harness.encode(),check=True)
            raw = struct.pack("<8sII64s",b"LX06MLP1",1,4,"你好小智".encode())+bytes(48*768+145*4)+b"demo"
            head = raw + hashlib.sha256(raw).digest()
            if os.environ.get("LX06_TEST_HEAD"):
                head = Path(os.environ["LX06_TEST_HEAD"]).read_bytes()
            subprocess.run([str(exe)],cwd=directory,input=head,check=True)
            wav = (Path(directory)/"queue/slot-0-0.wav").read_bytes()
            self.assertEqual(len(wav),128084)
            self.assertEqual(wav[4:8],struct.pack("<I",len(wav)-8))
            self.assertEqual(wav[40:44],struct.pack("<I",128000))
            self.assertEqual(wav[44:-40],struct.pack("<64000h",*(i%8192-4096 for i in range(64000))))
            self.assertEqual(wav[-40:],b"LXWV"+struct.pack("<I",32)+hashlib.sha256(head[:-32]).digest())

    def test_crossings(self):
        source = Path(__file__).with_name("openwakeword-paired.inc").read_text()
        code = source[source.index("enum { WARM_POST"):source.index("static void warm_store")]
        code += "static unsigned saved[13]; static void warm_store(unsigned i){saved[i]++;}\n"
        start = source.index("static void warm_flush")
        code += source[start:source.index("\n#endif", start)]
        harness = """
#include <assert.h>
#include <stdint.h>
#include <string.h>
enum { RING_SAMPLES=64000 };\nstatic uint64_t p05_stream_end;
""" + code + """
int main(void) {
    warm_reset();
    p05_stream_end=RING_SAMPLES;\n    warm_observe(0,.40f);warm_observe(9,.39999f);warm_flush();
    warm_observe(6,.40001f);warm_observe(7,.91f);warm_flush();
    warm_observe(6,.40f);warm_observe(7,.90f);warm_flush();
    warm_observe(6,.41f);warm_observe(7,.95f);warm_flush();
    for (int j=0;j<WARM_POST-3;j++)warm_flush();
    assert(!saved[6] && !saved[7]);
    warm_flush();
    assert(saved[6]==1 && saved[7]==1);
    warm_flush();warm_flush();
    assert(saved[6]==2 && saved[7]==1 && !saved[0] && !saved[9]);
    warm_observe(0,.999f);
    warm_reset();
    for (int j=0;j<32;j++)warm_flush();
    assert(!saved[0]);
    warm_observe(0,.93f);
    for(int j=0;j<32;j++)warm_flush();
    assert(!saved[0]);
    p05_stream_end+=RING_SAMPLES;warm_flush();warm_flush();
    assert(saved[0]==1);
}
"""
        with tempfile.TemporaryDirectory() as directory:
            exe = Path(directory)/"crossings"
            subprocess.run(["cc", "-x", "c", "-", "-o", str(exe)], input=harness.encode(), check=True)
            subprocess.run([str(exe)], check=True)


if __name__ == "__main__":
    unittest.main()

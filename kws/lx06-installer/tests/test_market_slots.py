"""Run the Web88 model installer against disposable legacy and current DATA files."""
import hashlib
import json
from pathlib import Path
import struct
import subprocess
import tempfile
import unittest

HOOKS = Path(__file__).resolve().parents[1] / 'hooks'
BASE = b'encoder fixture'
SLOTS = [0, 6, 7, 8, 9, 10, 11, 12]
HARNESS = r'''
#define _GNU_SOURCE
#define LX06_DATA_MODELS 1
#define LX06_MODEL_MARKET 1
#define OWW_NIHAO 1
#define LX06_OWW_EXTRA 1
#define LX06_OWW_EXTENDED 1
#define LX06_OWW_EXTRA_VERIFIERS 1
#define LX06_OWW_TWO_CHINESE 1
#define LX06_OWW_ROM_ONLY 1
#define OWW_MODEL_DIR "."
#define OWW_ROUTE_DIR "."
#include <ctype.h>
#include <sys/file.h>
#include "routes.h"
static int write_all(int fd,const void *p,size_t n){return write(fd,p,n)==(ssize_t)n?0:-1;}
#define wake_log_write_all write_all
static void app_http_error(int fd,int code,const char *msg){printf("%d %s\n",code,msg);}
static int fs_space_kb(const char *dir,long *total,long *used,long *avail){*avail=8192;return 0;}
static void h_oww_status(int fd);
#include "model-api.inc"
static void h_oww_status(int fd){
    char out[2048];
    if(!ww_market_snapshot(out,sizeof out,"{\"action\":\"list\"}")) _exit(2);
    puts(out);
    struct oww_routes routes;
    int levels[OWW_MODELS];
    oww_read_routes(&routes);
    oww_read_thresholds(levels);
    unsigned mask=oww_installed_mask(),near=oww_read_near_mask();
    for(unsigned i=0;i<OWW_MODELS;++i) if(mask&(1u<<i))
        printf("%s %u %s %d %u\n",oww_label(i),i,routes.target[i],levels[i],(near>>i)&1);
}
int main(int argc,char **argv){
    static char body[2*1024*1024];
    if(argc==1) h_oww_status(1);
    else {
        size_t n=fread(body,1,sizeof body,stdin);
        if(ferror(stdin) || !feof(stdin)) return 1;
        ww_model_change(1,argv[1],n?body:NULL,n);
    }
    return 0;
}
'''


def compile_installer(folder, hooks=HOOKS, base=BASE):
    oww = hooks / 'wakeword/openwakeword'
    for src in [oww / 'routes.h', oww / 'openwakeword.h', oww / 'model-store.h',
                hooks / 'webd/model-api.inc']:
        text = src.read_text().replace('/tmp/lx06-ww-mutate.lock', './mutate.lock')
        text = text.replace('/tmp/lx06-warmup', './warm').replace('/data/lx06/', './')
        (folder / src.name).write_text(text)
    with (folder / 'model-layout.h').open('w') as layout:
        for word in ('XZ', 'GJ'):
            for key in ('START', 'COMPACT_START', 'SIZE'):
                print(f'#define OWW_{word}_{key} 1', file=layout)
        for kind in ('PACK', 'COMPACT'):
            print(f'#define OWW_{kind}_SIZE {len(base)}', file=layout)
            print(f'#define OWW_{kind}_SHA "{hashlib.sha256(base).hexdigest()}"', file=layout)
    subprocess.run(['cc', '-std=gnu11', '-x', 'c', '-', '-o', 'install', '-lcrypto'],
                   cwd=folder, input=HARNESS, text=True, check=True)
    return folder / 'install'


def name(idx):
    return {1: 'nihao_xiaozhi', 2: 'nihao_guanjia'}.get(idx, f'kw_{idx}')


def head(idx, demo=b'example'):
    title = {1: '你好小智', 2: '你好管家'}.get(idx, f'Word{idx}')
    header = struct.pack('<8sII64s', b'LX06MLP1', idx, len(demo), title.encode())
    data = header + bytes(37444) + demo
    return data + hashlib.sha256(data).digest()


def run_installer(exe, data, idx=None, payload=b''):
    args = [exe] if idx is None else [exe, name(idx)]
    return subprocess.check_output(args, cwd=data, input=payload).decode().splitlines()


def state(lines):
    inventory = json.loads(lines[0])['installed']
    routes = {}
    for line in lines[1:]:
        label, slot, target, threshold, near = line.split()
        routes[label] = (int(slot), target, int(threshold), int(near))
    if inventory.keys() != routes.keys() or len(lines) != len(routes) + 1:
        raise AssertionError(lines)
    return inventory, routes


class MarketSlots(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.build = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.build.cleanup)
        cls.exe = compile_installer(Path(cls.build.name))

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.data = Path(folder.name)

    def change(self, idx, body=b''):
        return run_installer(self.exe, self.data, idx, body)

    def test_eight_unreserved_positions_and_replacement(self):
        for slot, idx in zip(SLOTS, range(10, 18)):
            inventory, routes = state(self.change(idx, head(idx) + (BASE if slot == 0 else b'')))
            self.assertEqual(routes[name(idx)], (slot, 'official', 60, 0))
        self.assertEqual(len(inventory), 8)
        self.assertEqual(self.change(1, head(1)), ['409 目前系统只支持最多8个唤醒词'])
        self.assertEqual(state(run_installer(self.exe, self.data)), (inventory, routes))
        for idx in (1, 2):
            slot = SLOTS[idx]
            state(self.change(10 + idx))
            inventory, routes = state(self.change(idx, head(idx)))
            self.assertEqual(routes[name(idx)], (slot, 'official', 60, 0))
            update = head(idx, b'updated')
            after, saved = state(self.change(idx, update))
            self.assertEqual(saved, routes)
            self.assertEqual(after, {**inventory, name(idx): hashlib.sha256(update).hexdigest()})
        (self.data / 'pair-v1.bin').unlink()
        self.assertEqual(self.change(18, head(18) + BASE), ['409 目前系统只支持最多8个唤醒词'])
        self.assertEqual(state(self.change(2, update + BASE)), (after, saved))

    def test_legacy_selection_migration_and_clean_reuse(self):
        (self.data / 'pair-v1.bin').write_bytes(BASE)
        (self.data / 'pair-v1.selected').write_bytes(struct.pack('<I', 513))
        (self.data / 'openwakeword-routes').write_text('script:xz_watch.sh\n' + 'disabled\n' * 3)
        (self.data / 'openwakeword-thresholds').write_text('63\n' * 4)
        (self.data / 'openwakeword-additional-routes').write_text('disabled\n' * 3 + 'warmup\nofficial\n')
        (self.data / 'openwakeword-additional-thresholds').write_text('72\n' * 5)
        (self.data / 'openwakeword-additional-near').write_text('00010\n')
        owner = self.data / 'warm-owner-nihao_guanjia'
        owner.write_text('test')
        inventory, old = state(run_installer(self.exe, self.data))
        self.assertEqual(inventory, {name(1): 'legacy', name(2): 'legacy'})
        self.assertEqual(old[name(1)][:3], (0, 'script:xz_watch.sh', 63))
        self.assertEqual(old[name(2)], (9, 'warmup', 72, 1))
        for idx in (2, 1):
            inventory, routes = state(self.change(idx, head(idx)))
            self.assertEqual(routes, old)
            self.assertEqual(inventory[name(idx)], hashlib.sha256(head(idx)).hexdigest())
        self.assertTrue(owner.exists())
        for idx in (4, 5, 6):
            state(self.change(idx, head(idx)))
        for idx, slot in [(2, 9), (1, 0)]:
            state(self.change(idx))
            self.assertFalse(owner.exists())
            _, routes = state(self.change(idx + 10, head(idx + 10)))
            self.assertEqual(routes[name(idx + 10)], (slot, 'official', 60, 0))
        for idx in (4, 5, 6, 11, 12):
            self.change(idx)
        self.assertFalse((self.data / 'pair-v1.bin').exists())
        self.assertEqual(state(run_installer(self.exe, self.data)), ({}, {}))


if __name__ == '__main__':
    unittest.main()

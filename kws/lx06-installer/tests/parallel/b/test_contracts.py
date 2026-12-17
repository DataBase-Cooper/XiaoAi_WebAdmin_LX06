from copy import deepcopy
import importlib.util
import json
from pathlib import Path
import struct
import subprocess
import tempfile
import unittest
from shared.stubs import Clock, Transport, CapsStub, LedgerStub, AnnounceStub

ROOT = Path(__file__).resolve().parents[3] / 'runtime/common/bridge-contract'
spec = importlib.util.spec_from_file_location('contract', ROOT / 'validate.py')
v = importlib.util.module_from_spec(spec)
spec.loader.exec_module(v)


class ContractsTest(unittest.TestCase):
    def setUp(self):
        self.caps = json.loads((ROOT / 'caps.fixture.json').read_text())
    def test_caps_fresh_and_unknown_metadata(self):
        self.caps['future_diagnostic'] = True
        v.caps(self.caps)
        stub, t = CapsStub(self.caps), Transport()
        stub.dial(t); stub.dial(t)
        self.assertEqual(stub.fetches, 2)
    def test_caps_reject_old_phone(self):
        for key, value in [('bridge_version','2.3'), ('apps',[{'app_id':'demo'}])]:
            bad = deepcopy(self.caps); bad[key] = value
            with self.assertRaises(v.Refused): v.caps(bad)
        for bad in ([], [{'name':'query','type':'string'}]):
            c = deepcopy(self.caps); c['apps'][0]['ops'][0]['params'] = bad
            with self.assertRaises(v.Refused): v.caps(c)
    def test_exact_types_and_unicode_bounds(self):
        v.params({'mode':{'type':'enum','values':[0,1,2]}}, {'mode':0})
        for value in (False,'0',3):
            with self.assertRaises(v.Refused):
                v.params({'mode':{'type':'enum','values':[0,1,2]}}, {'mode':value})
        d = {'query':{'type':'string','max':64}}
        v.params(d, {'query':'字'*64})
        for value in ('','字'*65):
            with self.assertRaises(v.Refused): v.params(d, {'query':value})
    def test_wire_direction_and_local_only_types(self):
        def packet(kind=42, version=1, ep=7, payload=b''):
            return struct.pack('<IHHIIQQQIHH',0x31474344,version,kind,len(payload),0,ep,0,0,0,0,0)+payload
        self.assertEqual(v.frame(packet(), 'speaker', 7), 42)
        for p in (packet(8),packet(33),packet(34),packet(36),packet(6),packet(version=2),packet(ep=6),packet(payload=b'x'*8193)):
            with self.assertRaises(v.Refused): v.frame(p, 'speaker', 7)
        with self.assertRaises(v.Refused): v.frame(packet(6), 'phone', 7)
        with self.assertRaises(v.Refused): v.frame(packet()[:-1], 'phone', 7)
    def test_open_scheduled_and_uuid(self):
        e = dict(action='demo.search',epoch=7,command_id='01932400-0000-7000-8000-000000000001',script_id='fixture.sh',wake_source='scheduled')
        v.open_envelope(e,7)
        for patch in ({'wake_text':'正文'},{'command_id':'old_cmd'},{'action':'flow:name'},{'epoch':True}):
            with self.assertRaises(v.Refused): v.open_envelope(dict(e,**patch),7)
    def test_strict_json(self):
        for p in (b'{"a":1,"a":2}',b'{"a":NaN}',b'\xff',b'{} trailing'):
            with self.assertRaises(v.Refused): v.loads(p)
    def test_ledger_disconnect_busy_and_dedup(self):
        result = dict(task_id='task-fixture',command_id='command-fixture',text='fixture result')
        ledger = LedgerStub([result]); clock = Clock(); queue = AnnounceStub(clock)
        t = Transport(); t.online = False
        self.assertEqual(queue.result(ledger.list()[0]), 'queued')
        self.assertIsNone(queue.poll(busy=True))
        self.assertEqual(queue.result(ledger.list()[0]), 'duplicate')
        self.assertEqual(queue.poll(busy=False)['text'],'fixture result')
        queue.finish('cancelled')
        self.assertEqual(len(ledger.list()),1)
    def test_header_compiles_against_unchanged_abi(self):
        with tempfile.TemporaryDirectory(dir='/tmp') as d:
            c = Path(d) / 'smoke.c'; binary = Path(d) / 'smoke'
            protocol = ROOT.parents[1] / 'dialogue-core/protocol.h'
            c.write_text('#include "'+str(ROOT/'versions.h')+'"\n#include "'+str(protocol)+'"\n_Static_assert(sizeof(dc_wire_header)==LX06_BRIDGE_HEADER_BYTES,"ABI");\nint main(void){return DC_EVT_ERROR!=40;}\n')
            subprocess.run(['cc','-std=c11','-Wall','-Wextra','-Werror',str(c),'-o',str(binary)],check=True)
            subprocess.run([str(binary)],check=True)


if __name__ == '__main__': unittest.main()

"""A08: real original C consumer on Linux tmpfs/ext4, deterministic IO only."""
import ctypes as C
import json
import os
from pathlib import Path
import subprocess
import unittest
import inspect
import sys
import hashlib
import importlib

import test_recognition_record_draft as prior


def patch_linux_copy(cls, path):
    """Windows checkout CRLF -> Git LF in temporary PATCH TARGETS only.

    No source/test changes, hunk changes, fuzz, skipped tests or hash repins.
    Original pinned inputs are checked by the original setup before this step.
    """
    for line in path.read_text().splitlines():
        if not line.startswith('+++ b/'):
            continue
        relative=line[6:].split('\t')[0]
        target=(cls.work/relative).resolve()
        if not target.is_relative_to(cls.work.resolve()):
            raise AssertionError('patch target escaped Linux build directory')
        if target.is_file():
            raw=target.read_bytes()
            lf=raw.replace(b'\r\n',b'\n')
            if raw!=lf:
                print('A08 temporary LF '+relative+' '+hashlib.sha256(raw).hexdigest()+
                      ' -> '+hashlib.sha256(lf).hexdigest(),flush=True)
                target.write_bytes(lf)
    p=subprocess.run(['patch','--batch','--fuzz=0','-p1','-i',str(path)],cwd=cls.work,capture_output=True)
    if p.returncode:
        raise AssertionError(p.stdout.decode()+p.stderr.decode())


def fingerprints(cls, label):
    hashes={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(cls.work.iterdir())
            if p.is_file() and p.suffix in ('.c','.h','.inc')}
    print('A08 '+label+' compiled-input-sha256='+json.dumps(hashes,sort_keys=True),flush=True)


def canonical_pinned_patch():
    """Read one autocrlf checkout patch as its pinned Git LF bytes.

    The extractor's existing SHA check stays intact. No repin/content change.
    """
    path=(prior.DRAFT/'rev12-recognition-instruction.patch').resolve()
    original=Path.read_bytes
    raw=original(path);lf=raw.replace(b'\r\n',b'\n')
    if hashlib.sha256(lf).hexdigest()!='9199ffb2679134cf3a2bc2cc0bd89bd8e906d01ccdb39715b4a465b31fa5c989':
        raise AssertionError('original instruction patch content drift')
    print('A08 pinned patch checkout-sha256='+hashlib.sha256(raw).hexdigest()+
          ' Git-LF-sha256='+hashlib.sha256(lf).hexdigest(),flush=True)
    def read_bytes(p):
        return lf if p.resolve()==path else original(p)
    Path.read_bytes=read_bytes


def encoded(value):
    return json.dumps(value, ensure_ascii=False, separators=(',', ':')).encode()


def connection(name='chat', kind='chat', **kw):
    c = dict(id=name, name=name, type=kind, enabled=True, priority=10,
             timeout_ms=3000, confidence_threshold=.8, min_margin=.1,
             capabilities=['intent'] if kind == 'embedding' else ['intent', 'extract'])
    if kind == 'local_script':
        c.update(script_id='example-model.sh', prompt='connection default')
    else:
        c.update(url='https://example.invalid/structured', model='EXAMPLE', credential_ref=None,
                 prompt='connection default')
    c.update(kw)
    return c


def declaration(count=1):
    return dict(model_intents=[dict(intent=i, allow_model=True, examples=['请求 示例'],
        fields=dict(query=dict(type='string', max=64, required=True)),
        mapping=dict(kind='op', app='demo', op='perform', params=dict(value=dict(slot='query'))))
        for i in ['demo.perform', 'demo.other'][:count]])


def response(stage='understand', count=1, **kw):
    r = dict(version=1, request_id='@ID@')
    if stage != 'extract':
        r['scores'] = [dict(intent='demo.perform', score=.95)]
        if count == 2:
            r['scores'].append(dict(intent='demo.other', score=.1))
    if stage != 'intent':
        r.update(intent='demo.perform', confidence=.95, fields=dict(query='示例'))
    r.update(kw)
    return r


def contextual_integer_words():
    cases = [('value 12', 12, True)]
    # The final letter of a word must not change literal evidence semantics.
    for word in ('value', 'valux', 'size', 'sizx', 'TYPE', 'TYPX', 'e', 'x', 'E', 'X'):
        cases.extend([(word + '12', 12, True), (word + '+12', 12, True),
                      (word + '-12', -12, True)])
    for suffix in ('examples', 'xamples', 'e', 'x', 'E', 'X', 'e apples', 'x apples',
                   'e+', 'x+', 'e-', 'x-', 'e.3', 'x.3', 'e +3', 'e -3', 'e\t3'):
        cases.extend([('12' + suffix, 12, True), ('-12' + suffix, -12, True)])
    cases.extend([('1 e12', 12, True), ('1 e+12', 12, True), ('1 e-12', -12, True),
                  ('1. e12', 12, True), ('1. e+12', 12, True), ('值12例', 12, True),
                  ('.e12', 12, True), ('.e+12', 12, True), ('.E-12', -12, True),
                  ('value12; 1e12', 12, True), ('value-12; 3e-12', -12, True)])
    return cases


def contextual_integer_scientific():
    cases = []
    for marker in ('e', 'E'):
        for token, values in (('1{e}12', (1, 12)), ('1{e}+12', (1, 12)),
                              ('12{e}3', (12, 3)), ('3{e}-12', (3, -12, 12)),
                              ('3{e}+12', (3, 12)), ('-12{e}-3', (-12, -3, 3)),
                              ('+12{e}+3', (12, 3)), ('.5{e}12', (5, 12)),
                              ('5.{e}12', (5, 12)), ('5.{e}+12', (5, 12)),
                              ('5.{e}-12', (5, -12, 12)), ('-0.5{e}+12', (0, 5, 12)),
                              ('value1{e}12examples', (1, 12))):
            for value in values:
                text = token.format(e=marker)
                cases.extend([(text, value, False), (text + '; value' + str(value), value, True)])
    return cases


def contextual_integer_signs_decimals(text_limit=512):
    cases = [('12', 12, True), ('+12', 12, True), ('-12', -12, True), ('0', 0, True),
             ('12-3', 12, True), ('12+3', 12, True), ('e', 12, False), ('e+', 12, False)]
    for text, value in (('-12', 12), ('112', 12), ('012', 12), ('120', 12),
                        ('12.0', 12), ('0.12', 12), ('.12', 12), ('12.', 12),
                        ('-12.0', -12), ('1-12', -12)):
        cases.extend([(text, value, False), (text + '; value' + str(value), value, True)])
    for tail, value, accepted in [('value12', 12, True), ('12examples', 12, True),
                                  ('1e+12', 12, False), ('5.e-12', -12, False)]:
        cases.append((' ' * (text_limit - len(tail)) + tail, value, accepted))
    return cases


class ModelChain(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if os.name != 'posix':
            raise AssertionError('Linux required; no NTFS permission simulation')
        prior.RecognitionRecord.setUpClass.__func__(cls)
        fs = subprocess.check_output(['stat', '-f', '-c', '%T', str(cls.work)], text=True).strip()
        if fs not in ('tmpfs', 'ext2/ext3', 'ext4'):
            raise AssertionError('real Linux filesystem required: ' + fs)
        print('A08 build filesystem=' + fs, flush=True)
        for name in ('recognition-model.h', 'recognition-model.inc', 'parameter-preparation.h',
                     'parameter-preparation.inc', 'test-t283-model-chain.c'):
            (cls.work/name).write_bytes((prior.DRAFT/name).read_bytes())
        cls.flags += ['-DLX06_RECOGNITION_MODEL_FIXTURE', '-DLX06_PARAMETER_PREPARATION_FIXTURE',
                      '-DLX06_TEST_FIXTURE_ONLY', '-I'+str(cls.work),
                      '-I'+str(prior.DRAFT.parent/'wt1-draft'),
                      str(prior.ROOT/'kws/lx06-installer/runtime/common/system-clock.c')]
        cls.sources = [str(cls.work/n) for n in ('ctl-config.c', 'test-t283-model-chain.c', 'bridge-view.c')]
        if os.environ.get('A08_SANITIZE') == '1':
            cls.flags += ['-O1', '-g', '-fsanitize=address,undefined', '-fno-omit-frame-pointer']
        cls.build('t283.so', ['-shared', '-fPIC', '-Wl,-z,defs'])
        cls.lib = C.CDLL(str(cls.work/'t283.so'))
        cls.lib.tm_init.argtypes = [C.c_char_p, C.c_char_p, C.c_int, C.c_char_p, C.c_int, C.c_int]
        cls.lib.tm_answer.argtypes = [C.c_int, C.c_char_p, C.c_uint, C.c_int, C.c_int]
        cls.lib.tm_final.argtypes = [C.c_char_p, C.c_int, C.c_int]
        cls.lib.tm_prepare.argtypes = cls.lib.tm_reply.argtypes = [C.c_char_p]
        for name in ('tm_request', 'tm_prompt', 'tm_connection', 'tm_value', 'tm_discarded'):
            getattr(cls.lib, name).restype = C.c_char_p
        cls.lib.tm_bytes.restype = C.c_size_t
        print('A08 chain object bytes=' + str(cls.lib.tm_bytes()), flush=True)
        cls.runners=[]
        for name, flags in [('t283-runner', []), ('t283-sanitized',
            ['-O1','-g','-fsanitize=address,undefined','-fno-omit-frame-pointer','-fno-pie','-no-pie'])]:
            cls.build(name, ['-DT283_RUNNER', *flags])
            cls.runners.append(cls.work/name)
        fingerprints(cls,'model')

    build = prior.RecognitionRecord.__dict__['build']
    run_patch = prior.RecognitionRecord.__dict__['run_patch']

    def setUp(self):
        self.source = self.work/'t283-source'
        self.source.write_text('immutable example source\n')

    def tearDown(self):
        self.lib.tm_close()

    def start(self, connections=None, count=1, mask=4, defaults=0, config=None, decl=None, expected=0):
        connections = connections or [connection()]
        cfg = dict(enabled=True, connections=connections,
                   intent_connections=[c['id'] for c in connections if 'intent' in c['capabilities']],
                   extract_connections=[c['id'] for c in connections if 'extract' in c['capabilities']])
        if config:
            cfg.update(config)
        self.assertEqual(self.lib.tm_init(encoded(cfg), encoded(decl or declaration(count)), mask,
                                         os.fsencode(self.source), count, defaults), expected)

    def answer(self, value=None, i=0, delay=1, rc=0, action=0):
        value = response() if value is None else value
        self.lib.tm_answer(i, value if isinstance(value, bytes) else encoded(value), delay, rc, action)

    def final(self, text='模型 示例', scope=3, channel=0, expected=0):
        self.assertEqual(self.lib.tm_final(text.encode(), scope, channel), expected)
        return self.lib.tm_stat(4)

    def test_original_recognition_to_original_preparation_and_once_export(self):
        self.start(); self.answer()
        self.assertEqual(self.final(), 5)
        self.assertEqual(self.lib.tm_stat(7), 0)
        self.assertEqual(self.lib.tm_prepare('模型 示例'.encode()), 0)
        self.assertEqual(self.lib.tm_value().decode(), '示例')
        self.assertEqual(self.lib.tm_export(), 0)
        self.assertLess(self.lib.tm_export(), 0)
        self.assertEqual(self.lib.tm_stat(3), 1)
        self.assertLess(self.lib.tm_repeat(), 0)
        self.assertLess(self.lib.tm_new_final_without_reply(), 0)

    def test_seven_combinations_original_fixed_regex_order(self):
        for mask in range(1, 8):
            for text, hit in [('固定', bool(mask & 1)), ('播放示例', bool(mask & 2))]:
                with self.subTest(mask=mask, text=text):
                    self.start(mask=mask); self.answer(response(fields={'query':text}))
                    self.assertEqual(self.final(text), 2 if hit else 5 if mask & 4 else 1)
                    self.assertEqual(self.lib.tm_stat(0), 0 if hit or not mask & 4 else 1)

    def test_regex_rejection_cannot_be_overturned(self):
        self.start(mask=7); self.answer()
        self.assertEqual(self.final('播放'), 3)
        self.assertEqual(self.lib.tm_stat(0), 0)

    def test_failover_priority_saved_order_and_success_stops(self):
        self.start([connection('late', priority=20), connection('first'), connection('second'),
                    connection('disabled', enabled=False, priority=0)])
        self.answer(b'{}', 0); self.answer(i=1)
        self.assertEqual(self.final(), 5)
        self.assertEqual([self.lib.tm_connection(i) for i in range(2)], [b'first', b'second'])
        self.assertEqual(self.lib.tm_stat(0), 2)

    def test_bge_intent_extract_and_prompt_precedence(self):
        self.start([connection('bge', 'embedding'), connection('chat')])
        self.answer(response('intent')); self.answer(response('extract'), 1)
        self.assertEqual(self.final(), 5)
        self.assertEqual([json.loads(self.lib.tm_request(i))['task'] for i in range(2)], ['intent', 'extract'])
        self.assertEqual(self.lib.tm_prompt(0), b'connection default')
        self.assertEqual(self.lib.tm_prompt(1), b'intent override')
        self.start([connection('local', 'local_script')]); self.answer()
        self.assertEqual(self.final(scope=1, channel=1), 5)
        self.assertEqual(self.lib.tm_prompt(0), b'channel override')

    def test_other_is_terminal_no_operation(self):
        self.start([connection('one'), connection('two')]); self.answer(response(intent='other', fields={}, confidence=.1))
        self.assertEqual(self.final(), 1)
        self.assertEqual(self.lib.tm_stat(0), 1)
        self.assertLess(self.lib.tm_prepare(b'text'), 0)
        self.assertLess(self.lib.tm_export(), 0)

    def test_unknown_fields_discard_individually_defaults_stay_local(self):
        self.start(defaults=1)
        self.answer(response(fields=dict(query='示例', op='PSEUDO', flow={'run':'PSEUDO'}, row_id='FAKE')))
        self.assertEqual(self.final(), 5)
        self.assertEqual(set(json.loads(self.lib.tm_discarded())), {'op', 'flow', 'row_id'})
        self.assertNotIn(b'PRIVATE_LOCAL_DEFAULT', self.lib.tm_request(0))
        self.assertNotIn(b'mapping', self.lib.tm_request(0))
        self.assertEqual(self.lib.tm_prepare('模型 示例'.encode()), 0)
        self.assertEqual(self.lib.tm_value().decode(), '示例')

    def test_unknown_field_names_do_not_reject_valid_declared_fields(self):
        # Unknown keys are JSON data, not schema identifiers or ext_keys tags.
        for key in ('', 'unknown|key', 'x'*128, '未声明键', 'unknown,key'):
            with self.subTest(key=key):
                self.start(); self.answer(response(fields={'query':'示例', key:{'nested|key':1}}))
                self.assertEqual(self.final(), 5)
                self.assertEqual(json.loads(self.lib.tm_discarded()), [key])
                self.assertEqual(self.lib.tm_prepare('模型 示例'.encode()), 0)
                self.assertEqual(self.lib.tm_value().decode(), '示例')
                self.assertEqual(self.lib.tm_export(), 0)

    def test_decoded_duplicate_field_keys_reject_even_when_unknown(self):
        valid=encoded(response())
        for insertion in (b'"unknown":1,"\\u0075nknown":2,',
                          b'"nested":{"x":1,"\\u0078":2},',
                          b'"query":"value",'):
            with self.subTest(insertion=insertion):
                self.start(); self.answer(valid.replace(b'"fields":{',b'"fields":{'+insertion))
                self.assertEqual(self.final(), 1)
                self.assertLess(self.lib.tm_prepare('模型 示例'.encode()), 0)
                self.assertEqual(self.lib.tm_stat(3), 0)

    def test_missing_fields_use_original_default_or_pending_without_failover(self):
        for defaults in (0, 1):
            self.start([connection('one'), connection('two')], defaults=defaults)
            self.answer(response(fields={}))
            self.assertEqual(self.final(), 5)
            self.assertEqual(self.lib.tm_stat(0), 1)
            self.assertEqual(self.lib.tm_prepare('模型 示例'.encode()), 0)
            self.assertEqual(self.lib.tm_stat(5), 1 if defaults else 2)
            self.assertEqual(self.lib.tm_export(), 0 if defaults else -1)

    def test_strict_malformed_response_table_zero_dispatch(self):
        valid = encoded(response())
        cases = [b'{}', b'[]', valid+b'{}', b'```json\n'+valid+b'\n```',
            valid.replace(b'"version":1', b'"version":true'),
            valid.replace(b'"version":1', b'"version":"1"'),
            valid.replace(b'"version":1', b'"version":1.0'),
            valid.replace(b'"version":1', b'"version":1,"version":1'),
            valid.replace(b'"version":1', b'"version":1,"\\u0076ersion":1'),
            valid.replace(b'0.95', b'NaN'), valid.replace(b'0.95', b'1e999'),
            valid.replace(b'0.95', b'.95'), valid.replace(b'0.95', b'01'),
            encoded(response(request_id='wrong')), encoded(response(intent='undeclared')),
            encoded(response(op='PSEUDO')), encoded(response(error='failed')),
            encoded(response(scores=[])), encoded(response(scores=[dict(intent='demo.perform',score=.79)])),
            encoded(response(scores=[dict(intent='demo.perform',score=.95)]*2)),
            encoded(response(confidence=.79)), encoded(response(confidence=True)),
            encoded(response(fields=dict(query=None))), encoded(response(fields=dict(query=''))),
            encoded(response(fields=dict(query=123))), encoded(response(fields=dict(query=['示例']))),
            encoded(response(fields=dict(query='invented'))),
            encoded(response(fields=dict(query='x'*65))),
            valid.replace('示例'.encode(), b'\\ud800'),
            valid.replace('示例'.encode(), b'\\u0000'),
            valid.replace('示例'.encode(), b'\xff'),
            valid.replace(b'"fields":{', b'"fields":{"unknown":NaN,'),
            valid.replace(b'"fields":{', b'"fields":{"unknown":1,"unknown":2,')]
        for i, raw in enumerate(cases):
            with self.subTest(case=i):
                self.start(); self.answer(raw)
                self.assertEqual(self.final(), 1)
                self.assertLess(self.lib.tm_prepare(b'text'), 0)
                self.assertEqual(self.lib.tm_stat(3), 0)

    def test_candidate_scores_equal_near_low_missing_extra(self):
        for scores in ([.9,.9], [.9,.85], [.79,.1], [.95], [.95,.1,.2]):
            self.start(count=2)
            names=['demo.perform','demo.other','extra']
            self.answer(response(count=2, scores=[dict(intent=n, score=s) for n,s in zip(names,scores)]))
            self.assertEqual(self.final(), 1)
        self.start(count=2); self.answer(response(count=2)); self.assertEqual(self.final(), 5)

    def test_exact_threshold_and_margin_and_per_connection_timeout(self):
        self.start();self.answer(response(scores=[dict(intent='demo.perform',score=.8)],confidence=.8))
        self.assertEqual(self.final(),5)
        self.start(count=2)
        self.answer(response(count=2,scores=[dict(intent='demo.perform',score=.9),dict(intent='demo.other',score=.8)]))
        self.assertEqual(self.final(),5)
        self.start([connection('first'),connection('second')])
        self.answer(delay=3000);self.answer(i=1)
        self.assertEqual(self.final(),5)
        self.assertEqual(self.lib.tm_stat(1),1)

    def test_permissions_and_minimal_candidates_and_closed_model(self):
        d=declaration(2);d['model_intents'][1]['allow_model']=False
        self.start(count=2,decl=d);self.answer()
        self.assertEqual(self.final(),5)
        self.assertEqual([v['intent'] for v in json.loads(self.lib.tm_request(0))['candidates']],['demo.perform'])
        for mode in ('device','connection','script'):
            d=declaration()
            if mode=='script':d['model_intents'][0]['allow_model']=False
            self.start(mask=5,decl=d,connections=[connection(enabled=mode!='connection')],config=dict(enabled=mode!='device'))
            self.assertEqual(self.final(),1)
            self.assertEqual(self.lib.tm_stat(0),0)
        d=declaration();d['model_intents'][0]['intent_connections']=['unknown']
        self.start(decl=d,expected=-1)
        d=declaration();d['model_intents'][0]['extract_connections']=[]
        self.start(mask=5,decl=d);self.assertEqual(self.final(),1);self.assertEqual(self.lib.tm_stat(0),0)

    def test_payload_budget_and_request_text_are_data(self):
        self.start();self.answer(response(fields=dict(query='$(example); `literal`')))
        text='模型 $(example); `literal`'
        self.assertEqual(self.final(text),5)
        self.assertEqual(json.loads(self.lib.tm_request(0))['text'],text)
        self.assertLess(self.lib.tm_prepare(b'replaced final text'),0)
        raw=encoded(response(fields=dict(query='示例',unknown='x'*7800)))
        self.start();self.answer(raw)
        self.assertEqual(self.final(),5)
        d=declaration();d['model_intents'][0]['examples']=['x'*500]*16
        self.start(decl=d,expected=-1) # source record itself exceeds 8192 bytes

    def test_failure_in_extract_cancels_and_never_uses_late_fields(self):
        self.start([connection('bge','embedding'),connection('chat')])
        self.answer(response('intent'));self.answer(response('extract'),1,action=2)
        self.final(expected=-1)
        self.assertEqual(self.lib.tm_stat(1),1)
        self.assertLess(self.lib.tm_prepare('模型 示例'.encode()),0)

    def test_one_shot_total_budget_over_stages_and_failover(self):
        self.start([connection('bge', 'embedding', timeout_ms=7000),
                    connection('extract', capabilities=['extract'], timeout_ms=7000),
                    connection('next', timeout_ms=7000)])
        self.answer(response('intent'), delay=6000)
        self.answer(response('extract'), 1, delay=3000, rc=1)
        self.answer(response('extract'), 2, delay=999, rc=1)
        self.answer(i=3, delay=1)
        self.assertEqual(self.final(), 1)
        self.assertEqual([self.lib.tm_timeout(i) for i in range(4)], [7000,4000,1000,1])
        self.assertEqual(self.lib.tm_stat(0), 4)
        self.assertEqual(self.lib.tm_stat(3), 0)

    def test_extraction_once_across_multiple_intent_attempts(self):
        self.start([connection('bge1','embedding'), connection('bge2','embedding'),
                    connection('extract',capabilities=['extract'])])
        self.answer(response('intent')); self.answer(b'{}',1); self.answer(response('intent'),2)
        self.assertEqual(self.final(), 1)
        self.assertEqual(self.lib.tm_stat(0), 3)
        self.assertEqual([self.lib.tm_connection(i) for i in range(3)], [b'bge1',b'extract',b'bge2'])

    def test_extract_cannot_change_intent_or_splice_failed_fields(self):
        self.start([connection('bge','embedding'), connection('extract',capabilities=['extract']),connection('next')])
        self.answer(response('intent')); self.answer(response('extract',intent='demo.other'),1)
        self.answer(response('extract', fields={}),2)
        self.assertEqual(self.final(), 5)
        self.assertEqual(self.lib.tm_prepare('模型 示例'.encode()), 0)
        self.assertEqual(self.lib.tm_value(), b'')

    def test_local_unavailable_unlogged_or_unsupported_has_zero_invocations(self):
        for mode in (1,2,3):
            self.start([connection('local','local_script')]); self.lib.tm_option(mode)
            self.final(expected=-1)
            self.assertEqual(self.lib.tm_stat(0), 0)

    def test_cancel_source_invalidation_late_and_reentry(self):
        for action in (1,2,3):
            self.start(); self.answer(action=action)
            self.final(expected=-1)
            self.assertEqual(self.lib.tm_stat(1), 1)
            self.assertLess(self.lib.tm_prepare(b'text'), 0)
            self.assertEqual(self.lib.tm_stat(3), 0)
        self.start(); self.answer(action=4)
        self.assertEqual(self.final(), 5)
        self.assertLess(self.lib.tm_stat(2), 0)

    def test_regressing_monotonic_clock_cancels_without_failover(self):
        self.start([connection('one'),connection('two')]); self.answer(action=6)
        self.final(expected=-1)
        self.assertEqual(self.lib.tm_stat(0), 1)
        self.assertEqual(self.lib.tm_stat(1), 1)
        self.assertLess(self.lib.tm_prepare('模型 示例'.encode()), 0)
        self.assertEqual(self.lib.tm_stat(3), 0)

    def test_reply_only_extract_new_budget_same_intent_once(self):
        self.start([connection(timeout_ms=10000)])
        self.answer(response(fields={}), delay=9000)
        self.assertEqual(self.final(), 5)
        self.assertEqual(self.lib.tm_prepare('模型 示例'.encode()), 0)
        self.answer(response('extract'),1,delay=9000)
        self.assertEqual(self.lib.tm_reply('补充 示例'.encode()), 0)
        request=json.loads(self.lib.tm_request(1))
        self.assertEqual((request['task'],request['intent']),('extract','demo.perform'))
        self.assertNotIn('candidates',request)
        self.assertNotEqual(json.loads(self.lib.tm_request(0))['request_id'],request['request_id'])
        self.assertEqual([self.lib.tm_timeout(i) for i in range(2)],[10000,10000])
        self.assertLess(self.lib.tm_reply('再次 示例'.encode()), 0)
        self.assertLess(self.lib.tm_prepare('补充 示例'.encode()), 0)
        self.assertEqual(self.lib.tm_export(),0)

    def test_owner_caps_refusal_prevents_export(self):
        self.start(); self.answer(); self.assertEqual(self.final(),5)
        self.lib.tm_option(9)
        self.assertLess(self.lib.tm_prepare('模型 示例'.encode()),0)
        self.assertLess(self.lib.tm_export(),0)

    def test_reply_cannot_switch_mapping_even_in_same_script(self):
        self.start();self.answer(response(fields={}))
        self.assertEqual(self.final(),5)
        self.assertEqual(self.lib.tm_prepare('模型 示例'.encode()),0)
        self.lib.tm_tamper_reply();self.answer(response('extract'),1)
        self.assertLess(self.lib.tm_reply('补充 示例'.encode()),0)
        self.assertEqual(self.lib.tm_stat(0),1)
        self.assertLess(self.lib.tm_export(),0)

    def test_invalid_config_mapping_and_unsupported_typed_consumer_reject(self):
        for change in (dict(timeout_ms=499),dict(timeout_ms=10001),dict(priority=-1),
                       dict(confidence_threshold=float('nan')),dict(min_margin=1.1),dict(type='invented')):
            self.start([connection(**change)],expected=-1)
        self.start([connection('bge','embedding',capabilities=['intent','extract'])],expected=-1)
        for change in ({'mapping':dict(kind='op',app='demo',op='INVENTED',params={})},
                       {'fields':dict(query=dict(type='array',items=dict(type='string'),max=4,required=True))},
                       {'fields':dict(query=dict(type='string',max=64,required=True,normalization='date_iso8601'))}):
            d=declaration();d['model_intents'][0].update(change);self.start(decl=d,expected=-1)

    def test_original_c_cycles_normal_and_sanitized(self):
        cfg=self.work/'t283-config.json';decl=self.work/'t283-declaration.json'
        cfg.write_bytes(encoded(dict(enabled=True,connections=[connection()],intent_connections=['chat'],extract_connections=['chat'])))
        decl.write_bytes(encoded(declaration()))
        for runner in self.runners:
            p=subprocess.run([str(runner),str(self.source),str(cfg),str(decl)],capture_output=True,timeout=60,
                env={**os.environ,'ASAN_OPTIONS':'detect_leaks=1:halt_on_error=1','UBSAN_OPTIONS':'halt_on_error=1'})
            print(runner.name+': '+p.stdout.decode(),end='',flush=True)
            self.assertEqual(p.returncode,0,p.stderr.decode())
            self.assertEqual(p.stderr,b'')


    def test_scalar_integer_evidence_rejects_exponent_fragments(self):
        d = declaration()
        d['model_intents'][0]['fields']['query'] = dict(type='int', min=-1000, max=1000, required=True)
        cases = [('1e3', 1), ('1e3', 3), ('3e-12', 3), ('3e-12', -12),
                 ('3e-12', 12), ('3e+12', 3), ('3e+12', 12), ('3E+12', 12),
                 ('-3E-12', -3), ('-3E-12', -12), ('1.3e12', 3)]
        for text, value in cases:
            for separate in (False, True):
                with self.subTest(text=text, value=value, separate=separate):
                    utterance = '模型 ' + text + ('，另取 ' + str(value) if separate else '')
                    self.start(decl=d); self.answer(response(fields={'query': value}))
                    self.assertEqual(self.final(utterance), 5 if separate else 1)
                    if separate:
                        self.assertEqual(self.lib.tm_prepare(utterance.encode()), 0)
                        self.assertEqual(self.lib.tm_value(), str(value).encode())
                        self.assertEqual(self.lib.tm_export(), 0)
                        self.assertLess(self.lib.tm_export(), 0)
                    else:
                        self.assertLess(self.lib.tm_prepare(utterance.encode()), 0)
                        self.assertLess(self.lib.tm_export(), 0)
                        self.assertEqual(self.lib.tm_stat(3), 0)

    def test_scalar_schema_empty_and_composite_keys_rejected_at_each_boundary(self):
        for key in ('', 'enabled||connections'):
            self.start(config={key: True}, expected=-1)
        for key in ('', 'id||name'):
            self.start([connection(**{key: 'unexpected'})], expected=-1)
        for path, composite in (((), 'intent||examples'), (('fields', 'query'), 'type||min'),
                                (('mapping',), 'kind||app'), (('mapping', 'params', 'value'), 'slot|')):
            for key in ('', composite):
                with self.subTest(path=path, key=key):
                    d = declaration(); target = d['model_intents'][0]
                    for part in path:
                        target = target[part]
                    target[key] = 'unexpected'
                    self.start(decl=d, expected=-1)
        for where, key in (('response', ''), ('response', 'version||request_id'),
                           ('score', ''), ('score', 'intent||score')):
            r = response()
            (r if where == 'response' else r['scores'][0])[key] = 1
            self.start(); self.answer(r)
            self.assertEqual(self.final(), 1)
            self.assertLess(self.lib.tm_export(), 0)

    def test_unknown_key_diagnostics_fit_response_and_preserve_json_controls(self):
        # Short escapes used to expand threefold in diagnostics; values must
        # never be retained. NUL in a name must not alias the declared query.
        keys = ['\n' * 3600, '\b\f\x01\x1f\r\t', '\x00', 'query\x00suffix',
                '\x00first', '\x00second', '"\\/未声明']
        for key in keys:
            with self.subTest(key_length=len(key)):
                self.start()
                raw = encoded(response(fields={'query': '示例', key: {'nested\x00key': 'DISCARDED_VALUE'}}))
                self.assertLess(len(raw) + 96, 8192)
                self.answer(raw); self.assertEqual(self.final(), 5)
                diagnostic = self.lib.tm_discarded()
                self.assertEqual(json.loads(diagnostic), [key])
                self.assertLessEqual(len(diagnostic), len(raw))
                self.assertNotIn(b'DISCARDED_VALUE', diagnostic)
                self.assertEqual(self.lib.tm_prepare('模型 示例'.encode()), 0)
                self.assertEqual(self.lib.tm_value().decode(), '示例')
                self.assertEqual(self.lib.tm_export(), 0)
        self.start(); self.answer(response(fields={'query': '示例', '\x00a': 1, '\x00b': 2}))
        self.assertEqual(self.final(), 5)
        self.assertEqual(json.loads(self.lib.tm_discarded()), ['\x00a', '\x00b'])
        self.start(); self.answer(response(fields={'query\x00suffix': '示例'}))
        self.assertEqual(self.final(), 5)
        self.assertEqual(self.lib.tm_prepare('模型 示例'.encode()), 0)
        self.assertEqual(self.lib.tm_value(), b'')
        self.assertLess(self.lib.tm_export(), 0)

    def test_decoded_control_key_duplicates_in_nested_discarded_values_reject(self):
        for first, second in ((b'\\n', b'\\u000a'), (b'\\b', b'\\u0008'),
                              (b'\\u0000x', b'\\u0000\\u0078'),
                              (b'query', b'\\u0071uery')):
            for nested in (False, True):
                duplicate = b'"' + first + b'":1,"' + second + b'":2'
                extra = b'"discarded":{' + duplicate + b'},' if nested else duplicate + b','
                raw = encoded(response()).replace(b'"fields":{', b'"fields":{' + extra)
                with self.subTest(first=first, nested=nested):
                    self.start(); self.answer(raw)
                    self.assertEqual(self.final(), 1)
                    self.assertEqual(self.lib.tm_discarded(), b'')
                    self.assertLess(self.lib.tm_prepare('模型 示例'.encode()), 0)
                    self.assertLess(self.lib.tm_export(), 0)

    def test_scalar_type_range_and_existing_unicode_refusal_boundaries(self):
        d = declaration()
        d['model_intents'][0]['fields']['query'] = dict(type='int', min=-12, max=12, required=True)
        for value in (True, False, '3', 3.0, None, [], {}, -13, 13):
            self.start(decl=d); self.answer(response(fields={'query': value}))
            self.assertEqual(self.final('模型 -13 13 3'), 1)
            self.assertLess(self.lib.tm_export(), 0)
        for value in (-12, 0, 12):
            text = '模型 ' + str(value)
            self.start(decl=d); self.answer(response(fields={'query': value}))
            self.assertEqual(self.final(text), 5)
            self.assertEqual(self.lib.tm_prepare(text.encode()), 0)
            self.assertEqual(self.lib.tm_value(), str(value).encode())
        for raw in (b'3e0', b'3.0', b'03', b'+3'):
            self.start(decl=d)
            self.answer(encoded(response(fields={'query': 3})).replace(b'"query":3', b'"query":' + raw))
            self.assertEqual(self.final('模型 3'), 1)
        self.start(); self.answer(response(fields={'query': '😀'}))
        self.assertEqual(self.final('模型 😀'), 5)
        for raw in (b'\\ud83d\\ude00', b'\\ud800', b'\\u0000', b'\\b'):
            self.start(); self.answer(encoded(response()).replace('示例'.encode(), raw))
            self.assertEqual(self.final(), 1)


    def check_contextual_integer(self, cases):
        d = declaration()
        d['model_intents'][0]['fields']['query'] = dict(type='int', min=-100, max=100, required=True)
        self.lib.tm_export_value.restype = C.c_char_p
        for text, value, accepted in cases:
            with self.subTest(text=text, value=value, accepted=accepted):
                self.start(decl=d); self.answer(response(fields={'query': value}))
                self.assertEqual(self.final(text), 5 if accepted else 1)
                self.assertEqual(self.lib.tm_stat(0), 1)
                self.assertEqual(json.loads(self.lib.tm_request(0))['text'], text)
                if accepted:
                    self.assertEqual(self.lib.tm_prepare(text.encode()), 0)
                    self.assertEqual(self.lib.tm_value(), str(value).encode())
                    self.assertEqual(self.lib.tm_export(), 0)
                    self.assertEqual(self.lib.tm_export_value(), str(value).encode())
                else:
                    self.assertLess(self.lib.tm_prepare(text.encode()), 0)
                    self.assertEqual(self.lib.tm_export_value(), b'')
                self.assertLess(self.lib.tm_export(), 0)
                self.assertEqual(self.lib.tm_stat(3), int(accepted))

    def test_contextual_integer_word_adjacency(self):
        self.check_contextual_integer(contextual_integer_words())

    def test_contextual_integer_scientific_and_separate_evidence(self):
        self.check_contextual_integer(contextual_integer_scientific())

    def test_contextual_integer_signs_decimal_and_text_edges(self):
        self.check_contextual_integer(contextual_integer_signs_decimals())


import test_recognition_instruction_draft as instruction


class ModelOriginalCaller(unittest.TestCase):
    HEADER_STAGE=True
    for _name in ('run_patch','multipart','wire','receive_all','values','attempt','attach',
                 'decode','peer','record_for','bind','send','done','unchanged','hook','put',
                 'source_acquire','source_release','source_send','snapshot_files','assert_free',
                 'effects','run_caller','fixture','poll','take','script_for','policy','start','stats'):
        locals()[_name]=inspect.getattr_static(instruction.RecognitionInstruction,_name)
    run_patch=classmethod(patch_linux_copy)

    @classmethod
    def setUpClass(cls):
        instruction.RecognitionInstruction.setUpClass.__func__(cls)
        for name in ('recognition-model.h','recognition-model.inc','parameter-preparation.h',
                     'parameter-preparation.inc','test-t283-model-chain.c'):
            (cls.work/name).write_bytes((prior.DRAFT/name).read_bytes())
        cls.wrapper.write_text(cls.wrapper.read_text()+'\n#include "test-t283-model-chain.c"\n')
        cls.command+=['-DLX06_RECOGNITION_MODEL_FIXTURE','-DLX06_PARAMETER_PREPARATION_FIXTURE','-DT283_WITH_ROUTER',
                      str(prior.ROOT/'kws/lx06-installer/runtime/common/system-clock.c')]
        p=subprocess.run([*cls.command,'-shared','-fPIC','-Wl,-z,defs','-o',str(cls.work/'model-original.so')],capture_output=True)
        if p.returncode:
            raise AssertionError(p.stderr.decode())
        old=cls.lib;cls.lib=C.CDLL(str(cls.work/'model-original.so'))
        for name,fn in old.__dict__.items():
            if isinstance(fn,C._CFuncPtr):
                getattr(cls.lib,name).argtypes=fn.argtypes;getattr(cls.lib,name).restype=fn.restype
        cls.lib.tm_init.argtypes=[C.c_char_p,C.c_char_p,C.c_int,C.c_char_p,C.c_int,C.c_int]
        cls.lib.tm_answer.argtypes=[C.c_int,C.c_char_p,C.c_uint,C.c_int,C.c_int]
        cls.lib.tm_route_start.argtypes=[C.c_char_p]
        cls.lib.tm_route_event.argtypes=[C.c_char_p,C.c_size_t]
        fingerprints(cls,'official-caller')

    def setUp(self):
        instruction.RecognitionInstruction.setUp(self)
        # Pure model official entry has no fabricated fixed/regex phrase.
        self.script_for('demo.sh','')
        self.source=self.work/'t283-source';self.source.write_text('retained example\n')
        cfg=dict(enabled=True,connections=[connection('example')],intent_connections=['example'],extract_connections=['example'])
        self.assertEqual(self.lib.tm_init(encoded(cfg),encoded(declaration()),4,os.fsencode(self.source),1,0),0)
        self.policy(dict(recognition=dict(fixed_enabled=False,regex_enabled=False),model_understanding=dict(enabled=True),
            channels=dict(official=dict(mode='model',connection_id='example',prompt_override='channel override'),local=dict(mode='off'))))
        self.assertEqual(self.lib.tm_route_start(os.fsencode(self.persistent)),0)

    def tearDown(self):
        self.lib.rr_release();self.lib.tm_close()
        instruction.RecognitionInstruction.tearDown(self)

    def event(self, text='模型 示例', dialog='a08', expected=0):
        raw=encoded(dict(header=dict(namespace='SpeechRecognizer',name='RecognizeResult',dialog_id=dialog),
                         payload=dict(is_final=True,results=[dict(text=text)])))
        self.assertEqual(self.lib.tm_route_event(raw,len(raw)),expected)

    def test_real_original_official_final_prepare_and_take_once(self):
        self.lib.tm_answer(0,encoded(response()),1,0,0)
        self.event();self.event()
        self.assertEqual(self.lib.tm_stat(0),1)
        self.assertEqual(self.lib.tm_stat(3),1)
        self.assertEqual(self.lib.oi_dialog_state(b'a08'),3)

    def test_real_original_failure_never_prepares_or_dispatches(self):
        self.lib.tm_answer(0,encoded(response(op='PSEUDO')),1,0,0)
        self.event();self.assertEqual(self.lib.tm_stat(3),0)
        self.assertEqual(self.lib.tm_stat(5),0)

    def test_actual_retained_script_change_before_invocation_rejects(self):
        self.lib.tm_answer(0,encoded(response()),1,0,0)
        self.put(self.persistent/'demo.sh',b'# changed retained source\n')
        self.event(expected=-1);self.assertEqual(self.lib.tm_stat(0),0)
        self.assertEqual(self.lib.tm_stat(3),0)

    def test_actual_retained_script_change_during_invocation_rejects_late_result(self):
        self.lib.tm_answer(0,encoded(response()),1,0,5)
        self.event();self.assertEqual(self.lib.tm_stat(0),1)
        self.assertEqual(self.lib.tm_stat(1),1)
        self.assertEqual(self.lib.tm_stat(3),0)

    def test_original_router_cancel_reaches_active_call_before_it_returns(self):
        self.lib.tm_answer(0,encoded(response()),1,0,7)
        self.event()
        self.assertEqual(self.lib.tm_stat(9),1)
        self.assertEqual(self.lib.tm_stat(1),1)
        self.assertEqual(self.lib.tm_stat(3),0)


    def reset_scalar_caller(self, decl=None):
        self.lib.rr_release()
        cfg = dict(enabled=True, connections=[connection('example')],
                   intent_connections=['example'], extract_connections=['example'])
        self.assertEqual(self.lib.tm_init(encoded(cfg), encoded(decl or declaration()), 4,
                                         os.fsencode(self.source), 1, 0), 0)
        self.assertEqual(self.lib.tm_route_start(os.fsencode(self.persistent)), 0)

    def test_original_final_integer_evidence_controls_export(self):
        d = declaration()
        d['model_intents'][0]['fields']['query'] = dict(type='int', min=-100, max=100, required=True)
        cases = [('1e3', 1, False), ('1e3', 3, False), ('3e-12', -12, False),
                 ('3e+12', 12, False), ('3e-12，另取 -12', -12, True),
                 ('3e+12，另取 12', 12, True)]
        for index, (text, value, accepted) in enumerate(cases):
            with self.subTest(text=text, value=value):
                self.reset_scalar_caller(d)
                self.lib.tm_answer(0, encoded(response(fields={'query': value})), 1, 0, 0)
                self.event('模型 ' + text, dialog='scalar-' + str(index))
                self.assertEqual(self.lib.tm_stat(0), 1)
                self.assertEqual(self.lib.tm_stat(3), int(accepted))
                self.assertEqual(self.lib.tm_stat(5), 3 if accepted else 0)
                self.event('模型 ' + text, dialog='scalar-' + str(index))
                self.assertEqual(self.lib.tm_stat(3), int(accepted))

    def test_original_final_unknown_key_capacity_and_decoded_duplicates(self):
        raws = [(encoded(response(fields={'query': '示例', '\n' * 3600: 'DISCARDED_VALUE'})), True),
                (encoded(response(fields={'query': '示例', 'query\x00suffix': 'DISCARDED_VALUE'})), True),
                (encoded(response()).replace(b'"fields":{', b'"fields":{"\\b":1,"\\u0008":2,'), False),
                (encoded(response(**{'': 1})), False),
                (encoded(response(**{'version||request_id': 1})), False)]
        self.lib.tm_discarded.restype = C.c_char_p
        for index, (raw, accepted) in enumerate(raws):
            self.reset_scalar_caller()
            self.lib.tm_answer(0, raw, 1, 0, 0)
            self.event(dialog='keys-' + str(index))
            self.assertEqual(self.lib.tm_stat(3), int(accepted))
            self.assertNotIn(b'DISCARDED_VALUE', self.lib.tm_discarded())
            self.assertLessEqual(len(self.lib.tm_discarded()), len(raw))

    def test_original_record_schema_empty_and_composite_keys_refuse_before_invoke(self):
        paths = [((), 'recognition||channels'), (('recognition',), 'fixed_enabled||regex_enabled'),
                 (('channels',), 'official||local'), (('channels', 'official'), 'mode||connection_id'),
                 (('channels', 'local'), 'mode||connection_id'),
                 (('model_understanding',), 'enabled||connections')]
        for path, composite in paths:
            for key in ('', composite):
                with self.subTest(path=path, key=key):
                    self.lib.rr_release()
                    policy = dict(recognition=dict(fixed_enabled=False, regex_enabled=False),
                        model_understanding=dict(enabled=True), channels=dict(
                            official=dict(mode='model', connection_id='example', prompt_override='channel override'),
                            local=dict(mode='off')))
                    target = policy
                    for part in path:
                        target = target[part]
                    target[key] = 'unexpected'
                    self.policy(policy)
                    self.assertLess(self.lib.tm_route_start(os.fsencode(self.persistent)), 0)
                    self.assertEqual(self.lib.tm_stat(0), 0)
                    self.assertEqual(self.lib.tm_stat(3), 0)


    def check_contextual_integer_final(self, cases):
        d = declaration()
        d['model_intents'][0]['fields']['query'] = dict(type='int', min=-100, max=100, required=True)
        self.lib.tm_export_value.restype = C.c_char_p
        self.lib.tm_request.restype = C.c_char_p
        for index, (text, value, accepted) in enumerate(cases):
            with self.subTest(text=text, value=value, accepted=accepted):
                self.reset_scalar_caller(d)
                self.lib.tm_answer(0, encoded(response(fields={'query': value})), 1, 0, 0)
                dialog = 'contextual-' + str(index)
                self.event(text, dialog=dialog)
                self.assertEqual(self.lib.tm_stat(0), 1)
                self.assertEqual(json.loads(self.lib.tm_request(0))['text'], text)
                self.assertEqual(self.lib.tm_stat(5), 3 if accepted else 0)
                self.assertEqual(self.lib.tm_stat(3), int(accepted))
                self.assertEqual(self.lib.tm_export_value(), str(value).encode() if accepted else b'')
                self.event(text, dialog=dialog)
                self.assertEqual(self.lib.tm_stat(0), 1)
                self.assertLess(self.lib.tm_export(), 0)
                self.assertEqual(self.lib.tm_stat(3), int(accepted))

    def test_contextual_integer_final_word_adjacency(self):
        self.check_contextual_integer_final(contextual_integer_words())

    def test_contextual_integer_final_scientific_and_separate_evidence(self):
        self.check_contextual_integer_final(contextual_integer_scientific())

    def test_contextual_integer_final_signs_decimal_and_text_edges(self):
        # The original FINAL parser's speech[512] includes its NUL byte.
        # Keep the distinct scalar delivery cap and caller gate unchanged.
        self.check_contextual_integer_final(contextual_integer_signs_decimals(511))
        d = declaration()
        d['model_intents'][0]['fields']['query'] = dict(type='int', min=-100, max=100, required=True)
        for index, (text, value, _) in enumerate(contextual_integer_signs_decimals()[-4:]):
            with self.subTest(over_capacity=text, value=value):
                self.reset_scalar_caller(d)
                self.lib.tm_answer(0, encoded(response(fields={'query': value})), 1, 0, 0)
                self.event(text, dialog='capacity-' + str(index))
                self.event(text, dialog='capacity-' + str(index))
                self.assertEqual(self.lib.tm_stat(0), 0)
                self.assertEqual(self.lib.tm_stat(5), 0)
                self.assertLess(self.lib.tm_export(), 0)
                self.assertEqual(self.lib.tm_stat(3), 0)
                self.assertEqual(self.lib.tm_export_value(), b'')


if __name__ == '__main__':
    canonical_pinned_patch()
    if '--original-regressions' in sys.argv:
        modules=[importlib.import_module('test_'+name+'_draft') for name in
                 ('recognition_policy','recognition_record','recognition_router','recognition_instruction',
                  'parameter_preparation','parameter_reply','parameter_projection','recognition_source','recognition_channel')]
        # Only adapt original test build copies, never original test assertions.
        for module in modules:
            for cls in vars(module).values():
                if inspect.isclass(cls) and issubclass(cls,unittest.TestCase) and hasattr(cls,'run_patch'):
                    cls.run_patch=classmethod(patch_linux_copy)
        suite=unittest.TestSuite(unittest.defaultTestLoader.loadTestsFromModule(m) for m in modules)
        result=unittest.TextTestRunner(verbosity=2).run(suite)
        if result.skipped:
            raise AssertionError('skipped tests are not acceptance')
        raise SystemExit(not result.wasSuccessful())
    unittest.main(verbosity=2)

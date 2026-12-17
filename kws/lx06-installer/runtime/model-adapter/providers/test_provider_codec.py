"""Real bounded C codec tests, without provider credentials or network calls."""
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

HERE = Path(__file__).resolve().parent


class CodecTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.bin = Path(os.environ.get('PROVIDER_CODEC_TEST_BINARY', Path(cls.tmp.name)/'codec'))
        if not os.environ.get('PROVIDER_CODEC_TEST_BINARY'):
            subprocess.run(['gcc', '-O1', '-g', '-Wall', '-Wextra', '-Wno-misleading-indentation',
                            '-fsanitize=undefined', '-fno-sanitize-recover=all', str(HERE/'provider-codec.c'),
                            '-o', str(cls.bin)], check=True)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def run_codec(self, command, data):
        return subprocess.run([str(self.bin), *command], input=data.encode(), capture_output=True, timeout=5)

    def test_get_nested_and_unicode(self):
        for value in ['中文', 'a\n"b', '😀']:
            body = json.dumps({'data': [{'name': value}]})
            p = self.run_codec(['get', 'data.0.name'], body)
            self.assertEqual(p.returncode, 0, p.stderr)
            self.assertEqual(p.stdout.decode(), value)
        for path in ['data..0', '.data', 'data.', 'data.1', 'data.0.bad']:
            self.assertNotEqual(self.run_codec(['get', path], '{"data":[{"name":"ok"}]}').returncode, 0)

    def test_reject_ambiguous_and_invalid_input(self):
        bad = ['{"a":1,"a":2}', '{"a":1,"\\u0061":2}', '{"a":"\\u0000"}',
               '{"a":"\\ud800"}', '{"a":"\\udc00"}', '{"a":NaN}', '{"a":01}',
               '{"a":-}', '{"a":1.}', '{"a":1e}', '{"a":+1}', '{} {}', '{"a":trueX}']
        for body in bad:
            with self.subTest(body=body):
                self.assertNotEqual(self.run_codec(['get', 'a'], body).returncode, 0)
        self.assertNotEqual(self.run_codec(['get', 'a'], '{"a":"'+('x'*262145)+'"}').returncode, 0)

    def test_request_maps_complete_history(self):
        args = []
        for name, value in [('model', 'server-model'), ('project', 'project-x'), ('prompt', 'uuid'), ('session', 'session')]:
            p = Path(self.tmp.name)/name
            p.write_text(value)
            args.append(str(p))
        p = self.run_codec(['gemini-request', *args], json.dumps({'values': {'model': 'ignored'}, 'input': [
            {'role': 'user', 'content': '问题一'}, {'role': 'assistant', 'content': '回答一'},
            {'role': 'user', 'content': '请用两句话介绍北京故宫。'}]}))
        self.assertEqual(p.returncode, 0, p.stderr)
        body = json.loads(p.stdout)
        self.assertEqual(body['model'], 'server-model')
        self.assertEqual(body['request']['contents'][-1]['parts'][0]['text'], '请用两句话介绍北京故宫。')
        self.assertEqual(body['request']['contents'][1]['role'], 'model')
        for entry in [{'role': 'system', 'content': 'x'}, {'role': 'user', 'content': ''}]:
            self.assertNotEqual(self.run_codec(['gemini-request', *args], json.dumps({'input': [entry]})).returncode, 0)

    @staticmethod
    def event(parts=None, finish=None, extra=None):
        c = {}
        if parts is not None:
            c['content'] = {'parts': parts}
        if finish is not None:
            c['finishReason'] = finish
        response = {'candidates': [c]}
        if extra:
            response.update(extra)
        return 'data: '+json.dumps({'response': response})+'\r\n\r\n'

    def test_incremental_text_ignores_thought_and_requires_stop(self):
        wire = ': keepalive\n\n'+self.event([{'text': '秘密思考', 'thought': True}])
        wire += self.event([{'text': '北京故宫'}, {'text': '在北京。'}])
        wire += self.event(finish='STOP')
        p = self.run_codec(['gemini-stream'], wire)
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertEqual([json.loads(x) for x in p.stdout.splitlines()], [{'delta': '北京故宫'}, {'delta': '在北京。'}])

    def test_partial_or_failed_stream_never_succeeds(self):
        for wire in [self.event([{'text': '半句'}]), self.event(finish='STOP'),
                     self.event([{'text': '半句'}], 'MAX_TOKENS'),
                     self.event([{'text': '半句'}], 'STOP').rstrip('\r\n'),
                     'data: {"error":{"message":"PRIVATE RAW MESSAGE"}}\n\n',
                     self.event([{'text': '半句'}], 'STOP')+self.event([{'text': '迟到'}]),
                     'data: '+('x'*65538)+'\n\n',
                     self.event([{'text': 'x'}], 'STOP', {'promptFeedback': {'blockReason': 'SAFETY'}})]:
            with self.subTest(wire=wire[:80]):
                p = self.run_codec(['gemini-stream'], wire)
                self.assertNotEqual(p.returncode, 0)
                self.assertNotIn(b'PRIVATE RAW MESSAGE', p.stdout)
                self.assertNotIn(b'"done"', p.stdout)

    def test_models_use_real_buckets_deduplicate(self):
        p = self.run_codec(['gemini-models'], json.dumps({'buckets': [
            {'modelId': 'real-one'}, {'modelId': 'real-one'}, {'modelId': 'real-two'}]}))
        self.assertEqual(p.returncode, 0)
        self.assertEqual([v['value'] for v in json.loads(p.stdout)['options']['model']], ['real-one', 'real-two'])
        self.assertNotEqual(self.run_codec(['gemini-models'], '{"buckets":[]}').returncode, 0)

    def test_tencent_request_sends_complete_last_turn_for_server_context(self):
        args=[]
        for name,value in [('tencent-model','server-model'),('tencent-agent','HunyuanDefault')]:
            p=Path(self.tmp.name)/name;p.write_text(value);args.append(str(p))
        history=[{'role':'user','content':'旧问题'},{'role':'assistant','content':'旧回答'},
                 {'role':'user','content':'请用两句话介绍北京故宫。'}]
        p=self.run_codec(['tencent-request',*args],json.dumps({'input':history}))
        self.assertEqual(p.returncode,0,p.stderr)
        body=json.loads(p.stdout)
        self.assertEqual(body,{'model':'gpt_175B_0404','prompt':'请用两句话介绍北京故宫。',
                              'displayPrompt':'请用两句话介绍北京故宫。','plugin':'Adaptive',
                              'agentId':'HunyuanDefault','version':'v2','chatModelId':'server-model'})
        for invalid in [history[:-1],[],[{'role':'system','content':'x'}],
                        [{'role':'user','content':''}]]:
            self.assertNotEqual(self.run_codec(['tencent-request',*args],json.dumps({'input':invalid})).returncode,0)

    @staticmethod
    def tencent_event(body,event=None):
        value=body if isinstance(body,str) else json.dumps(body)
        return ('event: '+event+'\n' if event else '')+'data: '+value+'\n\n'

    def test_tencent_incremental_visible_text_and_done(self):
        e=self.tencent_event
        wire=e('thought','speech_type')+e({'type':'thought','msg':'秘密思考'})
        wire+=e({'type':'text','msg':'北京故宫'})+e({'type':'text','msg':'[ENTRY]在北京。'})+e('[DONE]')
        p=self.run_codec(['tencent-stream'],wire)
        self.assertEqual(p.returncode,0,p.stderr)
        self.assertEqual([json.loads(x) for x in p.stdout.splitlines()],
                         [{'delta':'北京故宫'},{'delta':'\n在北京。'}])
        self.assertNotIn('秘密思考'.encode(),p.stdout)

    def test_tencent_partial_moderated_replaced_and_failed_streams(self):
        e=self.tencent_event;text=e('text','speech_type')+e({'type':'text','msg':'半句'})
        for wire in [text,e('[DONE]'),text+e('[SENSITIVE]'),text+e('[LENGTH]'),
                     text+e('[DONE]').rstrip('\n'),text+e('[DONE]')+e({'type':'text','msg':'迟到'}),
                     text+e({'type':'moderation','sensitive':True})+e('[DONE]'),
                     text+e({'type':'meta','revokeQAPair':True})+e('[DONE]'),
                     text+e({'type':'text','msg':'撤回'},'message_revoke')+e('[DONE]'),
                     text+'event: error\n\n'+e('[DONE]'),text+e('private','message_cutoff')+e('[DONE]'),
                     text+e({'error':{'message':'PRIVATE RAW ERROR'}})+e('[DONE]'),
                     e({'type':'text','msg':'无语音类型'})+e('[DONE]'),
                     e('status','speech_type')+e({'type':'text','msg':'状态'})+e('[DONE]')]:
            with self.subTest(wire=wire[:100]):
                p=self.run_codec(['tencent-stream'],wire)
                self.assertNotEqual(p.returncode,0)
                self.assertNotIn(b'PRIVATE RAW ERROR',p.stdout)
                self.assertNotIn(b'"done"',p.stdout)

    def test_tencent_models_use_real_ids_labels_and_nested_submodels(self):
        models={'modelList':[{'chatModelId':'real-one','modelName':'混元模型'},
                             {'chatModelId':'real-one','modelName':'重复'},
                             {'subModelList':[{'chatModelId':'real-two'}]}]}
        p=self.run_codec(['tencent-models'],json.dumps(models))
        self.assertEqual(p.returncode,0,p.stderr)
        self.assertEqual(json.loads(p.stdout)['options']['model'],
                         [{'value':'real-one','label':'混元模型'},{'value':'real-two','label':'real-two'}])
        for models in [{'modelList':[]},{'modelList':[{'modelId':'guessed-key'}]},
                       {'code':403,'modelList':[{'chatModelId':'real-one'}]},
                       {'error':{'message':'private'},'modelList':[{'chatModelId':'real-one'}]},
                       {'modelList':[{'chatModelId':'line\nbreak'}]}]:
            self.assertNotEqual(self.run_codec(['tencent-models'],json.dumps(models)).returncode,0)


if __name__ == '__main__':
    unittest.main()

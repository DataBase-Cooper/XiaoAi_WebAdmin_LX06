"""A08 incremental original-consumer checks; real local transport still pending.

The retained original C is compiled on Linux. Deterministic model responses
exercise type/permission boundaries, not a claim of an installed provider.
"""
import ctypes as C
import inspect
import json
import os
import subprocess
import unittest

import test_t283_model_chain as core


def typed(kind, **kw):
    result = core.declaration()
    result['model_intents'][0]['fields']['query'] = dict(type=kind, required=True, **kw)
    return result


class ModelRuntime(unittest.TestCase):
    for _name in ('build', 'run_patch', 'setUp', 'tearDown', 'start', 'answer', 'final'):
        locals()[_name] = inspect.getattr_static(core.ModelChain, _name)

    @classmethod
    def setUpClass(cls):
        core.ModelChain.setUpClass.__func__(cls)
        name = 'test-t283-model-runtime.c'
        (cls.work / name).write_bytes((core.prior.DRAFT / name).read_bytes())
        cls.sources = [str(cls.work / n) for n in ('ctl-config.c', name, 'bridge-view.c')]
        cls.build('runtime.so', ['-shared', '-fPIC', '-Wl,-z,defs'])
        old = cls.lib
        cls.lib = C.CDLL(str(cls.work / 'runtime.so'))
        for name, fn in old.__dict__.items():
            if isinstance(fn, C._CFuncPtr):
                getattr(cls.lib, name).argtypes = fn.argtypes
                getattr(cls.lib, name).restype = fn.restype
        cls.lib.tm_runtime_target.argtypes = [C.c_int, C.c_int]
        cls.lib.tm_runtime_target.restype = C.c_char_p
        cls.lib.tm_runtime_null_credential.argtypes = [C.c_int]
        core.fingerprints(cls, 'runtime-scalar')

    def accepted(self, decl, value, text):
        self.start(decl=decl)
        self.answer(core.response(fields={'query': value}))
        self.assertEqual(self.final(text), 5)
        self.assertEqual(self.lib.tm_prepare(text.encode()), 0)
        expected = str(value).lower() if isinstance(value, bool) else str(value)
        self.assertEqual(self.lib.tm_value().decode(), expected)
        self.assertEqual(self.lib.tm_export(), 0)
        self.assertLess(self.lib.tm_export(), 0)

    def rejected(self, decl, value, text):
        self.start(decl=decl)
        self.answer(core.response(fields={'query': value}))
        self.assertNotEqual(self.final(text), 5)
        self.assertLess(self.lib.tm_prepare(text.encode()), 0)
        self.assertLess(self.lib.tm_export(), 0)
        self.assertEqual(self.lib.tm_stat(3), 0)

    def test_boolean_values_reach_original_prepare_and_once_export(self):
        for value in (True, False):
            with self.subTest(value=value):
                self.accepted(typed('bool'), value, '取 ' + str(value).lower())

    def test_boolean_refuses_coercion_and_fabricated_evidence(self):
        for value, text in [(1, '取 1'), (0, '取 0'), ('true', 'true'),
                            (None, 'false'), (True, 'untrue'), (False, 'falsehood'),
                            (True, 'x_true'), (False, '没有提及此值')]:
            with self.subTest(value=value, text=text):
                self.rejected(typed('bool'), value, text)

    def test_string_enum_preserves_literal_text(self):
        schema = typed('enum', values=['示例方式甲', '示例方式乙', '$(literal)'])
        for value in schema['model_intents'][0]['fields']['query']['values']:
            with self.subTest(value=value):
                self.accepted(schema, value, '取 ' + value)

    def test_enum_refuses_out_of_declaration_or_utterance(self):
        for value, text in [('other', 'other'), ('示例方式甲', '示例方式乙'),
                            (1, '1'), (True, 'true'), ('', '示例方式甲')]:
            with self.subTest(value=value):
                self.rejected(typed('enum', values=['示例方式甲', '示例方式乙']), value, text)

    def test_integer_enum_preserves_json_type_and_number_boundaries(self):
        schema = typed('enum', values=[-12, 0, 12])
        for value in (-12, 0, 12):
            self.accepted(schema, value, '取 ' + str(value))
        for value, text in [(True, 'true'), ('12', '12'), (13, '13'),
                            (12, '1e12'), (-12, '3e-12'), (12, '112'), (12, '12.0')]:
            with self.subTest(value=value, text=text):
                self.rejected(schema, value, text)
        self.start(decl=schema)
        raw = core.encoded(core.response(fields={'query': 12})).replace(b'"query":12', b'"query":12.0')
        self.answer(raw)
        self.assertNotEqual(self.final('取 12'), 5)

    def test_enum_schema_is_bounded_nonempty_homogeneous_and_unique(self):
        for values in ([], {}, ['a', 'a'], [0, -0], ['1', 1], [True], [1.0],
                       [None], [''], ['a' * 257], [2147483648], [-2147483649]):
            with self.subTest(values=values):
                self.start(decl=typed('enum', values=values), expected=-1)
        for schema in (typed('enum'), typed('enum', values=['a'], max=4),
                       typed('bool', max=4), typed('bool', values=[True, False]),
                       typed('string', max=64, values=['a']), typed('int', min=0, max=1, values=[0, 1])):
            self.start(decl=schema, expected=-1)

    def test_unknown_fields_discard_individually_after_typed_validation(self):
        self.start(decl=typed('bool'))
        self.answer(core.response(fields={'query': False, 'untrusted': {'nested': 'PRIVATE'}}))
        self.assertEqual(self.final('取 false'), 5)
        self.assertEqual(json.loads(self.lib.tm_discarded()), ['untrusted'])
        self.assertEqual(self.lib.tm_prepare('取 false'.encode()), 0)
        self.assertEqual(self.lib.tm_value(), b'false')

    def test_missing_typed_field_uses_original_one_reply_with_fixed_intent(self):
        self.start(decl=typed('enum', values=['甲', '乙']))
        self.answer(core.response(fields={}))
        self.assertEqual(self.final('请求'), 5)
        self.assertEqual(self.lib.tm_prepare('请求'.encode()), 0)
        self.assertEqual(self.lib.tm_stat(5), 2)
        self.answer(core.response(stage='extract', fields={'query': '乙'}), i=1)
        self.assertEqual(self.lib.tm_reply('乙'.encode()), 0)
        request = json.loads(self.lib.tm_request(1))
        self.assertEqual((request['task'], request['intent']), ('extract', 'demo.perform'))
        self.assertEqual(request['fields_schema']['query']['values'], ['甲', '乙'])
        self.assertEqual(self.lib.tm_value().decode(), '乙')
        self.assertEqual(self.lib.tm_export(), 0)

    def test_retained_direct_target_keeps_reference_without_resolving_secret(self):
        connections = [core.connection('first', credential_ref='env:UNRESOLVED_TEST_REFERENCE'),
                       core.connection('second', url='https://example.invalid/second', model='SECOND')]
        self.start(connections=connections)
        for i, c in enumerate(connections):
            self.assertEqual(self.lib.tm_runtime_target(i, 0).decode(), c['url'])
            self.assertEqual(self.lib.tm_runtime_target(i, 1).decode(), c['model'])
            self.assertEqual(self.lib.tm_runtime_target(i, 2).decode(), c['credential_ref'] or '')
            self.assertEqual(self.lib.tm_runtime_null_credential(i), int(c['credential_ref'] is None))
        self.answer()
        self.assertEqual(self.final(), 5)
        self.assertNotIn(b'UNRESOLVED_TEST_REFERENCE', self.lib.tm_request(0))
        self.assertEqual(self.lib.tm_runtime_target(0, 2), b'env:UNRESOLVED_TEST_REFERENCE')

    def test_null_credential_is_distinct_from_literal_null(self):
        self.start(connections=[core.connection(credential_ref='null')])
        self.assertEqual(self.lib.tm_runtime_null_credential(0), 0)
        self.assertEqual(self.lib.tm_runtime_target(0, 2), b'null')


class ModelRuntimeOfficial(unittest.TestCase):
    HEADER_STAGE = True
    for _name in ('run_patch', 'multipart', 'wire', 'receive_all', 'values', 'attempt', 'attach',
                  'decode', 'peer', 'record_for', 'bind', 'send', 'done', 'unchanged', 'hook', 'put',
                  'source_acquire', 'source_release', 'source_send', 'snapshot_files', 'assert_free',
                  'effects', 'run_caller', 'fixture', 'poll', 'take', 'script_for', 'policy', 'start',
                  'stats', 'setUp', 'tearDown', 'event', 'reset_scalar_caller'):
        locals()[_name] = inspect.getattr_static(core.ModelOriginalCaller, _name)

    @classmethod
    def setUpClass(cls):
        core.ModelOriginalCaller.setUpClass.__func__(cls)
        name = 'test-t283-model-runtime.c'
        (cls.work / name).write_bytes((core.prior.DRAFT / name).read_bytes())
        cls.wrapper.write_text(cls.wrapper.read_text() + '\n#define T283_RUNTIME_APPEND\n#include "' + name + '"\n')
        result = subprocess.run([*cls.command, '-shared', '-fPIC', '-Wl,-z,defs',
                                 '-o', str(cls.work / 'registry-original.so')], capture_output=True)
        if result.returncode:
            raise AssertionError(result.stderr.decode())
        old = cls.lib
        cls.lib = C.CDLL(str(cls.work / 'registry-original.so'))
        for name, fn in old.__dict__.items():
            if isinstance(fn, C._CFuncPtr):
                getattr(cls.lib, name).argtypes = fn.argtypes
                getattr(cls.lib, name).restype = fn.restype
        cls.lib.tm_runtime_registry_init.argtypes = [C.c_char_p] * 4
        cls.lib.tm_runtime_route_many.argtypes = [C.c_char_p]
        cls.lib.tm_runtime_arm_refresh.argtypes = [C.c_uint, C.c_uint, C.c_int, C.c_int]
        cls.lib.tm_runtime_refresh_stat.argtypes = [C.c_int]
        cls.lib.tm_request.restype = C.c_char_p
        core.fingerprints(cls, 'registry-official')

    def registry(self, *, second_mode='model', prompt='channel override', second=None, expected=0):
        self.lib.rr_release()
        first = core.declaration()
        second = second or dict(model_intents=[core.declaration(2)['model_intents'][1]])
        config = dict(enabled=True, connections=[core.connection('example')],
                      intent_connections=['example'], extract_connections=['example'])
        self.assertEqual(self.lib.tm_runtime_registry_init(core.encoded(config), core.encoded(first),
                         core.encoded(second), os.fsencode(self.source)), 0)
        self.assertEqual(self.lib.tm_runtime_registry_count(), 2)
        self.script_for('other.sh', '')
        channel = dict(mode=second_mode)
        if second_mode == 'model':
            channel.update(connection_id='example', prompt_override=prompt)
        self.policy(dict(recognition=dict(fixed_enabled=False, regex_enabled=False),
                         model_understanding=dict(enabled=True),
                         channels=dict(official=channel, local=dict(mode='off'))), 'other.sh')
        self.assertEqual(self.lib.tm_runtime_route_many(os.fsencode(self.persistent)), expected)

    def test_registry_model_only_source_cannot_borrow_other_script_permission(self):
        second = dict(model_intents=[core.declaration(2)['model_intents'][1]])
        second['model_intents'][0]['allow_model'] = False
        self.registry(second=second, expected=-1)
        self.assertEqual(self.lib.tm_stat(0), 0)

    def test_registry_original_final_selects_second_retained_script_once(self):
        self.registry()
        answer = core.response(count=2, intent='demo.other', scores=[
            dict(intent='demo.perform', score=.1), dict(intent='demo.other', score=.95)])
        self.lib.tm_answer(0, core.encoded(answer), 1, 0, 0)
        self.event(dialog='registry-second')
        self.event(dialog='registry-second')
        self.assertEqual(self.lib.tm_stat(3), 1)
        self.assertEqual(self.lib.tm_runtime_selected_target(), 1)
        request = json.loads(self.lib.tm_request(0))
        self.assertEqual([c['intent'] for c in request['candidates']], ['demo.perform', 'demo.other'])
        self.assertNotIn('mapping', request['candidates'][0])
        self.assertNotIn(b'fixture_private', self.lib.tm_request(0))

    def test_registry_off_script_candidates_are_absent_from_model_context(self):
        self.registry(second_mode='off')
        self.lib.tm_answer(0, core.encoded(core.response()), 1, 0, 0)
        self.event(dialog='registry-scope')
        self.assertEqual(self.lib.tm_stat(3), 1)
        self.assertEqual(self.lib.tm_runtime_selected_target(), 0)
        request = json.loads(self.lib.tm_request(0))
        self.assertEqual([c['intent'] for c in request['candidates']], ['demo.perform'])

    def test_registry_model_cannot_restore_a_disabled_candidate(self):
        self.registry(second_mode='off')
        self.lib.tm_answer(0, core.encoded(core.response(count=2)), 1, 0, 0)
        self.event(dialog='registry-outside')
        self.assertEqual(self.lib.tm_stat(0), 1)
        self.assertEqual(self.lib.tm_stat(3), 0)

    def test_registry_conflicting_channel_prompts_refuse_before_invocation(self):
        self.registry(prompt='different authorized prompt')
        self.lib.tm_answer(0, core.encoded(core.response(count=2)), 1, 0, 0)
        self.event(dialog='registry-conflict')
        self.assertEqual(self.lib.tm_stat(0), 0)
        self.assertEqual(self.lib.tm_stat(3), 0)

    def test_registry_source_change_and_cancellation_refuse_all_exports(self):
        for i, action in enumerate((5, 7)):
            self.registry()
            self.lib.tm_answer(0, core.encoded(core.response(count=2)), 1, 0, action)
            self.event(dialog='registry-stale-' + str(i))
            self.assertEqual(self.lib.tm_stat(0), 1)
            self.assertEqual(self.lib.tm_stat(3), 0)
            self.assertEqual(self.lib.tm_stat(1), 1)
            if action == 5:
                self.script_for('demo.sh', '')

    def test_registry_rejects_duplicate_or_foreign_source_declarations_atomically(self):
        self.lib.rr_release()
        cfg = dict(enabled=True, connections=[core.connection('example')],
                   intent_connections=['example'], extract_connections=['example'])
        for second in (core.declaration(), dict(model_intents=[]),
                       dict(model_intents=[{**core.declaration(2)['model_intents'][1], 'mapping':
                            dict(kind='op', app='demo', op='forged', params={})}])):
            with self.subTest(second=second):
                self.assertLess(self.lib.tm_runtime_registry_init(core.encoded(cfg), core.encoded(core.declaration()),
                                core.encoded(second), os.fsencode(self.source)), 0)
                self.assertEqual(self.lib.tm_runtime_registry_count(), 1)
                self.assertEqual(self.lib.tm_stat(0), 0)

    def test_typed_fields_reach_actual_official_final_and_once_export(self):
        cases = [(typed('bool'), False, '取 false'),
                 (typed('enum', values=['示例甲', '示例乙']), '示例乙', '取 示例乙'),
                 (typed('enum', values=[0, 1, 2]), 2, '取 2')]
        for i, (schema, value, text) in enumerate(cases):
            with self.subTest(value=value):
                self.reset_scalar_caller(schema)
                self.lib.tm_answer(0, core.encoded(core.response(fields={'query': value})), 1, 0, 0)
                self.event(text, dialog='typed-' + str(i))
                self.event(text, dialog='typed-' + str(i))
                self.assertEqual(self.lib.tm_stat(0), 1)
                self.assertEqual(self.lib.tm_stat(3), 1)
                self.assertEqual(self.lib.tm_stat(5), 3)

    def test_typed_invalid_and_stale_results_never_export(self):
        for i, (value, action) in enumerate([(True, 0), (1, 5), (1, 7)]):
            self.reset_scalar_caller(typed('enum', values=[0, 1]))
            self.lib.tm_answer(0, core.encoded(core.response(fields={'query': value})), 1, 0, action)
            self.event('取 1 true', dialog='typed-reject-' + str(i))
            self.assertEqual(self.lib.tm_stat(3), 0)
            if action == 5:
                self.script_for('demo.sh', '')

    def test_official_expired_status_requires_explicit_reader_gate(self):
        self.assertEqual(self.lib.tm_runtime_arm_refresh(0, 1, 0, 0), 0)
        self.lib.tm_answer(0, core.encoded(core.response()), 1, 0, 0)
        self.event(dialog='refresh-no-owner')
        self.assertEqual(self.lib.tm_runtime_refresh_stat(0), 0)
        self.assertEqual(self.lib.tm_stat(0), 0)
        self.assertEqual(self.lib.tm_stat(3), 0)

    def test_official_binding_callback_cannot_reenter_binding_or_final(self):
        self.assertEqual(self.lib.tm_runtime_bind_reentrant(), 0)
        self.assertLess(self.lib.tm_runtime_binding_stat(0), 0)
        self.assertLess(self.lib.tm_runtime_binding_stat(1), 0)
        self.assertEqual(self.lib.tm_runtime_arm_refresh(0, 1, 0, 0), 0)
        self.lib.tm_answer(0, core.encoded(core.response()), 1, 0, 0)
        self.event(dialog='refresh-bind-reentry')
        self.assertEqual(self.lib.tm_runtime_refresh_stat(0), 1)
        self.assertEqual(self.lib.tm_stat(0), 1)
        self.assertEqual(self.lib.tm_stat(3), 1)

    def test_official_fixed_match_needs_no_status_or_reader_release(self):
        self.lib.rr_release()
        self.script_for('demo.sh', '固定')
        self.policy(dict(recognition=dict(fixed_enabled=True, regex_enabled=False),
                         model_understanding=dict(enabled=True), channels=dict(
                         official=dict(mode='model', connection_id='example', prompt_override='channel override'),
                         local=dict(mode='off'))))
        self.assertEqual(self.lib.tm_route_start(os.fsencode(self.persistent)), 0)
        self.assertEqual(self.lib.tm_runtime_arm_refresh(0, 1, 0, 1), 0)
        self.assertEqual(self.lib.rr_final('固定'.encode()), 0)
        self.assertEqual(self.lib.rr_stat(0), 2)
        self.assertEqual(self.lib.tm_runtime_refresh_stat(0), 0)
        self.assertEqual(self.lib.tm_runtime_refresh_stat(1), 0)
        self.assertEqual(self.lib.tm_stat(0), 0)
        self.assertEqual(self.lib.rr_take(3, 4), 0)
        self.assertLess(self.lib.rr_take(3, 4), 0)

    def test_official_status_refresh_then_original_export_once(self):
        self.assertEqual(self.lib.tm_runtime_arm_refresh(1000, 6000, 0, 1), 0)
        self.lib.tm_answer(0, core.encoded(core.response()), 1, 0, 0)
        self.event(dialog='refresh-one')
        self.event(dialog='refresh-one')
        self.assertEqual(self.lib.tm_runtime_refresh_stat(0), 1)
        self.assertEqual(self.lib.tm_runtime_refresh_stat(1), 1)
        self.assertEqual(self.lib.tm_runtime_refresh_stat(2), 9000)
        self.assertEqual(self.lib.tm_timeout(0), 3000)
        self.assertEqual(self.lib.tm_stat(0), 1)
        self.assertEqual(self.lib.tm_stat(3), 1)

    def test_official_refresh_failure_cancel_stale_and_deadline_never_export(self):
        for i, (gate, delay, action) in enumerate(((0, 1, 1), (0, 1, 2),
                (0, 1, 3), (0, 10000, 0), (10000, 0, 0), (0, 0, 5))):
            self.reset_scalar_caller(core.declaration())
            self.assertEqual(self.lib.tm_runtime_arm_refresh(gate, delay, action, 1), 0)
            self.lib.tm_answer(0, core.encoded(core.response()), 1, 0, 0)
            self.event(dialog='refresh-failed-' + str(i))
            self.assertEqual(self.lib.tm_stat(0), 0)
            self.assertEqual(self.lib.tm_stat(3), 0)
            self.assertEqual(self.lib.tm_runtime_refresh_stat(0), 0 if gate == 10000 or action == 5 else 1)
            if action == 3:
                self.script_for('demo.sh', '')

    def test_official_refresh_keeps_disabled_script_outside_candidates(self):
        self.registry(second_mode='off')
        self.assertEqual(self.lib.tm_runtime_arm_refresh(0, 1, 0, 1), 0)
        self.lib.tm_answer(0, core.encoded(core.response()), 1, 0, 0)
        self.event(dialog='refresh-scope')
        self.assertEqual(self.lib.tm_stat(3), 1)
        self.assertEqual([c['intent'] for c in json.loads(self.lib.tm_request(0))['candidates']], ['demo.perform'])


if __name__ == '__main__':
    unittest.main(verbosity=2)

"""Complete original-format cache candidates confer no publication authority."""
import ctypes as C
import errno
import json
import unittest

import test_extension_catalog_preview_draft as prior


class View(C.Structure):
    _fields_ = [('catalog', C.c_void_p), ('bytes', C.c_void_p),
               ('length', C.c_size_t), ('current', C.c_void_p)]


class Receipt(C.Structure):
    _fields_ = [(n, C.c_int) for n in ('attempted', 'encoded', 'entered', 'observer_result', 'current_failed')]


Observe = C.CFUNCTYPE(C.c_int, C.POINTER(View), C.c_void_p)


class ExtensionCacheEncoding(prior.ExtensionCatalogPreview):
    prepare_file = 'prepare-extension-cache-encoding.py'

    @classmethod
    def compile(cls, command):
        super().compile([*command[:1], '-DLX06_EXTENSION_CACHE_ENCODING_FIXTURE', *command[1:]])

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.lib.rlbt_consume.argtypes = [C.POINTER(prior.View), Observe, C.c_void_p, C.POINTER(Receipt)]
        cls.lib.rlbt_current.argtypes = [C.POINTER(View)]
        cls.lib.rlbt_roundtrip.argtypes = [C.POINTER(View)]

    def encoding_stage(self, *, event=None, observe=None, before=None, after=None, fault=0, **kwargs):
        receipt = Receipt(*([77]*5))
        errors, seen, codes = [], [], []
        @Observe
        def observer(p, ctx):
            try:
                self.assertEqual(self.lib.rlbt_current(p), 0)
                seen.append(C.string_at(p.contents.bytes, p.contents.length))
                return 0 if observe is None else observe(p)
            except BaseException as error:
                errors.append(error)
                return -1
        def encode(p):
            self.lib.rlbt_config(fault)
            if before:
                before(p)
            codes.append(self.lib.rlbt_consume(p, observer, None, C.byref(receipt)))
            if after:
                after(p)
            return codes[-1]
        result = self.preview_stage(event=event, observe=encode, **kwargs)
        if errors:
            raise errors[0]
        self.assertEqual(self.lib.rlbt_active(), 0)
        self.assertEqual(self.outcome()[:4], [1, 1, 0, 0])
        self.executed.append(dict(method=self.id(), encoding_receipt={n: getattr(receipt, n) for n, _ in receipt._fields_},
            lengths=[len(b) for b in seen], cache_published=False, original_job_terminal_proven=False))
        return result, receipt, seen, codes

    def parse_encoded(self, raw):
        header, payload = raw.split(b'\n', 1)
        a, b, c = map(int, header.split())
        self.assertEqual(a+b+c, len(payload))
        self.assertEqual(len(raw), len(header)+1+a+b+c)
        self.assertLessEqual(len(raw), self.lib.rlbt_capacity())
        return payload[:a], payload[a:a+b], payload[a+b:]

    def assert_encoded(self, result):
        outer, r, seen, codes = result
        self.assertEqual((outer[0][0][0][0], codes), (0, [0]))
        self.assertEqual([getattr(r, n) for n, _ in r._fields_], [1, 1, 1, 0, 0])
        self.assertEqual(len(seen), 1)
        return self.parse_encoded(seen[0])

    def test_encoding_original_whole_declaration_options_values_and_real_roundtrip(self):
        event = dict(options=dict(model=[dict(value='candidate', label='Candidate')]), values=dict(model='candidate'))
        declared, options, values = self.assert_encoded(self.encoding_stage(event=event,
            observe=lambda p: self.lib.rlbt_roundtrip(p)))
        self.assertEqual(json.loads(declared), self.schema)
        self.assertEqual(json.loads(options), dict(options=event['options']))
        self.assertEqual(json.loads(values), dict(values=event['values']))

    def test_encoding_message_keeps_all_original_options_and_saved_current(self):
        self.write_cache(current=dict(values=dict(model='fresh')))
        self.session.load()
        _, options, values = self.assert_encoded(self.encoding_stage(observe=lambda p: self.lib.rlbt_roundtrip(p)))
        self.assertEqual([o['value'] for o in json.loads(options)['options']['model']], ['fresh', 'other'])
        self.assertEqual(json.loads(values), dict(values=dict(model='fresh')))

    def test_encoding_empty_current_does_not_invent_a_value_or_second_json_record(self):
        _, options, values = self.assert_encoded(self.encoding_stage(observe=lambda p: self.lib.rlbt_roundtrip(p)))
        self.assertTrue(options)
        self.assertEqual(values, b'')

    def test_encoding_two_fields_remain_one_complete_original_format(self):
        self.schema['fields'].append(dict(name='model2', label='Second', type='select', dynamic=True, options=['seed2']))
        self.declare()
        self.write_cache(options=dict(options=dict(model=[dict(value='fresh', label='Fresh')],
                                                  model2=[dict(value='kept', label='Kept')])) )
        self.session.load()
        _, options, values = self.assert_encoded(self.encoding_stage(event=dict(values=dict(model='fresh', model2='kept')),
            observe=lambda p: self.lib.rlbt_roundtrip(p)))
        self.assertEqual(set(json.loads(options)['options']), {'model', 'model2'})
        self.assertEqual(json.loads(values), dict(values=dict(model='fresh', model2='kept')))

    def test_encoding_complete_escaped_unicode_bytes_survive_original_loader(self):
        value, label = 'v'*120+'示例', 'L'*145+'"\\示'
        event = dict(options=dict(model=[dict(value=value, label=label)]), values=dict(model=value))
        _, options, values = self.assert_encoded(self.encoding_stage(event=event,
            observe=lambda p: self.lib.rlbt_roundtrip(p)))
        self.assertEqual(json.loads(options), dict(options=event['options']))
        self.assertEqual(json.loads(values), dict(values=event['values']))

    def test_encoding_large_catalogue_is_complete_without_truncation(self):
        rows = [dict(value=str(i)+'v'*120, label='L'*56) for i in range(32)]
        event = dict(options=dict(model=rows), values=dict(model=rows[-1]['value']))
        _, options, values = self.assert_encoded(self.encoding_stage(event=event,
            observe=lambda p: self.lib.rlbt_roundtrip(p)))
        self.assertGreater(len(options), 6500)
        self.assertEqual(json.loads(options)['options']['model'], rows)
        self.assertEqual(json.loads(values)['values']['model'], rows[-1]['value'])

    def test_encoding_partial_sink_write_uses_original_complete_write_loop(self):
        self.assert_encoded(self.encoding_stage(fault=2, observe=lambda p: self.lib.rlbt_roundtrip(p)))

    def test_encoding_eintr_uses_original_write_loop_without_new_attempt(self):
        self.assert_encoded(self.encoding_stage(fault=6, observe=lambda p: self.lib.rlbt_roundtrip(p)))

    def test_encoding_sink_failures_close_original_phase_and_never_publish_partial(self):
        for fault in (1, 3, 4, 5, 7):
            event = dict(values=dict(model='fresh'))
            outer, r, seen, codes = self.encoding_stage(event=event, fault=fault)
            self.assertEqual((outer[0][0][0][0], r.attempted, r.encoded, r.entered, r.current_failed, seen, codes),
                             (1, 1, 0, 0, 1, [], [-1]))

    def test_encoding_invalid_expired_pointers_do_not_follow_members_or_touch_receipt(self):
        @Observe
        def forbidden(p, ctx):
            raise AssertionError('invalid observer')
        r = Receipt(*([77]*5))
        for pointer in (None, C.cast(1, C.POINTER(prior.View))):
            self.assertLess(self.lib.rlbt_consume(pointer, forbidden, None, C.byref(r)), 0)
            self.assertEqual(r.attempted, 77)
        saved = []
        self.assert_encoded(self.encoding_stage(observe=lambda p: saved.append(C.cast(p, C.c_void_p).value) or 0))
        self.assertLess(self.lib.rlbt_current(C.cast(saved[0], C.POINTER(View))), 0)

    def test_encoding_null_callback_receipt_is_inert_and_once_cannot_retry(self):
        @Observe
        def forbidden(p, ctx):
            raise AssertionError('recursive observer')
        def before(p):
            r = Receipt(*([77]*5))
            self.assertLess(self.lib.rlbt_consume(p, Observe(), None, C.byref(r)), 0)
            self.assertLess(self.lib.rlbt_consume(p, forbidden, None, None), 0)
            self.assertEqual((r.attempted, self.lib.rlbt_attempted()), (77, 0))
        def observe(p):
            r = Receipt(*([77]*5))
            self.assertLess(self.lib.rlbt_consume(C.cast(p.contents.catalog, C.POINTER(prior.View)), forbidden, None, C.byref(r)), 0)
            self.assertEqual(r.attempted, 77)
            return 0
        def after(p):
            r = Receipt(*([77]*5))
            self.assertLess(self.lib.rlbt_consume(p, forbidden, None, C.byref(r)), 0)
            self.assertEqual((r.attempted, self.lib.rlbt_attempted()), (77, 1))
        self.assert_encoded(self.encoding_stage(before=before, observe=observe, after=after))

    def test_encoding_each_view_member_and_full_bytes_are_latched(self):
        for field in ('catalog', 'bytes', 'length', 'current', 'bytes_start', 'bytes_end', 'padding'):
            def observe(p):
                v = p.contents
                if field.startswith('bytes_') or field == 'padding':
                    offset = 0 if field == 'bytes_start' else v.length-1 if field == 'bytes_end' else v.length
                    address = v.bytes+offset
                    old = C.string_at(address, 1)
                    C.memmove(address, b'!', 1)
                else:
                    old = getattr(v, field)
                    setattr(v, field, 1)
                self.assertLess(self.lib.rlbt_current(p), 0)
                if field.startswith('bytes_') or field == 'padding':
                    C.memmove(address, old, 1)
                else:
                    setattr(v, field, old)
                self.assertLess(self.lib.rlbt_current(p), 0)
                return 0
            outer, r, _, _ = self.encoding_stage(observe=observe)
            self.assertEqual((outer[0][0][0][0], r.current_failed), (1, 1))

    def test_encoding_observer_failure_preserves_original_pending_and_v2(self):
        outer, r, _, _ = self.encoding_stage(observe=lambda p: -9)
        self.assertEqual((outer[0][0][0][0], r.observer_result, r.current_failed), (1, -9, 1))

    def test_encoding_state_replacement_revokes_even_identical_encoded_bytes(self):
        def observe(p):
            self.output()
            self.assertLess(self.lib.rlbt_current(p), 0)
            return 0
        outer, r, _, _ = self.encoding_stage(observe=observe)
        self.assertEqual((outer[0][0][0][0], r.current_failed), (1, 1))

    def test_encoding_source_revocation_and_deadline_do_not_reset_authority(self):
        for kind in ('source', 'deadline'):
            def observe(p):
                if kind == 'source':
                    self.state('autostart', b'off')
                else:
                    self.lib.rxb_fault(1, 10000)
                self.assertLess(self.lib.rlbt_current(p), 0)
                return 0
            try:
                outer, r, _, _ = self.encoding_stage(observe=observe)
                self.assertEqual((outer[0][0][0][0], r.current_failed), (1, 1))
            finally:
                (self.runtime_policy/'autostart').unlink(missing_ok=True)

    def test_encoding_revocation_during_original_gate_prevents_borrow(self):
        def gate():
            if self.lib.rlbt_active():
                self.state('autostart', b'off')
            return True
        try:
            outer, r, seen, _ = self.encoding_stage(gate=gate)
            self.assertEqual((outer[0][0][0][0], r.encoded, r.entered, r.current_failed, seen), (1, 0, 0, 1, []))
        finally:
            (self.runtime_policy/'autostart').unlink(missing_ok=True)

    def test_encoding_original_status_callback_reentry_is_inert(self):
        active, attempts = [], []
        @Observe
        def forbidden(p, ctx):
            raise AssertionError('recursive observer')
        def before(p):
            active.append(p)
        def gate():
            if active and self.lib.rlbt_active():
                r = Receipt(*([77]*5))
                attempts.append(self.lib.rlbt_consume(active[0], forbidden, None, C.byref(r)))
                self.assertEqual(r.attempted, 77)
            return True
        self.assert_encoded(self.encoding_stage(before=before, gate=gate))
        self.assertTrue(attempts)
        self.assertTrue(all(rc < 0 for rc in attempts))

    def test_encoding_original_128_rpc_budget_exhaustion_retains_responsibility(self):
        self.assertEqual(self.lib.rxb_config(2000, 128), 0)
        receipt, rejected = Receipt(), []
        @Observe
        def observe(p, ctx):
            for _ in range(129):
                if self.lib.rlbt_current(p) < 0:
                    rejected.append(True)
                    return 0
            return -9
        def encode(p):
            self.lib.rlbt_config(0)
            return self.lib.rlbt_consume(p, observe, None, C.byref(receipt))
        outer, _, _, _ = self.preview_stage(observe=encode)
        self.assertEqual((outer[0][0][0], receipt.attempted, receipt.encoded, receipt.entered,
                          receipt.current_failed, rejected), (1, 1, 1, 1, 1, [True]))
        self.assertEqual(self.lib.rlbt_active(), 0)
        self.assertEqual(self.outcome()[:4], [1, 1, 0, 0])
        self.assertEqual((self.lib.rxb_value(1), self.lib.rxb_value(2)), (errno.E2BIG, 128))

    def test_encoding_does_not_keep_fd_or_terminal_setting_publication_rights(self):
        def observe(p):
            self.assertEqual(self.retained()[:6], [1, 1, 3, 1, 0, 0])
            self.executed.append(dict(method=self.id(), encoding_host_bytes=self.lib.rlbt_size(),
                capacity=self.lib.rlbt_capacity(), complete_resource_budget_proven=False))
            return 0
        self.assert_encoded(self.encoding_stage(observe=observe))

    def test_encoding_original_source_drift_refuses_before_generation(self):
        fake = self.work/'encoding-drift'
        (fake/'webd').mkdir(parents=True)
        original = prior.prior.exchange.KEEPER.parent.parent/'webd/app-extension-options.h'
        (fake/'webd/app-extension-options.h').write_bytes(original.read_bytes()+b'\n')
        destination = fake/'not-generated'
        with self.assertRaisesRegex(ValueError, 'original cache encoder source drift'):
            self.prepare.prepare(fake/'robust/keeper.c', self.wrapper, destination)
        self.assertFalse(destination.exists())

    def test_encoding_native_same_owner_original_disk_writer_loader_roundtrip(self):
        self.test_snapshot_native_same_uid_output_original_decoder()


def load_tests(loader, tests, pattern):
    return unittest.TestSuite(ExtensionCacheEncoding(n) for n in
        loader.getTestCaseNames(ExtensionCacheEncoding) if n.startswith('test_encoding_'))


if __name__ == '__main__':
    unittest.main()

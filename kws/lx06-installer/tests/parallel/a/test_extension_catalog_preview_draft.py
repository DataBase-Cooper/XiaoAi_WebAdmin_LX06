"""Single-event candidates never publish a catalogue or self-authorize values."""
import ctypes as C
import errno
import json
import unittest

import test_extension_state_snapshot_draft as prior


class View(C.Structure):
    _fields_ = [('snapshot', C.c_void_p), ('options', C.c_void_p), ('values', C.c_void_p),
               ('options_length', C.c_size_t), ('values_length', C.c_size_t), ('current', C.c_void_p)]


class Receipt(C.Structure):
    _fields_ = [(n, C.c_int) for n in
               ('attempted', 'merged', 'validated', 'entered', 'observer_result', 'current_failed')]


Observe = C.CFUNCTYPE(C.c_int, C.POINTER(View), C.c_void_p)


class ExtensionCatalogPreview(prior.ExtensionStateSnapshot):
    prepare_file = 'prepare-extension-catalog-preview.py'

    @classmethod
    def compile(cls, command):
        super().compile([*command[:1], '-DLX06_EXTENSION_CATALOG_PREVIEW_FIXTURE', *command[1:]])

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.lib.rlat_consume.argtypes = [C.POINTER(prior.View), Observe, C.c_void_p, C.POINTER(Receipt)]
        cls.lib.rlat_current.argtypes = [C.POINTER(View)]

    def preview_stage(self, *, event=None, observe=None, before=None, after=None, **kwargs):
        receipt = Receipt(*([77]*6))
        seen, errors, codes = [], [], []
        before_cache = (self.cache/'dynamic.json').read_bytes()
        @Observe
        def observer(p, ctx):
            try:
                v = p.contents
                self.assertEqual(self.lib.rlat_current(p), 0)
                seen.append(dict(options=json.loads(C.string_at(v.options, v.options_length) or b'{}'),
                                 values=json.loads(C.string_at(v.values, v.values_length) or b'{}')))
                return 0 if observe is None else observe(p)
            except BaseException as error:
                errors.append(error)
                return -1
        def snapshot(p):
            if before:
                before(p)
            codes.append(self.lib.rlat_consume(p, observer, None, C.byref(receipt)))
            if after:
                after(p)
            return codes[-1]
        raw = json.dumps(dict(running=False, exit=0, values_updated=True,
                              event=event or dict(message='synthetic output'))).encode()
        result, snapshot_receipt, _ = self.snapshot_stage(raw=raw, observe=snapshot, **kwargs)
        if errors:
            raise errors[0]
        self.assertEqual(self.lib.rlat_active(), 0)
        self.assertEqual((self.cache/'dynamic.json').read_bytes(), before_cache)
        self.assertEqual(self.stored_version(), '0002')
        self.assert_consumed()
        self.executed.append(dict(method=self.id(), preview_receipt={n: getattr(receipt, n) for n, _ in receipt._fields_},
            observed=len(seen), cache_published=False, settings_written=False, actual_job_execution=False))
        return result, receipt, seen, codes

    def test_catalog_same_snapshot_original_merge_new_option_and_value(self):
        event = dict(options=dict(model=[dict(value='candidate', label='Candidate')]), values=dict(model='candidate'))
        result, r, seen, codes = self.preview_stage(event=event)
        self.assertEqual((result[0][0][0], codes), (0, [0]))
        self.assertEqual([getattr(r, n) for n, _ in r._fields_], [1, 1, 1, 1, 0, 0])
        self.assertEqual(seen, [dict(options=dict(options=event['options']), values=dict(values=event['values']))])

    def test_catalog_message_preserves_original_whole_catalogue_and_current(self):
        self.write_cache(current=dict(values=dict(model='fresh')))
        self.session.load()
        result, r, seen, _ = self.preview_stage()
        self.assertEqual((result[0][0][0], r.validated), (0, 1))
        self.assertEqual([o['value'] for o in seen[0]['options']['options']['model']], ['fresh', 'other'])
        self.assertEqual(seen[0]['values'], dict(values=dict(model='fresh')))

    def test_catalog_unlisted_report_is_not_its_own_saved_current_exception(self):
        result, r, seen, codes = self.preview_stage(event=dict(values=dict(model='unlisted')))
        self.assertEqual((result[0][0][0], r.merged, r.validated, r.current_failed, seen, codes), (1, 1, 0, 1, [], [-1]))

    def test_catalog_original_seed_default_and_fetched_option_are_allowed(self):
        for value in ('seed', 'fresh', 'other'):
            result, r, seen, _ = self.preview_stage(event=dict(values=dict(model=value)))
            self.assertEqual((result[0][0][0], r.validated), (0, 1))
            self.assertEqual(seen[0]['values']['values']['model'], value)

    def test_catalog_previously_saved_id_remains_allowed_without_new_allowlist_entry(self):
        self.write_cache(current=dict(values=dict(model='previous')))
        self.session.load()
        result, r, seen, _ = self.preview_stage(event=dict(options=dict(model=[]), values=dict(model='previous')))
        self.assertEqual((result[0][0][0], r.validated), (0, 1))
        self.assertEqual(seen[0]['values']['values']['model'], 'previous')

    def test_catalog_new_id_cannot_replace_prior_saved_exception_by_report(self):
        self.write_cache(current=dict(values=dict(model='previous')))
        self.session.load()
        result, r, seen, _ = self.preview_stage(event=dict(values=dict(model='invented')))
        self.assertEqual((result[0][0][0], r.validated, seen), (1, 0, []))

    def test_catalog_options_replace_same_field_and_keep_other_fields(self):
        self.schema['fields'].append(dict(name='model2', label='Second', type='select', dynamic=True, options=['seed2']))
        self.declare()
        self.write_cache(options=dict(options=dict(model=[dict(value='fresh', label='Fresh')],
                                                  model2=[dict(value='kept', label='Kept')])) )
        self.session.load()
        result, r, seen, _ = self.preview_stage(event=dict(options=dict(model=[dict(value='new', label='New')]),
                                                         values=dict(model='new', model2='kept')))
        self.assertEqual((result[0][0][0], r.validated), (0, 1))
        self.assertEqual(seen[0]['options']['options'], dict(model=[dict(value='new', label='New')],
                                                           model2=[dict(value='kept', label='Kept')]))

    def test_catalog_merged_total_option_count_is_bounded_not_per_event_only(self):
        self.schema['fields'].append(dict(name='model2', label='Second', type='select', dynamic=True, options=['seed2']))
        self.declare()
        self.write_cache(options=dict(options=dict(model=[dict(value='fresh', label='Fresh')]+
            [dict(value='v'+str(i), label='V'+str(i)) for i in range(63)])))
        self.session.load()
        result, r, seen, _ = self.preview_stage(event=dict(options=dict(model2=[dict(value='extra', label='Extra')])))
        self.assertEqual((result[0][0][0], r.merged, r.validated, seen), (1, 0, 0, []))

    def test_catalog_forged_or_expired_pointer_does_not_touch_receipt(self):
        @Observe
        def forbidden(p, ctx):
            raise AssertionError('invalid callback')
        r = Receipt(*([77]*6))
        for pointer in (None, C.cast(1, C.POINTER(prior.View))):
            self.assertLess(self.lib.rlat_consume(pointer, forbidden, None, C.byref(r)), 0)
            self.assertEqual(r.attempted, 77)
        saved = []
        self.preview_stage(observe=lambda p: saved.append(C.cast(p, C.c_void_p).value) or 0)
        self.assertLess(self.lib.rlat_current(C.cast(saved[0], C.POINTER(View))), 0)

    def test_catalog_once_and_nested_calls_are_inert(self):
        @Observe
        def forbidden(p, ctx):
            raise AssertionError('nested observer')
        def observe(p):
            r = Receipt(*([77]*6))
            self.assertLess(self.lib.rlat_consume(C.cast(p.contents.snapshot, C.POINTER(prior.View)),
                                                 forbidden, None, C.byref(r)), 0)
            self.assertEqual(r.attempted, 77)
            return 0
        def after(p):
            r = Receipt(*([77]*6))
            self.assertLess(self.lib.rlat_consume(p, forbidden, None, C.byref(r)), 0)
            self.assertEqual(r.attempted, 77)
            self.assertEqual(self.lib.rlat_attempted(), 1)
        self.assertEqual(self.preview_stage(observe=observe, after=after)[0][0][0][0], 0)

    def test_catalog_null_observer_or_receipt_does_not_consume_attempt(self):
        @Observe
        def forbidden(p, ctx):
            raise AssertionError('invalid observer')
        def before(p):
            r = Receipt(*([77]*6))
            self.assertLess(self.lib.rlat_consume(p, Observe(), None, C.byref(r)), 0)
            self.assertLess(self.lib.rlat_consume(p, forbidden, None, None), 0)
            self.assertEqual((r.attempted, self.lib.rlat_attempted()), (77, 0))
        self.assertEqual(self.preview_stage(before=before)[0][0][0][0], 0)

    def test_catalog_public_max_value_and_label_keep_complete_unicode_bytes(self):
        value, label = 'v'*128, 'L'*156+'示'
        event = dict(options=dict(model=[dict(value=value, label=label)]), values=dict(model=value))
        result, r, seen, _ = self.preview_stage(event=event)
        self.assertEqual((result[0][0][0], r.validated), (0, 1))
        self.assertEqual(seen[0]['options']['options'], event['options'])
        self.assertEqual(seen[0]['values']['values'], event['values'])

    def test_catalog_each_view_member_and_candidate_bytes_are_latched(self):
        for field in ('snapshot', 'options', 'values', 'options_length', 'values_length', 'current', 'bytes'):
            def observe(p):
                v = p.contents
                if field == 'bytes':
                    old = C.string_at(v.options, 1)
                    C.memmove(v.options, b'!', 1)
                else:
                    old = getattr(v, field)
                    setattr(v, field, 1)
                self.assertLess(self.lib.rlat_current(p), 0)
                if field == 'bytes':
                    C.memmove(v.options, old, 1)
                else:
                    setattr(v, field, old)
                self.assertLess(self.lib.rlat_current(p), 0)
                return 0
            result, r, _, _ = self.preview_stage(observe=observe)
            self.assertEqual((result[0][0][0], r.current_failed), (1, 1))

    def test_catalog_observer_error_closes_original_phase_preserving_responsibility(self):
        result, r, _, _ = self.preview_stage(observe=lambda p: -9)
        self.assertEqual((result[0][0][0], r.observer_result, r.current_failed), (1, -9, 1))
        self.assertEqual(self.outcome()[:4], [1, 1, 0, 0])

    def test_catalog_snapshot_replacement_revokes_candidate(self):
        def observe(p):
            self.output()
            self.assertLess(self.lib.rlat_current(p), 0)
            return 0
        result, r, _, _ = self.preview_stage(observe=observe)
        self.assertEqual((result[0][0][0], r.current_failed), (1, 1))

    def test_catalog_source_and_deadline_share_original_budget(self):
        for kind in ('source', 'deadline'):
            def observe(p):
                if kind == 'source':
                    self.state('autostart', b'off')
                elif kind == 'deadline':
                    self.lib.rxb_fault(1, 10000)
                self.assertLess(self.lib.rlat_current(p), 0)
                return 0
            try:
                result, r, _, _ = self.preview_stage(observe=observe)
                self.assertEqual((result[0][0][0], r.current_failed), (1, 1))
            finally:
                (self.runtime_policy/'autostart').unlink(missing_ok=True)

    def test_catalog_explicit_original_128_rpc_input_is_not_reset(self):
        self.assertEqual(self.lib.rxb_config(2000, 128), 0)
        def observe(p):
            for _ in range(129):
                if self.lib.rlat_current(p) < 0:
                    return 0
            self.fail('original budget reset')
        result, r, _, _ = self.preview_stage(observe=observe)
        self.assertEqual((result[0][0][0], r.current_failed), (1, 1))
        self.assertEqual((self.lib.rxb_value(1), self.lib.rxb_value(2)), (errno.E2BIG, 128))

    def test_catalog_source_revocation_during_original_check_prevents_observation(self):
        def gate():
            if self.lib.rlat_active():
                self.state('autostart', b'off')
            return True
        try:
            result, r, seen, _ = self.preview_stage(gate=gate)
            self.assertEqual((result[0][0][0], r.current_failed, r.entered, seen), (1, 1, 0, []))
        finally:
            (self.runtime_policy/'autostart').unlink(missing_ok=True)

    def test_catalog_original_status_callback_reentry_cannot_observe(self):
        active, attempts = [], []
        @Observe
        def forbidden(p, ctx):
            raise AssertionError('recursive observer')
        def before(p):
            active.append(p)
        def gate():
            if active and self.lib.rlat_active():
                r = Receipt(*([77]*6))
                attempts.append(self.lib.rlat_consume(active[0], forbidden, None, C.byref(r)))
                self.assertEqual(r.attempted, 77)
            return True
        self.assertEqual(self.preview_stage(before=before, gate=gate)[0][0][0][0], 0)
        self.assertTrue(attempts)
        self.assertTrue(all(rc < 0 for rc in attempts))

    def test_catalog_no_new_fd_or_setting_or_terminal_right(self):
        def observe(p):
            self.assertEqual(self.retained()[:6], [1, 1, 3, 1, 0, 0])
            self.assertEqual(self.outcome()[:4], [1, 1, 0, 0])
            self.executed.append(dict(method=self.id(), preview_host_bytes=self.lib.rlat_size(),
                temporary_schema_host_bytes=self.lib.rlat_schema_size(), complete_resource_budget_proven=False))
            return 0
        self.assertEqual(self.preview_stage(observe=observe)[0][0][0][0], 0)

    def test_catalog_original_function_source_drift_refuses_before_generation(self):
        fake = self.work/'preview-drift'
        (fake/'webd').mkdir(parents=True)
        original = prior.exchange.KEEPER.parent.parent/'webd/app-extension-options.h'
        (fake/'webd/app-extension-options.h').write_bytes(original.read_bytes()+b'\n')
        destination = fake/'not-generated'
        with self.assertRaisesRegex(ValueError, 'original catalogue functions source drift'):
            self.prepare.prepare(fake/'robust/keeper.c', self.wrapper, destination)
        self.assertFalse(destination.exists())

    def test_catalog_native_same_uid_writer_original_merge_no_publication(self):
        # Parent driver keeps all original assertions, resource and FD checks.
        self.test_snapshot_native_same_uid_output_original_decoder()


def load_tests(loader, tests, pattern):
    return unittest.TestSuite(ExtensionCatalogPreview(name) for name in
        loader.getTestCaseNames(ExtensionCatalogPreview) if name.startswith('test_catalog_'))


if __name__ == '__main__':
    unittest.main()

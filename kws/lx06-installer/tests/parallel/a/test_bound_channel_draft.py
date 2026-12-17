"""Same effective cfg -> LOCAL candidates -> real WINDOW -> by-value WT1 sink."""
import ctypes as C
import hashlib
import importlib
import os
from pathlib import Path
import subprocess
import unittest

native = importlib.import_module('test_declaration_reader_draft')
ROOT, SETTINGS = native.ROOT, native.DRAFT
WT1 = SETTINGS.parent / 'wt1-draft'
Result = native.Result


class Outcome(C.Structure):
    _fields_ = [('status', C.c_int), ('match', Result), ('prompt', C.c_char * 96),
               ('text', C.c_char * 513), ('readers', C.c_int), ('pending', C.c_int)]


class Delivery(C.Structure):
    _fields_ = [('owner', C.c_uint64), ('epoch', C.c_uint64), ('consumed', C.c_int),
               ('line', C.c_int), ('legacy', C.c_int), ('script', C.c_char * 65),
               ('source', C.c_char * 9), ('text', C.c_char * 513), ('match', Result)]


class BoundChannel(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Reuse the exact pinned parser/matcher TMP preparation and its original
        # reader fault hooks. No other tests or runners execute during setup.
        support = native.DeclarationReader
        support.setUpClass()
        cls.addClassCleanup(support.doClassCleanups)
        cls.work = support.work
        cls.base_flags = [*support.flags, '-DLX06_TEST_FIXTURE_ONLY',
                          '-DLX06_BOUND_CHANNEL_FIXTURE', '-I', str(cls.work),
                          '-Wl,--wrap=lx06_template_match']
        channel = (ROOT / 'kws/lx06-installer/hooks/xiaoai/channel-route.h').read_bytes()
        if hashlib.sha256(channel).hexdigest()!='8920282abe1b4850f845b417f9e1c7311d35086b8f6bd12f04fa2b4552d2e52a':
            raise AssertionError('original channel contract drift')
        (cls.work / 'channel-route.h').write_bytes(channel)
        for name in ('bound-channel.h', 'bound-channel.c', 'dispatch-draft.h',
                     'dispatch-draft.c', 'test-bound-channel.c'):
            (cls.work / name).write_bytes((WT1 / name).read_bytes())
        cls.sources = [str(cls.work / name) for name in ('ctl-config.c', 'test-declaration-reader.c',
                       'listen-window.c', 'dispatch-draft.c', 'bound-channel.c', 'test-bound-channel.c')]
        cls.build('bound.so', ['-shared', '-fPIC', '-Wl,-z,defs'])
        lib = cls.lib = C.CDLL(str(cls.work / 'bound.so'))
        lib.bc_fixture_new.restype = C.c_void_p
        for name in ('bc_fixture_free', 'bc_retire'):
            getattr(lib, name).argtypes = [C.c_void_p]
        lib.bc_start.argtypes = [C.c_void_p, C.c_void_p, C.c_char_p, C.c_char_p, C.c_char_p,
                                 C.c_uint64, C.c_uint64, C.c_uint64, C.c_int]
        lib.bc_final.argtypes = [C.c_void_p, C.c_char_p]
        lib.bc_option.argtypes = [C.c_void_p, C.c_int, C.c_int]
        lib.bc_stat.argtypes = [C.c_void_p, C.c_int]
        lib.bc_speech.argtypes = [C.c_void_p, C.c_int, C.c_uint64]
        lib.bc_poll.argtypes = [C.c_void_p, C.c_uint64, C.POINTER(Outcome)]
        lib.bc_feed.argtypes = lib.bc_cancel.argtypes = [C.c_void_p, C.c_uint64]
        lib.bc_prompt_done.argtypes = [C.c_void_p, C.c_int, C.c_uint64, C.c_uint64, C.c_uint64]
        lib.bc_take.argtypes = [C.c_void_p, C.c_uint64, C.c_uint64, C.POINTER(Delivery)]
        lib.bc_channel_size.restype = C.c_size_t
        lib.cfg_parse.argtypes = [C.c_char_p, C.c_size_t, C.c_void_p]
        lib.decl_read_fd.argtypes = [C.c_int, C.c_void_p]
        lib.decl_test_override.argtypes = [C.c_void_p, C.c_char_p, C.c_char_p, C.c_void_p]
        cls.master, cls.values = support.master, support.values
        cls.header = ('# LX06-OFFICIALWAKEUP: on\n# LX06-LOCALWAKEUP: on\n').encode() + support.header

    @classmethod
    def build(cls, name, extra=(), flags=None):
        p = subprocess.run([*(flags or cls.base_flags), *extra, *cls.sources,
                            '-o', str(cls.work / name)], capture_output=True)
        if p.returncode:
            raise AssertionError(p.stderr.decode())

    def setUp(self):
        self.lib.decl_test_fault(0)
        self.assertEqual(self.lib.bc_outcome_size(), C.sizeof(Outcome))
        self.assertEqual(self.lib.bc_delivery_size(), C.sizeof(Delivery))

    def cfg(self, raw=None):
        raw = self.header if raw is None else raw.encode() if isinstance(raw, str) else raw
        c = C.create_string_buffer(self.lib.bc_channel_size())
        # Actual FD reader, not a replacement header parser.
        import tempfile
        with tempfile.TemporaryFile(dir=self.work) as f:
            f.write(raw); f.flush()
            self.assertEqual(self.lib.decl_read_fd(f.fileno(), c), 0)
        return c

    def fixture(self):
        f = self.lib.bc_fixture_new(); self.assertTrue(f)
        self.addCleanup(self.lib.bc_fixture_free, f)
        return f

    def start(self, c=None, source='official', script=b'target.sh', owner=3, epoch=4,
              asr=1, expected=0, f=None, now=1000):
        c = self.cfg() if c is None else c
        f = self.fixture() if f is None else f
        rc = self.lib.bc_start(f, c, script, source.encode(), '小爱同学'.encode(), owner, epoch, now, asr)
        self.assertEqual(rc, expected)
        return f

    def poll(self, f, text=None, now=1001):
        if text is not None:
            self.assertEqual(self.lib.bc_final(f, text.encode()), 0)
        out = Outcome()
        done = self.lib.bc_poll(f, now, C.byref(out))
        return done, out

    def take(self, f, owner=3, epoch=4):
        value = Delivery()
        rc = self.lib.bc_take(f, owner, epoch, C.byref(value))
        return rc, value

    def simple(self, local='播放{song}', official='旧入口', extra=''):
        return self.cfg('# LX06-OFFICIALWAKEUP: on\n# LX06-LOCALWAKEUP: on\n'
                        f'# LX06-LOCAL-CHANNEL: {local}\n# 小爱通道唤醒词: {official}\n{extra}')

    def test_all_224_templates_both_wake_sources_same_complete_candidates(self):
        c = self.cfg()
        for row in self.master.templates:
            text = row.phrases[0].replace('{artist}', '周杰伦').replace('{song}', '晴天').replace('{query}', '晴天')
            deliveries = []
            for source in ('official', 'local'):
                f = self.start(c, source)
                done, out = self.poll(f, text)
                self.assertEqual((done, out.status, out.readers), (1, 1, 0))
                rc, d = self.take(f)
                self.assertEqual((rc, d.legacy, d.script, d.source, d.text),
                                 (0, 0, b'target.sh', source.encode(), text.encode()))
                self.assertEqual(bytes(d.match), bytes(out.match))
                deliveries.append((d.line, d.match.index, bytes(d.match)))
                self.lib.bc_retire(f)
            self.assertEqual(deliveries[0], deliveries[1])

    def test_all_56_exact_connections_after_template_capacity_boundary(self):
        c = self.cfg()
        for text in self.master.connections:
            f = self.start(c)
            done, out = self.poll(f, text)
            self.assertEqual((done, out.status, out.match.kind, out.match.count), (1, 1, 1, 0))
            self.assertGreaterEqual(out.match.index, 224)
            rc, d = self.take(f); self.assertEqual((rc, d.line), (0, out.match.index))
            self.lib.bc_retire(f)

    def test_bound_uses_local_projection_and_preserves_legacy_mismatch(self):
        c = self.simple(local='本地{query}', official='旧入口,播放{song}')
        before = bytes(c)
        for source in ('official', 'local'):
            f = self.start(c, source)
            done, out = self.poll(f, '本地晴天')
            self.assertEqual((done, out.status), (1, 1))
            rc, d = self.take(f)
            self.assertEqual((rc, d.match.vars[0].name, d.match.vars[0].value), (0, b'query', '晴天'.encode()))
            for text in ('旧入口', '播放晴天', '其它脚本'):
                other = self.start(c, source)
                self.assertEqual(self.poll(other, text)[1].status, 4)
                self.assertEqual(self.take(other)[0], -1)
        self.assertEqual(bytes(c), before)

    def test_empty_local_is_legacy_even_with_full_official_aliases_no_asr(self):
        for local in ('',):
            c = self.simple(local, '播放{song},其它脚本')
            f = self.start(c, asr=0)
            self.assertEqual(self.poll(f)[0], 1)
            rc, d = self.take(f)
            self.assertEqual((rc, d.legacy, d.match.count, d.match.index), (0, 1, 0, -1))
            self.assertEqual(d.text, '小爱同学'.encode())
            self.assertEqual([self.lib.bc_stat(f, i) for i in range(5)], [0]*5)
            self.assertEqual(self.take(f)[0], -1)
        c = self.cfg('# LX06-OFFICIALWAKEUP: on\n')
        self.assertEqual(self.take(self.start(c, asr=0))[1].legacy, 1)

    def test_exact_priority_and_same_script_template_line_order(self):
        c = self.simple('播放{query}|播放{song}|播放晴天')
        f = self.start(c)
        out = self.poll(f, '播放晴天')[1]
        self.assertEqual((out.match.kind, out.match.index, out.match.count), (1, 2, 0))
        f = self.start(c)
        out = self.poll(f, '播放稻香')[1]
        self.assertEqual((out.match.kind, out.match.index, out.match.vars[0].name), (2, 0, b'query'))
        f = self.start(self.simple('播{query}|播放{song}'))
        out = self.poll(f, '播放稻香')[1]
        self.assertEqual((out.match.kind, out.match.index, out.match.vars[0].name), (2, 1, b'song'))

    def test_projection_allocation_refusal_preserves_effective_cfg_no_attach(self):
        c = self.simple();before = bytes(c)
        self.lib.decl_test_fault(103)
        try:
            f = self.start(c, expected=-1)
            self.assertEqual(self.lib.bc_stat(f, 0), 0)
            self.assertEqual(bytes(c), before)
        finally:
            self.lib.decl_test_fault(0)

    def test_official_binding_does_not_require_local_wake_marker_or_official_alias(self):
        c = self.cfg('# LX06-OFFICIALWAKEUP: on\n# LX06-LOCAL-CHANNEL: 播放{song}\n')
        f = self.start(c)
        self.assertEqual(self.poll(f, '播放晴天')[1].status, 1)
        self.assertEqual(self.take(f)[0], 0)
        self.start(c, source='local', expected=-1)

    def test_same_effective_user_override_restore_and_frozen_snapshot(self):
        defaults = self.simple('默认{song}')
        effective = C.create_string_buffer(len(defaults))
        self.assertEqual(self.lib.decl_test_override(defaults, b'LX06-LOCAL-CHANNEL', '用户{query}'.encode(), effective), 0)
        f = self.start(effective)
        C.memset(effective, 0, len(effective))
        self.assertEqual(self.poll(f, '用户 a, b！')[1].status, 1)
        rc, d = self.take(f)
        self.assertEqual((rc, d.match.vars[0].value), (0, b'a, b'))
        self.assertEqual(self.poll(self.start(defaults), '默认晴天')[1].status, 1)

    def test_multi_app_channels_do_not_choose_first_app_or_ctl(self):
        c = self.simple('导航{query}', extra='# LX06-PHONE-APPS: fake_a,fake_b\n'
                        '# LX06-FAKE_A-CTL: 仅控制 => op\n# LX06-FAKE_B-CTL: 另控制 => op\n')
        for source in ('official', 'local'):
            f = self.start(c, source)
            self.assertEqual(self.poll(f, '导航公园')[1].status, 1)
            self.assertEqual(self.take(f)[1].match.vars[0].value, '公园'.encode())
            self.assertEqual(self.poll(self.start(c, source), '仅控制')[1].status, 4)

    def test_marker_and_owner_gate_refuse_before_reader_attach(self):
        for source, header in [('official', '# LX06-LOCALWAKEUP: on\n'),
                               ('local', '# LX06-OFFICIALWAKEUP: on\n')]:
            f = self.start(self.cfg(header), source, expected=-1)
            self.assertEqual(self.lib.bc_stat(f, 0), 0)
        for owner, epoch, script, source in [(0, 4, b'x.sh', 'official'), (3, 0, b'x.sh', 'official'),
                                            (3, 4, b'../x', 'official'), (3, 4, b'x.sh', 'other')]:
            f = self.start(owner=owner, epoch=epoch, script=script, source=source, expected=-1)
            self.assertEqual(self.lib.bc_stat(f, 0), 0)
        f = self.fixture(); self.lib.bc_option(f, 0, 0)
        self.start(f=f, expected=-1)
        self.assertEqual(self.lib.bc_stat(f, 0), 0)

    def test_revoke_during_open_closes_reader_and_refuses_session(self):
        f = self.fixture(); self.lib.bc_option(f, 5, 1)
        self.start(f=f, expected=-1)
        self.assertEqual([self.lib.bc_stat(f, i) for i in range(3)], [1, 1, 0])

    def test_revoke_before_poll_feed_or_take_never_delivers_or_consumes_final(self):
        for stage in ('poll', 'feed', 'take'):
            f = self.start(self.simple())
            if stage=='take': self.assertEqual(self.poll(f, '播放晴天')[1].status, 1)
            self.lib.bc_option(f, 0, 0)
            if stage=='feed': self.assertEqual(self.lib.bc_feed(f, 1002), -1)
            done, out = self.poll(f, '播放晴天')
            self.assertEqual((done, out.status, out.match.index, out.text), (1, 6, -1, b''))
            self.assertEqual(self.take(f)[0], -1)
            self.assertEqual(self.lib.bc_stat(f, 5), 0)
            self.assertEqual(self.lib.bc_stat(f, 2), 0)

    def test_revoke_inside_asr_poll_cannot_export_late_hit(self):
        f = self.start(self.simple());self.lib.bc_option(f, 4, 1)
        done, out = self.poll(f, '播放晴天')
        self.assertEqual((done, out.status, out.match.index, out.text, out.pending), (1, 6, -1, b'', 0))
        self.assertEqual(self.take(f)[0], -1)
        self.assertEqual(self.poll(f)[1].status, 6)
        self.assertEqual([self.lib.bc_stat(f, i) for i in range(3)], [1, 1, 0])

    def test_revoke_inside_feed_releases_reader_before_return(self):
        f = self.start(self.simple());self.lib.bc_option(f, 8, 1)
        self.assertEqual(self.lib.bc_feed(f, 1001), -1)
        self.assertEqual([self.lib.bc_stat(f, i) for i in range(3)], [1, 1, 0])
        self.assertEqual(self.poll(f, '播放晴天')[1].status, 6)
        self.assertEqual(self.take(f)[0], -1)

    def test_window_matches_once_and_delivery_take_never_rematch(self):
        f = self.start(self.simple());before = self.lib.bc_matches()
        done, out = self.poll(f, '播放晴天')
        self.assertEqual((done, out.status), (1, 1))
        self.assertEqual(self.lib.bc_matches(), before+1)
        for _ in range(3): self.assertEqual(self.poll(f)[1].status, 1)
        self.assertEqual(self.take(f)[0], 0)
        self.assertEqual(self.take(f)[0], -1)
        self.assertEqual(self.lib.bc_matches(), before+1)

    def test_prompt_reuses_original_window_closes_reader_and_reopens_once(self):
        f = self.start(self.simple())
        done, out = self.poll(f, '播放')
        self.assertEqual((done, out.pending, self.lib.bc_stat(f, 2)), (0, 1, 0))
        reads = self.lib.bc_stat(f, 3)
        self.assertEqual(self.lib.bc_feed(f, 9000), 0)
        self.assertEqual(self.poll(f, now=9000)[0], 0)
        self.assertEqual(self.lib.bc_stat(f, 3), reads)
        self.assertEqual(self.lib.bc_prompt_done(f, 1, 10000, 3, 99), -1)
        self.assertEqual(self.lib.bc_prompt_done(f, 1, 10000, 3, 4), 0)
        self.assertEqual(self.lib.bc_prompt_done(f, 1, 10000, 3, 4), -1)
        self.assertEqual(self.poll(f, '播放晴天', now=10001)[1].status, 1)
        self.assertEqual(self.take(f)[0], 0)
        self.assertEqual([self.lib.bc_stat(f, i) for i in range(3)], [2, 2, 0])

    def test_second_incomplete_failed_prompt_or_revoked_ack_never_reopens_again(self):
        for mode in ('incomplete', 'failed', 'revoke', 'open_fail'):
            f = self.start(self.simple());self.assertEqual(self.poll(f, '播放')[1].pending, 1)
            if mode=='revoke': self.lib.bc_option(f, 0, 0)
            if mode=='open_fail': self.lib.bc_option(f, 1, 1)
            rc = self.lib.bc_prompt_done(f, mode!='failed', 10000, 3, 4)
            if mode=='incomplete':
                self.assertEqual(rc, 0)
                done, out = self.poll(f, '播放', now=10001)
                self.assertEqual((done, out.status, out.pending), (1, 4, 0))
            else:
                self.assertEqual(rc, -1)
                self.assertEqual(self.poll(f, now=10001)[0], 1)
            self.assertEqual(self.take(f)[0], -1)
            self.assertEqual(self.lib.bc_stat(f, 2), 0)

    def test_start_and_speech_deadlines_come_from_same_cfg_no_ctl_inheritance(self):
        extra = '# LX06-CHANNEL-WINDOW-START-MS: 2000\n# LX06-CHANNEL-WINDOW-MAX-MS: 4000\n'
        c = self.simple(extra=extra)
        f = self.start(c);self.assertEqual(self.poll(f, now=2999)[0], 0)
        self.assertEqual(self.poll(f, now=3000)[1].status, 2)
        f = self.start(c);self.lib.bc_speech(f, 1, 2999)
        self.assertEqual(self.poll(f, now=6998)[0], 0)
        self.assertEqual(self.poll(f, now=6999)[1].status, 2)
        c = self.simple(extra='# LX06-PHONE-APPS: fake\n# LX06-FAKE-CTL-WINDOW-MAX-MS: 3000\n')
        f = self.start(c);self.lib.bc_speech(f, 1, 2000)
        self.assertEqual(self.poll(f, now=11999)[0], 0)
        self.assertEqual(self.poll(f, now=12000)[1].status, 2)

    def test_asr_failures_no_fallback_to_legacy(self):
        for mode in (1, 2, 3):
            f = self.fixture(); self.lib.bc_option(f, mode, 1)
            self.start(self.simple(), f=f)
            if mode==3: self.assertEqual(self.lib.bc_feed(f, 1001), -1)
            self.assertEqual(self.poll(f)[1].status, 3)
            self.assertEqual(self.take(f)[0], -1)
            self.assertEqual(self.lib.bc_stat(f, 2), 0)
        self.start(self.simple(), asr=0, expected=-1)

    def test_sink_consumed_before_reentry_failure_and_deep_value_survives_close(self):
        f = self.start(self.simple());self.poll(f, '播放 a, b！')
        self.assertEqual(self.take(f, epoch=99)[0], -1)
        self.lib.bc_option(f, 7, 1);self.lib.bc_option(f, 6, -17)
        rc, d = self.take(f)
        self.assertEqual((rc, self.lib.bc_stat(f, 7), self.lib.bc_stat(f, 5)), (-17, -1, 1))
        self.lib.bc_retire(f)
        self.assertEqual((d.script, d.match.vars[0].value, d.text),
                         (b'target.sh', b'a, b', '播放 a, b！'.encode()))
        self.assertEqual(self.take(f)[0], -1)

    def test_cancel_and_close_are_idempotent_and_never_replay(self):
        f = self.start(self.simple())
        self.lib.bc_cancel(f, 1001);self.lib.bc_cancel(f, 1002)
        self.assertEqual(self.poll(f)[1].status, 6)
        self.assertEqual(self.take(f)[0], -1)
        self.lib.bc_retire(f);self.lib.bc_retire(f)
        self.assertEqual([self.lib.bc_stat(f, i) for i in range(3)], [1, 1, 0])

    def test_native_runner_and_address_undefined_sanitizers(self):
        path = self.work / 'bound-header.txt'; path.write_bytes(self.header)
        row = self.master.templates[-1]
        text = row.phrases[0].replace('{artist}', '周杰伦').replace('{song}', '晴天').replace('{query}', '晴天')
        for sanitized in (False, True):
            flags = self.base_flags.copy()
            if sanitized:
                flags[flags.index('-O2')] = '-O1'
                flags += ['-g', '-fsanitize=address,undefined', '-fno-omit-frame-pointer', '-no-pie']
            name = 'bound-sanitized' if sanitized else 'bound-runner'
            self.build(name, ['-DBOUND_CHANNEL_RUNNER'], flags)
            env = dict(os.environ, ASAN_OPTIONS='detect_leaks=1:halt_on_error=1', UBSAN_OPTIONS='halt_on_error=1')
            p = subprocess.run([str(self.work / name), str(path), text], capture_output=True, timeout=30, env=env)
            self.assertEqual(p.returncode, 0, p.stderr.decode())
            self.assertEqual(p.stderr, b'')
            print(name + ': ' + p.stdout.decode().strip())

    def test_missing_fixture_macros_refuse_build(self):
        for macro in ('LX06_BOUND_CHANNEL_FIXTURE', 'LX06_REV11_TEMPLATE_FIXTURE', 'LX06_TEST_FIXTURE_ONLY'):
            flags = [v for v in self.base_flags if v!='-D'+macro]
            p = subprocess.run([*flags, '-c', str(self.work / 'bound-channel.c'),
                                '-o', str(self.work / 'forbidden.o')], capture_output=True)
            self.assertNotEqual(p.returncode, 0, macro)
            expected = b'isolated T11 draft' if macro=='LX06_TEST_FIXTURE_ONLY' else b'fixture-only'
            self.assertIn(expected, p.stderr)


if __name__=='__main__':
    unittest.main()

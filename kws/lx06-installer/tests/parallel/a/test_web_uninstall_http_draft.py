"""T21/T24 original HTTP auth/route/JSON consuming the isolated uninstall owner."""
import ctypes as C
import importlib.util
import os
import subprocess
import unittest

import test_web_connection_draft as connections
import test_web_uninstall_connection_draft as combined
import test_web_uninstall_draft as uninstall
import test_web_writer_draft as writers


class WebUninstallHttp(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        uninstall.WebUninstall.setUpClass.__func__(cls)
        cls.connection_pins = connections.extractor.extract(cls.webd, cls.work / "web-connections.generated.h")
        spec = importlib.util.spec_from_file_location("http_extract", writers.DRAFT / "extract-web-uninstall-http.py")
        cls.http_extractor = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cls.http_extractor)
        cls.sessions = cls.work / "sessions"
        cls.http_header = cls.work / "web-uninstall-http.generated.h"
        cls.http_pins = cls.http_extractor.extract(cls.webd, cls.http_header, cls.sessions)
        wrapper = cls.work / "http-wrapper.c"
        wrapper.write_text(cls.uninstall_wrapper.read_text().replace('#include "test-web-uninstall-hooks.c"',
            '#include "web-uninstall-http.generated.h"\n#define app_json_str uninstall_name_shim\n'
            '#include "test-web-uninstall-hooks.c"\n#undef app_json_str').replace(
            '#include "ctl-web-uninstall.inc"',
            '#include "ctl-web-request.inc"\n#include "web-connections.generated.h"\n'
            '#include "ctl-web-connection.inc"\n#include "ctl-web-uninstall.inc"\n'
            '#include "ctl-web-uninstall-connection.inc"\n#include "ctl-web-uninstall-http.inc"') +
            '\n#define route uc_synthetic_route\n#include "test-web-uninstall-connection.c"\n#undef route\n'
            '#include "test-web-uninstall-http.c"\n')
        cls.http_library, cls.http_runner, cls.http_sanitized = [cls.work / n for n in
            ("http.so", "http-runner", "http-sanitized")]
        cls.http_command = [*cls.uninstall_flags, "-DWEB_UNINSTALL_NO_MAIN", "-DWEB_UNINSTALL_CONNECTION_NO_MAIN",
                            str(wrapper), *cls.uninstall_sources[1:], "-Wl,--wrap=fsync"]
        for target, extra in ((cls.http_library, ["-fPIC", "-shared", "-DWEB_UNINSTALL_HTTP_NO_MAIN"]),
                              (cls.http_runner, []),
                              (cls.http_sanitized, ["-O1", "-g", "-fsanitize=address,undefined",
                                  "-fno-omit-frame-pointer", "-fno-pie", "-no-pie"])):
            result = subprocess.run([*cls.http_command, *extra, "-o", str(target)], capture_output=True, text=True)
            if result.returncode: raise AssertionError(result.stderr)
        cls.http_lib = C.CDLL(str(cls.http_library))
        for name, args in {"uc_first_init": [], "uc_init": [], "http_init": [],
                           "http_value": [C.c_int], "uc_value": [C.c_int], "uc_config": [C.c_int] * 3,
                           "uc_attach": [C.c_int] * 3, "uc_receive": [C.c_int],
                           "uninst_status": [], "uninst_config": [C.c_int] * 6,
                           "http_mutate_body": []}.items():
            getattr(cls.http_lib, name).argtypes, getattr(cls.http_lib, name).restype = args, C.c_int
        cls.http_lib.uninst_response.restype = C.c_char_p
        cls.http_lib.uc_first_init()
        cls.addClassCleanup(cls.http_lib.http_init)

    seed = uninstall.WebUninstall.seed
    state = uninstall.WebUninstall.state
    attach = combined.WebUninstallConnection.attach
    value = combined.WebUninstallConnection.value
    assert_released = combined.WebUninstallConnection.assert_released

    def setUp(self):
        self.lib = self.http_lib
        self.lib.http_init(); self.addCleanup(self.lib.http_init)
        self.name = "uninstall.sh"
        self.record = self.hcls.store / (self.name + ".json")
        self.meta = self.metadata / ".appmeta"
        self.seed()
        self.sessions.write_text("offline-session-a\noffline-session-b\n")
        self.sessions.chmod(0o600)

    def wire(self, body=b'{"name":"uninstall.sh"}', method=b"POST", target=b"/api/apps/uninstall",
             cookie=b"webd=offline-session-a", extra=b""):
        headers = b"" if cookie is None else b"Cookie: " + cookie + b"\r\n"
        return method + b" " + target + b" HTTP/1.1\r\n" + headers + extra + b"Content-Length: " + \
            str(len(body)).encode() + b"\r\n\r\n" + body

    def attempt(self, **kwargs):
        client, fd = self.attach()
        client.sendall(self.wire(**kwargs)); self.lib.uc_receive(0)
        self.assertEqual(self.value(0), 1)
        self.assertEqual(self.value(6), 0)
        self.assert_released()
        return self.lib.uninst_status()

    def fresh(self):
        self.lib.http_init(); self.seed()

    def test_real_route_cookie_session_and_json_remove_original_files(self):
        self.assertEqual(self.attempt(), 200)
        self.assertEqual(self.state(), (False, False, False, False))
        self.assertEqual([self.lib.http_value(i) for i in range(3)], [1, 0, 1])
        self.assertEqual(self.value(13), 6)

    def test_second_session_cookie_case_whitespace_and_query_are_original(self):
        for cookie in (b"webd=offline-session-b", b"other=1; webd=offline-session-a; ignored=2"):
            self.fresh()
            self.assertEqual(self.attempt(cookie=cookie,target=b"/api/apps/uninstall?name=ignored"), 200)
        self.fresh()
        raw=self.wire(cookie=None,extra=b"cOoKiE:\twebd=offline-session-a  \r\n")
        client, _=self.attach(); client.sendall(raw);self.lib.uc_receive(0)
        self.assertEqual(self.lib.uninst_status(),200)
        self.assert_released()

    def test_unauthorized_never_starts_owner_or_parses_bad_body(self):
        for cookie in (None,b"",b"webd=",b"webd=wrong",b"webd=offline-session-a-suffix"):
            self.fresh()
            self.assertEqual(self.attempt(cookie=cookie,body=b"not-json"),401)
            self.assertEqual(self.state(),(True,True,True,True))
            self.assertEqual([self.lib.http_value(i) for i in (0,2)],[0,0])
            self.assertEqual(self.value(13),0)

    def test_session_revocation_between_fragments_is_checked_at_dispatch(self):
        client,_=self.attach();wire=self.wire()
        client.sendall(wire[:-1]);self.lib.uc_receive(0)
        self.assertEqual(self.value(0),0)
        self.sessions.write_text("offline-session-b\n")
        client.sendall(wire[-1:]);self.lib.uc_receive(0)
        self.assertEqual(self.lib.uninst_status(),401)
        self.assertEqual(self.state(),(True,True,True,True))
        self.assert_released()

    def test_missing_session_file_fails_before_any_mutation(self):
        self.sessions.unlink()
        self.assertEqual(self.attempt(),401)
        self.assertEqual(self.state(),(True,True,True,True))

    def test_exact_method_and_path_matching_prevent_uninstall(self):
        for method,target,status in ((b"GET",b"/api/apps/uninstall",404),
                                     (b"post",b"/api/apps/uninstall",404),
                                     (b"POST",b"/api/apps/uninstall/",404),
                                     (b"POST",b"/api/apps/uninstall/extra",404)):
            self.fresh();self.assertEqual(self.attempt(method=method,target=target),status)
            self.assertEqual(self.state(),(True,True,True,True))
            self.assertEqual(self.lib.http_value(0),0)

    def test_malformed_json_and_unsafe_names_do_not_start_request(self):
        bodies=(b"",b"{}",b"[]",b'{"name":null}',b'{"name":true}',b'{"name":[]}',
                b'{"name":""}',b'{"name":"../bad"}',b'{"name":"a/b"}',
                b'{"name":"uninstall.sh","name":"other"}',b'{"name":"uninstall.sh"} trailing',
                b'{"name":"uninstall.sh",}',b'{"name":"\\u0000"}',b'{"name":"\\ud800"}',
                b'{"name":"\\u12"}',b'{"name":"a\\nb"}',b'{"name":"'+b'a'*65+b'"}')
        for body in bodies:
            with self.subTest(body=body):
                self.fresh();self.assertEqual(self.attempt(body=body),400)
                self.assertEqual(self.lib.http_value(2),0)
                self.assertEqual(self.state(),(True,True,True,True))

    def test_unicode_escape_and_unknown_string_field_use_original_parser(self):
        self.assertEqual(self.attempt(body=b' { "unused":"fixture", "name":"\\u0075ninstall.sh" } \n'),200)
        self.assertEqual(self.state(),(False,False,False,False))

    def test_query_name_cannot_replace_missing_json_name(self):
        self.assertEqual(self.attempt(target=b"/api/apps/uninstall?name=uninstall.sh",body=b"{}"),400)
        self.assertEqual(self.state(),(True,True,True,True))

    def test_http_framing_rejected_before_route(self):
        for extra in (b"Content-Length: 23\r\n",b"Transfer-Encoding: chunked\r\n"):
            self.fresh();client,_=self.attach();client.sendall(self.wire(extra=extra));self.lib.uc_receive(0)
            self.assertEqual(self.lib.uninst_status(),400)
            self.assertEqual(self.value(0),0)
            self.assertEqual(self.state(),(True,True,True,True))
            # No settings lock has been created by a rejected HTTP request.
            self.assertEqual(self.value(7),-1)

    def test_fragmented_body_and_send_half_close_remain_supported(self):
        import socket
        client,_=self.attach();data=self.wire()
        for part in (data[:8],data[8:-2]):
            client.sendall(part);self.lib.uc_receive(0);self.assertEqual(self.value(0),0)
        client.sendall(data[-2:]);client.shutdown(socket.SHUT_WR);self.lib.uc_receive(0)
        self.assertEqual(self.lib.uninst_status(),200)
        self.assertEqual(self.state(),(False,False,False,False));self.assert_released()

    def test_cancellation_after_script_delete_preserves_partial_state(self):
        self.lib.uc_config(8,1,0)
        self.assertEqual(self.attempt(),503)
        self.assertEqual(self.state(),(False,False,True,True))
        self.assertNotEqual(self.value(4),0)

    def test_late_cancellation_preserves_original_committed_success(self):
        self.lib.uc_config(10,1,0)
        self.assertEqual(self.attempt(),200)
        self.assertEqual(self.state(),(False,False,False,False))

    def test_preparation_cannot_redirect_fixed_review_name_via_borrowed_body(self):
        self.lib.http_mutate_body()
        # Preparation failure does not fabricate a handler response. A future
        # product response mapper must handle this layer separately.
        self.assertEqual(self.attempt(),0)
        self.assertEqual(self.value(1),-1)
        self.assertEqual(self.value(13),0)
        self.assertEqual(self.state(),(True,True,True,True))

    def test_other_handlers_are_unavailable_without_device_actions(self):
        for target in (b"/api/reboot",b"/api/keeper/recover",b"/api/upgrade/status",b"/api/logout"):
            self.fresh()
            method=b"GET" if target.endswith(b"status") else b"POST"
            self.assertEqual(self.attempt(target=target,method=method),501)
            self.assertEqual(self.lib.http_value(1),1)
            self.assertEqual(self.state(),(True,True,True,True))
        # An unavailable route does not poison a subsequent valid request on
        # a new connection; the original receive owner closes each socket.
        client,_=self.attach();client.sendall(self.wire());self.lib.uc_receive(0)
        self.assertEqual(self.lib.uninst_status(),200)
        self.assertEqual(self.state(),(False,False,False,False));self.assert_released()

    def test_extraction_refuses_drift_non_tmp_and_overwrite(self):
        bad=self.work/"drift-webd.c";bad.write_bytes(self.webd.read_bytes()+b"\n")
        with self.assertRaises(ValueError):
            self.http_extractor.extract(bad,self.work/"bad.generated.h",self.sessions)
        with self.assertRaises(ValueError):
            self.http_extractor.extract(self.webd,self.http_header,self.sessions)
        with self.assertRaises(ValueError):
            self.http_extractor.extract(self.webd,writers.DRAFT/"forbidden.generated.h",self.sessions)
        self.assertEqual(set(self.http_pins),set(self.http_extractor.FUNCTIONS))

    def test_native_matrix_and_sanitizers(self):
        for binary in (self.http_runner,self.http_sanitized):
            env=dict(os.environ,ASAN_OPTIONS="detect_leaks=1:halt_on_error=1",UBSAN_OPTIONS="halt_on_error=1")
            result=subprocess.run([str(binary)],env=env,capture_output=True,text=True,timeout=100)
            self.assertEqual(result.returncode,0,result.stdout+result.stderr)
            self.assertIn("rounds=20",result.stdout)
            self.assertIn("fd_stable=1",result.stdout)
            self.assertFalse(result.stderr,result.stderr)

    def test_fixture_macro_is_required(self):
        command=[f for f in self.http_command if f!="-DLX06_SETTINGS_DRAFT_FIXTURE=1"]
        result=subprocess.run([*command,"-DWEB_UNINSTALL_HTTP_NO_MAIN","-fPIC","-shared",
                               "-o",str(self.work/"forbidden.so")],capture_output=True,text=True)
        self.assertNotEqual(result.returncode,0)
        self.assertIn("fixture-only",result.stderr)


if __name__ == "__main__":
    unittest.main()

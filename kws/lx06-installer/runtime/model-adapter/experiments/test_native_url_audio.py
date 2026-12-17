"""Synthetic loopback HTTP tests for isolated native-url-audio, no accounts.

Builds the actual C source with minimp3 and the host's public libcurl ABI.
Audio is generated locally by ffmpeg, never downloaded or played. The ARM
entry point is tools/build_native_url_audio_experiment.py (stock 2.25 chroot).
"""
from __future__ import annotations

import json
import os
from pathlib import Path
import select
import signal
import struct
import subprocess
import tempfile
import threading
import time
import unittest
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HERE = Path(__file__).resolve().parent


def generate_mp3(path: Path, seconds=2, rate=16000, bitrate="32k"):
    subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i",
                    f"sine=frequency=440:duration={seconds}:sample_rate={rate}",
                    "-ac", "1", "-codec:a", "libmp3lame", "-b:a", bitrate,
                    "-write_xing", "0", str(path)], check=True)


class Case:
    def __init__(self, data: bytes, **options):
        self.data = data
        self.status = 200
        self.chunked = False
        self.close_delimited = False
        self.length_delta = 0
        self.first_hold = 0
        self.header_hold = 0
        self.chunks = (2048, 73, 509)
        self.sent_first = threading.Event()
        self.completed = threading.Event()
        self.disconnected = threading.Event()
        self.requests = []
        self.headers = []
        for name, value in options.items():
            setattr(self, name, value)


class URLAudioTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temporary = tempfile.TemporaryDirectory(prefix="lx06-native-url-fixture-")
        cls.root = Path(cls.temporary.name)
        cls.binary = cls.root / "native-url-audio"
        subprocess.run(["gcc", "-std=c11", "-O2", "-Wall", "-Wextra", "-Werror",
                        "-DNATIVE_URL_TRANSFER_MS=1400", "-DNATIVE_URL_OUTPUT_MS=500",
                        str(HERE / "native-url-audio.c"), "-ldl", "-o", str(cls.binary)], check=True)
        cls.mp3_path = cls.root / "fixture.mp3"
        generate_mp3(cls.mp3_path)
        cls.audio = cls.mp3_path.read_bytes()
        baseline = subprocess.run([str(cls.binary), "--decode-stdin"], input=cls.audio,
                                  capture_output=True, timeout=4)
        if baseline.returncode:
            raise AssertionError(baseline.stderr)
        cls.baseline = baseline.stdout
        cls.cases = {}

        class Handler(BaseHTTPRequestHandler):
            protocol_version = "HTTP/1.1"

            def log_message(self, *_):
                pass

            def do_GET(self):
                self.close_connection = True
                case = cls.cases[self.path]
                case.requests.append(self.path)
                case.headers.append(dict(self.headers))
                try:
                    if case.header_hold:
                        time.sleep(case.header_hold)
                    self.send_response(case.status)
                    self.send_header("Content-Type", "audio/mpeg")
                    self.send_header("Connection", "close")
                    if case.status == 302:
                        self.send_header("Location", "/redirect-target")
                    if case.chunked:
                        self.send_header("Transfer-Encoding", "chunked")
                    elif case.close_delimited:
                        self.close_connection = True
                    else:
                        self.send_header("Content-Length", str(len(case.data) + case.length_delta))
                    self.end_headers()
                    at = 0
                    part = 0
                    while at < len(case.data):
                        size = case.chunks[part % len(case.chunks)]
                        chunk = case.data[at:at + size]
                        if case.chunked:
                            self.wfile.write(f"{len(chunk):x}\r\n".encode() + chunk + b"\r\n")
                        else:
                            self.wfile.write(chunk)
                        self.wfile.flush()
                        at += len(chunk)
                        part += 1
                        if part == 1:
                            case.sent_first.set()
                            if case.first_hold:
                                time.sleep(case.first_hold)
                    if case.chunked:
                        self.wfile.write(b"0\r\n\r\n")
                        self.wfile.flush()
                    if case.length_delta:
                        self.close_connection = True
                    case.completed.set()
                except (BrokenPipeError, ConnectionResetError):
                    case.disconnected.set()

        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        cls.server.daemon_threads = True
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join()
        cls.temporary.cleanup()

    def url(self, case: Case):
        path = "/fixture-" + uuid.uuid4().hex + "?signed=PUBLIC_SYNTHETIC_VALUE"
        self.cases[path] = case
        return f"http://127.0.0.1:{self.server.server_port}{path}".encode()

    def start(self, url: bytes, ready=False, env=None):
        read_fd, write_fd = os.pipe() if ready else (-1, -1)
        environment = dict(os.environ, **(env or {}))
        if ready:
            environment["MODEL_AUDIO_READY_FD"] = str(write_fd)
        process = subprocess.Popen([str(self.binary)], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                   stderr=subprocess.PIPE, pass_fds=(write_fd,) if ready else (), env=environment)
        if ready:
            os.close(write_fd)
        process.stdin.write(url)
        process.stdin.close()
        process.stdin = None
        return process, read_fd

    def run_case(self, case, timeout=4, ready=False):
        url = self.url(case)
        process, fd = self.start(url, ready)
        out, err = process.communicate(timeout=timeout)
        self.assertNotIn(url, err)
        self.assertNotIn(b"PUBLIC_SYNTHETIC_VALUE", err)
        marker = os.read(fd, 2) if fd >= 0 else None
        if fd >= 0:
            os.close(fd)
        return process.returncode, out, err, marker

    def read_some(self, process, target=4096, timeout=1):
        result = b""
        deadline = time.monotonic() + timeout
        while len(result) < target and time.monotonic() < deadline:
            if select.select([process.stdout], [], [], max(0, deadline - time.monotonic()))[0]:
                chunk = os.read(process.stdout.fileno(), target - len(result))
                if not chunk:
                    break
                result += chunk
        return result

    def test_first_pcm_and_ready_precede_http_eof(self):
        case = Case(self.audio, first_hold=.35)
        process, fd = self.start(self.url(case), ready=True)
        try:
            initial = self.read_some(process)
            self.assertGreater(len(initial), 44)
            self.assertEqual(initial[:4], b"RIFF")
            self.assertIsNone(process.poll())
            self.assertFalse(case.completed.is_set())
            self.assertTrue(select.select([fd], [], [], .3)[0])
            self.assertEqual(os.read(fd, 2), b"\x01")
            tail, err = process.communicate(timeout=3)
            self.assertEqual(process.returncode, 0, err)
            self.assertEqual((initial + tail)[44:], self.baseline[44:])
            self.assertIn(b"complete=true", err)
            self.assertEqual(struct.unpack_from("<I", initial, 40)[0], 0x7ffff000)
        finally:
            os.close(fd)
            if process.poll() is None:
                process.kill()
                process.communicate()

    def test_fragmented_headers_frames_and_chunked_completion(self):
        code, out, err, _ = self.run_case(Case(self.audio, chunked=True, chunks=(1, 3, 7, 137)))
        self.assertEqual(code, 0, err)
        self.assertEqual(out[44:], self.baseline[44:])

    def test_no_cookie_authorization_proxy_or_netrc(self):
        case = Case(self.audio)
        process, _ = self.start(self.url(case), env={"http_proxy": "http://user:pass@127.0.0.1:1"})
        out, err = process.communicate(timeout=3)
        self.assertEqual(process.returncode, 0, err)
        self.assertEqual(out[44:], self.baseline[44:])
        self.assertTrue(case.headers)
        names = {key.lower() for key in case.headers[0]}
        self.assertFalse({"authorization", "proxy-authorization", "cookie"} & names)

    def test_http_error_has_no_audio_or_ready(self):
        code, out, err, marker = self.run_case(Case(self.audio, status=403), ready=True)
        self.assertEqual(code, 3, err)
        self.assertEqual((out, marker), (b"", b""))

    def test_redirect_is_not_followed(self):
        code, out, err, _ = self.run_case(Case(self.audio, status=302))
        self.assertEqual(code, 3, err)
        self.assertEqual(out, b"")

    def test_declared_http_truncation_never_completes(self):
        code, out, err, _ = self.run_case(Case(self.audio, length_delta=137))
        self.assertEqual(code, 3, err)
        self.assertGreater(len(out), 44)
        self.assertIn(b"complete=false", err)

    def test_partial_final_mp3_frame_never_completes(self):
        code, out, err, _ = self.run_case(Case(self.audio[:-17]))
        self.assertEqual(code, 3, err)
        self.assertGreater(len(out), 44)
        self.assertIn(b"complete=false", err)

    def test_unframed_close_delimited_http_rejected(self):
        code, out, err, _ = self.run_case(Case(self.audio, close_delimited=True))
        self.assertEqual(code, 3, err)
        self.assertEqual(out, b"")

    def test_non_mp3_prefix_and_id3_overflow_rejected(self):
        for data in (b"<html>bad upstream</html>" + self.audio,
                     b"ID3\x04\x00\x00\x00\x00\x7f\x7f" + self.audio):
            with self.subTest(prefix=data[:10]):
                code, out, err, marker = self.run_case(Case(data), ready=True)
                self.assertEqual(code, 3, err)
                self.assertEqual((out, marker), (b"", b""))

    def test_invalid_url_inputs_never_fetch(self):
        for url in (b"", b"http://", b"file:///tmp/private", b"ftp://127.0.0.1/x",
                    b"http://u:p@127.0.0.1/x", b"http://127.0.0.1/a b",
                    b"http://127.0.0.1/a\x00b", b"http://127.0.0.1/x\n",
                    b"http://127.0.0.1/x#fragment", b"http://127.0.0.1/" + b"x" * 4096):
            with self.subTest(length=len(url)):
                process, _ = self.start(url)
                out, err = process.communicate(timeout=3)
                self.assertEqual(process.returncode, 3, err)
                self.assertEqual(out, b"")

    def test_declared_compressed_size_over_cap_rejected_before_audio(self):
        case = Case(self.audio, length_delta=512 * 1024)
        code, out, err, _ = self.run_case(case)
        self.assertEqual(code, 3, err)
        self.assertEqual(out, b"")

    def test_chunked_compressed_limit_enforced(self):
        path = self.root / "compressed-cap.mp3"
        generate_mp3(path, seconds=14, rate=44100, bitrate="320k")
        data = path.read_bytes()
        self.assertGreater(len(data), 512 * 1024)
        code, out, err, _ = self.run_case(Case(data, chunked=True, chunks=(8192,)))
        self.assertEqual(code, 3, err)
        self.assertGreater(len(out), 44)
        self.assertIn(b"complete=false", err)

    def test_pcm_duration_limit_enforced(self):
        path = self.root / "pcm-cap.mp3"
        generate_mp3(path, seconds=31, rate=16000, bitrate="32k")
        code, out, err, _ = self.run_case(Case(path.read_bytes()))
        self.assertEqual(code, 3, err)
        self.assertLessEqual(len(out) - 44, 16000 * 30 * 2)
        self.assertIn(b"complete=false", err)

    def test_sigterm_during_transfer_stops_without_waiting_for_upstream(self):
        case = Case(self.audio, first_hold=.8)
        process, _ = self.start(self.url(case))
        initial = self.read_some(process)
        self.assertGreater(len(initial), 44)
        began = time.monotonic()
        process.send_signal(signal.SIGTERM)
        tail, err = process.communicate(timeout=.4)
        self.assertLess(time.monotonic() - began, .3)
        self.assertEqual(process.returncode, 130, err)
        self.assertFalse(case.completed.is_set())
        self.assertLess(len(initial + tail), len(self.baseline))

    def test_sigint_before_headers_stops_without_pcm(self):
        case = Case(self.audio, header_hold=.8)
        process, _ = self.start(self.url(case))
        deadline = time.monotonic() + .5
        while not case.requests and time.monotonic() < deadline:
            time.sleep(.005)
        self.assertTrue(case.requests)
        began = time.monotonic()
        process.send_signal(signal.SIGINT)
        out, err = process.communicate(timeout=.4)
        self.assertLess(time.monotonic() - began, .3)
        self.assertEqual(process.returncode, 130, err)
        self.assertEqual(out, b"")

    def test_output_backpressure_is_bounded(self):
        process, _ = self.start(self.url(Case(self.audio)))
        began = time.monotonic()
        process.wait(timeout=1.3)  # Deliberately leave stdout undrained.
        out, err = process.communicate(timeout=1)
        self.assertEqual(process.returncode, 3, err)
        self.assertLess(time.monotonic() - began, 1.2)
        self.assertLess(len(out), len(self.baseline))

    def test_upstream_header_timeout_is_bounded(self):
        code, out, err, _ = self.run_case(Case(self.audio, header_hold=2))
        self.assertEqual(code, 3, err)
        self.assertEqual(out, b"")


if __name__ == "__main__":
    unittest.main(verbosity=2)

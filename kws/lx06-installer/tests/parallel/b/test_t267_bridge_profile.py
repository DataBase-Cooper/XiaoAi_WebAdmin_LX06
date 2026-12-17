"""LX06_TEST_FIXTURE_ONLY. Real loopback TLS1.2/WSS + C profile/K3/session.

Ephemeral self-signed test CA/IP certificate/key in /tmp; no private inputs,
devices, phone repo, production settings or legacy probe are used.
"""
import base64
from copy import deepcopy
import ctypes as C
import hashlib
import json
from pathlib import Path
import queue
import socket
import ssl
import struct
import subprocess
import tempfile
import threading
import time
import unittest

INSTALLER = Path(__file__).resolve().parents[3]
BRIDGE = INSTALLER / 'runtime/dialogue-core/bridge'
COMMON = INSTALLER / 'runtime/common/bridge-contract'
HERE = Path(__file__).parent
TOKEN = 'fixture_token_' + 'x' * 32
UUID = '01939000-0000-7000-8000-000000000001'


def encoded(value):
    return json.dumps(value, ensure_ascii=False, separators=(',', ':')).encode()


def envelope(action='caps.request', epoch=7, command=UUID, **extra):
    return dict(action=action, epoch=epoch, command_id=command,
                script_id='fixture.sh', wake_source='local', **extra)


def wire(kind, body=b'', epoch=7, generation=0, version=1):
    if not isinstance(body, bytes):
        body = encoded(body)
    return struct.pack('<IHHIIQQQIHH', 0x31474344, version, kind, len(body), 0,
                       epoch, generation, 0, 0, 0, 0) + body


def ws(data, opcode=2):
    n = len(data)
    return bytes([128 | opcode, n]) + data if n < 126 else bytes([128 | opcode, 126]) + struct.pack('!H', n) + data


def read_exact(connection, n):
    result = bytearray()
    while len(result) < n:
        part = connection.recv(n - len(result))
        if not part:
            raise EOFError()
        result.extend(part)
    return bytes(result)


def read_ws(connection):
    b = read_exact(connection, 2)
    if not (b[1] & 128):
        raise AssertionError('client must mask')
    n = b[1] & 127
    if n == 126:
        n = struct.unpack('!H', read_exact(connection, 2))[0]
    if n == 127 or n > 8240:
        raise AssertionError('unexpected frame length')
    mask = read_exact(connection, 4)
    return b[0] & 15, bytes(x ^ mask[i % 4] for i, x in enumerate(read_exact(connection, n)))


class Peer:
    def __init__(self, case, handler=None, token=TOKEN, cert=None, tls=None, upgrade=None):
        self.case, self.handler, self.token = case, handler, token
        self.errors, self.frames, self.requests = [], queue.Queue(), []
        self.socket = socket.socket()
        self.socket.bind(('127.0.0.1', 0))
        self.socket.listen(1)
        self.socket.settimeout(2)
        self.port = self.socket.getsockname()[1]
        self.connection = None
        self.stop = threading.Event()
        self.context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        self.context.minimum_version = tls or ssl.TLSVersion.TLSv1_2
        self.context.maximum_version = tls or ssl.TLSVersion.TLSv1_2
        self.context.load_cert_chain(str(cert or case.cert), str(case.key))
        self.upgrade = upgrade
        self.thread = threading.Thread(target=self.run, daemon=True)
        self.thread.start()

    def run(self):
        try:
            raw, _ = self.socket.accept()
            raw.settimeout(2)
            with self.context.wrap_socket(raw, server_side=True) as connection:
                self.connection = connection
                request = bytearray()
                while b'\r\n\r\n' not in request:
                    part = connection.recv(4096)
                    if not part:
                        return
                    request.extend(part)
                    if len(request) > 8192:
                        raise AssertionError('HTTP too large')
                self.requests.append(bytes(request))
                fields = dict(line.split(b': ', 1) for line in bytes(request).split(b'\r\n')[1:] if b': ' in line)
                if fields[b'Authorization'] != ('Bearer ' + self.token).encode():
                    connection.sendall(b'HTTP/1.1 401 Unauthorized\r\nContent-Length: 0\r\n\r\n')
                    return
                accept = base64.b64encode(hashlib.sha1(fields[b'Sec-WebSocket-Key'] +
                    b'258EAFA5-E914-47DA-95CA-C5AB0DC85B11').digest())
                response = b'HTTP/1.1 101 Switching Protocols\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Accept: ' + accept + b'\r\n\r\n'
                connection.sendall(self.upgrade(response) if self.upgrade else response)
                if self.handler:
                    self.handler(self, connection)
                else:
                    while not self.stop.is_set():
                        connection.settimeout(.1)
                        try:
                            self.frames.put(read_ws(connection))
                        except socket.timeout:
                            continue
        except (ssl.SSLError, EOFError, ConnectionError, OSError):
            pass  # expected refusals/teardown; assertions below check actual outcome
        except BaseException as error:
            self.errors.append(error)

    def close(self):
        self.stop.set()
        if self.connection:
            try:
                self.connection.shutdown(socket.SHUT_RDWR)
            except OSError:
                pass
        self.socket.close()
        self.thread.join(3)
        self.case.assertFalse(self.thread.is_alive())
        self.case.assertEqual(self.errors, [])


class BridgeProfile(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory(prefix='lx06-profile-', dir='/tmp')
        out = Path(cls.tmp.name)
        cls.cert, cls.key, cls.wrong_ca = out/'cert.pem', out/'key.pem', out/'other.pem'
        for cert, key, ip in ((cls.cert, cls.key, '127.0.0.1'),
                              (cls.wrong_ca, out/'other-key.pem', '127.0.0.1'),
                              (out/'wrong-ip.pem', out/'unused.pem', '127.0.0.2')):
            # Wrong-IP certificate deliberately uses the SAME key/pin.
            command = ['openssl', 'req', '-x509', '-newkey', 'rsa:2048', '-nodes', '-days', '1',
                       '-subj', '/CN=LX06 TEST FIXTURE', '-addext', 'subjectAltName=IP:'+ip,
                       '-keyout', str(key), '-out', str(cert)]
            if ip != '127.0.0.1':
                command = ['openssl', 'req', '-x509', '-new', '-key', str(cls.key), '-days', '1',
                           '-subj', '/CN=LX06 TEST FIXTURE', '-addext', 'subjectAltName=IP:'+ip, '-out', str(cert)]
            subprocess.run(command, check=True, capture_output=True)
        pub = subprocess.run(['openssl', 'x509', '-in', str(cls.cert), '-pubkey', '-noout'], check=True, capture_output=True).stdout
        der = subprocess.run(['openssl', 'pkey', '-pubin', '-outform', 'DER'], input=pub, check=True, capture_output=True).stdout
        cls.pin = hashlib.sha256(der).digest()
        sources = [COMMON/n for n in ('caps.c', 'caps_json.c', 'describe.c')]
        sources += [BRIDGE/n for n in ('wire.c', 'discovery.c', 'operation.c', 'session.c', 'profile.c')]
        sources += [HERE/'shared/t267_profile_fixture.c', BRIDGE/'../adapters/support/xiaozhi/ws_frame.c']
        cls.compile_command = ['gcc', '-std=c11', '-Wall', '-Wextra', '-Werror', '-Wno-deprecated-declarations',
                               '-O2', '-fPIC', '-shared', *map(str, sources), '-lssl', '-lcrypto', '-o', str(out/'profile.so')]
        result = subprocess.run(cls.compile_command, capture_output=True)
        if result.returncode:
            raise RuntimeError(result.stderr.decode())
        cls.lib = C.CDLL(str(out/'profile.so'))
        cls.lib.profile_fixture_new.restype = C.c_void_p
        cls.lib.profile_fixture_free.argtypes = [C.c_void_p]
        cls.lib.profile_fixture_dial.argtypes = [C.c_void_p, C.c_char_p, C.c_uint, C.c_char_p, C.c_char_p,
            C.c_void_p, C.c_uint64, C.c_uint64, C.c_void_p, C.c_size_t]
        for name in ('pump', 'begin', 'release', 'close'):
            getattr(cls.lib, 'profile_fixture_'+name).argtypes = [C.c_void_p, C.c_uint64, C.c_uint64]
        cls.lib.profile_fixture_send.argtypes = [C.c_void_p, C.c_uint64, C.c_uint64, C.c_uint64, C.c_void_p, C.c_size_t]
        cls.lib.profile_fixture_submit.argtypes = [C.c_void_p, C.c_uint64, C.c_uint64, C.c_void_p, C.c_size_t]
        cls.lib.profile_fixture_get.argtypes = [C.c_void_p, C.c_uint]
        cls.lib.profile_fixture_error.argtypes = [C.c_void_p]
        cls.lib.profile_fixture_error.restype = C.c_char_p

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def setUp(self):
        self.f = self.lib.profile_fixture_new()
        self.assertTrue(self.f)
        self.peers = []
        self.caps = json.loads((COMMON/'caps.fixture.json').read_bytes())
        self.caps['features'].append('session.command_id')

    def tearDown(self):
        self.lib.profile_fixture_free(self.f)
        for peer in self.peers:
            peer.close()

    def peer(self, **kwargs):
        peer = Peer(self, **kwargs)
        self.peers.append(peer)
        return peer

    def dial(self, peer, run=1, epoch=7, ca=None, pin=None, token=TOKEN, host='127.0.0.1', request=None):
        raw = encoded(envelope(epoch=epoch) if request is None else request)
        return self.lib.profile_fixture_dial(self.f, host.encode(), peer.port, str(ca or self.cert).encode(),
            token.encode(), pin or self.pin, run, epoch, raw, len(raw))

    def pump_until(self, predicate, run=1, epoch=7, limit=2):
        end = time.monotonic()+limit
        events = []
        while time.monotonic() < end:
            rc = self.lib.profile_fixture_pump(self.f, run, epoch)
            events.append(rc)
            if predicate(rc):
                return events
            time.sleep(.002)
        self.fail('profile event deadline: '+str(events[-10:]))

    def get(self, key):
        return self.lib.profile_fixture_get(self.f, key)

    def live(self, handler=None):
        caps = deepcopy(self.caps)
        def exchange(peer, conn):
            opcode, first = read_ws(conn)
            peer.frames.put((opcode, first))
            conn.sendall(ws(wire(32, caps)))
            if handler:
                handler(peer, conn)
            else:
                while not peer.stop.wait(.02):
                    pass
        peer = self.peer(handler=exchange)
        self.assertEqual(self.dial(peer), 1)
        self.assertEqual(self.get(1), 0)  # authenticated is not caps
        self.pump_until(lambda rc: rc == 1)
        self.assertEqual(self.get(1), 1)
        return peer

    def test_actual_tls_caps_first_and_session_keep_same_socket(self):
        go = threading.Event()
        def exchange(peer, conn):
            for number in (1, 2):
                op, frame = read_ws(conn)
                peer.frames.put((op, frame))
                command = json.loads(frame[48:])['command_id']
                body = dict(command_id=command, task_id='fixture-'+str(number), state='started')
                conn.sendall(ws(wire(6, body, generation=5)))
                go.wait(2); go.clear()
                conn.sendall(ws(wire(32, dict(kind='result', command_id=command,
                    task_id='fixture-'+str(number), text='done'), generation=5)))
            while not peer.stop.wait(.02):
                pass
        peer = self.live(exchange)
        self.assertEqual(json.loads(peer.frames.get(timeout=1)[1][48:])['action'], 'caps.request')
        self.assertEqual(self.lib.profile_fixture_begin(self.f, 1, 7), 1)
        for number in (1, 2):
            command = UUID[:-1]+str(number+1)
            raw = encoded(envelope('demo.search', command=command, params={'query': 'fixture'}))
            self.assertEqual(self.lib.profile_fixture_send(self.f, 1, 7, 5, raw, len(raw)), 1)
            self.assertEqual(json.loads(peer.frames.get(timeout=1)[1][48:])['command_id'], command)
            self.pump_until(lambda rc: rc == 2)
            self.assertEqual(self.get(4), 1)
            self.assertEqual(self.get(2), 0)  # GRANT is ACK, never terminal
            self.assertEqual(self.get(3), 1)
            go.set()
            self.pump_until(lambda rc: rc == 3)
            self.assertEqual(self.get(2), 1)
            self.assertEqual(self.lib.profile_fixture_release(self.f, 1, 7), 1)
        self.assertEqual(len(peer.requests), 1)
        self.assertEqual(self.get(6), 2)

    def test_bad_ca_pin_and_ip_never_send_bearer(self):
        for kwargs in ({'ca': self.wrong_ca}, {'pin': b'x'*32},
                       {'ca': Path(self.tmp.name)/'wrong-ip.pem'}):
            with self.subTest(kwargs=kwargs):
                peer = self.peer(cert=kwargs.get('ca') if str(kwargs.get('ca', '')).endswith('wrong-ip.pem') else None)
                run = self.peers.index(peer)+1
                self.assertEqual(self.dial(peer, run=run, epoch=7+run, **kwargs), -2)
                self.assertEqual(self.get(1), 0)
                self.assertEqual(peer.requests, [])

    def test_tls13_only_rejected(self):
        peer = self.peer(tls=ssl.TLSVersion.TLSv1_3)
        self.assertEqual(self.dial(peer), -2)
        self.assertEqual(peer.requests, [])

    def test_wrong_token_http_rejected(self):
        peer = self.peer(token='fixture_expected_'+32*'y')
        self.assertEqual(self.dial(peer), -2)
        self.assertEqual(self.get(1), 0)
        self.assertEqual(self.lib.profile_fixture_error(self.f), b'token_invalid')

    def test_4001_maps_to_fixed_token_invalid(self):
        def close(peer, conn):
            peer.frames.put(read_ws(conn))
            conn.sendall(ws(struct.pack('!H', 4001), 8))
            peer.stop.wait(1)
        peer = self.peer(handler=close)
        self.assertEqual(self.dial(peer), 1)
        self.pump_until(lambda rc: rc == -2)
        self.assertEqual(self.lib.profile_fixture_error(self.f), b'token_invalid')
        self.assertEqual(self.get(1), 0)

    def test_shared_caps_request_refuses_before_any_connection(self):
        peer = self.peer()
        for patch in ({'action': 'demo.search'}, {'epoch': 6}, {'command_id': 'old'},
                      {'wake_source': 'manual'}, {'params': {'query': 'bad'}},
                      {'audio': {}}, {'set': {}}, {'target': 'demo'}, {'token': 'fixture'}):
            with self.subTest(patch=patch):
                value = envelope(); value.update(patch)
                self.assertEqual(self.dial(peer, request=value), -1)
        self.assertEqual(peer.requests, [])

    def test_profile_config_rejects_injection_and_public_host(self):
        peer = self.peer()
        for kwargs in ({'token': 'short'}, {'token': TOKEN+'\r\nX: x'}, {'host': '8.8.8.8'}, {'host': 'localhost'}):
            self.assertEqual(self.dial(peer, **kwargs), -1)
        self.assertEqual(peer.requests, [])

    def test_old_callback_and_epoch_reuse_do_not_close_live_successor(self):
        peer = self.live()
        self.assertEqual(self.lib.profile_fixture_pump(self.f, 0, 6), -1)
        self.lib.profile_fixture_close(self.f, 0, 6)
        self.assertEqual(self.dial(peer, run=2, epoch=7), -1)
        self.assertEqual(self.get(1), 1)
        self.assertEqual(self.get(7), 7)

    def test_new_dial_kicks_old_socket_forgets_caps_and_new_caps_required(self):
        self.live()
        peer = self.peer()
        self.assertEqual(self.dial(peer, run=2, epoch=8), 1)
        self.assertEqual(self.get(1), 0)
        self.assertEqual(self.lib.profile_fixture_begin(self.f, 2, 8), -1)
        self.assertEqual(self.lib.profile_fixture_pump(self.f, 1, 7), -1)
        self.lib.profile_fixture_close(self.f, 1, 7)
        self.assertEqual(self.get(7), 8)
        first = peer.frames.get(timeout=1)[1]
        self.assertEqual(json.loads(first[48:])['epoch'], 8)

    def test_wrong_versions_epochs_and_legacy_text_cannot_install_caps(self):
        cases = [wire(32, self.caps, version=2), wire(32, self.caps, epoch=6),
                 wire(32, dict(self.caps, bridge_version='2.3')),
                 wire(35, {'kind': 'command_ack', 'status': 'completed'}),
                 wire(32, {'kind': 'phone_status', 'call_ready': True})]
        for index, frame in enumerate(cases):
            with self.subTest(index=index):
                ep=7+index
                # Override epoch for all except the deliberately stale frame.
                if index != 1:
                    frame=frame[:16]+struct.pack('<Q',ep)+frame[24:]
                def exchange(peer, conn, data=frame):
                    peer.frames.put(read_ws(conn));conn.sendall(ws(data));peer.stop.wait(1)
                peer = self.peer(handler=exchange)
                self.assertEqual(self.dial(peer, run=index+1, epoch=ep), 1)
                if index == 3:  # diagnostic is permitted but never readiness
                    self.pump_until(lambda rc: rc == 6, run=index+1, epoch=ep)
                else:
                    self.pump_until(lambda rc: rc == -2, run=index+1, epoch=ep)
                self.assertEqual(self.get(1), 0)

    def test_wire_ping_exact_echo_and_no_empty_grant(self):
        nonce=b'\0\xfffixture-ping'
        def heartbeat(peer, conn):
            conn.sendall(ws(wire(42, nonce)))
            peer.frames.put(read_ws(conn))
            peer.stop.wait(1)
        peer=self.live(heartbeat)
        peer.frames.get(timeout=1)
        self.pump_until(lambda rc: rc == 3)  # discovery HEARTBEAT
        op, reply=peer.frames.get(timeout=1)
        self.assertEqual(op, 2)
        self.assertEqual(struct.unpack_from('<H',reply,6)[0],43)
        self.assertEqual(reply[48:],nonce)

    def test_http_duplicate_accept_and_extensions_rejected(self):
        for index, line in enumerate((b'Sec-WebSocket-Accept: wrong\r\n', b'Sec-WebSocket-Extensions: permessage-deflate\r\n')):
            peer=self.peer(upgrade=lambda b, line=line: b[:-2]+line+b'\r\n')
            self.assertEqual(self.dial(peer, run=index+1, epoch=index+7), -2)
            self.assertEqual(self.get(1),0)

    def test_cancel_same_connection_and_disconnect_retains_original_owned(self):
        got=threading.Event()
        def control(peer, conn):
            peer.frames.put(read_ws(conn))
            peer.frames.put(read_ws(conn));got.set()
            # EOF after CANCEL is uncertainty, never task cancellation/reap.
        peer=self.live(control)
        peer.frames.get(timeout=1)
        self.assertEqual(self.lib.profile_fixture_begin(self.f,1,7),1)
        raw=encoded(envelope('demo.search',command=UUID[:-1]+'2',params={'query':'fixture'}))
        self.assertEqual(self.lib.profile_fixture_send(self.f,1,7,5,raw,len(raw)),1)
        peer.frames.get(timeout=1)
        cancel=wire(3,generation=5)
        self.assertEqual(self.lib.profile_fixture_submit(self.f,1,7,cancel,len(cancel)),1)
        self.assertTrue(got.wait(1))
        received=peer.frames.get(timeout=1)[1]
        self.assertEqual(received,cancel)
        self.pump_until(lambda rc:rc==-2)
        self.assertEqual(self.get(3),1)
        self.assertEqual(self.get(2),0)
        self.assertEqual(self.get(1),0)

    def test_discovery_only_a22_cannot_submit_business_or_ctl(self):
        self.live()
        for kind in (1, 3, 4, 46):
            raw=wire(kind)
            self.assertEqual(self.lib.profile_fixture_submit(self.f,1,7,raw,len(raw)),-1)
        self.assertEqual(self.get(1),1)
        self.assertEqual(self.get(6),0)

    def test_caps_timeout_five_seconds_no_second_open_or_retry(self):
        peer=self.peer()
        self.assertEqual(self.dial(peer),1)
        self.assertEqual(peer.frames.get(timeout=1)[1][6],1)
        start=time.monotonic()
        self.pump_until(lambda rc:rc==-2,limit=6)
        self.assertGreaterEqual(time.monotonic()-start,4.8)
        self.assertEqual(self.get(1),0)
        frames=[]
        while not peer.frames.empty():
            frames.append(peer.frames.get_nowait()[1][6])
        self.assertTrue(all(kind==42 for kind in frames))

    def test_heartbeat_requires_current_wire_pong_with_six_second_death(self):
        def echo(peer,conn):
            # Wrong Wire nonce and unsolicited WS pong must not renew liveness.
            conn.settimeout(8)
            while not peer.stop.is_set():
                op,data=read_ws(conn)
                peer.frames.put((op,data))
                if data[6]==42:
                    conn.sendall(ws(wire(43,b'old-nonce'))+ws(b'unsolicited',10))
        peer=self.live(echo)
        peer.frames.get(timeout=1)
        start=time.monotonic()
        self.pump_until(lambda rc:rc==-2,limit=7)
        self.assertGreaterEqual(time.monotonic()-start,5.7)
        self.assertEqual(self.get(1),0)
        frames=[]
        while not peer.frames.empty():
            frames.append(peer.frames.get_nowait()[1])
        self.assertEqual(len(frames),1)  # pending nonce isn't replaced every 2s
        self.assertEqual(frames[0][6],42)

    def test_raw_resume_same_socket_and_old_local_submit_does_not_send(self):
        def control(peer,conn):
            for _ in range(3):
                peer.frames.put(read_ws(conn))
            peer.stop.wait(1)
        peer=self.live(control)
        peer.frames.get(timeout=1)
        self.assertEqual(self.lib.profile_fixture_begin(self.f,1,7),1)
        raw=encoded(envelope('demo.search',command=UUID[:-1]+'2',params={'query':'fixture'}))
        self.assertEqual(self.lib.profile_fixture_send(self.f,1,7,5,raw,len(raw)),1)
        peer.frames.get(timeout=1)
        for kind in (3,4):
            frame=wire(kind,generation=5)
            self.assertEqual(self.lib.profile_fixture_submit(self.f,0,6,frame,len(frame)),-1)
            self.assertEqual(self.lib.profile_fixture_submit(self.f,1,7,frame,len(frame)),1)
            self.assertEqual(peer.frames.get(timeout=1)[1],frame)
        self.assertEqual(len(peer.requests),1)
        self.assertEqual(self.get(2),0)

    def test_bad_websocket_framing_closes_without_caps(self):
        good=ws(wire(32,self.caps))
        for index,data in enumerate((bytes([good[0]&127])+good[1:],ws(b'{}',1),
                                     b'\x82\x7e\x20\x31',b'\x82\xff')):
            def bad(peer,conn,data=data):
                peer.frames.put(read_ws(conn));conn.sendall(data);peer.stop.wait(1)
            peer=self.peer(handler=bad)
            self.assertEqual(self.dial(peer,run=index+1,epoch=index+7),1)
            self.pump_until(lambda rc:rc==-2,run=index+1,epoch=index+7)
            self.assertEqual(self.get(1),0)


if __name__ == '__main__':
    unittest.main()

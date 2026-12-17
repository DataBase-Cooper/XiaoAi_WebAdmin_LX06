"""Offline prototype tests; never imports or runs production services."""
import multiprocessing
import os
import tempfile
import unittest
from pathlib import Path
from upload_contract_prototype import Store, Refused


def writer(path, gate, queue):
    store = Store(path, 300, 100)
    gate.wait()
    queue.put(store.admit('same.sh', 3, lambda: b'NEW'))


def crash_writer(path, stage, queue):
    store = Store(path, 100, 10)
    def crash(point, ident):
        if point == stage:
            queue.put(ident)
            queue.close()
            queue.join_thread()
            os._exit(37)
    store.admit('crash.sh', 4, lambda: b'DATA', crash)


class Contract(unittest.TestCase):
    def test_failed_deploy_retains_both_and_retry_uses_exact_id(self):
        with tempfile.TemporaryDirectory() as d:
            store = Store(Path(d), 100, 10)
            old = store.admit('same.sh', 3, lambda: b'OLD')
            new = store.admit('same.sh', 3, lambda: b'NEW')
            def fail(name, data):
                raise OSError('synthetic deployment failure')
            with self.assertRaises(OSError):
                store.retry(new, fail)
            self.assertEqual(store.retrieve(old), ('same.sh', b'OLD'))
            self.assertEqual(store.retrieve(new), ('same.sh', b'NEW'))
            received = []
            store.retry(new, lambda name, data: received.append((name, data)))
            self.assertEqual(received, [('same.sh', b'NEW')])
            self.assertEqual(store.retrieve(old), ('same.sh', b'OLD'))

    def test_client_obtains_id_before_sending_body_and_recovers_lost_reply(self):
        with tempfile.TemporaryDirectory() as d:
            store = Store(d, 100, 10)
            ident = store.reserve('x', 3)
            store.complete(ident, lambda: b'abc')
            reopened = Store(d, 100, 10)
            self.assertEqual(reopened.retrieve(ident), ('x', b'abc'))
            received = []
            reopened.retry(ident, lambda name, data: received.append((name, data)))
            self.assertEqual(received, [('x', b'abc')])

    def test_capacity_refuses_before_body_and_keeps_old(self):
        with tempfile.TemporaryDirectory() as d:
            store = Store(d, 3, 2)
            ident = store.admit('old', 3, lambda: b'OLD')
            called = []
            with self.assertRaises(Refused):
                store.admit('new', 1, lambda: called.append(True))
            self.assertEqual(called, [])
            self.assertEqual(store.retrieve(ident), ('old', b'OLD'))

    def test_concurrent_writers_keep_all_and_cap(self):
        with tempfile.TemporaryDirectory() as d:
            ctx = multiprocessing.get_context('fork')
            gate, queue = ctx.Event(), ctx.Queue()
            ps = [ctx.Process(target=writer, args=(d, gate, queue)) for _ in range(12)]
            for p in ps: p.start()
            gate.set()
            ids = [queue.get(timeout=10) for _ in ps]
            for p in ps:
                p.join(10)
                self.assertEqual(p.exitcode, 0)
            self.assertEqual(len(set(ids)), len(ids))
            store = Store(d, 36, 12)
            for ident in ids:
                self.assertEqual(store.retrieve(ident), ('same.sh', b'NEW'))
            with self.assertRaises(Refused): store.admit('new', 1, lambda: b'x')

    def test_process_crashes_leave_reserved_or_complete_objects(self):
        for phase in ('reserved', 'data', 'done'):
            with self.subTest(phase=phase), tempfile.TemporaryDirectory() as d:
                store = Store(d, 100, 10)
                old = store.admit('old', 3, lambda: b'OLD')
                ctx = multiprocessing.get_context('fork')
                queue = ctx.Queue()
                p = ctx.Process(target=crash_writer, args=(d, phase, queue))
                p.start()
                ident = queue.get(timeout=10)
                p.join(10)
                self.assertEqual(p.exitcode, 37)
                reopened = Store(d, 7, 10)
                self.assertEqual(reopened.retrieve(old), ('old', b'OLD'))
                if phase == 'done':
                    self.assertEqual(reopened.retrieve(ident), ('crash.sh', b'DATA'))
                else:
                    with self.assertRaises((Refused, FileNotFoundError)):
                        reopened.retrieve(ident)
                with self.assertRaises(Refused): reopened.admit('more', 1, lambda: b'x')

    def test_symlink_and_invalid_path_refused_without_deletion(self):
        with tempfile.TemporaryDirectory() as base:
            root = Path(base) / 'real'
            root.mkdir(mode=0o700)
            link = Path(base) / 'link'
            link.symlink_to(root, target_is_directory=True)
            with self.assertRaises(OSError): Store(link, 100, 10)
            store = Store(root, 100, 10)
            with self.assertRaises(Refused): store.admit('../outside', 1, lambda: b'x')
            outside = Path(base) / 'outside'
            outside.write_bytes(b'SAFE')
            ident = 'a' * 32
            (root / (ident + '.meta')).symlink_to(outside)
            with self.assertRaises(Refused): store.admit('valid', 1, lambda: b'x')
            self.assertEqual(outside.read_bytes(), b'SAFE')
            self.assertTrue((root / (ident + '.meta')).is_symlink())

    def test_forced_id_collision_preserves_first_object(self):
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as d:
            store = Store(d, 100, 10)
            first, second = 'a' * 32, 'b' * 32
            with patch('upload_contract_prototype.secrets.token_hex', side_effect=[first, first, second]):
                old = store.admit('same', 3, lambda: b'OLD')
                new = store.admit('same', 3, lambda: b'NEW')
            self.assertEqual((old, new), (first, second))
            self.assertEqual(store.retrieve(old), ('same', b'OLD'))
            self.assertEqual(store.retrieve(new), ('same', b'NEW'))

    def test_data_symlink_refuses_without_reading_or_overwriting_target(self):
        with tempfile.TemporaryDirectory() as base:
            root = Path(base) / 'real'
            root.mkdir(mode=0o700)
            outside = Path(base) / 'outside'
            outside.write_bytes(b'SAFE')
            store = Store(root, 100, 10)
            ident = store.reserve('x', 4)
            (root / (ident + '.data')).symlink_to(outside)
            called = []
            with self.assertRaises(Refused): store.complete(ident, lambda: called.append(True))
            self.assertEqual(called, [])
            self.assertEqual(outside.read_bytes(), b'SAFE')
            self.assertTrue((root / (ident + '.data')).is_symlink())

    def test_no_deletion_including_after_successful_retry(self):
        with tempfile.TemporaryDirectory() as d:
            store = Store(d, 100, 10)
            ident = store.admit('x', 3, lambda: b'abc')
            before = {p.name: p.read_bytes() for p in Path(d).iterdir()}
            store.retry(ident, lambda name, data: None)
            self.assertEqual(before, {p.name: p.read_bytes() for p in Path(d).iterdir()})
            self.assertFalse(hasattr(store, 'delete'))

if __name__ == '__main__':
    unittest.main()

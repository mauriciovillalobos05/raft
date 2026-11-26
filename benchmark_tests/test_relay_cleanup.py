"""Relay ownership checks without requiring local network permissions."""
import threading
import unittest
from unittest.mock import Mock
from benchmarks.scenarios import LinkProxy


class RelayCleanupTests(unittest.TestCase):
    def test_finished_pair_releases_descriptors_after_both_directions(self):
        proxy = LinkProxy.__new__(LinkProxy)
        proxy.lock = threading.Lock()
        proxy.stop = threading.Event()
        proxy.threads = []
        first, second = Mock(), Mock()
        first.recv.return_value = second.recv.return_value = b''
        proxy.sockets = [first, second]
        pair = {'sockets': (first, second), 'remaining': 2}
        proxy.relay(first, second, pair)
        first.close.assert_not_called()
        second.close.assert_not_called()
        proxy.relay(second, first, pair)
        first.close.assert_called_once()
        second.close.assert_called_once()
        self.assertEqual(proxy.sockets, [])

    def test_fresh_connection_churn_does_not_retain_sockets(self):
        proxy = LinkProxy.__new__(LinkProxy)
        proxy.lock = threading.Lock()
        proxy.stop = threading.Event()
        proxy.threads = []
        proxy.sockets = []
        for _ in range(300):
            first, second = Mock(), Mock()
            first.recv.return_value = second.recv.return_value = b''
            proxy.sockets.extend((first, second))
            pair = {'sockets': (first, second), 'remaining': 2}
            proxy.relay(first, second, pair)
            proxy.relay(second, first, pair)
            self.assertEqual(proxy.sockets, [])

    def test_reverse_response_survives_half_close(self):
        proxy = LinkProxy.__new__(LinkProxy)
        proxy.lock = threading.Lock()
        proxy.stop = threading.Event()
        proxy.threads = []
        proxy.random = Mock()
        proxy.random.random.return_value = 1.0
        proxy.loss = proxy.delay = 0
        proxy.chunks = proxy.stalls = 0
        first, second = Mock(), Mock()
        first.recv.return_value = b''
        second.recv.side_effect = [b'response', b'']
        proxy.sockets = [first, second]
        pair = {'sockets': (first, second), 'remaining': 2}
        proxy.relay(first, second, pair)
        first.close.assert_not_called()
        proxy.relay(second, first, pair)
        first.sendall.assert_called_once_with(b'response')
        first.close.assert_called_once()
        second.close.assert_called_once()

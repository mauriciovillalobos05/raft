"""Deterministic retry draws and actual ticker scheduling without sockets."""
from pathlib import Path
from types import SimpleNamespace
import tempfile
import threading
import unittest
from benchmarks.evaluation_support import timer_draw
from benchmarks.evaluation_timer import BenchmarkTimer


class TermTimerTests(unittest.TestCase):
    def test_retry_changes_draw_without_reset_count_dependence(self):
        draws = [timer_draw(20261119, 1, 'B', 1000, 2000, term=t) for t in range(1, 9)]
        self.assertEqual(len(set(draws)), 8)
        self.assertTrue(all(1000 <= x <= 2000 for x in draws))
        for term, value in enumerate(draws, 1):
            for _ in range(10):
                self.assertEqual(value, timer_draw(20261119, 1, 'B', 1000, 2000, term=term))
        self.assertNotEqual(draws, [timer_draw(20261119, 1, 'C', 1000, 2000, term=t) for t in range(1, 9)])

    def test_ticker_uses_new_draw_after_failed_vote(self):
        waits = []
        terms = SimpleNamespace(current_term=1, state=SimpleNamespace(name='candidate'))
        node = SimpleNamespace(raft_terms=terms, lock=threading.Lock(), election_winners={})
        node.killed = lambda: len(waits) >= 3
        def vote():
            terms.current_term += 1
        node.request_vote = vote
        def wait(seconds):
            waits.append(seconds)
            return False
        node.election_timer_event = SimpleNamespace(clear=lambda: None, wait=wait, is_set=lambda: False)
        with tempfile.TemporaryDirectory() as tmp:
            timer = BenchmarkTimer(node, 1000, Path(tmp), draw_for_term=lambda term: 1000 + term * 100)
            timer.ticker()
            self.assertEqual(waits, [1.1, 1.2, 1.3])
            expiries = [e for e in timer.snapshot() if e['kind'] == 'failure_detected']
            self.assertEqual([e['timeout_ms'] for e in expiries], [1100, 1200])
            self.assertEqual([e['term'] for e in expiries], [1, 2])

    def test_heartbeat_resets_reuse_same_term_draw(self):
        waits = []
        terms = SimpleNamespace(current_term=4, state=SimpleNamespace(name='follower'))
        node = SimpleNamespace(raft_terms=terms, lock=threading.Lock(), election_winners={})
        node.killed = lambda: len(waits) >= 3
        node.request_vote = lambda: self.fail('heartbeat reset must not start election')
        def wait(seconds):
            waits.append(seconds)
            return True
        node.election_timer_event = SimpleNamespace(clear=lambda: None, wait=wait, is_set=lambda: True)
        with tempfile.TemporaryDirectory() as tmp:
            timer = BenchmarkTimer(node, 1000, Path(tmp), draw_for_term=lambda term: 1000 + term * 100)
            timer.ticker()
            self.assertEqual(waits, [1.4, 1.4, 1.4])
            self.assertFalse(any(e['kind'] == 'failure_detected' for e in timer.snapshot()))

    def test_term_validation(self):
        for term in (-1, 1.5):
            with self.assertRaises(ValueError):
                timer_draw(1, 1, 'A', 150, 300, term=term)

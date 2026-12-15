"""Opt-in benchmark timer/instrumentation; no production Raft modifications."""
import json
import threading
import time


class WinningTerms(dict):
    def __init__(self, original, record):
        super().__init__(original)
        self.record = record

    def __setitem__(self, term, node):
        super().__setitem__(term, node)
        self.record('leader_elected', term=term, node=node)


class BenchmarkTimer:
    def __init__(self, node, timeout_ms, directory, *, draw_for_term=None):
        self.node, self.timeout_ms = node, timeout_ms
        self.draw_for_term = draw_for_term
        self.events = []
        self.lock = threading.Lock()
        self.path = directory / 'events.jsonl'
        self.node.election_winners = WinningTerms(node.election_winners, self.record)
        self.node.timer_thread = threading.Thread(target=self.ticker, daemon=True)
        original = node.request_vote
        def measured_vote():
            started = time.monotonic_ns()
            self.record('request_vote_started', started_ns=started)
            try:
                return original()
            finally:
                self.record('request_vote_finished', started_ns=started,
                            term=node.raft_terms.current_term)
        node.request_vote = measured_vote
        self.record('timer_configured', timeout_ms=timeout_ms,
                    scheme='term-v2' if draw_for_term else 'fixed-v1')

    def record(self, kind, **fields):
        event = {'kind': kind, 'monotonic_ns': time.monotonic_ns(), **fields}
        with self.lock:
            self.events.append(event)
            with self.path.open('a') as stream:
                stream.write(json.dumps(event) + '\n')

    def snapshot(self):
        with self.lock:
            return list(self.events)

    def ticker(self):
        node = self.node
        while not node.killed():
            with node.lock:
                node.election_timer_event.clear()
                term = node.raft_terms.current_term
                timeout_ms = self.draw_for_term(term) if self.draw_for_term else self.timeout_ms
                self.timeout_ms = timeout_ms
                node.raft_terms.election_timer = timeout_ms / 1000
            self.record('timer_armed', timeout_ms=timeout_ms, term=term)
            reset_at = time.monotonic_ns()
            interrupted = node.election_timer_event.wait(timeout_ms / 1000)
            if node.killed():
                return
            if interrupted:
                continue
            with node.lock:
                if (node.raft_terms.state.name == 'leader'
                        or node.raft_terms.current_term != term
                        or node.election_timer_event.is_set()):
                    continue
            self.record('failure_detected', timer_started_ns=reset_at,
                        timeout_ms=timeout_ms, term=term)
            node.request_vote()

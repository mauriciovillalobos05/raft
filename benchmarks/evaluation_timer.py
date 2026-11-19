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
    def __init__(self, node, timeout_ms, directory):
        self.node, self.timeout_ms = node, timeout_ms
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
        self.record('timer_configured', timeout_ms=timeout_ms)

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
            node.election_timer_event.clear()
            node.raft_terms.election_timer = self.timeout_ms / 1000
            reset_at = time.monotonic_ns()
            interrupted = node.election_timer_event.wait(self.timeout_ms / 1000)
            if node.killed():
                return
            if interrupted:
                continue
            with node.lock:
                if node.raft_terms.state.name == 'leader':
                    continue
            self.record('failure_detected', timer_started_ns=reset_at,
                        timeout_ms=self.timeout_ms, term=node.raft_terms.current_term)
            node.request_vote()

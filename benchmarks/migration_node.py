"""Isolated Raft process for migration and peer-link experiments only."""
import argparse
import asyncio
from collections import Counter
import json
import os
from pathlib import Path
import random
import signal
import threading
import time

from inmem.byte_data_db import ByteDataDB
from inmem.state_machine_applier import StateMachineApplier
from raft.raft_rpc import create_rpc_server
from raft.raft_server import Raft
from raft.raft_websocket_manager import WebSocketManager
from security.auth import get_auth
from security.transport import EVIDENCE


def atomic_json(path, data):
    temporary = path.with_suffix('.tmp')
    temporary.write_text(json.dumps(data))
    temporary.replace(path)


class PeerLease:
    """Release a serialized peer lease while retaining its authenticated socket."""
    def __init__(self, connection, lock):
        self.connection = connection
        self.lock = lock

    def __getattr__(self, name):
        return getattr(self.connection, name)

    def close(self):
        self.lock.release()


class PeerConnections:
    """Benchmark-only adapter around the normal AuthConfig.connect entry point."""
    def __init__(self, mode, routes):
        self.auth = get_auth()
        self.original = self.auth.connect
        self.mode, self.routes = mode, routes
        self.connections = {}
        self.locks = {}
        self.guard = threading.Lock()
        self.auth.connect = self.connect

    def connect(self, host, port, identity, expected_node, transport_class=None):
        if self.auth.identities[identity]['role'] != 'node':
            return self.original(host, port, identity, expected_node, transport_class)
        route = self.routes.get(str(expected_node))
        if route:
            host, port = route['host'], route['port']
        if self.mode == 'fresh':
            return self.original(host, port, identity, expected_node, transport_class)
        key = (identity, str(expected_node))
        with self.guard:
            lock = self.locks.setdefault(key, threading.Lock())
        lock.acquire()
        try:
            connection = self.connections.get(key)
            if connection is None or connection.closed:
                connection = self.original(host, port, identity, expected_node, transport_class)
                self.connections[key] = connection
            return PeerLease(connection, lock)
        except BaseException:
            lock.release()
            raise

    def close(self):
        self.auth.connect = self.original
        for connection in self.connections.values():
            connection.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--node', required=True)
    parser.add_argument('--directory', required=True)
    parser.add_argument('--cluster', required=True)
    parser.add_argument('--routes', required=True)
    parser.add_argument('--peer-mode', choices=('fresh', 'pooled'), default='fresh')
    parser.add_argument('--seed', type=int, required=True)
    parser.add_argument('--timeout-ms', type=float)
    parser.add_argument('--timer-seed', type=int)
    parser.add_argument('--timer-block', type=int)
    parser.add_argument('--timer-minimum-ms', type=float)
    parser.add_argument('--timer-maximum-ms', type=float)
    parser.add_argument('--cadence-ms', type=float, default=100.)
    parser.add_argument('--controlled-start', action='store_true')
    args = parser.parse_args()
    if args.cadence_ms <= 0 or (args.timeout_ms is not None and args.timeout_ms <= 0):
        parser.error('timing values must be positive')
    timer_fields = (args.timer_seed, args.timer_block, args.timer_minimum_ms, args.timer_maximum_ms)
    if any(value is not None for value in timer_fields):
        if any(value is None for value in timer_fields) or args.timeout_ms is None:
            parser.error('term timer requires all timer fields and timeout-ms')
        if args.timer_block < 1 or not 0 < args.timer_minimum_ms < args.timer_maximum_ms:
            parser.error('term timer requires positive block and a nonzero timeout range')
    directory = Path(args.directory).resolve()
    cluster = json.loads(Path(args.cluster).read_text())
    routes = json.loads(Path(args.routes).read_text()).get(args.node, {})
    random.seed(args.seed + ord(args.node))
    os.chdir(directory)
    stop = threading.Event()
    signal.signal(signal.SIGTERM, lambda *_: stop.set())
    loop = asyncio.new_event_loop()
    loop_thread = threading.Thread(target=loop.run_forever, daemon=True)
    loop_thread.start()
    WebSocketManager.get_ws_manager().set_event_loop(loop)
    pool = PeerConnections(args.peer_mode, routes)
    db = ByteDataDB()
    node = Raft(args.node, peers_config={k: v for k, v in cluster.items() if k != args.node},
                logs_file_path=str(directory / 'log.jsonl'), state_machine_applier=StateMachineApplier(db))
    election_attempt = {}
    request_vote = node.request_vote
    def measured_vote():
        election_attempt.clear()
        election_attempt['started_ns'] = time.monotonic_ns()
        try:
            return request_vote()
        finally:
            election_attempt['finished_ns'] = time.monotonic_ns()
    node.request_vote = measured_vote
    timer = None
    if args.timeout_ms is not None:
        from benchmarks.evaluation_timer import BenchmarkTimer
        draw_for_term = None
        if args.timer_seed is not None:
            from benchmarks.evaluation_support import timer_draw
            def draw_for_term(term):
                return timer_draw(args.timer_seed, args.timer_block, args.node,
                                  args.timer_minimum_ms, args.timer_maximum_ms, term=term)
        timer = BenchmarkTimer(node, args.timeout_ms, directory, draw_for_term=draw_for_term)
    server = create_rpc_server(node, db, **cluster[args.node])
    server_thread = threading.Thread(target=server.start, daemon=True)
    server_thread.start()
    # Keep native randomized election detection. Use the same existing replication
    # handler at a documented 100 ms benchmark interval, without a second driver.
    if not args.controlled_start:
        node.timer_thread.start()
    def replicate():
        while not stop.is_set():
            if not node.killed() and node.raft_terms.state.name == 'leader':
                node.send_health_checks()
            stop.wait(args.cadence_ms / 1000)
    pump = threading.Thread(target=replicate, daemon=True)
    pump.start()
    handled = None
    command_file, reply_file = directory / 'command.json', directory / 'reply.json'
    try:
        while not stop.wait(.02):
            if command_file.exists():
                command = json.loads(command_file.read_text())
                if command['id'] != handled:
                    action = command['action']
                    if action == 'arm':
                        if not node.timer_thread.is_alive():
                            node.timer_thread.start()
                    elif action == 'elect':
                        node.request_vote()
                    elif action == 'warm':
                        for peer, endpoint in node.raft_terms.peers.items():
                            try:
                                connection = get_auth().connect(**endpoint, identity=args.node, expected_node=peer,
                                                                transport_class='node-peer')
                                connection.close()
                            except OSError:
                                pass
                    else:
                        raise ValueError(f'Unknown benchmark control action {action}')
                    handled = command['id']
                    atomic_json(reply_file, {'id': handled})
            with node.lock:
                status = {'node': args.node, 'state': node.raft_terms.state.name,
                          'profile': os.environ['RAFT_PQC_PROFILE'],
                          'term': node.raft_terms.current_term, 'commit_index': node.raft_terms.commit_index,
                          'last_log_index': node.raft_terms.last_log_index,
                          'votes': dict(node.received_votes), 'monotonic_ns': time.monotonic_ns()}
            status['election_attempt'] = dict(election_attempt)
            if timer is not None:
                status['benchmark_events'] = timer.snapshot()
                status['timeout_ms'] = timer.timeout_ms
                status['cadence_ms'] = args.cadence_ms
            with EVIDENCE.lock:
                status['transport_counts'] = [dict(transport_class=c, outcome=o, count=n)
                                             for (c, o), n in EVIDENCE.counts.items()]
                status['negotiated_groups'] = dict(Counter(r.get('key_exchange_group') for r in EVIDENCE.records
                                                          if r.get('outcome') in ('accepted', 'fallback')))
                status['peer_connections'] = dict(Counter(
                    f"{r['direction']}:{r['peer_identity']}" for r in EVIDENCE.records
                    if r.get('class') == 'node-peer' and r.get('outcome') in ('accepted', 'fallback')))
            atomic_json(directory / 'status.json', status)
    finally:
        node.kill()
        node.election_timer_event.set()
        stop.set()
        server.close()
        server_thread.join(5)
        pump.join(10)
        if node.timer_thread.ident is not None:
            node.timer_thread.join(10)
        pool.close()
        loop.call_soon_threadsafe(loop.stop)
        loop_thread.join(3)
        loop.close()


if __name__ == '__main__':
    main()

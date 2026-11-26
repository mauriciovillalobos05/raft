"""Staged migration and automatic recovery over an impaired peer link.

python -m benchmarks.migration --output benchmarks/migration-results --trials 5
"""
import argparse
from contextlib import redirect_stdout, redirect_stderr
import json
import os
from pathlib import Path
import random
import resource
import socket
import subprocess
import sys
import tempfile
import threading
import time

from benchmarks.migration_node import atomic_json
from benchmarks.scenarios import LinkProxy


class ProcessCluster:
    def __init__(self, directory, profiles, mode, seed, condition=None, timing=None):
        self.directory = directory
        self.timing = timing
        self.processes, self.profiles, self.logs = {}, {}, []
        self.sequence = 0
        self.seed, self.mode = seed, mode
        self.config, self.reservations = {}, {}
        self.proxies = []
        for node in profiles:
            reserved = socket.socket()
            reserved.bind(('127.0.0.1', 0))
            self.reservations[node] = reserved
            self.config[node] = {'host': '127.0.0.1', 'port': reserved.getsockname()[1]}
            (directory / node).mkdir()
        self.routes = {}
        if condition is not None:
            delay, loss = condition
            # B-C is the single logical peer link under test. Both directions
            # traverse opaque relays. After A fails it is the surviving quorum link.
            for source, target in [('B', 'C'), ('C', 'B')]:
                endpoint = self.config[target]
                proxy = LinkProxy((endpoint['host'], endpoint['port']), delay, loss,
                                  seed + ord(source))
                self.proxies.append(proxy)
                self.routes.setdefault(source, {})[target] = {'host': '127.0.0.1', 'port': proxy.port}
        self.config_file, self.routes_file = directory / 'cluster.json', directory / 'routes.json'
        atomic_json(self.config_file, self.config)
        atomic_json(self.routes_file, self.routes)
        try:
            for node, profile in profiles.items():
                self.start(node, profile)
        except BaseException:
            self.close()
            raise

    def start(self, node, profile):
        reservation = self.reservations.pop(node, None)
        if reservation:
            reservation.close()
        directory = self.directory / node
        for name in ('status.json', 'command.json', 'reply.json'):
            (directory / name).unlink(missing_ok=True)
        log = (directory / 'worker.log').open('a')
        self.logs.append(log)
        command = [sys.executable, '-m', 'security.launcher', '--profile', profile,
                   '-m', 'benchmarks.migration_node', '--node', node, '--directory', str(directory),
                   '--cluster', str(self.config_file), '--routes', str(self.routes_file),
                   '--peer-mode', self.mode, '--seed', str(self.seed)]
        if self.timing is not None:
            command += ['--timeout-ms', str(self.timing['draws'][node]),
                        '--cadence-ms', str(self.timing['cadence_ms']), '--controlled-start']
            if 'block' in self.timing:
                command += ['--timer-seed', str(self.timing['seed']),
                            '--timer-block', str(self.timing['block']),
                            '--timer-minimum-ms', str(self.timing['minimum_ms']),
                            '--timer-maximum-ms', str(self.timing['maximum_ms'])]
        self.processes[node] = subprocess.Popen(command, stdout=log, stderr=log,
                                                start_new_session=False)
        self.profiles[node] = profile
        deadline = time.monotonic() + 12
        while not (directory / 'status.json').exists():
            if self.processes[node].poll() is not None or time.monotonic() > deadline:
                raise RuntimeError(f'Node {node} failed to start: ' + (directory / 'worker.log').read_text()[-3000:])
            time.sleep(.02)

    def stop(self, node):
        process = self.processes[node]
        if process.poll() is None:
            process.terminate()
            try:
                process.wait(15)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()
                raise RuntimeError(f'Node {node} required forced termination')

    def restart(self, node, profile):
        self.stop(node)
        self.start(node, profile)

    def snapshots(self):
        result = {}
        for node, process in self.processes.items():
            if process.poll() is None:
                path = self.directory / node / 'status.json'
                if path.exists():
                    result[node] = json.loads(path.read_text())
        return result

    def leader(self):
        candidates = [s for s in self.snapshots().values() if s['state'] == 'leader']
        if not candidates:
            return None
        highest = max(s['term'] for s in candidates)
        winners = [s['node'] for s in candidates if s['term'] == highest]
        if len(winners) != 1:
            raise RuntimeError('Multiple reported leaders in the same term')
        return winners[0]

    def command(self, node, action):
        self.sequence += 1
        identifier = self.sequence
        directory = self.directory / node
        atomic_json(directory / 'command.json', {'id': identifier, 'action': action})
        deadline = time.monotonic() + 20
        while time.monotonic() < deadline:
            reply = directory / 'reply.json'
            if reply.exists() and json.loads(reply.read_text())['id'] == identifier:
                return
            if self.processes[node].poll() is not None:
                raise RuntimeError(f'Node {node} exited during {action}')
            time.sleep(.02)
        raise TimeoutError(f'Node {node} control {action} timed out')

    def close(self):
        for node in list(self.processes):
            self.stop(node)
        for reservation in self.reservations.values():
            reservation.close()
        for proxy in self.proxies:
            proxy.close()
        for log in self.logs:
            log.close()


class Traffic:
    """Continuous writes with majority-commit and read verification."""
    def __init__(self, cluster):
        self.cluster = cluster
        self.stop = threading.Event()
        self.lock = threading.Lock()
        self.successes, self.failures = [], []
        self.history_key = None
        self.history_checks = 0
        self.phase = 'initial'
        self.thread = threading.Thread(target=self.run, daemon=True)
        self.thread.start()

    def run(self):
        from security.auth import get_auth
        from security.wire import encode
        sequence = 0
        while not self.stop.is_set():
            sequence += 1
            started = time.monotonic()
            with self.lock:
                phase = self.phase
            connection = None
            try:
                leader = self.cluster.leader()
                if leader is None:
                    raise RuntimeError('NO_LEADER')
                connection = get_auth().connect(**self.cluster.config[leader], identity='direct-client', expected_node=leader)
                key = f'revision-{sequence}'
                value = 'x' * 1024
                response = json.loads(connection.root.set_kv(encode({'key': key, 'field': 'value',
                    'value': value, 'timestamp': time.time_ns() // 1000})))
                if not response.get('success'):
                    raise RuntimeError(response.get('error', 'WRITE_FAILED'))
                deadline = time.monotonic() + 3
                while time.monotonic() < deadline:
                    states = self.cluster.snapshots()
                    if sum(s['commit_index'] >= response['index'] for s in states.values()) >= len(self.cluster.config) // 2 + 1:
                        break
                    if self.stop.wait(.01):
                        return
                else:
                    raise RuntimeError('COMMIT_TIMEOUT')
                read = json.loads(connection.root.read_kv(encode({'key': key, 'field': 'value',
                                                               'timestamp': time.time_ns() // 1000})))
                if not read.get('success') or read.get('value') != value:
                    raise RuntimeError('READ_MISMATCH')
                with self.lock:
                    if self.history_key is None:
                        self.history_key = key
                    self.successes.append({'started': started, 'finished': time.monotonic(), 'leader': leader,
                                           'index': response['index'], 'term': response['term'], 'phase': phase,
                                           'latency_ms': (time.monotonic() - started) * 1000})
            except Exception as exc:
                with self.lock:
                    self.failures.append({'started': started, 'finished': time.monotonic(), 'phase': phase,
                                          'error': str(exc)[:180], 'type': type(exc).__name__})
            finally:
                if connection:
                    connection.close()
            self.stop.wait(.03)

    def set_phase(self, phase):
        with self.lock:
            self.phase = phase

    def count(self):
        with self.lock:
            return len(self.successes)

    def wait_progress(self, count=5, timeout=25):
        target = self.count() + count
        deadline = time.monotonic() + timeout
        while self.count() < target:
            if time.monotonic() > deadline:
                raise TimeoutError(f'No progress in phase {self.phase}: {self.failures[-3:]}')
            time.sleep(.03)

    def close(self):
        self.stop.set()
        self.thread.join(12)
        if self.thread.is_alive():
            raise RuntimeError('Traffic worker failed to stop')

    def validate_history(self):
        from security.auth import get_auth
        from security.wire import encode
        leader = self.cluster.leader()
        if leader is None or self.history_key is None:
            raise RuntimeError('Missing leader or committed history for validation')
        connection = get_auth().connect(**self.cluster.config[leader], identity='direct-client', expected_node=leader)
        try:
            response = json.loads(connection.root.read_kv(encode({'key': self.history_key, 'field': 'value',
                                                                 'timestamp': time.time_ns() // 1000})))
            if not response.get('success') or response.get('value') != 'x' * 1024:
                raise RuntimeError('Previously committed value lost across migration')
            self.history_checks += 1
        finally:
            connection.close()


def counts(states, outcome):
    return sum(row['count'] for state in states.values() for row in state['transport_counts']
               if row['transport_class'] == 'node-peer' and row['outcome'] == outcome)


def recovery(cluster, traffic, timeout=25):
    leader = cluster.leader()
    if leader is None:
        raise RuntimeError('Cannot fail a cluster without a leader')
    failed_term = cluster.snapshots()[leader]['term']
    traffic.set_phase('leader-failure')
    started = time.monotonic()
    cluster.stop(leader)
    stopped = time.monotonic()
    elected = None
    while time.monotonic() - started < timeout:
        states = cluster.snapshots()
        new_leader = any(s['state'] == 'leader' and s['term'] > failed_term for s in states.values())
        if elected is None and new_leader:
            elected = time.monotonic()
        with traffic.lock:
            commits = [s for s in traffic.successes if s['started'] >= started and s['term'] > failed_term]
        if commits:
            states = cluster.snapshots()
            attempt = states[commits[0]['leader']]['election_attempt']
            deadline = time.monotonic() + 5
            while 'finished_ns' not in attempt and time.monotonic() < deadline:
                time.sleep(.02)
                states = cluster.snapshots()
                attempt = states[commits[0]['leader']]['election_attempt']
            duration = None
            if attempt.get('started_ns', 0) >= int(started * 1e9) and 'finished_ns' in attempt:
                duration = (attempt['finished_ns'] - attempt['started_ns']) / 1e6
            return {'failed_leader': leader, 'failed_term': failed_term, 'recovered': True,
                    'termination_ms': (stopped - started) * 1000,
                    'failure_to_leader_ms': (elected - started) * 1000 if elected else None,
                    'failure_to_verified_commit_ms': (commits[0]['finished'] - started) * 1000,
                    'election_execution_ms': duration, 'snapshot': states}
        time.sleep(.02)
    return {'failed_leader': leader, 'failed_term': failed_term, 'recovered': False, 'observation_seconds': timeout,
            'snapshot': cluster.snapshots()}


def rollout(args, directory):
    cluster = ProcessCluster(directory, {'A': 'hybrid-preferred', 'B': 'hybrid-preferred', 'C': 'classical'},
                             'fresh', args.seed + args.trial)
    traffic = None
    try:
        cluster.command('A', 'elect')
        traffic = Traffic(cluster)
        traffic.wait_progress()
        stages = [{'phase': 'mixed-preferred', 'time': time.monotonic(), 'snapshot': cluster.snapshots()}]
        if counts(stages[0]['snapshot'], 'fallback') == 0:
            raise RuntimeError('Mixed preferred phase did not record classical fallback')
        plan = [('C', 'hybrid-preferred'), ('B', 'policy'), ('C', 'policy'), ('A', 'policy')]
        if args.strategy == 'early-strict':
            plan = [('B', 'policy'), ('A', 'policy')]
        for node, profile in plan:
            phase = f'restart-{node}-{profile}'
            traffic.set_phase(phase)
            started = time.monotonic()
            cluster.restart(node, profile)
            traffic.wait_progress()
            traffic.validate_history()
            stages.append({'phase': phase, 'started': started, 'finished': time.monotonic(),
                           'snapshot': cluster.snapshots()})
        failure = recovery(cluster, traffic, timeout=12 if args.strategy == 'early-strict' else 25)
        expected = failure['recovered'] == (args.strategy == 'upgrade-first')
        repaired = None
        if args.strategy == 'early-strict':
            traffic.set_phase('repair-C-strict')
            started = time.monotonic()
            cluster.restart('C', 'policy')
            traffic.wait_progress(timeout=45)
            with traffic.lock:
                commits = [s for s in traffic.successes if s['started'] >= started]
            repaired = {'upgrade_to_verified_commit_ms': (commits[0]['finished'] - started) * 1000,
                        'snapshot': cluster.snapshots()}
        traffic.wait_progress()
        traffic.validate_history()
        traffic.close()
        times = [s['finished'] for s in traffic.successes]
        maximum_gap = max((b-a for a, b in zip(times, times[1:])), default=0) * 1000
        return {'strategy': args.strategy, 'stages': stages, 'failure': failure, 'repair': repaired,
                'successes': traffic.successes, 'failures': traffic.failures, 'maximum_commit_gap_ms': maximum_gap,
                'committed_history_checks': traffic.history_checks,
                'passed': expected and not any(f['error'] == 'READ_MISMATCH' for f in traffic.failures)}
    finally:
        if traffic:
            traffic.close()
        cluster.close()


def peer(args, directory):
    conditions = {'baseline': (0, 0), 'delay': (10, 0), 'stalls': (10, .01)}
    cluster = ProcessCluster(directory, dict.fromkeys('ABC', 'policy'), args.mode,
                             args.seed + args.trial, conditions[args.condition])
    traffic = None
    try:
        cluster.command('A', 'elect')
        traffic = Traffic(cluster)
        traffic.wait_progress()
        # Both future survivors have authenticated the impaired peer link before
        # failure. Fresh mode closes it; pooled mode retains it across the election.
        cluster.command('B', 'warm')
        cluster.command('C', 'warm')
        time.sleep(.06)
        before = cluster.snapshots()
        failure = recovery(cluster, traffic)
        traffic.set_phase('post-recovery')
        traffic.wait_progress(count=10)
        traffic.validate_history()
        traffic.close()
        return {'mode': args.mode, 'condition': args.condition, 'failure': failure,
                'pre_failure_snapshot': before, 'final_snapshot': cluster.snapshots(),
                'successes': traffic.successes, 'failures': traffic.failures,
                'committed_history_checks': traffic.history_checks,
                'simulated_stalls_total': sum(p.stalls for p in cluster.proxies),
                'passed': failure['recovered'] and not any(f['error'] == 'READ_MISMATCH' for f in traffic.failures)}
    finally:
        if traffic:
            traffic.close()
        cluster.close()


def worker(args):
    output = Path(args.fragment).resolve()
    started, cpu = time.monotonic(), time.process_time()
    with tempfile.TemporaryDirectory(prefix='raft-migration-worker-') as directory:
        with open(os.devnull, 'w') as quiet, redirect_stdout(quiet), redirect_stderr(quiet):
            result = rollout(args, Path(directory)) if args.case == 'rollout' else peer(args, Path(directory))
    result.update(case=args.case, trial=args.trial, seed=args.seed)
    usage = resource.getrusage(resource.RUSAGE_CHILDREN)
    result['elapsed_seconds'] = time.monotonic() - started
    result['controller_cpu_seconds'] = time.process_time() - cpu
    result['node_cpu_seconds'] = usage.ru_utime + usage.ru_stime
    output.write_text(json.dumps(result, indent=2) + '\n')
    if not result['passed']:
        raise RuntimeError(f'Unexpected scenario outcome in {output}')


def coordinator(args):
    from tools.bootstrap_auth import bootstrap
    output = Path(args.output).resolve()
    output.mkdir(parents=True, exist_ok=True)
    tasks = [('rollout', strategy, None) for strategy in ('upgrade-first', 'early-strict')]
    tasks += [('peer', mode, condition) for mode in ('fresh', 'pooled') for condition in ('baseline', 'delay', 'stalls')]
    if args.case:
        tasks = [t for t in tasks if t[0] == args.case]
    schedule = []
    rng = random.Random(args.seed)
    with tempfile.TemporaryDirectory(prefix='raft-migration-auth-') as directory:
        config = bootstrap(Path(directory) / 'credentials')
        env = dict(os.environ, RAFT_AUTH_CONFIG=str(config))
        env.pop('RAFT_PQC_EVIDENCE', None)
        for trial in range(1, args.trials + 1):
            order = tasks.copy()
            rng.shuffle(order)
            for case, variant, condition in order:
                label = f'{case}-{variant}' + (f'-{condition}' if condition else '')
                fragment = output / f'{label}-{trial}.json'
                schedule.append({'trial': trial, 'case': label})
                atomic_json(output / 'manifest.json', {'seed': args.seed, 'trials': args.trials,
                                                     'schedule': schedule, 'complete': False})
                print(f'trial {trial}/{args.trials}: {label}', flush=True)
                command = [sys.executable, '-m', 'security.launcher', '--profile',
                           'hybrid-preferred' if case == 'rollout' else 'policy', '-m', 'benchmarks.migration',
                           '--worker', '--case', case, '--trial', str(trial), '--seed', str(args.seed),
                           '--fragment', str(fragment)]
                command += ['--strategy', variant] if case == 'rollout' else ['--mode', variant, '--condition', condition]
                completed = subprocess.run(command, env=env, capture_output=True, text=True, timeout=240)
                if completed.returncode:
                    (output / 'failure.log').write_text(completed.stdout + completed.stderr)
                    raise RuntimeError(f'Scenario failed; inspect {output / "failure.log"}')
    manifest = json.loads((output / 'manifest.json').read_text())
    manifest['complete'] = True
    atomic_json(output / 'manifest.json', manifest)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', default='benchmarks/migration-results')
    parser.add_argument('--trials', type=int, default=5)
    parser.add_argument('--seed', type=int, default=20261105)
    parser.add_argument('--worker', action='store_true')
    parser.add_argument('--case', choices=('rollout', 'peer'))
    parser.add_argument('--trial', type=int, default=1)
    parser.add_argument('--strategy', choices=('upgrade-first', 'early-strict'))
    parser.add_argument('--mode', choices=('fresh', 'pooled'))
    parser.add_argument('--condition', choices=('baseline', 'delay', 'stalls'))
    parser.add_argument('--fragment')
    args = parser.parse_args()
    if args.trials < 1:
        parser.error('trials must be positive')
    worker(args) if args.worker else coordinator(args)


if __name__ == '__main__':
    main()

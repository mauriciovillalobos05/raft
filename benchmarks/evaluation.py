"""Opt-in paired peer recovery and N=5 rollout campaign.

See benchmarks/EVALUATION.md. All output directories must be new.
"""
import argparse
from contextlib import nullcontext, redirect_stderr, redirect_stdout
import hashlib
import json
import os
from pathlib import Path
import random
import shutil
import signal
import subprocess
import sys
import tempfile
import time
import traceback

from benchmarks.evaluation_support import environment, preflight, timer_draw
from benchmarks.migration import ProcessCluster, Traffic
from benchmarks.migration_node import atomic_json

ROOT = Path(__file__).resolve().parents[1]
PREDICTIONS = ROOT / 'benchmarks/migration-results-n5/PREDICTIONS.md'
CONDITIONS = {'baseline': (0, 0), 'delay': (10, 0), 'stalls': (10, .01)}


class EvaluationCluster(ProcessCluster):
    def __init__(self, *args, **kwargs):
        try:
            super().__init__(*args, **kwargs)
        except BaseException:
            self.close()
            raise

    def kill(self, node):
        process = self.processes[node]
        process.kill()
        process.wait(timeout=5)

    def stop(self, node):
        process = self.processes[node]
        if process.poll() is None:
            process.terminate()
            try:
                process.wait(timeout=3)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait(timeout=5)
                # Record fallback without preventing cleanup of other children.
                with (self.directory / 'cleanup.jsonl').open('a') as stream:
                    stream.write(json.dumps({'node': node, 'forced_cleanup': True}) + '\n')

    def close(self):
        errors = []
        for node in list(getattr(self, 'processes', {})):
            try:
                self.stop(node)
            except Exception as exc:
                errors.append(str(exc))
        for reservation in getattr(self, 'reservations', {}).values():
            reservation.close()
        for proxy in getattr(self, 'proxies', []):
            proxy.close()
        for log in getattr(self, 'logs', []):
            log.close()
        if errors:
            raise RuntimeError('; '.join(errors))

    def arm(self):
        for node, process in self.processes.items():
            if process.poll() is None:
                self.command(node, 'arm')


def prediction_commit():
    relative = str(PREDICTIONS.relative_to(ROOT))
    result = subprocess.run(['git', 'show', f'HEAD:{relative}'], cwd=ROOT, capture_output=True)
    if result.returncode or result.stdout != PREDICTIONS.read_bytes():
        raise RuntimeError('Commit benchmarks/migration-results-n5/PREDICTIONS.md before N=5 runs')
    return subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip()


def events(states, kind, since_ns=0, until_ns=None):
    return sorted([dict(event, node=node) for node, state in states.items()
                   for event in state.get('benchmark_events', [])
                   if event['kind'] == kind and event['monotonic_ns'] >= since_ns
                   and (until_ns is None or event['monotonic_ns'] <= until_ns)],
                  key=lambda e: e['monotonic_ns'])


def phase_gap(successes, started, finished):
    """Gap bracketing the intervention; not the largest gap in the whole trial."""
    before = [s['finished'] for s in successes if s['finished'] <= started]
    after = [s['finished'] for s in successes if s['started'] >= started and s['finished'] <= finished]
    return (min(after) - max(before)) * 1000 if before and after else None


def failure_phase(cluster, traffic, victim, phase, window, new_leader_required):
    traffic.set_phase(phase)
    started_ns = time.monotonic_ns()
    started = started_ns / 1e9
    previous_term = cluster.snapshots()[victim]['term']
    cluster.kill(victim)
    killed_ns = time.monotonic_ns()
    deadline = started + window
    commit = None
    while time.monotonic() < deadline:
        with traffic.lock:
            candidates = [s for s in traffic.successes if s['started'] >= started
                          and s['finished'] <= deadline
                          and (not new_leader_required or s['term'] > previous_term)]
        if candidates:
            commit = min(candidates, key=lambda s: s['finished'])
            break
        time.sleep(.005)
    # Include completions timestamped within the window even if the last poll
    # woke just after its boundary.
    if commit is None:
        with traffic.lock:
            candidates = [s for s in traffic.successes if s['started'] >= started
                          and s['finished'] <= deadline
                          and (not new_leader_required or s['term'] > previous_term)]
        if candidates:
            commit = min(candidates, key=lambda s: s['finished'])
    finished = time.monotonic()
    states = cluster.snapshots()
    total = (commit['finished'] - started) * 1000 if commit else window * 1000
    execution = None
    if commit and new_leader_required:
        # RequestVote includes the immediate heartbeat; wait for its return so
        # this measurement is not lost merely because commit beat status polling.
        wait_end = time.monotonic() + 6
        while time.monotonic() < wait_end:
            states = cluster.snapshots()
            executions = [e for e in events(states, 'request_vote_finished', started_ns)
                          if e['node'] == commit['leader'] and e['term'] == commit['term']]
            if executions:
                e = executions[0]
                execution = (e['monotonic_ns'] - e['started_ns']) / 1e6
                break
            time.sleep(.01)
    # Re-read accumulated events after the winning RequestVote completes; a
    # verified commit can precede the next atomic status publication.
    observed_end_ns = round((commit['finished'] if commit else deadline) * 1e9)
    detections = events({n: s for n, s in states.items()
                         if cluster.profiles.get(n) == 'policy'}, 'failure_detected', started_ns, observed_end_ns)
    elections = events(states, 'leader_elected', started_ns, observed_end_ns)
    if commit:
        elections = [e for e in elections if e['node'] == commit['leader'] and e['term'] == commit['term']]
    elected = elections[0]['monotonic_ns'] if elections and new_leader_required else None
    detected = detections[0]['monotonic_ns'] if detections and new_leader_required else None
    with traffic.lock:
        gap = phase_gap(traffic.successes, started, finished)
    result = {'phase': phase, 'victim': victim, 'failure_ns': started_ns, 'killed_ns': killed_ns,
              'failure_detected_ns': detected, 'leader_elected_ns': elected,
              'verified_commit_ns': round(commit['finished'] * 1e9) if commit else None,
              'recovered': commit is not None, 'censored': commit is None,
              'observation_seconds': window, 'failure_to_verified_commit_ms': total,
              'failure_to_leader_ms': (elected - started_ns) / 1e6 if elected else None,
              'detection_ms': (detected - started_ns) / 1e6 if detected else None,
              'election_ms': (elected - detected) / 1e6 if elected and detected else None,
              'commit_after_election_ms': (commit['finished'] * 1e9 - elected) / 1e6 if commit and elected else None,
              'election_execution_ms': execution, 'commit_gap_ms': gap,
              'decomposition_complete': bool(commit and detected and elected) if new_leader_required else None,
              'snapshot': states}
    return result


def stable_window(cluster, seconds):
    start = time.monotonic_ns()
    time.sleep(seconds)
    end = time.monotonic_ns()
    states = cluster.snapshots()
    return {'started_ns': start, 'finished_ns': end,
            'spurious_elections': events(states, 'failure_detected', start, end),
            'snapshot': states}


def run_trial(args, directory):
    nodes = 'ABCDE' if args.case == 'n5' else 'ABC'
    draws = {node: timer_draw(args.seed, args.block, node, args.minimum_ms, args.maximum_ms, term=0) for node in nodes}
    timing = {'draws': draws, 'cadence_ms': args.cadence_ms,
              'minimum_ms': args.minimum_ms, 'maximum_ms': args.maximum_ms,
              'seed': args.seed, 'block': args.block,
              'scheme': 'sha256 seed/block/node/current-term; v2'}
    profiles = dict.fromkeys(nodes, 'policy')
    if args.case == 'n5':
        if args.arm in ('B', 'C'):
            profiles.update(D='classical', E='classical')
        elif args.arm == 'A':
            profiles['E'] = 'classical'
        else:
            profiles = dict.fromkeys(nodes, 'hybrid-preferred')
            profiles['E'] = 'classical'
    cluster = None
    traffic = None
    result = {'case': args.case, 'arm': args.arm, 'mode': args.mode, 'condition': args.condition,
              'block': args.block, 'seed': args.seed, 'timing': timing, 'phases': [],
              'stable_windows': [], 'status': 'running', 'history_checks': 0}
    try:
        cluster = EvaluationCluster(directory, profiles, args.mode, args.seed + args.block,
                                    CONDITIONS[args.condition] if args.case == 'peer' else None, timing=timing)
        cluster.command('A', 'elect')
        cluster.arm()
        traffic = Traffic(cluster)
        traffic.wait_progress(count=2, timeout=args.window)
        traffic.validate_history()
        result['initial_commit'] = True
        if args.case == 'peer':
            cluster.command('B', 'warm')
            cluster.command('C', 'warm')
            result['stable_windows'].append(stable_window(cluster, args.stability_seconds))
            result['pre_failure_snapshot'] = cluster.snapshots()
            # The impaired surviving link must be B-C in every paired cell.
            if cluster.leader() != 'A':
                raise RuntimeError('A lost leadership before intervention; impaired survivor design invalid')
            phase = failure_phase(cluster, traffic, 'A', 'kill-A', args.window, True)
            result['phases'].append(phase)
            if phase['recovered']:
                result['stable_windows'].append(stable_window(cluster, args.stability_seconds))
                traffic.validate_history()
            result['expected_recovery'] = True
            result['observed_recovery'] = phase['recovered']
        else:
            if args.arm == 'D':
                plan = [('E', 'hybrid-preferred')] + [(node, 'policy') for node in 'BCDEA']
                for node, profile in plan:
                    name = f'restart-{node}-{profile}'
                    traffic.set_phase(name)
                    started = time.monotonic()
                    restart_phase = {'phase': name, 'started': started, 'recovered': False,
                                     'censored': True, 'commit_gap_ms': None}
                    result['phases'].append(restart_phase)
                    try:
                        cluster.restart(node, profile)
                        cluster.command(node, 'arm')
                        traffic.wait_progress(count=2, timeout=args.window)
                        traffic.validate_history()
                        finished = time.monotonic()
                        with traffic.lock:
                            gap = phase_gap(traffic.successes, started, finished)
                        restart_phase.update(recovered=True, censored=False, commit_gap_ms=gap)
                    finally:
                        restart_phase.update(finished=time.monotonic(), snapshot=cluster.snapshots())
            for failure_number in range(2 if args.arm == 'D' else 1):
                victim = 'E' if args.arm == 'C' else cluster.leader()
                if victim is None or (args.arm != 'C' and cluster.profiles[victim] != 'policy'):
                    raise RuntimeError('No eligible strict leader for intervention')
                phase = failure_phase(cluster, traffic, victim, f'kill-{failure_number + 1}-{victim}',
                                      args.window, args.arm != 'C')
                result['phases'].append(phase)
                if not phase['recovered']:
                    break
                traffic.validate_history()
            result['expected_recovery'] = args.arm != 'B'
            result['observed_recovery'] = all(p['recovered'] for p in result['phases'])
        result['status'] = 'measured'
        result['matches_prediction'] = result['expected_recovery'] == result['observed_recovery']
    except Exception as exc:
        result['status'] = 'error'
        result['error'] = f'{type(exc).__name__}: {exc}'
        result['traceback'] = traceback.format_exc()
    finally:
        if traffic:
            try:
                traffic.close()
            except Exception as exc:
                result['cleanup_error'] = str(exc)
            result.update(successes=traffic.successes, failures=traffic.failures, history_checks=traffic.history_checks)
        if cluster:
            result['final_snapshot'] = cluster.snapshots()
            result['relay_stalls'] = sum(p.stalls for p in cluster.proxies)
            result['relay_chunks'] = sum(p.chunks for p in cluster.proxies)
            try:
                cluster.close()
            except Exception as exc:
                result['cleanup_error'] = str(exc)
        cleanup_path = directory / 'cleanup.jsonl'
        result['cleanup_escalations'] = [json.loads(line) for line in cleanup_path.read_text().splitlines()] if cleanup_path.exists() else []
        result['spurious_elections'] = sum(len(w['spurious_elections']) for w in result['stable_windows'])
        result['read_mismatches'] = sum(f['error'] == 'READ_MISMATCH' for f in result.get('failures', []))
    return result


def worker(args):
    def interrupted(*_):
        raise RuntimeError('Worker interrupted by controller deadline')
    signal.signal(signal.SIGTERM, interrupted)
    started = time.monotonic()
    output = Path(args.fragment)
    state_context = nullcontext(args.state_directory) if args.state_directory else tempfile.TemporaryDirectory(prefix='raft-evaluation-state-')
    with state_context as temporary:
        directory = Path(temporary)
        with (output.parent / (output.stem + '.worker.log')).open('w') as log, redirect_stdout(log), redirect_stderr(log):
            result = run_trial(args, directory)
        # Preserve diagnostic logs/events/status, never temporary credentials or
        # persistent state. The temporary state tree is removed on every return.
        diagnostic = output.parent / (output.stem + '-diagnostics')
        diagnostic.mkdir()
        for path in directory.rglob('*'):
            if path.is_file() and path.name in ('worker.log', 'events.jsonl', 'status.json', 'cleanup.jsonl'):
                target = diagnostic / path.relative_to(directory)
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(path, target)
        result['elapsed_seconds'] = time.monotonic() - started
        result['environment'] = environment(args.background_note)
        atomic_json(output, result)


def execute_worker(command, env, output, timeout):
    # All node processes inherit this worker's process group. Always reap the
    # worker and kill any surviving descendants, including after timeout/error.
    process = subprocess.Popen(command, env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                               text=True, start_new_session=True)
    timed_out = False
    try:
        try:
            stdout, stderr = process.communicate(timeout=timeout)
        except subprocess.TimeoutExpired:
            timed_out = True
            process.terminate()
            try:
                stdout, stderr = process.communicate(timeout=8)
            except subprocess.TimeoutExpired:
                os.killpg(process.pid, signal.SIGKILL)
                stdout, stderr = process.communicate()
        if timed_out or process.returncode:
            (output.parent / (output.stem + '.controller.log')).write_text(stdout + stderr)
        return {'returncode': process.returncode, 'timed_out': timed_out}
    finally:
        try:
            os.killpg(process.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        process.wait()


def coordinator(args):
    from benchmarks.evaluation_auth import bootstrap_five
    from benchmarks.evaluation_report import generate
    output = Path(args.output).resolve()
    output.mkdir(parents=True, exist_ok=False)
    (output / '.gitignore').write_text('!*.json\n!*.jsonl\n!*.log\n')
    manifest = {'complete': False, 'study': args.study, 'seed': args.seed, 'trials': args.trials,
                'command': [sys.executable, '-m', 'benchmarks.evaluation', *sys.argv[1:]],
                'arguments': vars(args), 'environment': environment(args.background_note),
                'schedule': [], 'blocks': []}
    manifest['git_head'] = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip()
    manifest['source_sha256'] = {str(path.relative_to(ROOT)): hashlib.sha256(path.read_bytes()).hexdigest()
        for folder in ('benchmarks', 'raft', 'security') for path in (ROOT / folder).glob('*.py')}
    atomic_json(output / 'manifest.json', manifest)
    try:
        if args.study in ('n5', 'smoke'):
            manifest['prediction_commit'] = prediction_commit()
        manifest['preflight'] = preflight()
        settings = [(args.minimum_ms, args.maximum_ms, args.cadence_ms)]
        if args.study == 'pilot':
            settings = [(150., 300., 50.), (1000., 2000., 100.)]
        rng = random.Random(args.seed)
        tasks = [('peer', mode, condition, None) for mode in ('fresh', 'pooled') for condition in CONDITIONS]
        if args.study == 'n5':
            tasks = [('n5', 'fresh', 'baseline', arm) for arm in 'ABCD']
        elif args.study == 'smoke':
            tasks = [('peer', 'pooled', 'baseline', None), ('n5', 'fresh', 'baseline', 'C')]
        with tempfile.TemporaryDirectory(prefix='raft-evaluation-auth-') as temporary:
            config = bootstrap_five(Path(temporary) / 'credentials')
            env = dict(os.environ, RAFT_AUTH_CONFIG=str(config))
            env.pop('RAFT_PQC_EVIDENCE', None)
            for block in range(1, args.trials + 1):
                manifest['blocks'].append({'block': block, 'load_average': os.getloadavg()})
                order = [(setting, task) for setting in settings for task in tasks]
                rng.shuffle(order)
                for (minimum, maximum, cadence), (case, mode, condition, arm) in order:
                    label = f'{minimum:g}-{maximum:g}-{case}-{arm or mode}-{condition}-block-{block}'
                    fragment = output / f'{label}.json'
                    window = max(args.window, 3 * maximum / 1000)
                    entry = {'label': label, 'block': block, 'case': case, 'mode': mode,
                             'condition': condition, 'arm': arm, 'minimum_ms': minimum, 'maximum_ms': maximum}
                    manifest['schedule'].append(entry)
                    atomic_json(output / 'manifest.json', manifest)
                    print(label, flush=True)
                    command = [sys.executable, '-m', 'security.launcher', '--profile', 'hybrid-preferred',
                        '-m', 'benchmarks.evaluation', '--worker', '--case', case, '--mode', mode,
                        '--condition', condition, '--seed', str(args.seed), '--block', str(block),
                        '--minimum-ms', str(minimum), '--maximum-ms', str(maximum), '--cadence-ms', str(cadence),
                        '--window', str(window), '--stability-seconds', str(args.stability_seconds),
                        '--fragment', str(fragment), '--background-note', args.background_note]
                    if arm:
                        command += ['--arm', arm]
                    # Controller owns state lifetime, including forced worker termination.
                    with tempfile.TemporaryDirectory(prefix='raft-evaluation-state-') as state_directory:
                        command += ['--state-directory', state_directory]
                        entry['execution'] = execute_worker(command, env, fragment, 35 if args.study == 'smoke' else 240)
                    if not fragment.exists():
                        atomic_json(fragment, dict(entry, status='error', error='Worker produced no trial result'))
                    atomic_json(output / 'manifest.json', manifest)
        manifest['complete'] = True
    except Exception as exc:
        manifest['blocked'] = f'{type(exc).__name__}: {exc}'
        raise
    finally:
        atomic_json(output / 'manifest.json', manifest)
        generate(output)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--study', choices=('peer', 'n5', 'pilot', 'smoke'), default='peer')
    parser.add_argument('--output', default='benchmarks/paired-recovery-new')
    parser.add_argument('--trials', type=int)
    parser.add_argument('--seed', type=int, default=20261110)
    parser.add_argument('--minimum-ms', type=float, default=150.)
    parser.add_argument('--maximum-ms', type=float, default=300.)
    parser.add_argument('--cadence-ms', type=float, default=50.)
    parser.add_argument('--window', type=float, default=12.)
    parser.add_argument('--stability-seconds', type=float, default=10.)
    parser.add_argument('--background-note', default='Uncontrolled background activity; no processes stopped.')
    parser.add_argument('--worker', action='store_true')
    parser.add_argument('--fragment')
    parser.add_argument('--state-directory')
    parser.add_argument('--case', choices=('peer', 'n5'), default='peer')
    parser.add_argument('--block', type=int, default=1)
    parser.add_argument('--mode', choices=('fresh', 'pooled'), default='fresh')
    parser.add_argument('--condition', choices=tuple(CONDITIONS), default='baseline')
    parser.add_argument('--arm', choices=tuple('ABCD'))
    args = parser.parse_args()
    if args.trials is None:
        args.trials = {'peer': 15, 'n5': 10, 'pilot': 3, 'smoke': 1}[args.study]
    if args.study == 'smoke':
        args.window = 6.
        args.stability_seconds = .2
        args.trials = 1
    if (args.trials < 1 or not 0 < args.minimum_ms < args.maximum_ms
            or not 0 < args.cadence_ms <= args.minimum_ms / 3 or args.window <= 0 or args.stability_seconds < 0):
        parser.error('positive settings and minimum < maximum required; cadence must be <= minimum timeout / 3')
    if args.worker and (not args.fragment or (args.case == 'n5' and not args.arm)):
        parser.error('worker requires fragment and N=5 arm')
    worker(args) if args.worker else coordinator(args)


if __name__ == '__main__':
    main()

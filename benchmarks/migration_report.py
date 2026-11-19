"""Summarize migration and automatic-recovery measurements without censoring failures."""
from collections import Counter
import json
from pathlib import Path
import statistics

from benchmarks.revised_statistics import interval
from benchmarks.run import percentile


def estimate_text(values, label):
    estimate = interval(values, label)
    return f"{estimate['mean']:.2f} [{estimate['lower_95']:.2f}, {estimate['upper_95']:.2f}]"


def generate(directory):
    directory = Path(directory)
    results = [json.loads(p.read_text()) for p in directory.glob('*.json') if p.name != 'manifest.json']
    manifest = json.loads((directory / 'manifest.json').read_text())
    assert manifest.get('complete'), 'The process scenario campaign has not completed'
    trials = manifest['trials']
    assert len(results) == trials * 8, len(results)
    assert all(r['passed'] for r in results)
    lines = ['# Staged PQC migration and peer link recovery', '',
        'This evaluation uses three separate Raft node processes and one controller on a single host. '
        'It measures actual authenticated TLS/RPyC calls, persistent state across restarts, native randomized '
        '5–10 second election detection, and a replication driver that waits 100 ms between completed rounds of existing Raft handlers. '
        'The driver replaces the production heartbeat loop for these experiments. Membership stays three '
        'and majority stays two. Each client transaction writes 1 KiB, waits for two live members to report '
        'commit, and verifies a leader read. Recovered service requires a new successful transaction. '
        'The controller routes from atomic status snapshots, so production client leader-discovery delays '
        'are outside this recovery measurement. It pauses 30 ms between attempts. NO_LEADER counts '
        'include iterations that find no leader and issue no RPC.', '',
        f'There are {trials} randomized trial blocks with eight configurations per block. '
        'Unless stated otherwise, intervals are pointwise 95% percentile bootstrap intervals for trial means, '
        'using 10,000 deterministic resamples. Configuration trials are the independent units. '
        'These short scenario runs give exploratory intervals.', '',
        'Reproduce with `raft-venv/bin/python -m benchmarks.migration --trials 5 --seed 20261105`.', '',
        '## Preferred to strict rollout', '',
        'Both strategies begin with A and B hybrid-preferred and C forced to classical-only negotiation. '
        'The classic node uses updated RPC framing and the same runtime with a restricted profile. '
        'The controller remains hybrid-preferred so it can observe the migration, including permitted fallback.', '',
        'The upgrade-first order restarts C into hybrid-preferred, then restarts B, C, and A into strict policy, '
        'waiting for five verified transactions after each step. The early-strict order restarts B and A into '
        'strict policy while C remains classical. Both then terminate the current leader. '
        'The early-strict strategy observes the loss of a compatible majority for twelve seconds and then '
        'upgrades C to strict policy to repair it. Continuous traffic spans the entire sequence.', '',
        '| Strategy | Trials | Recovery after leader stop | Largest commit gap ms with 95% interval | Total sequence seconds with 95% interval |',
        '| --- | ---: | --- | --- | --- |']
    for strategy in ('upgrade-first', 'early-strict'):
        rows = [r for r in results if r.get('strategy') == strategy]
        assert len(rows) == trials
        lines.append(f"| {strategy} | {len(rows)} | {sum(r['failure']['recovered'] for r in rows)}/{len(rows)} | "
                     + estimate_text([r['maximum_commit_gap_ms'] for r in rows], strategy + '-gap') + ' | '
                     + estimate_text([r['elapsed_seconds'] for r in rows], strategy + '-elapsed') + ' |')
    lines += ['', 'A commit gap is the largest interval between successive verified transaction completions '
        'in a trial. It includes detection, election, protocol work, state recovery, and client retry effects. '
        'Upgrade-first preserves a compatible majority while members restart individually. Leader restarts '
        'and leader termination can still interrupt commits during automatic election. '
        'Early-strict recovery failures are right-censored at twelve seconds and are reported as failures, '
        'without substituting twelve seconds for an observed recovery latency.', '',
        '| Strategy | Stage | Transactions across trials | Median of phase p50 ms | Median of phase p95 ms |',
        '| --- | --- | ---: | ---: | ---: |']
    for strategy in ('upgrade-first', 'early-strict'):
        rows = [r for r in results if r.get('strategy') == strategy]
        phases = sorted({s['phase'] for r in rows for s in r['successes']})
        for phase in phases:
            samples = [[s['latency_ms'] for s in r['successes'] if s['phase'] == phase] for r in rows]
            samples = [s for s in samples if s]
            lines.append(f'| {strategy} | {phase} | {sum(map(len, samples))} | '
                         f"{statistics.median(percentile(s, .5) for s in samples):.2f} | "
                         f"{statistics.median(percentile(s, .95) for s in samples):.2f} |")
    lines += ['', 'Phase samples are short and include operations begun during transitions. Phase percentiles '
        'describe observed requests and are not steady-state capacity estimates. Raw snapshots preserve '
        'fallback and rejection counters separately for each process lifetime. Counters reset when a member '
        'restarts, so snapshots cannot be subtracted blindly across restarts.', '',
        '## Impairing the surviving peer link', '',
        'B–C is the single logical peer link under test, with a relay in each direction. '
        'A initially leads, so the impaired pair are initially followers. After A stops, B and C must use '
        'that link to elect and replicate as the surviving leader/follower pair. '
        'Before failure, each survivor opens an authenticated connection to the other. '
        'Fresh mode closes it and opens a new connection per peer RPC. '
        'Pooled mode retains it through a benchmark-only serialized lease adapter around AuthConfig.connect. '
        'The adapter keeps the existing identity, TLS, evidence and authorization checks.', '',
        'Conditions are an undelayed relay, 10 ms per forwarded chunk in both directions, and the same delay '
        'with a seeded 1% probability of a 200 ms recovery stall per up-to-1,460-byte chunk. '
        'Only B–C is impaired. Client links remain direct. The relay forwards opaque TLS bytes and does not '
        'drop IP packets or model TCP congestion. Delay depends on chunk boundaries and scheduling.', '',
        '| Condition | Peer mode | Recovered | Failure to leader ms with 95% interval | Failure to verified commit ms with 95% interval | Winning election execution ms with 95% interval |',
        '| --- | --- | --- | --- | --- | --- |']
    for condition in ('baseline', 'delay', 'stalls'):
        for mode in ('fresh', 'pooled'):
            rows = [r for r in results if r.get('condition') == condition and r.get('mode') == mode]
            assert len(rows) == trials
            successful = [r for r in rows if r['failure']['recovered']]
            cells = []
            for metric in ('failure_to_leader_ms', 'failure_to_verified_commit_ms', 'election_execution_ms'):
                values = [r['failure'][metric] for r in successful if r['failure'][metric] is not None]
                cells.append(estimate_text(values, f'{condition}-{mode}-{metric}') if len(values) >= 2 else 'Insufficient observations')
            lines.append(f"| {condition} | {mode} | {len(successful)}/{len(rows)} | " + ' | '.join(cells) + ' |')
    lines += ['', 'Failure timing starts when the controller requests SIGTERM for the leader. '
        'Termination duration is retained in raw results. Failure-to-leader ends at the first controller '
        'observation of a new leader. Failure-to-verified-commit includes the first post-failure transaction '
        'that satisfies commit and read verification. Winning-election execution is measured inside '
        'the elected node from the native RequestVote invocation through its return, including the immediate leadership heartbeat. This component '
        'excludes failure detection. These intervals measure different parts of recovery.', '',
        '## Paired pooled minus fresh differences', '',
        'The following intervals resample paired successful trial blocks. Pooled connections are '
        'prewarmed before failure, as stated above. Negative values indicate a shorter measured '
        'interval for that pooled configuration.', '',
        '| Condition | Metric | Pairs | Mean difference ms with 95% interval |',
        '| --- | --- | ---: | --- |']
    for condition in ('baseline', 'delay', 'stalls'):
        pairs = {(r['mode'], r['trial']): r for r in results if r.get('condition') == condition}
        for metric in ('failure_to_verified_commit_ms', 'election_execution_ms'):
            differences = [pairs['pooled', t]['failure'][metric] - pairs['fresh', t]['failure'][metric]
                           for t in range(1, trials + 1)
                           if all(pairs[m, t]['failure'].get(metric) is not None for m in ('fresh', 'pooled'))]
            text = estimate_text(differences, f'paired-{condition}-{metric}') if len(differences) >= 2 else 'Insufficient observations'
            lines.append(f'| {condition} | {metric} | {len(differences)} | {text} |')
    lines += ['',
        '| Condition | Mode | B–C dialed connections before failure mean | B–C dialed connections at end mean | Simulated stalls total |',
        '| --- | --- | ---: | ---: | ---: |']
    for condition in ('baseline', 'delay', 'stalls'):
        for mode in ('fresh', 'pooled'):
            rows = [r for r in results if r.get('condition') == condition and r.get('mode') == mode]
            def handshakes(snapshot):
                return sum(snapshot.get(n, {}).get('peer_connections', {}).get('dialed:' + p, 0)
                           for n, p in [('B', 'C'), ('C', 'B')])
            lines.append(f"| {condition} | {mode} | "
                         f"{statistics.mean(handshakes(r['pre_failure_snapshot']) for r in rows):.1f} | "
                         f"{statistics.mean(handshakes(r['final_snapshot']) for r in rows):.1f} | "
                         f"{sum(r['simulated_stalls_total'] for r in rows)} |")
    failures = Counter(f['error'] for r in results for f in r['failures'])
    successes = sum(len(r['successes']) for r in results)
    lines += ['', '## Observed traffic and limits', '',
        f'{successes:,} verified transactions completed. Attempt failures during restarts, elections, '
        'and the intentional incompatible-majority window are retained below. They are not discarded '
        'from the availability record.', '', '| Failure reason | Attempts |', '| --- | ---: |']
    for error, number in failures.most_common():
        lines.append(f"| {error.replace('|', '/').replace(chr(10), ' ')} | {number} |")
    lines += ['', f"All {len(results)} expected scenario outcomes matched, with zero read mismatches and "
        f"{sum(r['committed_history_checks'] for r in results)} checks of a previously committed value. "
        'A failure to recover within the observation bound remains a censored failure. '
        'Single-host scheduling, shared storage, fixed workload size, the relay model, and the 100 ms driver '
        'limit generalization. Graceful process termination models loss of a peer without testing abrupt '
        'power-loss persistence. The policy rollout is an orchestrated process restart sequence. '
        'Replicated policy activation remains future work. Pooling is a benchmark variant, while fresh '
        'peer connections remain the application default.', '',
        '## Enterprise implications supported by these experiments', '',
        '- Upgrade negotiation capability before enforcing strict policy, and verify that the intended '
        'survivors can still communicate after the next planned restart or failure.',
        '- Include leader-election and verified-commit gaps in the migration budget. A compatible quorum '
        'can remain provisioned while automatic elections temporarily interrupt service.',
        '- Measure peer connection reuse and election RPC execution separately from failure detection. '
        'Long election timers can dominate total recovery and obscure transport setup differences.',
        '- Confidence intervals describe run-to-run variation in this setup. They do not establish '
        'equivalence or replace validation of another deployment workload.', '']
    (directory / 'REPORT.md').write_text('\n'.join(lines))
    return results


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory')
    generate(parser.parse_args().directory)

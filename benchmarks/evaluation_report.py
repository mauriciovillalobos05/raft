"""Raw CSV and table-ready reports; includes failures and incomplete campaigns."""
import csv
import json
from pathlib import Path
from benchmarks.evaluation_support import paired_intervals

METRICS = ('failure_to_verified_commit_ms', 'failure_to_leader_ms', 'detection_ms',
           'election_ms', 'commit_after_election_ms', 'election_execution_ms', 'commit_gap_ms')


def csv_file(path, rows):
    columns = list(dict.fromkeys(key for row in rows for key in row))
    with path.open('w', newline='') as stream:
        if not columns:
            stream.write('status\n')
            return
        writer = csv.DictWriter(stream, fieldnames=columns)
        writer.writeheader()
        writer.writerows(rows)


def generate(directory):
    directory = Path(directory)
    manifest = json.loads((directory / 'manifest.json').read_text())
    trials, rows, traffic_rows, event_rows = [], [], [], []
    for entry in manifest['schedule']:
        path = directory / (entry['label'] + '.json')
        if not path.exists():
            trial = dict(entry, status='missing', error='No trial artifact')
        else:
            trial = json.loads(path.read_text())
        trials.append(trial)
        base = {k: trial.get(k, entry.get(k)) for k in ('block', 'case', 'mode', 'condition', 'arm', 'status')}
        base.update(label=entry['label'], minimum_ms=entry['minimum_ms'], maximum_ms=entry['maximum_ms'],
                    error=trial.get('error'), spurious_elections=trial.get('spurious_elections'),
                    history_checks=trial.get('history_checks'), read_mismatches=trial.get('read_mismatches'))
        base.update({f'timeout_{node}_ms': value for node, value in trial.get('timing', {}).get('draws', {}).items()})
        for phase in trial.get('phases', []) or [{}]:
            rows.append(dict(base, **{k: v for k, v in phase.items() if k != 'snapshot'}))
        for outcome in ('successes', 'failures'):
            for transaction in trial.get(outcome, []):
                traffic_rows.append(dict(base, outcome=outcome, **transaction))
        # Snapshots repeat cumulative events; deduplicate them, including killed
        # nodes captured in earlier snapshots and each process generation.
        snapshots = [trial.get('pre_failure_snapshot', {}), trial.get('final_snapshot', {})]
        snapshots += [p.get('snapshot', {}) for p in trial.get('phases', [])]
        snapshots += [w.get('snapshot', {}) for w in trial.get('stable_windows', [])]
        seen = set()
        for snapshot in snapshots:
            for node, state in snapshot.items():
                for event in state.get('benchmark_events', []):
                    key = (node, event['kind'], event['monotonic_ns'])
                    if key not in seen:
                        event_rows.append({**base, 'node': node, **event})
                        seen.add(key)
    csv_file(directory / 'trials.csv', rows)
    csv_file(directory / 'traffic.csv', traffic_rows)
    csv_file(directory / 'events.csv', event_rows)
    lines = ['# Evaluation report', '', f"Study: {manifest['study']}. Seed: {manifest['seed']}.",
             f"Complete schedule: {manifest['complete']}. Planned blocks: {manifest['trials']}.", '',
             'All values below are unrounded Python numeric representations. Infrastructure errors are not recovery failures.', '']
    if manifest.get('blocked'):
        lines += [f"**Blocked:** {manifest['blocked']}", '']
    lines += ['| Setting ms | Case | Arm/mode | Condition | Measured | Recovered | Censored | Errors | Spurious elections in observed stable windows |',
              '| --- | --- | --- | --- | ---: | --- | ---: | ---: | ---: |']
    groups = {}
    for trial, entry in zip(trials, manifest['schedule']):
        key = (entry['minimum_ms'], entry['maximum_ms'], entry['case'], entry['arm'] or entry['mode'], entry['condition'])
        groups.setdefault(key, []).append(trial)
    for key, group in sorted(groups.items()):
        measured = [r for r in group if r.get('status') == 'measured']
        recovered = sum(r.get('observed_recovery', False) for r in measured)
        censored = sum(any(p.get('censored', False) for p in r.get('phases', [])) for r in group)
        lines.append('| ' + ' | '.join(map(str, (f'{key[0]}–{key[1]}', *key[2:], len(measured),
            f'{recovered}/{len(group)}', censored, len(group) - len(measured),
            sum(r.get('spurious_elections', 0) for r in group)))) + ' |')
    lines += ['', '## Paired pooled minus fresh differences', '',
        'Pairs match block, timeout setting and condition. Censored total recovery values use the observation deadline; '
        'their differences describe deadline-capped outcomes, not uncensored recovery means. '
        'Detection/election/RPC component intervals use available paired observations, with counts disclosed. '
        'Missing/error trials are retained in CSV and prevent a complete primary analysis. Bootstrap uses 10,000 '
        'resamples with the campaign seed. Intervals are pointwise, not multiplicity-adjusted.', '',
        '| Setting ms | Condition | Metric | Pairs | Censored pairs | Mean | Student t 95% | Percentile bootstrap 95% |',
        '| --- | --- | --- | ---: | ---: | ---: | --- | --- |']
    estimates = []
    paired_rows = []
    for minimum, maximum, condition in sorted({(e['minimum_ms'], e['maximum_ms'], e['condition']) for e in manifest['schedule'] if e['case'] == 'peer'}):
        cells = {(e['block'], e['mode']): t for t, e in zip(trials, manifest['schedule'])
                 if e['case'] == 'peer' and e['minimum_ms'] == minimum and e['maximum_ms'] == maximum and e['condition'] == condition}
        for metric in METRICS:
            differences, censored_pairs = [], 0
            for block in range(1, manifest['trials'] + 1):
                pair = [cells.get((block, mode), {}) for mode in ('fresh', 'pooled')]
                phases = [t.get('phases', [{}])[0] if t.get('phases') else {} for t in pair]
                valid = all(t.get('status') == 'measured' and p.get(metric) is not None for t, p in zip(pair, phases))
                difference = phases[1][metric] - phases[0][metric] if valid else None
                censored = any(p.get('censored', False) for p in phases)
                paired_rows.append({'minimum_ms': minimum, 'maximum_ms': maximum, 'condition': condition,
                    'block': block, 'metric': metric, 'fresh': phases[0].get(metric), 'pooled': phases[1].get(metric),
                    'pooled_minus_fresh': difference, 'censored': censored, 'usable_pair': valid})
                if valid:
                    differences.append(difference)
                    censored_pairs += int(censored)
            estimate = paired_intervals(differences, manifest['seed'])
            estimates.append(dict(estimate, minimum_ms=minimum, maximum_ms=maximum, condition=condition,
                                  metric=metric, censored_pairs=censored_pairs))
            lines.append(f"| {minimum}–{maximum} | {condition} | {metric} | {estimate['n']} | {censored_pairs} | "
                         f"{estimate['mean']} | {estimate['t_95']} | {estimate['bootstrap_95']} |")
    csv_file(directory / 'paired.csv', paired_rows)
    (directory / 'estimates.json').write_text(json.dumps(estimates, indent=2) + '\n')
    if manifest['study'] == 'pilot':
        lines += ['', '## Pilot eligibility', '',
                  'Zero observed spurious elections in a short pilot is not proof of long-term stability. '
                  'Require every scheduled cell to finish with recovery, both stable windows, history checks, '
                  'no read mismatch and zero timer firings in those windows. Both settings are always retained.', '']
        eligible = []
        for minimum, maximum in sorted({(k[0], k[1]) for k in groups}):
            sample = [t for t, e in zip(trials, manifest['schedule']) if e['minimum_ms'] == minimum and e['maximum_ms'] == maximum]
            good = (len(sample) == manifest['trials'] * 6 and all(t.get('status') == 'measured'
                    and t.get('observed_recovery') and len(t.get('stable_windows', [])) == 2
                    and t.get('spurious_elections') == 0 and t.get('read_mismatches') == 0
                    and t.get('history_checks', 0) >= 2 and not t.get('cleanup_error') and not t.get('cleanup_escalations') for t in sample))
            lines.append(f'- {minimum}–{maximum} ms: eligible={good}; cells={len(sample)}.')
            if good:
                eligible.append([minimum, maximum])
        lines += ['', f'Smallest tested eligible range: {eligible[0] if eligible else "none; no setting selected"}.']
    lines += ['', '## N=5 observed versus predicted', '',
              '| Arm | Predicted recovery | Recovered / attempted | Measured | Disagreements |',
              '| --- | --- | --- | ---: | ---: |']
    for arm in 'ABCD':
        group = [t for t in trials if t.get('case') == 'n5' and t.get('arm') == arm]
        if not group:
            continue
        measured = [t for t in group if t.get('status') == 'measured']
        lines.append(f"| {arm} | {arm != 'B'} | {sum(t.get('observed_recovery', False) for t in measured)}/{len(group)} | "
                     f"{len(measured)} | {sum(not t.get('matches_prediction', False) for t in measured)} |")
    lines += ['', 'Arm B has no reported mean gap or interval. Phase-level gaps for other arms are in trials.csv; '
              'each gap brackets its named intervention, from the preceding verified completion to the first '
              'verified transaction begun after that intervention. A missing completion gives a null gap.', '',
              '## Anomalies requiring review', '']
    anomalies = []
    for trial, entry in zip(trials, manifest['schedule']):
        if (trial.get('status') != 'measured' or trial.get('matches_prediction') is False
                or trial.get('spurious_elections', 0) or trial.get('read_mismatches', 0) or trial.get('cleanup_error') or trial.get('cleanup_escalations')):
            anomalies.append(entry['label'])
            lines.append(f"- {entry['label']}: status={trial.get('status')}; error={trial.get('error')}; "
                         f"matches_prediction={trial.get('matches_prediction')}; spurious={trial.get('spurious_elections')}; "
                         f"cleanup_error={trial.get('cleanup_error')}; cleanup_escalations={trial.get('cleanup_escalations', [])}. Inspect raw snapshots, events and diagnostic logs.")
    if not anomalies:
        lines.append('No anomalies recorded' if trials else 'No trials executed; no empirical conclusion is available.')
    lines += ['', 'Limitations: single host; uncontrolled background load; thermal throttling unmeasured; '
              'opaque chunk-delay/stall relay, not packet loss; deterministic benchmark timers (see each trial timing scheme and timer events); '
              'equal draws do not eliminate differences in last-heartbeat phase or host scheduling; '
              'configured cadence is a wait after each completed replication round, not a guaranteed heartbeat interval; '
              'SIGKILL failures test process loss, not power-loss durability; controller routes using local snapshots; '
              'no automatic retries/replacement trials. Read mismatches and failed history checks invalidate safety claims.', '']
    report = '\n'.join(lines)
    (directory / 'REPORT.md').write_text(report)
    (directory / 'RESULTS_SUMMARY.md').write_text('# Results summary\n\nExact invocation:\n\n```json\n' +
        json.dumps(manifest['command'], indent=2) + '\n```\n\nEnvironment:\n\n```json\n' +
        json.dumps(manifest['environment'], indent=2) + '\n```\n\n' + report)
    return estimates


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory')
    generate(parser.parse_args().directory)

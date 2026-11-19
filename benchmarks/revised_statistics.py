"""Trial-level percentile bootstrap intervals for the randomized baseline."""
import argparse
import hashlib
import json
from pathlib import Path
import random
import statistics
from benchmarks.run import percentile


def interval(values, label, draws=10000):
    values = list(values)
    if len(values) < 2:
        raise ValueError('At least two independent trials are required')
    seed = int.from_bytes(hashlib.sha256(label.encode()).digest()[:8], 'big')
    rng = random.Random(seed)
    means = [statistics.mean(rng.choices(values, k=len(values))) for _ in range(draws)]
    return {'mean': statistics.mean(values), 'lower_95': percentile(means, .025),
            'upper_95': percentile(means, .975), 'trials': len(values)}


def analyze(directory):
    directory = Path(directory)
    experiments = [json.loads(p.read_text()) for profile in ('classical', 'hybrid-preferred', 'policy')
                   for p in sorted(directory.glob(f'{profile}-*.json'))]
    manifest = json.loads((directory / 'manifest.json').read_text())
    assert manifest.get('complete'), 'The randomized baseline has not completed'
    expected = manifest['trials_per_profile']
    assert len(experiments) == expected * 3
    lines = ['# Randomized baseline confidence intervals', '',
        f'{expected} trials per profile. Independent resampling units are configuration trials. '
        'Intervals are deterministic 95% percentile bootstrap intervals for the mean of trial-level metrics, '
        'using 10,000 resamples. Latency rows average within-trial percentiles. They are not percentiles of '
        'pooled latency samples. Pairwise differences match profiles by trial block. These intervals quantify '
        'run variation on this host and do not remove model, workload or platform limitations.', '',
        '| Profile | Concurrency | Metric | Mean | 95% interval |',
        '| --- | ---: | --- | ---: | --- |']
    estimates = []
    for profile in ('classical', 'hybrid-preferred', 'policy'):
        trials = [e for e in experiments if e['profile'] == profile]
        assert len(trials) == expected and len({e['trial'] for e in trials}) == expected
        assert all(not w['errors'] for e in trials for w in e['workloads'])
        for concurrency in (1, 8):
            workloads = [w for e in trials for w in e['workloads'] if w['concurrency'] == concurrency]
            assert len(workloads) == expected
            for metric in ('kv_operations_per_second', 'p50_ms', 'p95_ms', 'p99_ms'):
                estimate = interval([w[metric] for w in workloads], f'{profile}-{concurrency}-{metric}')
                estimates.append(dict(estimate, profile=profile, concurrency=concurrency, metric=metric))
                lines.append(f"| {profile} | {concurrency} | {metric} | {estimate['mean']:.3f} | "
                             f"[{estimate['lower_95']:.3f}, {estimate['upper_95']:.3f}] |")
        medians = [statistics.median(h['tls_handshake_ms'] for h in e['handshakes']) for e in trials]
        estimate = interval(medians, f'{profile}-tls')
        estimates.append(dict(estimate, profile=profile, metric='trial_tls_median_ms'))
        lines.append(f"| {profile} | — | trial TLS median ms | {estimate['mean']:.3f} | "
                     f"[{estimate['lower_95']:.3f}, {estimate['upper_95']:.3f}] |")
    lines += ['', '## Paired policy minus classical differences', '',
              '| Concurrency | Metric | Mean difference | 95% interval |', '| ---: | --- | ---: | --- |']
    for concurrency in (1, 8):
        for metric in ('kv_operations_per_second', 'p50_ms', 'p95_ms', 'p99_ms'):
            values = {}
            for e in experiments:
                if e['profile'] in ('policy', 'classical'):
                    values[e['profile'], e['trial']] = next(w[metric] for w in e['workloads']
                                                           if w['concurrency'] == concurrency)
            differences = [values['policy', t] - values['classical', t] for t in range(1, expected + 1)]
            estimate = interval(differences, f'paired-{concurrency}-{metric}')
            estimates.append(dict(estimate, comparison='policy-minus-classical', concurrency=concurrency, metric=metric))
            lines.append(f"| {concurrency} | {metric} | {estimate['mean']:.3f} | "
                         f"[{estimate['lower_95']:.3f}, {estimate['upper_95']:.3f}] |")
    total = sum(w['completed_transactions'] for e in experiments for w in e['workloads'])
    lines += ['', f'{total:,} transactions and {total * 2:,} KV operations completed without workload errors.', '']
    (directory / 'confidence-intervals.json').write_text(json.dumps(estimates, indent=2) + '\n')
    (directory / 'CONFIDENCE_INTERVALS.md').write_text('\n'.join(lines))
    report = directory / 'REPORT.md'
    reference = '\nTrial-level uncertainty estimates are in [Confidence intervals](CONFIDENCE_INTERVALS.md).\n'
    if report.exists() and reference not in report.read_text():
        report.write_text(report.read_text() + reference)
    return estimates


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory')
    analyze(parser.parse_args().directory)

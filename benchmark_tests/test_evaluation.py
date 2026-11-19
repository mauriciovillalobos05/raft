"""Focused regression tests: timer coupling, censoring, statistics and reports."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from benchmarks.evaluation_support import timer_draw, paired_intervals, t_critical
from benchmarks.evaluation import failure_phase, phase_gap, prediction_commit
from benchmarks.evaluation_report import generate


class TimingTests(unittest.TestCase):
    def test_shared_block_identical_across_modes_conditions_restarts(self):
        baseline = {n: timer_draw(20261110, 1, n, 150, 300) for n in 'ABCDE'}
        for _mode in ('fresh', 'pooled'):
            for _condition in ('baseline', 'delay', 'stalls'):
                for _restart in range(3):
                    self.assertEqual(baseline, {n: timer_draw(20261110, 1, n, 150, 300) for n in 'ABCDE'})
        self.assertNotEqual(baseline, {n: timer_draw(20261110, 2, n, 150, 300) for n in 'ABCDE'})
        self.assertEqual(len(set(baseline.values())), 5)
        self.assertTrue(all(150 <= v <= 300 for v in baseline.values()))

    def test_no_python_hash_dependence(self):
        self.assertEqual(timer_draw(1, 2, 'A', 150, 300), 244.7949023833536)

    def test_t_reference_quantiles(self):
        for df, critical in ((1, 12.7062047364), (9, 2.2621571629), (14, 2.1447866879), (19, 2.0930240544)):
            self.assertAlmostEqual(t_critical(df), critical, places=7)

    def test_bootstrap_reproducible_and_constant(self):
        result = paired_intervals([3.] * 15, 77)
        self.assertEqual(result['t_95'], [3., 3.])
        self.assertEqual(result['bootstrap_95'], [3., 3.])
        self.assertEqual(result['bootstrap_resamples'], 10000)
        self.assertEqual(result, paired_intervals([3.] * 15, 77))

    def test_gap_brackets_phase_not_whole_trial(self):
        successes = [{'started': t - .1, 'finished': t} for t in (1., 10., 10.5, 11.)]
        self.assertEqual(phase_gap(successes, 10.1, 11.), 500.)
        self.assertIsNone(phase_gap(successes, 12., 13.))

    def test_prediction_requires_committed_bytes(self):
        with patch('benchmarks.evaluation.subprocess.run') as run:
            run.return_value.returncode = 1
            with self.assertRaisesRegex(RuntimeError, 'Commit'):
                prediction_commit()

    def test_censored_value_retained(self):
        import threading
        class Cluster:
            profiles = {'A': 'policy'}
            def snapshots(self):
                return {'A': {'term': 1}}
            def kill(self, node):
                pass
        class Traffic:
            lock = threading.Lock()
            successes = []
            def set_phase(self, phase):
                pass
        with patch('benchmarks.evaluation.time.monotonic_ns', return_value=0), \
             patch('benchmarks.evaluation.time.monotonic', return_value=2.):
            result = failure_phase(Cluster(), Traffic(), 'A', 'kill-A', 1., True)
        self.assertTrue(result['censored'])
        self.assertFalse(result['recovered'])
        self.assertEqual(result['failure_to_verified_commit_ms'], 1000.)
        self.assertIsNone(result['detection_ms'])
        self.assertIsNone(result['commit_gap_ms'])

    def test_detection_election_commit_sum_and_rpc_duration(self):
        import threading
        class Cluster:
            profiles = {'A': 'policy', 'B': 'policy'}
            def kill(self, node):
                pass
            def snapshots(self):
                return {'A': {'term': 1}, 'B': {'term': 2, 'benchmark_events': [
                    {'kind': 'failure_detected', 'monotonic_ns': 1100000000},
                    {'kind': 'leader_elected', 'monotonic_ns': 1200000000, 'term': 2, 'node': 'B'},
                    {'kind': 'request_vote_finished', 'monotonic_ns': 1250000000,
                     'started_ns': 1100000000, 'term': 2}]}}
        class Traffic:
            lock = threading.Lock()
            successes = [{'started': .8, 'finished': .9, 'term': 1, 'leader': 'A'},
                         {'started': 1.2, 'finished': 1.3, 'term': 2, 'leader': 'B'}]
            def set_phase(self, phase):
                pass
        with patch('benchmarks.evaluation.time.monotonic_ns', return_value=1000000000), \
             patch('benchmarks.evaluation.time.monotonic', return_value=1.4):
            result = failure_phase(Cluster(), Traffic(), 'A', 'kill-A', 2., True)
        self.assertFalse(result['censored'])
        self.assertEqual(result['failure_detected_ns'], 1100000000)
        self.assertEqual(result['election_execution_ms'], 150.)
        self.assertAlmostEqual(sum(result[key] for key in
            ('detection_ms', 'election_ms', 'commit_after_election_ms')),
            result['failure_to_verified_commit_ms'])

    def test_report_keeps_censored_pairs_and_errors(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            schedule = []
            for block in (1, 2):
                for mode in ('fresh', 'pooled'):
                    label = f'{block}-{mode}'
                    schedule.append(dict(label=label, block=block, case='peer', arm=None, mode=mode,
                                         condition='delay', minimum_ms=150, maximum_ms=300))
                    data = dict(case='peer', mode=mode, block=block, condition='delay', status='measured',
                                final_snapshot={'B': {'benchmark_events': [{'kind': 'leader_elected', 'node': 'B', 'monotonic_ns': 2}]}},
                                phases=[dict(failure_to_verified_commit_ms=1000 if mode == 'fresh' else 500,
                                             censored=mode == 'fresh')])
                    (directory / f'{label}.json').write_text(json.dumps(data))
            manifest = dict(schedule=schedule, seed=7, trials=2, study='peer', complete=True,
                            command=['synthetic-test'], environment={})
            (directory / 'manifest.json').write_text(json.dumps(manifest))
            estimates = generate(directory)
            result = next(e for e in estimates if e['metric'] == 'failure_to_verified_commit_ms')
            self.assertEqual(result['n'], 2)
            self.assertEqual(result['censored_pairs'], 2)
            self.assertEqual(result['mean'], -500.)
            self.assertIn('True', (directory / 'paired.csv').read_text())
            (directory / '2-fresh.json').write_text(json.dumps(dict(status='error', error='setup failure')))
            result = next(e for e in generate(directory) if e['metric'] == 'failure_to_verified_commit_ms')
            self.assertEqual(result['n'], 1)
            self.assertIn('setup failure', (directory / 'trials.csv').read_text())


if __name__ == '__main__':
    unittest.main()

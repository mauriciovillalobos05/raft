# Evaluation implementation and blocked-run summary

Date: 2026-11-10. Current branch: `hybrid-testing`. **The campaigns are not
completed. No Raft trial was executed, no timeout setting was selected, and no
performance or recovery result is claimed.** Production defaults, manuscript and
pre-existing result directories were not edited.

## Delivered code

See [benchmark instructions](benchmarks/EVALUATION.md) and
[runner](benchmarks/evaluation.py). Implemented benchmark-only timing flags,
SHA-256 block/node draws reused across conditions/modes/restarts, detector and
winning-election events, deadline censoring, per-phase gaps, N=5 credentials and
quorum checks, randomized schedules, environment metadata, cleanup, raw CSV and
paired t/10,000-resample percentile-bootstrap reporting. Reports expose missing
and errored trials. Default primary counts are 15 peer blocks and 10 N=5 blocks.

[PREDICTIONS.md](benchmarks/migration-results-n5/PREDICTIONS.md) exists, but **is
not committed**. `git add benchmarks/migration-results-n5/PREDICTIONS.md` failed:

```text
fatal: Unable to create '/Users/mauriciovillalobos/Research/quantum/raft/.git/index.lock': Operation not permitted
```

The runner requires identical committed prediction bytes before any N=5 run.
No commit was attempted after staging failed. No unrelated changes were staged.

## Exact attempted commands and outcomes

All commands ran with repository cwd and seed **20261110**:

```sh
raft-venv/bin/python -m benchmarks.evaluation --study pilot --output benchmarks/evaluation-blocked-pilot-20261110 --trials 3 --seed 20261110
raft-venv/bin/python -m benchmarks.evaluation --study n5 --output benchmarks/evaluation-blocked-n5-20261110 --trials 10 --seed 20261110
raft-venv/bin/python -m benchmarks.evaluation --study peer --output benchmarks/evaluation-blocked-peer-20261110 --trials 15 --seed 20261110 --minimum-ms 150 --maximum-ms 300 --cadence-ms 50
```

Pilot and peer commands exited at seven-listener preflight on the **first**
loopback bind with `PermissionError: [Errno 1] Operation not permitted`. N=5 exited
before preflight with `RuntimeError: Commit benchmarks/migration-results-n5/PREDICTIONS.md before N=5 runs`.
The `evaluation-blocked-*` directories contain incomplete manifests, metadata,
empty CSV exports and explicit blocked reports, not experimental observations.
No trial processes or temporary credentials were created by these attempts.

| Campaign | Requested blocks | Executed trials | Result |
| --- | ---: | ---: | --- |
| Pilot | 3 | 0 | Loopback forbidden; neither timing setting evaluated |
| Peer | 15 | 0 | Loopback forbidden |
| N=5 | 10 per arm | 0 | Predictions cannot be committed in this session |

| N=5 arm | Prediction | Observation |
| --- | --- | --- |
| A: M=4, kill strict leader | Recovers; 3 compatible survivors | Not measured |
| B: M=3, kill strict leader | Does not recover; 2 compatible survivors | Not measured |
| C: M=3, kill classical node | Continues committing; 3 compatible survivors | Not measured |
| D: upgrade-first, kill two leaders sequentially | Recovers after both; 3 final compatible survivors | Not measured |

There is no recovered k/n, gap mean, interval, spurious-election count, or pilot
stability evidence. Zero executed trials must not be presented as zero failures.
150–300 ms / 50 ms and 1000–2000 ms / 100 ms are **candidate** settings only.
The primary peer command above tested preflight, not the candidate's suitability.

## Environment actually observed

The pilot's recorded environment:

- Python: `3.14.4 (main, Apr 7 2026, 13:13:20) [Clang 21.0.0 (clang-2100.0.123.102)]`.
- OpenSSL: `OpenSSL 3.6.3 9 Jun 2026`.
- OS: macOS `26.6.2`, build `25G83`, architecture `arm64`.
- Logical cores: `8`.
- File-descriptor soft limit: `1048575`; hard limit: `9223372036854775807`.
- Load averages at pilot coordinator start: `[2.81982421875, 2.5078125, 2.72314453125]`.
- CPU chip, physical cores and RAM: unavailable; the `sysctl` probes were denied.
- Power probe output, verbatim:

```text
Now drawing from 'AC Power'
 -InternalBattery-0 (id=35389539)	69%; discharging; 6:28 remaining present: true
```

The AC source and discharging battery indications are both preserved; no clean
steady plugged-in power condition is inferred. Each attempt's manifest preserves
its own unrounded metadata and probe errors. Background activity was uncontrolled;
thermal throttling was not measured. No block-start load average exists because
no block started. Five-process capacity and port feasibility remain unverified.

## Validation and limitations

```sh
raft-venv/bin/python -m unittest discover -s benchmark_tests -v
raft-venv/bin/python -m compileall -q benchmarks/evaluation.py benchmarks/evaluation_auth.py benchmarks/evaluation_support.py benchmarks/evaluation_report.py benchmarks/evaluation_timer.py benchmarks/migration.py benchmarks/migration_node.py
```

Nine focused tests pass. They cover identical block draws across modes/conditions
and restarts, different blocks, deterministic derivation, Student-t reference
quantiles, bootstrap reproducibility, phase gaps, preregistration enforcement,
retained censoring, recovery-component arithmetic and raw/report retention of
censored and error trials. One initial test run had an incorrect hardcoded hash
fixture; that fixture was corrected. No benchmark observation was discarded or
retried. Python compilation passed.

Live integration, five-node operation, cleanup under real sockets and smoke
runtime are **not validated**. The smoke mode targets under two minutes and has
bounded worker execution, but no measured duration is available. These code
changes need live smoke verification before paper use.

Shared fixed draws remove timer-draw luck but do not eliminate last-heartbeat
phase, host scheduling, connection behavior or election interactions. Cadence is
a wait after a replication round, not a guaranteed heartbeat period. A short
zero-spurious pilot would not establish long-term stability. The relay models
chunk delay/stalls, not actual packet loss. Censored pair estimates describe
capped recovery time; component intervals can be selected by observed success.
Other limits and output semantics are in `benchmarks/EVALUATION.md`.

## Smallest remaining action

Use the same branch in an execution environment that permits `.git` writes and
loopback sockets. Commit the predictions first, then run smoke, pilot and the
selected 15-block peer / 10-block N=5 campaigns using the exact commands in
`benchmarks/EVALUATION.md`, with new output directories. Inspect any disagreements
and report their evidence before treating the evaluation as complete. No relaxed
preregistration, simulated measurements, or fabricated results were substituted.

# Five-node PQC migration and recovery

Execution date: 2026-11-24. This report follows the methods, outcome tables, recovery timings, traffic accounting, and limitations of the [three-node migration report](../migration-results/REPORT.md). Earlier results are preserved and are not pooled with this campaign.

## Experimental setup

Five separate Raft processes run on one host with authenticated TLS/RPyC. Full membership stays five and the required majority stays three after failures. Each verified transaction writes a 1 KiB value, waits for three live members to report commit, and verifies a leader read. The controller discovers leaders through local status snapshots and pauses 30 ms between attempts. NO_LEADER counts include attempts that issue no RPC.

Ten randomized blocks contain arms A–D once each (40 trials). Seed: 20261119. Election timeouts are deterministic SHA-256 draws keyed by seed, block, node, and current term, in the pilot-selected 1000–2000 ms range. Heartbeat resets within one term reuse the draw; retries in later terms use new draws. Replication waits 100 ms after each completed round. Failures use SIGKILL. Each kill has a 12-second observation window; this exceeds three times the maximum timeout.

The revised predictions were committed before N=5 execution at `0e093f6407b0128bf37eb6c9923b08488bd41365`. Source hashes and environment are retained in [manifest.json](manifest.json); the working tree contained the benchmark fixes, so the commit alone does not identify all executed source bytes. A separate two-case [smoke run](../evaluation-smoke-v2-20261124/REPORT.md) passed before the campaign. All 16 benchmark regression checks passed.

Pointwise 95% percentile bootstrap intervals below summarize trial means using 10,000 deterministic resamples (seed 20261119). They are exploratory, not adjusted for multiple comparisons, and are not proof of reliability or equivalence. The independent units are trial blocks within each arm. Censored observations and infrastructure errors are not substituted into successful-recovery latency means.

## Timer qualification

Both settings were retained in the [36-case revised pilot](../evaluation-pilot-v2-20261124/REPORT.md). This pilot uses three nodes to exercise the surviving impaired peer link; it is a prerequisite, not the five-node evidence.

| Timer range ms | Scheduled cases | Reported recovered | Errors | Unexpected timer firings in stable windows | Selected |
| --- | ---: | ---: | ---: | ---: | --- |
| 150–300 | 18 | 10 | 3 | 54 | No |
| 1000–2000 | 18 | 18 | 0 | 0 | Yes |

The longer range passed all 18 recovery, stable-window, history, read-consistency and cleanup checks. The short range failed qualification. Its three history-validation errors were missing-leader/history-validation availability errors, not observed wrong-value reads. These failures remain in the record. The term-keyed timer fix does not establish that short timeouts are stable under link impairment.

## Mixed PQC readiness and leader failure

Here “strict” means the policy profile requires hybrid key establishment for node-peer RPCs. “Classical-only” is a restricted negotiation profile in the same updated runtime, not an old binary or a missing cryptographic library. These tests therefore model transport incompatibility, not every possible legacy deployment.

| Arm | Configuration and intervention | Compatible survivors | Initial commit | Observed complete outcome | Errors | Prediction matches |
| --- | --- | --- | ---: | --- | ---: | ---: |
| A | ABCD strict; E classical. Kill the current strict leader. | 3 | 10/10 | Recovered: 10/10 | 0 | 10/10 |
| B | ABC strict; DE classical. Kill the current strict leader. | 2 | 10/10 | Recovered: 0/10 | 0 | 10/10 |
| C | ABC strict; DE classical. Kill E outside the compatible set. | 3 | 10/10 | Continued verified commits: 10/10 | 0 | 10/10 |
| D | ABCD preferred; E classical. Upgrade E; restart B,C,D,E,A into strict; kill two successive leaders. | 3 after second kill | 10/10 | All phases recovered: 10/10 | 0 | 10/10 |

Arm B is an intentional incompatible-majority test. Its 12-second deadline is a censored observation, not a measured recovery latency. No repair is attempted in B, so this campaign does not measure five-node post-upgrade repair time. C tests continued service after a classical-node failure and does not require a new election.

## Recovery timing and upgrade-first rollout

| Arm / intervention | Successful measurements | Failure to verified commit ms, mean [95% interval] | Intervention commit gap ms, mean [95% interval] |
| --- | ---: | --- | --- |
| A / kill 1 | 10 | 1391.10 [1307.99, 1477.92] | 1418.83 [1336.99, 1505.78] (n=10) |
| C / kill 1 | 10 | 302.66 [231.26, 376.44] | 331.75 [254.35, 410.95] (n=10) |
| D / kill 1 | 10 | 1597.52 [1375.07, 1974.91] | 1625.49 [1400.08, 2008.31] (n=10) |
| D / kill 2 | 10 | 1666.77 [1503.49, 1887.16] | 1679.14 [1515.99, 1899.82] (n=10) |

Failure timing starts immediately before requesting SIGKILL. Recovery requires a verified transaction begun after the failure; for leader kills, it must be from a later term. The gap brackets the named intervention, from the preceding verified completion to the first verified transaction begun afterward. It is not the largest gap over the whole trial used in the older three-node report. Raw detection, election, commit and RPC execution components are retained in [trials.csv](trials.csv); components must not be interpreted as independent TLS-only costs.

Arm D upgrades E into hybrid-preferred first, then restarts B, C, D, E, A into strict policy one at a time, checking progress and an earlier committed value after every restart. The first post-failure recovery is verified before the next leader is killed.

| Arm D restart phase | Successful phases | Intervention commit gap ms, mean [95% interval] |
| --- | ---: | --- |
| restart-E-hybrid-preferred | 10/10 | 264.40 [231.52, 319.70] (n=10) |
| restart-B-policy | 10/10 | 261.37 [240.75, 290.40] (n=10) |
| restart-C-policy | 10/10 | 234.47 [227.22, 242.67] (n=10) |
| restart-D-policy | 10/10 | 320.61 [257.12, 386.43] (n=10) |
| restart-E-policy | 10/10 | 313.26 [248.19, 384.79] (n=10) |
| restart-A-policy | 10/10 | 2421.12 [1559.28, 3576.63] (n=10) |

## How recovery works when nodes are not PQC-ready

1. **A compatible majority remains:** strict survivors can exchange RequestVote and replication RPCs. Ordinary Raft term, log-freshness and majority rules select a leader and commit new writes. In arm A, the classical node is not needed for the three-node majority.
2. **Only two compatible nodes remain:** strict nodes reject classical node-peer transport. More election attempts do not create a third compatible voter/replica. Membership and majority do not shrink automatically, and strict policy does not silently downgrade. Arm B measures the resulting bounded outage.
3. **A classical node fails outside the compatible majority:** the three strict nodes can continue committing, as tested by C. The total number of live processes alone does not determine availability.
4. **An operator restores compatibility:** upgrade/restart enough members so that at least three surviving members can communicate under strict policy, or restore a failed compatible member. This is an intervention, not automatic PQC discovery or binary installation. Arm D tests upgrade-before-enforcement and subsequent failures; it does not test repair of B after an outage.

PQC controls which RPC connections are permitted. It does not give a node extra vote weight or replace Raft election rules. Hybrid-preferred permits classical fallback and can maintain compatibility during staging, but that fallback is not hybrid protection. This evaluation does not recommend weakening strict policy as an automatic recovery mechanism.

## Earlier three-node operator-assisted repair evidence

The existing three-node early-strict experiment is relevant to the repair step and was not rerun or combined with N=5. In those trials A/B became strict while C remained classical; after a strict leader failed, only one strict survivor remained, below the two-node majority. The controller later restarted C with the strict hybrid-capable profile in the same runtime.

| Existing experiment | Automatic recovery within 12 s | Operator repair recorded | Upgrade to verified commit ms, mean [95% interval] |
| --- | ---: | ---: | --- |
| N=3 early-strict, five trials | 0/5 | 5/5 | 5769.62 [3745.08, 7528.66] |

The repair interval starts at the operator restart/upgrade request, after the unsuccessful 12-second window. It is not failure-to-recovery time and is not an N=5 measurement. Original [JSON records and report](../migration-results/REPORT.md) retain history checks and traffic across these phases.

## Observed traffic, integrity checks, and limits

The N=5 campaign recorded 419 verified transactions, 140 successful historical-value checks, 0 read mismatches, 0 trial errors, and 0 trials with cleanup errors/escalations. History checks re-read an earlier committed key; they are not a full-state or linearizability audit.

| Failed attempt reason | Count |
| --- | ---: |
| NO_LEADER | 4801 |
| [Errno 61] Connection refused | 124 |
| [Errno 54] Connection reset by peer | 5 |
| Transport evidence agreement failed | 5 |
| COMMIT_TIMEOUT | 3 |

Attempt failures during deliberate outages and transitions are retained, not removed from the availability record. See [traffic.csv](traffic.csv), [events.csv](events.csv), per-trial JSON and diagnostic worker logs. The generated [REPORT.md](REPORT.md) retains raw outcome tables and anomaly checks.

Limitations: one host and uncontrolled background load; ten blocks per arm; no geographic/network-partition faults in N=5; fixed workload and short windows; deterministic term-keyed rather than native per-reset timers; changing term histories may change realized draws across arms; the replication cadence is a wait after each round, not a guaranteed heartbeat interval; controller-side routing excludes production discovery delays; SIGKILL does not test power-loss durability; restarted profiles model staged capability, not actual software deployment; no automatic membership replacement or consensus-driven policy activation was tested. Classical certificate signatures, browser HTTPS/WSS and stored data remain outside the hybrid key-establishment claim.

## Reproduction

Use new output paths; existing paths are rejected to preserve evidence. Commit the predictions before any new smoke/N=5 execution.

```sh
raft-venv/bin/python -m unittest discover -s benchmark_tests -v
raft-venv/bin/python -m benchmarks.evaluation --study pilot --output benchmarks/evaluation-pilot-v2-20261124 --trials 3 --seed 20261119
raft-venv/bin/python -m benchmarks.evaluation --study smoke --output benchmarks/evaluation-smoke-v2-20261124 --seed 20261119 --minimum-ms 1000 --maximum-ms 2000 --cadence-ms 100
raft-venv/bin/python -m benchmarks.evaluation --study n5 --output benchmarks/evaluation-n5-v2-20261124 --trials 10 --seed 20261119 --minimum-ms 1000 --maximum-ms 2000 --cadence-ms 100
```

## Implications supported by these observations

- Upgrade transport capability before enforcing strict policy across the cluster.
- Count compatible survivors against the full-membership majority when planning failures: N=5 requires three; four initially compatible members can lose one, and five can lose two, subject to working communication and protocol behavior.
- Budget for election and verified-commit interruption even when a compatible majority remains.
- Treat an upgrade that repairs an outage as operator-assisted recovery; report its timing separately from automatic recovery.
- These finite local trials do not establish enterprise reliability, WAN performance, or quantum-safe authentication.

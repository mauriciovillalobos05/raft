# Evaluation report

Study: smoke. Seed: 20261119.
Complete schedule: True. Planned blocks: 1.

All values below are unrounded Python numeric representations. Infrastructure errors are not recovery failures.

| Setting ms | Case | Arm/mode | Condition | Measured | Recovered | Censored | Errors | Spurious elections in observed stable windows |
| --- | --- | --- | --- | ---: | --- | ---: | ---: | ---: |
| 1000.0–2000.0 | n5 | C | baseline | 1 | 1/1 | 0 | 0 | 0 |
| 1000.0–2000.0 | peer | pooled | baseline | 1 | 1/1 | 0 | 0 | 0 |

## Paired pooled minus fresh differences

Pairs match block, timeout setting and condition. Censored total recovery values use the observation deadline; their differences describe deadline-capped outcomes, not uncensored recovery means. Detection/election/RPC component intervals use available paired observations, with counts disclosed. Missing/error trials are retained in CSV and prevent a complete primary analysis. Bootstrap uses 10,000 resamples with the campaign seed. Intervals are pointwise, not multiplicity-adjusted.

| Setting ms | Condition | Metric | Pairs | Censored pairs | Mean | Student t 95% | Percentile bootstrap 95% |
| --- | --- | --- | ---: | ---: | ---: | --- | --- |
| 1000.0–2000.0 | baseline | failure_to_verified_commit_ms | 0 | 0 | None | None | None |
| 1000.0–2000.0 | baseline | failure_to_leader_ms | 0 | 0 | None | None | None |
| 1000.0–2000.0 | baseline | detection_ms | 0 | 0 | None | None | None |
| 1000.0–2000.0 | baseline | election_ms | 0 | 0 | None | None | None |
| 1000.0–2000.0 | baseline | commit_after_election_ms | 0 | 0 | None | None | None |
| 1000.0–2000.0 | baseline | election_execution_ms | 0 | 0 | None | None | None |
| 1000.0–2000.0 | baseline | commit_gap_ms | 0 | 0 | None | None | None |

## N=5 observed versus predicted

| Arm | Predicted recovery | Recovered / attempted | Measured | Disagreements |
| --- | --- | --- | ---: | ---: |
| C | True | 1/1 | 1 | 0 |

Arm B has no reported mean gap or interval. Phase-level gaps for other arms are in trials.csv; each gap brackets its named intervention, from the preceding verified completion to the first verified transaction begun after that intervention. A missing completion gives a null gap.

## Anomalies requiring review

No anomalies recorded

Limitations: single host; uncontrolled background load; thermal throttling unmeasured; opaque chunk-delay/stall relay, not packet loss; deterministic benchmark timers (see each trial timing scheme and timer events); equal draws do not eliminate differences in last-heartbeat phase or host scheduling; configured cadence is a wait after each completed replication round, not a guaranteed heartbeat interval; SIGKILL failures test process loss, not power-loss durability; controller routes using local snapshots; no automatic retries/replacement trials. Read mismatches and failed history checks invalidate safety claims.

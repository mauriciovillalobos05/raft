# Staged PQC migration and peer link recovery

This evaluation uses three separate Raft node processes and one controller on a single host. It measures actual authenticated TLS/RPyC calls, persistent state across restarts, native randomized 5–10 second election detection, and a replication driver that waits 100 ms between completed rounds of existing Raft handlers. The driver replaces the production heartbeat loop for these experiments. Membership stays three and majority stays two. Each client transaction writes 1 KiB, waits for two live members to report commit, and verifies a leader read. Recovered service requires a new successful transaction. The controller routes from atomic status snapshots, so production client leader-discovery delays are outside this recovery measurement. It pauses 30 ms between attempts. NO_LEADER counts include iterations that find no leader and issue no RPC.

There are 5 randomized trial blocks with eight configurations per block. Unless stated otherwise, intervals are pointwise 95% percentile bootstrap intervals for trial means, using 10,000 deterministic resamples. Configuration trials are the independent units. These short scenario runs give exploratory intervals.

Reproduce with `raft-venv/bin/python -m benchmarks.migration --trials 5 --seed 20261105`.

## Preferred to strict rollout

Both strategies begin with A and B hybrid-preferred and C forced to classical-only negotiation. The classic node uses updated RPC framing and the same runtime with a restricted profile. The controller remains hybrid-preferred so it can observe the migration, including permitted fallback.

The upgrade-first order restarts C into hybrid-preferred, then restarts B, C, and A into strict policy, waiting for five verified transactions after each step. The early-strict order restarts B and A into strict policy while C remains classical. Both then terminate the current leader. The early-strict strategy observes the loss of a compatible majority for twelve seconds and then upgrades C to strict policy to repair it. Continuous traffic spans the entire sequence.

| Strategy | Trials | Recovery after leader stop | Largest commit gap ms with 95% interval | Total sequence seconds with 95% interval |
| --- | ---: | --- | --- | --- |
| upgrade-first | 5 | 5/5 | 7187.56 [6374.60, 8072.35] | 24.01 [22.69, 25.41] |
| early-strict | 5 | 0/5 | 17804.46 [15810.04, 19564.29] | 32.85 [30.05, 35.21] |

A commit gap is the largest interval between successive verified transaction completions in a trial. It includes detection, election, protocol work, state recovery, and client retry effects. Upgrade-first preserves a compatible majority while members restart individually. Leader restarts and leader termination can still interrupt commits during automatic election. Early-strict recovery failures are right-censored at twelve seconds and are reported as failures, without substituting twelve seconds for an observed recovery latency.

| Strategy | Stage | Transactions across trials | Median of phase p50 ms | Median of phase p95 ms |
| --- | --- | ---: | ---: | ---: |
| upgrade-first | initial | 25 | 210.57 | 223.05 |
| upgrade-first | leader-failure | 30 | 195.31 | 223.29 |
| upgrade-first | restart-A-policy | 25 | 208.89 | 238.59 |
| upgrade-first | restart-B-policy | 44 | 208.37 | 223.21 |
| upgrade-first | restart-C-hybrid-preferred | 40 | 201.53 | 221.52 |
| upgrade-first | restart-C-policy | 35 | 198.45 | 221.21 |
| early-strict | initial | 27 | 210.01 | 226.02 |
| early-strict | repair-C-strict | 50 | 210.66 | 826.37 |
| early-strict | restart-A-policy | 25 | 202.86 | 224.78 |
| early-strict | restart-B-policy | 38 | 202.77 | 223.31 |

Phase samples are short and include operations begun during transitions. Phase percentiles describe observed requests and are not steady-state capacity estimates. Raw snapshots preserve fallback and rejection counters separately for each process lifetime. Counters reset when a member restarts, so snapshots cannot be subtracted blindly across restarts.

## Impairing the surviving peer link

B–C is the single logical peer link under test, with a relay in each direction. A initially leads, so the impaired pair are initially followers. After A stops, B and C must use that link to elect and replicate as the surviving leader/follower pair. Before failure, each survivor opens an authenticated connection to the other. Fresh mode closes it and opens a new connection per peer RPC. Pooled mode retains it through a benchmark-only serialized lease adapter around AuthConfig.connect. The adapter keeps the existing identity, TLS, evidence and authorization checks.

Conditions are an undelayed relay, 10 ms per forwarded chunk in both directions, and the same delay with a seeded 1% probability of a 200 ms recovery stall per up-to-1,460-byte chunk. Only B–C is impaired. Client links remain direct. The relay forwards opaque TLS bytes and does not drop IP packets or model TCP congestion. Delay depends on chunk boundaries and scheduling.

| Condition | Peer mode | Recovered | Failure to leader ms with 95% interval | Failure to verified commit ms with 95% interval | Winning election execution ms with 95% interval |
| --- | --- | --- | --- | --- | --- |
| baseline | fresh | 5/5 | 6980.24 [5730.70, 8239.07] | 7220.34 [5973.80, 8466.89] | 28.08 [23.23, 30.81] |
| baseline | pooled | 5/5 | 6980.99 [5904.93, 8057.04] | 7170.75 [6087.51, 8254.00] | 12.82 [8.20, 16.66] |
| delay | fresh | 5/5 | 6332.55 [5773.89, 6891.22] | 7160.89 [6591.51, 7730.27] | 510.25 [500.22, 519.16] |
| delay | pooled | 5/5 | 7621.52 [6579.80, 8675.94] | 7953.59 [6908.22, 8998.96] | 186.67 [181.82, 190.06] |
| stalls | fresh | 5/5 | 6740.23 [5729.95, 8027.70] | 7495.31 [6557.10, 8829.75] | 589.02 [511.74, 667.96] |
| stalls | pooled | 5/5 | 8700.46 [6568.66, 11675.92] | 9146.08 [6970.98, 11894.35] | 254.28 [183.97, 338.20] |

Failure timing starts when the controller requests SIGTERM for the leader. Termination duration is retained in raw results. Failure-to-leader ends at the first controller observation of a new leader. Failure-to-verified-commit includes the first post-failure transaction that satisfies commit and read verification. Winning-election execution is measured inside the elected node from the native RequestVote invocation through its return, including the immediate leadership heartbeat. This component excludes failure detection. These intervals measure different parts of recovery.

## Paired pooled minus fresh differences

The following intervals resample paired successful trial blocks. Pooled connections are prewarmed before failure, as stated above. Negative values indicate a shorter measured interval for that pooled configuration.

| Condition | Metric | Pairs | Mean difference ms with 95% interval |
| --- | --- | ---: | --- |
| baseline | failure_to_verified_commit_ms | 5 | -49.59 [-265.92, 259.71] |
| baseline | election_execution_ms | 5 | -15.26 [-21.45, -8.70] |
| delay | failure_to_verified_commit_ms | 5 | 792.70 [-706.27, 2317.31] |
| delay | election_execution_ms | 5 | -323.58 [-330.99, -312.92] |
| stalls | failure_to_verified_commit_ms | 5 | 1650.77 [-386.88, 5067.61] |
| stalls | election_execution_ms | 5 | -334.73 [-362.42, -313.71] |

| Condition | Mode | B–C dialed connections before failure mean | B–C dialed connections at end mean | Simulated stalls total |
| --- | --- | ---: | ---: | ---: |
| baseline | fresh | 2.0 | 26.8 | 0 |
| baseline | pooled | 2.0 | 2.0 | 0 |
| delay | fresh | 2.0 | 26.6 | 0 |
| delay | pooled | 2.0 | 2.0 | 0 |
| stalls | fresh | 2.0 | 26.2 | 18 |
| stalls | pooled | 2.0 | 2.0 | 9 |

## Observed traffic and limits

839 verified transactions completed. Attempt failures during restarts, elections, and the intentional incompatible-majority window are retained below. They are not discarded from the availability record.

| Failure reason | Attempts |
| --- | ---: |
| NO_LEADER | 8087 |
| [Errno 61] Connection refused | 194 |
| COMMIT_TIMEOUT | 37 |

All 40 expected scenario outcomes matched, with zero read mismatches and 70 checks of a previously committed value. A failure to recover within the observation bound remains a censored failure. Single-host scheduling, shared storage, fixed workload size, the relay model, and the 100 ms driver limit generalization. Graceful process termination models loss of a peer without testing abrupt power-loss persistence. The policy rollout is an orchestrated process restart sequence. Replicated policy activation remains future work. Pooling is a benchmark variant, while fresh peer connections remain the application default.

## Enterprise implications supported by these experiments

- Upgrade negotiation capability before enforcing strict policy, and verify that the intended survivors can still communicate after the next planned restart or failure.
- Include leader-election and verified-commit gaps in the migration budget. A compatible quorum can remain provisioned while automatic elections temporarily interrupt service.
- Measure peer connection reuse and election RPC execution separately from failure detection. Long election timers can dominate total recovery and obscure transport setup differences.
- Confidence intervals describe run-to-run variation in this setup. They do not establish equivalence or replace validation of another deployment workload.

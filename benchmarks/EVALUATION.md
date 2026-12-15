# Paired recovery and N=5 evaluation

This is an opt-in benchmark runner. Production Raft, TLS policy, authentication
bootstrap and connection defaults are unchanged. Existing migration CLI defaults
remain 5–10 s native timers and a 100 ms replication wait. The new runner uses
`benchmarks.migration_node` flags only for its own isolated processes.

## Preregistration and commands

Commit the predictions before any N=5 experiment, including the smoke test:

```sh
git add benchmarks/migration-results-n5/PREDICTIONS.md
git commit -m "Preregister N=5 compatible-quorum predictions"
raft-venv/bin/python -m unittest discover -s benchmark_tests -v
raft-venv/bin/python -m benchmarks.evaluation --study smoke --output benchmarks/evaluation-smoke-20261110 --seed 20261110
raft-venv/bin/python -m benchmarks.evaluation --study pilot --output benchmarks/evaluation-pilot-20261110 --trials 3 --seed 20261110
```

The smoke runs a pooled peer baseline and N=5 C, uses short windows, and has a
35 s worker budget plus up to 8 s graceful shutdown per cell. It is intended to
finish under two minutes. Its live duration has **not** been validated in the
restricted session. Timeout/error outputs must not be treated as a passing smoke.

The pilot always tests both 150–300 ms / 50 ms cadence and 1000–2000 ms / 100 ms
cadence. Three randomized blocks cover both modes and all three relay conditions
at both settings. Each cell observes ten seconds before failure and ten seconds
after verified recovery. A must remain leader before failure; after failure,
only B/C remain so normal heartbeats traverse the impaired link. This is essential:
observing just the initial A-led configuration would not test impaired heartbeats.

Choose the smallest **tested** eligible setting in the pilot report. Eligibility
requires all 18 cells for that setting to recover, complete both stable windows,
pass history checks and show zero unsolicited timer firings within those windows.
This is a finite pilot criterion, not a guarantee of no spurious elections.
Do not select a timeout if neither setting qualifies; retain the failures and
investigate instead. The realistic setting is not yet known to be stable.

If 150–300 ms qualifies:

```sh
raft-venv/bin/python -m benchmarks.evaluation --study peer --output benchmarks/evaluation-peer-150-20261110 --trials 15 --seed 20261110 --minimum-ms 150 --maximum-ms 300 --cadence-ms 50
raft-venv/bin/python -m benchmarks.evaluation --study n5 --output benchmarks/evaluation-n5-150-20261110 --trials 10 --seed 20261110 --minimum-ms 150 --maximum-ms 300 --cadence-ms 50
```

If only 1000–2000 ms qualifies, retain the unstable realistic pilot and use:

```sh
raft-venv/bin/python -m benchmarks.evaluation --study peer --output benchmarks/evaluation-peer-1000-20261110 --trials 15 --seed 20261110 --minimum-ms 1000 --maximum-ms 2000 --cadence-ms 100
raft-venv/bin/python -m benchmarks.evaluation --study n5 --output benchmarks/evaluation-n5-1000-20261110 --trials 10 --seed 20261110 --minimum-ms 1000 --maximum-ms 2000 --cadence-ms 100
```

Every output directory must be new; reuse is rejected before writing files.
The predictions directory is separate from campaign output. Use a new suffix for
every rerun; no retries or replacement trials occur automatically. `--trials 20`
is available for peer recovery. `--background-note` records an operator's load
observation; do not claim a quiet host without checking it.

## Timing design and measurements

Revision v2 uses SHA-256 of `raft-timer-v2:{seed}:{block}:{node}:{term}`.
The current Raft term selects a deterministic timeout within the configured
range. Heartbeat resets in the same term reuse that draw; an election advancing
the term selects a new draw. Restarts with the same persisted term reproduce it.
Modes, conditions and arms share draws when seed, block, node and term match.
Different term histories can use different draws; this is not strict equality
of realized election schedules across treatments. Native production timers are
unchanged. The legacy v1 helper remains available to reproduce old draws.

The earlier fixed-per-node pilot showed repeated split votes with near-equal
B/C timeouts. V2 removes permanent reuse of those draws, but cannot guarantee
recovery or exclude further split votes. Re-run the complete pilot in a new
output directory; do not pool v1 and v2 results. Neither prior pilot setting
qualified. Each wait records `timer_armed` with term and timeout; `timing.draws`
and CSV timeout columns describe term-zero draws, not every retry timeout.

Shared deterministic draws do not equalize last-heartbeat age, scheduling,
or protocol interactions. Recovery differences cannot be attributed exclusively
to TLS setup. Report components and stable-window events separately.

Cadence is a wait **after** each completed native replication round. The CLI
requires cadence <= minimum timeout / 3. Slow rounds may still exceed that
heartbeat interval; the pilot measures whether that produces extra elections.
All processes are started before timers are armed, avoiding startup-order bias.
Initial A election is controlled; failure recovery is automatic.

The failure timestamp precedes SIGKILL, and the kill-completion timestamp is
retained. Detection is the first subsequent timer expiry on a surviving strict
node. Election is timestamped at the native winning-election record insertion,
inside the Raft lock just before assigning leader state. Verified commit uses the
existing continuous write/majority-commit/read client, with majority computed from
full membership (two of three or three of five). The components are:

- detection = failure to first strict-survivor timeout;
- election = that timeout to the elected leader's winning marker;
- commit = winning marker to first verified transaction begun after failure.

They sum to total recovery for a recovered leader-failure trial. RequestVote
execution separately includes the immediate leadership heartbeat and is **not**
an additional summand. Arm C needs no new election, so election/detection fields
are null. A recovery not observed within `--window` is censored; total is retained
at the deadline with `censored=true`, unobserved components remain null. N=5
windows are clamped to at least three times the maximum configured timeout.
Infrastructure errors are distinct from observed recovery failures.

Every restart/kill has a named phase. The phase gap spans the last verified
completion before that intervention and the first verified transaction *begun*
after it. An operation begun earlier cannot serve as post-intervention proof.
Absent post-intervention completion produces a null gap. No arm-B gap mean or
interval is reported. The earliest committed key is checked after successful
phases, matching the existing N=3 historical-value check (not a full-state audit).

## Outputs and validity

- `manifest.json`: arguments, seed, schedule, per-block load averages, source
  hashes, Git revision, committed predictions identifier, environment and errors.
- Per-cell JSON: actual node draws, cumulative election events, phase snapshots,
  every successful/failed transaction, history-check count, relay counters.
- `trials.csv`, `traffic.csv`, `events.csv`, `paired.csv`: full-precision raw values;
  diagnostic directories additionally retain worker logs and events across restarts.
- `estimates.json`, `REPORT.md`, `RESULTS_SUMMARY.md`: paired mean differences,
  Student-t and deterministic 10,000-resample percentile bootstrap intervals,
  observed/predicted N=5 counts, per-phase gaps and anomalies.

Student-t quantiles use numerical integration with regression checks against
known values; no new SciPy dependency. Pairs are block-matched. Censored total
values remain in pairs and describe a deadline-capped estimand. Component
intervals use available pairs and disclose counts; they can be selection-biased.
Errors/missing values prevent a complete primary analysis and are never
reclassified as intentional failures. Small pilot/smoke intervals are not the
15-block campaign evidence. Prediction disagreements need human inspection of
logs, terms, commit/log indices, election events, rejections and history checks.

Preflight binds seven simultaneous ephemeral listeners and records descriptor
limits. The N=5 smoke checks actual five-process feasibility when allowed to run.
Temporary D/E certificates are generated only in the benchmark credential tree.
Controllers own temporary state and credentials. Workers and their nodes share a
new process group; cleanup reaps the worker and terminates descendants even on
worker timeout. Diagnostics are copied before normal temporary-state removal.
Forced worker termination can lose final diagnostics and is recorded as an error.
Graceful restart cleanup escalation is logged in `cleanup.jsonl`; failure
interventions deliberately use SIGKILL. Production fault semantics are unchanged.

CPU/RAM/power probes preserve command output and errors. Unavailable metadata is
not guessed. Thermal throttling is not measured; power readings can be ambiguous.
Other limitations include one host, uncontrolled load, term-keyed deterministic timeouts,
short stability windows, a chunk-based relay rather than real packet loss,
controller-side leader discovery, and classical certificate signatures.

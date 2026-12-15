# Results summary

Exact invocation:

```json
[
  "/Users/mauriciovillalobos/Research/quantum/raft/raft-venv/bin/python",
  "-m",
  "benchmarks.evaluation",
  "--study",
  "peer",
  "--output",
  "benchmarks/evaluation-blocked-peer-20261110",
  "--trials",
  "15",
  "--seed",
  "20261110",
  "--minimum-ms",
  "150",
  "--maximum-ms",
  "300",
  "--cadence-ms",
  "50"
]
```

Environment:

```json
{
  "python": "3.14.4 (main, Apr  7 2026, 13:13:20) [Clang 21.0.0 (clang-2100.0.123.102)]",
  "openssl": "OpenSSL 3.6.3 9 Jun 2026",
  "os": "macOS-26.6.2-arm64-arm-64bit-Mach-O",
  "machine": "arm64",
  "logical_cores": 8,
  "background_load_note": "Uncontrolled background activity; no processes stopped.",
  "load_average": [
    4.16796875,
    3.32470703125,
    3.0205078125
  ],
  "fd_limits": [
    1048575,
    9223372036854775807
  ],
  "thermal_throttling": "not measured",
  "cpu": {
    "value": "",
    "error": "sysctl: sysctl fmt -1 1024 1: Operation not permitted",
    "returncode": 1
  },
  "ram_bytes": {
    "value": "",
    "error": "sysctl: sysctl fmt -1 1024 1: Operation not permitted",
    "returncode": 1
  },
  "physical_cores": {
    "value": "",
    "error": "sysctl: sysctl fmt -1 1024 1: Operation not permitted",
    "returncode": 1
  },
  "os_version": {
    "value": "ProductName:\t\tmacOS\nProductVersion:\t\t26.6.2\nBuildVersion:\t\t25G83",
    "error": "",
    "returncode": 0
  },
  "power_state": {
    "value": "Now drawing from 'AC Power'\n -InternalBattery-0 (id=35389539)\t69%; discharging; 6:15 remaining present: true",
    "error": "",
    "returncode": 0
  }
}
```

# Evaluation report

Study: peer. Seed: 20261110.
Complete schedule: False. Planned blocks: 15.

All values below are unrounded Python numeric representations. Infrastructure errors are not recovery failures.

**Blocked:** PermissionError: [Errno 1] Operation not permitted

| Setting ms | Case | Arm/mode | Condition | Measured | Recovered | Censored | Errors | Spurious elections in observed stable windows |
| --- | --- | --- | --- | ---: | --- | ---: | ---: | ---: |

## Paired pooled minus fresh differences

Pairs match block, timeout setting and condition. Censored total recovery values use the observation deadline; their differences describe deadline-capped outcomes, not uncensored recovery means. Detection/election/RPC component intervals use available paired observations, with counts disclosed. Missing/error trials are retained in CSV and prevent a complete primary analysis. Bootstrap uses 10,000 resamples with the campaign seed. Intervals are pointwise, not multiplicity-adjusted.

| Setting ms | Condition | Metric | Pairs | Censored pairs | Mean | Student t 95% | Percentile bootstrap 95% |
| --- | --- | --- | ---: | ---: | ---: | --- | --- |

## N=5 observed versus predicted

| Arm | Predicted recovery | Recovered / attempted | Measured | Disagreements |
| --- | --- | --- | ---: | ---: |

Arm B has no reported mean gap or interval. Phase-level gaps for other arms are in trials.csv; each gap brackets its named intervention, from the preceding verified completion to the first verified transaction begun after that intervention. A missing completion gives a null gap.

## Anomalies requiring review

No trials executed; no empirical conclusion is available.

Limitations: single host; uncontrolled background load; thermal throttling unmeasured; opaque chunk-delay/stall relay, not packet loss; fixed per-node/block timeouts (not redraws per reset); equal draws do not eliminate differences in last-heartbeat phase or host scheduling; configured cadence is a wait after each completed replication round, not a guaranteed heartbeat interval; SIGKILL failures test process loss, not power-loss durability; controller routes using local snapshots; no automatic retries/replacement trials. Read mismatches and failed history checks invalidate safety claims.

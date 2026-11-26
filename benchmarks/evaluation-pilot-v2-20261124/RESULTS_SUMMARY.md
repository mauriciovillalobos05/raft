# Results summary

Exact invocation:

```json
[
  "/Users/mauriciovillalobos/Research/quantum/raft/raft-venv/bin/python",
  "-m",
  "benchmarks.evaluation",
  "--study",
  "pilot",
  "--output",
  "benchmarks/evaluation-pilot-v2-20261124",
  "--trials",
  "3",
  "--seed",
  "20261119"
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
    5.4326171875,
    4.5244140625,
    3.4462890625
  ],
  "fd_limits": [
    1048575,
    9223372036854775807
  ],
  "thermal_throttling": "not measured",
  "cpu": {
    "value": "Apple M3",
    "error": "",
    "returncode": 0
  },
  "ram_bytes": {
    "value": "8589934592",
    "error": "",
    "returncode": 0
  },
  "physical_cores": {
    "value": "8",
    "error": "",
    "returncode": 0
  },
  "os_version": {
    "value": "ProductName:\t\tmacOS\nProductVersion:\t\t26.6.2\nBuildVersion:\t\t25G83",
    "error": "",
    "returncode": 0
  },
  "power_state": {
    "value": "Now drawing from 'Battery Power'\n -InternalBattery-0 (id=35389539)\t18%; discharging; 1:49 remaining present: true",
    "error": "",
    "returncode": 0
  }
}
```

# Evaluation report

Study: pilot. Seed: 20261119.
Complete schedule: True. Planned blocks: 3.

All values below are unrounded Python numeric representations. Infrastructure errors are not recovery failures.

| Setting ms | Case | Arm/mode | Condition | Measured | Recovered | Censored | Errors | Spurious elections in observed stable windows |
| --- | --- | --- | --- | ---: | --- | ---: | ---: | ---: |
| 150.0–300.0 | peer | fresh | baseline | 3 | 3/3 | 0 | 0 | 0 |
| 150.0–300.0 | peer | fresh | delay | 3 | 0/3 | 3 | 0 | 0 |
| 150.0–300.0 | peer | fresh | stalls | 2 | 0/3 | 2 | 1 | 35 |
| 150.0–300.0 | peer | pooled | baseline | 3 | 3/3 | 0 | 0 | 0 |
| 150.0–300.0 | peer | pooled | delay | 3 | 3/3 | 0 | 0 | 0 |
| 150.0–300.0 | peer | pooled | stalls | 1 | 1/3 | 0 | 2 | 19 |
| 1000.0–2000.0 | peer | fresh | baseline | 3 | 3/3 | 0 | 0 | 0 |
| 1000.0–2000.0 | peer | fresh | delay | 3 | 3/3 | 0 | 0 | 0 |
| 1000.0–2000.0 | peer | fresh | stalls | 3 | 3/3 | 0 | 0 | 0 |
| 1000.0–2000.0 | peer | pooled | baseline | 3 | 3/3 | 0 | 0 | 0 |
| 1000.0–2000.0 | peer | pooled | delay | 3 | 3/3 | 0 | 0 | 0 |
| 1000.0–2000.0 | peer | pooled | stalls | 3 | 3/3 | 0 | 0 | 0 |

## Paired pooled minus fresh differences

Pairs match block, timeout setting and condition. Censored total recovery values use the observation deadline; their differences describe deadline-capped outcomes, not uncensored recovery means. Detection/election/RPC component intervals use available paired observations, with counts disclosed. Missing/error trials are retained in CSV and prevent a complete primary analysis. Bootstrap uses 10,000 resamples with the campaign seed. Intervals are pointwise, not multiplicity-adjusted.

| Setting ms | Condition | Metric | Pairs | Censored pairs | Mean | Student t 95% | Percentile bootstrap 95% |
| --- | --- | --- | ---: | ---: | ---: | --- | --- |
| 150.0–300.0 | baseline | failure_to_verified_commit_ms | 3 | 0 | -927.2743747569621 | [-4779.158690456052, 2924.609940942128] | [-2717.502208193764, -6.683123996481299] |
| 150.0–300.0 | baseline | failure_to_leader_ms | 3 | 0 | -162.77897166666665 | [-708.0856959942462, 382.52775266091294] | [-416.05783299999996, -27.513000000000005] |
| 150.0–300.0 | baseline | detection_ms | 3 | 0 | -7.000249666666666 | [-90.68740888662948, 76.68690955329616] | [-35.103750000000005, 30.344583999999998] |
| 150.0–300.0 | baseline | election_ms | 3 | 0 | -155.77872200000002 | [-781.0083336489976, 469.45088964899753] | [-446.402417, -9.662332000000001] |
| 150.0–300.0 | baseline | commit_after_election_ms | 3 | 0 | -764.495403 | [-4072.0594029601784, 2543.0685969601786] | [-2301.444375, 38.08295799999996] |
| 150.0–300.0 | baseline | election_execution_ms | 3 | 0 | -13.070444666666665 | [-20.80559515059202, -5.335294182741311] | [-15.902624999999999, -9.736041999999998] |
| 150.0–300.0 | baseline | commit_gap_ms | 3 | 0 | -912.4466942933699 | [-4764.481521278602, 2939.5881326918616] | [-2702.8476670384407, 2.042001113295555] |
| 150.0–300.0 | delay | failure_to_verified_commit_ms | 3 | 3 | -9468.72005565092 | [-12369.679985917537, -6567.760125384302] | [-10816.779499873519, -8766.52095792815] |
| 150.0–300.0 | delay | failure_to_leader_ms | 3 | 3 | -7673.989139 | [-17770.63517477039, 2422.656896770387] | [-10749.336041, -3066.069708] |
| 150.0–300.0 | delay | detection_ms | 3 | 3 | -26.830042000000002 | [-83.55431668761932, 29.89423268761932] | [-42.23362499999999, -0.5954179999999951] |
| 150.0–300.0 | delay | election_ms | 3 | 3 | -7647.159097 | [-17767.734439104206, 2473.4162451042084] | [-10711.674958, -3023.8360829999997] |
| 150.0–300.0 | delay | commit_after_election_ms | 0 | 0 | None | None | None |
| 150.0–300.0 | delay | election_execution_ms | 0 | 0 | None | None | None |
| 150.0–300.0 | delay | commit_gap_ms | 0 | 0 | None | None | None |
| 150.0–300.0 | stalls | failure_to_verified_commit_ms | 1 | 1 | -8720.296832965687 | None | None |
| 150.0–300.0 | stalls | failure_to_leader_ms | 1 | 1 | -941.3121659999999 | None | None |
| 150.0–300.0 | stalls | detection_ms | 1 | 1 | -23.198999999999984 | None | None |
| 150.0–300.0 | stalls | election_ms | 1 | 1 | -918.113166 | None | None |
| 150.0–300.0 | stalls | commit_after_election_ms | 0 | 0 | None | None | None |
| 150.0–300.0 | stalls | election_execution_ms | 0 | 0 | None | None | None |
| 150.0–300.0 | stalls | commit_gap_ms | 0 | 0 | None | None | None |
| 1000.0–2000.0 | baseline | failure_to_verified_commit_ms | 3 | 0 | 45.729138888418674 | [-86.30699289122691, 177.76527066806426] | [8.91550094820559, 106.66441661305726] |
| 1000.0–2000.0 | baseline | failure_to_leader_ms | 3 | 0 | 26.233346999999867 | [-148.07021296776142, 200.53690696776115] | [-54.34620800000016, 73.84137499999997] |
| 1000.0–2000.0 | baseline | detection_ms | 3 | 0 | 35.155971999999984 | [-142.45913753465578, 212.77108153465576] | [-47.06979200000001, 82.70316700000001] |
| 1000.0–2000.0 | baseline | election_ms | 3 | 0 | -8.922625 | [-13.089649249923397, -4.755600750076602] | [-10.629667000000001, -7.2764159999999976] |
| 1000.0–2000.0 | baseline | commit_after_election_ms | 3 | 0 | 19.495792000000034 | [-286.835231506315, 325.8268155063151] | [-64.92587400000002, 161.01062500000012] |
| 1000.0–2000.0 | baseline | election_execution_ms | 3 | 0 | -12.096361333333334 | [-19.348191372142388, -4.844531294524279] | [-14.361958000000001, -8.802001] |
| 1000.0–2000.0 | baseline | commit_gap_ms | 3 | 0 | 95.89384729042649 | [-99.943852427238, 291.73154700809096] | [47.22774960100651, 186.85054103843868] |
| 1000.0–2000.0 | delay | failure_to_verified_commit_ms | 3 | 0 | -644.2803329943368 | [-5706.636437199465, 4418.075771210791] | [-2721.2058750446886, 1352.1541669033468] |
| 1000.0–2000.0 | delay | failure_to_leader_ms | 3 | 0 | -1244.360472 | [-6003.718315982433, 3514.997371982432] | [-3456.316417, -105.08808299999987] |
| 1000.0–2000.0 | delay | detection_ms | 3 | 0 | -31.159958000000035 | [-208.02274118280513, 145.70282518280504] | [-102.72445800000014, 39.6634590000001] |
| 1000.0–2000.0 | delay | election_ms | 3 | 0 | -1213.2005139999999 | [-5817.883105263796, 3391.482077263796] | [-3353.591959, -141.258041] |
| 1000.0–2000.0 | delay | commit_after_election_ms | 3 | 0 | 600.080139 | [-1879.4371001442355, 3079.597378144236] | [-458.70120799999995, 1523.831083] |
| 1000.0–2000.0 | delay | election_execution_ms | 3 | 0 | -362.900889 | [-514.8109872357613, -210.99079076423862] | [-433.2224580000001, -322.196625] |
| 1000.0–2000.0 | delay | commit_gap_ms | 3 | 0 | -629.7802640280375 | [-5785.311555903839, 4525.751027847763] | [-2758.4013340529054, 1387.9105828236789] |
| 1000.0–2000.0 | stalls | failure_to_verified_commit_ms | 3 | 0 | -3372.5564863998443 | [-8784.194679986536, 2039.0817071868469] | [-5884.055167203769, -1994.1485000308603] |
| 1000.0–2000.0 | stalls | failure_to_leader_ms | 3 | 0 | -1748.831417 | [-8787.553209707745, 5289.890375707745] | [-5020.585417, -97.030667] |
| 1000.0–2000.0 | stalls | detection_ms | 3 | 0 | 60.98963900000001 | [-47.74301536436309, 169.7222933643631] | [29.506375000000048, 110.97283300000004] |
| 1000.0–2000.0 | stalls | election_ms | 3 | 0 | -1809.821056 | [-8956.17879723287, 5336.536685232869] | [-5131.55825, -126.53704199999999] |
| 1000.0–2000.0 | stalls | commit_after_election_ms | 3 | 0 | -1623.7250693333333 | [-3295.120033175902, 47.669894509235064] | [-2142.435125, -863.46975] |
| 1000.0–2000.0 | stalls | election_execution_ms | 3 | 0 | -345.742875 | [-454.25016978469955, -237.23558021530053] | [-394.74158400000005, -310.885292] |
| 1000.0–2000.0 | stalls | commit_gap_ms | 3 | 0 | -3414.9674444148936 | [-8606.393311813661, 1776.4584229838742] | [-5820.795375155285, -2049.6219580527395] |

## Pilot eligibility

Zero observed spurious elections in a short pilot is not proof of long-term stability. Require every scheduled cell to finish with recovery, both stable windows, history checks, no read mismatch and zero timer firings in those windows. Both settings are always retained.

- 150.0–300.0 ms: eligible=False; cells=18.
- 1000.0–2000.0 ms: eligible=True; cells=18.

Smallest tested eligible range: [1000.0, 2000.0].

## N=5 observed versus predicted

| Arm | Predicted recovery | Recovered / attempted | Measured | Disagreements |
| --- | --- | --- | ---: | ---: |

Arm B has no reported mean gap or interval. Phase-level gaps for other arms are in trials.csv; each gap brackets its named intervention, from the preceding verified completion to the first verified transaction begun after that intervention. A missing completion gives a null gap.

## Anomalies requiring review

- 150-300-peer-pooled-stalls-block-1: status=error; error=RuntimeError: Missing leader or committed history for validation; matches_prediction=None; spurious=8; cleanup_error=None; cleanup_escalations=[]. Inspect raw snapshots, events and diagnostic logs.
- 150-300-peer-fresh-delay-block-1: status=measured; error=None; matches_prediction=False; spurious=0; cleanup_error=None; cleanup_escalations=[]. Inspect raw snapshots, events and diagnostic logs.
- 150-300-peer-fresh-stalls-block-1: status=measured; error=None; matches_prediction=False; spurious=0; cleanup_error=None; cleanup_escalations=[]. Inspect raw snapshots, events and diagnostic logs.
- 150-300-peer-pooled-stalls-block-2: status=error; error=RuntimeError: Missing leader or committed history for validation; matches_prediction=None; spurious=6; cleanup_error=None; cleanup_escalations=[]. Inspect raw snapshots, events and diagnostic logs.
- 150-300-peer-fresh-delay-block-2: status=measured; error=None; matches_prediction=False; spurious=0; cleanup_error=None; cleanup_escalations=[]. Inspect raw snapshots, events and diagnostic logs.
- 150-300-peer-fresh-stalls-block-2: status=error; error=RuntimeError: Missing leader or committed history for validation; matches_prediction=None; spurious=35; cleanup_error=None; cleanup_escalations=[]. Inspect raw snapshots, events and diagnostic logs.
- 150-300-peer-pooled-stalls-block-3: status=measured; error=None; matches_prediction=True; spurious=5; cleanup_error=None; cleanup_escalations=[]. Inspect raw snapshots, events and diagnostic logs.
- 150-300-peer-fresh-stalls-block-3: status=measured; error=None; matches_prediction=False; spurious=0; cleanup_error=None; cleanup_escalations=[]. Inspect raw snapshots, events and diagnostic logs.
- 150-300-peer-fresh-delay-block-3: status=measured; error=None; matches_prediction=False; spurious=0; cleanup_error=None; cleanup_escalations=[]. Inspect raw snapshots, events and diagnostic logs.

Limitations: single host; uncontrolled background load; thermal throttling unmeasured; opaque chunk-delay/stall relay, not packet loss; deterministic benchmark timers (see each trial timing scheme and timer events); equal draws do not eliminate differences in last-heartbeat phase or host scheduling; configured cadence is a wait after each completed replication round, not a guaranteed heartbeat interval; SIGKILL failures test process loss, not power-loss durability; controller routes using local snapshots; no automatic retries/replacement trials. Read mismatches and failed history checks invalidate safety claims.

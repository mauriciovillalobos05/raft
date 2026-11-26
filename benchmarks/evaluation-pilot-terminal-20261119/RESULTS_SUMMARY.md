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
  "benchmarks/evaluation-pilot-terminal-20261119",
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
    1.87939453125,
    2.74560546875,
    3.220703125
  ],
  "fd_limits": [
    256,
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
    "value": "Now drawing from 'Battery Power'\n -InternalBattery-0 (id=35389539)\t74%; discharging; 7:51 remaining present: true",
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
| 150.0–300.0 | peer | fresh | baseline | 2 | 2/3 | 0 | 1 | 7 |
| 150.0–300.0 | peer | fresh | delay | 3 | 0/3 | 3 | 0 | 0 |
| 150.0–300.0 | peer | fresh | stalls | 3 | 0/3 | 3 | 0 | 0 |
| 150.0–300.0 | peer | pooled | baseline | 3 | 3/3 | 0 | 0 | 0 |
| 150.0–300.0 | peer | pooled | delay | 3 | 3/3 | 0 | 0 | 0 |
| 150.0–300.0 | peer | pooled | stalls | 3 | 3/3 | 0 | 0 | 16 |
| 1000.0–2000.0 | peer | fresh | baseline | 3 | 3/3 | 0 | 0 | 0 |
| 1000.0–2000.0 | peer | fresh | delay | 3 | 2/3 | 1 | 0 | 0 |
| 1000.0–2000.0 | peer | fresh | stalls | 3 | 3/3 | 0 | 0 | 0 |
| 1000.0–2000.0 | peer | pooled | baseline | 3 | 3/3 | 0 | 0 | 0 |
| 1000.0–2000.0 | peer | pooled | delay | 3 | 3/3 | 0 | 0 | 0 |
| 1000.0–2000.0 | peer | pooled | stalls | 3 | 3/3 | 0 | 0 | 0 |

## Paired pooled minus fresh differences

Pairs match block, timeout setting and condition. Censored total recovery values use the observation deadline; their differences describe deadline-capped outcomes, not uncensored recovery means. Detection/election/RPC component intervals use available paired observations, with counts disclosed. Missing/error trials are retained in CSV and prevent a complete primary analysis. Bootstrap uses 10,000 resamples with the campaign seed. Intervals are pointwise, not multiplicity-adjusted.

| Setting ms | Condition | Metric | Pairs | Censored pairs | Mean | Student t 95% | Percentile bootstrap 95% |
| --- | --- | --- | ---: | ---: | ---: | --- | --- |
| 150.0–300.0 | baseline | failure_to_verified_commit_ms | 2 | 0 | 1356.7766255000606 | [-16199.790408265711, 18913.343659265833] | [-24.955166038125753, 2738.508417038247] |
| 150.0–300.0 | baseline | failure_to_leader_ms | 2 | 0 | 342.355105 | [-4179.8437819074015, 4864.553991907401] | [-13.549666000000002, 698.259876] |
| 150.0–300.0 | baseline | detection_ms | 2 | 0 | 31.901188000000005 | [-354.5207109274459, 418.3230869274459] | [1.4891250000000014, 62.31325100000001] |
| 150.0–300.0 | baseline | election_ms | 2 | 0 | 310.453917 | [-3825.3230709799545, 4446.230904979954] | [-15.038791, 635.9466249999999] |
| 150.0–300.0 | baseline | commit_after_election_ms | 2 | 0 | 1014.4215205 | [-21064.344399687965, 23093.187440687965] | [-723.2150419999998, 2752.058083] |
| 150.0–300.0 | baseline | election_execution_ms | 2 | 0 | -22.060645500000003 | [-38.299969290627395, -5.8213217093726115] | [-23.338708000000004, -20.782583000000002] |
| 150.0–300.0 | baseline | commit_gap_ms | 2 | 0 | 1362.214187392965 | [-17490.153052699316, 20214.581427485246] | [-121.49929208680987, 2845.92766687274] |
| 150.0–300.0 | delay | failure_to_verified_commit_ms | 3 | 3 | -8288.592625331754 | [-10347.127562425616, -6230.057688237892] | [-8820.24483405985, -7333.77708401531] |
| 150.0–300.0 | delay | failure_to_leader_ms | 2 | 2 | -979.2882920000001 | [-3706.7540187389195, 1748.1774347389191] | [-1193.9445, -764.6320840000001] |
| 150.0–300.0 | delay | detection_ms | 3 | 3 | 16.77479133333334 | [-47.36000856990918, 80.90959123657586] | [-9.819583999999992, 41.73858299999999] |
| 150.0–300.0 | delay | election_ms | 2 | 2 | -995.2477915000001 | [-4050.2678311008654, 2059.7722481008655] | [-1235.6830830000001, -754.8125] |
| 150.0–300.0 | delay | commit_after_election_ms | 0 | 0 | None | None | None |
| 150.0–300.0 | delay | election_execution_ms | 0 | 0 | None | None | None |
| 150.0–300.0 | delay | commit_gap_ms | 0 | 0 | None | None | None |
| 150.0–300.0 | stalls | failure_to_verified_commit_ms | 3 | 3 | -6334.392222343013 | [-11696.959154481552, -971.8252902044742] | [-8727.809583069757, -4534.564166795462] |
| 150.0–300.0 | stalls | failure_to_leader_ms | 3 | 3 | 1060.824222 | [-4782.0695313326505, 6903.717975332651] | [-655.9341249999998, 3741.7954579999996] |
| 150.0–300.0 | stalls | detection_ms | 3 | 3 | 15.211805666666669 | [-14.258420204671397, 44.682031538004736] | [5.820915999999983, 28.54425000000002] |
| 150.0–300.0 | stalls | election_ms | 3 | 3 | 1045.6124163333332 | [-4813.842536459362, 6905.067369126029] | [-667.2043760000001, 3735.974542] |
| 150.0–300.0 | stalls | commit_after_election_ms | 0 | 0 | None | None | None |
| 150.0–300.0 | stalls | election_execution_ms | 0 | 0 | None | None | None |
| 150.0–300.0 | stalls | commit_gap_ms | 0 | 0 | None | None | None |
| 1000.0–2000.0 | baseline | failure_to_verified_commit_ms | 3 | 0 | -1752.345333263899 | [-2363.2411723168607, -1141.4494942109372] | [-1975.868749897927, -1488.9130829833448] |
| 1000.0–2000.0 | baseline | failure_to_leader_ms | 3 | 0 | 56.60801366666666 | [10.799030050657507, 102.41699728267581] | [36.933667000000014, 73.49824999999987] |
| 1000.0–2000.0 | baseline | detection_ms | 3 | 0 | 65.81244400000007 | [13.790526900989768, 117.83436109901038] | [41.72012500000005, 79.65370800000005] |
| 1000.0–2000.0 | baseline | election_ms | 3 | 0 | -9.204430333333333 | [-25.358009701232334, 6.949149034565666] | [-16.671375, -4.786458] |
| 1000.0–2000.0 | baseline | commit_after_election_ms | 3 | 0 | -1808.9533470000001 | [-2375.859740230894, -1242.0469537691058] | [-2012.802417, -1562.411333] |
| 1000.0–2000.0 | baseline | election_execution_ms | 3 | 0 | -15.238527999999999 | [-33.48737437789518, 3.010318377895178] | [-23.698499999999996, -10.472292] |
| 1000.0–2000.0 | baseline | commit_gap_ms | 3 | 0 | -1821.2406806802999 | [-2286.6484357017816, -1355.832925658818] | [-2026.886709034443, -1660.254165995866] |
| 1000.0–2000.0 | delay | failure_to_verified_commit_ms | 3 | 1 | -3320.535513650005 | [-12128.445468819897, 5487.374441519885] | [-7266.151917167008, -401.26304095610976] |
| 1000.0–2000.0 | delay | failure_to_leader_ms | 2 | 0 | -122.47147900000004 | [-539.3469614226678, 294.40400342266776] | [-155.28029100000003, -89.66266700000006] |
| 1000.0–2000.0 | delay | detection_ms | 3 | 1 | 10.459208333333285 | [-73.40194436312837, 94.32036102979492] | [-9.88325000000009, 49.427749999999946] |
| 1000.0–2000.0 | delay | election_ms | 2 | 0 | -143.10191650000002 | [-194.07285044606297, -92.13098255393706] | [-147.11341600000003, -139.090417] |
| 1000.0–2000.0 | delay | commit_after_election_ms | 2 | 0 | -1225.255833 | [-12834.349153377743, 10383.837487377745] | [-2138.911292, -311.6003740000001] |
| 1000.0–2000.0 | delay | election_execution_ms | 2 | 0 | -336.0571045 | [-400.79019232683737, -271.3240166731626] | [-341.151709, -330.9625] |
| 1000.0–2000.0 | delay | commit_gap_ms | 2 | 0 | -1378.4312914358452 | [-14524.108180456575, 11767.245597584884] | [-2413.018499966711, -343.8440829049796] |
| 1000.0–2000.0 | stalls | failure_to_verified_commit_ms | 3 | 0 | -1980.5094859718035 | [-10687.360419035089, 6726.341447091482] | [-5960.497708059847, 645.6051249988377] |
| 1000.0–2000.0 | stalls | failure_to_leader_ms | 3 | 0 | -1922.9133470000002 | [-9429.319915447433, 5583.493221447434] | [-5411.8808340000005, -143.59400000000005] |
| 1000.0–2000.0 | stalls | detection_ms | 3 | 0 | -13.70900000000006 | [-167.76702616930328, 140.34902616930316] | [-81.73575000000005, 39.67812499999991] |
| 1000.0–2000.0 | stalls | election_ms | 3 | 0 | -1909.2043470000003 | [-9529.982310847374, 5711.573616847374] | [-5451.558959000001, -131.52945699999998] |
| 1000.0–2000.0 | stalls | commit_after_election_ms | 3 | 0 | -57.59613900000014 | [-2030.8962484096166, 1915.7039704096162] | [-548.616874, 858.870332] |
| 1000.0–2000.0 | stalls | election_execution_ms | 3 | 0 | -411.8709583333333 | [-697.2282112994408, -126.5137053672259] | [-540.884959, -320.67949999999996] |
| 1000.0–2000.0 | stalls | commit_gap_ms | 3 | 0 | -1935.1650135746847 | [-10877.386448151887, 7007.056421002518] | [-6006.2593328766525, 826.8041249830276] |

## Pilot eligibility

Zero observed spurious elections in a short pilot is not proof of long-term stability. Require every scheduled cell to finish with recovery, both stable windows, history checks, no read mismatch and zero timer firings in those windows. Both settings are always retained.

- 150.0–300.0 ms: eligible=False; cells=18.
- 1000.0–2000.0 ms: eligible=False; cells=18.

Smallest tested eligible range: none; no setting selected.

## N=5 observed versus predicted

| Arm | Predicted recovery | Recovered / attempted | Measured | Disagreements |
| --- | --- | --- | ---: | ---: |

Arm B has no reported mean gap or interval. Phase-level gaps for other arms are in trials.csv; each gap brackets its named intervention, from the preceding verified completion to the first verified transaction begun after that intervention. A missing completion gives a null gap.

## Anomalies requiring review

- 150-300-peer-pooled-stalls-block-1: status=measured; error=None; matches_prediction=True; spurious=3; cleanup_error=None; cleanup_escalations=[]. Inspect raw snapshots, events and diagnostic logs.
- 150-300-peer-fresh-delay-block-1: status=measured; error=None; matches_prediction=False; spurious=0; cleanup_error=None; cleanup_escalations=[]. Inspect raw snapshots, events and diagnostic logs.
- 150-300-peer-fresh-stalls-block-1: status=measured; error=None; matches_prediction=False; spurious=0; cleanup_error=None; cleanup_escalations=[]. Inspect raw snapshots, events and diagnostic logs.
- 150-300-peer-fresh-baseline-block-1: status=measured; error=None; matches_prediction=True; spurious=5; cleanup_error=None; cleanup_escalations=[]. Inspect raw snapshots, events and diagnostic logs.
- 1000-2000-peer-fresh-delay-block-1: status=measured; error=None; matches_prediction=False; spurious=0; cleanup_error=None; cleanup_escalations=[]. Inspect raw snapshots, events and diagnostic logs.
- 150-300-peer-pooled-stalls-block-2: status=measured; error=None; matches_prediction=True; spurious=10; cleanup_error=None; cleanup_escalations=[]. Inspect raw snapshots, events and diagnostic logs.
- 150-300-peer-fresh-delay-block-2: status=measured; error=None; matches_prediction=False; spurious=0; cleanup_error=None; cleanup_escalations=[]. Inspect raw snapshots, events and diagnostic logs.
- 150-300-peer-fresh-stalls-block-2: status=measured; error=None; matches_prediction=False; spurious=0; cleanup_error=None; cleanup_escalations=[]. Inspect raw snapshots, events and diagnostic logs.
- 150-300-peer-fresh-baseline-block-2: status=measured; error=None; matches_prediction=True; spurious=2; cleanup_error=None; cleanup_escalations=[{'node': 'B', 'forced_cleanup': True}]. Inspect raw snapshots, events and diagnostic logs.
- 150-300-peer-pooled-stalls-block-3: status=measured; error=None; matches_prediction=True; spurious=3; cleanup_error=None; cleanup_escalations=[]. Inspect raw snapshots, events and diagnostic logs.
- 150-300-peer-fresh-stalls-block-3: status=measured; error=None; matches_prediction=False; spurious=0; cleanup_error=None; cleanup_escalations=[]. Inspect raw snapshots, events and diagnostic logs.
- 150-300-peer-fresh-delay-block-3: status=measured; error=None; matches_prediction=False; spurious=0; cleanup_error=None; cleanup_escalations=[]. Inspect raw snapshots, events and diagnostic logs.
- 150-300-peer-fresh-baseline-block-3: status=error; error=OSError: [Errno 24] Too many open files: '/var/folders/t8/rhy49qyj5fq_4p2ck70tb5rw0000gn/T/raft-evaluation-state-4pqdmtj6/B/status.json'; matches_prediction=None; spurious=0; cleanup_error=None; cleanup_escalations=[{'node': 'B', 'forced_cleanup': True}]. Inspect raw snapshots, events and diagnostic logs.

Limitations: single host; uncontrolled background load; thermal throttling unmeasured; opaque chunk-delay/stall relay, not packet loss; fixed per-node/block timeouts (not redraws per reset); equal draws do not eliminate differences in last-heartbeat phase or host scheduling; configured cadence is a wait after each completed replication round, not a guaranteed heartbeat interval; SIGKILL failures test process loss, not power-loss durability; controller routes using local snapshots; no automatic retries/replacement trials. Read mismatches and failed history checks invalidate safety claims.

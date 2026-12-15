# Randomized baseline confidence intervals

15 trials per profile. Independent resampling units are configuration trials. Intervals are deterministic 95% percentile bootstrap intervals for the mean of trial-level metrics, using 10,000 resamples. Latency rows average within-trial percentiles. They are not percentiles of pooled latency samples. Pairwise differences match profiles by trial block. These intervals quantify run variation on this host and do not remove model, workload or platform limitations.

| Profile | Concurrency | Metric | Mean | 95% interval |
| --- | ---: | --- | ---: | --- |
| classical | 1 | kv_operations_per_second | 48.956 | [47.630, 50.372] |
| classical | 1 | p50_ms | 40.149 | [39.316, 40.848] |
| classical | 1 | p95_ms | 45.856 | [43.343, 48.757] |
| classical | 1 | p99_ms | 58.759 | [51.218, 67.677] |
| classical | 8 | kv_operations_per_second | 89.791 | [85.918, 94.203] |
| classical | 8 | p50_ms | 177.252 | [169.445, 183.944] |
| classical | 8 | p95_ms | 202.132 | [190.742, 212.937] |
| classical | 8 | p99_ms | 244.360 | [218.370, 275.636] |
| classical | — | trial TLS median ms | 2.332 | [2.081, 2.568] |
| hybrid-preferred | 1 | kv_operations_per_second | 48.590 | [47.871, 49.421] |
| hybrid-preferred | 1 | p50_ms | 40.743 | [40.216, 41.148] |
| hybrid-preferred | 1 | p95_ms | 45.206 | [43.816, 46.601] |
| hybrid-preferred | 1 | p99_ms | 54.042 | [49.807, 59.151] |
| hybrid-preferred | 8 | kv_operations_per_second | 86.036 | [81.483, 90.623] |
| hybrid-preferred | 8 | p50_ms | 180.393 | [174.165, 185.775] |
| hybrid-preferred | 8 | p95_ms | 237.107 | [204.102, 289.417] |
| hybrid-preferred | 8 | p99_ms | 322.782 | [233.049, 438.990] |
| hybrid-preferred | — | trial TLS median ms | 2.624 | [2.363, 2.870] |
| policy | 1 | kv_operations_per_second | 48.928 | [47.911, 50.078] |
| policy | 1 | p50_ms | 40.531 | [39.768, 41.152] |
| policy | 1 | p95_ms | 44.471 | [43.034, 45.826] |
| policy | 1 | p99_ms | 50.918 | [46.995, 55.859] |
| policy | 8 | kv_operations_per_second | 89.974 | [86.144, 94.370] |
| policy | 8 | p50_ms | 177.083 | [169.692, 183.432] |
| policy | 8 | p95_ms | 203.762 | [189.840, 219.803] |
| policy | 8 | p99_ms | 238.475 | [208.778, 280.751] |
| policy | — | trial TLS median ms | 2.558 | [2.274, 2.824] |

## Paired policy minus classical differences

| Concurrency | Metric | Mean difference | 95% interval |
| ---: | --- | ---: | --- |
| 1 | kv_operations_per_second | -0.028 | [-1.080, 0.941] |
| 1 | p50_ms | 0.383 | [-0.035, 0.888] |
| 1 | p95_ms | -1.385 | [-4.025, 1.040] |
| 1 | p99_ms | -7.841 | [-16.759, 0.926] |
| 8 | kv_operations_per_second | 0.182 | [-1.326, 1.308] |
| 8 | p50_ms | -0.169 | [-1.945, 1.591] |
| 8 | p95_ms | 1.630 | [-8.798, 16.811] |
| 8 | p99_ms | -5.885 | [-40.162, 42.606] |

93,141 transactions and 186,282 KV operations completed without workload errors.

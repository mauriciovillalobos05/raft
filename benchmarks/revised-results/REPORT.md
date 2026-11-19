# PQC benchmark results

Measured with real three-node Raft RPC and separate TLS contexts.

Each transaction writes a 1 KiB value, waits for majority commit, then reads it back. Both KV operations are counted.
Replication is driven every 10 ms for all profiles; production timers and consensus code are unchanged.
CPU is whole-process CPU (three nodes plus load generator). TLS record bytes exclude TCP/IP and the evidence preface.

| Profile | Concurrency | Trials | KV ops/s (mean) | Transaction p50 ms (mean) | p95 ms (mean) | p99 ms (mean) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| classical | 1 | 15 | 48.96 | 40.15 | 45.86 | 58.76 |
| classical | 8 | 15 | 89.79 | 177.25 | 202.13 | 244.36 |
| hybrid-preferred | 1 | 15 | 48.59 | 40.74 | 45.21 | 54.04 |
| hybrid-preferred | 8 | 15 | 86.04 | 180.39 | 237.11 | 322.78 |
| policy | 1 | 15 | 48.93 | 40.53 | 44.47 | 50.92 |
| policy | 8 | 15 | 89.97 | 177.08 | 203.76 | 238.47 |

| Profile | Connection-ready p50 ms | TLS handshake p50 ms | Mean process CPU ms/connection | Mean TLS record bytes/connection | Election ms (mean) |
| --- | ---: | ---: | ---: | ---: | ---: |
| classical | 3.594 | 2.611 | 3.193 | 4613 | 14.629 |
| hybrid-preferred | 3.839 | 2.854 | 3.512 | 6923 | 18.330 |
| policy | 3.857 | 2.861 | 3.571 | 6923 | 15.786 |

Counters below are endpoint observations (dialed and accepted sides), not unique connections.

| Profile | Accepted observations | Fallback observations | Required-class rejections | Anomalies | Failed transactions |
| --- | ---: | ---: | ---: | ---: | ---: |
| classical | 201478 | 0 | 0 | 0 | 0 |
| hybrid-preferred | 197050 | 0 | 0 | 0 | 0 |
| policy | 201746 | 0 | 0 | 0 | 0 |

| Profile | Direct-path claim statuses | HTTP-path claim statuses |
| --- | --- | --- |
| classical | partial | partial |
| hybrid-preferred | partial | partial |
| policy | hybrid-verified | partial |

Runtime: `{"python": "3.14.4", "openssl": "OpenSSL 3.6.3 9 Jun 2026", "platform": "macOS-26.6.2-arm64-arm-64bit-Mach-O"}`.

Raw per-trial JSON contains every latency sample, counters, requirements and window-scoped claim reports. See raw.csv for the trial table.
Classical and hybrid-preferred profiles cannot earn hybrid-verified value-path claims: those classes were not hybrid-required.
Policy claims additionally require matched hybrid evidence across the full configured topology; HTTP paths remain partial due to the browser exception.
Exclusions: classical certificate authentication, browser HTTPS/WSS, and stored data. These measurements do not establish post-quantum authentication.

Trial-level uncertainty estimates are in [Confidence intervals](CONFIDENCE_INTERVALS.md).

# QNX-TrustBoundary — Native Security Overhead Report (X09)

- **Timestamp (UTC):** `2026-12-14T07:51:59Z`
- **Target:** `QNX noname 8.0.0 2026/10/30-09:10:05EDT x86pc x86_64` (2-vCPU QEMU/KVM, `ClockCycles()` / `SYSPAGE_ENTRY(qtime)->cycles_per_sec`)
- **Methodology:** Equivalent authorized Operator (`uid=1003`, `O_RDWR`) calls across Stages A, B, and C; 3 independent trials in alternating orders (`A-B-C`, `C-A-B`, `B-C-A`), 25 warmup iterations + 200 measured samples per trial (`N=600` per stage per operation). Raw samples preserved in `evidence/benchmark_samples.csv`.

| Operation | Stage | N | P50 (us) | P95 (us) | P99 (us) | Max (us) | Trial P50 Spread (us) | Delta vs A P50 (us) | Rel vs A (%) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `open_close` | Stage A | 600 | 187.899 | 858.966 | 1492.944 | 2688.712 | 334.704 | — | — |
| `open_close` | Stage B | 600 | 180.916 | 671.823 | 1390.559 | 9503.249 | 90.417 | -6.983 | -3.72% |
| `open_close` | Stage C | 600 | 206.335 | 862.280 | 1375.342 | 2051.435 | 367.538 | +18.436 | +9.81% |
| `telemetry` | Stage A | 600 | 5.745 | 118.912 | 486.295 | 1219.008 | 5.031 | — | — |
| `telemetry` | Stage B | 600 | 4.767 | 100.962 | 251.572 | 461.369 | 2.556 | -0.978 | -17.02% |
| `telemetry` | Stage C | 600 | 1460.888 | 2317.508 | 2934.045 | 3545.438 | 304.833 | +1455.143 | +25328.86% |
| `control` | Stage A | 600 | 1567.993 | 2895.626 | 3871.978 | 17463.562 | 271.414 | — | — |
| `control` | Stage B | 600 | 1626.552 | 3060.362 | 10083.600 | 12596.933 | 132.347 | +58.559 | +3.73% |
| `control` | Stage C | 600 | 1740.290 | 2810.853 | 3547.325 | 4887.306 | 183.771 | +172.297 | +10.99% |

## Measurement Limitations & Real-Time Caveats
- Measurements were captured on a 2-vCPU QEMU/KVM virtual machine running on Windows 11 / WSL2; host preemption and hypervisor scheduling introduce tail jitter.
- Observed `Max (us)` is **not** a proven Worst-Case Execution Time (WCET) and does not establish physical hardware timing guarantees.
- Stage C adds a `ConnectClientInfoExt()` + `ClientInfoExtFree()` kernel call and bounds checks per `devctl()`; on QEMU/KVM the absolute P50 difference is typically single-digit microseconds and can overlap with VM scheduling noise.

## Empirical Root-Cause Insight (Real-Time Trade-Off)
- **`open_close` (`187.9 us` -> `206.3 us`):** Mount-point policy (`secpol_resmgr_attach()`) runs at attach time; per-open delta (`+18.4 us`) is small relative to QEMU trial spread (`367.5 us`).
- **`control` (`1,568.0 us` -> `1,740.3 us`, `+10.99%`):** All three stages emit a synchronous `[AUDIT]` `fprintf(stderr)+fflush(stderr)` line on `CONTROL`, so the incremental cost of `ConnectClientInfoExt()` + `ClientInfoExtFree()` + bounds/range validation is bounded (`+172.3 us` P50 under QEMU/KVM).
- **`telemetry` (`5.7 us` in A / `4.8 us` in B -> `1,460.9 us` in C):** Stage C logged a synchronous `fprintf(stderr)+fflush(stderr)` line on every allowed read-only `TELEMETRY` call, whereas Stages A and B did not. This empirically demonstrates a key QNX real-time engineering rule: **keep synchronous `stderr` audit I/O off the hot path of high-frequency allowed telemetry reads** (log denials/control mutations or route high-rate telemetry to asynchronous `slog2` ring buffers).

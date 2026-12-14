# QNX TrustBoundary: Beyond 100 — Excellence Implementation Plan

- **Branch:** `feat/x04-x10-excellence-upgrade` (branched from verified `v1.0.0` @ `1f34d90de480113ec65e350a59e6009c9c0b7936`)
- **Created (UTC):** `2026-12-14T07:44:32Z`
- **Target:** Extend verified `X01`–`X03` with `X04`–`X10` without modifying Mizan Engine or weakening production protections.

## Implementation Order & Dependencies
1. **Phase 0 — Baseline Audit & Protection:** Verify `127.0.0.1:2223`, Mizan isolation, `v1.0.0` baseline tests, branch `feat/x04-x10-excellence-upgrade`, and prepare `validation/LEARNER_PROTOCOL.md` early.
2. **X06 — Mutation-Proven Security (9 pts):** Implement `tests/run_security_mutations.py` with 5 targeted single-fault mutations against isolated temporary copies of Stage C, compile natively with `qcc`, deploy to disposable QNX target, verify detection by behavioral tests, restore and verify original SHA-256 hashes, emit `evidence/mutation_results.json` and `evidence/mutation_report.md`.
3. **X09 — Security Cost & Real-Time Awareness (5 pts):** Implement native QNX `ClockCycles()` benchmark `benchmarks/trustlab_bench.c` comparing equivalent authorized `Operator (1003)` operations across Stage A, Stage B, Stage C (alternating stage order, warmup, 3 trials × 200 samples), emit raw samples (`evidence/benchmark_raw_samples.json`, `evidence/benchmark_samples.csv`), unit-tested stats analyzer (`benchmarks/analyze_benchmark.py`, `tests/test_host_benchmark_stats.py`), SVG chart, and `evidence/security_overhead_report.md`.
4. **X08 — Real-World Transferability Pack (7 pts):** Document 4 compact industry adaptations (`automotive`, `medical`, `industrial`, `robotics`) + `adaptations/MIGRATION_CHECKLIST.md`, and compile/deploy/verify `adaptations/industrial_plc/` (`/dev/plc_mock`) natively on QNX 8.0.
5. **X05 + X04 + X10 — Interactive Decision Lab, Zero-Friction Entry Paths & Evidence-First Judge Experience (21 pts):**
   - Generate `evidence/playground_dataset.json` directly from native QNX evidence and `evidence/claim_registry.json` (15 claims -> source, evidence, repro command, revision, limitations).
   - Build downloadable sanitized bundle `docs/downloads/qnx-trustboundary-evidence-bundle.tar.gz`.
   - Upgrade `scripts/build_site.py` -> `docs/index.html` (Path A 60-Second Discovery + Path C 55-Minute Native Codelab), `docs/playground.html` (X05 Interactive Trust Boundary Playground with Prediction Mode & 3 reasoning challenges), and `docs/judge-walkthrough.html` (Path B 5-Minute Interactive Experience + X10 Claim Registry + Evidence Bundle).
   - Add `tests/test_host_decision_lab.py` to verify decision logic and dataset provenance consistency.
6. **X07 — Independent Learner Validation (8 pts) & Competitor Differentiation Audit:** Complete clean-session reproducibility walkthrough (`validation/LEARNER_FINDINGS.md`, honestly marking human learner validation pending) and evidence-backed `COMPETITIVE_DIFFERENTIATION.md`.
7. **Final Regression, Browser Audit, CI, Merge & Release `v1.1.0`:** Run all native, mutation, benchmark, adaptation, challenge, and host tests; verify `claat`, desktop & mobile GitHub Pages, `v1.1.0` release (preserving `v1.0.0`), upstream PR `#152` status, `EXCELLENCE_SCORECARD.md`, `FINAL_EXCELLENCE_REPORT.md`, and Mizan Engine non-interference.

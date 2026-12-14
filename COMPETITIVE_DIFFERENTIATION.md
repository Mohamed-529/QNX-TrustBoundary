# Competitive Differentiation Audit (QNX Global Hackathon Codelabs)

**Audit Date (UTC):** `2026-12-14T07:55:33Z`  
**Reviewed Public Sources:** Official `qnx/codelabs` repository (`github.com/qnx/codelabs`, including recent hackathon PRs `#147`–`#151`), public descriptions of **FaultLab** (QNX message-passing `TimerTimeout` fault-injection tutorial), **DeadlineScope** (QNX 8.0 scheduling/deadline quality gate), and search results for **Tiktik** (no public QNX codelab repository located in reviewed search results).

> **Classification Standard:** Strictly `VERIFIED PRESENT`, `NOT FOUND IN REVIEWED MATERIAL`, `UNKNOWN`, or `NOT APPLICABLE`. An absence in reviewed summaries does not prove a competitor lacks a feature in private or unreviewed files.

| Winning Factor | QNX-TrustBoundary (This Project) | `qnx/codelabs` Recent PRs (`#147`–`#151`) | FaultLab (Reviewed Summaries) | DeadlineScope (Reviewed Summaries) | Tiktik (Reviewed Search) |
|---|---|---|---|---|---|
| **X01 — Visible Before/After Transformation** | **VERIFIED PRESENT** (Stage A -> B -> C) | **UNKNOWN** (varies by PR) | **VERIFIED PRESENT** (fault injection pass/fail) | **VERIFIED PRESENT** (deadline miss detection) | **UNKNOWN** |
| **X02 — Reusable Native QNX C Template** | **VERIFIED PRESENT** (`template/secure_resmgr_template.c`) | **VERIFIED PRESENT** (in several PRs) | **VERIFIED PRESENT** (`TimerTimeout` pattern) | **UNKNOWN** | **UNKNOWN** |
| **X03 — Complete End-to-End 55m Journey** | **VERIFIED PRESENT** (8 modules, CLaaT `ok`) | **VERIFIED PRESENT** (CLaaT Markdown PRs) | **VERIFIED PRESENT** (companion codelab) | **UNKNOWN** | **UNKNOWN** |
| **X04 — 3 Zero-Friction Entry Paths (60s / 5m / 55m)** | **VERIFIED PRESENT** (`index.html`, `judge-walkthrough.html`, `playground.html`) | **NOT FOUND IN REVIEWED MATERIAL** | **NOT FOUND IN REVIEWED MATERIAL** | **NOT FOUND IN REVIEWED MATERIAL** | **UNKNOWN** |
| **X05 — Evidence-Backed Interactive Decision Playground** | **VERIFIED PRESENT** (`playground.html` + `playground_dataset.json`, Prediction Mode) | **NOT FOUND IN REVIEWED MATERIAL** | **NOT FOUND IN REVIEWED MATERIAL** | **NOT FOUND IN REVIEWED MATERIAL** | **UNKNOWN** |
| **X06 — Native QNX Security Mutation Testing (5/5)** | **VERIFIED PRESENT** (`tests/run_security_mutations.py`, `5/5` killed) | **NOT FOUND IN REVIEWED MATERIAL** | **NOT APPLICABLE** (timing fault injection, not secpol mutation) | **NOT APPLICABLE** | **UNKNOWN** |
| **X07 — Learner Validation Protocol & Audit** | **VERIFIED PRESENT** (Protocol + cold-run; human session pending) | **NOT FOUND IN REVIEWED MATERIAL** | **NOT FOUND IN REVIEWED MATERIAL** | **NOT FOUND IN REVIEWED MATERIAL** | **UNKNOWN** |
| **X08 — 4 Industry Adaptations + 1 Natively Verified** | **VERIFIED PRESENT** (`adaptations/`, `/dev/plc_mock` `6/6` native) | **NOT FOUND IN REVIEWED MATERIAL** | **UNKNOWN** | **UNKNOWN** | **UNKNOWN** |
| **X09 — Native `ClockCycles()` Security Overhead Study** | **VERIFIED PRESENT** (`N=5,400` samples, CSV/JSON/SVG, stderr insight) | **NOT FOUND IN REVIEWED MATERIAL** | **VERIFIED PRESENT** (response-time clock measurement) | **VERIFIED PRESENT** (trace latency measurement) | **UNKNOWN** |
| **X10 — Machine-Readable Claim Registry + Evidence Bundle** | **VERIFIED PRESENT** (`claim_registry.json` + `.tar.gz` + `MANIFEST.sha256`) | **NOT FOUND IN REVIEWED MATERIAL** | **NOT FOUND IN REVIEWED MATERIAL** | **NOT FOUND IN REVIEWED MATERIAL** | **UNKNOWN** |

## Summary of Verified Differentiation
Within reviewed public material, **QNX-TrustBoundary** is distinguished by combining **two-layer QNX 8.0 resource-manager security** (`secpol_resmgr_attach` + `ConnectClientInfoExt` + `ocb->ioflag`) with **native security mutation testing (`5/5`)**, an **evidence-backed browser Decision Playground** that separates recorded native QNX outputs from modeled combinations, a **natively verified industrial PLC adaptation**, an **empirical `ClockCycles()` security overhead study**, and a **downloadable SHA-256-verified judge evidence bundle**.

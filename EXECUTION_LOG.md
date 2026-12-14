# QNX-TrustBoundary — Execution Log

Started: `2026-12-14T06:59:01Z`  
Mizan Engine Baseline: `feat/stitch-workstation-showcase` @ `3df3452dacf33aa404f0798da51d652c3ba2cb6b` (`git status` clean)  
Mizan Disk Image SHA-256: `a2a3f8e22519f2a69a4cdf17ed1537b48a661e575712f7d603a67518eefaa63d` (`157135360` bytes)  
Isolated Target: `QNX noname 8.0.0 x86pc x86_64` at `127.0.0.1:2223` (`QEMU_PID=657`)

---

## Phase 0 — Re-Validation
- Checked `ENVIRONMENT_REPORT.md`, `Makefile`, `src/`, `clients/`, `policies/`, `tests/`, `scripts/`, `evidence/`.
- Confirmed isolated QNX 8.0 target healthy on `127.0.0.1:2223`, Mizan disk SHA-256 intact, and `Mohamed-529` GitHub credential (`repo`, `workflow`, `gist` scopes) available via `git credential fill`.

## Phase 1.1 — Audit of Existing Feasibility Probes
1. `src/tb_resmgr_probe.c`:
   - **Finding 1 (Payload framing):** `io_devctl_probe` copied `sizeof(req)` from `_DEVCTL_DATA(msg->i)` without verifying `ctp->info.srcmsglen`, `msg->i.nbytes`, or `ctp->info.dstmsglen` (`EINVAL` missing for truncated/oversized payloads).
   - **Finding 2 (Value & ABI bounds):** No `abi_version`, `flags`, or `target_rpm` range checks.
   - **Finding 3 (Open-mode enforcement):** Stage 3 checked `client_uid == TB_UID_OPERATOR`, allowing Operator on an `O_RDONLY` fd to invoke `DCMD_TB_ACTUATE_MOCK`; must enforce `(ocb->ioflag & _IO_FLAG_WR) != 0`.
   - **Finding 4 (Teaching separation & fail-closed policy):** Single binary with `--mode`; needs three cleanly diffable stages (`stage_a_legacy`, `stage_b_policy`, `stage_c_hardened`) where Stage C fails closed if `perms_set == false`.
   - **Finding 5 (Concurrency & lifetime):** Shared `g_state` lacked `pthread_mutex_t`; `ConnectClientInfoExt` / `ClientInfoExtFree` was balanced on Stage 3 path and must be encapsulated cleanly.

## Phases 1–3 — Native Implementation, Two-Layer Migration & Verification Suite
- Implemented modular C11 codebase: `include/trustlab_protocol.h`, `src/trustlab_state.{h,c}`, `src/trustlab_auth.{h,c}`, `src/stage_a_legacy.c`, `src/stage_b_policy.c`, `src/stage_c_hardened.c`, `clients/trustlab_client.c`, `template/secure_resmgr_template.c`, `template/device_policy.secpol`.
- Compiled all 6 binaries + 2 policies (`policies/trustlab.secpol`, `policies/nonmatching.secpol`) with `-std=c11 -Wall -Wextra -Werror -Wpedantic -Wformat=2 -Wshadow -Wpointer-arith -Wstrict-prototypes -Wmissing-prototypes -O2` -> **0 warnings**.
- Discovered and handled QNX `libc` `devctl()` translation of server `ENOSYS` -> `ENOTTY` (`errno=25`) in `trustlab_client.c`.
- Executed `tests/run_verification_suite.py` on live `127.0.0.1:2223`: **34/34 PASSED** (`evidence/verification_results.json`, `evidence/verification_report.md`, `evidence/junit.xml`, `evidence/MANIFEST.sha256`).

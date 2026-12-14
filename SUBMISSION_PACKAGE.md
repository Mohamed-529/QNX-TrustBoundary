# QNX Global Hackathon — Best Codelab Submission Package

*(Associated with our eligible **Mizan Engine** hackathon entry; this codelab teaches an independent QNX 8.0 security engineering workflow without modifying Mizan Engine.)*

## 1. Submission Metadata
- **Final Codelab Title:** The Invisible Trust Boundary: Build, Break, Migrate and Secure a QNX 8.0 Resource Manager
- **Tagline:** Opening a device should not mean trusting every command.
- **Short Description (Devpost Tagline / Summary):**
  Learn how to migrate an overly permissive QNX 8.0 resource manager to a two-layer least-privilege architecture using `secpol_resmgr_attach()`, mount-point security policy, and kernel-attested `ConnectClientInfoExt()` command authorization.
- **Public Tutorial URL (Codelab Website):** https://mohamed-529.github.io/QNX-TrustBoundary/
- **Interactive Trust Boundary Playground URL:** https://mohamed-529.github.io/QNX-TrustBoundary/playground.html
- **5-Minute Judge Walkthrough & Claim Registry URL:** https://mohamed-529.github.io/QNX-TrustBoundary/judge-walkthrough.html
- **Public Source Repository URL:** https://github.com/Mohamed-529/QNX-TrustBoundary
- **Versioned Release URL:** https://github.com/Mohamed-529/QNX-TrustBoundary/releases/tag/v1.1.0
- **Official `qnx/codelabs` Contribution PR:** https://github.com/qnx/codelabs/pull/152 *(Status: Open / Submitted — awaiting upstream maintainer review)*

## 2. Full Submission Description
A client having permission to `open()` a QNX device node does not mean it should be authorized to execute every custom `devctl()` command. **The Invisible Trust Boundary** guides QNX 8.0 developers through a concrete, reproducible three-stage transformation of a mock resource manager (`/dev/trustlab`):

1. **Stage A — Legacy (`src/stage_a_legacy.c`):** Uses traditional `resmgr_attach()` (`0666`) and trusts client-supplied payload fields (`claimed_uid`), letting an unprivileged Guest (`1001`) or Observer (`1002`) mutate device state over an `O_RDONLY` file descriptor.
2. **Stage B — Policy-Only Migration (`src/stage_b_policy.c`):** Migrates to `secpol_resmgr_attach()` with `IOFUNC_PC_ACL` and a mount-point-only policy (`policies/trustlab.secpol`) compiled via `secpolcompile`. Guest (`1001`) is blocked at `open()` (`EACCES`), **yet Observer (`1002`) can still send mutating `devctl()` commands over its `O_RDONLY` handle**—exposing why Layer 1 alone is insufficient.
3. **Stage C — Fully Hardened (`src/stage_c_hardened.c`):** Fails closed if `perms_set == false`, queries kernel-attested caller identity via `ConnectClientInfoExt()` / `ClientInfoExtFree()`, enforces deny-by-default per-command + `ocb->ioflag` authorization, validates `srcmsglen`/`dstmsglen`/ABI/RPM bounds, and emits sanitized `[AUDIT]` logs.

Learners finish by solving an independent parameter-tiered authorization challenge (`DCMD_TRUSTLAB_SELF_TEST`, `challenge/CHALLENGE.md`) and adopting the reusable starter template (`template/secure_resmgr_template.c`).

## 3. Native Evidence Summary (Recorded QNX 8.0.0 Execution)
- **Target:** `QNX noname 8.0.0 2026/10/30-09:10:05EDT x86pc x86_64` (`127.0.0.1:2223` QEMU/KVM)
- **Compiler:** `qcc` `12.2.0,gcc_ntox86_64` (`-std=c11 -Wall -Wextra -Werror -Wpedantic`, `0` warnings)
- **Native Verification Suite (`tests/run_verification_suite.py`):** **34/34 PASSED** (`evidence/verification_report.md`, `evidence/verification_results.json`, `evidence/junit.xml`)
- **Challenge Reference Verification (`challenge/solution/verify_challenge.sh`):** **6/6 PASSED** (`evidence/challenge_verification.txt`)
- **Clean Cold-Run from GitHub Clone (`/tmp/coldrun-trustboundary`):** **35 seconds total** (`clone=1s`, `build=1s`, `34/34` native suite `26s`, `6/6` challenge `5s`, `7/7` host tests `<1s`, cleanup `1s`)

## 4. Technical Stack, Learning Objectives & QNX APIs
- **Technical Stack:** C11, QNX SDP 8.0 (`qcc`, `secpolcompile`, `libsecpol`), QEMU/KVM `8.2.2`, Python 3, GitHub Actions, GitHub Pages.
- **Learning Objectives:**
  - Identify why `open()` permissions do not authorize individual `devctl()` commands.
  - Migrate `resmgr_attach()` to `secpol_resmgr_attach()` with `IOFUNC_PC_ACL` and fail-closed `perms_set` verification.
  - Enforce kernel-attested per-command and open-mode (`ocb->ioflag`) authorization using `ConnectClientInfoExt()` / `ClientInfoExtFree()`.
  - Validate `devctl()` message bounds and ABI invariants without mutating state on invalid inputs.
- **QNX-Specific APIs:** `secpol_resmgr_attach()`, `secpolcompile`, `IOFUNC_PC_ACL`, `resmgr_attach()`, `iofunc_attr_init()`, `iofunc_devctl_default()`, `ConnectClientInfoExt()`, `ClientInfoExtFree()`, `on -u`.

## 5. Known Limitations
- Verified on QNX 8.0.0 `x86_64` under QEMU/KVM (not physical ARM64 hardware).
- Uses mount-point-only security policy (`mount_point`) without system-wide MAC type-transition enforcement (`secpolpush`).
- GitHub-hosted CI validates host hygiene, C source safety, link integrity, and static site parity; native QNX execution requires an isolated QNX 8.0 target.

## 6. Suggested Screenshots & Judge Walkthrough
1. **Desktop Codelab Module 4** showing both inline SVG diagrams (`04-stage-c-two-layer-defense.svg` & `05-auth-decision-flowchart.svg`).
2. **5-Minute Judge Walkthrough** (`judge-walkthrough.html`) showing the 3-stage comparison table.
3. **Terminal / Evidence Diff** showing Stage B `O_RDONLY` bypass vs Stage C `EBADF`/`EPERM` denial.

## 7. Submission Checklist
- [x] Public tutorial URL live without authentication (`https://mohamed-529.github.io/QNX-TrustBoundary/`)
- [x] Public GitHub repository live (`https://github.com/Mohamed-529/QNX-TrustBoundary`)
- [x] Official `qnx/codelabs` PR submitted (`https://github.com/qnx/codelabs/pull/152`)
- [x] Versioned release `v1.0.0` published (`0` proprietary QNX SDK artifacts)
- [x] Mizan Engine repository and VM disk untouched (`G30`)

# Five-Minute Judge Walkthrough — The Invisible Trust Boundary

> **Important:** All QNX 8.0 terminal outputs, audit logs, and test counts shown in this walkthrough are **recorded evidence** from genuine native QNX 8.0.0 (`x86_64` QEMU/KVM) execution (`evidence/verification_results.json`), so judges can evaluate the complete engineering depth without installing QNX SDP 8.0.

## 1. The Problem (30 seconds)
Opening a QNX device node (`/dev/trustlab`) does **not** mean the client should be trusted with every custom `devctl()` command. Legacy resource managers using `resmgr_attach()` often expose permissive device nodes (`0666`) and execute `io_devctl()` handlers without verifying either the caller's QNX kernel credentials or the file descriptor's open mode (`O_RDONLY` vs `O_RDWR`).

## 2. Two-Layer QNX 8.0 Architecture (60 seconds)
`QNX-TrustBoundary` teaches developers a progressive migration across three diffable native C11 stages:

| Stage | Attachment | Command Auth | Observed Result on QNX 8.0 (Recorded) |
|---|---|---|---|
| **Stage A (Legacy)** | `resmgr_attach()` (`0666`, `0:0`) | None (`claimed_uid` trusted) | Guest (`1001`) opens `O_RDONLY` and sets `rpm=3100` (`claimed_uid=1003`) |
| **Stage B (Policy Only)** | `secpol_resmgr_attach()` + `trustlab.secpol` | None (`io_devctl` unprotected) | Guest (`1001`) blocked (`EACCES`); **Observer (`1002`) still sets `rpm=2800` over `O_RDONLY`** |
| **Stage C (Hardened)** | `secpol_resmgr_attach()` + `0600` fail-closed | `ConnectClientInfoExt()` + `ocb->ioflag` + bounds | Observer `CONTROL` denied (`EBADF`); spoofed UID ignored; Operator `O_RDWR` `OK` |

## 3. Native QNX 8.0 APIs Used
- **Layer 1 (Device Access):** `secpolcompile`, `secpol_resmgr_attach()`, `IOFUNC_PC_ACL`, `mount_point 1003:1003 { rw------- u:1002:r } /dev/trustlab;` (mount-point-only policy — no `secpolpush` needed).
- **Layer 2 (Command Authorization):** `ConnectClientInfoExt(ctp->info.scoid, &cinfo, _NTO_CLIENTINFO_GETGROUPS)`, `ClientInfoExtFree(&cinfo)`, `ocb->ioflag & _IO_FLAG_WR`, and `ctp->info.srcmsglen` / `dstmsglen` framing checks.

## 4. Recorded Evidence Highlights (`34/34 PASSED`)
- **Stage C Fail-Closed:** Missing or non-matching policy -> `[AUDIT] stage=C decision=FATAL ... reason=security_policy_missing_or_nonmatching` (exits `3`, `/dev/trustlab` absent).
- **Spoofed Identity Rejected:** Observer (`1002`) passing `--claim-role operator --claim-uid 1003` -> `CMD_DENIED` (`rc=9`), `setpoint_rpm` preserved.
- **Malformed Payloads Rejected:** `truncated`, `bad_version`, `bad_rpm`, `bad_flags` (`EINVAL=22`), `unknown_cmd` (`ENOTTY=25`).
- **Learner Challenge (`DCMD_TRUSTLAB_SELF_TEST`):** Parameter-tiered `QUICK` (`Observer`/`Operator` `O_RDONLY`) vs `DEEP` (`Operator` `O_RDWR` only) verified `6/6` on QNX 8.0 (`evidence/challenge_verification.txt`).

## 5. Five-Command Reproduction (With QNX SDP 8.0 + QEMU)
```bash
git clone https://github.com/Mohamed-529/QNX-TrustBoundary.git && cd QNX-TrustBoundary
./scripts/start_target.sh
source /opt/qnx/qnx800/qnxsdp-env.sh && make clean all
python3 tests/run_verification_suite.py
./scripts/reset_target.sh
```

# QNX-TrustBoundary — Security Mutation Verification Report (X06)

- **Timestamp (UTC):** `2026-12-14T07:49:36Z`
- **Mutation Detection Score:** **5/5 DETECTED** *(native QNX 8.0 execution on isolated target `127.0.0.1:2223`)*
- **Original Source SHA-256 Hashes Intact:** `True`
- **Post-Restoration Native Suite (`34/34`):** `PASS`

| Mutation ID | Targeted Protection | Hardened Baseline | Mutated Variant | Status | Isolation Note |
|---|---|---|---|---|---|
| `M1_REMOVE_IDENTITY_CHECK` | Remove trusted identity enforcement for CONTROL/RESET | `CMD_DENIED (rc=1)` | `OK (rc=0)` | **DETECTED** | Uses isolated multi-writer ACL policy (u:1002:rw on /dev/trustlab_mut) so Layer 1 does not mask Layer 2 UID enforcement. |
| `M2_TRUST_CLAIMED_UID` | Replace kernel-attested euid with client-supplied claimed_uid | `CMD_DENIED (rc=1)` | `OK (rc=0)` | **DETECTED** | Observer (1002) opens /dev/trustlab_mut O_RDWR and spoofs claimed_uid=1003; hardened Stage C rejects with EPERM (1), mutant accepts. |
| `M3_DISABLE_PAYLOAD_VALIDATION` | Disable control payload bounds/ABI/RPM validation | `CMD_INVALID (rc=22)` | `OK (rc=0)` | **DETECTED** | Operator (1003) sends target_rpm=99999; hardened Stage C rejects with EINVAL (22), mutant accepts. |
| `M4_DISABLE_FAIL_CLOSED_POLICY` | Disable fail-closed policy enforcement when policy is absent | `FATAL (rc=3)` | `STAGE_C_READY (rc=0)` | **DETECTED** | With /proc/boot/secpol.bin removed, hardened Stage C exits fatal (no /dev/trustlab); mutant attaches /dev/trustlab with perms_set=false. |
| `M5_DISABLE_IOFLAG_CHECK` | Disable command open-mode (ocb->ioflag & _IO_FLAG_WR) validation | `CMD_DENIED (rc=9)` | `OK (rc=0)` | **DETECTED** | Operator (1003) sends CONTROL over O_RDONLY fd; hardened Stage C rejects with EBADF (9), mutant accepts. |

## Scope & Limitations
- Each mutant was compiled in an isolated temporary directory, deployed solely to `/data/trustboundary/mut_bin` on the disposable VM, and deleted immediately afterward.
- Mutation testing proves our behavioral test suite catches these five targeted regressions; it does not guarantee detection of arbitrary classes of logic bugs outside the mutated paths.

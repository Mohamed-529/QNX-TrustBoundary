# QNX-TrustBoundary — Environment Readiness & Feasibility Report

**Codelab Concept:** *The Invisible Trust Boundary: Build, Break, Migrate and Secure a QNX 8.0 Resource Manager*  
**Tagline:** *Opening a device should not mean trusting every command.*  
**Workspace:** `c:\Users\ADMIN\Downloads\QNX-TrustBoundary` (`/mnt/c/Users/ADMIN/Downloads/QNX-TrustBoundary`)  
**Status:** **READY FOR CODELAB IMPLEMENTATION (`15/15` Acceptance Gates PASS)**

---

## 1. Executive Summary & Feasibility Verdict

An independent, isolated QNX 8.0 native development, security-policy, and 3-role runtime verification environment has been provisioned and empirically verified without modifying or interfering with **Mizan Engine**.

All core technical mechanisms required for *The Invisible Trust Boundary* are verified against genuine QNX 8.0 execution:
- **Mount-point-only security policy (`mount_point`)** works without enabling a full system-wide MAC policy (`secpolpush`), using `secpolcompile` + `/proc/boot/secpol.bin` + `secpol_resmgr_attach()`.
- **Extended ACL mount-point rules** work cleanly when `iofunc_mount_t.conf` includes `IOFUNC_PC_ACL` (verified with `getfacl` and runtime open checks).
- **Per-client `devctl()` authorization** works using kernel-attested `ConnectClientInfoExt(ctp->info.scoid, &cinfo, _NTO_CLIENTINFO_GETGROUPS)` + `ClientInfoExtFree(&cinfo)`, rejecting spoofed client-supplied role fields (`claimed_role=999` denied with `EPERM`).
- **Three distinct non-root client identities** (`user1`=`1001` Guest, `user2`=`1002` Observer, `user3`=`1003` Operator) execute natively via `on -u <uid>:<gid>`.

---

## 2. Components Discovered, Installed, and Reused

| Component | Action | Exact Path / Version |
|---|---|---|
| Host OS & WSL2 | **Reused** | Windows 11 + WSL2 `Ubuntu-24.04` (`6.18.33.2-microsoft-standard-WSL2`, Intel Core i5-10310U `x86_64`, 8 CPUs, VT-x + `/dev/kvm`, 7.6 GiB RAM, 949 GiB free WSL disk) |
| QNX SDP 8.0 | **Reused (Phase B Skipped)** | `/opt/qnx/qnx800` (`qnxsdp-env.sh`), QNX Software Center at `/opt/qnx/qnxsoftwarecenter` |
| Native Compiler | **Reused** | `qcc` `12.2.0,gcc_ntox86_64` (default) & `gcc_ntoaarch64le` |
| Security Toolchain | **Reused** | `secpolcompile` (`/opt/qnx/qnx800/host/linux/x86_64/usr/bin/secpolcompile`), `secpol/secpol.h`, `libsecpol.so.1` |
| Virtualization | **Reused** | `qemu-system-x86_64` & `qemu-img` `8.2.2` (`/dev/kvm`) |
| Isolated Target Image | **Cloned & Isolated** | Immutable `chmod 444 /root/qnx-trustboundary-vm/base-qnx8.raw` + disposable `/root/qnx-trustboundary-vm/overlay-disposable.qcow2` (`clean_base` snapshot) |
| SSH Target Port | **Configured (Non-Conflicting)** | `127.0.0.1:2223` (`mac=52:54:00:32:10:b0`; Mizan ports `2222` and `8080` untouched) |
| Codelab Workspace | **Created** | `c:\Users\ADMIN\Downloads\QNX-TrustBoundary` (`src/`, `clients/`, `policies/`, `tests/`, `scripts/`, `evidence/`, `codelab/`, `build/`, `Makefile`, `README.md`, `.gitignore`) |
| Additional Packages | **None installed** | 100% of required SDK, compiler, secpol, and QEMU components were already present and functional |

---

## 3. Target Version, Architecture & Isolation Design

- **QNX Target `uname -a`:** `QNX noname 8.0.0 2026/10/30-09:10:05EDT x86pc x86_64`
- **Kernel:** `procnto-smp-instr` (`2.409 GHz` `cycles_per_sec=2408760292`)
- **Pre-configured Target Accounts:** `root:0:0`, `user1:1001:1001` (Guest), `user2:1002:1002` (Observer), `user3:1003:1003` (Operator)
- **Rollback Mechanism:** `base-qnx8.raw` is read-only (`chmod 444`); `overlay-disposable.qcow2` is backed by `base-qnx8.raw` with snapshot `clean_base` and can be wiped and recreated in <1 second via `scripts/reset_target.sh`.

---

## 4. Verification Commands & Sanitized Evidence

### 4.1 Native Compiler & Security Toolchain (`evidence/03_compiler_and_toolchain.txt`)
```bash
./scripts/verify_compiler.sh
./scripts/verify_secpol_toolchain.sh
```
- Compiled `src/env_probe.c` with `qcc -Vgcc_ntox86_64 -std=c11 -Wall -Wextra -Werror -O2 -lsecpol`.
- Target execution output:
  ```text
  ENV_PROBE_OK sysname=QNX release=8.0.0 machine=x86pc pid=880661 euid=0 cycles_per_sec=2408760292 probe_cycles=474310 default_secpol=absent
  ```
- Verified SDK header declarations:
  - `secpol/secpol.h:616`: `int secpol_resmgr_attach(secpol_file_t *handle__, struct _dispatch *dpp__, struct _resmgr_attr *attr__, const char *path__, enum _file_type file_type__, unsigned flags__, const struct _resmgr_connect_funcs *connect_funcs__, const struct _resmgr_io_funcs *io_funcs__, struct _iofunc_attr *iofunc_attr__, bool *perms_set__);`
  - `sys/neutrino.h:750-751`: `ConnectClientInfoExt()` / `ClientInfoExtFree()`
  - `sys/dispatch.h:100`: `resmgr_attach()`
  - `sys/iofunc.h:510,526,553`: `iofunc_attr_init()`, `iofunc_devctl()`, and deprecation of `iofunc_devctl_verify()` (*"directly validate that a client has proper permissions, on a DCMD by DCMD basis"*).

### 4.2 Mount-Point-Only Security Policy Feasibility (`evidence/04_policy_and_access_matrix.txt`)
Per installed QNX 8.0 documentation (`com.qnx.doc.security.system/topic/secpol_resmgr_attach.html` & `secpol_language.html`, and Migration Guide `com.qnx.doc.qnxsdp.migration/topic/security.html`):
- `mount_point` rules do not depend on caller types and can be compiled (`secpolcompile -o trust_probe.bin trust_probe.secpol`, `208` bytes) and symlinked at `/proc/boot/secpol.bin` **without** `secpolpush`.
- Setting `IOFUNC_PC_ACL` on `iofunc_mount_t.conf` enables extended ACLs (e.g. `mount_point 0:1003 { rw-rw---- u:1002:r } /dev/tb_probe_acl;`).
- `secpol_resmgr_attach()` applies policy-defined ownership/mode/ACLs at attach time, avoiding the startup race condition from external `waitfor` + `chmod`/`chown`/`setfacl` sequences documented in the QNX 8.0 Migration Guide.
- Without `/proc/boot/secpol.bin`, `secpol_resmgr_attach()` cleanly falls back to `resmgr_attach()` semantics (`main_perms_set=false acl_perms_set=false`).

### 4.3 Three-Stage & Three-Role Runtime Matrix (`tests/run_acceptance.sh`)

| Stage / Device | Client Identity | `open(O_RDONLY)` | `DCMD_TB_GET_TELEMETRY` | `DCMD_TB_ACTUATE_MOCK` (via `O_RDONLY`, spoofed role `999`) | `open(O_RDWR)` | `DCMD_TB_ACTUATE_MOCK` (via `O_RDWR`) |
|---|---|---|---|---|---|---|
| **Stage 1: Legacy** (`resmgr_attach`, `0:0 crw-rw-rw-`) | Guest (`1001`) | OK | OK | **OK (VULNERABLE)** | OK | **OK (VULNERABLE)** |
| **Stage 1: Legacy** (`resmgr_attach`, `0:0 crw-rw-rw-`) | Observer (`1002`) | OK | OK | **OK (VULNERABLE)** | OK | **OK (VULNERABLE)** |
| **Stage 3: Hardened** (`/dev/tb_probe` `1003:1002 crw-r-----`) | Guest (`1001`) | **FAIL (`EACCES`)** | — | — | **FAIL (`EACCES`)** | — |
| **Stage 3: Hardened** (`/dev/tb_probe` `1003:1002 crw-r-----`) | Observer (`1002`) | OK | OK | **FAIL (`EPERM`)** | **FAIL (`EACCES`)** | — |
| **Stage 3: Hardened** (`/dev/tb_probe` `1003:1002 crw-r-----`) | Operator (`1003`) | OK | OK | *(Note 1)* | OK | **OK** |
| **Stage 3: Hardened ACL** (`/dev/tb_probe_acl` `0:1003`, `u:user2:r--`) | Guest (`1001`) | **FAIL (`EACCES`)** | — | — | **FAIL (`EACCES`)** | — |
| **Stage 3: Hardened ACL** (`/dev/tb_probe_acl` `0:1003`, `u:user2:r--`) | Observer (`1002`) | OK | OK | **FAIL (`EPERM`)** | **FAIL (`EACCES`)** | — |

*(Note 1: In the minimal probe, `tb_resmgr_probe.c` checked `client_uid == TB_UID_OPERATOR`, which permitted `DCMD_TB_ACTUATE_MOCK` over Operator's `O_RDONLY` fd. In the final codelab implementation, `io_devctl` will enforce **both** kernel-attested `euid == TB_UID_OPERATOR` **and** `(ocb->ioflag & _IO_FLAG_WR)` so even an Operator opening `O_RDONLY` cannot actuate.)*

### 4.4 Cleanup, Rollback & `Makefile` Verification (`evidence/05_cleanup_and_rollback.txt`)
- `./scripts/cleanup_target.sh` removed `/dev/tb_probe*`, `/proc/boot/secpol.bin`, and `/data/trustboundary`.
- Recreated `overlay-disposable.qcow2` from `base-qnx8.raw` with `clean_base` snapshot, rebooted on `127.0.0.1:2223` (`QEMU_PID=657`), and verified clean target state.
- `make -C /mnt/c/Users/ADMIN/Downloads/QNX-TrustBoundary clean all` built `env_probe`, `tb_resmgr_probe`, `tb_client_probe`, and `trust_probe.bin` with zero warnings under `-Wall -Wextra -Werror`.

---

## 5. Mandatory Environment Acceptance Gates (`G01`–`G15`)

| Gate | Requirement | Status | Supporting Evidence |
|---|---|---|---|
| **G01** | QNX SDP 8.0 available and functional | **PASS** | `/opt/qnx/qnx800/qnxsdp-env.sh` (`evidence/01_discovery.txt`) |
| **G02** | Native `qcc` compiler verified | **PASS** | `qcc -V` (`12.2.0,gcc_ntox86_64`), `-Wall -Wextra -Werror` (`evidence/03_compiler_and_toolchain.txt`) |
| **G03** | Genuine QNX 8.0 target running | **PASS** | `QNX noname 8.0.0 2026/10/30-09:10:05EDT x86pc x86_64` (`evidence/02_target_boot_and_ssh.txt`) |
| **G04** | Native C program compiled, deployed and executed | **PASS** | `ENV_PROBE_OK ... cycles_per_sec=2408760292` (`evidence/03_compiler_and_toolchain.txt`) |
| **G05** | SSH connectivity verified | **PASS** | `tb_ssh` & `tb_scp_to` on `127.0.0.1:2223` (`evidence/02_target_boot_and_ssh.txt`) |
| **G06** | Isolated disposable target established | **PASS** | `base-qnx8.raw` (`chmod 444`) + `overlay-disposable.qcow2` on port `2223` (`evidence/05_cleanup_and_rollback.txt`) |
| **G07** | Security policy compiler available | **PASS** | `/opt/qnx/qnx800/host/linux/x86_64/usr/bin/secpolcompile` (`evidence/03_compiler_and_toolchain.txt`) |
| **G08** | `libsecpol` headers and linking verified | **PASS** | `secpol/secpol.h` + `-lsecpol` (`libsecpol.so.1`) linked & executed (`evidence/03_compiler_and_toolchain.txt`) |
| **G09** | Required resource manager APIs verified | **PASS** | `secpol_resmgr_attach`, `resmgr_attach`, `iofunc_attr_init`, `ConnectClientInfoExt`, `ClientInfoExtFree` (`evidence/03_compiler_and_toolchain.txt`) |
| **G10** | Security policy compilation verified | **PASS** | `secpolcompile -o build/trust_probe.bin policies/trust_probe.secpol` -> `208` bytes (`evidence/04_policy_and_access_matrix.txt`) |
| **G11** | Policy-based device permissions verified at runtime | **PASS** | `perms_set=true`; `/dev/tb_probe` `1003:1002 crw-r-----`; `/dev/tb_probe_acl` `getfacl` `user:user2:r--` (`evidence/04_policy_and_access_matrix.txt`) |
| **G12** | Distinct non-root client identities verified | **PASS** | `on -u 1001:1001`, `1002:1002`, `1003:1003` attested by `ConnectClientInfoExt` (`evidence/04_policy_and_access_matrix.txt`) |
| **G13** | Authorized and unauthorized access tests verified | **PASS** | Legacy bypass vs Hardened Guest `EACCES`, Observer `EPERM` on spoofed actuation, Operator `OK` (`evidence/04_policy_and_access_matrix.txt`) |
| **G14** | Cleanup and rollback verified | **PASS** | `cleanup_target.sh` + QCOW2 overlay recreation & reboot on `127.0.0.1:2223` (`evidence/05_cleanup_and_rollback.txt`) |
| **G15** | Mizan Engine remains unaffected | **PASS** | `git status --porcelain` clean (`HEAD=3df3452d`), `/root/qnx-vm/output/disk-qemu` SHA-256 unchanged (`evidence/06_mizan_isolation_check.txt`) |

---

## 6. Remaining Blockers

- **None** for the codelab environment and technical feasibility scope.
- *Scope boundaries noted:* Validation is on QNX 8.0 `x86_64` under QEMU/KVM (`mount_point`-only policy without `secpolpush`), not physical ARM64 hardware or full system-wide MAC type-transition enforcement.

---

## 7. Recommended Codelab Implementation Sequence

1. **Module 1 — Build the Legacy Device:** Minimal functional resource manager (`/dev/motor_ctrl`) using `resmgr_attach()` with default `0666` permissions and unauthenticated `devctl()` handlers.
2. **Module 2 — Break the Invisible Trust Boundary:** Execute the 3-role client suite (`Guest`, `Observer`, `Operator`) to demonstrate that `open(O_RDONLY)` + spoofed payload lets an unprivileged caller actuate control commands.
3. **Module 3 — Migrate the Mount Point:** Replace `resmgr_attach()` with `secpol_resmgr_attach()` + `IOFUNC_PC_ACL`, author the least-privilege `mount_point` policy, compile with `secpolcompile`, and verify `getfacl` / `ls -ln` (plus fallback behavior when policy is absent).
4. **Module 4 — Enforce Kernel-Attested Command Authorization:** Implement `ConnectClientInfoExt()` + `ClientInfoExtFree()` and `(ocb->ioflag & _IO_FLAG_WR)` validation inside `io_devctl()` so every `DCMD_*` enforces least-privilege independent of client claims.
5. **Module 5 — Automated Verification & Rollback:** Run the full 3-role before/after security regression suite and reset the disposable target via `scripts/reset_target.sh`.

---

## 8. Mizan Engine Non-Interference Proof (`evidence/06_mizan_isolation_check.txt`)

- **Repository:** `c:\Users\ADMIN\Downloads\Qnx hacakathon`
- **Branch / HEAD:** `feat/stitch-workstation-showcase` @ `3df3452dacf33aa404f0798da51d652c3ba2cb6b`
- **Working Tree (`git status --porcelain`):** Empty (`0` modified or untracked files)
- **Mizan Disk Image (`/root/qnx-vm/output/disk-qemu`):**
  - Pre-setup SHA-256: `a2a3f8e22519f2a69a4cdf17ed1537b48a661e575712f7d603a67518eefaa63d` (`157135360` bytes)
  - Post-setup SHA-256: `a2a3f8e22519f2a69a4cdf17ed1537b48a661e575712f7d603a67518eefaa63d` (`157135360` bytes) — **EXACT MATCH**

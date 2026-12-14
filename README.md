# QNX-TrustBoundary

**The Invisible Trust Boundary: Build, Break, Migrate and Secure a QNX 8.0 Resource Manager**

> Opening a device should not mean trusting every command.

[![CI](https://github.com/Mohamed-529/QNX-TrustBoundary/actions/workflows/ci.yml/badge.svg)](https://github.com/Mohamed-529/QNX-TrustBoundary/actions/workflows/ci.yml) [![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

- **Interactive Codelab Website (Path A 60s Discovery + Path C 55m Codelab):** https://mohamed-529.github.io/QNX-TrustBoundary/
- **Interactive Trust Boundary Playground (X05):** https://mohamed-529.github.io/QNX-TrustBoundary/playground.html
- **5-Minute Judge Walkthrough:** https://mohamed-529.github.io/QNX-TrustBoundary/judge-walkthrough.html
- **Versioned Release:** https://github.com/Mohamed-529/QNX-TrustBoundary/releases/tag/v1.1.0
- **Official QNX Codelabs PR (Submitted / Open):** https://github.com/qnx/codelabs/pull/152

## What This Codelab Teaches
A client having permission to `open()` a QNX device node does not mean it should be authorized to invoke every custom `devctl()` command. **QNX-TrustBoundary** walks developers through three diffable native C11 stages on genuine **QNX 8.0**:
1. **Stage A (`src/stage_a_legacy.c`):** Permissive `resmgr_attach()` (`0666`) + unauthenticated `io_devctl()` trusting client-supplied `claimed_uid`.
2. **Stage B (`src/stage_b_policy.c`):** Mount-point-only security policy migration (`secpol_resmgr_attach()` + `IOFUNC_PC_ACL` + `secpolcompile`), blocking Guest (`1001`) at `open()` while exposing the remaining `O_RDONLY -> devctl()` gap for Observer (`1002`).
3. **Stage C (`src/stage_c_hardened.c`):** Fail-closed policy verification (`perms_set == true`), kernel-attested `ConnectClientInfoExt()` / `ClientInfoExtFree()`, `ocb->ioflag` enforcement, payload bounds validation, and sanitized `[AUDIT]` logging.

## Quick Reproduction (QNX SDP 8.0 + QEMU/KVM in WSL2)
```bash
git clone https://github.com/Mohamed-529/QNX-TrustBoundary.git
cd QNX-TrustBoundary
./scripts/start_target.sh
source /opt/qnx/qnx800/qnxsdp-env.sh
make clean all
python3 tests/run_verification_suite.py
./challenge/solution/verify_challenge.sh
./scripts/reset_target.sh
```

## Host-Only Verification (No QNX SDK Required)
```bash
python3 -m unittest discover -s tests -p "test_host_*.py" -v
python3 scripts/build_site.py --check
```

## Limitations
- Native execution is verified on QNX 8.0.0 `x86_64` under QEMU/KVM (`127.0.0.1:2223`) using mount-point-only policy (`mount_point`) without system-wide `secpolpush`.
- GitHub-hosted Ubuntu CI validates host hygiene, C source safety, Markdown links, and static site parity; GitHub-hosted runners do not execute QNX binaries.

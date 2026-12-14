# Security Policy

## Educational Scope
- `src/stage_a_legacy.c` and `src/stage_b_policy.c` are **intentionally vulnerable** teaching stages designed strictly for use inside the isolated `/dev/trustlab` mock VM. Never deploy Stage A or Stage B in production.
- `src/stage_c_hardened.c` and `template/secure_resmgr_template.c` demonstrate fail-closed `secpol_resmgr_attach()` and kernel-attested `ConnectClientInfoExt()` command authorization against an in-memory mock device.

## Reporting Issues
Please open a GitHub Issue or Security Advisory on `Mohamed-529/QNX-TrustBoundary` without including QNX license keys, private SSH keys, or target credentials.

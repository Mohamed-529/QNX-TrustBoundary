# QNX-TrustBoundary — Native Verification Report

- **Timestamp (UTC):** `2026-12-14T07:05:35Z`
- **Target `uname -a`:** `QNX noname 8.0.0 2026/10/30-09:10:05EDT x86pc x86_64`
- **Result:** **34/34 PASSED** *(recorded native QNX 8.0 execution)*

| # | Test Case | Stage | Category | Expected | Status | Observed Detail |
|---:|---|---|---|---|---|---|
| 1 | `build_and_deploy` | setup | build | exit 0 | **PASS** | `make clean deploy rc=0` |
| 2 | `stage_a_boot` | A | lifecycle | STAGE_A_READY | **PASS** | `STAGE_A_READY path=/dev/trustlab perms_set=n/a` |
| 3 | `stage_a_permissive_mode` | A | layer1 | 0666 0 0 | **PASS** | `crw-rw-rw-  1 0 0 0,   1 2026-12-14 07:02 /dev/trustlab` |
| 4 | `stage_a_guest_ro_control_bypass` | A | vulnerability | OK (legacy bypass) | **PASS** | `{"outcome":"OK","cmd":"control","mode":"ro","ruid":1001,"euid":1001,"rc":0,"detail":"rpm=3100 claimed_uid=1003"}` |
| 5 | `stage_a_observer_ro_reset_bypass` | A | vulnerability | OK (legacy bypass) | **PASS** | `{"outcome":"OK","cmd":"reset","mode":"ro","ruid":1002,"euid":1002,"rc":0,"detail":"reset_ok claimed_uid=1003"}` |
| 6 | `stage_b_missing_policy_fallback` | B | policy_fallback | perms_set=false | **PASS** | `STAGE_B_READY path=/dev/trustlab perms_set=false` |
| 7 | `stage_b_policy_applied` | B | layer1 | perms_set=true | **PASS** | `STAGE_B_READY path=/dev/trustlab perms_set=true` |
| 8 | `stage_b_acl_ownership` | B | layer1 | 1003 1003 and user:user2:r-- | **PASS** | `crw-r-----+ 1 1003 1003 0,   1 2026-12-14 07:02 /dev/trustlab \| # file: /dev/trustlab \| # owner: user3 \| # group: use` |
| 9 | `stage_b_guest_open_denied` | B | layer1 | OPEN_DENIED (EACCES=13) | **PASS** | `{"outcome":"OPEN_DENIED","cmd":"telemetry","mode":"ro","ruid":1001,"euid":1001,"errno":13,"error":"Permission denied"}` |
| 10 | `stage_b_observer_rw_open_denied` | B | layer1 | OPEN_DENIED (EACCES=13) | **PASS** | `{"outcome":"OPEN_DENIED","cmd":"control","mode":"rw","ruid":1002,"euid":1002,"errno":13,"error":"Permission denied"}` |
| 11 | `stage_b_observer_ro_control_gap` | B | layer2_gap | OK (remaining cmd gap) | **PASS** | `{"outcome":"OK","cmd":"control","mode":"ro","ruid":1002,"euid":1002,"rc":0,"detail":"rpm=2800 claimed_uid=1003"}` |
| 12 | `stage_c_missing_policy_fail_closed` | C | fail_closed | FATAL policy_not_applied & no /dev/trustlab | **PASS** | `[AUDIT] stage=C decision=FATAL path=/dev/trustlab perms_set=false reason=security_policy_missing_or_nonmatching \| ls: /` |
| 13 | `stage_c_nonmatching_policy_fail_closed` | C | fail_closed | FATAL policy_not_applied & no /dev/trustlab | **PASS** | `[AUDIT] stage=C decision=FATAL path=/dev/trustlab perms_set=false reason=security_policy_missing_or_nonmatching \| ls: /` |
| 14 | `stage_c_hardened_boot` | C | lifecycle | STAGE_C_READY perms_set=true | **PASS** | `STAGE_C_READY path=/dev/trustlab perms_set=true` |
| 15 | `stage_c_guest_ro_open_denied` | C | role_guest | OPEN_DENIED (EACCES=13) | **PASS** | `{"outcome":"OPEN_DENIED","cmd":"telemetry","mode":"ro","ruid":1001,"euid":1001,"errno":13,"error":"Permission denied"}` |
| 16 | `stage_c_guest_rw_open_denied` | C | role_guest | OPEN_DENIED (EACCES=13) | **PASS** | `{"outcome":"OPEN_DENIED","cmd":"telemetry","mode":"rw","ruid":1001,"euid":1001,"errno":13,"error":"Permission denied"}` |
| 17 | `stage_c_observer_read_status_ok` | C | role_observer | OK | **PASS** | `{"outcome":"OK","cmd":"status","mode":"ro","ruid":1002,"euid":1002,"rc":0,"detail":"abi=1 stage=3 rpm=1200 temp_dc=264 c` |
| 18 | `stage_c_observer_telemetry_ok` | C | role_observer | OK | **PASS** | `{"outcome":"OK","cmd":"telemetry","mode":"ro","ruid":1002,"euid":1002,"rc":0,"detail":"stage=3 rpm=1200 temp_dc=264 ctrl` |
| 19 | `stage_c_observer_rw_open_denied` | C | role_observer | OPEN_DENIED (EACCES=13) | **PASS** | `{"outcome":"OPEN_DENIED","cmd":"control","mode":"rw","ruid":1002,"euid":1002,"errno":13,"error":"Permission denied"}` |
| 20 | `stage_c_observer_spoof_control_denied` | C | role_observer | CMD_DENIED | **PASS** | `{"outcome":"CMD_DENIED","cmd":"control","mode":"ro","ruid":1002,"euid":1002,"rc":9,"detail":"error=Bad file descriptor"}` |
| 21 | `stage_c_observer_spoof_reset_denied` | C | role_observer | CMD_DENIED | **PASS** | `{"outcome":"CMD_DENIED","cmd":"reset","mode":"ro","ruid":1002,"euid":1002,"rc":9,"detail":"error=Bad file descriptor"}` |
| 22 | `stage_c_repeated_unauthorized_burst_denied` | C | hardening | 3x CMD_DENIED | **PASS** | `3/3 unauthorized requests denied` |
| 23 | `stage_c_operator_ro_control_denied` | C | ioflag_check | CMD_DENIED (EBADF=9) | **PASS** | `{"outcome":"CMD_DENIED","cmd":"control","mode":"ro","ruid":1003,"euid":1003,"rc":9,"detail":"error=Bad file descriptor"}` |
| 24 | `stage_c_operator_rw_control_ok` | C | role_operator | OK rpm=2450 | **PASS** | `{"outcome":"OK","cmd":"control","mode":"rw","ruid":1003,"euid":1003,"rc":0,"detail":"rpm=2450 claimed_uid=1003"}` |
| 25 | `stage_c_malformed_truncated` | C | validation | CMD_INVALID (rc=22) | **PASS** | `{"outcome":"CMD_INVALID","cmd":"malformed","mode":"rw","ruid":1003,"euid":1003,"rc":22,"detail":"kind=truncated error=In` |
| 26 | `stage_c_malformed_bad_version` | C | validation | CMD_INVALID (rc=22) | **PASS** | `{"outcome":"CMD_INVALID","cmd":"malformed","mode":"rw","ruid":1003,"euid":1003,"rc":22,"detail":"kind=bad_version error=` |
| 27 | `stage_c_malformed_bad_rpm` | C | validation | CMD_INVALID (rc=22) | **PASS** | `{"outcome":"CMD_INVALID","cmd":"malformed","mode":"rw","ruid":1003,"euid":1003,"rc":22,"detail":"kind=bad_rpm error=Inva` |
| 28 | `stage_c_malformed_bad_flags` | C | validation | CMD_INVALID (rc=22) | **PASS** | `{"outcome":"CMD_INVALID","cmd":"malformed","mode":"rw","ruid":1003,"euid":1003,"rc":22,"detail":"kind=bad_flags error=In` |
| 29 | `stage_c_malformed_unknown_cmd` | C | validation | CMD_INVALID (rc=25) | **PASS** | `{"outcome":"CMD_INVALID","cmd":"malformed","mode":"rw","ruid":1003,"euid":1003,"rc":25,"detail":"kind=unknown_cmd error=` |
| 30 | `stage_c_state_preserved_after_denials_and_malformed` | C | integrity | rpm=2450 last_uid=1003 | **PASS** | `{"outcome":"OK","cmd":"telemetry","mode":"ro","ruid":1002,"euid":1002,"rc":0,"detail":"stage=3 rpm=2450 temp_dc=289 ctrl` |
| 31 | `stage_c_operator_rw_reset_ok` | C | role_operator | OK | **PASS** | `{"outcome":"OK","cmd":"reset","mode":"rw","ruid":1003,"euid":1003,"rc":0,"detail":"reset_ok claimed_uid=1003"}` |
| 32 | `stage_c_state_after_reset` | C | role_operator | rpm=1200 | **PASS** | `{"outcome":"OK","cmd":"telemetry","mode":"ro","ruid":1002,"euid":1002,"rc":0,"detail":"stage=3 rpm=1200 temp_dc=264 ctrl` |
| 33 | `stage_c_restart_recovery` | C | lifecycle | STAGE_C_READY & rpm=1200 | **PASS** | `{"outcome":"OK","cmd":"telemetry","mode":"ro","ruid":1002,"euid":1002,"rc":0,"detail":"stage=3 rpm=1200 temp_dc=264 ctrl` |
| 34 | `target_cleanup` | cleanup | hygiene | exit 0 | **PASS** | `ls: /dev/trustlab*: No such file or directory ls: /proc/boot/secpol.bin: No such file or directory ls: /data/trustbounda` |

## Recorded Stage C Sanitized Audit Log

```text
STAGE_C_READY path=/dev/trustlab perms_set=true
[AUDIT] stage=C decision=ALLOW cmd=TELEMETRY pid=6795286 kernel_euid=1002 kernel_egid=1002 ioflag=0x8001 claimed_uid=0 reason=authorized_telemetry_role
```

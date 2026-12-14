# Learner Challenge — Parameter-Tiered Command Authorization (`DCMD_TRUSTLAB_SELF_TEST`)

## Goal
Extend `Stage C` (`src/stage_c_hardened.c`) to support a new mock diagnostic command **`DCMD_TRUSTLAB_SELF_TEST`** whose authorization depends on **both** the caller's QNX-attested UID **and** a parameter inside the request payload (`profile`).

## Specification
1. **Protocol Contract (`trustlab_selftest_req_t`):**
   - `uint32_t abi_version` (must equal `1u`)
   - `uint32_t profile`:
     - `1u` (`SELF_TEST_QUICK`): non-invasive checksum readback.
     - `2u` (`SELF_TEST_DEEP`): invasive calibration test (mutates `selftest_count` / calibration state).
   - `uint32_t result_code` (returned by server: `0` on pass)
   - `DCMD_TRUSTLAB_SELF_TEST = __DIOTF(_DCMD_MISC, 0x13, trustlab_selftest_req_t)`
2. **Authorization Rules (Deny-by-Default):**
   - `profile == 1u` (`QUICK`):
     - Requires `(ocb->ioflag & _IO_FLAG_RD) != 0`
     - Allowed for `Observer (1002)` or `Operator (1003)`; denied (`EPERM`) for any other UID.
   - `profile == 2u` (`DEEP`):
     - Requires `(ocb->ioflag & _IO_FLAG_WR) != 0` (else `EBADF`)
     - Allowed **only** for `Operator (1003)`; denied (`EPERM`) for `Observer (1002)` or any other UID.
   - Any other `profile` (`0`, `3`, etc.) or `abi_version != 1`:
     - Reject with `EINVAL` **without** mutating state.

## Progressive Hints
1. Validate `trustlab_validate_devctl_bounds()` **before** reading `req.profile` from `_DEVCTL_DATA(msg->i)`.
2. Check `abi_version` and valid `profile` (`1u` or `2u`) before or alongside role authorization so malformed profiles return `EINVAL` cleanly.
3. Never trust `O_RDONLY` for `profile == 2u` even if the caller is `Operator (1003)`!

## Reference Solution
See [solution/stage_c_challenge_solution.c](solution/stage_c_challenge_solution.c) and [solution/verify_challenge.sh](solution/verify_challenge.sh).

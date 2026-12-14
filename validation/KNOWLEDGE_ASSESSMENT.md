# Pre-Learning & Post-Learning Knowledge Assessment

Administer the same four conceptual questions before starting Module 0 and after completing Module 7:

1. **Does a successful `open()` on a QNX device node authorize every custom `devctl()` command?**
   - *Target answer:* No. `open()` checks Layer 1 pathname/ACL permissions; `devctl()` routes directly to `io_devctl()`, which must independently enforce per-command authorization and `ocb->ioflag`.
2. **What is the difference between mount-point security policy (`secpol_resmgr_attach()`) and command-level authorization (`ConnectClientInfoExt()`)?**
   - *Target answer:* Mount-point policy governs device ownership, mode bits, and ACLs at attach time (Layer 1); `ConnectClientInfoExt()` retrieves kernel-attested caller credentials (`euid`/`egid`/`pid`) inside handlers to authorize individual commands (Layer 2).
3. **Why should a resource manager never trust a client-supplied `role` or `uid` field inside a `devctl()` payload?**
   - *Target answer:* Any client that can open a file descriptor can forge arbitrary struct fields in user space; only kernel-attested credentials from `ConnectClientInfoExt(ctp->info.scoid, ...)` are trustworthy.
4. **What should a hardened resource manager do if `secpol_resmgr_attach()` succeeds with `perms_set == false`?**
   - *Target answer:* Fail closed—detach the device (`resmgr_detach`), log a sanitized fatal audit event, and exit non-zero rather than silently serving with fallback permissions.

# QNX 8.0 Resource Manager Security Migration Checklist

1. **Inventory Existing Resource Managers:** List every `resmgr_attach()` call, device path, default `iofunc_attr_init()` mode, and custom `io_devctl()` command code (`_DCMD_*`).
2. **Define Least-Privilege Device Permissions:** Map each device to numeric owner/group UIDs and minimal ACLs (`mount_point <uid>:<gid> { ... } <path>;`); avoid `0666` or world-readable sensitive devices.
3. **Migrate to `secpol_resmgr_attach()`:** Set `iofunc_mount_t.conf |= IOFUNC_PC_ACL`, initialize restrictive `0600` fallback attributes, and replace `resmgr_attach()` with `secpol_resmgr_attach()`.
4. **Enforce Fail-Closed Startup:** Inspect `bool perms_set`; if `false`, detach (`resmgr_detach`), log a fatal audit record, and exit non-zero rather than serving unpolicied permissions.
5. **Acquire Trusted Kernel Credentials:** In `io_devctl()` (and restricted `io_read`/`io_write`), call `ConnectClientInfoExt(ctp->info.scoid, &cinfo, _NTO_CLIENTINFO_GETGROUPS)` and unconditionally release with `ClientInfoExtFree(&cinfo)`.
6. **Enforce Per-Command & Open-Mode Authorization:** Apply deny-by-default rules checking **both** kernel-attested `euid`/`egid` **and** `ocb->ioflag` (`_IO_FLAG_RD` / `_IO_FLAG_WR`). Never trust client-supplied role/UID fields.
7. **Validate All Message Framing & Payloads:** Check `ctp->info.srcmsglen`, `ctp->info.dstmsglen`, `msg->i.nbytes`, ABI version, reserved flags, and domain bounds before mutating state.
8. **Design Real-Time-Safe Audit Logging:** Log denials, fatal policy failures, and privileged control mutations; avoid synchronous `fprintf`/`fflush` on high-frequency read-only telemetry paths.
9. **Automate Regression & Rollback Testing:** Verify positive/negative role tests, missing/non-matching policy tests, and clean target rollback before deployment.

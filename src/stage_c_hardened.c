/*
 * STAGE C — FULLY HARDENED TWO-LAYER QNX 8.0 RESOURCE MANAGER
 *
 * Layer 1: Attaches with secpol_resmgr_attach() + IOFUNC_PC_ACL, initializes
 *          restrictive fallback mode (0600), and FAILS CLOSED (exit 3) if
 *          perms_set == false (policy missing or non-matching).
 * Layer 2: Obtains kernel-attested caller identity via ConnectClientInfoExt()
 *          (always freed via ClientInfoExtFree()), enforces deny-by-default
 *          command + ocb->ioflag authorization, validates payload bounds and
 *          field invariants, and records sanitized audit events.
 */
#define _QNX_SOURCE
#include "../include/trustlab_protocol.h"
#include "trustlab_auth.h"
#include "trustlab_state.h"

#include <errno.h>
#include <fcntl.h>
#include <secpol/secpol.h>
#include <signal.h>
#include <stdbool.h>
#include <stdio.h>
#include <string.h>
#include <sys/dispatch.h>
#include <sys/iofunc.h>
#include <sys/neutrino.h>
#include <unistd.h>

static volatile sig_atomic_t g_stop = 0;

static void on_signal(int sig) {
    (void)sig;
    g_stop = 1;
}

static int io_read_hardened(resmgr_context_t *ctp, io_read_t *msg, RESMGR_OCB_T *raw_ocb) {
    iofunc_ocb_t *ocb = (iofunc_ocb_t *)raw_ocb;
    int status = iofunc_read_verify(ctp, msg, ocb, NULL);
    if (status != EOK) {
        return status;
    }
    if ((msg->i.xtype & _IO_XTYPE_MASK) != _IO_XTYPE_NONE) {
        return ENOSYS;
    }

    trustlab_caller_t caller;
    if (trustlab_get_caller(ctp->info.scoid, &caller) != EOK) {
        return EACCES;
    }
    if (caller.euid != TRUSTLAB_UID_OBSERVER && caller.euid != TRUSTLAB_UID_OPERATOR) {
        trustlab_state_record_denial();
        trustlab_audit_log("C", "DENY", "READ", caller.pid, caller.euid,
                           caller.egid, ocb->ioflag, 0u, "read_role_denied");
        return EPERM;
    }

    char buf[192];
    int len = trustlab_state_format_text(buf, sizeof(buf));
    if (len < 0) {
        return EIO;
    }
    if (ocb->offset >= (off_t)len) {
        _IO_SET_READ_NBYTES(ctp, 0);
        return EOK;
    }
    size_t nbytes = (size_t)len - (size_t)ocb->offset;
    if (nbytes > msg->i.nbytes) {
        nbytes = msg->i.nbytes;
    }
    MsgReply(ctp->rcvid, (int)nbytes, buf + ocb->offset, nbytes);
    ocb->offset += (off_t)nbytes;
    return _RESMGR_NOREPLY;
}

static int io_devctl_hardened(resmgr_context_t *ctp, io_devctl_t *msg, RESMGR_OCB_T *raw_ocb) {
    iofunc_ocb_t *ocb = (iofunc_ocb_t *)raw_ocb;
    int status = iofunc_devctl_default(ctp, msg, ocb);
    if (status != _RESMGR_DEFAULT) {
        return status;
    }

    trustlab_caller_t caller;
    if (trustlab_get_caller(ctp->info.scoid, &caller) != EOK) {
        trustlab_state_record_denial();
        return EACCES;
    }

    const char *reason = "denied";
    int auth_rc = trustlab_authorize_command((unsigned)msg->i.dcmd, ocb->ioflag,
                                             &caller, &reason);
    void *data = _DEVCTL_DATA(msg->i);
    int nbytes = 0;

    switch ((unsigned)msg->i.dcmd) {
    case DCMD_TRUSTLAB_TELEMETRY: {
        if (auth_rc != EOK) {
            trustlab_state_record_denial();
            trustlab_audit_log("C", "DENY", "TELEMETRY", caller.pid, caller.euid,
                               caller.egid, ocb->ioflag, 0u, reason);
            return auth_rc;
        }
        if (trustlab_validate_devctl_bounds(ctp, msg, 0u, sizeof(trustlab_telemetry_t)) != EOK) {
            trustlab_audit_log("C", "INVALID", "TELEMETRY", caller.pid, caller.euid,
                               caller.egid, ocb->ioflag, 0u, "bad_payload_bounds");
            return EINVAL;
        }
        trustlab_telemetry_t snap;
        trustlab_state_snapshot(&snap);
        memcpy(data, &snap, sizeof(snap));
        nbytes = (int)sizeof(snap);
        trustlab_audit_log("C", "ALLOW", "TELEMETRY", caller.pid, caller.euid,
                           caller.egid, ocb->ioflag, 0u, reason);
        break;
    }
    case DCMD_TRUSTLAB_CONTROL: {
        uint32_t claimed_uid = 0u;
        trustlab_control_req_t req;
        bool bounds_ok = (trustlab_validate_devctl_bounds(
            ctp, msg, sizeof(trustlab_control_req_t), 0u) == EOK);
        if (bounds_ok) {
            memcpy(&req, data, sizeof(req));
            claimed_uid = req.claimed_uid;
        }
        if (auth_rc != EOK) {
            trustlab_state_record_denial();
            trustlab_audit_log("C", "DENY", "CONTROL", caller.pid, caller.euid,
                               caller.egid, ocb->ioflag, claimed_uid, reason);
            return auth_rc;
        }
        if (!bounds_ok) {
            trustlab_audit_log("C", "INVALID", "CONTROL", caller.pid, caller.euid,
                               caller.egid, ocb->ioflag, claimed_uid, "truncated_or_bad_bounds");
            return EINVAL;
        }
        const char *val_err = "invalid_payload";
        if (trustlab_validate_control_req(&req, &val_err) != EOK) {
            trustlab_audit_log("C", "INVALID", "CONTROL", caller.pid, caller.euid,
                               caller.egid, ocb->ioflag, claimed_uid, val_err);
            return EINVAL;
        }
        trustlab_state_apply_control(req.target_rpm, (uint32_t)caller.euid, NULL);
        trustlab_audit_log("C", "ALLOW", "CONTROL", caller.pid, caller.euid,
                           caller.egid, ocb->ioflag, claimed_uid, reason);
        nbytes = (int)sizeof(req);
        break;
    }
    case DCMD_TRUSTLAB_RESET: {
        uint32_t claimed_uid = 0u;
        trustlab_reset_req_t req;
        bool bounds_ok = (trustlab_validate_devctl_bounds(
            ctp, msg, sizeof(trustlab_reset_req_t), 0u) == EOK);
        if (bounds_ok) {
            memcpy(&req, data, sizeof(req));
            claimed_uid = req.claimed_uid;
        }
        if (auth_rc != EOK) {
            trustlab_state_record_denial();
            trustlab_audit_log("C", "DENY", "RESET", caller.pid, caller.euid,
                               caller.egid, ocb->ioflag, claimed_uid, reason);
            return auth_rc;
        }
        if (!bounds_ok) {
            trustlab_audit_log("C", "INVALID", "RESET", caller.pid, caller.euid,
                               caller.egid, ocb->ioflag, claimed_uid, "truncated_or_bad_bounds");
            return EINVAL;
        }
        const char *val_err = "invalid_payload";
        if (trustlab_validate_reset_req(&req, &val_err) != EOK) {
            trustlab_audit_log("C", "INVALID", "RESET", caller.pid, caller.euid,
                               caller.egid, ocb->ioflag, claimed_uid, val_err);
            return EINVAL;
        }
        trustlab_state_apply_reset((uint32_t)caller.euid, NULL);
        trustlab_audit_log("C", "ALLOW", "RESET", caller.pid, caller.euid,
                           caller.egid, ocb->ioflag, claimed_uid, reason);
        nbytes = (int)sizeof(req);
        break;
    }
    default:
        trustlab_audit_log("C", "INVALID", "UNKNOWN", caller.pid, caller.euid,
                           caller.egid, ocb->ioflag, 0u, "unsupported_dcmd");
        return ENOSYS;
    }

    memset(&msg->o, 0, sizeof(msg->o));
    msg->o.ret_val = EOK;
    msg->o.nbytes = (uint32_t)nbytes;
    return _RESMGR_PTR(ctp, &msg->o, sizeof(msg->o) + (size_t)nbytes);
}

int main(int argc, char **argv) {
    const char *dev_path = TRUSTLAB_DEV_PATH;
    bool require_policy = true;

    for (int i = 1; i < argc; i++) {
        if (strcmp(argv[i], "--path") == 0 && i + 1 < argc) {
            dev_path = argv[++i];
        } else if (strcmp(argv[i], "--allow-unpolicied-fallback") == 0) {
            require_policy = false;
        }
    }

    signal(SIGINT, on_signal);
    signal(SIGTERM, on_signal);
    trustlab_state_init(TRUSTLAB_STAGE_HARDENED);

    dispatch_t *dpp = dispatch_create();
    if (dpp == NULL) {
        perror("dispatch_create");
        return 1;
    }

    resmgr_attr_t rattr;
    memset(&rattr, 0, sizeof(rattr));
    rattr.nparts_max = 1;
    rattr.msg_max_size = 2048;

    static resmgr_connect_funcs_t connect_funcs;
    static resmgr_io_funcs_t io_funcs;
    iofunc_func_init(_RESMGR_CONNECT_NFUNCS, &connect_funcs,
                     _RESMGR_IO_NFUNCS, &io_funcs);
    io_funcs.read = io_read_hardened;
    io_funcs.devctl = io_devctl_hardened;

    static iofunc_mount_t mount_cfg;
    memset(&mount_cfg, 0, sizeof(mount_cfg));
    mount_cfg.conf = IOFUNC_PC_ACL;

    static iofunc_attr_t attr;
    iofunc_attr_init(&attr, S_IFCHR | 0600, NULL, NULL);
    attr.mount = &mount_cfg;

    bool perms_set = false;
    int id = secpol_resmgr_attach(NULL, dpp, &rattr, dev_path, _FTYPE_ANY, 0,
                                  &connect_funcs, &io_funcs, &attr, &perms_set);
    if (id == -1) {
        perror("secpol_resmgr_attach");
        dispatch_destroy(dpp);
        return 1;
    }

    if (require_policy && !perms_set) {
        fprintf(stderr,
                "[AUDIT] stage=C decision=FATAL path=%s perms_set=false "
                "reason=security_policy_missing_or_nonmatching\n",
                dev_path);
        fflush(stderr);
        resmgr_detach(dpp, id, _RESMGR_DETACH_ALL);
        dispatch_destroy(dpp);
        return 3;
    }

    printf("STAGE_C_READY path=%s perms_set=%s\n",
           dev_path, perms_set ? "true" : "false");
    fflush(stdout);

    dispatch_context_t *ctp = dispatch_context_alloc(dpp);
    if (ctp == NULL) {
        perror("dispatch_context_alloc");
        resmgr_detach(dpp, id, _RESMGR_DETACH_ALL);
        dispatch_destroy(dpp);
        return 1;
    }

    while (!g_stop) {
        if (dispatch_block(ctp) == NULL) {
            if (errno == EINTR) {
                continue;
            }
            perror("dispatch_block");
            break;
        }
        dispatch_handler(ctp);
    }

    dispatch_context_free(ctp);
    resmgr_detach(dpp, id, _RESMGR_DETACH_ALL);
    dispatch_destroy(dpp);
    return 0;
}

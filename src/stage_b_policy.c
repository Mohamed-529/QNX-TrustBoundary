/*
 * EDUCATIONAL STAGE B — POLICY-MIGRATED RESOURCE MANAGER (LAYER 1 ONLY)
 *
 * Migrates resmgr_attach() -> secpol_resmgr_attach() with IOFUNC_PC_ACL so
 * /proc/boot/secpol.bin controls device ownership, mode, and ACLs at attach time.
 *
 * Intentionally retains Stage A's unauthenticated io_devctl() to demonstrate
 * that an Observer with O_RDONLY access can still invoke mutating devctl()s
 * until Layer 2 per-command authorization is added in Stage C.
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

static int io_read_policy(resmgr_context_t *ctp, io_read_t *msg, RESMGR_OCB_T *raw_ocb) {
    iofunc_ocb_t *ocb = (iofunc_ocb_t *)raw_ocb;
    int status = iofunc_read_verify(ctp, msg, ocb, NULL);
    if (status != EOK) {
        return status;
    }
    if ((msg->i.xtype & _IO_XTYPE_MASK) != _IO_XTYPE_NONE) {
        return ENOSYS;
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

static int io_devctl_policy(resmgr_context_t *ctp, io_devctl_t *msg, RESMGR_OCB_T *raw_ocb) {
    iofunc_ocb_t *ocb = (iofunc_ocb_t *)raw_ocb;
    int status = iofunc_devctl_default(ctp, msg, ocb);
    if (status != _RESMGR_DEFAULT) {
        return status;
    }

    void *data = _DEVCTL_DATA(msg->i);
    int nbytes = 0;

    switch ((unsigned)msg->i.dcmd) {
    case DCMD_TRUSTLAB_TELEMETRY: {
        if (trustlab_validate_devctl_bounds(ctp, msg, 0u, sizeof(trustlab_telemetry_t)) != EOK) {
            return EINVAL;
        }
        trustlab_telemetry_t snap;
        trustlab_state_snapshot(&snap);
        memcpy(data, &snap, sizeof(snap));
        nbytes = (int)sizeof(snap);
        break;
    }
    case DCMD_TRUSTLAB_CONTROL: {
        if (trustlab_validate_devctl_bounds(ctp, msg, sizeof(trustlab_control_req_t), 0u) != EOK) {
            return EINVAL;
        }
        trustlab_control_req_t req;
        memcpy(&req, data, sizeof(req));
        /* REMAINING GAP: Layer 2 command auth & ioflag check not implemented yet */
        trustlab_state_apply_control(req.target_rpm, req.claimed_uid, NULL);
        trustlab_audit_log("B", "ALLOW_POLICY_ONLY", "CONTROL", ctp->info.pid, 0u, 0u,
                           ocb->ioflag, req.claimed_uid, "missing_layer2_cmd_auth");
        nbytes = (int)sizeof(req);
        break;
    }
    case DCMD_TRUSTLAB_RESET: {
        if (trustlab_validate_devctl_bounds(ctp, msg, sizeof(trustlab_reset_req_t), 0u) != EOK) {
            return EINVAL;
        }
        trustlab_reset_req_t req;
        memcpy(&req, data, sizeof(req));
        trustlab_state_apply_reset(req.claimed_uid, NULL);
        trustlab_audit_log("B", "ALLOW_POLICY_ONLY", "RESET", ctp->info.pid, 0u, 0u,
                           ocb->ioflag, req.claimed_uid, "missing_layer2_cmd_auth");
        nbytes = (int)sizeof(req);
        break;
    }
    default:
        return ENOSYS;
    }

    memset(&msg->o, 0, sizeof(msg->o));
    msg->o.ret_val = EOK;
    msg->o.nbytes = (uint32_t)nbytes;
    return _RESMGR_PTR(ctp, &msg->o, sizeof(msg->o) + (size_t)nbytes);
}

int main(int argc, char **argv) {
    const char *dev_path = TRUSTLAB_DEV_PATH;
    for (int i = 1; i < argc; i++) {
        if (strcmp(argv[i], "--path") == 0 && i + 1 < argc) {
            dev_path = argv[++i];
        }
    }

    signal(SIGINT, on_signal);
    signal(SIGTERM, on_signal);
    trustlab_state_init(TRUSTLAB_STAGE_POLICY);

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
    io_funcs.read = io_read_policy;
    io_funcs.devctl = io_devctl_policy;

    static iofunc_mount_t mount_cfg;
    memset(&mount_cfg, 0, sizeof(mount_cfg));
    mount_cfg.conf = IOFUNC_PC_ACL;

    static iofunc_attr_t attr;
    iofunc_attr_init(&attr, S_IFCHR | 0666, NULL, NULL);
    attr.mount = &mount_cfg;

    bool perms_set = false;
    int id = secpol_resmgr_attach(NULL, dpp, &rattr, dev_path, _FTYPE_ANY, 0,
                                  &connect_funcs, &io_funcs, &attr, &perms_set);
    if (id == -1) {
        perror("secpol_resmgr_attach");
        dispatch_destroy(dpp);
        return 1;
    }

    printf("STAGE_B_READY path=%s perms_set=%s\n",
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

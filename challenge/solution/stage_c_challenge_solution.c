/*
 * Reference Solution for Learner Challenge: DCMD_TRUSTLAB_SELF_TEST
 */
#define _QNX_SOURCE
#include "../../include/trustlab_protocol.h"
#include "../../src/trustlab_auth.h"
#include "../../src/trustlab_state.h"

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

#define SELF_TEST_QUICK 1u
#define SELF_TEST_DEEP  2u

typedef struct {
    uint32_t abi_version;
    uint32_t profile;
    uint32_t result_code;
} trustlab_selftest_req_t;

#define DCMD_TRUSTLAB_SELF_TEST __DIOTF(_DCMD_MISC, 0x13, trustlab_selftest_req_t)

static volatile sig_atomic_t g_stop = 0;
static uint32_t g_selftest_runs = 0u;

static void on_sig(int sig) {
    (void)sig;
    g_stop = 1;
}

static int io_devctl_challenge(resmgr_context_t *ctp, io_devctl_t *msg, RESMGR_OCB_T *raw_ocb) {
    iofunc_ocb_t *ocb = (iofunc_ocb_t *)raw_ocb;
    int status = iofunc_devctl_default(ctp, msg, ocb);
    if (status != _RESMGR_DEFAULT) {
        return status;
    }

    trustlab_caller_t caller;
    if (trustlab_get_caller(ctp->info.scoid, &caller) != EOK) {
        return EACCES;
    }

    void *data = _DEVCTL_DATA(msg->i);
    int nbytes = 0;

    if ((unsigned)msg->i.dcmd == (unsigned)DCMD_TRUSTLAB_SELF_TEST) {
        if (trustlab_validate_devctl_bounds(ctp, msg, sizeof(trustlab_selftest_req_t),
                                            sizeof(trustlab_selftest_req_t)) != EOK) {
            return EINVAL;
        }
        trustlab_selftest_req_t req;
        memcpy(&req, data, sizeof(req));
        if (req.abi_version != TRUSTLAB_ABI_VERSION ||
            (req.profile != SELF_TEST_QUICK && req.profile != SELF_TEST_DEEP)) {
            trustlab_audit_log("CHALLENGE", "INVALID", "SELF_TEST", caller.pid, caller.euid,
                               caller.egid, ocb->ioflag, 0u, "invalid_abi_or_profile");
            return EINVAL;
        }
        if (req.profile == SELF_TEST_QUICK) {
            if ((ocb->ioflag & _IO_FLAG_RD) == 0) return EBADF;
            if (caller.euid != TRUSTLAB_UID_OBSERVER && caller.euid != TRUSTLAB_UID_OPERATOR) {
                trustlab_audit_log("CHALLENGE", "DENY", "SELF_TEST_QUICK", caller.pid, caller.euid,
                                   caller.egid, ocb->ioflag, 0u, "quick_role_denied");
                return EPERM;
            }
        } else {
            if ((ocb->ioflag & _IO_FLAG_WR) == 0) {
                trustlab_audit_log("CHALLENGE", "DENY", "SELF_TEST_DEEP", caller.pid, caller.euid,
                                   caller.egid, ocb->ioflag, 0u, "write_open_mode_required");
                return EBADF;
            }
            if (caller.euid != TRUSTLAB_UID_OPERATOR) {
                trustlab_audit_log("CHALLENGE", "DENY", "SELF_TEST_DEEP", caller.pid, caller.euid,
                                   caller.egid, ocb->ioflag, 0u, "operator_uid_required");
                return EPERM;
            }
        }

        g_selftest_runs++;
        req.result_code = g_selftest_runs;
        memcpy(data, &req, sizeof(req));
        nbytes = (int)sizeof(req);
        trustlab_audit_log("CHALLENGE", "ALLOW",
                           req.profile == SELF_TEST_QUICK ? "SELF_TEST_QUICK" : "SELF_TEST_DEEP",
                           caller.pid, caller.euid, caller.egid, ocb->ioflag, 0u, "authorized");
    } else if ((unsigned)msg->i.dcmd == (unsigned)DCMD_TRUSTLAB_TELEMETRY) {
        const char *reason = "denied";
        int rc = trustlab_authorize_command((unsigned)msg->i.dcmd, ocb->ioflag, &caller, &reason);
        if (rc != EOK) return rc;
        if (trustlab_validate_devctl_bounds(ctp, msg, 0u, sizeof(trustlab_telemetry_t)) != EOK) {
            return EINVAL;
        }
        trustlab_telemetry_t snap;
        trustlab_state_snapshot(&snap);
        memcpy(data, &snap, sizeof(snap));
        nbytes = (int)sizeof(snap);
    } else {
        return ENOSYS;
    }

    memset(&msg->o, 0, sizeof(msg->o));
    msg->o.ret_val = EOK;
    msg->o.nbytes = (uint32_t)nbytes;
    return _RESMGR_PTR(ctp, &msg->o, sizeof(msg->o) + (size_t)nbytes);
}

int main(void) {
    signal(SIGINT, on_sig);
    signal(SIGTERM, on_sig);
    trustlab_state_init(TRUSTLAB_STAGE_HARDENED);

    dispatch_t *dpp = dispatch_create();
    if (dpp == NULL) return 1;

    resmgr_attr_t rattr;
    memset(&rattr, 0, sizeof(rattr));
    rattr.nparts_max = 1;
    rattr.msg_max_size = 2048;

    static resmgr_connect_funcs_t cfuncs;
    static resmgr_io_funcs_t ifuncs;
    iofunc_func_init(_RESMGR_CONNECT_NFUNCS, &cfuncs, _RESMGR_IO_NFUNCS, &ifuncs);
    ifuncs.devctl = io_devctl_challenge;

    static iofunc_mount_t mount_cfg;
    memset(&mount_cfg, 0, sizeof(mount_cfg));
    mount_cfg.conf = IOFUNC_PC_ACL;

    static iofunc_attr_t attr;
    iofunc_attr_init(&attr, S_IFCHR | 0600, NULL, NULL);
    attr.mount = &mount_cfg;

    bool perms_set = false;
    int id = secpol_resmgr_attach(NULL, dpp, &rattr, TRUSTLAB_DEV_PATH, _FTYPE_ANY, 0,
                                  &cfuncs, &ifuncs, &attr, &perms_set);
    if (id == -1 || !perms_set) {
        if (id != -1) resmgr_detach(dpp, id, _RESMGR_DETACH_ALL);
        dispatch_destroy(dpp);
        return 3;
    }
    printf("CHALLENGE_READY path=%s perms_set=true\n", TRUSTLAB_DEV_PATH);
    fflush(stdout);

    dispatch_context_t *ctp = dispatch_context_alloc(dpp);
    while (ctp != NULL && !g_stop) {
        if (dispatch_block(ctp) == NULL) {
            if (errno == EINTR) continue;
            break;
        }
        dispatch_handler(ctp);
    }
    if (ctp != NULL) dispatch_context_free(ctp);
    resmgr_detach(dpp, id, _RESMGR_DETACH_ALL);
    dispatch_destroy(dpp);
    return 0;
}

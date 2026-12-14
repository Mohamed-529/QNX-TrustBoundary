#define _QNX_SOURCE
#include "trustlab_auth.h"

#include <errno.h>
#include <string.h>
#include <sys/neutrino.h>

int trustlab_get_caller(int scoid, trustlab_caller_t *out) {
    if (out == NULL) {
        return EINVAL;
    }
    memset(out, 0, sizeof(*out));
    struct _client_info *cinfo = NULL;
    if (ConnectClientInfoExt(scoid, &cinfo, _NTO_CLIENTINFO_GETGROUPS) != 0 ||
        cinfo == NULL) {
        return EACCES;
    }

    out->pid = cinfo->pid;
    out->sid = cinfo->sid;
    out->ruid = cinfo->cred.ruid;
    out->euid = cinfo->cred.euid;
    out->egid = cinfo->cred.egid;
    out->ngroups = cinfo->cred.ngroups;

    ClientInfoExtFree(&cinfo);
    return EOK;
}

int trustlab_authorize_command(unsigned dcmd, int ioflag,
                               const trustlab_caller_t *caller,
                               const char **deny_reason) {
    if (caller == NULL) {
        if (deny_reason != NULL) *deny_reason = "missing_caller_credentials";
        return EACCES;
    }

    switch (dcmd) {
    case DCMD_TRUSTLAB_TELEMETRY:
        if ((ioflag & _IO_FLAG_RD) == 0) {
            if (deny_reason != NULL) *deny_reason = "read_open_mode_required";
            return EBADF;
        }
        if (caller->euid == TRUSTLAB_UID_OBSERVER ||
            caller->euid == TRUSTLAB_UID_OPERATOR) {
            if (deny_reason != NULL) *deny_reason = "authorized_telemetry_role";
            return EOK;
        }
        if (deny_reason != NULL) *deny_reason = "telemetry_role_denied";
        return EPERM;

    case DCMD_TRUSTLAB_CONTROL:
    case DCMD_TRUSTLAB_RESET:
        if ((ioflag & _IO_FLAG_WR) == 0) {
            if (deny_reason != NULL) *deny_reason = "write_open_mode_required";
            return EBADF;
        }
        if (caller->euid == TRUSTLAB_UID_OPERATOR) {
            if (deny_reason != NULL) *deny_reason = "authorized_operator_uid";
            return EOK;
        }
        if (deny_reason != NULL) *deny_reason = "operator_uid_required";
        return EPERM;

    default:
        if (deny_reason != NULL) *deny_reason = "unsupported_dcmd";
        return ENOSYS;
    }
}

int trustlab_validate_devctl_bounds(const resmgr_context_t *ctp,
                                    const io_devctl_t *msg,
                                    size_t min_in_bytes,
                                    size_t min_out_bytes) {
    if (ctp == NULL || msg == NULL) {
        return EINVAL;
    }
    if ((size_t)ctp->info.srcmsglen < sizeof(msg->i)) {
        return EINVAL;
    }
    size_t avail_in = (size_t)ctp->info.srcmsglen - sizeof(msg->i);
    if (msg->i.nbytes < min_in_bytes || avail_in < min_in_bytes) {
        return EINVAL;
    }
    if (min_out_bytes > 0u) {
        if ((size_t)ctp->info.dstmsglen < sizeof(msg->o) + min_out_bytes) {
            return EINVAL;
        }
    }
    return EOK;
}

int trustlab_validate_control_req(const trustlab_control_req_t *req,
                                  const char **err_reason) {
    if (req == NULL) {
        if (err_reason != NULL) *err_reason = "null_request";
        return EINVAL;
    }
    if (req->abi_version != TRUSTLAB_ABI_VERSION) {
        if (err_reason != NULL) *err_reason = "bad_abi_version";
        return EINVAL;
    }
    if (req->flags != 0u) {
        if (err_reason != NULL) *err_reason = "nonzero_reserved_flags";
        return EINVAL;
    }
    if (req->target_rpm < TRUSTLAB_MIN_RPM || req->target_rpm > TRUSTLAB_MAX_RPM) {
        if (err_reason != NULL) *err_reason = "rpm_out_of_range";
        return EINVAL;
    }
    return EOK;
}

int trustlab_validate_reset_req(const trustlab_reset_req_t *req,
                                const char **err_reason) {
    if (req == NULL) {
        if (err_reason != NULL) *err_reason = "null_request";
        return EINVAL;
    }
    if (req->abi_version != TRUSTLAB_ABI_VERSION) {
        if (err_reason != NULL) *err_reason = "bad_abi_version";
        return EINVAL;
    }
    if (req->flags != 0u) {
        if (err_reason != NULL) *err_reason = "nonzero_reserved_flags";
        return EINVAL;
    }
    return EOK;
}

#ifndef TRUSTLAB_AUTH_H
#define TRUSTLAB_AUTH_H

#include "trustlab_protocol.h"
#include <stdbool.h>
#include <stddef.h>
#include <sys/iofunc.h>
#include <sys/types.h>

typedef struct {
    pid_t    pid;
    pid_t    sid;
    uid_t    ruid;
    uid_t    euid;
    gid_t    egid;
    uint32_t ngroups;
} trustlab_caller_t;

int trustlab_get_caller(int scoid, trustlab_caller_t *out);

int trustlab_authorize_command(unsigned dcmd, int ioflag,
                               const trustlab_caller_t *caller,
                               const char **deny_reason);

int trustlab_validate_devctl_bounds(const resmgr_context_t *ctp,
                                    const io_devctl_t *msg,
                                    size_t min_in_bytes,
                                    size_t min_out_bytes);

int trustlab_validate_control_req(const trustlab_control_req_t *req,
                                  const char **err_reason);

int trustlab_validate_reset_req(const trustlab_reset_req_t *req,
                                const char **err_reason);

#endif /* TRUSTLAB_AUTH_H */

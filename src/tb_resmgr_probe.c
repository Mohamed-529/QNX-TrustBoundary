#define _QNX_SOURCE
#include "tb_common.h"

#include <errno.h>
#include <fcntl.h>
#include <secpol/secpol.h>
#include <signal.h>
#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/clientinfo.h>
#include <sys/dispatch.h>
#include <sys/iofunc.h>
#include <sys/neutrino.h>
#include <unistd.h>

static volatile sig_atomic_t g_stop = 0;
static bool g_secure_mode = false;
static tb_telemetry_t g_state = {
    .mock_setpoint_rpm = 1200,
    .actuation_count = 0,
    .last_actor_uid = 0,
};

static void on_sig(int sig) {
    (void)sig;
    g_stop = 1;
}

static int io_read_probe(resmgr_context_t *ctp, io_read_t *msg, RESMGR_OCB_T *raw_ocb) {
    iofunc_ocb_t *ocb = (iofunc_ocb_t *)raw_ocb;
    int status = iofunc_read_verify(ctp, msg, ocb, NULL);
    if (status != EOK) {
        return status;
    }
    if ((msg->i.xtype & _IO_XTYPE_MASK) != _IO_XTYPE_NONE) {
        return ENOSYS;
    }

    char buf[128];
    int len = snprintf(buf, sizeof(buf), "rpm=%d count=%u last_uid=%u\n",
                       g_state.mock_setpoint_rpm, g_state.actuation_count,
                       g_state.last_actor_uid);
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

static int io_devctl_probe(resmgr_context_t *ctp, io_devctl_t *msg, RESMGR_OCB_T *raw_ocb) {
    iofunc_ocb_t *ocb = (iofunc_ocb_t *)raw_ocb;
    int status = iofunc_devctl_default(ctp, msg, ocb);
    if (status != _RESMGR_DEFAULT) {
        return status;
    }

    uid_t client_uid = (uid_t)-1;
    pid_t client_pid = -1;
    if (g_secure_mode) {
        struct _client_info *cinfo = NULL;
        if (ConnectClientInfoExt(ctp->info.scoid, &cinfo, _NTO_CLIENTINFO_GETGROUPS) != 0 ||
            cinfo == NULL) {
            return EACCES;
        }
        client_uid = cinfo->cred.euid;
        client_pid = cinfo->pid;
        ClientInfoExtFree(&cinfo);
    }

    void *data = _DEVCTL_DATA(msg->i);
    int nbytes = 0;

    switch ((unsigned)msg->i.dcmd) {
    case DCMD_TB_GET_TELEMETRY: {
        if (g_secure_mode && client_uid != TB_UID_OBSERVER &&
            client_uid != TB_UID_OPERATOR && client_uid != 0u) {
            fprintf(stderr, "[AUDIT] DENY GET_TELEMETRY pid=%d uid=%u\n",
                    (int)client_pid, (unsigned)client_uid);
            return EPERM;
        }
        memcpy(data, &g_state, sizeof(g_state));
        nbytes = (int)sizeof(g_state);
        break;
    }
    case DCMD_TB_ACTUATE_MOCK: {
        tb_actuate_req_t req;
        memcpy(&req, data, sizeof(req));
        if (g_secure_mode && client_uid != TB_UID_OPERATOR) {
            fprintf(stderr,
                    "[AUDIT] DENY ACTUATE_MOCK pid=%d kernel_euid=%u claimed_role=%u\n",
                    (int)client_pid, (unsigned)client_uid, req.client_claimed_role);
            return EPERM;
        }
        g_state.mock_setpoint_rpm = req.target_rpm;
        g_state.actuation_count++;
        g_state.last_actor_uid = g_secure_mode ? (uint32_t)client_uid : req.client_claimed_role;
        memcpy(data, &req, sizeof(req));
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
    for (int i = 1; i < argc; i++) {
        if (strcmp(argv[i], "--mode") == 0 && i + 1 < argc) {
            i++;
            if (strcmp(argv[i], "secure") == 0) {
                g_secure_mode = true;
            } else if (strcmp(argv[i], "legacy") == 0) {
                g_secure_mode = false;
            } else {
                fprintf(stderr, "Unknown mode: %s\n", argv[i]);
                return 2;
            }
        }
    }

    signal(SIGINT, on_sig);
    signal(SIGTERM, on_sig);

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
    io_funcs.read = io_read_probe;
    io_funcs.devctl = io_devctl_probe;

    static iofunc_mount_t mount_cfg;
    memset(&mount_cfg, 0, sizeof(mount_cfg));
    mount_cfg.conf = IOFUNC_PC_ACL;

    static iofunc_attr_t attr_main;
    static iofunc_attr_t attr_acl;
    iofunc_attr_init(&attr_main, S_IFCHR | 0666, NULL, NULL);
    iofunc_attr_init(&attr_acl, S_IFCHR | 0666, NULL, NULL);
    attr_main.mount = &mount_cfg;
    attr_acl.mount = &mount_cfg;

    int id_main = -1;
    int id_acl = -1;
    if (g_secure_mode) {
        bool perms_main = false;
        bool perms_acl = false;
        id_main = secpol_resmgr_attach(NULL, dpp, &rattr, TB_DEV_PATH,
                                       _FTYPE_ANY, 0, &connect_funcs, &io_funcs,
                                       &attr_main, &perms_main);
        if (id_main == -1) {
            perror("secpol_resmgr_attach main");
            return 1;
        }
        id_acl = secpol_resmgr_attach(NULL, dpp, &rattr, TB_DEV_ACL_PATH,
                                      _FTYPE_ANY, 0, &connect_funcs, &io_funcs,
                                      &attr_acl, &perms_acl);
        if (id_acl == -1) {
            perror("secpol_resmgr_attach acl");
            return 1;
        }
        printf("PROBE_READY mode=secure main_perms_set=%s acl_perms_set=%s\n",
               perms_main ? "true" : "false", perms_acl ? "true" : "false");
    } else {
        id_main = resmgr_attach(dpp, &rattr, TB_DEV_PATH, _FTYPE_ANY, 0,
                                &connect_funcs, &io_funcs, &attr_main);
        if (id_main == -1) {
            perror("resmgr_attach main");
            return 1;
        }
        printf("PROBE_READY mode=legacy main_perms_set=n/a\n");
    }
    fflush(stdout);

    dispatch_context_t *ctp = dispatch_context_alloc(dpp);
    if (ctp == NULL) {
        perror("dispatch_context_alloc");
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

    resmgr_detach(dpp, id_main, _RESMGR_DETACH_ALL);
    if (id_acl != -1) {
        resmgr_detach(dpp, id_acl, _RESMGR_DETACH_ALL);
    }
    return 0;
}

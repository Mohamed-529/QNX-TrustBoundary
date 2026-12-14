/*
 * Reusable QNX 8.0 Secure Resource Manager Starter Template
 */
#define _QNX_SOURCE
#include <devctl.h>
#include <errno.h>
#include <fcntl.h>
#include <secpol/secpol.h>
#include <signal.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <sys/clientinfo.h>
#include <sys/dispatch.h>
#include <sys/iofunc.h>
#include <sys/neutrino.h>
#include <unistd.h>

#define TEMPLATE_DEV_PATH "/dev/my_secure_device"
#define TEMPLATE_UID_OBSERVER 1002u
#define TEMPLATE_UID_OPERATOR 1003u

typedef struct {
    uint32_t abi_version;
    int32_t  value;
} template_msg_t;

#define DCMD_TEMPLATE_READ  __DIOF(_DCMD_MISC, 0x20, template_msg_t)
#define DCMD_TEMPLATE_WRITE __DIOTF(_DCMD_MISC, 0x21, template_msg_t)

static volatile sig_atomic_t g_stop = 0;
static int32_t g_mock_value = 42;

static void on_sig(int sig) {
    (void)sig;
    g_stop = 1;
}

static int template_io_devctl(resmgr_context_t *ctp, io_devctl_t *msg, RESMGR_OCB_T *raw_ocb) {
    iofunc_ocb_t *ocb = (iofunc_ocb_t *)raw_ocb;
    int status = iofunc_devctl_default(ctp, msg, ocb);
    if (status != _RESMGR_DEFAULT) {
        return status;
    }

    struct _client_info *cinfo = NULL;
    if (ConnectClientInfoExt(ctp->info.scoid, &cinfo, _NTO_CLIENTINFO_GETGROUPS) != 0 ||
        cinfo == NULL) {
        return EACCES;
    }
    uid_t caller_uid = cinfo->cred.euid;
    ClientInfoExtFree(&cinfo);

    void *data = _DEVCTL_DATA(msg->i);
    int nbytes = 0;

    switch ((unsigned)msg->i.dcmd) {
    case DCMD_TEMPLATE_READ: {
        if ((ocb->ioflag & _IO_FLAG_RD) == 0) return EBADF;
        if (caller_uid != TEMPLATE_UID_OBSERVER && caller_uid != TEMPLATE_UID_OPERATOR) return EPERM;
        if ((size_t)ctp->info.dstmsglen < sizeof(msg->o) + sizeof(template_msg_t)) return EINVAL;
        template_msg_t out = { .abi_version = 1u, .value = g_mock_value };
        memcpy(data, &out, sizeof(out));
        nbytes = (int)sizeof(out);
        break;
    }
    case DCMD_TEMPLATE_WRITE: {
        if ((ocb->ioflag & _IO_FLAG_WR) == 0) return EBADF;
        if (caller_uid != TEMPLATE_UID_OPERATOR) return EPERM;
        if ((size_t)ctp->info.srcmsglen < sizeof(msg->i) + sizeof(template_msg_t) ||
            msg->i.nbytes < sizeof(template_msg_t)) return EINVAL;
        template_msg_t in;
        memcpy(&in, data, sizeof(in));
        if (in.abi_version != 1u || in.value < 0 || in.value > 1000) return EINVAL;
        g_mock_value = in.value;
        nbytes = (int)sizeof(in);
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

int main(void) {
    signal(SIGINT, on_sig);
    signal(SIGTERM, on_sig);

    dispatch_t *dpp = dispatch_create();
    if (dpp == NULL) return 1;

    resmgr_attr_t rattr;
    memset(&rattr, 0, sizeof(rattr));
    rattr.nparts_max = 1;
    rattr.msg_max_size = 1024;

    static resmgr_connect_funcs_t cfuncs;
    static resmgr_io_funcs_t ifuncs;
    iofunc_func_init(_RESMGR_CONNECT_NFUNCS, &cfuncs, _RESMGR_IO_NFUNCS, &ifuncs);
    ifuncs.devctl = template_io_devctl;

    static iofunc_mount_t mount_cfg;
    memset(&mount_cfg, 0, sizeof(mount_cfg));
    mount_cfg.conf = IOFUNC_PC_ACL;

    static iofunc_attr_t attr;
    iofunc_attr_init(&attr, S_IFCHR | 0600, NULL, NULL);
    attr.mount = &mount_cfg;

    bool perms_set = false;
    int id = secpol_resmgr_attach(NULL, dpp, &rattr, TEMPLATE_DEV_PATH, _FTYPE_ANY, 0,
                                  &cfuncs, &ifuncs, &attr, &perms_set);
    if (id == -1 || !perms_set) {
        if (id != -1) resmgr_detach(dpp, id, _RESMGR_DETACH_ALL);
        dispatch_destroy(dpp);
        return 3;
    }

    dispatch_context_t *ctp = dispatch_context_alloc(dpp);
    while (ctp != NULL && !g_stop) {
        if (dispatch_block(ctp) == NULL) break;
        dispatch_handler(ctp);
    }
    if (ctp != NULL) dispatch_context_free(ctp);
    resmgr_detach(dpp, id, _RESMGR_DETACH_ALL);
    dispatch_destroy(dpp);
    return 0;
}

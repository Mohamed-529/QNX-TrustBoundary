/*
 * X08 Natively Verified Adaptation: Industrial Automation Mock PLC (/dev/plc_mock)
 * Adapted from template/secure_resmgr_template.c.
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

#define PLC_DEV_PATH "/dev/plc_mock"
#define PLC_UID_SCADA_OBSERVER 1002u
#define PLC_UID_PLC_OPERATOR   1003u

typedef struct {
    uint32_t abi_version;
    uint32_t valve_pct;
    uint32_t pressure_kpa;
    uint32_t last_actor_uid;
} plc_status_t;

typedef struct {
    uint32_t abi_version;
    uint32_t target_valve_pct; /* Valid: 0..100 */
} plc_valve_cmd_t;

#define DCMD_PLC_STATUS    __DIOF(_DCMD_MISC, 0x30, plc_status_t)
#define DCMD_PLC_SET_VALVE __DIOTF(_DCMD_MISC, 0x31, plc_valve_cmd_t)

static volatile sig_atomic_t g_stop = 0;
static plc_status_t g_plc = { .abi_version = 1u, .valve_pct = 25u, .pressure_kpa = 410u, .last_actor_uid = 0u };

static void on_sig(int sig) { (void)sig; g_stop = 1; }

static int plc_io_devctl(resmgr_context_t *ctp, io_devctl_t *msg, RESMGR_OCB_T *raw_ocb) {
    iofunc_ocb_t *ocb = (iofunc_ocb_t *)raw_ocb;
    int status = iofunc_devctl_default(ctp, msg, ocb);
    if (status != _RESMGR_DEFAULT) return status;

    struct _client_info *cinfo = NULL;
    if (ConnectClientInfoExt(ctp->info.scoid, &cinfo, _NTO_CLIENTINFO_GETGROUPS) != 0 || cinfo == NULL) {
        return EACCES;
    }
    uid_t caller_uid = cinfo->cred.euid;
    ClientInfoExtFree(&cinfo);

    void *data = _DEVCTL_DATA(msg->i);
    int nbytes = 0;

    switch ((unsigned)msg->i.dcmd) {
    case DCMD_PLC_STATUS: {
        if ((ocb->ioflag & _IO_FLAG_RD) == 0) return EBADF;
        if (caller_uid != PLC_UID_SCADA_OBSERVER && caller_uid != PLC_UID_PLC_OPERATOR) return EPERM;
        if ((size_t)ctp->info.dstmsglen < sizeof(msg->o) + sizeof(plc_status_t)) return EINVAL;
        memcpy(data, &g_plc, sizeof(g_plc));
        nbytes = (int)sizeof(g_plc);
        break;
    }
    case DCMD_PLC_SET_VALVE: {
        if ((ocb->ioflag & _IO_FLAG_WR) == 0) return EBADF;
        if (caller_uid != PLC_UID_PLC_OPERATOR) return EPERM;
        if ((size_t)ctp->info.srcmsglen < sizeof(msg->i) + sizeof(plc_valve_cmd_t) ||
            msg->i.nbytes < sizeof(plc_valve_cmd_t)) return EINVAL;
        plc_valve_cmd_t cmd;
        memcpy(&cmd, data, sizeof(cmd));
        if (cmd.abi_version != 1u || cmd.target_valve_pct > 100u) return EINVAL;
        g_plc.valve_pct = cmd.target_valve_pct;
        g_plc.pressure_kpa = 300u + (cmd.target_valve_pct * 4u);
        g_plc.last_actor_uid = (uint32_t)caller_uid;
        nbytes = (int)sizeof(cmd);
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
    ifuncs.devctl = plc_io_devctl;

    static iofunc_mount_t mount_cfg;
    memset(&mount_cfg, 0, sizeof(mount_cfg));
    mount_cfg.conf = IOFUNC_PC_ACL;

    static iofunc_attr_t attr;
    iofunc_attr_init(&attr, S_IFCHR | 0600, NULL, NULL);
    attr.mount = &mount_cfg;

    bool perms_set = false;
    int id = secpol_resmgr_attach(NULL, dpp, &rattr, PLC_DEV_PATH, _FTYPE_ANY, 0,
                                  &cfuncs, &ifuncs, &attr, &perms_set);
    if (id == -1 || !perms_set) {
        if (id != -1) resmgr_detach(dpp, id, _RESMGR_DETACH_ALL);
        dispatch_destroy(dpp);
        return 3;
    }
    printf("PLC_ADAPTATION_READY path=%s perms_set=true\n", PLC_DEV_PATH);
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

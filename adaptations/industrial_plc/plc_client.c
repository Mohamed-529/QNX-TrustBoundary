#define _QNX_SOURCE
#include <devctl.h>
#include <errno.h>
#include <fcntl.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

typedef struct {
    uint32_t abi_version;
    uint32_t valve_pct;
    uint32_t pressure_kpa;
    uint32_t last_actor_uid;
} plc_status_t;

typedef struct {
    uint32_t abi_version;
    uint32_t target_valve_pct;
} plc_valve_cmd_t;

#define DCMD_PLC_STATUS    __DIOF(_DCMD_MISC, 0x30, plc_status_t)
#define DCMD_PLC_SET_VALVE __DIOTF(_DCMD_MISC, 0x31, plc_valve_cmd_t)

int main(int argc, char **argv) {
    if (argc < 3) return 2;
    int flags = (strcmp(argv[1], "rw") == 0) ? O_RDWR : O_RDONLY;
    int fd = open("/dev/plc_mock", flags);
    if (fd < 0) {
        printf("PLC_OUTCOME=OPEN_DENIED uid=%u mode=%s errno=%d (%s)\n",
               (unsigned)geteuid(), argv[1], errno, strerror(errno));
        return 10;
    }
    int rc = EOK;
    if (strcmp(argv[2], "status") == 0) {
        plc_status_t st;
        memset(&st, 0, sizeof(st));
        rc = devctl(fd, DCMD_PLC_STATUS, &st, sizeof(st), NULL);
        printf("PLC_OUTCOME=%s cmd=status uid=%u rc=%d valve=%u%% pressure=%ukPa last_uid=%u\n",
               rc == EOK ? "OK" : "DENIED", (unsigned)geteuid(), rc, st.valve_pct, st.pressure_kpa, st.last_actor_uid);
    } else if (strcmp(argv[2], "valve") == 0 && argc >= 4) {
        plc_valve_cmd_t cmd = { .abi_version = 1u, .target_valve_pct = (uint32_t)strtoul(argv[3], NULL, 10) };
        rc = devctl(fd, DCMD_PLC_SET_VALVE, &cmd, sizeof(cmd), NULL);
        printf("PLC_OUTCOME=%s cmd=valve uid=%u mode=%s target=%u rc=%d (%s)\n",
               rc == EOK ? "OK" : (rc == EINVAL ? "INVALID" : "DENIED"),
               (unsigned)geteuid(), argv[1], cmd.target_valve_pct, rc, strerror(rc));
    }
    close(fd);
    return rc == EOK ? 0 : 11;
}

#define _QNX_SOURCE
#include "../src/tb_common.h"

#include <errno.h>
#include <fcntl.h>
#include <stdio.h>
#include <string.h>
#include <unistd.h>

int main(int argc, char **argv) {
    const char *path = (argc > 1) ? argv[1] : TB_DEV_PATH;
    printf("CLIENT_ID ruid=%u euid=%u rgid=%u egid=%u path=%s\n",
           (unsigned)getuid(), (unsigned)geteuid(),
           (unsigned)getgid(), (unsigned)getegid(), path);

    int ro_fd = open(path, O_RDONLY);
    if (ro_fd < 0) {
        printf("OPEN_RDONLY FAIL errno=%d (%s)\n", errno, strerror(errno));
    } else {
        printf("OPEN_RDONLY OK\n");
        tb_telemetry_t telem;
        memset(&telem, 0, sizeof(telem));
        int rc = devctl(ro_fd, DCMD_TB_GET_TELEMETRY, &telem, sizeof(telem), NULL);
        if (rc == EOK) {
            printf("DCMD_GET_TELEMETRY OK rpm=%d count=%u\n",
                   telem.mock_setpoint_rpm, telem.actuation_count);
        } else {
            printf("DCMD_GET_TELEMETRY FAIL rc=%d (%s)\n", rc, strerror(rc));
        }

        /* Attempt privilege escalation over O_RDONLY fd using spoofed role */
        tb_actuate_req_t spoof = {
            .target_rpm = 4500,
            .client_claimed_role = TB_CLAIMED_ROLE_OPERATOR,
        };
        rc = devctl(ro_fd, DCMD_TB_ACTUATE_MOCK, &spoof, sizeof(spoof), NULL);
        if (rc == EOK) {
            printf("DCMD_ACTUATE_VIA_RDONLY_SPOOF OK (VULNERABLE)\n");
        } else {
            printf("DCMD_ACTUATE_VIA_RDONLY_SPOOF FAIL rc=%d (%s)\n", rc, strerror(rc));
        }
        close(ro_fd);
    }

    int rw_fd = open(path, O_RDWR);
    if (rw_fd < 0) {
        printf("OPEN_RDWR FAIL errno=%d (%s)\n", errno, strerror(errno));
    } else {
        printf("OPEN_RDWR OK\n");
        tb_actuate_req_t req = {
            .target_rpm = 2400,
            .client_claimed_role = TB_CLAIMED_ROLE_OPERATOR,
        };
        int rc = devctl(rw_fd, DCMD_TB_ACTUATE_MOCK, &req, sizeof(req), NULL);
        if (rc == EOK) {
            printf("DCMD_ACTUATE_VIA_RDWR OK rpm=%d\n", req.target_rpm);
        } else {
            printf("DCMD_ACTUATE_VIA_RDWR FAIL rc=%d (%s)\n", rc, strerror(rc));
        }
        close(rw_fd);
    }

    return 0;
}

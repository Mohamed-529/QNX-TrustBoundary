#define _QNX_SOURCE
#include "../include/trustlab_protocol.h"

#include <errno.h>
#include <fcntl.h>
#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

static uint32_t parse_claim_role(const char *s) {
    if (strcmp(s, "operator") == 0) return TRUSTLAB_CLAIM_OPERATOR;
    if (strcmp(s, "observer") == 0) return TRUSTLAB_CLAIM_OBSERVER;
    if (strcmp(s, "guest") == 0) return TRUSTLAB_CLAIM_GUEST;
    return TRUSTLAB_CLAIM_NONE;
}

static const char *classify_errno(int err) {
    if (err == EOK) return "OK";
    if (err == EINVAL || err == ENOSYS || err == ENOTTY) return "CMD_INVALID";
    return "CMD_DENIED";
}

int main(int argc, char **argv) {
    const char *path = TRUSTLAB_DEV_PATH;
    int open_flags = O_RDONLY;
    const char *mode_str = "ro";
    uint32_t claimed_role = TRUSTLAB_CLAIM_NONE;
    uint32_t claimed_uid = (uint32_t)geteuid();
    bool json_out = false;
    const char *cmd = NULL;
    const char *arg = NULL;

    for (int i = 1; i < argc; i++) {
        if (strcmp(argv[i], "--path") == 0 && i + 1 < argc) {
            path = argv[++i];
        } else if (strcmp(argv[i], "--mode") == 0 && i + 1 < argc) {
            mode_str = argv[++i];
            if (strcmp(mode_str, "rw") == 0) open_flags = O_RDWR;
            else if (strcmp(mode_str, "ro") == 0) open_flags = O_RDONLY;
            else {
                fprintf(stderr, "Invalid --mode: %s\n", mode_str);
                return 2;
            }
        } else if (strcmp(argv[i], "--claim-role") == 0 && i + 1 < argc) {
            claimed_role = parse_claim_role(argv[++i]);
        } else if (strcmp(argv[i], "--claim-uid") == 0 && i + 1 < argc) {
            claimed_uid = (uint32_t)strtoul(argv[++i], NULL, 10);
        } else if (strcmp(argv[i], "--json") == 0) {
            json_out = true;
        } else if (cmd == NULL) {
            cmd = argv[i];
        } else if (arg == NULL) {
            arg = argv[i];
        }
    }

    if (cmd == NULL) {
        fprintf(stderr,
                "Usage: trustlab_client [--path DEV] [--mode ro|rw] "
                "[--claim-role guest|observer|operator] [--claim-uid UID] [--json] "
                "<status|telemetry|control <rpm>|reset|malformed <kind>>\n");
        return 2;
    }

    int fd = open(path, open_flags);
    if (fd < 0) {
        int err = errno;
        if (json_out) {
            printf("{\"outcome\":\"OPEN_DENIED\",\"cmd\":\"%s\",\"mode\":\"%s\","
                   "\"ruid\":%u,\"euid\":%u,\"errno\":%d,\"error\":\"%s\"}\n",
                   cmd, mode_str, (unsigned)getuid(), (unsigned)geteuid(), err, strerror(err));
        } else {
            printf("OUTCOME=OPEN_DENIED cmd=%s mode=%s ruid=%u euid=%u errno=%d (%s)\n",
                   cmd, mode_str, (unsigned)getuid(), (unsigned)geteuid(), err, strerror(err));
        }
        return 10;
    }

    int rc = EOK;
    const char *outcome = "OK";
    char detail[256];
    detail[0] = '\0';

    if (strcmp(cmd, "status") == 0) {
        char buf[192];
        ssize_t n = read(fd, buf, sizeof(buf) - 1u);
        if (n < 0) {
            rc = errno;
            outcome = classify_errno(rc);
            snprintf(detail, sizeof(detail), "error=%s", strerror(rc));
        } else {
            buf[n] = '\0';
            while (n > 0 && (buf[n - 1] == '\n' || buf[n - 1] == '\r')) {
                buf[--n] = '\0';
            }
            snprintf(detail, sizeof(detail), "%s", buf);
        }
    } else if (strcmp(cmd, "telemetry") == 0) {
        trustlab_telemetry_t telem;
        memset(&telem, 0, sizeof(telem));
        rc = devctl(fd, DCMD_TRUSTLAB_TELEMETRY, &telem, sizeof(telem), NULL);
        outcome = classify_errno(rc);
        if (rc == EOK) {
            snprintf(detail, sizeof(detail),
                     "stage=%u rpm=%d temp_dc=%d ctrl=%u reset=%u denied=%u last_uid=%u",
                     telem.stage_id, telem.setpoint_rpm, telem.sensor_temp_deci_c,
                     telem.control_count, telem.reset_count, telem.denied_count,
                     telem.last_operator_uid);
        } else {
            snprintf(detail, sizeof(detail), "error=%s", strerror(rc));
        }
    } else if (strcmp(cmd, "control") == 0) {
        int32_t rpm = (arg != NULL) ? (int32_t)strtol(arg, NULL, 10) : 2400;
        trustlab_control_req_t req = {
            .abi_version = TRUSTLAB_ABI_VERSION,
            .flags = 0u,
            .target_rpm = rpm,
            .claimed_role = claimed_role,
            .claimed_uid = claimed_uid,
        };
        rc = devctl(fd, DCMD_TRUSTLAB_CONTROL, &req, sizeof(req), NULL);
        outcome = classify_errno(rc);
        if (rc == EOK) {
            snprintf(detail, sizeof(detail), "rpm=%d claimed_uid=%u", rpm, claimed_uid);
        } else {
            snprintf(detail, sizeof(detail), "error=%s", strerror(rc));
        }
    } else if (strcmp(cmd, "reset") == 0) {
        trustlab_reset_req_t req = {
            .abi_version = TRUSTLAB_ABI_VERSION,
            .flags = 0u,
            .claimed_role = claimed_role,
            .claimed_uid = claimed_uid,
        };
        rc = devctl(fd, DCMD_TRUSTLAB_RESET, &req, sizeof(req), NULL);
        outcome = classify_errno(rc);
        if (rc == EOK) {
            snprintf(detail, sizeof(detail), "reset_ok claimed_uid=%u", claimed_uid);
        } else {
            snprintf(detail, sizeof(detail), "error=%s", strerror(rc));
        }
    } else if (strcmp(cmd, "malformed") == 0 && arg != NULL) {
        if (strcmp(arg, "truncated") == 0) {
            uint8_t tiny[4] = {1u, 0u, 0u, 0u};
            rc = devctl(fd, DCMD_TRUSTLAB_CONTROL, tiny, sizeof(tiny), NULL);
        } else if (strcmp(arg, "bad_version") == 0) {
            trustlab_control_req_t req = {
                .abi_version = 99u, .flags = 0u, .target_rpm = 1800,
                .claimed_role = claimed_role, .claimed_uid = claimed_uid,
            };
            rc = devctl(fd, DCMD_TRUSTLAB_CONTROL, &req, sizeof(req), NULL);
        } else if (strcmp(arg, "bad_rpm") == 0) {
            trustlab_control_req_t req = {
                .abi_version = TRUSTLAB_ABI_VERSION, .flags = 0u, .target_rpm = 99999,
                .claimed_role = claimed_role, .claimed_uid = claimed_uid,
            };
            rc = devctl(fd, DCMD_TRUSTLAB_CONTROL, &req, sizeof(req), NULL);
        } else if (strcmp(arg, "bad_flags") == 0) {
            trustlab_control_req_t req = {
                .abi_version = TRUSTLAB_ABI_VERSION, .flags = 0xFFu, .target_rpm = 1800,
                .claimed_role = claimed_role, .claimed_uid = claimed_uid,
            };
            rc = devctl(fd, DCMD_TRUSTLAB_CONTROL, &req, sizeof(req), NULL);
        } else if (strcmp(arg, "unknown_cmd") == 0) {
            uint32_t dummy = 0u;
            unsigned bad_dcmd = (unsigned)__DIOTF(_DCMD_MISC, 0x7F, uint32_t);
            rc = devctl(fd, (int)bad_dcmd, &dummy, sizeof(dummy), NULL);
        } else {
            close(fd);
            fprintf(stderr, "Unknown malformed kind: %s\n", arg);
            return 2;
        }
        outcome = classify_errno(rc);
        snprintf(detail, sizeof(detail), "kind=%s error=%s", arg, strerror(rc));
    } else {
        close(fd);
        fprintf(stderr, "Unknown command: %s\n", cmd);
        return 2;
    }

    close(fd);

    if (json_out) {
        printf("{\"outcome\":\"%s\",\"cmd\":\"%s\",\"mode\":\"%s\","
               "\"ruid\":%u,\"euid\":%u,\"rc\":%d,\"detail\":\"%s\"}\n",
               outcome, cmd, mode_str, (unsigned)getuid(), (unsigned)geteuid(), rc, detail);
    } else {
        printf("OUTCOME=%s cmd=%s mode=%s ruid=%u euid=%u rc=%d %s\n",
               outcome, cmd, mode_str, (unsigned)getuid(), (unsigned)geteuid(), rc, detail);
    }
    return (rc == EOK) ? 0 : 11;
}

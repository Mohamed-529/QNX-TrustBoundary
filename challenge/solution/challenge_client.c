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
    uint32_t profile;
    uint32_t result_code;
} trustlab_selftest_req_t;

#define DCMD_TRUSTLAB_SELF_TEST __DIOTF(_DCMD_MISC, 0x13, trustlab_selftest_req_t)

int main(int argc, char **argv) {
    if (argc < 3) return 2;
    int flags = (strcmp(argv[1], "rw") == 0) ? O_RDWR : O_RDONLY;
    uint32_t profile = (uint32_t)strtoul(argv[2], NULL, 10);
    int fd = open("/dev/trustlab", flags);
    if (fd < 0) {
        printf("OPEN_DENIED errno=%d (%s)\n", errno, strerror(errno));
        return 10;
    }
    trustlab_selftest_req_t req = { .abi_version = 1u, .profile = profile, .result_code = 0u };
    int rc = devctl(fd, DCMD_TRUSTLAB_SELF_TEST, &req, sizeof(req), NULL);
    close(fd);
    printf("SELF_TEST uid=%u mode=%s profile=%u rc=%d (%s) result_code=%u\n",
           (unsigned)geteuid(), argv[1], profile, rc, strerror(rc), req.result_code);
    return (rc == EOK) ? 0 : 11;
}

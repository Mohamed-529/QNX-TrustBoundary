/*
 * X09: Native QNX 8.0 ClockCycles() Security Overhead Benchmark
 * Measures open()+close(), DCMD_TRUSTLAB_TELEMETRY, and DCMD_TRUSTLAB_CONTROL
 * using identical authorized Operator (1003) O_RDWR requests across Stages A/B/C.
 */
#define _QNX_SOURCE
#include "../include/trustlab_protocol.h"

#include <errno.h>
#include <fcntl.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/neutrino.h>
#include <sys/syspage.h>
#include <unistd.h>

int main(int argc, char **argv) {
    const char *path = TRUSTLAB_DEV_PATH;
    const char *stage = "A";
    int trial = 1;
    int warmup = 25;
    int samples = 200;

    for (int i = 1; i < argc; i++) {
        if (strcmp(argv[i], "--stage") == 0 && i + 1 < argc) stage = argv[++i];
        else if (strcmp(argv[i], "--trial") == 0 && i + 1 < argc) trial = atoi(argv[++i]);
        else if (strcmp(argv[i], "--warmup") == 0 && i + 1 < argc) warmup = atoi(argv[++i]);
        else if (strcmp(argv[i], "--samples") == 0 && i + 1 < argc) samples = atoi(argv[++i]);
    }

    uint64_t cps = SYSPAGE_ENTRY(qtime)->cycles_per_sec;
    if (cps == 0u) {
        fprintf(stderr, "cycles_per_sec is zero\n");
        return 1;
    }

    /* 1. Measure open() + close() */
    for (int i = 0; i < warmup; i++) {
        int fd = open(path, O_RDWR);
        if (fd < 0) { perror("warmup open"); return 2; }
        close(fd);
    }
    for (int i = 0; i < samples; i++) {
        uint64_t t0 = ClockCycles();
        int fd = open(path, O_RDWR);
        if (fd < 0) { perror("open"); return 2; }
        close(fd);
        uint64_t t1 = ClockCycles();
        double us = ((double)(t1 - t0) * 1e6) / (double)cps;
        printf("%s,%d,open_close,%d,%.3f,%llu\n", stage, trial, i, us, (unsigned long long)(t1 - t0));
    }

    int fd = open(path, O_RDWR);
    if (fd < 0) { perror("open rw"); return 2; }

    /* 2. Measure DCMD_TRUSTLAB_TELEMETRY */
    trustlab_telemetry_t telem;
    for (int i = 0; i < warmup; i++) {
        if (devctl(fd, DCMD_TRUSTLAB_TELEMETRY, &telem, sizeof(telem), NULL) != EOK) return 3;
    }
    for (int i = 0; i < samples; i++) {
        uint64_t t0 = ClockCycles();
        int rc = devctl(fd, DCMD_TRUSTLAB_TELEMETRY, &telem, sizeof(telem), NULL);
        uint64_t t1 = ClockCycles();
        if (rc != EOK) { fprintf(stderr, "telemetry rc=%d\n", rc); close(fd); return 3; }
        double us = ((double)(t1 - t0) * 1e6) / (double)cps;
        printf("%s,%d,telemetry,%d,%.3f,%llu\n", stage, trial, i, us, (unsigned long long)(t1 - t0));
    }

    /* 3. Measure DCMD_TRUSTLAB_CONTROL */
    trustlab_control_req_t req = {
        .abi_version = TRUSTLAB_ABI_VERSION,
        .flags = 0u,
        .target_rpm = 2000,
        .claimed_role = TRUSTLAB_CLAIM_OPERATOR,
        .claimed_uid = TRUSTLAB_UID_OPERATOR,
    };
    for (int i = 0; i < warmup; i++) {
        if (devctl(fd, DCMD_TRUSTLAB_CONTROL, &req, sizeof(req), NULL) != EOK) return 4;
    }
    for (int i = 0; i < samples; i++) {
        req.target_rpm = 1500 + (i % 500);
        uint64_t t0 = ClockCycles();
        int rc = devctl(fd, DCMD_TRUSTLAB_CONTROL, &req, sizeof(req), NULL);
        uint64_t t1 = ClockCycles();
        if (rc != EOK) { fprintf(stderr, "control rc=%d\n", rc); close(fd); return 4; }
        double us = ((double)(t1 - t0) * 1e6) / (double)cps;
        printf("%s,%d,control,%d,%.3f,%llu\n", stage, trial, i, us, (unsigned long long)(t1 - t0));
    }

    close(fd);
    return 0;
}

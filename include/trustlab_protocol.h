#ifndef TRUSTLAB_PROTOCOL_H
#define TRUSTLAB_PROTOCOL_H

#include <devctl.h>
#include <stdint.h>

#define TRUSTLAB_DEV_PATH "/dev/trustlab"

#define TRUSTLAB_ABI_VERSION 1u
#define TRUSTLAB_MIN_RPM     0
#define TRUSTLAB_MAX_RPM     6000
#define TRUSTLAB_DEFAULT_RPM 1200

#define TRUSTLAB_UID_GUEST    1001u
#define TRUSTLAB_UID_OBSERVER 1002u
#define TRUSTLAB_UID_OPERATOR 1003u

#define TRUSTLAB_CLAIM_NONE     0u
#define TRUSTLAB_CLAIM_GUEST    1u
#define TRUSTLAB_CLAIM_OBSERVER 2u
#define TRUSTLAB_CLAIM_OPERATOR 999u

#define TRUSTLAB_STAGE_LEGACY   1u
#define TRUSTLAB_STAGE_POLICY   2u
#define TRUSTLAB_STAGE_HARDENED 3u

typedef struct {
    uint32_t abi_version;
    uint32_t stage_id;
    int32_t  setpoint_rpm;
    int32_t  sensor_temp_deci_c;
    uint32_t control_count;
    uint32_t reset_count;
    uint32_t denied_count;
    uint32_t last_operator_uid;
} trustlab_telemetry_t;

typedef struct {
    uint32_t abi_version;
    uint32_t flags;
    int32_t  target_rpm;
    /* Deliberately untrusted: Stage C must ignore these and use ConnectClientInfoExt(). */
    uint32_t claimed_role;
    uint32_t claimed_uid;
} trustlab_control_req_t;

typedef struct {
    uint32_t abi_version;
    uint32_t flags;
    uint32_t claimed_role;
    uint32_t claimed_uid;
} trustlab_reset_req_t;

_Static_assert(sizeof(trustlab_telemetry_t) == 32, "trustlab_telemetry_t size mismatch");
_Static_assert(sizeof(trustlab_control_req_t) == 20, "trustlab_control_req_t size mismatch");
_Static_assert(sizeof(trustlab_reset_req_t) == 16, "trustlab_reset_req_t size mismatch");

#define DCMD_TRUSTLAB_TELEMETRY __DIOF(_DCMD_MISC, 0x10, trustlab_telemetry_t)
#define DCMD_TRUSTLAB_CONTROL   __DIOTF(_DCMD_MISC, 0x11, trustlab_control_req_t)
#define DCMD_TRUSTLAB_RESET     __DIOTF(_DCMD_MISC, 0x12, trustlab_reset_req_t)

#endif /* TRUSTLAB_PROTOCOL_H */

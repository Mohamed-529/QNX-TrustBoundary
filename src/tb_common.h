#ifndef TB_COMMON_H
#define TB_COMMON_H

#include <devctl.h>
#include <stdint.h>

#define TB_DEV_PATH "/dev/tb_probe"
#define TB_DEV_ACL_PATH "/dev/tb_probe_acl"

#define TB_UID_GUEST    1001u
#define TB_UID_OBSERVER 1002u
#define TB_UID_OPERATOR 1003u

/* Deliberately untrusted client-claimed role values to prove server ignores them. */
#define TB_CLAIMED_ROLE_GUEST    1u
#define TB_CLAIMED_ROLE_OBSERVER 2u
#define TB_CLAIMED_ROLE_OPERATOR 999u

typedef struct {
    int32_t  mock_setpoint_rpm;
    uint32_t actuation_count;
    uint32_t last_actor_uid;
} tb_telemetry_t;

typedef struct {
    int32_t  target_rpm;
    uint32_t client_claimed_role; /* Untrusted! Server must use kernel _client_info. */
} tb_actuate_req_t;

#define DCMD_TB_GET_TELEMETRY __DIOF(_DCMD_MISC, 1, tb_telemetry_t)
#define DCMD_TB_ACTUATE_MOCK  __DIOTF(_DCMD_MISC, 2, tb_actuate_req_t)

#endif /* TB_COMMON_H */

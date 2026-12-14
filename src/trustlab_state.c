#define _QNX_SOURCE
#include "trustlab_state.h"

#include <pthread.h>
#include <stdio.h>

static pthread_mutex_t g_state_lock = PTHREAD_MUTEX_INITIALIZER;
static trustlab_telemetry_t g_state;

static int32_t compute_mock_temp(int32_t rpm) {
    return 240 + (rpm / 50);
}

void trustlab_state_init(uint32_t stage_id) {
    pthread_mutex_lock(&g_state_lock);
    g_state.abi_version = TRUSTLAB_ABI_VERSION;
    g_state.stage_id = stage_id;
    g_state.setpoint_rpm = TRUSTLAB_DEFAULT_RPM;
    g_state.sensor_temp_deci_c = compute_mock_temp(TRUSTLAB_DEFAULT_RPM);
    g_state.control_count = 0u;
    g_state.reset_count = 0u;
    g_state.denied_count = 0u;
    g_state.last_operator_uid = 0u;
    pthread_mutex_unlock(&g_state_lock);
}

void trustlab_state_snapshot(trustlab_telemetry_t *out) {
    pthread_mutex_lock(&g_state_lock);
    *out = g_state;
    pthread_mutex_unlock(&g_state_lock);
}

void trustlab_state_apply_control(int32_t target_rpm, uint32_t actor_uid,
                                  trustlab_telemetry_t *out) {
    pthread_mutex_lock(&g_state_lock);
    g_state.setpoint_rpm = target_rpm;
    g_state.sensor_temp_deci_c = compute_mock_temp(target_rpm);
    g_state.control_count++;
    g_state.last_operator_uid = actor_uid;
    if (out != NULL) {
        *out = g_state;
    }
    pthread_mutex_unlock(&g_state_lock);
}

void trustlab_state_apply_reset(uint32_t actor_uid, trustlab_telemetry_t *out) {
    pthread_mutex_lock(&g_state_lock);
    g_state.setpoint_rpm = TRUSTLAB_DEFAULT_RPM;
    g_state.sensor_temp_deci_c = compute_mock_temp(TRUSTLAB_DEFAULT_RPM);
    g_state.reset_count++;
    g_state.last_operator_uid = actor_uid;
    if (out != NULL) {
        *out = g_state;
    }
    pthread_mutex_unlock(&g_state_lock);
}

void trustlab_state_record_denial(void) {
    pthread_mutex_lock(&g_state_lock);
    g_state.denied_count++;
    pthread_mutex_unlock(&g_state_lock);
}

int trustlab_state_format_text(char *buf, size_t buf_len) {
    trustlab_telemetry_t snap;
    trustlab_state_snapshot(&snap);
    return snprintf(buf, buf_len,
                    "abi=%u stage=%u rpm=%d temp_dc=%d ctrl=%u reset=%u denied=%u last_uid=%u\n",
                    snap.abi_version, snap.stage_id, snap.setpoint_rpm,
                    snap.sensor_temp_deci_c, snap.control_count, snap.reset_count,
                    snap.denied_count, snap.last_operator_uid);
}

void trustlab_audit_log(const char *stage_tag, const char *decision,
                        const char *cmd_name, pid_t pid, uid_t euid,
                        gid_t egid, int ioflag, uint32_t claimed_uid,
                        const char *reason) {
    fprintf(stderr,
            "[AUDIT] stage=%s decision=%s cmd=%s pid=%d kernel_euid=%u kernel_egid=%u "
            "ioflag=0x%x claimed_uid=%u reason=%s\n",
            stage_tag, decision, cmd_name, (int)pid, (unsigned)euid,
            (unsigned)egid, ioflag, claimed_uid, reason);
    fflush(stderr);
}

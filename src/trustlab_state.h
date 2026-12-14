#ifndef TRUSTLAB_STATE_H
#define TRUSTLAB_STATE_H

#include "trustlab_protocol.h"
#include <sys/types.h>

void trustlab_state_init(uint32_t stage_id);
void trustlab_state_snapshot(trustlab_telemetry_t *out);
void trustlab_state_apply_control(int32_t target_rpm, uint32_t actor_uid,
                                  trustlab_telemetry_t *out);
void trustlab_state_apply_reset(uint32_t actor_uid, trustlab_telemetry_t *out);
void trustlab_state_record_denial(void);
int  trustlab_state_format_text(char *buf, size_t buf_len);

void trustlab_audit_log(const char *stage_tag, const char *decision,
                        const char *cmd_name, pid_t pid, uid_t euid,
                        gid_t egid, int ioflag, uint32_t claimed_uid,
                        const char *reason);

#endif /* TRUSTLAB_STATE_H */

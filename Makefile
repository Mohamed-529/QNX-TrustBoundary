# QNX-TrustBoundary — Native QNX 8.0 Build & Verification Makefile
QCC        ?= qcc
TARGET_V   ?= gcc_ntox86_64
CFLAGS     ?= -std=c11 -Wall -Wextra -Werror -Wpedantic -Wformat=2 -Wshadow -Wpointer-arith -Wstrict-prototypes -Wmissing-prototypes -O2
SECPOLC    ?= secpolcompile
BUILD_DIR  := build

STAGE_A_SRCS := src/stage_a_legacy.c src/trustlab_state.c src/trustlab_auth.c
STAGE_B_SRCS := src/stage_b_policy.c src/trustlab_state.c src/trustlab_auth.c
STAGE_C_SRCS := src/stage_c_hardened.c src/trustlab_state.c src/trustlab_auth.c

.PHONY: all stages policy deploy verify clean

all: stages policy $(BUILD_DIR)/trustlab_client $(BUILD_DIR)/secure_resmgr_template $(BUILD_DIR)/env_probe

stages: $(BUILD_DIR)/trustlab_stage_a $(BUILD_DIR)/trustlab_stage_b $(BUILD_DIR)/trustlab_stage_c

$(BUILD_DIR):
	mkdir -p $(BUILD_DIR)

$(BUILD_DIR)/trustlab_stage_a: $(STAGE_A_SRCS) include/trustlab_protocol.h src/trustlab_state.h src/trustlab_auth.h | $(BUILD_DIR)
	$(QCC) -V$(TARGET_V) $(CFLAGS) -Iinclude -Isrc $(STAGE_A_SRCS) -o $@

$(BUILD_DIR)/trustlab_stage_b: $(STAGE_B_SRCS) include/trustlab_protocol.h src/trustlab_state.h src/trustlab_auth.h | $(BUILD_DIR)
	$(QCC) -V$(TARGET_V) $(CFLAGS) -Iinclude -Isrc $(STAGE_B_SRCS) -lsecpol -o $@

$(BUILD_DIR)/trustlab_stage_c: $(STAGE_C_SRCS) include/trustlab_protocol.h src/trustlab_state.h src/trustlab_auth.h | $(BUILD_DIR)
	$(QCC) -V$(TARGET_V) $(CFLAGS) -Iinclude -Isrc $(STAGE_C_SRCS) -lsecpol -o $@

$(BUILD_DIR)/trustlab_client: clients/trustlab_client.c include/trustlab_protocol.h | $(BUILD_DIR)
	$(QCC) -V$(TARGET_V) $(CFLAGS) -Iinclude $< -o $@

$(BUILD_DIR)/secure_resmgr_template: template/secure_resmgr_template.c | $(BUILD_DIR)
	$(QCC) -V$(TARGET_V) $(CFLAGS) $< -lsecpol -o $@

$(BUILD_DIR)/env_probe: src/env_probe.c | $(BUILD_DIR)
	$(QCC) -V$(TARGET_V) $(CFLAGS) $< -lsecpol -o $@

policy: $(BUILD_DIR)/trustlab.bin $(BUILD_DIR)/nonmatching.bin

$(BUILD_DIR)/trustlab.bin: policies/trustlab.secpol | $(BUILD_DIR)
	$(SECPOLC) -o $@ $<

$(BUILD_DIR)/nonmatching.bin: policies/nonmatching.secpol | $(BUILD_DIR)
	$(SECPOLC) -o $@ $<

deploy: all
	./scripts/deploy.sh $(BUILD_DIR)/trustlab_stage_a trustlab_stage_a
	./scripts/deploy.sh $(BUILD_DIR)/trustlab_stage_b trustlab_stage_b
	./scripts/deploy.sh $(BUILD_DIR)/trustlab_stage_c trustlab_stage_c
	./scripts/deploy.sh $(BUILD_DIR)/trustlab_client trustlab_client
	./scripts/deploy.sh $(BUILD_DIR)/trustlab.bin trustlab.bin
	./scripts/deploy.sh $(BUILD_DIR)/nonmatching.bin nonmatching.bin

verify:
	python3 tests/run_verification_suite.py

clean:
	rm -rf $(BUILD_DIR)

#!/usr/bin/env bash
set -euo pipefail
TB_SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "$TB_SCRIPT_DIR/../../scripts/env.sh"

mkdir -p "$TB_ROOT/build"
qcc -Vgcc_ntox86_64 -std=c11 -Wall -Wextra -Werror -Wpedantic -O2 "$TB_SCRIPT_DIR/plc_resmgr.c" -lsecpol -o "$TB_ROOT/build/plc_resmgr"
qcc -Vgcc_ntox86_64 -std=c11 -Wall -Wextra -Werror -Wpedantic -O2 "$TB_SCRIPT_DIR/plc_client.c" -o "$TB_ROOT/build/plc_client"
secpolcompile -o "$TB_ROOT/build/plc_policy.bin" "$TB_SCRIPT_DIR/plc_policy.secpol"

"$TB_ROOT/scripts/deploy.sh" "$TB_ROOT/build/plc_resmgr" plc_resmgr
"$TB_ROOT/scripts/deploy.sh" "$TB_ROOT/build/plc_client" plc_client
"$TB_ROOT/scripts/deploy.sh" "$TB_ROOT/build/plc_policy.bin" plc_policy.bin

tb_ssh '
  slay -f plc_resmgr trustlab_stage_a trustlab_stage_b trustlab_stage_c 2>/dev/null || true
  ln -sPf /data/trustboundary/plc_policy.bin /proc/boot/secpol.bin
  /data/trustboundary/plc_resmgr >/data/trustboundary/plc.log 2>&1 &
  sleep 1
  cat /data/trustboundary/plc.log
  ls -ln /dev/plc_mock
  getfacl /dev/plc_mock
  echo "1. Guest (1001) ro status -> OPEN_DENIED"
  on -u 1001:1001 /data/trustboundary/plc_client ro status || true
  echo "2. SCADA Observer (1002) ro status -> OK"
  on -u 1002:1002 /data/trustboundary/plc_client ro status
  echo "3. SCADA Observer (1002) ro valve 80 -> DENIED (EBADF=9)"
  on -u 1002:1002 /data/trustboundary/plc_client ro valve 80 || true
  echo "4. PLC Operator (1003) rw valve 75 -> OK"
  on -u 1003:1003 /data/trustboundary/plc_client rw valve 75
  echo "5. PLC Operator (1003) rw valve 150 (out-of-range) -> INVALID (EINVAL=22)"
  on -u 1003:1003 /data/trustboundary/plc_client rw valve 150 || true
  echo "6. SCADA Observer (1002) ro status confirms valve=75% last_uid=1003"
  on -u 1002:1002 /data/trustboundary/plc_client ro status
  slay -f plc_resmgr 2>/dev/null || true
'
"$TB_ROOT/scripts/cleanup_target.sh"

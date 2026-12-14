#!/usr/bin/env bash
set -euo pipefail
TB_SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "$TB_SCRIPT_DIR/../../scripts/env.sh"

CFLAGS="-std=c11 -Wall -Wextra -Werror -Wpedantic -O2"
qcc -Vgcc_ntox86_64 $CFLAGS -I"$TB_ROOT/include" -I"$TB_ROOT/src"   "$TB_SCRIPT_DIR/stage_c_challenge_solution.c"   "$TB_ROOT/src/trustlab_state.c" "$TB_ROOT/src/trustlab_auth.c"   -lsecpol -o "$TB_ROOT/build/challenge_resmgr"
qcc -Vgcc_ntox86_64 $CFLAGS "$TB_SCRIPT_DIR/challenge_client.c" -o "$TB_ROOT/build/challenge_client"
secpolcompile -o "$TB_ROOT/build/trustlab.bin" "$TB_ROOT/policies/trustlab.secpol"

"$TB_ROOT/scripts/deploy.sh" "$TB_ROOT/build/challenge_resmgr" challenge_resmgr
"$TB_ROOT/scripts/deploy.sh" "$TB_ROOT/build/challenge_client" challenge_client
"$TB_ROOT/scripts/deploy.sh" "$TB_ROOT/build/trustlab.bin" trustlab.bin

tb_ssh '
  slay -f challenge_resmgr trustlab_stage_a trustlab_stage_b trustlab_stage_c 2>/dev/null || true
  ln -sPf /data/trustboundary/trustlab.bin /proc/boot/secpol.bin
  /data/trustboundary/challenge_resmgr >/data/trustboundary/challenge.log 2>&1 &
  sleep 1
  cat /data/trustboundary/challenge.log
  echo "--- Guest (1001) QUICK -> OPEN_DENIED ---"
  on -u 1001:1001 /data/trustboundary/challenge_client ro 1 || true
  echo "--- Observer (1002) QUICK ro -> OK ---"
  on -u 1002:1002 /data/trustboundary/challenge_client ro 1
  echo "--- Observer (1002) DEEP ro -> CMD_DENIED (EBADF=9) ---"
  on -u 1002:1002 /data/trustboundary/challenge_client ro 2 || true
  echo "--- Operator (1003) DEEP ro -> CMD_DENIED (EBADF=9) ---"
  on -u 1003:1003 /data/trustboundary/challenge_client ro 2 || true
  echo "--- Operator (1003) DEEP rw -> OK ---"
  on -u 1003:1003 /data/trustboundary/challenge_client rw 2
  echo "--- Operator (1003) invalid profile=99 rw -> CMD_INVALID (EINVAL=22) ---"
  on -u 1003:1003 /data/trustboundary/challenge_client rw 99 || true
  cat /data/trustboundary/challenge.log
  slay -f challenge_resmgr 2>/dev/null || true
'
"$TB_ROOT/scripts/cleanup_target.sh"

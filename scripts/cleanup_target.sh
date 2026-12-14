#!/usr/bin/env bash
set -euo pipefail
TB_SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "$TB_SCRIPT_DIR/env.sh"

tb_ssh "
  slay -f trustlab_stage_a trustlab_stage_b trustlab_stage_c tb_resmgr_probe 2>/dev/null || true
  rm -f /proc/boot/secpol.bin
  rm -rf '$TB_REMOTE_DIR'
  ls -la /dev/trustlab* /proc/boot/secpol.bin '$TB_REMOTE_DIR' 2>&1 || true
"
echo "Target artifacts cleaned."

#!/usr/bin/env bash
set -euo pipefail
TB_SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "$TB_SCRIPT_DIR/env.sh"

echo "=== ISOLATED TARGET HEALTH CHECK ==="
if [[ -f "$TB_PID_FILE" ]] && kill -0 "$(cat "$TB_PID_FILE")" 2>/dev/null; then
  echo "QEMU_PID=$(cat "$TB_PID_FILE") (running)"
else
  echo "ERROR: Isolated QEMU is not running" >&2
  exit 1
fi

tb_ssh '
  echo "UNAME=$(uname -a)"
  echo "ARCH=$(uname -m)"
  echo "ID=$(id)"
  echo "SECPOL_FILE=$(ls -l /proc/boot/secpol.bin 2>&1 || true)"
  echo "USERS=$(cut -d: -f1,3,4 /etc/passwd | tr "
" " ")"
'

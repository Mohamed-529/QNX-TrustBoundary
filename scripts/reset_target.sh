#!/usr/bin/env bash
set -euo pipefail
TB_SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "$TB_SCRIPT_DIR/env.sh"

"$TB_SCRIPT_DIR/stop_target.sh"
rm -f "$TB_VM_DIR/overlay-disposable.qcow2" "$TB_KNOWN_HOSTS"
echo "Recreating clean disposable QCOW2 overlay from immutable base..."
qemu-img create -f qcow2 -b "$TB_VM_DIR/base-qnx8.raw" -F raw "$TB_VM_DIR/overlay-disposable.qcow2" >/dev/null
qemu-img snapshot -c clean_base "$TB_VM_DIR/overlay-disposable.qcow2"
"$TB_SCRIPT_DIR/start_target.sh"
"$TB_SCRIPT_DIR/health_check.sh"

#!/usr/bin/env bash
set -euo pipefail

export QNX_SDP_ENV="${QNX_SDP_ENV:-/opt/qnx/qnx800/qnxsdp-env.sh}"
if [[ ! -f "$QNX_SDP_ENV" ]]; then
  echo "ERROR: QNX SDP environment script not found at $QNX_SDP_ENV" >&2
  exit 1
fi
# shellcheck disable=SC1090
source "$QNX_SDP_ENV" >/dev/null

export TB_ROOT="${TB_ROOT:-/mnt/c/Users/ADMIN/Downloads/QNX-TrustBoundary}"
export TB_SSH_HOST="${TB_SSH_HOST:-127.0.0.1}"
export TB_SSH_PORT="${TB_SSH_PORT:-2223}"
export TB_SSH_USER="${TB_SSH_USER:-root}"
export TB_SSH_KEY="${TB_SSH_KEY:-/root/.ssh/id_qnx}"
export TB_VM_DIR="${TB_VM_DIR:-/root/qnx-trustboundary-vm}"
export TB_MIZAN_DISK="${TB_MIZAN_DISK:-/root/qnx-vm/output/disk-qemu}"
export TB_REMOTE_DIR="${TB_REMOTE_DIR:-/data/trustboundary}"
export TB_PID_FILE="$TB_VM_DIR/qemu.pid"
export TB_KNOWN_HOSTS="$TB_VM_DIR/known_hosts"

tb_ssh() {
  ssh -n -i "$TB_SSH_KEY"       -p "$TB_SSH_PORT"       -o UserKnownHostsFile="$TB_KNOWN_HOSTS"       -o StrictHostKeyChecking=no       -o ConnectTimeout=5       -o BatchMode=yes       "${TB_SSH_USER}@${TB_SSH_HOST}" "$@"
}

tb_scp_to() {
  scp -i "$TB_SSH_KEY"       -P "$TB_SSH_PORT"       -o UserKnownHostsFile="$TB_KNOWN_HOSTS"       -o StrictHostKeyChecking=no       -o ConnectTimeout=5       -o BatchMode=yes       "$1" "${TB_SSH_USER}@${TB_SSH_HOST}:$2"
}

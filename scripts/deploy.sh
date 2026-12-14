#!/usr/bin/env bash
set -euo pipefail
TB_SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "$TB_SCRIPT_DIR/env.sh"

if [[ $# -lt 1 ]]; then
  echo "Usage: $0 <local_file> [remote_name]" >&2
  exit 1
fi

LOCAL_PATH="$1"
REMOTE_NAME="${2:-$(basename "$LOCAL_PATH")}"

tb_ssh "mkdir -p '$TB_REMOTE_DIR'"
tb_scp_to "$LOCAL_PATH" "$TB_REMOTE_DIR/$REMOTE_NAME"
tb_ssh "chmod 755 '$TB_REMOTE_DIR/$REMOTE_NAME' || true"
echo "Deployed $LOCAL_PATH -> ${TB_REMOTE_DIR}/${REMOTE_NAME}"

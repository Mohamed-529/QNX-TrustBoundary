#!/usr/bin/env bash
set -euo pipefail
TB_SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "$TB_SCRIPT_DIR/env.sh"

echo "=== COMPILER ENVIRONMENT ==="
echo "QNX_HOST=$QNX_HOST"
echo "QNX_TARGET=$QNX_TARGET"
qcc -V 2>&1

mkdir -p "$TB_ROOT/build"
echo "=== COMPILING src/env_probe.c ==="
qcc -Vgcc_ntox86_64 -std=c11 -Wall -Wextra -Werror -O2   "$TB_ROOT/src/env_probe.c" -lsecpol -o "$TB_ROOT/build/env_probe"

"$TB_SCRIPT_DIR/deploy.sh" "$TB_ROOT/build/env_probe" env_probe
echo "=== EXECUTING ON TARGET ==="
tb_ssh "$TB_REMOTE_DIR/env_probe"

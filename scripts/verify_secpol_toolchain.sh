#!/usr/bin/env bash
set -euo pipefail
TB_SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "$TB_SCRIPT_DIR/env.sh"

echo "=== SECPOL TOOLCHAIN ==="
which secpolcompile
secpolcompile 2>&1 | head -n 10 || true
echo "--- Headers & Libraries ---"
ls -la "$QNX_TARGET/usr/include/secpol/secpol.h"        "$QNX_TARGET/x86_64/lib/libsecpol.so"        "$QNX_TARGET/x86_64/lib/libsecpol.so.1"
echo "--- secpol_resmgr_attach declaration ---"
grep -n -A 5 "int secpol_resmgr_attach(" "$QNX_TARGET/usr/include/secpol/secpol.h"
echo "--- ConnectClientInfoExt / ClientInfoExtFree ---"
grep -n "ConnectClientInfoExt(\|ClientInfoExtFree(" "$QNX_TARGET/usr/include/sys/neutrino.h"
echo "--- resmgr_attach / iofunc_attr_init / iofunc_devctl ---"
grep -n "int resmgr_attach(" "$QNX_TARGET/usr/include/sys/dispatch.h"
grep -n "iofunc_attr_init(\|iofunc_devctl_verify\|iofunc_devctl(" "$QNX_TARGET/usr/include/sys/iofunc.h"

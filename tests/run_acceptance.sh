#!/usr/bin/env bash
set -euo pipefail
TB_SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "$TB_SCRIPT_DIR/../scripts/env.sh"

mkdir -p "$TB_ROOT/build" "$TB_ROOT/evidence"

echo "=== 1. COMPILE POLICY & NATIVE BINARIES ==="
secpolcompile -o "$TB_ROOT/build/trust_probe.bin" "$TB_ROOT/policies/trust_probe.secpol"
ls -la "$TB_ROOT/build/trust_probe.bin"

qcc -Vgcc_ntox86_64 -std=c11 -Wall -Wextra -Werror -O2   "$TB_ROOT/src/tb_resmgr_probe.c" -lsecpol -o "$TB_ROOT/build/tb_resmgr_probe"
qcc -Vgcc_ntox86_64 -std=c11 -Wall -Wextra -Werror -O2   "$TB_ROOT/clients/tb_client_probe.c" -o "$TB_ROOT/build/tb_client_probe"

echo "=== 2. DEPLOY TO ISOLATED TARGET ($TB_SSH_HOST:$TB_SSH_PORT) ==="
"$TB_ROOT/scripts/deploy.sh" "$TB_ROOT/build/tb_resmgr_probe" tb_resmgr_probe
"$TB_ROOT/scripts/deploy.sh" "$TB_ROOT/build/tb_client_probe" tb_client_probe
"$TB_ROOT/scripts/deploy.sh" "$TB_ROOT/build/trust_probe.bin" trust_probe.bin

echo "=== 3. STAGE 1: LEGACY RESMGR (NO SECPOL, NO CLIENT CHECK) ==="
tb_ssh '
  slay -f tb_resmgr_probe 2>/dev/null || true
  rm -f /proc/boot/secpol.bin
  /data/trustboundary/tb_resmgr_probe --mode legacy >/data/trustboundary/resmgr_legacy.log 2>&1 &
  sleep 1
  cat /data/trustboundary/resmgr_legacy.log
  ls -ln /dev/tb_probe
  echo "--- Guest (1001) ---"
  on -u 1001:1001 /data/trustboundary/tb_client_probe /dev/tb_probe
  echo "--- Observer (1002) ---"
  on -u 1002:1002 /data/trustboundary/tb_client_probe /dev/tb_probe
  echo "--- Operator (1003) ---"
  on -u 1003:1003 /data/trustboundary/tb_client_probe /dev/tb_probe
  slay -f tb_resmgr_probe 2>/dev/null || true
'

echo "=== 4. STAGE 2: SECPOL_RESMGR_ATTACH WITHOUT POLICY FILE (FALLBACK CHECK) ==="
tb_ssh '
  rm -f /proc/boot/secpol.bin
  /data/trustboundary/tb_resmgr_probe --mode secure >/data/trustboundary/resmgr_fallback.log 2>&1 &
  sleep 1
  cat /data/trustboundary/resmgr_fallback.log
  ls -ln /dev/tb_probe /dev/tb_probe_acl
  slay -f tb_resmgr_probe 2>/dev/null || true
'

echo "=== 5. STAGE 3: SECPOL_RESMGR_ATTACH WITH MOUNT-POINT POLICY + CLIENT AUTH ==="
tb_ssh '
  ln -sPf /data/trustboundary/trust_probe.bin /proc/boot/secpol.bin
  /data/trustboundary/tb_resmgr_probe --mode secure >/data/trustboundary/resmgr_secure.log 2>&1 &
  sleep 1
  cat /data/trustboundary/resmgr_secure.log
  ls -ln /dev/tb_probe /dev/tb_probe_acl
  echo "--- getfacl /dev/tb_probe_acl ---"
  getfacl /dev/tb_probe_acl
  echo "--- Guest (1001) on /dev/tb_probe ---"
  on -u 1001:1001 /data/trustboundary/tb_client_probe /dev/tb_probe
  echo "--- Observer (1002) on /dev/tb_probe ---"
  on -u 1002:1002 /data/trustboundary/tb_client_probe /dev/tb_probe
  echo "--- Operator (1003) on /dev/tb_probe ---"
  on -u 1003:1003 /data/trustboundary/tb_client_probe /dev/tb_probe
  echo "--- Guest (1001) on /dev/tb_probe_acl ---"
  on -u 1001:1001 /data/trustboundary/tb_client_probe /dev/tb_probe_acl
  echo "--- Observer (1002) on /dev/tb_probe_acl ---"
  on -u 1002:1002 /data/trustboundary/tb_client_probe /dev/tb_probe_acl
  echo "--- Server Audit Log ---"
  cat /data/trustboundary/resmgr_secure.log
  slay -f tb_resmgr_probe 2>/dev/null || true
'

#!/usr/bin/env bash
set -euo pipefail
TB_SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "$TB_SCRIPT_DIR/env.sh"

if [[ ! -f "$TB_PID_FILE" ]]; then
  echo "No PID file at $TB_PID_FILE; isolated target is not running."
  exit 0
fi

PID="$(cat "$TB_PID_FILE" 2>/dev/null || true)"
if [[ -n "$PID" ]] && kill -0 "$PID" 2>/dev/null; then
  echo "Stopping isolated QNX-TrustBoundary QEMU (PID $PID)..."
  kill "$PID"
  for _ in $(seq 1 10); do
    if ! kill -0 "$PID" 2>/dev/null; then
      break
    fi
    sleep 1
  done
  if kill -0 "$PID" 2>/dev/null; then
    kill -9 "$PID" || true
  fi
fi
rm -f "$TB_PID_FILE"
echo "Isolated target stopped."

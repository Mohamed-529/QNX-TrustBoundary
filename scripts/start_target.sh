#!/usr/bin/env bash
set -euo pipefail
TB_SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "$TB_SCRIPT_DIR/env.sh"

mkdir -p "$TB_VM_DIR"

BASE_IMG="$TB_VM_DIR/base-qnx8.raw"
OVERLAY_IMG="$TB_VM_DIR/overlay-disposable.qcow2"
SERIAL_LOG="$TB_VM_DIR/serial.log"

if [[ -f "$TB_PID_FILE" ]]; then
  OLD_PID="$(cat "$TB_PID_FILE" 2>/dev/null || true)"
  if [[ -n "$OLD_PID" ]] && kill -0 "$OLD_PID" 2>/dev/null; then
    echo "Isolated QNX-TrustBoundary VM already running (PID $OLD_PID) on ${TB_SSH_HOST}:${TB_SSH_PORT}"
    exit 0
  fi
  rm -f "$TB_PID_FILE"
fi

if [[ ! -f "$BASE_IMG" ]]; then
  if [[ ! -f "$TB_MIZAN_DISK" ]]; then
    echo "ERROR: Source QNX disk image not found at $TB_MIZAN_DISK" >&2
    exit 1
  fi
  echo "Cloning immutable base QNX 8.0 image to $BASE_IMG..."
  cp "$TB_MIZAN_DISK" "$BASE_IMG"
  chmod 444 "$BASE_IMG"
fi

if [[ ! -f "$OVERLAY_IMG" ]]; then
  echo "Creating disposable QCOW2 overlay $OVERLAY_IMG..."
  qemu-img create -f qcow2 -b "$BASE_IMG" -F raw "$OVERLAY_IMG" >/dev/null
  qemu-img snapshot -c clean_base "$OVERLAY_IMG"
fi

KVM_ARGS=""
if [[ -e /dev/kvm ]]; then
  KVM_ARGS="-enable-kvm -cpu host"
fi

echo "Starting isolated QNX 8.0 target on ${TB_SSH_HOST}:${TB_SSH_PORT}..."
qemu-system-x86_64   $KVM_ARGS   -smp 2   -m 1G   -drive "file=$OVERLAY_IMG,format=qcow2,if=ide"   -netdev "user,id=tbnet0,hostfwd=tcp:${TB_SSH_HOST}:${TB_SSH_PORT}-:22"   -device "virtio-net-pci,netdev=tbnet0,mac=52:54:00:32:10:b0"   -display none   -serial "file:$SERIAL_LOG"   -pidfile "$TB_PID_FILE"   -monitor none   -daemonize

for i in $(seq 1 30); do
  if tb_ssh "uname -a" >/dev/null 2>&1; then
    echo "Target SSH ready on ${TB_SSH_HOST}:${TB_SSH_PORT} after ${i}s (PID $(cat "$TB_PID_FILE"))."
    exit 0
  fi
  sleep 1
done

echo "ERROR: Target SSH did not become ready within 30s. Check $SERIAL_LOG" >&2
exit 1

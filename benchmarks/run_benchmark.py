#!/usr/bin/env python3
"""Runner for X09 native QNX 8.0 ClockCycles() security overhead benchmark."""
from __future__ import annotations

import csv
import datetime
import json
import os
import pathlib
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "benchmarks"))
import analyze_benchmark as ab  # noqa: E402

EVIDENCE_DIR = ROOT / "evidence"
SSH_HOST = os.environ.get("TB_SSH_HOST", "127.0.0.1")
SSH_PORT = os.environ.get("TB_SSH_PORT", "2223")
SSH_USER = os.environ.get("TB_SSH_USER", "root")
SSH_KEY = os.environ.get("TB_SSH_KEY", "/root/.ssh/id_qnx")
KNOWN_HOSTS = os.environ.get("TB_KNOWN_HOSTS", "/root/qnx-trustboundary-vm/known_hosts")
REMOTE_DIR = os.environ.get("TB_REMOTE_DIR", "/data/trustboundary")


def ssh_cmd(script: str, timeout: int = 30) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [
            "ssh", "-n", "-i", SSH_KEY, "-p", SSH_PORT,
            "-o", f"UserKnownHostsFile={KNOWN_HOSTS}",
            "-o", "StrictHostKeyChecking=no",
            "-o", "ConnectTimeout=5", "-o", "BatchMode=yes",
            f"{SSH_USER}@{SSH_HOST}", script,
        ],
        text=True, capture_output=True, timeout=timeout, check=False,
    )


def main() -> int:
    EVIDENCE_DIR.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        [
            "bash", "-c",
            "source /opt/qnx/qnx800/qnxsdp-env.sh >/dev/null && "
            "make clean deploy && "
            "qcc -Vgcc_ntox86_64 -std=c11 -Wall -Wextra -Werror -O2 -Iinclude benchmarks/trustlab_bench.c -o build/trustlab_bench && "
            "./scripts/deploy.sh build/trustlab_bench trustlab_bench",
        ],
        cwd=ROOT, check=True,
    )

    uname_out = ssh_cmd("uname -a").stdout.strip()
    orders = [("A", "B", "C"), ("C", "A", "B"), ("B", "C", "A")]
    stage_bins = {"A": "trustlab_stage_a", "B": "trustlab_stage_b", "C": "trustlab_stage_c"}
    rows: list[dict] = []

    for trial_idx, order in enumerate(orders, 1):
        for st in order:
            ssh_cmd("slay -f trustlab_stage_a trustlab_stage_b trustlab_stage_c 2>/dev/null || true")
            if st == "A":
                ssh_cmd("rm -f /proc/boot/secpol.bin")
            else:
                ssh_cmd(f"ln -sPf {REMOTE_DIR}/trustlab.bin /proc/boot/secpol.bin")
            ssh_cmd(f"{REMOTE_DIR}/{stage_bins[st]} >/dev/null 2>&1 & sleep 1")
            res = ssh_cmd(
                f"on -u 1003:1003 {REMOTE_DIR}/trustlab_bench --stage {st} --trial {trial_idx} --warmup 25 --samples 200",
                timeout=45,
            )
            assert res.returncode == 0, f"Benchmark failed for stage {st} trial {trial_idx}: {res.stderr}"
            for line in res.stdout.splitlines():
                parts = line.strip().split(",")
                if len(parts) == 6:
                    rows.append({
                        "stage": parts[0],
                        "trial": int(parts[1]),
                        "op": parts[2],
                        "sample_idx": int(parts[3]),
                        "us": float(parts[4]),
                        "cycles": int(parts[5]),
                    })

    subprocess.run([str(ROOT / "scripts" / "cleanup_target.sh")], check=False)

    # Save raw CSV and JSON
    with (EVIDENCE_DIR / "benchmark_samples.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["stage", "trial", "op", "sample_idx", "us", "cycles"], lineterminator="\n")
        w.writeheader()
        w.writerows(rows)

    summary = ab.analyze_rows(rows)
    ts = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    out_json = {
        "timestamp_utc": ts,
        "target_uname": uname_out,
        "trials": 3,
        "samples_per_trial": 200,
        "warmup_per_trial": 25,
        "stage_orders": [list(o) for o in orders],
        "authorized_client_uid": 1003,
        "summary": summary,
    }
    (EVIDENCE_DIR / "benchmark_summary.json").write_bytes(json.dumps(out_json, indent=2).encode("utf-8"))
    ab.write_svg_chart(summary, ROOT / "docs" / "assets" / "07-security-overhead-chart.svg")

    lines = [
        "# QNX-TrustBoundary — Native Security Overhead Report (X09)",
        "",
        f"- **Timestamp (UTC):** `{ts}`",
        f"- **Target:** `{uname_out}` (2-vCPU QEMU/KVM, `ClockCycles()` / `SYSPAGE_ENTRY(qtime)->cycles_per_sec`)",
        "- **Methodology:** Equivalent authorized Operator (`uid=1003`, `O_RDWR`) calls across Stages A, B, and C; 3 independent trials in alternating orders (`A-B-C`, `C-A-B`, `B-C-A`), 25 warmup iterations + 200 measured samples per trial (`N=600` per stage per operation). Raw samples preserved in `evidence/benchmark_samples.csv`.",
        "",
        "| Operation | Stage | N | P50 (us) | P95 (us) | P99 (us) | Max (us) | Trial P50 Spread (us) | Delta vs A P50 (us) | Rel vs A (%) |",
        "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for op in ["open_close", "telemetry", "control"]:
        for st in ["A", "B", "C"]:
            s = summary[op][st]
            d = "—" if st == "A" else f"{s['delta_vs_A_p50_us']:+.3f}"
            p = "—" if st == "A" else f"{s['rel_vs_A_p50_pct']:+.2f}%"
            lines.append(
                f"| `{op}` | Stage {st} | {s['n']} | {s['p50_us']:.3f} | {s['p95_us']:.3f} | "
                f"{s['p99_us']:.3f} | {s['max_us']:.3f} | {s['trial_p50_spread_us']:.3f} | {d} | {p} |"
            )
    lines += [
        "",
        "## Measurement Limitations & Real-Time Caveats",
        "- Measurements were captured on a 2-vCPU QEMU/KVM virtual machine running on Windows 11 / WSL2; host preemption and hypervisor scheduling introduce tail jitter.",
        "- Observed `Max (us)` is **not** a proven Worst-Case Execution Time (WCET) and does not establish physical hardware timing guarantees.",
        "- Stage C adds a `ConnectClientInfoExt()` + `ClientInfoExtFree()` kernel call and bounds checks per `devctl()`; on QEMU/KVM the absolute P50 difference is typically single-digit microseconds and can overlap with VM scheduling noise.",
        "",
    ]
    (EVIDENCE_DIR / "security_overhead_report.md").write_bytes("\n".join(lines).encode("utf-8"))
    print("BENCHMARK COMPLETE:", json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

#!/usr/bin/env python3
"""Pure-Python statistical analyzer for X09 native QNX ClockCycles() benchmark."""
from __future__ import annotations

import csv
import json
import math
import pathlib
import statistics


def percentile(sorted_vals: list[float], p: float) -> float:
    if not sorted_vals:
        return 0.0
    if len(sorted_vals) == 1:
        return sorted_vals[0]
    k = (len(sorted_vals) - 1) * (p / 100.0)
    f = math.floor(k)
    c = math.ceil(k)
    if f == c:
        return sorted_vals[int(k)]
    return sorted_vals[f] + (k - f) * (sorted_vals[c] - sorted_vals[f])


def summarize_samples(vals: list[float]) -> dict[str, float | int]:
    s = sorted(vals)
    return {
        "n": len(s),
        "p50_us": round(percentile(s, 50.0), 3),
        "p95_us": round(percentile(s, 95.0), 3),
        "p99_us": round(percentile(s, 99.0), 3),
        "max_us": round(s[-1], 3) if s else 0.0,
        "mean_us": round(statistics.fmean(s), 3) if s else 0.0,
    }


def analyze_rows(rows: list[dict]) -> dict:
    grouped: dict[tuple[str, str], list[float]] = {}
    by_trial: dict[tuple[str, str, int], list[float]] = {}
    for r in rows:
        st, op, tr, us = r["stage"], r["op"], int(r["trial"]), float(r["us"])
        grouped.setdefault((st, op), []).append(us)
        by_trial.setdefault((st, op, tr), []).append(us)

    summary: dict[str, dict] = {}
    for op in ["open_close", "telemetry", "control"]:
        summary[op] = {}
        for st in ["A", "B", "C"]:
            vals = grouped.get((st, op), [])
            stats = summarize_samples(vals)
            trial_p50s = [
                summarize_samples(v)["p50_us"]
                for (s, o, _), v in sorted(by_trial.items())
                if s == st and o == op
            ]
            stats["trial_p50_spread_us"] = (
                round(max(trial_p50s) - min(trial_p50s), 3) if len(trial_p50s) >= 2 else 0.0
            )
            summary[op][st] = stats

        base_p50 = summary[op]["A"]["p50_us"]
        for st in ["B", "C"]:
            delta = round(summary[op][st]["p50_us"] - base_p50, 3)
            pct = round((delta / base_p50) * 100.0, 2) if base_p50 > 0 else 0.0
            summary[op][st]["delta_vs_A_p50_us"] = delta
            summary[op][st]["rel_vs_A_p50_pct"] = pct
    return summary


def write_svg_chart(summary: dict, out_path: pathlib.Path) -> None:
    ops = [("open_close", "open() + close()"), ("telemetry", "DCMD_TELEMETRY"), ("control", "DCMD_CONTROL")]
    max_val = max(
        summary[op][st]["p95_us"] for op, _ in ops for st in ["A", "B", "C"]
    ) or 1.0
    scale = 260.0 / (max_val * 1.15)
    colors = {"A": "#B45309", "B": "#1D4ED8", "C": "#0F766E"}
    bars = []
    for idx, (op, label) in enumerate(ops):
        gx = 90 + idx * 240
        bars.append(f'<text x="{gx + 75}" y="335" text-anchor="middle" font-family="sans-serif" font-size="13" font-weight="700" fill="#0F172A">{label}</text>')
        for j, st in enumerate(["A", "B", "C"]):
            p50 = summary[op][st]["p50_us"]
            p95 = summary[op][st]["p95_us"]
            bx = gx + j * 52
            h50 = max(4.0, p50 * scale)
            y50 = 310 - h50
            bars.append(f'<rect x="{bx}" y="{y50:.1f}" width="38" height="{h50:.1f}" rx="3" fill="{colors[st]}"/>')
            bars.append(f'<text x="{bx + 19}" y="{y50 - 6:.1f}" text-anchor="middle" font-family="monospace" font-size="10" fill="#0F172A">{p50:.1f}</text>')
            bars.append(f'<text x="{bx + 19}" y="322" text-anchor="middle" font-family="monospace" font-size="10" fill="#475569">{st}</text>')
            y95 = 310 - max(4.0, p95 * scale)
            bars.append(f'<line x1="{bx + 6}" y1="{y95:.1f}" x2="{bx + 32}" y2="{y95:.1f}" stroke="#0F172A" stroke-width="2"/>')

    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 820 380" width="820" height="380" role="img" aria-labelledby="bt bd">
  <title id="bt">QNX 8.0 Security Enforcement Latency Comparison (Stages A, B, C)</title>
  <desc id="bd">Bar chart comparing median P50 latency in microseconds (with P95 cap markers) across Stage A Legacy, Stage B Policy-Only, and Stage C Hardened on QNX 8.0 QEMU/KVM.</desc>
  <rect width="820" height="380" fill="#F8FAFC" rx="8"/>
  <text x="410" y="28" text-anchor="middle" font-family="sans-serif" font-size="15" font-weight="700" fill="#0F172A">Observed Native QNX 8.0 Latency: P50 Bars &amp; P95 Markers (us, QEMU/KVM)</text>
  <line x1="65" y1="310" x2="780" y2="310" stroke="#94A3B8" stroke-width="1.5"/>
  {"".join(bars)}
  <rect x="210" y="352" width="12" height="12" fill="#B45309"/><text x="228" y="362" font-family="sans-serif" font-size="11" fill="#334155">Stage A (Legacy)</text>
  <rect x="360" y="352" width="12" height="12" fill="#1D4ED8"/><text x="378" y="362" font-family="sans-serif" font-size="11" fill="#334155">Stage B (Policy-Only)</text>
  <rect x="530" y="352" width="12" height="12" fill="#0F766E"/><text x="548" y="362" font-family="sans-serif" font-size="11" fill="#334155">Stage C (Hardened)</text>
</svg>
"""
    out_path.write_bytes(svg.encode("utf-8"))

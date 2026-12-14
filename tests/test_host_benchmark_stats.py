#!/usr/bin/env python3
"""Unit tests for X09 benchmark percentile and delta calculations."""
from __future__ import annotations

import pathlib
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "benchmarks"))
import analyze_benchmark as ab  # noqa: E402


class TestBenchmarkStats(unittest.TestCase):
    def test_percentile_and_summary(self) -> None:
        s = ab.summarize_samples([10.0, 20.0, 30.0, 40.0, 50.0])
        self.assertEqual(s["n"], 5)
        self.assertEqual(s["p50_us"], 30.0)
        self.assertEqual(s["max_us"], 50.0)
        self.assertGreaterEqual(s["p99_us"], s["p95_us"])

    def test_analyze_rows_computes_deltas(self) -> None:
        rows = [
            {"stage": "A", "trial": 1, "op": "control", "us": 100.0},
            {"stage": "A", "trial": 2, "op": "control", "us": 100.0},
            {"stage": "B", "trial": 1, "op": "control", "us": 105.0},
            {"stage": "B", "trial": 2, "op": "control", "us": 105.0},
            {"stage": "C", "trial": 1, "op": "control", "us": 110.0},
            {"stage": "C", "trial": 2, "op": "control", "us": 112.0},
        ]
        res = ab.analyze_rows(rows)
        self.assertEqual(res["control"]["B"]["delta_vs_A_p50_us"], 5.0)
        self.assertEqual(res["control"]["C"]["delta_vs_A_p50_us"], 11.0)
        self.assertEqual(res["control"]["C"]["rel_vs_A_p50_pct"], 11.0)
        self.assertEqual(res["control"]["C"]["trial_p50_spread_us"], 2.0)


if __name__ == "__main__":
    unittest.main()
